"""Execute a reviewed timetable through an isolated stage 17 conductor."""
from agent import require
from pipeline import OUTPUTS,digest
from recovery import RecoveryConductor
from scheduler import spec,instruction,gate
import qwen

class TimedFlow(RecoveryConductor):
    def start_browser(self,loader,source,link,channel):
        return loader(self.root,source,link,link,True,channel=channel,table=True,expected_target=self.scope['follow'])
    def verify_scope(self):
        s=self.scope
        d=self.data
        require(d['source']==s['source'] and d['link']==s['link'] and not d['desktop'] and not d['skill']
            and not d['title'] and not d['route'] and d['delivery']==s['out'] and d['files']==OUTPUTS[s['out']]
            and d['dest']==self.output and (s['source'].lower().endswith('.xlsx') or d['channel']=='chrome'),
            '模型计划与授权范围不一致，已停止')
    def publish(self):
        self.verify_scope()
        self.verify()
        self.queue.seal(self.run_id,{k:digest(v) for k,v in self.cache.items()})
        super().publish()

def execute(q,i,load,stop,secondary=False):
    row=q.claim(i,load())
    if not row:return
    s,dest=row
    deferred=''
    evidence={}
    def interrupted():
        nonlocal deferred
        if stop() or not q.active(i):return True
        deferred=deferred or gate(s,load())
        return bool(deferred)
    try:
        require(spec(q.root,s,q.db)==s,'调度范围已失效')
        if s['mode']=='flow':
            from studio19 import automatic
            evidence=automatic(q,i,s,dest,interrupted,secondary)
            note=f"工作流已交付 · {len(s['plan']['items'])} 份材料 · {len(evidence['hashes'])} 个文件"
            with q.db:q.finish(i,'done',note,evidence)
            return
        flow=TimedFlow(q.root,q.db,secondary)
        flow.scope=s
        flow.output=dest
        flow.queue=q
        flow.run_id=i
        flow.interrupted=interrupted
        def report():
            step={'planning16':'正在规划','reading':'正在核对来源和列名','writing':'正在生成并回读交付文件'}
            if flow.data['state'] in step:q.progress(i,step[flow.data['state']])
        flow.progress=report
        flow.live()
        flow.act(dict(cmd='plan16',goal=instruction(s,dest)))
        d=flow.data
        require(d['state']=='plan16','未生成可核对的计划')
        evidence=dict(model=qwen.display_name(),steps=d['planSteps'])
        if s['mode']=='plan':
            state='review'
            note=' → '.join(d['planSteps'])+'。确认时将按当前工作区重新规划。'
        else:
            flow.verify_scope()
            flow.live()
            flow.act(dict(cmd='authorize16',ticket=d['ticket'],allowSwitch=False))
            flow.verify_scope()
            require(d['state']=='preview' and d['fields']==[s['group'],s['measure']],'列名不匹配或有歧义，未新建文件')
            require(not s['link'] or (d['web']==s['follow'] and d.get('visual')),'链接未核验')
            flow.live()
            flow.act(dict(cmd='write',ticket=d['ticket']))
            require(d['state']=='done','交付未完成，请核对目标和来源')
            state='done'
            evidence.update(visual=d.get('visual',''),engines=[r['engine'] for r in d['routes']],hashes=d['checksums'])
            note='已新建并回读 '+str(len(d['files']))+' 个文件 · '+' / '.join(evidence['engines'])
    except Exception as exc:
        # No retries after a publication marker, even if commit status is unclear.
        if stop() or deferred:
            with q.db as db:
                if db.execute("""UPDATE ticks SET state='waiting',note=? WHERE id=? AND state='running' AND attempts<3""",
                    (deferred or '等待下次启动',i)).rowcount:return
        state='failed'
        note=('多次中断，请检查负载或交付状态 · '+deferred if deferred else
              '已停止 · '+(str(exc)[:140] if isinstance(exc,ValueError) else '请检查本地模型、来源和交付目录'))
    with q.db:q.finish(i,state,note,evidence)
