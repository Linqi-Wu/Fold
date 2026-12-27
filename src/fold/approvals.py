"""Persistent permission gate for file-writing plans submitted by the control center."""
import json,hashlib
from agent import require
from journal import now

def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS center_reviews(
        job INTEGER PRIMARY KEY, ticket TEXT NOT NULL, decision TEXT NOT NULL,
        created TEXT NOT NULL, decided TEXT)""")

def scope(job):
    steps=job['steps']
    result={'goal':job['goal'],'sources':job['sources'],
            'outputs':sorted(t['path'] for t in steps if t['op']=='create'),
            'input':sorted([t['op'],t['path']] for t in steps if t['op'] in ('web','read')),
            'controls':steps[0].get('control'),'skill':steps[0].get('skill'),
            'analysis':[s for s in steps if s['op'] in ('aggregate','analyze','reason')]}
    if any('literal68' in step for step in steps):
        result['literal68']=steps
    return result

def ticket(job):
    bound=scope(job)
    # A fresh report approval belongs to the task whose record was confirmed.
    # Preserve persisted tickets for plans supported before this flow.
    _, marker, reply=job['goal'].rpartition('\n【用户补充】')
    if marker and any((s.get('project56') or {}).get('report66') is True for s in bound['analysis']):
        from record60 import parse
        if parse(reply):
            # Only the stable job ID. The displayed time changes at each step.
            bound['confirmedReport74']=job['id']
    data=json.dumps(bound,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    return hashlib.sha256(data.encode('utf8')).hexdigest()

def stage(w,n):
    job=w.job(n)
    if scope(job)['outputs']:
        w.db.execute('insert into center_reviews values(?,?,?,?,NULL)',(n,ticket(job),'pending',now()))
        w.log(n,0,'auto 等待人工审批，尚未创建文件')

def adopt(w,n):
    # A plan from the console can already have completed steps. Register
    # the remaining writes before the control center runs any of them.
    with w.lock(n):
        j=w.job(n)
        if j['status'] in ('done','cancelled') or w.db.execute('select 1 from center_reviews where job=?',(n,)).fetchone():return False
        marks=w.milestones(n)
        if not any(t['op']=='create' and marks.get(i,{}).get('state')!='done' for i,t in enumerate(j['steps'],1)):return False
        with w.db:
            stage(w,n)
            w.db.execute("update workflows set status='paused',pause=0 where id=?",(n,))
        return True

def check(db,job):
    row=db.execute('select ticket,decision from center_reviews where job=?',(job['id'],)).fetchone()
    if not row:return
    key,state=row
    require(state=='approved','计划未经批准，请先在控制中心查看人工审批。')
    # A threshold can remove every write. The original scope may never grow.
    if any(s['op']=='create' for s in job['steps']):
        require(key==ticket(job),'已审批的目标或来源发生变化，未执行。')

def decide(w,n,token,allow):
    with w.lock(n):
        job=w.job(n)
        require(job['status'] in ('planned','paused'),'任务已启动或已结束')
        require(type(token)==str and token==ticket(job),'计划已变化，请重新查看')
        if allow:w.check(job,w.milestones(n),reviewing=True)
        with w.db:
            row=w.db.execute("update center_reviews set decision=?,decided=? where job=? and decision='pending' and ticket=?",
                    ('approved' if allow else 'rejected',now(),n,token))
            require(row.rowcount==1,'该审批已处理，请勿重复提交')
            w.log(n,0,'auto '+('已人工批准本次计划' if allow else '已拒绝本次计划'))
            if not allow:
                w.db.execute("update workflows set status='cancelled',pause=0,modified=? where id=?",(now(),n))
                w.log(n,0,'cancelled')
