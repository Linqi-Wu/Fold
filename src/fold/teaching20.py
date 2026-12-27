"""Window-scoped demonstration, constrained imitation and fresh readback."""
from datetime import datetime
from copy import deepcopy
from pathlib import Path
import json,os,secrets,tempfile,time
from action_engine import DENY_APP,allowed
from agent import require,validate,safe
from desktop_flow import DesktopFlow,ERROR
from exploration import Explorer,eligible,field,key,selected,describe
from route_skills import READ,NAV,signature,validate_spec,path_names,parse_goal,label,goal_check
from pipeline import digest,encoded
from server import RUN
from office_tools import sheet_bytes,word_bytes,inspect_bytes

WINDOW='请指定一个可信且无敏感内容的本地窗口'
LIMIT=300
def metadata(reply):
    err=reply.get('error')
    require(not err,'检测到密码框，示教已停止' if err=='private' else ERROR.get(err,'无法核对目标，示教已停止'))
    items=reply.get('items')
    require(type(items)==list and len(items)<=64,'窗口控件过多或不可用')
    keep=[]
    for c in items:
        require(type(c)==dict and set(c)=={'op','name','active','enabled'} and c['op'] in (*NAV,*READ)
            and type(c['name'])==str and type(c['enabled'])==type(c['active'])==bool,'示教只接受控件名称和状态')
        if label(c['name']):keep.append(c)
    return keep

class Trace:
    """Detect a change only when an earlier unique candidate became selected."""
    def __init__(self,items):
        require(eligible(items),'此页面没有可演示的单选列表、标签或分组')
        self.start=self.current=signature(items)
        self.first=selected(items)
        self.items=items
        self.path=[]
        self.count=0
        self.pending=None
    def observe(self,items):
        after=signature(items)
        if after==self.current:
            self.pending=None
            return False
        if self.pending!=after:
            self.pending=after
            return False
        self.pending=None
        choices=[]
        for x in eligible(self.items):
            y=field(items,x['name'],NAV)
            if y and key(y)==key(x) and y['active']:choices.append(y)
        require(len(choices)==1,'页面变化无法归因于一个安全控件，请重录并在每一步后稍作停留')
        hit=choices[0]
        self.count+=1
        require(self.count<=24,'本次变化超过 24 次，请分段示教')
        seen=[self.start]+[p['after'] for p in self.path]
        if after in seen:self.path=self.path[:seen.index(after)]
        else:self.path.append(dict(op=hit['op'],name=hit['name'],after=after))
        require(len(self.path)<=8,'有效路径超过八步，请缩短示教范围')
        self.items=items
        self.current=after
        return True
    def draft(self,identity,mode,fields):
        require(not self.pending and self.path,'尚未观察到完整的导航路径')
        goal_check(mode,fields)
        for name in fields:
            hit=field(self.items,name,READ if mode=='read' else NAV)
            require(hit and (mode=='read' or hit['active'] and self.path[-1]['name']==name),'尚未到达指定目标，请继续演示')
        return validate_spec(dict(version=1,identity=identity,mode=mode,fields=fields,
                                  start=self.start,path=deepcopy(self.path)))

def documents(result,app,stamp):
    rows=[['字段','核验结果']]+[[p['name'],p['value']] for p in result]
    body='\n'.join(['窗口读数日报',app+'　'+stamp]+[k+'　'+v for k,v in rows[1:]])
    book,display=sheet_bytes(json.dumps(rows,ensure_ascii=False))
    doc=word_bytes(body)
    require(inspect_bytes(book,'.xlsx')['sheets'][0]['rows']==display==rows and
            inspect_bytes(doc,'.docx')['text']==body,'读数报告回读不一致')
    return {'读数.xlsx':book,'日报.docx':doc}

def publish(root,dest,files):
    validate(root)
    require(set(files)=={'读数.xlsx','日报.docx'},'交付清单有误')
    target=safe(root,dest,True)
    require(os.name=='nt' and target.parent==root and not target.exists(),'交付目录已占用，未覆盖')
    RUN.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RUN) as folder:
        box=Path(folder)/'data'
        box.mkdir()
        for k,v in files.items():
            with (box/k).open('xb') as f:f.write(v)
        validate(box)
        require({p.name for p in box.iterdir()}==set(files) and all(safe(box,k,True).read_bytes()==v for k,v in files.items()),
                '交付前核验失败')
        validate(root)
        require(box.resolve().parent.parent==RUN.resolve() and target.resolve().parent==root.resolve() and
                box.drive==target.drive and not target.exists(),'目录已变化，未覆盖')
        os.rename(box,target)

class Teacher:
    def __init__(self,root,db,secondary=False,native=None,clock=time.monotonic):
        self.d=DesktopFlow(db,secondary,native)
        self.root=Path(root).absolute()
        self.clock=clock
        self.progress=lambda:None
        self.interrupted=lambda:False
        self.d.interrupted=lambda:self.interrupted()
        self.d.progress=self.update
        self.reset()
    def reset(self):
        self.d.reset()
        self.data=dict(state='idle',ticket='',message='',steps=[],start=[],current=[],count=0,omitted=0,
                       verified=[],result=[],saved=0,origin=0)
        self.trace=self.spec=self.target=self.bound=None
        self.deadline=self.expires=self.next_poll=0
        self.seal=None
    @property
    def state(self):return self.data['state']
    @property
    def recording(self):return self.state in ('observing','paused')
    def view(self):
        return dict(self.data,library=[x for x in self.d.routes.view() if x['path']])
    def update(self):
        x=self.d.explorer
        if x and self.state=='replaying':
            self.data.update(verified=[dict(name=v['name'],model=v['model']) for v in x.events],
                             message=x.message)
        self.progress()
    def challenge(self,state,message):
        self.data.update(state=state,ticket=secrets.token_urlsafe(20),message=message)
        self.deadline=self.clock()+LIMIT
    def check(self,m,states):
        require(self.state in states and self.data['ticket'] and m.get('ticket')==self.data['ticket'],'请核对当前示教阶段，旧确认无效')
        require(self.clock()<=self.deadline,'确认已过期，请取消后重新开始')
    def fail(self):
        self.reset()
        self.data.update(state='failed',message='已停止示教或回放，没有保存新技能。')
    def connect(self,title):
        require(allowed(title,200) and not any(ord(c)<32 for c in title),WINDOW)
        t=self.d.native.connect(title)
        require(not DENY_APP.match(t['app']) and allowed(t['app'],80),WINDOW)
        return t
    def scan(self):
        require(self.clock()<self.expires,'示教已满五分钟，已停止观察')
        labels=self.data['fields'] if self.data['mode']=='read' else []
        reply=self.d.native.exchange(self.target,sight=True,observeOnly=True,labels=labels)
        require(self.clock()<self.expires,'示教时间已到，已停止观察')
        return metadata(reply)
    def show_trace(self):
        t=self.trace
        self.data.update(steps=path_names(t.path),start=t.first,current=selected(t.items),count=t.count,
            omitted=t.count-len(t.path),available=[c['name'] for c in t.items if c['op'] in READ and c['enabled']])
    def poll(self):
        if not self.recording:return
        try:
            require(self.clock()<self.expires,'示教已满五分钟，已停止观察')
            if self.state=='paused' or self.clock()<self.next_poll:return
            changed=self.trace.observe(self.scan())
            self.next_poll=self.clock()+.26
            if changed:
                self.show_trace()
                self.data['message']='已识别页面变化，请继续演示或结束观察。'
                self.progress()
        except Exception:
            self.fail()
            self.progress()
            raise
    def stable(self):
        for _ in range(2):
            latest=self.scan()
            self.trace.observe(latest)
            if not self.trace.pending:break
            time.sleep(.22)
        require(self.trace.pending is None and signature(latest)==self.trace.current,'页面仍在变化，请稍候再试')
        self.show_trace()
    def prepare(self,m):
        require(self.state in ('idle','failed','verified'),'请先完成或取消当前示教')
        self.reset()
        target=self.connect(m.get('title'))
        goal=m.get('goal','')
        require(type(goal)==str,'请填写正确目标')
        mode,fields=parse_goal(goal.strip()) if goal.strip() else ('choose',[])
        self.target=target
        self.data.update(title=target['title'],app=target['app'],mode=mode,fields=fields,
                         goal=describe(mode,fields) if fields else '结束时从可用控件中选择目标')
        self.challenge('scope','只观察指定窗口的导航状态。未开始读取控件。')
    def start(self):
        self.expires=self.clock()+LIMIT
        self.trace=Trace(self.scan())
        self.show_trace()
        self.next_poll=self.clock()+.25
        self.challenge('observing','请在目标窗口操作，每次切换后等步骤出现在这里。')
    def finish(self):
        self.stable()
        require(self.trace.path,'还没有可复用的有效步骤，请继续演示')
        if self.data['mode']=='choose':
            last=self.trace.path[-1]['name']
            self.data.update(last=last)
            self.challenge('choose','观察已结束。选择终点字段或只学习导航。')
            return
        self.draft(self.data['mode'],self.data['fields'])
    def draft(self,mode,fields):
        self.spec=self.trace.draft(self.target['identity'],mode,fields)
        self.data.update(mode=mode,fields=fields,goal=describe(mode,fields))
        self.trace=None
        self.challenge('draft','请把软件恢复到起始页面，也可以指定该软件的另一个窗口。')
    def bind(self,m,existing=False):
        target=self.connect(m.get('title'))
        if existing:
            require(self.state in ('idle','failed','verified'),'请先取消当前示教')
            spec=self.d.routes.load(m.get('id'),target['identity'])
            require(spec['path'],'请选择有导航步骤的技能')
            self.reset()
            self.spec=spec
            self.data.update(app=target['app'],origin=m['id'],mode=spec['mode'],fields=spec['fields'],
                             steps=path_names(spec['path']),goal=describe(spec['mode'],spec['fields']))
        require(self.spec['identity']==target['identity'],'不是同一软件，未回放')
        self.bound=target
        self.data.update(replayTitle=target['title'],verified=[])
        self.challenge('confirm','确认后将核对起点、截取目标窗口并逐步导航。')
    def run(self,step):
        d=self.d
        if self.state=='confirm':
            self.data.update(state='replaying',ticket='',message='正在核对起始页面')
            self.progress()
            d.reset()
            d.native.verify(self.bound)
            d.targets={'A':self.bound}
            origin=self.data['origin']
            if origin:
                require(d.routes.load(origin,self.bound['identity'])==self.spec,'技能已变化')
                d.explorer=Explorer(d,dict(cmd='exploreUse',id=origin))
            else:d.explorer=Explorer(d,{},demonstration=deepcopy(self.spec))
            d.challenge('explore_preview')
        else:self.data.update(state='replaying',ticket='')
        d.explorer.execute(dict(cmd='exploreStep' if step else 'exploreRun',ticket=d.ticket))
        if d.state=='explore_pause':
            self.challenge('step','已暂停。继续时将重新检查窗口。')
            return
        x=d.explorer
        require(d.state=='explore_done' and x.result and x.path==self.spec['path'] and x.spec==self.spec and
                len(x.events)==len(self.spec['path']) and all(p.get('checked') is True for p in x.proof),
                '验证没有完成，不能保存')
        now=datetime.now()
        self.data.update(result=deepcopy(x.result),verified=[dict(name=v['name'],model=v['model']) for v in x.events],
                         stamp=now.strftime('%Y-%m-%d %H:%M:%S'),exported=False,
                         dest='示教读数-'+now.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(2))
        self.seal=self.digest()
        d.reset()
        self.challenge('verified','回放已通过。保存只保留导航规则，导出使用本次核验结果。')
    def digest(self):
        return digest(encoded([self.spec,self.data['result'],self.data['stamp'],self.data['dest'],self.data['app']]))
    def complete(self,m):
        require(self.seal==self.digest(),'核验内容已变化')
        if m['cmd']=='save':
            require(not self.data['origin'] and not self.data['saved'],'请勿重复保存')
            name=m.get('name')
            require(type(name)==str and label(name) and len(name)<=24,'请输入简短的非敏感技能名')
            self.data['saved']=self.d.routes.save(name,self.data['app'],self.spec)
        else:
            require(not self.data['exported'] and self.spec['mode']=='read','当前没有可导出的新读数')
            files=documents(self.data['result'],self.data['app'],self.data['stamp'])
            publish(self.root,self.data['dest'],files)
            self.data['exported']=True
        self.challenge('verified','技能已保存，可在「我的技能」中复用。' if m['cmd']=='save' else '已新建读数表和日报。')
    def act(self,m):
        cmd=m.get('cmd')
        if cmd=='clear':self.reset();return
        if cmd=='prepare':return self.prepare(m)
        if cmd=='use':return self.bind(m,True)
        valid={'start':['scope'],'pause':['observing'],'resume':['paused'],'finish':['observing'],'choose':['choose'],
               'bind':['draft','confirm'],'run':['confirm','step'],'step':['confirm','step'],
               'save':['verified'],'export':['verified']}
        require(cmd in valid,'不支持此操作')
        self.check(m,valid[cmd])
        if cmd=='bind':return self.bind(m)
        if cmd=='choose':return self.draft(m.get('mode'),m.get('fields'))
        if cmd in ('save','export'):return self.complete(m)
        try:
            if cmd=='start':self.start()
            elif cmd=='pause':
                self.stable()
                self.challenge('paused','已暂停观察。恢复前请保持当前页面。')
            elif cmd=='resume':
                require(signature(self.scan())==self.trace.current,'暂停期间页面已改变，请重新示教')
                self.challenge('observing','已核对原页面，继续观察。')
            elif cmd=='finish':self.finish()
            else:self.run(cmd=='step')
        except Exception as exc:
            if cmd=='finish' and isinstance(exc,ValueError) and str(exc).startswith(('尚未到达','还没有可复用')):raise
            if cmd in ('run','step') and not self.data['verified'] and self.d.explorer is None and not self.data['origin']:
                self.challenge('draft','起点未通过检查，未派发操作。请恢复起点后再试。')
            else:self.fail()
            raise
