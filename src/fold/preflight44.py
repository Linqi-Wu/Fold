"""Revalidate rendered Smart artifacts locally before create, including resumed intents."""
from contextlib import contextmanager, ExitStack
import json
from hashlib import sha256
import stat
from agent import require, safe
from office_tools import inspect_bytes, sheet_matches
from planning import dumps, TEXT
import approvals
import operations41 as ops
import reason41
import program53


@contextmanager
def hold_sources(w,job,i,path,data):
    """Pin each agreement source until the exclusive write reaches disk.

    Windows rejects conflicting writers and replacements while these handles
    are held. Revalidate the approval and bytes *after* acquiring them all.
    No handle remains open while waiting for the user or a model.
    """
    if i < 2 or 'recordSchema' not in job['steps'][i-2]:
        yield
        return
    import verify72
    n=job['id']
    with verify72.bound_folder(w.root), ExitStack() as held:
        for name in job['sources']:
            source=safe(w.root,name)
            require(not source.stat().st_file_attributes & (
                stat.FILE_ATTRIBUTE_HIDDEN|stat.FILE_ATTRIBUTE_SYSTEM),
                '原件属性已变化，停止写入。')
            held.enter_context(verify72.bound_input(source,verify72._identity(source)))
        current=w.job(n)
        require(all(current[k]==job[k] for k in ('goal','steps','sources')),
                '审批范围已变化，停止写入。')
        verify(w,n,i,path,data,commit=True)
        yield


def matches(data,kind,content):
    if kind in TEXT:
        return content.replace('\r\n','\n').encode()==data
    if kind=='.xlsx':return sheet_matches(data,json.loads(content))
    preview=inspect_bytes(data,kind)
    if preview.get('clipped'):return False
    if kind=='.docx':return preview['text']==content
    if kind=='.pdf':return ''.join(content.split())==''.join(preview['text'].split())
    return False


def verify(w,n,i,p,data,*,commit=False):
    job=w.job(n)
    step=job['steps'][i-1]
    marks=w.milestones(n)
    w.check(job,marks)
    token=approvals.ticket(job)
    decision=w.db.execute('select ticket,decision,decided from center_reviews where job=?',(n,)).fetchone()
    require(decision and decision[:2]==(token,'approved') and decision[2],'缺少有效的本次人工批准。')
    require(step['op']=='create' and step.get('verified41') and p==safe(w.root,step['path'],True)
            and not job['pause'] and job['status']=='running','任务状态或文件位置已改变。')
    content=reason41.verify_delivery(w,job,marks)
    reviewed=marks[i-1]['result']
    req=reason41.Request.from_step(job,job['steps'][i-2])
    inputs={k:marks[k] for k in range(1,i-1)}
    require(all(m['state']=='done' and m['hash']==job['sources'][job['steps'][k-1]['path']]
                for k,m in inputs.items()),'材料记录有变。')
    evidence=w.evidence(job,inputs)
    corpus=ops.collect(job['goal'],evidence)
    fingerprint=sha256(dumps(evidence).encode()).hexdigest()
    require(fingerprint==reviewed.get('evidence44'),'材料与复核时不一致，请重新发起任务。')
    receipt=sha256(dumps([n,i,decision,reviewed['plan'],fingerprint,reviewed['digest'],
                          sha256(data).hexdigest()]).encode()).hexdigest()
    if reviewed['kind']=='sheet53' or 'program53' in reviewed:
        require(reviewed['kind']=='sheet53' and req.kind=='.xlsx','表格计划类型不符。')
        program53.replay(req,corpus,reviewed.get('program53'),content)
        receipt=sha256(dumps([receipt,reviewed['program53']]).encode()).hexdigest()
    if 'proof55' in reviewed:
        receipt=sha256(dumps([receipt,reviewed['proof55']]).encode()).hexdigest()
    if 'proof56' in reviewed:
        receipt=sha256(dumps([receipt,reviewed['proof56']]).encode()).hexdigest()
    if commit:
        saved=marks[i]
        require(saved['state']=='intent' and saved['result']=={'preflight44':receipt},
                '待写内容或批准记录已变化，请重新发起任务。')
    # verify_delivery already rebuilt the complete per-file projection from raw lines.
    exact=None if 'project56' in job['steps'][i-2] else ops.exact(req.goal,corpus,req.kind)
    if exact:
        method,expected=exact
        require(method==reviewed['kind'] and
                reason41.authorize_content(req,expected,corpus,True)==content,'独立复算与待写内容不符。')
    elif 'project56' not in job['steps'][i-2]:
        require(reviewed['kind'] in ('reviewed','corrected','sheet53'),'原先的核算结果已无法复现。')
    if req.kind=='.xlsx':
        reason41.ledger52.verify(req,corpus,json.loads(content))
    require(reason41.authorize_content(req,content,corpus,reviewed.get('calculated44',False),
                                       record_schema=job['steps'][i-2].get('recordSchema'))==content,
            '正文复核失败。')
    require(matches(data,req.kind,content),'实际待写文件与已核对的内容不一致。')
    return receipt
