"""Shared Windows and macOS catalog, memory budget and recommendation contract."""
import shutil
import struct

from model_config import ConfigError, require, check_file

# Repository, commit, complete split list, SHA-256 and byte sizes, checked at build time.
CATALOG=[
    {
        "repo": "Qwen/Qwen2.5-7B-Instruct-GGUF",
        "rev": "bb5d59e06d9551d752d08b292a50eb208b07ab1f",
        "files": [
            {
                "path": "qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf",
                "size": 3993201344,
                "sha": "dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db"
            },
            {
                "path": "qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf",
                "size": 689872288,
                "sha": "539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a"
            }
        ]
    },
    {
        "repo": "Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        "rev": "91cad51170dc346986eccefdc2dd33a9da36ead9",
        "files": [
            {
                "path": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
                "size": 1117320736,
                "sha": "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
            }
        ]
    },
    {
        "repo": "mradermacher/Holo-3.1-4B-GGUF",
        "rev": "72283b3ae666b79a6408dfa69d8b38643dac7fa8",
        "files": [
            {
                "path": "Holo-3.1-4B.Q5_K_M.gguf",
                "size": 3512031264,
                "sha": "2d943b85707e971e9ca16410bf52b5187b599444f9b9d6ed86da2ca2a113dab4"
            },
            {
                "path": "Holo-3.1-4B.mmproj-f16.gguf",
                "size": 672424256,
                "sha": "4eca6e6633c5384c4f6e220e1076fd6b96c53bc75baf421c553a8d8ba9649f5f"
            }
        ]
    }
]
GIB=1<<30
ROLES=('planner','vision')

# Optional low-memory pair. Keep the original two desktop presets and their keys stable.
COMPACT_VISION=dict(repo='Qwen/Qwen3-VL-2B-Instruct-GGUF',rev='52d6c8ffea26cc873ac5ad116f8631268d7eb503',
    files=[dict(path='Qwen3VL-2B-Instruct-Q4_K_M.gguf',size=1107409952,
                sha='089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae'),
           dict(path='mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf',size=445053216,
                sha='f9a68fabba69c3b81e153367b2c7521030b0fa8bb0de400c9599c8e6725f9c82')])
COMPACT=2
COMPACT_CONTEXT=2048
COMPACT_MIN_FREE=4.5  # GiB, includes the app, inference workspace and system headroom


def server_options(role,conf,port,calibrated):
    args=['-ngl',str(conf['layers']),'-c',str(conf['context']),'-np','1','-fa','on',
           '--host','127.0.0.1','--port',str(port),'--alias',conf['id'],'--jinja',
           '--no-webui','--offline','--no-slots','--no-agent','--cors-origins',
           'http://127.0.0.1:'+str(port),'--no-cors-credentials']
    if not conf['layers']:
        args[args.index('-fa')+1]='auto'
        args+=['--device','none','--no-kv-offload','--no-mmproj-offload']
    if calibrated and role=='planner':args+=['--reasoning-budget','256']
    else:args+=['--reasoning','off']
    if role=='vision':
        args+=['-lv','2']
        if calibrated:args+=['--image-min-tokens','1024','--image-max-tokens','2048']
    return args


def gpu_for(hw):
    return hw.get('gpu') if hw.get('backend','cuda')=='cuda' else None


def budgets(hw):
    capacity=max(0,hw['total']-max(5,hw['total']*.14))
    current=min(capacity,max(0,hw['free']-max(3,hw['total']*.07)))
    if hw.get('commit') is not None:current=min(current,max(0,hw['commit']-2))
    gpu=gpu_for(hw)
    dedicated=max(0,gpu['free']*.85-.75) if gpu and not gpu['unified'] else 0
    return capacity,current,dedicated


def metadata(path):
    """Parse common scalar GGUF v2/v3 fields in the prefix. Never read tensor data or token arrays."""
    check_file(str(path))
    with path.open('rb') as f:
        def get(n):
            if n>131072 or f.tell()+n>131072:raise OverflowError()
            data=f.read(n)
            if len(data)!=n:raise ValueError('truncated')
            return data
        def number(fmt):return struct.unpack('<'+fmt,get(struct.calcsize('<'+fmt)))[0]
        def string():return get(number('Q')).decode('utf8')
        magic,ver,tensors,count=struct.unpack('<4sIQQ',get(24))
        if magic!=b'GGUF' or ver not in (2,3) or not 0<count<=100000 or tensors>1000000:raise ValueError('header')
        out={}
        sizes={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
        try:
            for _ in range(min(count,180)):
                key=string()
                kind=number('I')
                if kind==8:value=string()
                elif kind==9:
                    typ,n=number('I'),number('Q')
                    if n>4096:break
                    if typ==8:
                        for _ in range(n):string()
                    elif typ in sizes:get(n*struct.calcsize('<'+sizes[typ]))
                    else:break
                    continue
                elif kind in sizes:value=number(sizes[kind])
                else:break
                if key in ('general.name','general.architecture','general.type') and type(value) is str:
                    out[key]=value[:160]
                if type(value) is int and 0<value<=16777216:
                    for suffix in ('block_count','context_length','embedding_length','attention.head_count',
                                   'attention.head_count_kv','attention.key_length','attention.value_length'):
                        if key.endswith('.'+suffix):out[suffix]=value
        except OverflowError:pass
        if not out.get('general.architecture'):raise ValueError('architecture')
        return out


def targets(index):
    if index==COMPACT:return CATALOG[1],COMPACT_VISION
    require(index in (0,1),'pair')
    return (CATALOG[index],CATALOG[2])


def pending(store,plan):
    import modelhub30 as hub
    key=hub.jobkey(plan)
    if not hub.safe(store.cache/(key+'.json')).exists():
        return hub.total(plan)
    require(store.read(key)==plan,'record')
    row=store.row(key,plan)
    require(row['status'] in ('paused','ready'),'damaged')
    return row['size']-row['done']


def desktop_offer(store,hw,selected=None):
    """Bounded serial execution for CPU hosts. Never offer this to simultaneous loaders."""
    import modelhub30 as hub
    if hw.get('backend')!='cpu':return recommend(store,hw)
    if selected!=COMPACT:
        normal=recommend(store,hw)
        if selected is not None:return normal
        if normal.get('problem') not in ('ram','disk',None):return normal
        if not normal.get('problem') and (not normal['remaining'] or
                not (store.cache/(hub.jobkey(COMPACT_VISION)+'.json')).exists()):return normal
    commit=hw.get('commit')
    if hw['total']<8 or hw['free']<COMPACT_MIN_FREE or (commit is not None and commit<COMPACT_MIN_FREE):
        return dict(problem='ram',minimum=COMPACT_MIN_FREE)
    try:
        plans=targets(COMPACT)
        remaining=sum(pending(store,p) for p in plans)
        size=sum(hub.total(p) for p in plans)
        if shutil.disk_usage(store.root).free<remaining+GIB:return dict(problem='disk',remaining=remaining)
        return dict(index=COMPACT,planner=plans[0]['repo'],vision=plans[1]['repo'],total=size,remaining=remaining,
                    need=COMPACT_MIN_FREE,budget=hw['free'],mode='cpu',profile='serial',context=COMPACT_CONTEXT)
    except (OSError,ValueError,RecursionError):return dict(problem='damaged')


def recommend(store,hw,workspace=True):
    import modelhub30 as hub
    if not workspace:return dict(problem='workspace')
    if hw.get('backend') not in ('cpu','cuda','unmetered'):return dict(problem='engine')
    budget=budgets(hw)[1]
    gpu=gpu_for(hw)
    fast=bool(gpu and (gpu['unified'] or gpu['free']>=6))
    strong=hw['total']>=24 and fast
    free=shutil.disk_usage(store.root).free
    try:
        eye=pending(store,CATALOG[2])
        offers=[]
        for index in (0,1):
            model=CATALOG[index]
            size=hub.total(model)+hub.total(CATALOG[2])
            required=size/GIB*1.12+4
            if budget<required:continue
            try:left=pending(store,model)
            except ConfigError:
                if index==0:continue
                if offers:break
                raise
            remaining=left+eye
            if remaining+GIB>free:continue
            offers.append(dict(index=index,planner=model['repo'],vision=CATALOG[2]['repo'],
                total=size,remaining=remaining,need=round(required,2),budget=round(budget,2),
                mode='gpu' if fast else 'cpu',profile='eco' if fast else 'cpu'))
        if offers:
            # Prefer a complete or partial local pair. Never silently switch to a different download.
            def rank(x):
                planner_left=x['remaining']-eye
                return (planner_left>0,planner_left==hub.total(CATALOG[x['index']]),x['index']!=int(not strong))
            return min(offers,key=rank)
        small=(hub.total(CATALOG[1])+hub.total(CATALOG[2]))/GIB*1.12+4
        return dict(problem='ram' if budget<small else 'disk')
    except (OSError,ValueError,RecursionError):return dict(problem='damaged')
