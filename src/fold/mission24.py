"""User-directed task sessions. Check all limits again at each handoff and before publication."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime
import re,secrets,time,sqlite3
from agent import require,safe,validate
from pipeline import (Pipeline,document,compute,headings,digest,encoded,short,SHEET,REPORT,PACK,TYPES)
from recovery import RecoveryConductor,Occupied
from office_tools import read_bytes
from orchestration import workbook,columns
from web_tools import browse,local_page
from studio19 import picks
from adapt22 import Adapter
from mission_plan24 import (Book,plan,signatures,candidates,KINDS,FILES,graph,pass_gate,TITLES)
from journal import SECRET
from planning import completion

def seal(x):return digest(encoded(x))

def pick(options,index):
    require(type(index)==int and 0<=index<len(options),'请从本次候选中明确选择一项')
    return deepcopy(options[index])

def scope_tag(s):
    return {k:s[k] for k in ('id','ref')} if s else None

def name_check(root,name):
    require(type(name)==str and re.fullmatch(r'[\w（）() \-]{1,48}',name) and not SECRET.search(name),'请使用不含敏感信息的新目录名')
    validate(root)
    p=safe(root,name,True)
    if p.exists():raise Occupied('新目录名已被占用')
    return p

def read_table(root,item,channel,link):
    name=item['path']
    if item['kind']=='sheet':
        raw=read_bytes(safe(root,name,True))
        return workbook(raw),{name:digest(raw)},'工作簿',''
    page=browse(root,name,link,link,True,channel=channel,table=True)
    require(page['engine']==TYPES[channel] and page['followed']==link and (not link or page['visual']['checked']),'浏览器或落地页核验不符')
    return page['grid'],page['inputs'],page['engine'],page.get('visual',{}).get('model','')

def report(table,groups,metrics,documents):
    if table:spec=document(table,groups,metrics)
    else:
        lines=['任务简报']
        if metrics:lines+=['','窗口读数']+[v['name']+'　'+v['value'] for v in metrics]
        spec=dict(body='\n'.join(lines))
    for v in documents:
        spec['body']+='\n\n'+v['source']+' · 原文摘录\n'+'\n'.join(v['quotes'])
    require(len(spec['body'])<30000 and not re.search(r'[\x00-\x08\x0b-\x1f]',spec['body']),'报告过长或包含不可交付的字符')
    return spec

class Delivery(RecoveryConductor):
    """Reuse Office recovery, independent readback and atomic no-replace publication."""
    def verify(self):
        self.guard24()
        require(set(self.seals)==set(self.cache) and all(digest(v)==self.seals[k] for k,v in self.cache.items()),'交付缓存不一致')
        return name_check(self.root,self.data['dest'])
    def deliver(self,spec,dest,files,guard,log):
        self.spec=deepcopy(spec)
        self.guard24=guard
        self.data.update(files=list(files),dest=dest)
        routes=[]
        try:
            for name in files:
                self.verify()
                log('生成并回读 '+name)
                if name==PACK:
                    self.cache[name]=self.archive()
                    routes.append('ZIP')
                else:
                    body,info=self.generate(Path(name).suffix[1:])
                    if name==SHEET:require(info['sheet']==spec['rows'],'工作簿与核准预览不一致')
                    self.cache[name]=body
                    routes.append(info['engine'])
            hashes=dict(self.seals)
            require(list(hashes)==list(files),'交付范围变化')
            if getattr(self,'on_commit',None):
                self.verify()
                self.on_commit(hashes,routes)
            self.publish()
        except Exception:
            self.conclude('failed')
            raise
        self.data['state']='done'
        self.conclude('ok')
        return hashes,routes

class Mission:
    def __init__(self,root,db,secondary=False,scope=None,clock=time.monotonic,model=completion):
        self.root=Path(root).absolute()
        self.db=db
        self.secondary=secondary
        self.clock=clock
        self.model=model
        self.progress=lambda:None
        self.interrupted=lambda:False
        self.stopping=lambda:False
        self.book=Book(db)
        self.bot=Adapter(self.root,db,secondary,scope=scope,clock=clock)
        self.bot.interrupted=lambda:self.stopping()
        self.reset()
    @property
    def state(self):return self.data['state']
    def reset(self):
        self.bot.reset()
        self.data=dict(state='idle',ticket='',events=[],done=[],steps=[],goal='',message='',origin=0,
                       table=None,documents=[],metrics=[],files=[],dest='',verified=[],window=None,manual=0,saved=0)
        self.p=self.grid=self.groups=self.spec=self.version=self.choice=self.bound=self.receipt=None
        self.pending=[]
        self.inputs={}
        self.expires=0
        self.windows=[]
        self.expected_window=None
        self.window_steps=0
    def view(self):
        return deepcopy(dict(self.data,library=self.book.view()))
    def note(self,msg):
        self.data['events'].append(msg)
        self.data['message']=msg
        self.progress()
    def wait(self,state,msg):
        self.data.update(state=state,ticket=secrets.token_urlsafe(22),message=msg)
        self.deadline=self.clock()+300
    def check(self,m,states):
        require(self.state in states and self.data['ticket'] and m.get('ticket')==self.data['ticket'],'本次确认已失效，不能重复使用')
        require(self.clock()<self.deadline,'确认已过期，请取消后重新开始')
    def live(self):
        require(not self.stopping(),'正在退出，停止后续操作')
        if self.version:require(self.book.get(self.data['origin'])==self.version,'任务技能已变化，请重新选择')
        skill=self.p.get('skill')
        if skill:
            require(skill in signatures(self.bot),'窗口技能已停用或版本改变，请重新规划')
        if self.bound:
            require(self.bound==seal([self.p,self.choice]),'授权范围已改变')
            require(self.clock()<self.expires,'本轮读取已超过 5 分钟，请重新授权')
        for name,h in self.inputs.items():
            if KINDS[Path(name).suffix.lower()]=='web':b=local_page(self.root,name)[1].encode()
            else:b=read_bytes(safe(self.root,name,True))
            require(digest(b)==h,'来源「'+name+'」已经变化，请重新读取并核对')
    def remember(self,values):
        for name,h in values.items():require(self.inputs.setdefault(name,h)==h,'重复读取时来源已变化')
    def prepare(self,m):
        require(self.state in ('idle','failed','done'),'请先完成或取消正在接管的任务')
        self.reset()
        self.data.update(state='running')
        skills=signatures(self.bot)
        if m['cmd']=='reuse':
            k=m.get('id')
            name,self.p,self.version=self.book.reuse(k,self.root,skills)
            self.data.update(goal='复用「'+name+'」',origin=k)
        else:
            goal=m.get('goal')
            self.data.update(goal=goal if type(goal)==str else '')
            self.note('Qwen4 正在选择工具和核对依赖关系')
            self.p=plan(self.root,goal,skills,self.model)
        self.review()
    def review(self):
        p=self.p
        out=p['out']
        steps=['mixed' if n=='sheet' and any(s['kind']=='mixed' for s in p['slots']) else n for n in p['nodes']]
        self.data.update(slots=deepcopy(p['slots']),options=deepcopy(p['options']),steps=steps,gate=p['gate'],
            link=p['link'],linked=bool(p.get('linked') or p['link']),channel=p['channel'],out=out,files=list(FILES[out]),
            group=p['group'],measure=p['measure'],modelOK=p['modelOK'],locked=bool(p['dest']),
            dest=p['dest'] or ('任务交付-'+datetime.now().strftime('%Y%m%d-%H%M%S') if out!='read' else ''))
        if any(not x['options'] for x in p['slots']):
            self.wait('missing','指定材料尚未就绪，请放入工作区后重新查找。不会擅自改用其他文件。')
        else:self.wait('review','请核对目标、步骤和来源。此时尚未读取内容或操作窗口。')
    def authorize(self,m):
        p=self.p
        source=m.get('sources')
        require(type(source)==list and len(source)==len(p['slots']),'请逐项选择来源')
        selected=[]
        for slot,i in zip(p['slots'],source):
            name=pick(slot['options'],i)
            require(safe(self.root,name,True).is_file(),'选择的来源已不可用，请重新查找')
            kind=KINDS[Path(name).suffix.lower()]
            require(slot['kind'] in ('mixed',kind),'来源类型不符')
            selected.append(dict(kind=kind,path=name))
        require(len({a['path'].casefold() for a in selected})==len(selected),'每份来源只能使用一次')
        skill=pick(p['options'],m.get('skill')) if p['options'] else None
        require(p['options'] or m.get('skill') is None,'未计划窗口技能')
        dest=m.get('dest','')
        require((not p['dest'] or dest==p['dest']) and (p['out']!='read' or dest==''),'本次交付目录与计划不符')
        if p['out']!='read':name_check(self.root,dest)
        link=m.get('link','')
        require((link==p['link'] if not p.get('linked') else short(link,80) and not SECRET.search(link)),'链接原文不在本次范围')
        p.update(skill=skill,link=link)
        self.choice=selected
        self.bound=seal([p,selected])
        self.expires=self.clock()+300
        self.pending=graph([a['kind'] for a in selected],p['gate'],skill,p['out'])
        self.data.update(steps=self.pending.copy(),dest=dest,selected=deepcopy(selected),skill=skill,link=link)
        self.note('已授权本轮材料，窗口和交付仍需单独确认')
        self.advance()
    def finish_node(self,msg):
        self.data['done'].append(self.pending.pop(0))
        self.note(msg)
    def table(self):
        if self.p['group']:
            g,v=self.p['group'],self.p['measure']
            names=headings(self.grid)
            require(g in names and v in names,'保存的列名与本次表头不同，请重新规划')
        else:
            names,numeric,g,v=columns(self.data['goal'],self.grid)
            if not g or not v or g==v:
                self.data.update(names=names,numeric=numeric,proposed=[g,v])
                self.wait('columns','无法唯一核对分组列和合计列，请接管选列。已读取的明细会保留。')
                return
        self.apply_columns(g,v)
    def apply_columns(self,g,v):
        result,self.groups=compute(self.grid,g,v)
        self.grid=None
        self.data.update(table=result)
        self.finish_node('按'+g+'分组，'+v+'合计 '+result['total'])
    def advance(self):
        self.data.update(state='running',ticket='')
        while self.pending:
            self.live()
            if self.interrupted():
                self.wait('paused','已停在步骤之间。接管期间不会操作窗口，继续前将核对已读来源。')
                return
            op=self.pending[0]
            if op in ('sheet','web'):
                item=next(x for x in self.choice if x['kind']==op)
                self.note(('工作簿' if op=='sheet' else TYPES[self.p['channel']])+' 读取「'+item['path']+'」')
                self.grid,hashes,engine,visual=read_table(self.root,item,self.p['channel'],self.p['link'])
                self.remember(hashes)
                self.data.update(engine=engine,visual=visual)
                self.finish_node(engine+' 完成取数'+(' · '+visual+' 核验链接' if visual else ''))
            elif op=='table':
                self.table()
                if self.state=='columns':return
            elif op=='gate':
                ok=pass_gate(self.p['gate'],self.data['table']['total'])
                self.data['met']=ok
                self.finish_node('达到条件，继续后续步骤' if ok else '条件未达到，跳过后续工作，只返回核算结果')
                if not ok:
                    self.data.update(omitted=list(self.pending),files=[],dest='')
                    self.pending=['answer']
                    self.data['steps']=self.data['done']+self.pending
            elif op=='doc':
                docs=[a for a in self.choice if a['kind']=='doc']
                path=docs[len(self.data['documents'])]['path']
                self.note('Qwen4 正在比对「'+path+'」的原句编号')
                h,quotes=picks(safe(self.root,path,True))
                self.remember({path:h})
                self.data['documents'].append(dict(source=path,quotes=quotes))
                self.finish_node('已摘录 '+str(len(quotes))+' 条原句')
            elif op=='desktop':return self.find_window()
            else:
                require(op in ('answer','delivery'),'未知的步骤')
                self.spec=report(self.data['table'],self.groups,self.data['metrics'],self.data['documents'])
                self.data['body']=self.spec['body']
                self.finish_node('已核对本次结果')
                self.live()
                if op=='answer':return self.done('只读任务已完成，没有新建文件')
                return self.preview()
    def find_window(self):
        self.live()
        self.bot.reset()
        self.bot.act(dict(cmd='find',kind='desktop',id=self.p['skill']['id']))
        self.windows=self.bot.options[0]
        self.data.update(windows=[t['title'] for t in self.windows],window=None)
        self.wait('window','请选择允许读取控件的窗口。' if self.windows else '未找到已授权软件。请打开或还原目标窗口后重新查找。')
    def inspect(self,i):
        self.live()
        self.bot.act(dict(cmd='inspect',ticket=self.bot.data['ticket'],picks=[i]))
        self.expected_window=self.bot.targets[0]
        self.proof_offset=len(self.data['verified'])
        card=deepcopy(self.bot.data['roles'][0])
        self.data.update(window=card,skipped=self.bot.data['skipped'],remaining=self.bot.data['remaining'])
        self.wait('confirm','请核对入口变化，再确认是否试走。' if card.get('change') else
                  '已核对当前位置。授权后只截取所选窗口，并验证读数。')
    def walk(self,one):
        self.data.update(state='running',ticket='')
        while True:
            self.live()
            if self.interrupted():return self.handoff()
            self.note('核验所选窗口的当前页面与下一步')
            self.bot.act(dict(cmd='step',ticket=self.bot.data['ticket']))
            self.data['verified'][self.proof_offset:]=deepcopy(self.bot.data['verified'])
            if self.bot.state=='verified':
                self.bot.approve()
                values=deepcopy(self.bot.data['results'][0]['values'])
                require([v['name'] for v in values]==self.p['skill']['fields'],'读数与指定字段不匹配')
                self.data['metrics']=[dict(name=x['name'],value=x['value']) for x in values]
                self.finish_node('窗口复核完成，已读取 '+str(len(values))+' 个字段')
                return self.advance()
            require(self.bot.state=='step','未到达可核对的页面')
            self.window_steps+=1
            require(self.window_steps<=12,'本轮窗口步骤过多，请重新规划')
            if one or self.interrupted():return self.handoff()
    def handoff(self):
        self.data['manual']+=1
        completed=len(self.data['verified'])-self.proof_offset
        window=self.data['window']
        window['remaining']=window['remaining'][completed:]
        self.data['remaining']=len(window['remaining'])
        self.data['justDone']=completed
        self.bot.reset()
        self.wait('manual','已交给你操作。请在同一窗口完成需要的导航，点击「重新识别」后会再次核对页面。')
    def recheck(self):
        self.live()
        target=self.expected_window
        self.bot.native.verify(target)
        self.find_window()
        valid=[i for i,x in enumerate(self.windows) if x==target]
        require(len(valid)==1,'原窗口已改变，不能沿用之前的授权')
        self.inspect(valid[0])
    def preview(self):
        self.live()
        try:name_check(self.root,self.data['dest'])
        except Occupied:return self.rename()
        self.receipt=self.result_key()
        self.wait('preview','请核对预览和目录。确认后才会生成文件，所有文件校验通过后一次性交付。')
    def result_key(self):
        d=self.data
        return seal([self.spec,self.inputs,d['files'],d['dest'],d['body'],d['metrics'],d['documents'],d['table']])
    def rename(self):
        self.data['manual']+=1
        self.wait('rename','该目录已被占用，原文件保持不变。请选择新目录，再核对交付预览。')
    def guard_write(self):
        self.live()
        require(not self.interrupted(),'收到接管请求，未继续发布')
        require(self.result_key()==self.receipt and self.data['files']==FILES[self.p['out']],'交付内容已改变，请重新核对')
        require(self.data.get('met',True),'条件未满足，拒绝交付')
    def publish(self):
        self.data.update(state='running',ticket='')
        try:
            self.guard_write()
            job=getattr(self,'delivery_type',Delivery)(self.root,self.db,self.secondary)
            job.on_commit=getattr(self,'on_commit',None)
            job.interrupted=lambda:self.stopping() or self.interrupted()
            h,r=job.deliver(self.spec,self.data['dest'],self.data['files'],self.guard_write,self.note)
        except Occupied:return self.rename()
        except Exception:
            if self.interrupted() and not self.stopping():
                self.preview()
                self.data['message']='生成已中止，没有发布文件。请重新确认或取消。'
                return
            raise
        self.data.update(hashes=h,routes=r)
        self.done('新建成功，已校验全部文件')
    def done(self,msg):
        d=self.data
        d.update(canSave=not d['origin'] and d.get('met',True),message=msg)
        if d['origin']:
            try:
                with self.db:self.db.execute('UPDATE mission_skills24 SET uses=uses+1 WHERE id=?',(d['origin'],))
            except sqlite3.Error:d['events'].append('未能更新复用计数')
        self.wait('done',msg)
    def save(self,name):
        d=self.data
        require(d.get('canSave') and not d['saved'] and d.get('met',True),'本次没有可保存的任务技能')
        if self.p['skill']:require(self.p['skill'] in signatures(self.bot),'窗口技能已发生变化')
        t=d['table'] or {}
        s=dict(kinds=[x['kind'] for x in self.choice],out=self.p['out'],channel=self.p['channel'],gate=self.p['gate'],
               linked=bool(self.p['link']),skill=scope_tag(self.p['skill']),group=t.get('group',''),measure=t.get('measure',''))
        k=self.book.save(name,s)
        d.update(saved=k,canSave=False,ticket='')
    def act(self,m):
        cmd=m.get('cmd')
        if cmd=='clear':self.reset();return
        if cmd=='toggle':
            require(self.state in ('idle','done','failed'),'请先结束当前任务')
            return self.book.toggle(m.get('id'),m.get('active'))
        if cmd in ('start','reuse'):require(self.state in ('idle','done','failed'),'请先完成或取消当前任务')
        else:
            states={'refresh':['missing','review','failed'],'authorize':['review'],'select':['columns'],'resume':['paused'],
              'find':['window','manual','confirm'],'inspect':['window'],'step':['confirm'],'run':['confirm'],
              'take':['confirm'],'recheck':['manual'],'write':['preview'],'rename':['rename'],'save':['done']}
            require(cmd in states,'不支持的接管动作')
            self.check(m,states[cmd])
        if cmd=='save':return self.save(m.get('name'))
        if cmd=='refresh':
            k=self.data['origin'];goal=self.data['goal']
            self.reset()
            m=dict(cmd='reuse',id=k) if k else dict(cmd='start',goal=goal)
            cmd=m['cmd']
        try:
            if cmd in ('start','reuse'):return self.prepare(m)
            if cmd=='authorize':return self.authorize(m)
            if cmd=='select':
                self.live()
                g=pick(self.data['names'],m.get('group'))
                v=pick(self.data['numeric'],m.get('measure'))
                require(g!=v,'请选择两个不同的列')
                self.data['manual']+=1
                self.apply_columns(g,v)
                return self.advance()
            if cmd=='resume':return self.advance()
            if cmd=='find':return self.find_window()
            if cmd=='inspect':return self.inspect(m.get('index'))
            if cmd=='take':return self.handoff()
            if cmd=='recheck':return self.recheck()
            if cmd in ('run','step'):return self.walk(cmd=='step')
            if cmd=='write':return self.publish()
            if cmd=='rename':
                name_check(self.root,m.get('dest'))
                self.data['dest']=m['dest']
                return self.preview()
        except Exception as exc:
            reason=str(exc)[:170] if isinstance(exc,ValueError) else '操作中断，请检查应用与材料'
            if cmd in ('inspect','recheck','step','run') and self.pending and self.pending[0]=='desktop':
                self.bot.reset()
                self.data.update(windows=[],window=None)
                self.wait('window',reason+'。请接管整理页面后重新查找，之前的材料仍需通过复核。')
                return
            if (cmd=='authorize' and not self.bound) or (cmd=='rename' and isinstance(exc,Occupied)):
                self.data['message']=reason
                raise
            self.grid=None
            self.bot.reset()
            self.wait('failed',reason)
            raise
