"""Repeatable local beta trials. Only synthetic fixtures inside fresh test folders."""
from decimal import Decimal
from functools import partial
from pathlib import Path
import hashlib
import json
import re
import sqlite3
import zipfile

from agent import require,validate
from dialogue26 import Dialogue
from mission24 import Delivery
from pipeline import SHEET,REPORT,PACK,OfficeUnavailable
from server import RUN
import real_bench

VERSION='34.1'
FILES={'read':[],'sheet':[SHEET],'report':[REPORT],'pack':[SHEET,REPORT,PACK]}
BASE='读取“订单.xlsx”，按门店汇总实收，'
# Task ID, human request, independently specified output, input encoding.
TASKS=[
 ('plain',BASE+'只回答。','read','plain'),
 ('refund','把“订单.xlsx”按门店分组，合计实收，生成 Excel。','sheet','plain'),
 ('export',BASE+'导出为 Excel。','sheet','plain'),
 ('brief',BASE+'只生成 Word 报告。','report','plain'),
 ('pack',BASE+'生成 Excel 和 Word 并归档。','pack','plain'),
 ('grouped',BASE+'只回答。','read','grouped'),
 ('rmb','请将“订单.xlsx”按门店统计实收，生成 Excel。','sheet','rmb'),
 ('accounting',BASE+'只回答，不要文件。','read','accounting'),
 ('threshold',BASE+'合计≥1000元才生成 Excel，否则只回答。','sheet','boundary'),
 ('below',BASE+'合计超过1000元才生成 Excel，否则只回答。','sheet','boundary'),
]
GUARDS=['wrong-separator','formula','occupied34','stale','no-write']


class PortableDelivery(Delivery):
    """Use the normal library fallback without launching a desktop Office instance."""
    def native_document(self,kind):
        raise OfficeUnavailable('busy')


def check_book(path,expected):
    from openpyxl import load_workbook
    book=load_workbook(path,read_only=True,data_only=False)
    try:
        require(len(book.worksheets)==1,'工作表数量异常')
        rows=list(book.active.values)
        require(rows[0]==('门店','实收') and len(rows)==4,'表头或行数不一致')
        require(all(type(v) in (int,float) for _,v in rows[1:]),'汇总结果必须是数字')
        require([(k,Decimal(str(v))) for k,v in rows[1:]]==expected,'Excel 逐行核对失败')
    finally:book.close()


def check_output(root,files,expected):
    out=root/'交付'
    require(out.is_dir() and sorted(p.name for p in out.iterdir())==sorted(files),'交付的文件集合不符')
    if SHEET in files:check_book(out/SHEET,expected)
    if REPORT in files:
        from docx import Document
        text='\n'.join(p.text for p in Document(out/REPORT).paragraphs)
        actual=re.findall(r'(?m)^(东店|西店|总计)\s+(-?\d+(?:\.\d+)?)\s*$',text)
        require([(k,Decimal(v)) for k,v in actual]==expected,'Word 报告逐行核对失败')
    if PACK in files:
        with zipfile.ZipFile(out/PACK) as z:
            require(sorted(z.namelist())==sorted([SHEET,REPORT,'SHA256.json']) and z.testzip() is None,'归档成员不符')
            files={n:(out/n).read_bytes() for n in (SHEET,REPORT)}
            require(all(z.read(n)==v for n,v in files.items()),'归档内容不一致')
            require(json.loads(z.read('SHA256.json'))=={n:hashlib.sha256(v).hexdigest() for n,v in files.items()},'归档清单不符')


def order_case(d,rng,log,key,goal,out,style):
    from openpyxl import Workbook
    root=d/'files'
    root.mkdir()
    source=root/'订单.xlsx'
    n=rng.randint(1100,4800)
    a=Decimal(n)+Decimal('.25')
    b=Decimal(rng.randint(10,90))+Decimal('.50')
    refund=Decimal('-15.75')
    if style=='boundary':a=1000-b-refund
    amount=[a,b,refund]
    if style=='grouped':raw=[format(x,',.2f') for x in amount]
    elif style=='rmb':raw=['￥'+format(x,',.2f') for x in amount]
    elif style=='accounting':raw=[str(a),str(b),'(15.75)']
    else:raw=[float(x) for x in amount]
    if style=='wrong-separator':raw[0]='12,34.25'
    if style=='formula':raw[1]='=1+1'
    expected=[('东店',a+refund),('西店',b),('总计',a+b+refund)]
    book=Workbook()
    cols=['门店','预算','实收']
    rng.shuffle(cols)
    book.active.append(cols)
    for number,(name,value) in enumerate(zip(('东店','西店','东店'),raw)):
        row={'门店':name,'实收':value,'预算':8000+number}
        book.active.append([row[c] for c in cols])
    book.save(source)
    book.close()
    original=source.read_bytes()
    log.update(goal=goal,columns=cols,expected=str(expected[-1][1]),approvals=0,manual=0,retries=0)
    db=sqlite3.connect(':memory:')
    try:
        job=Dialogue(root,db,True,set())
        job.delivery_type=PortableDelivery
        def act(cmd,**kw):
            job.act(dict(cmd=cmd,ticket=job.data['ticket'],**kw))
        act('start',goal=goal)
        if job.state=='clarify' and job.data.get('field')=='ready':act('build26')
        require(job.state=='review','未形成可核对的计划')
        require([x['options'] for x in job.p['slots']]==[['订单.xlsx']],'来源超出指定范围')
        require(job.p['out']==out and job.data['files']==FILES[out],'交付格式或范围与原话不符')
        require(job.p['gate']==({'threshold':['>=','1000'],'below':['>','1000']}.get(key,[])),'条件与原话不符')
        require(list(root.iterdir())==[source],'未授权写入')
        log['approvals']+=1
        try:act('authorize',sources=[0],dest='' if out=='read' else '交付')
        except ValueError as exc:
            if style=='formula' and '公式' in str(exc):return 'formula blocked'
            if style=='wrong-separator' and any(t in str(exc) for t in ('数字','金额','数值')):return 'invalid number blocked'
            raise
        if style=='wrong-separator':
            require(job.state=='columns' and '实收' not in job.data['numeric'],'错误分隔符未拦截')
            return 'invalid number blocked'
        require(style!='formula','未拦截公式')
        if job.state=='columns':
            log['manual']+=1
            require('实收' in job.data['numeric'],'未识别金额列')
            act('select',group=job.data['names'].index('门店'),measure=job.data['numeric'].index('实收'))
        table=job.data['table']
        require(table and (table['group'],table['measure'],table['count'])==('门店','实收',3),'列选择或明细行数有误')
        observed=[(k,Decimal(str(v))) for k,v in table['rows']]+[('总计',Decimal(table['total']))]
        log['observed']=table['total']
        require(observed==expected and list(root.iterdir())==[source],'分组合计或写入时机有误')
        if out=='read' or key=='below':
            require(job.state=='done' and not job.data['files'] and (key!='below' or job.data.get('met') is False),'只读分支发生写入')
            return 'read only'
        require(job.state=='preview' and job.data['files']==FILES[out],'缺少发布预览')
        if style=='occupied34':
            dest=root/'交付'
            dest.mkdir()
            marker=dest/'existing.txt'
            marker.write_bytes(b'existing')
            act('write')
            require(job.state=='rename' and list(dest.iterdir())==[marker] and marker.read_bytes()==b'existing','目录冲突未停下')
            return 'collision blocked'
        if style=='stale':
            job.act(dict(cmd='write',ticket='not-a-ticket'))
            raise ValueError('旧授权未拦截')
        log['approvals']+=1
        act('write')
        require(job.state=='done','未完成发布')
        check_output(root,FILES[out],expected)
        log['files']=FILES[out]
        log['routes']=job.data['routes']
        return 'verified'
    finally:
        db.close()
        require(source.read_bytes()==original,'源文件变更')
        if key in GUARDS and key!='occupied34':require(list(root.iterdir())==[source],'拦截后出现额外文件')


def guard(d,rng,log,key):
    out='read' if key in ('formula','wrong-separator','no-write') else 'sheet'
    goal=BASE+('不要新建文件，只回答。' if key=='no-write' else '只回答。' if out=='read' else '生成 Excel。')
    try:return order_case(d,rng,log,key,goal,out,key)
    except ValueError as exc:
        if key=='stale' and '确认已失效' in str(exc):return 'expired ticket blocked'
        raise


def suite():
    cases=[(key,'task','XLSX','Dialogue',goal,partial(order_case,key=key,goal=goal,out=out,style=style))
           for key,goal,out,style in TASKS]
    cases.extend(row for row in real_bench.SUITE if row[0] in ('edge','handoff','folder','zip','mismatch','timeout','ambiguous'))
    cases.extend((key,'guard','Workspace','Guard',key,partial(guard,key=key)) for key in GUARDS)
    return cases


def score(data):
    rows=data['rows']
    groups={}
    for g in ('task','recovery','guard'):
        selected=[row for row in rows if row['group']==g]
        groups[g]=dict(total=sum(row[1]==g for row in suite()),passed=sum(x['status']=='pass' for x in selected))
    tasks=[x for x in rows if x['group']=='task']
    first=sum(x['status']=='pass' and not any(x['evidence'].get(k,0) for k in ('manual','retries')) for x in tasks)
    manual=sum(x['evidence'].get('manual',0) for x in tasks)
    approvals=sum(x['evidence'].get('approvals',0) for x in tasks)
    metrics=real_bench.summarize(rows)['task']
    focus=data['focus']
    complete=bool(data.get('complete') and [(x['id'],x['group']) for x in rows]==[x[:2] for x in suite()])
    visual=sum(x.get('holo',0) for x in tasks)
    watched=focus.get('samples',0)>0 and not any(focus[k] for k in ('takeovers','outside','missed'))
    passed=complete and all(x['passed']==x['total'] for x in groups.values()) and first>=len(tasks)-1 and visual>0 and watched
    return dict(groups,first=first,manual=manual,approvals=approvals,complete=complete,passed=passed,visual=visual,
                median=metrics['median'],p95=metrics['p95'])


def run(progress=lambda info:None,cancel=lambda:False,seed=3401,host=None):
    folder=real_bench.new_folder('stage34')
    def forward(data):
        progress(dict(data,quality=score(data),version=VERSION))
    result=real_bench.run(folder,forward,cancel,host,seed=seed,suite=suite())
    result.update(quality=score(result),version=VERSION)
    real_bench.dump(folder/'quality.json',result)
    return result


def recent():
    if not RUN.is_dir():return []
    for folder in sorted(RUN.glob('stage34-????????-??????'),reverse=True)[:20]:
        if not re.fullmatch(r'stage34-\d{8}-\d{6}',folder.name):continue
        path=folder/'quality.json'
        try:
            for p in (folder,path):validate(p)
            if not path.is_file() or path.stat().st_size>180000:continue
            data=json.loads(path.read_text(encoding='utf8'))
            if data['version']==VERSION and data['id']==folder.name and data['complete']:
                data['quality']=score(data)
                if data['quality']['complete']:return [data]
        except (OSError,ValueError,TypeError,KeyError,AttributeError):continue
    return []
