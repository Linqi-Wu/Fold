"""Reproducible native-app evaluations. No personal workspace or persistent agent memory."""
from collections import Counter
from datetime import datetime
import re,time,secrets,json
from agent import validate,require
from server import HERE,RUN
from scheduler import sample_load,gate,GAMES
from real_bench import Focus,dump,new_folder
import secondary_screen as screens
from holo import vision,MODEL as HOLO
import qwen
from practice_cases23 import (CASES,INDEX,DRIFT,GOALS,G,M,Blocked,old,fixture,exercise,
                              HeaderReview,HeaderConflict,encoded,digest)
from headers23 import PROMPT,request,answer_for
from planning import dumps

SCHEMA=1
RELEASE='23.1'
CAUSE={
 'strict':('原文匹配失败','复用组合时选择允许表头排版变化，逐列核对预览。'),
 'clarify':('需要选列','明确写出分组列和金额列，再核对数据类型。'),
 'headers':('表头未匹配','检查重复列、计量单位和原组合要求，再重新编排。'),
 'review':('模型复核分歧','保留原文，核对列名与单位，避免自动替换。'),
 'fallback':('未走原生 Office','检查占用与安装状态。文档库输出不计原生通过。'),
 'visual':('页面取数未通过','核对链接文字、唯一性、视觉定位与批号格式。'),
 'plan':('计划不一致','核对来源名、链接、交付范围与模型输出。'),
 'columns':('取数或选列失败','检查目标页、数字列与分组要求。'),
 'word':('凭证生成失败','核对 Word 可用性与 PDF 文字层。'),
 'office':('交付中断','核对 Office 进程、授权期限与新建目录。'),
 'verify':('回读不一致','逐项对照来源、分组合计、正文与归档清单。'),
 'guard':('保护检查失败','暂停使用相关路径，检查写入前的校验。'),
 'environment':('环境未就绪','关闭占用中的 Office 后复测，检查模型服务与本地应用。'),
 'runtime':('运行异常','核对本机服务和软件状态，按相同种子复测。')}

def build_id():
    files=('practice23','practice_cases23','headers23','pipeline','recovery','orchestration','qwen',
           'web_tools','real_cases','pipeline_docs','office_worker','grounding','agent','holo')
    return digest(encoded([digest((HERE/(k+'.py')).read_bytes()) for k in files]))[:10]

def summary(rows):
    def group(items):
        actual=[r for r in items if r['status']!='skip']
        passed=sum(r['status']=='pass' for r in actual)
        count=len(actual)
        result=dict(tested=count,passed=passed,skipped=len(items)-count,
             rate=round(100*passed/count,1) if count else None,
             mean=round(sum(r['seconds'] for r in actual)/count,3) if count else None)
        for k in ('qwen','holo','interventions','approvals'):result[k]=sum(r[k] for r in actual)
        return result
    return dict(tasks=group([r for r in rows if r['level']]),guards=group([r for r in rows if not r['level']]),
        levels=[group([r for r in rows if r['level']==i]) for i in range(1,4)],
        problems=dict(Counter(r['cause'] for r in rows if r['cause'])))

def compatible(a,b):
    return all(a[k]==b[k] for k in ('schema','seed','qwen','holo','context'))

def compare(a,b):
    if not b or not a['complete'] or not b['complete'] or not compatible(a,b):return None
    before={r['id']:r for r in b['rows']}
    result=dict(id=b['id'],release=b['release'],build=b['build'],policy=b['policy'],
                improved=[],regressed=[],excluded=[],stable=0,prior=0,now=0,matched=0,guards=[])
    for row in a['rows']:
        key=row['id']
        last=before[key]
        if ('skip' in (last['status'],row['status']) or
            row['evidence'].get('inputHash')!=last['evidence'].get('inputHash')):
            result['excluded'].append(key)
            continue
        ok,was=row['status']=='pass',last['status']=='pass'
        if not row['level']:
            if was and not ok:result['guards'].append(key)
            continue
        result['matched']+=1
        result['prior']+=int(was)
        result['now']+=int(ok)
        if ok==was:result['stable']+=1
        else:result['improved' if ok else 'regressed'].append(key)
    return result

def inspect_row(key,d,seed,adaptive):
    _,level,app,label=INDEX[key]
    log=dict(step='runtime',interventions=0,approvals=0)
    then=time.monotonic()
    start=vision.calls
    reason=''
    with qwen.measure_requests() as counts:
        try:
            detail=exercise(d,key,seed,adaptive,log)
            status='pass'
        except old.Skip:
            status,reason='skip','environment'
        except Exception as exc:
            status='fail'
            if isinstance(exc,HeaderReview):
                reason='review'
                log['interventions']+=1
            elif isinstance(exc,HeaderConflict):reason='headers'
            elif isinstance(exc,Blocked):reason=exc.code
            elif not level:reason='guard'
            elif isinstance(exc,(ConnectionError,TimeoutError,RuntimeError)):reason='runtime'
            else:reason=log['step']
            log['exception']=type(exc).__name__
            if isinstance(exc,ValueError) and type(exc) is ValueError:
                log['check']=str(exc)[:115]
    if reason:detail=CAUSE[reason][0]
    return dict(id=key,level=level,app=app,label=label,status=status,detail=detail,
        seconds=round(time.monotonic()-then,3),qwen=counts['qwen'],holo=vision.calls-start,
        interventions=log.pop('interventions'),approvals=log.pop('approvals'),cause=reason,
        advice=CAUSE[reason][1] if reason else '',evidence=log)

def eligible(record):
    return record['complete'] and not record['focus']['outside'] and record['focus']['samples']>0

def candidates(data,history):
    # Only synthesize labels from independent fixture definitions. Never train on
    # stored free text, model output, intervention records, or guard cases.
    if not eligible(data) or data['policy']!='adapt':return []
    samples=[]
    for item in data['rows']:
        key=item['id']
        if key not in DRIFT or item['cause']!='review' or item['status']!='fail':continue
        names,_,_,g,m=fixture(data['seed'],key)
        if item['evidence'].get('headers')!=names or not item['qwen']:continue
        for prior in history:
            if (not eligible(prior) or prior['seed']==data['seed'] or prior['policy']!='adapt' or
                any(data[k]!=prior[k] for k in ('qwen','context','schema','build'))):continue
            prev=next((x for x in prior['rows'] if x['id']==key),None)
            old_names=fixture(prior['seed'],key)[0]
            if (not prev or prev['status']!='fail' or prev['cause']!='review' or not prev['qwen'] or
                prev['evidence'].get('headers')!=old_names or old_names==names):continue
            samples.append(dict(case=key,sources=[prior['id'],data['id']],review='待人工复核',train=False,
                messages=[dict(role='system',content=PROMPT),dict(role='user',content=dumps(request(names,G,M))),
                          dict(role='assistant',content=dumps(answer_for(names,g,m)))]))
            break
    return samples

def checked(data,name):
    if type(data.get('started'))!=str or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}',data['started']):return False
    if not all(type(data['focus'][k])==int and 0<=data['focus'][k]<10**9 for k in ('samples','outside','takeovers','missed')):return False
    if type(data.get('rows'))!=list or len(data['rows'])!=len(CASES):return False
    if not (data['schema']==SCHEMA and data['id']==name and data['complete'] is True and
         type(data['seed']) is int and 0<=data['seed']<2**32 and data['policy'] in ('adapt','strict')
         and data['qwen']==qwen.MODEL and data['holo']==vision.model and type(data['context']) is int
         and re.fullmatch(r'\d+\.\d+',data['release']) and re.fullmatch(r'[a-f0-9]{10}',data['build'])
         and [r['id'] for r in data['rows']]==list(INDEX) and eligible(data)):return False
    for r in data['rows']:
        if (r['status'] not in ('skip','pass','fail') or
            (r['cause'] not in CAUSE if r['status']!='pass' else r['cause']!='') or
            type(r['evidence'])!=dict or type(r['seconds']) not in (int,float) or not 0<=r['seconds']<86400 or
            any(type(r[k])!=int or not 0<=r[k]<1000 for k in ('holo','qwen','approvals','interventions'))):return False
        _,r['level'],r['app'],r['label']=INDEX[r['id']]
        r['advice']=CAUSE[r['cause']][1] if r['cause'] else ''
    data['summary']=summary(data['rows'])
    data.update(active='',stopped='',total=len(CASES))
    return True

def history():
    recent=[]
    if not RUN.is_dir():return []
    validate(RUN)
    for d in sorted(RUN.glob('stage23-????????-??????'),reverse=True):
        if not re.fullmatch(r'stage23-[0-9]{8}-[0-9]{6}',d.name):continue
        try:
            p=d/'practice'/'report.json'
            for path in [d,p.parent,p]:validate(path)
            if not p.is_file() or p.stat().st_size>125000:continue
            data=json.loads(p.read_text(encoding='utf8'),parse_constant=lambda x:None)
            if not checked(data,d.name):continue
            recent.append(data)
            if len(recent)>=20:break
        except (ValueError,KeyError,TypeError,AttributeError,OSError,RecursionError,OverflowError):continue
    return recent

def decorate(data,past):
    prior=next((s for s in past if compatible(data,s)),None)
    version=next((s for s in past if compatible(data,s) and s['policy']==data['policy'] and s['build']!=data['build']),None)
    data.update(comparison=compare(data,prior),previousBuild=compare(data,version),samples=candidates(data,past))
    return data

def latest():
    past=history()
    return decorate(past[0],past[1:]) if past else None

def preflight():
    screen=screens.target()
    screens.box(screen,1320,680)
    why=gate(dict(game='',cpu=90,ram=93),sample_load())
    require(not why,why+'，暂不启动实战评测')
    return screen

def run(policy='adapt',repeat='',progress=lambda d:None,cancel=lambda:False,host=None,folder=None):
    screen=preflight()
    require(policy in ('adapt','strict') and type(repeat)==str,'评测参数错误')
    past=history()
    if repeat:
        require(past and past[0]['id']==repeat,'上轮记录已变化，请刷新后重试')
        seed=past[0]['seed']
    else:seed=secrets.randbits(32)
    context=qwen.api('/props',timeout=8)['default_generation_settings']['n_ctx']
    if repeat:require(context==past[0]['context'],'上下文已变化，请使用新材料')
    d=folder if folder is not None else new_folder('stage23')
    require(d.parent==RUN and re.fullmatch(r'stage23-[0-9]{8}-[0-9]{6}',d.name),'仅在独立评测目录运行')
    validate(RUN);validate(d)
    output=d/'practice'
    output.mkdir()
    rows=[]
    data=dict(schema=SCHEMA,release=RELEASE,build=build_id(),policy=policy,context=context,id=d.name,seed=seed,
        started=datetime.now().isoformat(timespec='seconds'),qwen=qwen.MODEL,holo=vision.model,rows=rows,total=len(CASES),
        screen=screen['Device'],complete=False,comparison=None,samples=[],active='',stopped='')
    then=time.monotonic()
    with Focus(host) as focus:
        for key,level,app,label in CASES:
            if cancel():data['stopped']='已停止';break
            try:changed=screens.target()!=screen
            except RuntimeError:changed=True
            if changed or focus.stats['outside']:data['stopped']='副屏状态改变';break
            if sample_load()[0] & GAMES:data['stopped']='检测到游戏运行';break
            data.update(active=app+' · '+label,summary=summary(rows),focus=focus.stats.copy())
            progress(data)
            case=output/key
            case.mkdir()
            row=inspect_row(key,case,seed,policy=='adapt')
            rows.append(row)
            dump(case/'evidence.json',row)
    data.update(active='',complete=len(rows)==len(CASES) and not focus.stats['outside'],
                summary=summary(rows),elapsed=round(time.monotonic()-then,2),focus=focus.stats)
    if eligible(data):decorate(data,past)
    with (output/'review.jsonl').open('x',encoding='utf8') as f:
        for v in data['samples']:f.write(dumps(v)+'\n')
    dump(output/'report.json',data)
    progress(data)
    return data
