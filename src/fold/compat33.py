"""Conservative, local-only resource checks shared by discovery and model startup."""
import ctypes
from pathlib import Path
import re
import struct
import subprocess

from deployment import ENGINE
from model_config import ConfigError, ROLES, check_file, require

GIB = 1 << 30
PROFILES = ('auto', 'eco', 'cpu')
NO_ENGINE = '本机引擎不可用。请使用本机 API，或在新目录安装 CPU 轻量版。'
NO_GPU = '当前引擎无法确认 GPU 可用。请使用 CPU 兼容参数，或检查驱动和安装版本。'
LOW_VRAM = '双模型显存预算不足。请选择节省内存或 CPU 兼容参数后重试。'
LOW_RAM = '本机模型超过当前内存或提交预算。请缩短上下文，释放内存或连接本机 API。'
BAD_SHARD = '请指定第一片并检查同目录所有 GGUF 分片。'
BAD_HEADER = '无法核对模型头，请检查 GGUF 文件和版本。'
BAD_CONTEXT = '上下文超过模型声明的上限。请缩短上下文。'


def commit_available():
    """Windows MEMORYSTATUSEX. Available commit is a ceiling, not extra physical RAM."""
    class Status(ctypes.Structure):
        _fields_ = [('length',ctypes.c_uint32),('load',ctypes.c_uint32)] + [
            (name,ctypes.c_uint64) for name in
            ('total','free','totalCommit','freeCommit','virtual','virtualFree','unused')]
    status=Status()
    status.length=ctypes.sizeof(status)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return round(status.freeCommit/GIB,2)
    return None


def probe_backend(engine=ENGINE):
    """Check the bundled loader, without opening weights or starting a listening server."""
    exe=Path(engine)/'llama-server.exe'
    if not all((exe.parent/f).is_file() for f in ('llama-server.exe','llama.dll','ggml.dll','ggml-cpu.dll')):
        return 'missing'
    try:
        p=subprocess.run([exe,'--list-devices'],cwd=exe.parent,timeout=10,capture_output=True,
                         stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError,subprocess.TimeoutExpired):
        return 'error'
    if p.returncode:return 'error'
    text=(p.stdout+p.stderr).decode('utf8','replace')
    if (exe.parent/'ggml-cuda.dll').is_file() and re.search(r'(?m)^\s*CUDA0:',text):
        return 'cuda'
    return 'cpu'


def enrich(hw,engine=ENGINE):
    backend=probe_backend(engine)
    if backend=='cuda' and not hw.get('gpu'):backend='unmetered'
    return dict(hw,backend=backend,commit=commit_available(),
                edition='full' if (engine/'ggml-cuda.dll').is_file() else 'cpu')


from pair_core import gpu_for, budgets


def need(item,context):
    return (item['bytes']+item['kv']*context)/GIB*1.08+1.25


def gpu_cost(item,context,layers):
    if not layers:return 0
    total=need(item,context)
    if layers>=min(99,item['blocks']):return total
    # The projector and a fixed buffer do not scale with the number of layers.
    fixed=.5+item.get('projection',0)/GIB*1.08
    return fixed+(total-fixed)*layers/item['blocks']


def allocate(item,context,available):
    if need(item,context)<=available:return 99
    lo,hi=0,min(98,item['blocks']-1)
    while lo<hi:
        mid=(lo+hi+1)//2
        if gpu_cost(item,context,mid)<=available:lo=mid
        else:hi=mid-1
    return lo


def usage(meta):
    blocks=min(meta.get('block_count',32),512)
    heads=min(meta.get('attention.head_count_kv',8),256)
    dim=meta.get('embedding_length',4096)//max(1,meta.get('attention.head_count',32))
    kv=2*blocks*heads*(meta.get('attention.key_length',dim)+meta.get('attention.value_length',dim))
    return dict(blocks=blocks,limit=meta.get('context_length',0),kv=max(32768,min(4194304,kv)))


def inspect_spec(spec):
    from discovery29 import metadata,SPLIT
    path=Path(spec['file'])
    part=SPLIT.match(path.name)
    if part:
        count=int(part[3])
        require(int(part[2])==1 and 1<=count<=128,BAD_SHARD)
        series=[path.with_name(f'{part[1]}-{i:05d}-of-{count:05d}.gguf') for i in range(1,count+1)]
    else:series=[path]
    try:
        for f in series:check_file(str(f))
        size=sum(f.stat().st_size for f in series)
        projection=0
        if spec['projector']:
            check_file(spec['projector'])
            projection=Path(spec['projector']).stat().st_size
    except (OSError,ValueError):
        raise ConfigError(BAD_SHARD if part else BAD_HEADER) from None
    try:meta=metadata(path)
    except (OSError,ValueError,OverflowError,struct.error):raise ConfigError(BAD_HEADER) from None
    require(meta.get('general.type','model')=='model' and meta['general.architecture']!='clip',BAD_HEADER)
    row=usage(meta)
    require(not row['limit'] or spec['context']<=row['limit'],BAD_CONTEXT)
    return dict(row,bytes=size+projection,projection=projection)


def preflight(pair,hw=None,live=False):
    """Check explicit local roles only. Never probe APIs or change user settings."""
    roles=[r for r in ROLES if pair[r]['mode']=='gguf']
    if not roles:return
    if hw is None:
        from discovery29 import hardware
        hw=enrich(hardware())
    require(hw.get('backend') not in ('error','missing'),NO_ENGINE)
    if pair.get('serial'):
        from win_pair38 import compact_files,check_budget
        from pair_core import COMPACT_MIN_FREE
        compact_files(pair)
        check_budget(hw)
        for role in ROLES:inspect_spec(pair[role])
        return dict(ram=COMPACT_MIN_FREE,vram=0)
    capacity,current,dedicated=budgets(hw)
    gpu=gpu_for(hw)
    ram=vram=0
    for role in roles:
        spec=pair[role]
        row=inspect_spec(spec)
        ram+=need(row,spec['context'])
        require(not spec['layers'] or gpu,NO_GPU)
        vram+=gpu_cost(row,spec['context'],spec['layers'])
    # A live draft can replace loaded weights. The cold start checks free resources again.
    require(ram<=(capacity if live else current),LOW_RAM)
    if gpu and not gpu['unified']:
        limit=max(0,gpu['total']*.85-.75) if live else dedicated
        require(vram<=limit,LOW_VRAM)
    return dict(ram=round(ram,2),vram=round(vram,2))
