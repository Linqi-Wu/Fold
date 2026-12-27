"""Bounded observe/choose/locate/verify loop. No raw coordinates, code, or arbitrary commands."""
import re,time
import qwen
from agent import require
from planning import completion,FORBIDDEN
from journal import SECRET
from sight import Frame,digits
from grounding import VisualStop
from wincontrols import ERRORS

NAV={'tab':'标签','list':'列表','expand':'分组'}
MODES={'read':'读取数值','text':'摘读短文本','transfer':'跨窗口传数','navigate':'定位并选中'}
RISK=re.compile(r'下载|同意|授权|购买|取消订单|确认|转账|提现|交易|执行|运行|安装|登陆|登录|清空|重置|启用|保存|关机|关闭|退出|同步|剪切|分享|发布|approve|accept|confirm|buy|purchase|install|activate|sign in|login|reset|share|remove|publish|execute|checkout|save\b|run\b',re.I)
INTENT='''把桌面任务归为一个目标。只输出 {"mode":"read","name":"合计","dst":""}。
用户只需在 A 找到并读取一个非负整数（包含图中数值）时用 read，name 是要求的字段原名。
用户要求摘读字段的文字或短文本时用 text，name 是字段原名，不带“字段”“文字”等修饰词。
用户明确要将 A 的数值填入 B 时用 transfer，name 是来源字段原名，dst 是目标字段原名。
只切换、打开、选择指定页面时用 navigate，name 是最终页面原名。中途的路径不放入 name。
name 和 dst 必须是用户原句中的原文，不要加窗口代号或引号。其他情况或不确定时返回 {}。'''
def safe(s):
    return type(s)==str and bool(re.fullmatch(r'[\w .-]{1,36}',s)) and bool(s.strip()) and not(SECRET.search(s) or FORBIDDEN.search(s) or RISK.search(s))

def parse(goal,has_b):
    require(type(goal)==str and 1<=len(goal.strip())<=250 and not any(ord(c)<32 for c in goal) and not
            (SECRET.search(goal) or FORBIDDEN.search(goal) or RISK.search(goal)),'请只描述查找、读取、导航或传数目标')
    req=completion(INTENT,{'任务':goal},140,True)
    require(type(req)==dict and set(req)=={'mode','name','dst'} and type(req['mode'])==str and req['mode'] in MODES and
            safe(req['name']) and req['name'] in goal,'目标不清晰，请写出最终字段或页面的完整名称')
    if req['mode']=='transfer':
        require(has_b and safe(req['dst']) and req['dst'] in goal and re.search(r'[BbＢ乙]',goal) and
                re.search(r'填|传|写入|录入|拷贝|复制|copy|fill|transfer',goal,re.I),'传数需要窗口 B、填写意图和明确的目标字段')
    else:require(req['dst']=='','单窗口目标不应包含另一窗口')
    return req

def stamp(c):
    return (c['op'],c['name'],c['id'])

def visible(c):
    return (c.get('enabled') is True and safe(c.get('name')) and c.get('op') in (*NAV,'read','metric','fill'))

def options(items,role,visited):
    result={}
    for c in items:
        if not visible(c) or c['op'] not in NAV or c['active'] or (role,stamp(c)) in visited:continue
        if sum(x['op']==c['op'] and x['name']==c['name'] for x in items)!=1:continue
        result['C'+str(len(result)+1)]=c
    return result

class Navigation:
    def __init__(self,desk,goal,limit,frame=Frame):
        require(type(limit)==int and 1<=limit<=10,'步数须在 1 到 10 之间')
        self.d=desk;self.goal=goal;self.limit=limit;self.frame=frame
        request=parse(goal,'B' in desk.targets)
        self.mode=request['mode'];self.name=request['name'];self.dst=request['dst']
        self.role='A';self.path=[];self.visited=set();self.issues=[];self.proof=[]
        self.result='';self.current='等待核对范围';self.image='';self.reading=''
        self.replans=0;self.rounds=0;self.decisions=0;self.expires=0
    def view(self):
        return dict(goal=self.goal,mode=self.mode,kind=MODES[self.mode],name=self.name,dst=self.dst,limit=self.limit,
            role=self.role,path=self.path,current=self.current,image=self.image,result=self.result,
            replans=self.replans,rounds=self.rounds,decisions=self.decisions)
    def note(self,msg):
        self.current=msg;self.d.log(msg)
    def retry(self,reason):
        self.replans+=1;self.issues.append(reason)
        require(self.replans<=3,'已经重新规划三次，请检查窗口后再试')
        self.note('重新规划 '+str(self.replans)+'/3　'+reason)
        time.sleep(.35)
    def scan(self):
        target=self.d.targets[self.role]
        response=self.d.native.exchange(target,sight=True)
        err=response.get('error')
        if err:
            if err in ('waiting','changed','modal'):
                self.retry(ERRORS[err]);return None
            raise ValueError({'private':'检测到密码控件，未截图','large':'可见控件过多，请缩小范围','screen':'窗口离开副屏'}.get(err,ERRORS.get(err,'无法核验窗口')))
        items=[i for i in response['items'] if visible(i)]
        self.d.items[self.role]=[i for i in items if i['op'] in ('tab','read','fill')]
        return items
    def checkpoint(self):
        require(time.monotonic()<self.expires,'本次导航授权已过期，请重新发起')
        if self.d.interrupted():
            self.d.state='pilot_pause'
            self.note('已暂停，继续前会重新识别当前页面。')
            return False
        return True
    def verify(self,choice):
        for pause in (.22,.48,.88):
            time.sleep(pause)
            reply=self.d.native.exchange(self.d.targets[self.role],sight=True)
            if reply.get('error'):continue
            hits=[x for x in reply['items'] if x['op']==choice['op'] and x['name']==choice['name']]
            if len(hits)==1 and hits[0]['active'] and stamp(hits[0])==stamp(choice):
                self.visited.add((self.role,stamp(choice)))
                self.path.append(self.role+' · '+NAV[choice['op']]+' · '+choice['name'])
                self.note('已回读　'+self.path[-1])
                return
        raise ValueError(ERRORS['unconfirmed'])
    def go(self,frame,choice):
        self.note('正在复核「'+choice['name']+'」位置')
        try:proof,img=frame.localize(choice)
        except VisualStop:
            self.visited.add((self.role,stamp(choice)))
            self.retry('定位未通过，排除此项并重新观察')
            return False
        self.proof.append(proof);self.image=img
        if not self.checkpoint():return False
        if not frame.same():
            self.retry('窗口位置或画面已变化，舍弃旧位置')
            return False
        if not self.checkpoint():return False
        reply=self.d.native.exchange(self.d.targets[self.role],sight=True,op=choice['op'],token=choice['token'])
        if reply.get('applied') is True:
            self.verify(choice)
            return True
        error=reply.get('error','unconfirmed')
        if error in ('missing','changed','waiting','modal'):
            self.retry(ERRORS[error])
            return False
        raise ValueError(ERRORS.get(error,ERRORS['unconfirmed']))
    def finish(self,msg):
        self.d.state='pilot_done';self.result=msg;self.note(msg)
    def accept_read(self,frame,value,img,proof):
        if not self.checkpoint():return
        if not frame.same():
            self.retry('结果页已改变，旧读数作废')
            return
        self.image=img;self.proof.append(proof)
        if self.mode=='transfer':
            self.reading=value
            self.role='B'
            self.note('已核对 A 的「'+self.name+'」为 '+value+'，开始寻找 B 的空白字段。')
        else:
            self.finish(self.name+'　'+value+'　·　'+('控件和截图一致' if proof['model']==qwen.display_name()+' + UIA' else '全图和局部读数一致，仅供核对'))
    def handoff(self):
        d=self.d
        require(self.mode=='transfer' and self.role=='B' and self.reading,'缺少已核对的来源')
        d.steps=[dict(op='transfer',src=self.name,dst=self.dst)]
        d.done=0;d.origin=None
        d.transfer(False)
        require(d.amount==self.reading,'来源已变化，请重新核对，未填写')
        self.context=self.field_context()
        self.note('导航已完成。请核对本次数值后单独批准填写。')
    def field_context(self):
        contexts=[]
        for role,op,label in [('A','read',self.name),('B','fill',self.dst)]:
            response=self.d.native.exchange(self.d.targets[role],sight=True)
            require('items' in response,'无法重新核对来源和目标，取消填写')
            items=response['items']
            matches=[c for c in items if c['op']==op and c['name']==label and c['enabled']]
            require(len(matches)==1,'目标已变化或不唯一，取消填写')
            field=matches[0]
            require(field['value']==self.reading if role=='A' else field['blank'],'来源或目标已有变化，取消填写')
            contexts.append((field['token'],[stamp(i) for i in items if i['op'] in NAV and i['active']]))
        return contexts
    def check_fill(self):
        require(self.mode=='transfer' and self.context==self.field_context(),'窗口或导航上下文已改变，请重新预览')
    def iteration(self):
        self.rounds+=1
        require(self.rounds<=self.limit+7,'观察次数达到上限，已停止')
        role=self.role
        label=self.name if role=='A' else self.dst
        task='查找空白输入框' if role=='B' else '选中目标' if self.mode=='navigate' else '摘读文字' if self.mode=='text' else '读取'
        self.note('观察窗口 '+role+'　·　'+task+'「'+label+'」')
        items=self.scan()
        if items is None or not self.checkpoint():return False
        target=self.d.targets[role]
        if role=='B':ops=('fill',)
        elif self.mode=='navigate':ops=NAV
        elif self.mode=='text':ops=()
        elif self.mode=='transfer':ops=('read',)
        else:ops=('read','metric')
        hits=[i for i in items if i['op'] in ops and i['name']==label]
        require(len(hits)<=1,'目标名称重复，已停止')
        if hits and role=='B':
            require(hits[0]['blank'],'目标已有内容，未覆盖')
            self.handoff();return False
        frame=self.frame(self.d.native,target,items)
        if hits and self.mode=='navigate' and hits[0]['active']:
            proof,img=frame.localize(hits[0])
            if not frame.same():self.retry('页面已变化');return False
            self.image=img;self.proof.append(proof);self.finish('已选中「'+label+'」，位置和控件状态均已核验。')
            return False
        if hits and self.mode!='navigate':
            self.note('正在独立比对截图和控件数字')
            value,img,proof=frame.read(label,hits[0])
            self.accept_read(frame,value,img,proof)
            return False
        choices=options(items,role,self.visited)
        if not choices and self.mode not in ('read','text'):
            raise ValueError('没有更多可核验的导航入口，未找到目标')
        if self.path and self.path[-1].startswith(role+' · '):
            self.note('本页没有匹配的控件，Qwen 正根据新画面选择下一步。')
        else:self.note('Qwen 正根据截图和可用控件选择下一步。')
        self.decisions+=1
        answer=frame.decide(self.goal,role,task,label,choices,self.path,self.issues)
        if not self.checkpoint():return False
        if type(answer)==dict and set(answer)=={'next','text'} and answer['next']=='QUOTE' and self.mode=='text':
            require(safe(answer['text']) and not digits(answer['text']),'文字超出可摘读范围，已停止')
            self.note('Holo 正定位字段，Qwen 将独立核对局部文字。')
            value,img,proof=frame.confirm_chart(label,answer['text'],text=True)
            self.accept_read(frame,value,img,proof)
            return False
        if type(answer)==dict and set(answer)=={'next','value'} and answer['next']=='READ' and self.mode=='read' and digits(answer['value']):
            self.note('Holo 正定位图中读数，Qwen 将独立核对局部图。')
            value,img,proof=frame.confirm_chart(label,str(answer['value']))
            self.accept_read(frame,value,img,proof)
            return False
        require(type(answer)==dict and set(answer)=={'next'} and type(answer['next'])==str,'模型返回了范围外的操作，已停止')
        chosen=answer['next']
        if chosen=='STOP':raise ValueError('没有找到可核实的下一步，已停止')
        if chosen not in choices:
            self.retry('仅可从当前可用编号中选择');return False
        require(len(self.path)<self.limit,'达到导航步数上限，未执行更多操作')
        choice=choices[chosen]
        if not self.go(frame,choice):return False
        if self.mode=='navigate' and choice['name']==label:
            self.finish('已切换到「'+label+'」并回读选中状态。')
        return True
    def execute(self,m):
        d=self.d
        require(d.state in ('pilot_plan','pilot_pause'),'当前没有可运行的视觉任务')
        try:
            if d.state=='pilot_plan':
                d.confirm(m,'pilot_plan')
                self.expires=time.monotonic()+300
            else:require(m.get('resume') is True,'需要明确继续操作')
            d.state='pilot_live'
            while d.state=='pilot_live' and self.checkpoint():
                moved=self.iteration()
                if moved and m.get('cmd')=='pilotStep' and d.state=='pilot_live':
                    d.state='pilot_pause';self.note('单步已核验，可继续或结束。')
        except Exception as exc:
            d.state='pilot_blocked';d.ticket='';d.amount='';d.steps=[]
            self.current=str(exc)[:150] if isinstance(exc,ValueError) else '运行中止，请核对本机服务和界面。'
            raise
