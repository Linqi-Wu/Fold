"""Fold's two roles, validated independently from any particular inference server."""
from pathlib import Path
import json,os,re,tempfile,stat
from deployment import STANDALONE,DATA

ROLES=('planner','vision')
LABEL={'planner':'规划模型','vision':'视觉模型'}
DEFAULT_IDS={'planner':'qwen4-35b-a3b','vision':'holo-3.1-4b'}
CONTEXTS={'planner':65536,'vision':8192}
KEY_ENV={'planner':'FOLD_PLANNER_API_KEY','vision':'FOLD_VISION_API_KEY'}

class ConfigError(ValueError):pass

def require(ok,message):
    if not ok:raise ConfigError(message)

def defaults():
    return dict(version=1,planner={'mode':'builtin'},vision={'mode':'builtin'})

def builtin(role):
    root=DATA/'Models' if STANDALONE else Path.home()/'ai'
    if role=='planner':
        weights=root/'qwen4'/'models'/'Qwen4-35B-A3B-Q8_0-00001-of-00003.gguf'
        projector=weights.with_name('mmproj-Qwen4-35B-A3B-Q8_0.gguf')
    else:
        weights=root/'holo31'/'models'/'Holo-3.1-4B.Q5_K_M.gguf'
        projector=weights.with_name('Holo-3.1-4B.mmproj-f16.gguf')
    return dict(mode='gguf',id=DEFAULT_IDS[role],context=CONTEXTS[role],
                file=str(weights),projector=str(projector),layers=99)

def endpoint(value):
    require(type(value) is str,'请输入本机服务地址。')
    match=re.fullmatch(r'http://(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})(?:/v1)?/?',value.strip(),re.I)
    require(match and 1024<=int(match[1])<=65535,'仅支持 http://127.0.0.1:端口/v1，端口范围 1024–65535。')
    return 'http://127.0.0.1:'+match[1]+'/v1'

def gguf_path(value):
    if os.name=='posix':
        require(type(value) is str and 0<len(value)<=1024 and Path(value).is_absolute()
                and not value.startswith('//') and '..' not in Path(value).parts
                and not re.search(r'[\x00-\x1f]',value) and value.lower().endswith('.gguf'),
                'Invalid model path')
        return str(Path(value))
    require(type(value) is str and 0<len(value)<=480 and value==value.strip() and
            re.fullmatch(r'[A-Za-z]:[\\/][^:<>"|?*\x00-\x1f]+\.gguf',value,re.I)
            and '..' not in Path(value).parts,'请填写本机 GGUF 文件的完整路径。')
    return str(Path(value))

def check_file(value):
    import ctypes
    p=Path(gguf_path(value))
    if os.name=='nt':
        require(ctypes.windll.kernel32.GetDriveTypeW(p.anchor) in (2,3,6),'请选择本地磁盘上的模型文件。')
    try:
        for part in (*reversed(p.parents),p):
            s=part.lstat()
            require(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),'模型路径不能包含链接或云占位符。')
        require(p.is_file() and p.stat().st_size>=24,'模型文件不完整。')
        with p.open('rb') as f:require(f.read(4)==b'GGUF','文件缺少 GGUF 标识。')
    except OSError:raise ConfigError('无法读取模型文件，请检查路径和权限。') from None

def role_spec(role,raw,files=False):
    require(role in ROLES and type(raw) is dict,'模型角色配置无效。')
    mode=raw.get('mode')
    if mode=='builtin':
        require(set(raw)=={'mode'},'原有配置不接受额外参数。')
        return dict(mode=mode)
    require(mode in ('gguf','api'),'请选择原有配置、本机文件或本机接口。')
    mid=raw.get('id')
    require(type(mid) is str and re.fullmatch(r'[\w][\w./:+@-]{0,159}',mid) and '..' not in mid,'模型 ID 不能为空，且不能包含空格或控制字符。')
    ctx=raw.get('context')
    require(type(ctx) is int and 2048<=ctx<=262144,'上下文应为 2,048 到 262,144 之间的整数。')
    result=dict(mode=mode,id=mid,context=ctx)
    if mode=='api':
        result['url']=endpoint(raw.get('url'))
        for key in ('auth','images'):
            v=raw.get(key, key=='images')
            require(type(v) is bool,'接口能力开关无效。')
            result[key]=v
        require(role!='vision' or result['images'],'视觉模型必须支持图片输入。')
    else:
        result['file']=gguf_path(raw.get('file'))
        proj=raw.get('projector','')
        result['projector']=gguf_path(proj) if proj!='' else ''
        require(role!='vision' or result['projector'],'视觉模型需要配套的投影文件。')
        require(result['projector'].casefold()!=result['file'].casefold(),'模型和投影文件不能相同。')
        layers=raw.get('layers',99)
        require(type(layers) is int and 0<=layers<=999,'GPU 层数应为 0–999 之间的整数。')
        result['layers']=layers
        if files:
            check_file(result['file'])
            if result['projector']:check_file(result['projector'])
    require(not set(raw)-set(result),'存在未识别的配置项，请勿在配置中保存密钥或启动命令。')
    return result

def validate_config(raw,files=False):
    require(type(raw) is dict and set(raw)-{'serial'}=={'version',*ROLES} and type(raw['version']) is int and raw['version']==1,'配置版本或结构不正确。')
    require('serial' not in raw or raw['serial'] is True,'轮换设置无效。')
    out={'version':1}
    for role in ROLES:
        try:out[role]=role_spec(role,raw[role],files)
        except ConfigError as exc:raise ConfigError(LABEL[role]+' · '+str(exc)) from None
    if raw.get('serial'):
        require(os.name=='nt','此轮换配置只适用于 Windows。')
        from win_pair38 import compact_files
        compact_files(out)
        out['serial']=True
    if all(out[r]['mode']!='api' for r in ROLES):
        files_by_role=[Path((builtin(r) if out[r]['mode']=='builtin' else out[r])['file']) for r in ROLES]
        require(files_by_role[0]!=files_by_role[1],'两个角色不能重复加载同一份模型文件。')
    return out

def key_for(role,spec):
    if not spec.get('auth'):return None
    value=os.environ.get(KEY_ENV[role],'')
    require(re.fullmatch(r'[\x21-\x7e]{1,1024}',value),'请先设置 '+KEY_ENV[role]+' 并重新打开折页。')
    return value

def _safe(path):
    # A dangling Windows junction has a directory entry even when exists() is false.
    try:s=path.lstat()
    except FileNotFoundError:return None
    require(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT and
            (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) and s.st_nlink==1),'配置目录或文件不能是链接。')
    return s

def _config_file(path):
    parents=reversed(path.absolute().parents) if os.name=='nt' else (path.parent,)
    for parent in parents:
        s=_safe(parent)
        require(s is None or stat.S_ISDIR(s.st_mode),'配置目录无效。')
    s=_safe(path)
    require(s is None or stat.S_ISREG(s.st_mode),'配置文件无效。')
    return s

def _read(path):
    s=_config_file(path)
    if s is None:return None
    require(s.st_size<=16384,'配置文件无法读取或过大。')
    try:return validate_config(json.loads(path.read_text(encoding='utf-8-sig')))
    except (UnicodeError,json.JSONDecodeError,RecursionError):raise ConfigError('配置文件损坏，请在模型设置中重新配置。') from None

def _write(path,data):
    _config_file(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
            json.dump(data,f,indent=2,ensure_ascii=False)
            f.flush();os.fsync(f.fileno())
        _config_file(path)
        os.replace(tmp,path)
    finally:
        if tmp and tmp.exists():tmp.unlink()

class ModelStore:
    """Commit only after both roles have connected. Never write secrets or process handles."""
    def __init__(self,directory):
        self.path=Path(directory)/'models.json'
        self.backup=self.path.with_name('models.previous.json')
        self.saved=defaults()
        self.previous=None
        self.problem=''
        try:
            self.saved=_read(self.path) or self.saved
        except (OSError,ConfigError):
            self.problem='模型配置无法读取。请打开「配置模型」检查或恢复原有配置。'
        try:
            if not self.problem:self.previous=_read(self.backup)
        except (OSError,ConfigError):pass
    def commit(self,candidate):
        candidate=validate_config(candidate)
        try:
            present=_config_file(self.path) is not None
            if candidate==self.saved and not self.problem and (not STANDALONE or present):return
            first=STANDALONE and not present
            if not self.problem and not first:_write(self.backup,self.saved)
            _write(self.path,candidate)
        except OSError:raise ConfigError('本地配置无法保存，原配置未更换。') from None
        self.previous=None if self.problem or first else self.saved
        self.saved=candidate
        self.problem=''
    def view(self):
        return dict(config=self.saved,previous=self.previous,problem=self.problem,
                    presets={role:builtin(role) for role in ROLES})
