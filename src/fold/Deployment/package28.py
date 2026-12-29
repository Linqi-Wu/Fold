"""Build an offline Windows x64 Fold package from a pinned, verified runtime subset."""
from pathlib import Path
import argparse,hashlib,importlib.metadata as metadata,json,os,sys,shutil,stat,subprocess,zipfile
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

src=Path(__file__).resolve().parents[1]
here=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parents[1]/'scripts'))
try:from core54 import release_version
finally:sys.path.pop(0)
SDK_SHA='1b0146d842344b8462520fb38ad8eff46e52031c19b955376c227bec619faefd'
modules="""agents90 agents91 permissions92 layers93 sharing94 collab95 project96 bundle98 context99 git99 checks96 acceptance34 action_engine adapt22 agent amount34 approvals autopair35 autonomy background_mode blueprint19 center_core center
checkpoint25 compat33 deployment desktop_flow desktop dialogue26 discovery29 modelhub30 language31 first_run32 experience exploration grid16 grounding headers23 holo
journal learning launch mcp_hub mcp_link memory48 general49 delivery50 tables50 bounds50 transfer51 routing52 ledger52 scope53 sheet53 program53 intent55 tools55 loop55 agreement agreement_parts understand31 permissions32 language33 assist project56 attachments57 lookup58 followup59 record60 request61 binding61 field62 named63 comparison64 comparison65 report66 save67 replay67 literal68 output68 inline68 supply69 pending69 allow70 local70 filename71 receipt72 verify72 report_receipt73 report74 report_retry75 reuse76 table77 naming78 named_report78 compare79 diff80 missing82 listing83 files84 local84 mission_plan24 mission24 model_api model_config pair_core office_flow office_tools
document_records text_policy conditional_policy
shell_bench focuscheck evaluate report
office_worker orchestration params21 pipeline_docs pipeline planning precise39 task39 workspace40 calculations40 evidence40 scope41 operations41 reason41 quality42 semantic43 proof43 constraints44 preflight44 watch45 capture45 scene46 readframe46 panels47 conversations47 practice_cases23 practice23 quality quiet_save
qwen real_bench real_cases real_worker recovery_memory recovery relay_native requirements26 resume25 route_skills
saveview scheduled_flow scheduler secondary_screen sequence21 server sight skills_local studio19 teaching20 uia_text
versions22 vision_bench visual_pilot web_tools wincontrols window_input workflow portable_agent win_pair38""".split()
scripts="""action adapt22 agents91 permissions92 layers93 sharing94 collab95 project96 center desk explore mission24 models27 orchestration pipeline plugins practice23 real_bench
recovery scheduler sequence21 studio19 teaching20""".split()
assets=['ReadFrame46.cs','cases.json','center.css','center.html','Fold.ico','Fold.svg','FoldApp.svg','Windows-MCP-LICENSE.md','MCP插件接入.md',
        'ActionRelay.cs','BackgroundUI.cs','Relay.cs','Controls.cs','Tabs.cs','UiaTypes.cs']
engine_files="""llama-server.exe llama-server-impl.dll llama.dll llama-common.dll ggml.dll ggml-base.dll
libomp.dll mtmd.dll LICENSE-LLVM-OpenMP""".split()
cuda_files='ggml-cuda.dll cublas64_13.dll cublasLt64_13.dll cudart64_13.dll'.split()
roots='pillow certifi python-docx fpdf2 jsonschema mcp openpyxl playwright psutil pypdf pywin32'.split()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(f,p):
    if not f.is_file() or (f.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):raise ValueError(f)
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists() or digest(f)!=digest(p):shutil.copyfile(f,p)
def save(p,content):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(content,encoding='utf8')
def package_engines(app,engine,cpu_only=False,arm_engine=None,cpu_engine=None):
    sys.path.insert(0,str(src))
    try:from deployment import check_engine,ARM64,X64
    finally:sys.path.pop(0)
    def copy_backend(origin,target,machine,cuda):
        variants=['ggml-cpu.dll'] if machine==ARM64 else sorted(f.name for f in origin.glob('ggml-cpu-*.dll'))
        for name in engine_files+variants+(cuda_files if cuda else []):
            put(origin/name,target/name)
        check_engine(target,machine)
    for machine,origin,prefix in [(X64,engine,''),(ARM64,arm_engine,'Arm')]:
        if origin is None:continue
        cuda=not cpu_only and (origin/'ggml-cuda.dll').is_file()
        copy_backend(origin,app/(prefix+'Engine'),machine,cuda)
        if cuda:
            cpu=cpu_engine if machine==X64 and cpu_engine else origin
            copy_backend(cpu,app/(prefix+'CpuEngine'),machine,False)

def runtime(app,sdk,engine,cpu_only=False,arm_engine=None,cpu_engine=None):
    assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32
    assert digest(sdk)==SDK_SHA,'WebView2 SDK package hash mismatch'
    with zipfile.ZipFile(sdk) as z:
        for path in ('lib/net45/Microsoft.Web.WebView2.Core.dll','lib/net45/Microsoft.Web.WebView2.WinForms.dll',
                     'runtimes/win-x64/native/WebView2Loader.dll','LICENSE.txt'):
            dst=app/'WebView2'/Path(path).name
            dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(path))
    package_engines(app,engine,cpu_only,arm_engine,cpu_engine)
    py=Path(sys.base_prefix)
    rt=app/'Runtime'
    for name in 'python.exe python312.dll python3.dll vcruntime140.dll vcruntime140_1.dll LICENSE.txt'.split():
        put(py/name,rt/name)
    for folder in ('Lib','DLLs','tcl'):
        for p in (py/folder).rglob('*'):
            if not p.is_file():continue
            path=p.relative_to(py)
            if {'__pycache__','site-packages','test','tests','idlelib','ensurepip','venv','turtledemo','demos'}&set(path.parts):continue
            if p.suffix.lower() in ('.pyc','.pdb','.exe','.lnk','.bat','.ps1'):continue
            put(p,rt/path)
    save(rt/'python312._pth','\n'.join(['.',r'DLLs',r'Lib',r'Lib\site-packages',r'Lib\site-packages\win32',
        r'Lib\site-packages\win32\lib',r'Lib\site-packages\pythonwin',r'Lib\site-packages\pywin32_system32','..','']))
    queue=list(map(Requirement,roots))
    seen=set()
    versions={}
    while queue:
        req=queue.pop()
        dist=metadata.distribution(req.name)
        name=canonicalize_name(dist.name)
        if not req.specifier.contains(dist.version,prereleases=True):raise RuntimeError(str(req))
        for extra in {''}|req.extras:
            if (name,extra) in seen:continue
            seen.add((name,extra))
            queue.extend(r for r in map(Requirement,dist.requires or ()) if r.marker is None or r.marker.evaluate({'extra':extra}))
        if name in versions:continue
        versions[name]=dist.version
        for rel in dist.files:
            path=Path(rel)
            if path.is_absolute() or set(path.parts)&{'..','__pycache__','test','tests','Demos','demos','samples','adodbapi','isapi'}:continue
            if path.name in ['direct_url.json','RECORD','INSTALLER','REQUESTED','uv_cache.json','uv_build.json']:continue
            if path.suffix.lower() in ('.pth','.pyc','.ps1','.cmd','.bat','.lnk','.chm','.pdb'):continue
            if path.suffix.lower()=='.exe' and path.as_posix()!='playwright/driver/node.exe':continue
            item=Path(dist.locate_file(rel))
            if not item.is_file():continue
            put(item,rt/'Lib'/'site-packages'/path)
    lock=here/'runtime.lock'
    pinned='\n'.join(n+'=='+v for n,v in sorted(versions.items()))+'\n'
    if lock.exists() and lock.read_text(encoding='utf8')!=pinned:raise RuntimeError('Python distribution lock mismatch')
    if not lock.exists():raise RuntimeError('Missing runtime.lock')
    save(app/'runtime.lock',pinned)
    print('Runtime',sys.version.split()[0],len(versions),'packages')
def compile_exe(out,refs,source,extra=()):
    fx=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
    args=[fx/'csc.exe','/nologo','/codepage:65001','/target:winexe','/platform:x64','/optimize+',
        '/win32icon:'+str(src/'Fold.ico'),'/out:'+str(out),*['/reference:'+str(r) for r in refs],*extra,source]
    subprocess.run(args,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
# Windows installs guides side by side. Keep source-tree references explicit
# when the target is a developer document outside the runtime package.
_GUIDE_LINKS = {
    'THIRD_PARTY_NOTICES.md': (
        ('](src/fold/Windows-MCP-LICENSE.md)', '](Windows-MCP-LICENSE.md)'),
        ('](docs/DEPENDENCIES.json)', '](DEPENDENCIES.json)')),
    'USER_GUIDE.md': (
        ('](../src/fold/Deployment/独立版使用说明.md)', '](独立版使用说明.md)'),
        ('[Build from source](BUILD.md)', 'Build from source · See `docs/BUILD.md` in the source archive')),
    'REASONING41.md': (
        ('[offline runner](BLIND40.md)', 'offline runner (see `docs/BLIND40.md` in the source archive)'),),
}


def install_guide(source, destination):
    # Do not replace a previous good copy until the whole source has passed.
    if destination.exists() and source.samefile(destination):
        raise ValueError('Guide output must be separate from the source')
    edits = _GUIDE_LINKS.get(destination.name)
    if not edits:
        put(source, destination)
        return
    if not source.is_file() or source.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(source)
    content = source.read_bytes()
    for old, new in edits:
        token = old.encode('utf8')
        if content.count(token) != 1:
            raise ValueError(f'Check packaged links in {destination.name}')
        content = content.replace(token, new.encode('utf8'))
    import tempfile
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        staged = Path(staging) / destination.name
        staged.write_bytes(content)
        os.replace(staged, destination)


def install_marker(version):
    return 'Fold Standalone '+version+'\n'

def check_install_marker(data,version):
    if data.decode('utf8').splitlines()!=install_marker(version).splitlines():
        raise ValueError('Payload version mismatch in fold.install')

def application(app):
    version=release_version()
    # Native imports must work even when win32gui is the first Windows module.
    for dll in ('pywintypes312.dll','pythoncom312.dll'):
        put(app/'Runtime'/'Lib'/'site-packages'/'pywin32_system32'/dll,app/'Runtime'/dll)
    for f in [s+'.py' for s in modules]+[s+'.js' for s in scripts]+assets:
        put(src/f,app/f)
    for name in ['lines','numbers']:
        for f in ('plugin.json','server.py'):
            p=Path('MCPPlugins')/name/f
            put(src/p,app/p)
    for name in ['doctor28.py','独立版使用说明.md']:
        put(here/name,app/name)
    for f in ('LICENSE','THIRD_PARTY_NOTICES.md','docs/USER_GUIDE.md','docs/AGENTS90.md','docs/AGENTS91.md','docs/PERMISSIONS92.md','docs/LAYERS93.md','docs/SHARING94.md','docs/COLLAB95.md','docs/PROJECT96.md','docs/REASONING41.md','docs/RELIABILITY42.md','docs/SEMANTICS43.md','docs/CONSTRAINTS44.md','docs/WATCH45.md','docs/SCENE46.md','docs/PANELS47.md','docs/HISTORY47.md','docs/MEMORY48.md','docs/GENERAL49.md','docs/DELIVERY50.md','docs/TRANSFER51.md','docs/ROUTING52.md','docs/WORKBOOK53.md','docs/GRID54.md','docs/EXECUTION55.md','docs/PROJECT56.md','docs/ATTACHMENTS57.md','docs/LOOKUP58.md','docs/FOLLOWUP59.md','docs/RECORD60.md','docs/ROUTING61.md','docs/FIELDS62.md','docs/NAMED63.md','docs/COMPARE64.md','docs/MULTI65.md','docs/REPORT66.md','docs/SAVE67.md','docs/TEXT68.md','docs/SUPPLY69.md','docs/LOCAL70.md','docs/FILENAME71.md','docs/RECHECK72.md','docs/REPORTCHECK73.md','docs/RECORD74.md','docs/RENAME75.md','docs/REUSE76.md','docs/TABLE77.md','docs/NAMING78.md','docs/COMPARE79.md','docs/DIFF80.md','docs/COMPARE81.md','docs/MISSING82.md','docs/PICKER83.md','docs/FILES84.md','docs/HARDWARE.md','docs/CONFORMANCE.md','docs/DEPENDENCIES.json'):
        install_guide(src.parents[1]/f,app/Path(f).name)
    install_guide(src.parents[1]/'docs/PROJECT99.md',app/'PROJECT99.md')
    save(app/'fold.install',install_marker(version))
    refs=['System.Drawing.dll','System.Windows.Forms.dll','System.Web.Extensions.dll']+[app/'WebView2'/('Microsoft.Web.WebView2.'+n+'.dll') for n in ('Core','WinForms')]
    compile_exe(app/'Fold.exe',refs,src/'CenterHost.cs',['/define:FOLD_STANDALONE'])
    print('Built Fold.exe')
def isolated(cmd,cwd):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('PYTHON','FOLD_','CONDA','VIRTUAL_ENV','TCL_','TK_'))}
    env['PATH']=os.environ['WINDIR']+r'\System32;'+os.environ['WINDIR']
    p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print((p.stdout+p.stderr).decode('utf8','replace')[-1450:])
    if p.returncode:raise SystemExit(p.returncode)
def blocks(data):
    """Content-defined boundaries stay stable after insertions in binary resources."""
    import re
    start=0
    for hit in re.finditer(b'\x80',data):
        end=hit.end()
        if end-start>=64:
            yield start,end
            start=end
    if start<len(data):yield start,len(data)

def pack_blocks(source,target):
    """FB01 uses a signed byte count. Positive runs copy from a base offset, negative runs are literals."""
    import struct
    if not target or max(len(source),len(target))>=2**31:raise ValueError('Invalid block input size')
    if source==target:return b'FB01'+struct.pack('<iI',len(target),0)
    src,dst=memoryview(source),memoryview(target)
    index={}
    for a,b in blocks(source):
        index[hash(src[a:b])]=a
    out=bytearray(b'FB01')
    def emit(start,end,offset):
        if start==end:return
        if offset is None:
            out.extend(struct.pack('<i',start-end))
            out.extend(dst[start:end])
        else:out.extend(struct.pack('<iI',end-start,offset))
    start,offset=0,None
    for a,b in blocks(target):
        pos=index.get(hash(dst[a:b]))
        # Hashes only locate candidates. Compare bytes before emitting a reference.
        if pos is not None and src[pos:pos+b-a]!=dst[a:b]:pos=None
        if offset is not None and pos==offset+a-start:continue
        if offset is None and pos is None:continue
        emit(start,a,offset)
        start,offset=a,pos
    emit(start,len(target),offset)
    return out

def select_arch(files,arch):
    """Map one set of native backends to the standalone Engine and CpuEngine slots."""
    if arch not in ('x64','ARM64'):raise ValueError('Unknown target architecture')
    common=[]
    paths={}
    wanted={'Engine':'Engine','CpuEngine':'CpuEngine'} if arch=='x64' else {'ArmEngine':'Engine','ArmCpuEngine':'CpuEngine'}
    for srcname,size,h in files:
        folder,_,leaf=srcname.partition('/')
        name=srcname
        if folder in ('Engine','CpuEngine','ArmEngine','ArmCpuEngine'):
            if folder not in wanted:continue
            name=wanted[folder]+'/'+leaf
        if name in paths:raise ValueError('Duplicate package member '+name)
        paths[name]=srcname
        common.append([name,size,h])
    if not {'Engine/llama-server.exe','CpuEngine/llama-server.exe','Engine/ggml-cuda.dll'}<=set(paths):
        raise ValueError('Missing '+arch+' CPU or CUDA service')
    return sorted(common),paths

def write_payload(app,files,payload,arch=''):
    paths={}
    if arch:files,paths=select_arch(files,arch)
    def path(name):return app/paths.get(name,name)
    manifest=''.join(h+'\t'+str(size)+'\t'+name+'\n' for name,size,h in files)
    hashes={name:h for name,_,h in files}
    sources={'CpuEngine':'Engine','ArmEngine':'Engine','ArmCpuEngine':'ArmEngine'}
    def priority(item):
        return {'Engine':0,'ArmEngine':1}.get(item[0].split('/')[0],2)
    with zipfile.ZipFile(payload,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr('fold.manifest',manifest)
        for name,size,h in sorted(files,key=priority):
            folder,_,leaf=name.partition('/')
            if folder in sources and '/' not in leaf and 0<size<2**31:
                origin=sources[folder]+'/'+leaf
                if origin in hashes and (hashes[origin]==h or size>100_000_000):
                    delta=pack_blocks(path(origin).read_bytes(),path(name).read_bytes())
                    if len(delta)<size:
                        z.writestr('fold.blocks/'+name,delta)
                        print('Shared blocks',name,size,'->',len(delta))
                        continue
            z.write(path(name),name)

def archive(app,build,split=False):
    sys.path.insert(0,str(src))
    try:from deployment import check_engine,X64,ARM64
    finally:sys.path.pop(0)
    for prefix,arch in [('',X64),('Arm',ARM64)]:
        folder=app/(prefix+'Engine')
        if prefix and not folder.exists():continue
        check_engine(folder,arch)
        if (folder/'ggml-cuda.dll').exists():check_engine(app/(prefix+'CpuEngine'),arch)
    isolated([app/'Runtime'/'python.exe','-I','-X','utf8','-B',app/'doctor28.py','--build'],build)
    bridge=subprocess.run([app/'Runtime'/'python.exe','-X','utf8','-B','-u','center.py'],cwd=app,
        input=b'{"action":"shutdown"}\n',capture_output=True,timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
    if bridge.returncode or b'"firstUse":true' not in bridge.stdout or bridge.stderr:
        raise RuntimeError('First run failed '+bridge.stderr.decode('utf8','replace')[-800:])
    print('Isolated application bootstrap passed')
    files=[]
    for p in sorted(app.rglob('*')):
        if not p.is_file():continue
        name=p.relative_to(app).as_posix()
        if p.suffix.lower() in ['.gguf','.sqlite3','.log','.lnk','.pyc','.pdb','.db'] or set(p.parts)&{'LocalData','Workspace','__pycache__'}:raise ValueError(name)
        if p.is_symlink() or p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:raise ValueError(name)
        files.append([name,p.stat().st_size,digest(p)])
    for arch in (('x64','ARM64') if split else ('',)):
        folder=build/arch
        folder.mkdir(exist_ok=True)
        payload=folder/'payload.zip'
        write_payload(app,files,payload,arch)
        print('Payload',arch,payload.stat().st_size,'bytes')
def installer_name(version,arch,cpu):
    suffix='-'+arch if arch else ('-CPU' if cpu else '')
    return 'Fold-Setup-'+version+suffix+'.exe'

def setup(build,arch=''):
    if arch not in ('','x64','ARM64'):raise ValueError('Unknown setup target')
    version=release_version()
    payload=build/'payload.zip'
    sha=digest(payload)
    stub=build/'SetupConstants.cs'
    with zipfile.ZipFile(payload) as z:
        assert z.namelist()[0]=='fold.manifest'
        check_install_marker(z.read('fold.install'),version)
        manifest=z.read('fold.manifest')
        size=len(manifest)+sum(int(row.split(b'\t')[1]) for row in manifest.splitlines())
        cpu='Engine/ggml-cuda.dll' not in z.namelist()
        if arch:
            expected={'x64':0x8664,'ARM64':0xaa64}[arch]
            if cpu or any(n.startswith(('ArmEngine/','ArmCpuEngine/')) for n in z.namelist()):
                raise ValueError('Unexpected backends in split package')
            with z.open('Engine/llama-server.exe') as stream:
                head=stream.read(4096)
                off=int.from_bytes(head[60:64],'little')
                if head[:2]!=b'MZ' or head[off:off+4]!=b'PE\0\0' or int.from_bytes(head[off+4:off+6],'little')!=expected:
                    raise ValueError('Setup and engine architectures differ')
    save(stub,'internal static class Payload { internal const string Sha="'+sha+'"; internal const long Size='+str(size)+'L; internal const bool CpuOnly='+str(cpu).lower()+'; internal const string Arch="'+arch+'"; }')
    out=build/installer_name(version,arch,cpu)
    refs=['System.Drawing.dll','System.Windows.Forms.dll','System.IO.Compression.dll','System.IO.Compression.FileSystem.dll','Microsoft.CSharp.dll']
    compile_exe(out,refs,here/'FoldSetup.cs',['/win32manifest:'+str(here/'setup.manifest'),'/resource:'+str(payload)+',Fold.zip',str(stub)])
    save(out.with_suffix('.sha256'),digest(out)+'  '+out.name+'\n')
    print('Installer',out,out.stat().st_size,digest(out))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('steps',nargs='+',choices=['runtime','app','archive','setup'])
    parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--engine',type=Path)
    parser.add_argument('--arm-engine',type=Path)
    parser.add_argument('--cpu-engine',type=Path)
    parser.add_argument('--sdk',type=Path)
    parser.add_argument('--cpu-only',action='store_true',help='Build a clean runtime without CUDA libraries')
    parser.add_argument('--split',action='store_true',help='Package x64 and ARM64 engines separately')
    args=parser.parse_args()
    if args.cpu_only and 'runtime' not in args.steps:parser.error('--cpu-only requires a fresh runtime')
    if args.split and (args.cpu_only or ('runtime' in args.steps and not args.arm_engine)):
        parser.error('--split requires both native GPU and CPU backends')
    build=args.build.resolve();app=build/'App'
    build.mkdir(parents=True,exist_ok=True)
    if 'runtime' in args.steps:
        if app.exists():raise RuntimeError('Use a fresh build directory for a new runtime')
        runtime(app,args.sdk.resolve(),args.engine.resolve(),args.cpu_only,args.arm_engine,args.cpu_engine)
    if 'app' in args.steps:application(app)
    if 'archive' in args.steps:archive(app,build,args.split)
    if 'setup' in args.steps:
        for arch in (('x64','ARM64') if args.split else ('',)):setup(build/arch,arch)
