"""Runtime roots. A standalone installation never consults the development layout."""
from pathlib import Path

HOME=Path(__file__).resolve().parent
STANDALONE=(HOME/'fold.install').is_file()
DATA=HOME.parent/'Data' if STANDALONE else HOME
STATE=DATA/'State' if STANDALONE else HOME.parent.parent/'work'/'state'
X64=0x8664
ARM64=0xaa64

def native_machine():
    """Query Windows itself. The embedded x64 Python may run under emulation."""
    import ctypes
    proc=ctypes.c_ushort()
    native=ctypes.c_ushort()
    api=getattr(ctypes.windll.kernel32,'IsWow64Process2',None)
    if api is None:return X64  # Legacy Windows x64 without ARM64 emulation.
    if not api(ctypes.c_void_p(-1),ctypes.byref(proc),ctypes.byref(native)):
        raise RuntimeError('FOLD_ENGINE_ARCH: cannot query native Windows architecture')
    return native.value

def pe_machine(path):
    """Read the PE header without loading any executable code."""
    with path.open('rb') as f:
        header=f.read(64)
        if len(header)==64 and header[:2]==b'MZ':
            offset=int.from_bytes(header[60:64],'little')
            if 64<=offset<=1048576:
                f.seek(offset)
                head=f.read(26)
                if len(head)==26 and head[:4]==b'PE\0\0' and head[24:26]==b'\x0b\x02':
                    return int.from_bytes(head[4:6],'little')
    raise ValueError('FOLD_ENGINE_ARCH: invalid Windows 64-bit binary '+path.name)

def check_engine(folder,machine):
    if machine not in (X64,ARM64):raise ValueError('FOLD_ENGINE_ARCH: unsupported CPU')
    required={'llama-server.exe','llama-server-impl.dll','ggml.dll','ggml-base.dll','llama-common.dll',
              'llama.dll','mtmd.dll','libomp.dll','ggml-cpu-x64.dll' if machine==X64 else 'ggml-cpu.dll'}
    files=[p for p in folder.iterdir() if p.suffix.lower() in ('.exe','.dll')]
    if required-{p.name.lower() for p in files}:raise ValueError('FOLD_ENGINE_ARCH: incomplete '+folder.name)
    for p in files:
        if pe_machine(p)!=machine:raise ValueError('FOLD_ENGINE_ARCH: incompatible '+folder.name+'/'+p.name)

def engine_dirs(home,machine):
    if machine==ARM64 and (home/'ArmEngine').is_dir():
        return home/'ArmEngine',home/'ArmCpuEngine'
    if machine not in (X64,ARM64):raise ValueError('FOLD_ENGINE_ARCH: unsupported Windows architecture')
    return home/'Engine',home/'CpuEngine'

def cpu_engine(home):
    machine=native_machine()
    full,cpu=engine_dirs(home,machine)
    chosen=cpu if cpu.is_dir() else full
    check_engine(chosen,machine)
    return chosen

def standalone_engine(home):
    """Use an independent CPU directory if the CUDA loader or device is unavailable."""
    import os,subprocess
    machine=native_machine()
    full,cpu=engine_dirs(home,machine)
    if (home/'fold.install').is_file():
        if not cpu.is_dir() and (full/'ggml-cuda.dll').exists():
            raise ValueError('FOLD_ENGINE_ARCH: missing CPU fallback')
        check_engine(cpu if cpu.is_dir() else full,machine)
    if not (cpu/'llama-server.exe').is_file():return full
    if os.environ.get('CUDA_VISIBLE_DEVICES') in ('','-1'):return cpu
    if not (Path(os.environ['WINDIR'])/'System32'/'nvcuda.dll').is_file():return cpu
    try:
        check_engine(full,machine)
        probe=subprocess.run([full/'llama-server.exe','--list-devices'],cwd=full,timeout=12,
            stdin=subprocess.DEVNULL,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if probe.returncode==0 and any(s.strip().startswith(b'CUDA0:') for s in (probe.stdout+probe.stderr).splitlines()):
            return full
    except (ValueError,OSError,subprocess.TimeoutExpired):pass
    return cpu

ENGINE=standalone_engine(HOME) if STANDALONE else Path.home()/'ai'/'qwen4'/'llama.cpp'
