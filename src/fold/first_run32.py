"""Alpha onboarding. Readiness checks, fixed sample data and one-shot exports only."""
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import time

from agent import validate
from deployment import ENGINE
from discovery29 import GIB
from compat33 import budgets
from office_tools import create_document, inspect_document

VERSION = 'v1.0.0-alpha.36'
# Snapshot sizes for rough screening. The hub obtains current sizes and digests before download.
PLANNERS = (
    ('Qwen/Qwen2.5-7B-Instruct-GGUF', 'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf', 4683073632),
    ('Qwen/Qwen2.5-1.5B-Instruct-GGUF', 'qwen2.5-1.5b-instruct-q4_k_m.gguf', 1117320736),
)
VISION = ('mradermacher/Holo-3.1-4B-GGUF', 'Holo-3.1-4B.Q5_K_M.gguf', 3512031264)
PROJECTION = 'Holo-3.1-4B.mmproj-f16.gguf'
PROJECTION_BYTES = 672424256


class GuideError(ValueError):
    pass


def checked_folder(path):
    path = Path(path).absolute()
    for p in (*reversed(path.parents), path):
        validate(p)
    if not path.is_dir():
        raise GuideError('workspace')
    return path


def _require_new(path):
    # Even a junction with no remaining target occupies the approved name.
    try:
        path.lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise GuideError('workspace') from exc
    raise GuideError('exists')


def recommendations(hw, disk):
    """Allow headroom for both contexts, the runtime, and the OS. No inference claim."""
    available = budgets(hw)[1]
    options = []
    for repo, name, size in PLANNERS:
        weight = (size + VISION[2] + PROJECTION_BYTES) / GIB
        need = weight * 1.12 + 4
        reason = 'disk' if disk < weight+1 else 'ram' if available < need else 'ok'
        options.append(dict(planner=repo, file=name, vision=VISION[0], eye=VISION[1], projector=PROJECTION,
                            download=round(weight, 2), estimate=round(need, 2), status=reason))
    return options


def diagnose(folder, hw, engine=ENGINE):
    engine = Path(engine)
    ok = False
    disk = 0
    try:
        p = checked_folder(folder)
        disk = shutil.disk_usage(p).free/GIB
        with tempfile.TemporaryFile(dir=p, prefix='.fold-check-') as f:
            f.write(b'Fold')
            f.seek(0)
            ok = f.read() == b'Fold'
    except (OSError, ValueError):
        pass
    return dict(version=VERSION, workspace=ok, disk=round(disk, 2),
                engine=hw.get('backend') not in ('error','missing') and all((engine/f).is_file() for f in ('llama-server.exe','llama.dll','ggml.dll')),
                budget=round(budgets(hw)[1],2),
                python='.'.join(map(str,sys.version_info[:2])),
                options=recommendations(hw,disk))


def sample(lang):
    products = ['笔记本','文件夹','铅笔'] if lang=='zh' else ['Notebook','Folder','Pencil']
    data = [(0,12),(1,8),(0,15),(2,24),(1,6),(2,9)]
    sources = [[products[k], n] for k,n in data]
    totals = [[name,sum(n for key,n in data if key==i)] for i,name in enumerate(products)]
    header = ['品名','数量'] if lang=='zh' else ['Product','Quantity']
    rows = [header,*totals,['合计' if lang=='zh' else 'Total',sum(n for _,n in data)]]
    return sources,rows


def report(diag, scan, status, visual, proof):
    """Explicit allowlist. No user-supplied values, URLs, paths, logs or model identifiers."""
    if not diag or not scan:
        raise GuideError('scan')
    hw=scan['hardware']
    def bucket(value):
        return next((f'<{v} GiB' for v in (8,16,32,64,128) if value<v),'128+ GiB')
    def result(value):
        return 'ok' if value is True else 'failed' if value is False else 'not tested'
    return {
        'version':VERSION,'platform':'Windows x64',
        'workspace':result(diag['workspace']),'engineFiles':result(diag['engine']),
        'memoryRange':bucket(hw['total']),'freeDiskRange':bucket(diag['disk']),
        'acceleratorDetected':bool(hw.get('gpu')),
        'backend':hw.get('backend') if hw.get('backend') in ('cpu','cuda','unmetered','missing','error') else 'unknown',
        'modelCandidates':len(scan['items']),
        'plannerState':status if status in ('starting','setup','ready','offline','lost') else 'unknown',
        'visionReady':bool(visual),'toolCheck':result(proof.get('planner')),
        'imageCheck':result(proof.get('vision')),
    }


class FirstRun:
    """One outstanding approval per session. A retry always requires a new preview."""
    def __init__(self, folder):
        self.folder=Path(folder)
        self.pending=None
        self.proof={}

    def preview(self, kind, lang, summary=None):
        self.pending=None
        if kind not in ('demo','feedback') or lang not in ('en','zh'):
            raise GuideError('invalid')
        root=checked_folder(self.folder)
        stamp=secrets.token_hex(4)
        if kind=='demo':
            source,rows=sample(lang)
            name='Fold-sample-'+stamp+'.xlsx'
            obj=dict(source=source,rows=rows)
        else:
            if summary is None:
                raise GuideError('scan')
            name='Fold-feedback-'+stamp+'.txt'
            obj=dict(text=json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
        _require_new(root/name)
        ticket=secrets.token_hex(20)
        self.pending=(time.monotonic()+300,ticket,kind,name,obj,root.stat().st_ino)
        return dict(kind=kind,name=name,ticket=ticket,**obj)

    def confirm(self, ticket):
        pending,self.pending=self.pending,None
        if not pending or type(ticket) is not str or ticket!=pending[1] or time.monotonic()>=pending[0]:
            raise GuideError('expired')
        _,_,kind,name,obj,identity=pending
        root=checked_folder(self.folder)
        if identity!=root.stat().st_ino:
            raise GuideError('workspace')
        path=root/name
        _require_new(path)
        if kind=='demo':
            expected=[[str(c) for c in row] for row in obj['rows']]
            result=create_document(path,json.dumps(obj['rows'],ensure_ascii=False))
            validate(path)
            if inspect_document(path)['sheets'][0]['rows']!=expected:
                raise GuideError('verification')
            digest=result['digest']
        else:
            raw=obj['text'].encode('utf8')
            with path.open('xb') as f:
                f.write(raw)
            validate(path)
            if path.read_bytes()!=raw:
                raise GuideError('verification')
            digest=hashlib.sha256(raw).hexdigest()
        return dict(kind=kind,name=name,verified=True,digest=digest,**obj)

    def probe(self, planner, eye):
        from model_api import check_calls
        self.proof={}
        for role,request,model in [('planner',planner.api,planner.MODEL),('vision',eye.request,eye.model)]:
            def ask(content,**kw):
                boxes=role=='vision' and getattr(eye,'rotation',None) is not None
                if boxes:
                    prompt='Locate the black rectangle. Return just the bounding box [x_min,y_min,x_max,y_max] using coordinates normalized to 0-1000.'
                    content=[content[0],dict(type='text',text=prompt)]
                body=dict(model=model,messages=[dict(role='user',content=content)],
                          temperature=0,max_tokens=160,stream=False,**kw)
                msg=request('/v1/chat/completions',body,timeout=45)['choices'][0]['message']
                if boxes:
                    from portable_agent import box_center
                    return box_center(msg)
                return msg
            try:
                check_calls(role,role=='vision',ask)
                self.proof[role]=True
            except Exception:
                self.proof[role]=False
        return dict(self.proof)
