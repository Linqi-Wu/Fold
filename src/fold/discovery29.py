"""Bounded, read-only local model discovery and dual-role sizing for Fold."""
import csv,ctypes,json,os,re,stat,struct,subprocess,urllib.error
from pathlib import Path
import psutil
import compat33 as compat
from deployment import DATA,HOME
from model_config import (ROLES,ConfigError,require,endpoint,builtin,role_spec,
                          check_file,validate_config)
from model_api import opener

GIB=1<<30
SPLIT=re.compile(r'^(.*)-(\d{5})-of-(\d{5})\.gguf$',re.I)
NAMES={r:Path(builtin(r)['file']).name.lower() for r in ROLES}
MAX_FILES=160
MAX_DIRS=150
MAX_ENTRIES=3600

def hardware():
    ram=psutil.virtual_memory()
    gpu=None
    exe=Path(os.environ['WINDIR'])/'System32'/'nvidia-smi.exe'
    if exe.is_file():
        try:
            result=subprocess.run([exe,'--query-gpu=name,memory.total,memory.free','--format=csv,noheader,nounits'],
                creationflags=subprocess.CREATE_NO_WINDOW,timeout=4,capture_output=True)
            for row in csv.reader(result.stdout.decode('utf8','replace').splitlines(),skipinitialspace=True):
                if len(row)!=3:continue
                try:total,free=map(int,row[1:])
                except ValueError:continue
                if not 0<=free<=total or total<=0:continue
                gpu=dict(name=row[0][:96],total=round(total/1024,2),free=round(free/1024,2),
                         unified='N1X' in row[0].upper())
                break
        except (OSError,subprocess.TimeoutExpired,csv.Error):pass
    return dict(total=round(ram.total/GIB,2),free=round(ram.available/GIB,2),gpu=gpu,
        cores=psutil.cpu_count(logical=False) or os.cpu_count() or 1,threads=os.cpu_count() or 1)

def active():
    """Return only recognized server endpoints and local model paths. Never keep command lines."""
    paths=set()
    endpoints=set()
    for p in psutil.process_iter(['name']):
        name=(p.info.get('name') or '').lower()
        if name in ('ollama.exe','ollama app.exe'):endpoints.add('http://127.0.0.1:11434/v1')
        if name=='lm studio.exe':endpoints.add('http://127.0.0.1:1234/v1')
        if name!='llama-server.exe':continue
        try:
            args=p.cmdline()
            def arg(*aliases):
                for i,word in enumerate(args):
                    if word in aliases and i+1<len(args):return args[i+1]
                    if '=' in word and word.split('=',1)[0] in aliases:return word.split('=',1)[1]
                return ''
            path=Path(arg('-m','--model'))
            if path.is_absolute():paths.add(path)
            port=arg('--port') or '8080'
            if port.isascii() and port.isdigit() and 1<=len(port)<=5 and 1024<=int(port)<=65535:
                endpoints.add('http://127.0.0.1:'+str(int(port))+'/v1')
        except (psutil.Error,OSError,ValueError):continue
    return paths,endpoints

def duplicate(pair,paths=None):
    files={Path(pair[r]['file']) for r in ROLES if pair[r]['mode']=='gguf'}
    if files and files.intersection(active()[0] if paths is None else paths):
        raise ConfigError('选中的模型已在其他服务中运行。请使用可用的本机 API，或先退出占用该权重的应用。')

def local_dir(p):
    p=Path(p)
    if len(str(p))>360 or not re.fullmatch(r'[A-Za-z]:\\',p.anchor) or len(p.parts)<2 or '..' in p.parts:return False
    if ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (2,3,6):return False
    try:
        return all(not (q.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT)
                   for q in (*reversed(p.parents),p)) and p.is_dir()
    except (OSError,ValueError):return False

def locations(config,custom):
    home=Path.home()
    paths=[]
    if custom:
        require(type(custom) is str and local_dir(custom),'请选择本机模型子目录，不支持盘符根目录、链接或网络路径。')
        paths.append(Path(custom))
    paths+=[Path(config[r]['file']).parent for r in ROLES if config[r]['mode']=='gguf']
    paths+=[DATA/'Models',HOME/'Models',home/'Models',home/'ai'/'qwen4'/'models',
            home/'ai'/'holo31'/'models',home/'.lmstudio'/'models',home/'.cache'/'lm-studio'/'models']
    return list(dict.fromkeys(p for p in paths if local_dir(p)))

from pair_core import metadata

def inventory(roots,warnings):
    found={};dirs=list((p,0) for p in roots);visited=set();seen=0
    while dirs:
        path,depth=dirs.pop(0)
        if path in visited or not local_dir(path):continue
        if any(p.name.casefold()=='downloads30' for p in (path,*path.parents)):continue
        if (path.parent.name.casefold()=='models' and re.fullmatch('[a-f0-9]{24}',path.name)
                and (path.parent.parent/'Downloads30'/(path.name+'.bad')).is_file()):
            warnings.append('已跳过模型中心标记为校验失败的文件。')
            continue
        visited.add(path)
        if len(visited)>MAX_DIRS:break
        try:
            with os.scandir(path) as it:
                for entry in it:
                    seen+=1
                    if seen>MAX_ENTRIES or len(found)>=MAX_FILES:
                        warnings.append('已达到目录或文件数量上限。可以单独指定模型所在目录再检测。')
                        return found
                    p=Path(entry.path)
                    if entry.is_dir(follow_symlinks=False) and depth<3:
                        if not entry.name.startswith('.') and entry.name.lower() not in ('node_modules','venv','appdata','localdata'):
                            dirs.append((p,depth+1))
                    elif p.suffix.lower()=='.gguf' and entry.is_file(follow_symlinks=False):
                        found[p]=entry.stat(follow_symlinks=False).st_size
        except (OSError,ValueError):continue
    if len(visited)>MAX_DIRS:warnings.append('已达到目录数量上限。请缩小检测范围。')
    return found

def normalized(s):return re.sub(r'[\W_]+','',s.lower())
def matches(path,meta,projectors):
    name=normalized(meta.get('general.name',''))
    base=re.sub(r'-(\d{5})-of-(\d{5})$','',path.stem,flags=re.I)
    base=normalized(re.sub(r'[-.](?:[iq]+[0-9]+[a-z0-9_]*|f16|bf16|f32)$','',base,flags=re.I))
    ranked=[]
    for proj,details in projectors.items():
        if proj.parent!=path.parent:continue
        other=normalized(details.get('general.name',''))
        hint=normalized(re.sub(r'mmproj|f16|bf16|f32','',proj.stem,flags=re.I))
        score=3 if name and name==other else 0
        if not score and name and other and name!=other:continue
        if len(base)>=4 and hint.startswith(base):score+=2
        if score:ranked.append((score,proj))
    ranked.sort(reverse=True)
    if not ranked or (len(ranked)>1 and ranked[0][0]==ranked[1][0]):return None
    return ranked[0][1]

def file_items(roots,paths,warnings):
    files=inventory(roots,warnings)
    weights={};projectors={}
    groups={}
    for p in sorted(files):
        part=SPLIT.match(p.name)
        if part:
            groups.setdefault((p.parent,part[1],part[3]),set()).add(int(part[2]))
            if int(part[2])!=1:continue
        try:m=metadata(p)
        except (ValueError,OSError,struct.error,OverflowError):
            warnings.append('已跳过格式异常或不可读的 GGUF 文件。');continue
        if m.get('general.type')=='mmproj' or m['general.architecture']=='clip' or 'mmproj' in p.name.lower():
            projectors[p]=m
        elif m.get('general.type','model')=='model':weights[p]=m
    for (_,_,total),parts in groups.items():
        if 1 not in parts:warnings.append('有分片缺少第一片，已跳过。')
    items=[]
    for path,m in weights.items():
        part=SPLIT.match(path.name)
        total=int(part[3]) if part else 1
        if not 1<=total<=128:
            warnings.append('分片数量无效或超过 128。');continue
        series=[path.with_name(f'{part[1]}-{i:05d}-of-{total:05d}.gguf') for i in range(1,total+1)] if part else [path]
        try:
            for f in series:
                if f not in files:raise ValueError()
                check_file(str(f))
        except (OSError,ValueError):
            warnings.append('分片不完整，已跳过 '+path.name[:80]);continue
        projector=matches(path,m,projectors)
        known=next((r for r in ROLES if path.name.lower()==NAMES[r]),None)
        arch=m['general.architecture']
        label=m.get('general.name') or path.stem
        ctx=m.get('context_length',0)
        if ctx and ctx<2048:
            warnings.append('上下文不足 2,048，已跳过 '+path.name[:80]);continue
        model_id=re.sub(r'[^\w.-]','-',part[1] if part else path.stem).strip('.-')[:116].replace('..','-')
        if not model_id or '..' in model_id:model_id='fold-local'
        spec=dict(mode='gguf',file=str(path),projector=str(projector or ''),id=model_id,layers=0,context=2048)
        try:role_spec('planner',spec)
        except ConfigError:continue
        size=sum(files[f] for f in series)+files.get(projector,0)
        items.append(dict(spec=spec,label=label,arch=arch,known=known,shards=total,bytes=size,
                       occupied=any(f in paths for f in series),projection=files.get(projector,0),**compat.usage(m)))
    if weights and projectors and any(not item['spec']['projector'] for item in items):
        warnings.append('未能唯一匹配投影文件的模型只列为规划候选。')
    return items

def catalog(url):
    # Only a model-list request. No environment credentials, inference, or redirects.
    url=endpoint(url)
    try:
        with opener.open(url+'/models',timeout=1.5) as response:raw=response.read(262145)
        if len(raw)>262144:return [],'列表过大'
        obj=json.loads(raw)
        if type(obj) is not dict or type(obj.get('data')) is not list:return [],'列表格式不兼容'
    except urllib.error.HTTPError as exc:
        exc.close()
        return [],'需要授权' if exc.code in (401,403) else '接口暂不可用'
    except (OSError,ValueError,RecursionError):return [],'未连接'
    items=[];seen=set()
    for entry in obj['data'][:48]:
        if type(entry) is not dict:continue
        name=entry.get('id')
        limit=entry.get('max_model_len',entry.get('context_length',0))
        if type(limit) is not int or limit<2048:limit=0
        spec=dict(mode='api',id=name,context=min(262144,limit or 8192),auth=False,url=url,images=False)
        try:role_spec('planner',spec)
        except ConfigError:continue
        if name in seen:continue
        seen.add(name)
        items.append(dict(spec=spec,label=name,known=None,arch='API',shards=0,bytes=0,
                          occupied=False,blocks=0,limit=limit,kv=0))
    return items,'已发现 '+str(len(items))+' 个模型'

def discovery(config,folder='',url=''):
    require(type(folder) is str and type(url) is str,'检测参数格式不正确。')
    manual=endpoint(url) if url.strip() else ''
    roots=locations(config,folder.strip())
    paths,local=active()
    warnings=[]
    hw=compat.enrich(hardware())
    items=file_items(roots,paths,warnings)
    services=[]
    urls=([manual] if manual else [])+[config[r]['url'] for r in ROLES if config[r]['mode']=='api']+sorted(local)
    for base in list(dict.fromkeys(urls))[:6]:
        models,state=catalog(base)
        services.append(dict(url=base,status=state))
        items.extend(models)
    if len(items)>96:warnings.append('检测结果过多，仅展示前 96 项。')
    items=items[:96]
    return dict(hardware=hw,items=items,services=services,roots=[str(p) for p in roots],
                warnings=list(dict.fromkeys(warnings))[:8],suggestion=recommend(hw,items))

def for_role(item,role):
    if role=='planner':return True
    return item['spec']['mode']=='api' or bool(item['spec']['projector'])

def affinity(item,role):
    if not for_role(item,role):return -1
    name=(item['label']+' '+item['spec']['id']).lower()
    if re.search(r'embed|rerank|whisper|speech|diffusion',name):return -1
    if item['known']:return 100 if role==item['known'] else -1
    if role=='vision':
        if re.search(r'holo|grounding|gui[-_ ]?|vision|visual|llava|[-_.]vl|multimodal|眼',name):return 80
        return 55 if item['spec'].get('projector') else -1
    if re.search(r'holo|grounding|gui[-_ ]?|vision[-_ ]only',name):return -1
    return 65 if re.search(r'instruct|chat|tool|plan|agent',name) else 42

def estimate(hw,items,planner,vision,profile='auto'):
    require(profile in compat.PROFILES,'请选择有效的硬件方案。')
    indices=(planner,vision)
    require(all(type(i) is int and 0<=i<len(items) for i in indices),'请选择两个可用的模型。')
    require(planner!=vision,'请为两个角色选择不同的模型。')
    pair={'version':1}
    gpu=compat.gpu_for(hw) if profile!='cpu' else None
    unified=bool(gpu and gpu.get('unified'))
    occupied=False
    rows={}
    notes=[]
    capacity,current,dedicated=compat.budgets(hw)
    for role,index in zip(ROLES,indices):
        item=items[index];spec=dict(item['spec'])
        require(for_role(item,role),'视觉角色需要带投影文件的模型或支持图片的接口。')
        pair[role]=spec
        if spec['mode']=='api':
            spec['images']=role=='vision'
            if not item['limit']:notes.append('接口未声明上下文，暂填 8,192，请按实际服务核对。')
            notes.append('接口能力尚未验证。请点「检查配置」测试工具调用与图片定位。')
            continue
        occupied=occupied or item['occupied']
        spec['layers']=0
        ctx=65536 if role=='planner' else 8192
        if not item['limit']:ctx=min(ctx,8192)
        if role=='planner' and hw['total']<64:ctx=min(ctx,32768 if hw['total']>=32 else 16384)
        if hw['total']<=16:ctx=min(ctx,8192 if role=='planner' else 4096)
        ctx=min(ctx,item['limit'] or 8192)
        if profile!='auto':ctx=min(ctx,8192 if role=='planner' and profile=='eco' else 4096)
        spec['context']=ctx
        rows[role]=item
    def memory(role):
        item=rows[role]
        return compat.need(item,pair[role]['context'])
    def total():return sum(memory(r) for r in rows)
    budget=capacity if occupied else min(current,capacity)
    # Reduce KV cache first. If the weights cannot fit even at minimum, show a cold-start profile.
    if rows and not occupied:
        minimum=sum((it['bytes']+it['kv']*2048)/GIB*1.08+1.25 for it in rows.values())
        if minimum>budget:budget=capacity
    while total()>budget:
        available=[r for r in rows if pair[r]['context']>2048]
        if not available:break
        role=max(available,key=lambda r:rows[r]['kv']*pair[r]['context'])
        pair[role]['context']=max(2048,pair[role]['context']//2)
    need=total()
    if rows and gpu:
        if unified:
            notes.append('统一内存按系统内存估算，未把显存重复加到预算里。')
            if need<=capacity:
                for role in rows:pair[role]['layers']=99
        else:
            # Share the available VRAM across both roles, protecting the smaller visual service first.
            left=dedicated
            for role in ('vision','planner'):
                if role not in rows:continue
                spec=pair[role]
                spec['layers']=compat.allocate(rows[role],spec['context'],left)
                left=max(0,left-compat.gpu_cost(rows[role],spec['context'],spec['layers']))
    elif rows and profile!='cpu':notes.append('未检测到可用的 NVIDIA 显存读数，先按 CPU 模式推荐。')
    if occupied:notes.append('权重已在本机运行。请先核对占用情况，避免重复加载。')
    if need>capacity:notes.append('整机内存不足，建议改用更小的量化模型或现有接口。')
    elif need>current:notes.append('当前可用内存不足以再加载这组模型。请释放资源后重新检测。')
    if rows:notes.append('内存包含权重、投影、上下文缓存和运行开销的估算，实际占用以加载结果为准。')
    status='oversize' if need>capacity else 'occupied' if occupied else 'low' if need>current else 'ok'
    if rows and hw.get('backend') in ('missing','error'):status='engine'
    vram=sum(compat.gpu_cost(rows[r],pair[r]['context'],pair[r]['layers']) for r in rows)
    return dict(planner=planner,vision=vision,config=validate_config(pair),status=status,
                profile=profile,vram=round(vram if not unified else 0,2),vramBudget=round(dedicated,2),
                required=round(need,2),budget=round(current,2),notes=list(dict.fromkeys(notes)))

def recommend(hw,items):
    choices={}
    for role in ROLES:
        ranks=[(affinity(it,role),i) for i,it in enumerate(items)]
        choices[role]=[i for score,i in sorted(ranks,key=lambda p:(-p[0],items[p[1]]['bytes'],p[1])) if score>=0][:18]
    best=None
    for p in choices['planner']:
        for v in choices['vision']:
            if p==v:continue
            try:plan=estimate(hw,items,p,v)
            except ConfigError:continue
            scores=[affinity(items[i],r) for i,r in zip((p,v),ROLES)]
            rank=({'ok':3,'occupied':2,'low':1,'oversize':0,'engine':-1}[plan['status']],sum(scores),-plan['required'])
            if best is None or rank>best[0]:best=rank,plan
    return best[1] if best else None
