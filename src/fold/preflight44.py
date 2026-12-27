"""Revalidate rendered Smart artifacts locally before create, including resumed intents."""
import io
import json
from hashlib import sha256
from agent import require, safe
from office_tools import inspect_bytes
from planning import dumps, TEXT
from quality42 import reconcile
import approvals
import operations41 as ops
import reason41
import program53


def matches(data,kind,content):
    if kind in TEXT:
        return content.replace('\r\n','\n').encode()==data
    preview=inspect_bytes(data,kind)
    if preview.get('clipped'):return False
    if kind=='.docx':return preview['text']==content
    if kind=='.pdf':return ''.join(content.split())==''.join(preview['text'].split())
    require(kind=='.xlsx' and len(preview['sheets'])==1 and not preview['sheets'][0]['clipped'],
            '表格须为一个可完整核对的工作表。')
    from openpyxl import load_workbook
    wb=load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
    try:
        sheet,=wb.worksheets
        if len(wb.sheetnames)!=1 or sheet.sheet_state!='visible':return False
        rows=[]
        for cells in sheet.iter_rows(max_row=sheet.max_row or 100,max_col=sheet.max_column or 24):
            if any(c.data_type in ('f','e') for c in cells):return False
            rows.append([c.value for c in cells])
        # OOXML encodes an empty inline string as an empty cell.
        expected=[[None if x=='' else x for x in row] for row in json.loads(content)]
        return reconcile(expected,rows)
    finally:wb.close()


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
    require(reason41.authorize_content(req,content,corpus,reviewed.get('calculated44',False))==content,
            '正文复核失败。')
    require(matches(data,req.kind,content),'实际待写文件与已核对的内容不一致。')
    return receipt
