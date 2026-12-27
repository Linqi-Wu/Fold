"""Resume only verified mission boundaries, never a saved UI action or authorization."""
from copy import deepcopy
from pathlib import Path
from agent import require,safe,validate
from checkpoint25 import Ledger
from mission24 import Mission,seal,graph,FILES,KINDS,digest,read_bytes

PLAN_KEYS='goal origin steps gate link channel out files dest group measure modelOK'.split()
WORK_KEYS=PLAN_KEYS+' done manual table documents selected skill engine visual met omitted names numeric proposed'.split()
STABLE=('review','missing','columns','paused','window','confirm','manual','preview','rename')

class Resumable(Mission):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.ledger=Ledger(self.root,self.db)
        self.detach()

    def detach(self):
        self.key=None
        self.rev=0
        self.phase=''
        self.reset()

    def view(self):
        d=super().view()
        d.update(current=self.key,revision=self.rev,checkpoint=self.phase,
                 waiting=[x for x in self.ledger.items() if x['id']!=self.key])
        return d

    def put(self,phase,value=None):
        self.key,self.rev=self.ledger.put(self.key,self.rev,phase,value)
        self.phase=phase

    def checkpoint(self,commit=None):
        plan=self.choice is None
        keys=PLAN_KEYS if plan else WORK_KEYS
        d={k:deepcopy(self.data[k]) for k in keys if k in self.data}
        d.setdefault('done',[])
        point=dict(data=d,version=self.version)
        if plan:
            self.put('plan',point)
            return
        # Never trust a remembered handle, desktop value, preview or command queue.
        # A negative gate may be interrupted between deciding and editing the graph.
        d['done']=[k for k in d['done'] if k not in ('desktop','delivery','answer')]
        if d.get('met') is False:
            if 'omitted' not in d:d['omitted']=d['steps'][len(d['done']):]
            d.update(steps=d['done']+['answer'],files=[],dest='')
        p={k:v for k,v in self.p.items() if k not in ('slots','options')}
        point.update(plan=p,inputs=self.inputs,groups=self.groups,grid=self.grid,
                     choosing=self.state=='columns',commit=commit)
        self.put('publishing' if commit else 'work',point)

    def wait(self,state,msg):
        super().wait(state,msg)
        if state in STABLE and self.phase!='publishing':
            self.checkpoint()

    def note(self,msg):
        if self.bound and self.phase!='publishing':self.checkpoint()
        super().note(msg)

    def live(self):
        if self.key:self.ledger.verify(self.key,self.rev)
        super().live()

    def check(self,m,states):
        if self.state in states and self.clock()>=self.deadline and self.key:
            raise ValueError('确认已过期，请暂存后重新打开任务并授权')
        super().check(m,states)

    def on_commit(self,hashes,routes):
        self.guard_write()
        self.checkpoint(dict(hashes=hashes,routes=routes))

    def done(self,msg):
        self.put('done')
        self.key=None
        self.rev=0
        super().done(msg)

    def choose(self,m):
        require(self.state in ('idle','done','failed') and not self.key,'请先暂存或结束当前任务')
        k,r=m.get('id'),m.get('rev')
        phase,t,point=self.ledger.get(k,r)
        self.detach()
        self.key,self.rev,self.phase=k,r,phase
        saved=point['data']
        self.data.update({a:saved[a] for a in PLAN_KEYS+['done','skill','selected','omitted'] if a in saved})
        self.data.update(stamp=t[:19].replace('T',' '),checks=list(point.get('inputs',{})))
        msg={'plan':'尚未授权材料。重新生成候选后，请核对并选择来源。',
             'work':'确认后复核已读材料和技能版本，继续未完成的步骤。窗口需重新选择和授权，交付前会再次预览。',
             'publishing':'上次交付时退出。只核对原目录、文件清单和内容，不再生成文件。'}[phase]
        self.wait('restore',msg)

    def reconcile(self,point):
        d=point['data']
        proof=point['commit']
        validate(self.root)
        path=safe(self.root,d['dest'],True)
        msg='原目录或文件与交付记录不符，请人工核查。不会覆盖或重复生成。'
        files=d['files']
        require(files and files==FILES[d['out']] and set(proof['hashes'])==set(files),msg)
        require(path.parent==self.root and path.is_dir() and {f.name for f in path.iterdir()}==set(files),msg)
        for name in files:
            f=safe(path,name,True)
            require(f.is_file() and digest(read_bytes(f))==proof['hashes'][name],msg)
        self.put('done')
        self.key=None
        self.rev=0
        self.data.update(hashes=proof['hashes'],routes=proof['routes'],done=d['steps'],canSave=False)
        self.wait('done','原交付文件与记录全部一致，已补记完成。本次没有新建文件。')

    def replan(self):
        origin=self.data['origin']
        goal=self.data['goal']
        self.reset()
        self.prepare(dict(cmd='reuse',id=origin) if origin else dict(cmd='start',goal=goal))

    def restore(self,m):
        self.check(m,['restore'])
        phase,t,point=self.ledger.get(self.key,self.rev)
        require(phase==self.phase and not self.stopping(),'任务已变化或正在退出')
        self.data.update(state='running',ticket='')
        if phase=='publishing':return self.reconcile(point)
        self.version=tuple(point['version']) if point['version'] else None
        if self.version:require(self.version==self.book.get(self.data['origin']),'任务技能已变化，请重新规划')
        if phase=='plan':return self.replan()
        d=point['data']
        self.p=point['plan']
        self.choice=d['selected']
        self.inputs=point['inputs']
        self.grid=point['grid']
        self.groups=point['groups']
        order=graph([item['kind'] for item in self.choice],self.p['gate'],self.p['skill'],self.p['out'])
        if d.get('met') is False:
            order=order[:order.index('gate')+1]+['answer']
        require(d['steps']==order and d['done']==order[:len(d['done'])] and len(d['done'])<len(order),'断点步骤不一致')
        self.pending=order[len(d['done']):]
        self.bound=seal([self.p,self.choice])
        self.expires=self.clock()+300
        validate(self.root)
        for item in self.choice:
            f=safe(self.root,item['path'],True)
            require(f.is_file() and KINDS.get(f.suffix.lower())==item['kind'],'原材料缺失或类型改变，请重新规划')
        self.live()
        self.data.update(d)
        self.note('已复核 '+str(len(self.inputs))+' 份来源，沿用 '+str(len(d['done']))+' 个已完成步骤')
        if point['choosing']:
            require(self.pending[0]=='table' and self.grid,'选列进度不完整')
            return self.wait('columns','原明细已核对，请指定分组列与合计列。')
        return self.advance()

    def act(self,m):
        cmd=m.get('cmd')
        if cmd=='open25':return self.choose(m)
        if cmd=='list25':
            require(not self.key,'请先暂存当前任务')
            return self.detach()
        if cmd=='park':
            require(self.key and self.data['ticket'] and self.data['ticket']==m.get('ticket'),'当前任务已变化')
            # Already committed at the last safe boundary. A failed or stale session
            # must not replace a valid checkpoint just because its window was closed.
            return self.detach()
        if cmd=='clear':
            if self.key:
                require(self.data['ticket'] and m.get('ticket')==self.data['ticket'],'当前任务已变化')
                self.put('cancelled')
            return self.detach()
        if self.phase=='publishing':
            require(cmd=='continue25' and self.state=='restore','请返回待续任务核对交付，不可重新生成')
        if cmd in ('start','reuse','toggle'):
            require(not self.key,'请先暂存或结束当前任务')
            if cmd!='toggle':self.phase=''
        if cmd=='continue25':
            self.check(m,['restore'])
            try:return self.restore(m)
            except Exception as e:
                self.bot.reset()
                self.wait('failed',str(e)[:160] if isinstance(e,ValueError) else '环境复核失败，请检查材料与应用')
                raise
        if self.key:self.ledger.verify(self.key,self.rev)
        try:
            result=super().act(m)
        except Exception:
            if self.phase=='publishing':
                self.wait('failed','交付状态待核对。请从待续任务打开原记录，避免重复生成。')
            raise
        if self.phase=='publishing':
            self.wait('failed','交付状态待核对。请从待续任务打开原记录，避免重复生成。')
        return result
