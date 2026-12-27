"""Secondary-display benchmark, independent of the user's journal and workspace."""
from datetime import datetime
from pathlib import Path
from functools import partial
from statistics import median
from math import ceil
import json,os,random,re,secrets,time,threading,traceback,subprocess,sys
import psutil,win32gui,win32process
from agent import validate
from server import RUN,HERE,PORT
import secondary_screen
import qwen
from holo import vision
import real_cases as cases

SCHEMA=1
def wps(d,rng,log):
    paths=[Path(os.environ[k])/'Kingsoft'/'WPS Office' for k in ('LOCALAPPDATA','ProgramFiles','ProgramFiles(x86)') if k in os.environ]
    installed=any(p.is_dir() for p in paths)
    raise cases.Skip('发现 WPS 目录，尚无可隔离的原生适配' if installed else '未检测到 WPS 安装目录，未测原生软件')

# ID, group, application, execution surface, task, runner
SUITE=[
 ('edge','task','Edge','无头浏览器','视觉跳转并提取批号',cases.browser),
 ('chrome','task','Chrome','无头浏览器','换浏览器与布局提取批号',partial(cases.browser,engine='Chrome')),
 ('handoff','task','Edge → DOCX','浏览器与文档库','从目标页生成 Word 文件',partial(cases.browser,write=True)),
 ('folder','task','Windows Shell','副屏原生视图','排除草稿，选中最新终稿',cases.shell_case),
 ('zip','task','Windows tar','系统命令行','筛选 ZIP 并读取指定条目',cases.archive),
 ('excel','task','Excel','后台 COM','异序表头分组合计',partial(cases.sheet,kind='sum')),
 ('docx','task','Word','后台 COM','新建 DOCX 并核对正文',partial(cases.word,ext='docx')),
 ('pdf','task','Word','后台 COM','导出 PDF 并复核文字层',partial(cases.word,ext='pdf')),
 ('mixed','task','Excel → Word','后台 COM','合并明细，核对两种交付物',partial(cases.sheet,kind='mixed')),
 ('wps','task','WPS','环境检查','原生办公兼容性',wps),
 ('mismatch','recovery','数值异常','注入故障','拒绝错误合计并复用备用路径',partial(cases.recovery,mode='mismatch')),
 ('timeout','recovery','接口超时','注入故障','切换计算方式并核对结果',partial(cases.recovery,mode='timeout')),
 ('ambiguous','guard','同名链接','无头浏览器','点击前拦截歧义',cases.duplicate),
 ('collision','guard','目标占用','工作流','计划后出现同名文件',partial(cases.sheet,kind='collision'))]

def summarize(rows):
    groups={}
    for key in ('task','recovery','guard'):
        chosen=[x for x in rows if x['group']==key]
        ran=[x for x in chosen if x['status'] in ('pass','fail')]
        groups[key]=dict(passed=sum(x['status']=='pass' for x in ran),tested=len(ran),skips=sum(x['status']=='skip' for x in chosen))
        if key=='task':
            times=sorted(x['seconds'] for x in ran)
            groups[key].update(first=sum(x['status']=='pass' and not x['evidence'].get('retries') for x in ran),
                median=round(median(times),2) if times else None,p95=times[ceil(len(times)*.95)-1] if times else None)
    return groups

class Focus:
    """Count entries into test-owned foreground windows. No user window titles, keys or mouse data."""
    def __init__(self,host=None):
        self.pids={os.getpid()}
        if host:self.pids.add(host)
        self.previous=set(psutil.pids())
        self.stop=threading.Event()
        self.foreground=False
        self.stats=dict(samples=0,takeovers=0,missed=0,outside=0)
    def sample(self):
        try:
            hwnd=win32gui.GetForegroundWindow()
            pid=win32process.GetWindowThreadProcessId(hwnd)[1] if hwnd else 0
            owned=pid in self.pids
            if pid and pid not in self.previous and not owned:
                p=psutil.Process(pid)
                owned=any(x.pid in self.pids for x in p.parents()) or p.name().lower() in ('winword.exe','excel.exe')
            if owned and not self.foreground:self.stats['takeovers']+=1
            if owned and win32gui.IsWindowVisible(hwnd):
                try:secondary_screen.verify(hwnd)
                except RuntimeError:self.stats['outside']+=1
            self.foreground=owned
            self.stats['samples']+=1
        except Exception:self.stats['missed']+=1
    def run(self):
        while not self.stop.is_set():
            self.sample()
            self.stop.wait(.05)
    def __enter__(self):
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.thread.start()
        return self
    def __exit__(self,*args):
        self.stop.set()
        self.thread.join()

def new_folder(prefix='stage13'):
    device=secondary_screen.target()
    secondary_screen.box(device,1320,680)
    d=RUN/(prefix+'-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
    RUN.mkdir(exist_ok=True,parents=True)
    validate(RUN)
    d.mkdir()
    return d

def dump(path,obj):
    with path.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)

def review(rows):
    # Deliberately no automatic import into training or the live experience store.
    for row in rows:
        if row['status']=='fail' or row['group']=='task' and row['evidence'].get('retries'):
            yield dict(case=row['id'],group=row['group'],status=row['status'],reason=row['detail'],
                       task=row['evidence'].get('goal'),trace=row['evidence'],review='待人工复核',train=False)

WORKER_LIMIT={'folder':45,'excel':85,'mixed':150,'collision':45}

def isolated(out,key,seed,evidence):
    # Shell STA and workbook imports run on their own process main thread.
    # Pass the private loopback session only over stdin, never in argv or artifacts.
    payload=json.dumps([qwen.BASE,qwen.local_session,seed,qwen.profile,vision.profile]).encode()
    try:
        p=subprocess.run([sys.executable,'-X','utf8','-B',str(HERE/'real_worker.py'),key],cwd=out,
            input=payload,capture_output=True,timeout=WORKER_LIMIT[key],creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise ValueError('隔离进程超时，已停止该项') from None
    if p.returncode:raise ValueError('独立进程未正常完成')
    response=json.loads(p.stdout)
    evidence.update(response['evidence'])
    if response['status']=='skip':raise cases.Skip(response['detail'])
    if response['status']!='pass':raise ValueError(response['detail'])
    return response['detail']

def replay(run_id,key,host=None):
    source=next((s for s in recent() if s['id']==run_id),None)
    case=next((row for row in SUITE if row[0]==key and key!='wps'),None)
    if not case or not source or type(source.get('seed'))!=int or not 0<=source['seed']<2**32:
        raise ValueError('请选择最近两轮完整评测中的有效项目')
    # Regenerate only from the built-in task ID and numeric seed. Never execute stored traces.
    d=new_folder('replay13')
    return run(d,host=host,seed=source['seed'],suite=[case],parent=source['id'])

def run(d,progress=lambda data:None,cancel=lambda:False,host=None,seed=None,suite=SUITE,parent=None):
    screen=secondary_screen.target()
    secondary_screen.box(screen,1320,680)
    validate(d)
    folder=d/'suite'
    folder.mkdir()
    rows=[]
    start=time.monotonic()
    data=dict(schema=SCHEMA,id=d.name,seed=seed if seed is not None else secrets.randbits(32),screen=screen['Device'],
              qwen=qwen.MODEL,context=qwen.api('/props',timeout=8)['default_generation_settings']['n_ctx'],
              holo=vision.display_name(),rows=rows,total=len(suite),parent=parent,complete=False,started=datetime.now().isoformat(timespec='seconds'))
    with Focus(host) as focus:
        for key,group,app,mode,label,runner in suite:
            if cancel() or focus.stats['outside'] or secondary_screen.target()!=screen:break
            progress(dict(data,active=app+' · '+label,summary=summarize(rows),focus=focus.stats.copy()))
            out=folder/key
            out.mkdir()
            before=vision.calls
            sample=focus.stats['takeovers']
            then=time.monotonic()
            evidence={}
            try:
                case_seed=str(data['seed'])+'-'+key
                if key in WORKER_LIMIT:detail=isolated(out,key,case_seed,evidence)
                else:detail=runner(out,random.Random(case_seed),evidence)
                status='pass'
            except cases.Skip as e:status,detail='skip',str(e)
            except Exception as e:
                status='fail'
                detail=str(e)[:120] if isinstance(e,ValueError) else type(e).__name__+' · 请检查独立日志'
                with (out/'failure.txt').open('x',encoding='utf8') as f:traceback.print_exc(file=f)
            row=dict(id=key,group=group,app=app,mode=mode,label=label,status=status,detail=detail,
                     seconds=round(time.monotonic()-then,3),holo=vision.calls-before,
                     focus=focus.stats['takeovers']-sample,evidence=evidence)
            rows.append(row)
            dump(out/'evidence.json',row)
    data.update(active='',summary=summarize(rows),focus=focus.stats,complete=len(rows)==len(suite),
                elapsed=round(time.monotonic()-start,2))
    with (folder/'review.jsonl').open('x',encoding='utf8') as f:
        for item in review(rows):f.write(json.dumps(item,ensure_ascii=False)+'\n')
    data['review']=len(list(review(rows)))
    dump(folder/'report.json',data)
    progress(data)
    return data

def recent():
    if not RUN.is_dir():return []
    result=[]
    for d in sorted(RUN.glob('stage13-????????-??????'),reverse=True):
        if not re.fullmatch(r'stage13-\d{8}-\d{6}',d.name):continue
        try:
            p=d/'suite'/'report.json'
            for path in (d,p.parent,p):validate(path)
            if not p.is_file() or p.stat().st_size>150000:continue
            obj=json.loads(p.read_text(encoding='utf8'))
            if obj.get('schema')!=SCHEMA or obj.get('id')!=d.name or not obj.get('complete'):continue
            if [x['id'] for x in obj['rows']]!=[x[0] for x in SUITE]:continue
            obj['summary']=summarize(obj['rows'])
            result.append(obj)
            if len(result)==2:break
        except (ValueError,AttributeError,KeyError,TypeError,OSError):continue
    return result
