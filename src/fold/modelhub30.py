"""Public GGUF discovery and resumable, verified local installs. No inference or remote code."""
from pathlib import Path,PurePosixPath
import hashlib,http.client,json,os,re,secrets,shutil,ssl,stat,threading,time
import urllib.request,urllib.parse,urllib.error
import certifi
import sys
from pair_core import GIB,metadata
if sys.platform=='win32':
    from discovery29 import SPLIT,hardware,file_items,active,affinity
else:
    SPLIT=re.compile(r'^(.*)-(\d{5})-of-(\d{5})\.gguf$',re.I)
    def hardware():
        from mac_adapter import hardware as probe
        return probe()
from model_config import ConfigError,require,role_spec

BASE='https://huggingface.co'
HEADERS={'Accept-Encoding':'identity','User-Agent':'Fold-Desktop/30'}
KEY=re.compile(r'[a-f0-9]{24}')
SHA=re.compile(r'[a-f0-9]{64}')
REV=re.compile(r'[a-f0-9]{40}')
BLOCK=256*1024
MAX_FILE=512*GIB

class Paused(Exception):pass
class Damaged(ConfigError):pass

def check_url(url):
    p=urllib.parse.urlsplit(url)
    domain=p.hostname or ''
    require(p.scheme=='https' and p.port in (443,None) and not p.username and not p.password
            and p.netloc.lower() in (domain,domain+':443') and
            (domain in ('huggingface.co','cdn-lfs.huggingface.co','cdn-lfs.hf.co')
             or domain.endswith(('.xethub.hf.co','.cdn.hf.co','.huggingface.co'))),
            '下载地址未获允许。')
    return url

class RestrictedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        check_url(newurl)
        return super().redirect_request(request,fp,code,msg,headers,newurl)

def open_public(url,offset=0):
    ctx=ssl.create_default_context()
    ctx.load_verify_locations(cafile=certifi.where())
    client=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),RestrictedRedirect())
    headers=dict(HEADERS)
    if offset:headers['Range']='bytes='+str(offset)+'-'
    return client.open(urllib.request.Request(check_url(url),headers=headers),timeout=22)

def public_json(path):
    with open_public(BASE+'/api/models'+path) as res:
        content=res.read(6*1024*1024+1)
    require(len(content)<=6*1024*1024,'模型目录过大，请选择文件较少的仓库。')
    return json.loads(content)

def valid_repo(s):
    return type(s) is str and len(s)<=162 and len(s.split('/'))==2 and all(
        re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,95}',part) and not part.endswith('.') and '..' not in part
        for part in s.split('/'))

def search(query):
    require(type(query) is str and 1<=len(query.strip())<=90 and re.fullmatch(r'[\w .+()/-]+',query.strip()),'输入模型关键词或发布者/仓库名。')
    query=query.strip()
    data=public_json('?'+urllib.parse.urlencode(dict(search=query,filter='gguf',sort='downloads',direction=-1,limit=24)))
    require(type(data) is list,'搜索服务没有返回结果列表。')
    result=[]
    for row in data[:24]:
        if type(row) is not dict or not valid_repo(row.get('id')) or row.get('private') or row.get('gated'):continue
        result.append(dict(repo=row['id'],downloads=row.get('downloads') if type(row.get('downloads')) is int else 0))
    return result

def valid_file(entry):
    if type(entry) is not dict:return False
    name=entry.get('path')
    return (type(name) is str and len(name)<=300 and name.lower().endswith('.gguf')
        and len(name.split('/'))<=10 and all(re.fullmatch(r'[\w][\w .()+-]{0,149}',x) and '..' not in x
        and x==x.rstrip(' .') and not Path(x).is_reserved() for x in name.split('/'))
        and type(entry.get('size')) is int and 24<=entry['size']<=MAX_FILE
        and type(entry.get('sha')) is str and SHA.fullmatch(entry['sha']) is not None)

def project(path):
    return bool(re.search(r'(^|[._/-])mmproj([._/-]|$)',path,re.I))

def groups(siblings):
    """Never offer an incomplete shard set or a projector as a language model."""
    known={};projs=[];weights=[];skipped=0;ambiguous=set()
    for item in siblings:
        if type(item) is not dict:continue
        path=item.get('rfilename')
        if type(path) is not str or not path.lower().endswith('.gguf'):continue
        lfs=item.get('lfs')
        if type(lfs) is not dict:lfs={}
        record=dict(path=path,size=item.get('size',lfs.get('size')),sha=lfs.get('sha256'))
        if (not valid_file(record) or lfs.get('size',record['size'])!=record['size']
                or re.search(r'[-_.](?:be|big[-_]?endian)\.gguf$',path,re.I)):
            skipped+=1;continue
        if path.casefold() in known:ambiguous.add(path.casefold())
        known[path.casefold()]=record
    for path in ambiguous:known.pop(path,None);skipped+=1
    for name,row in sorted(known.items()):
        split=SPLIT.match(name)
        if project(name):
            if not split:projs.append(row)
            else:skipped+=1
            continue
        if split:
            _,index,n=split.groups()
            if index!='00001':continue
            if not 1<=int(n)<=128:skipped+=1;continue
            parts=[known.get(f'{split[1]}-{k:05d}-of-{n}.gguf') for k in range(1,int(n)+1)]
            if not all(parts):skipped+=1;continue
        else:parts=[row]
        weights.append(parts)
    return weights,projs,skipped

def suitability(size,hw):
    # An initial screen only. GGUF metadata and KV sizing are checked after download.
    need=size/GIB*1.12+2
    capacity=max(0,hw['total']-max(5,hw['total']*.14))
    current=max(0,hw['free']-max(3,hw['total']*.07))
    status='large' if need>capacity else 'low' if need>current else 'fit'
    return dict(need=round(need,2),status=status)

def repository(repo):
    require(valid_repo(repo),'请输入有效的发布者/仓库名。')
    meta=public_json('/'+repo+'?blobs=true')
    require(type(meta) is dict and valid_repo(meta.get('id')) and type(meta.get('sha')) is str and REV.fullmatch(meta['sha'])
        and not meta.get('private') and not meta.get('gated') and isinstance(meta.get('siblings'),list),
        '只支持提供固定版本与校验值的公开仓库。')
    variants,projectors,skipped=groups(meta['siblings'])
    hw=hardware()
    def rank(parts):
        size=sum(f['size'] for f in parts)
        status=suitability(size,hw)['status']
        prefer=bool(re.search(r'Q[45]_K_M',parts[0]['path'],re.I))
        return ({'fit':0,'low':1,'large':2}[status],not prefer,size)
    variants.sort(key=rank)
    return dict(repo=meta['id'],rev=meta['sha'],weights=variants[:150],projections=projectors[:40],
                skipped=skipped+max(0,len(variants)-150)+max(0,len(projectors)-40),hardware=hw)

def public_repo(info):
    files=[]
    for group in info['weights']:
        size=sum(f['size'] for f in group)
        files.append(dict(path=group[0]['path'],size=size,count=len(group),**suitability(size,info['hardware'])))
    return dict(repo=info['repo'],rev=info['rev'],files=files,projections=info['projections'],
                skipped=info['skipped'],hardware=info['hardware'])

def manifest(info,index,projection):
    require(type(index) is int and 0<=index<len(info['weights']),'请选择权重。')
    require(type(projection) is int and -1<=projection<len(info['projections']),'请选择投影文件。')
    parts=list(info['weights'][index])
    if projection>=0:parts.append(info['projections'][projection])
    return validate(dict(repo=info['repo'],rev=info['rev'],files=parts))

def validate(plan):
    require(type(plan) is dict and set(plan)=={'repo','rev','files'} and valid_repo(plan['repo']) and
            type(plan['rev']) is str and REV.fullmatch(plan['rev']) and type(plan['files']) is list and
            1<=len(plan['files'])<=129,'下载记录格式有误。')
    parts=plan['files']
    require(all(valid_file(f) and set(f)=={'path','sha','size'} for f in parts),'下载文件信息不完整。')
    require(len({basename(f).casefold() for f in parts})==len(parts),'同名分片冲突。')
    raw=[dict(rfilename=f['path'],size=f['size'],lfs=dict(sha256=f['sha'])) for f in parts]
    sets,projs,_=groups(raw)
    require(len(sets)==1 and len(projs)<=1 and sets[0]+projs==parts,'分片缺失或文件顺序异常。')
    return plan

def basename(item):return PurePosixPath(item['path']).name

def jobkey(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()[:24]

def safe(path):
    for part in (*reversed(path.parents),path):
        try:s=part.lstat()
        except FileNotFoundError:continue
        require(not getattr(s,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT and
                (stat.S_ISDIR(s.st_mode) or (stat.S_ISREG(s.st_mode) and s.st_nlink==1)),
                '下载目录或文件包含链接，已停止。')
    return path

def size_of(p):
    safe(p)
    if not p.exists():return 0
    require(p.is_file(),'文件名已被占用。')
    return p.stat().st_size

def verify_file(p,entry,stop,tick=lambda n:None):
    if size_of(p)!=entry['size']:raise Damaged('文件长度不符。')
    sha=hashlib.sha256()
    with p.open('rb') as src:
        header=src.read(8)
        if header[:4]!=b'GGUF' or int.from_bytes(header[4:],'little') not in (2,3):
            raise Damaged('文件不是支持的 GGUF v2/v3 格式。')
        src.seek(0)
        while True:
            if stop.is_set():raise Paused
            chunk=src.read(1024*1024)
            if not chunk:break
            sha.update(chunk);tick(len(chunk))
    if sha.hexdigest()!=entry['sha']:raise Damaged('SHA-256 校验失败，文件未通过验证。')

def fetch(plan,entry,dest,stop,tick,opener=open_public):
    total=entry['size']
    pos=size_of(dest)
    if pos>total:raise Damaged('临时文件大于预期大小。')
    if stop.is_set():raise Paused
    if pos==total:return
    url=BASE+'/'+plan['repo']+'/resolve/'+plan['rev']+'/'+urllib.parse.quote(entry['path'],safe='/')
    with opener(url,pos) as response:
        code=response.status
        require(code in (200,206),'下载请求未成功。')
        require(response.headers.get('Content-Encoding','identity')=='identity','不支持压缩传输。')
        skip=pos if code==200 else 0
        if code==206:
            require(response.headers.get('Content-Range')==f'bytes {pos}-{total-1}/{total}','服务器返回了错误的续传范围。')
        length=response.headers.get('Content-Length')
        require(length is None or length==str(total-pos+skip),'响应长度不匹配。')
        if skip:
            with dest.open('rb') as src:
                while skip:
                    if stop.is_set():raise Paused
                    chunk=response.read(min(skip,BLOCK))
                    if not chunk:raise ConfigError('下载中断，请继续。')
                    if src.read(len(chunk))!=chunk:raise Damaged('服务端文件与已有片段不同。')
                    skip-=len(chunk)
        safe(dest)
        with dest.open('ab' if dest.exists() else 'xb') as out:
            require(out.tell()==pos,'临时文件已更改。')
            while pos<total:
                if stop.is_set():raise Paused
                chunk=response.read(min(BLOCK,total-pos))
                if not chunk:raise ConfigError('下载中断，已保留进度。')
                require(len(chunk)<=total-pos,'响应超出预期大小。')
                out.write(chunk);pos+=len(chunk);tick(len(chunk))
            out.flush();os.fsync(out.fileno())
            if response.read(1):raise Damaged('下载内容超出预期大小。')

def total(plan):return sum(f['size'] for f in plan['files'])

def ensure_folder(path):
    safe(path).mkdir(exist_ok=True,parents=True)
    require(safe(path).is_dir(),'模型存储位置不可用。')

class Store:
    """A record contains only immutable Hub coordinates, names, lengths and hashes."""
    def __init__(self,root,opener=open_public):
        self.root=Path(root).absolute()
        self.cache=self.root/'Downloads30'
        self.models=self.root/'Models'
        self.opener=opener

    def read(self,key):
        require(type(key) is str and KEY.fullmatch(key),'无效的任务编号。')
        p=self.cache/(key+'.json')
        require(0<size_of(p)<=196608,'下载记录不存在或过大。')
        obj=validate(json.loads(p.read_bytes()))
        require(jobkey(obj)==key,'下载记录已变更。')
        return obj

    def save(self,plan):
        key=jobkey(validate(plan))
        ensure_folder(self.cache)
        dest=self.cache/(key+'.json')
        if safe(dest).exists():
            require(self.read(key)==plan,'记录冲突。')
            return key
        require(len(list(self.cache.glob('*.json')))<96,'下载记录已达 96 项上限。')
        data=json.dumps(plan,ensure_ascii=False).encode()
        require(len(data)<=196608,'下载清单过大。')
        tmp=dest.with_suffix('.'+secrets.token_hex(8)+'.new')
        with tmp.open('xb') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        tmp.rename(dest)
        return key

    def layout(self,key,plan):
        dest=safe(self.models/key)
        ready=dest.exists()
        folder=dest if ready else safe(self.cache/key)
        files=[]
        for entry in plan['files']:
            p=safe(folder/basename(entry))
            if not ready and not p.exists():p=safe(p.with_suffix('.gguf.part'))
            files.append(p)
        return ready,folder,files

    def row(self,key,plan):
        ready,folder,files=self.layout(key,plan)
        sizes=[size_of(p) for p in files]
        broken=any(n>f['size'] or ready and n!=f['size'] for n,f in zip(sizes,plan['files']))
        broken=broken or safe(self.cache/(key+'.bad')).exists()
        status=('invalid' if ready else 'damaged') if broken else ('ready' if ready else 'paused')
        return dict(id=key,repo=plan['repo'],rev=plan['rev'],name=basename(plan['files'][0]),
                    projection=project(plan['files'][-1]['path']),size=total(plan),done=sum(sizes),
                    count=len(files),status=status)

    def listing(self):
        result=[];invalid=0
        if safe(self.cache).exists():
            for p in sorted(self.cache.glob('*.json'))[:96]:
                try:result.append(self.row(p.stem,self.read(p.stem)))
                except (OSError,ValueError,RecursionError):invalid+=1
        return dict(jobs=result,invalid=invalid,folder=str(self.models),free=shutil.disk_usage(self.root).free)

    def execute(self,key,stop,report,verify=False,retry=False):
        plan=self.read(key)
        ready,folder,files=self.layout(key,plan)
        require(ready==verify,'模型已安装，请使用重新校验。' if ready else '请先完成下载。')
        marker=safe(self.cache/(key+'.bad'))
        if not ready:
            if self.row(key,plan)['status']=='damaged':
                require(retry,'临时文件损坏，请确认重新下载。')
                if folder.exists():folder.rename(folder.with_name(key+'.failed-'+secrets.token_hex(6)))
                if marker.exists():marker.unlink()
                ready,folder,files=self.layout(key,plan)
            ensure_folder(folder)
            ensure_folder(self.models)
        def exact_set():
            require(set(folder.iterdir())==set(files),'模型目录中文件与下载记录不一致，已停止。')
        def ticker(phase,initial):
            started=time.monotonic();last=0;done=initial
            def step(delta):
                nonlocal done,last
                done+=delta
                now=time.monotonic()
                if delta and now-last<.24 and done<total(plan):return
                report(id=key,phase=phase,done=done,size=total(plan),
                       speed=int((done-initial)/max(.05,now-started)))
                last=now
            step(0)
            return step
        try:
            if not ready:
                pos=sum(size_of(p) for p in files)
                require(shutil.disk_usage(folder).free>=total(plan)-pos+64*1024**2,
                        '磁盘空间不足。请腾出空间后继续，至少保留 64 MiB。')
                tick=ticker('download',pos)
                for f,p in zip(plan['files'],files):
                    fetch(plan,f,p,stop,tick,self.opener)
            exact_set()
            tick=ticker('verify',0)
            for f,p in zip(plan['files'],files):verify_file(p,f,stop,tick)
            if stop.is_set():raise Paused
            if not ready:
                for i,p in enumerate(files):
                    if p.suffix=='.part':
                        target=safe(p.with_suffix(''))
                        safe(p).rename(target);files[i]=target
                exact_set()
            try:
                for entry,p in zip(plan['files'],files):
                    if entry is plan['files'][0] or project(entry['path']):
                        details=metadata(p)
                        is_proj=details.get('general.type')=='mmproj' or details['general.architecture']=='clip'
                        if is_proj!=project(entry['path']):raise ValueError()
            except (ValueError,OverflowError):
                raise Damaged('文件格式或投影类型与当前读取器不兼容，请选择其他版本。') from None
            if not ready:
                dest=safe(self.models/key)
                require(not dest.exists(),'模型目录被占用。')
                safe(folder).rename(dest)  # Windows rename never replaces an existing directory.
            if marker.exists():safe(marker).unlink()
            return self.models/key
        except Damaged:
            if not marker.exists():safe(marker).open('xb').close()
            raise

    def draft(self,key,role,saved):
        require(sys.platform=='win32','Use the verified pair on macOS.')
        require(role in ('planner','vision'),'请选择模型角色。')
        plan=self.read(key)
        require(self.row(key,plan)['status']=='ready','请先完成下载和校验。')
        warnings=[]
        items=file_items([self.models/key],active()[0],warnings)
        require(len(items)==1,' '.join(warnings) or '没有可用的 GGUF 权重。')
        item=items[0]
        spec=item['spec']
        require(role!='vision' or spec['projector'],'未识别到配套的视觉投影文件，请核对型号或手动配置。')
        require(affinity(item,role)>=0,'此模型与所选角色不匹配，请核对模型用途。')
        other='vision' if role=='planner' else 'planner'
        companion=saved[other]
        require(companion.get('file','').casefold()!=spec['file'].casefold(),'两个角色不能使用相同的文件。')
        hw=hardware()
        require(suitability(item['bytes'],hw)['status']!='large','单个模型估算已超出内存预算，请选更小的量化版本。')
        spec['context']=min(8192,item['limit'] or 8192)
        gpu=hw.get('gpu')
        if gpu and (gpu.get('unified') or gpu['free']*.8>item['bytes']/GIB+2):spec['layers']=99
        return {'version':1,role:role_spec(role,spec,files=True),other:companion}

def error_message(exc):
    if isinstance(exc,ConfigError):return str(exc)
    if isinstance(exc,Paused):return '已暂停。下载可从断点继续，校验需要重新开始。'
    if isinstance(exc,urllib.error.HTTPError):
        exc.close()
        if exc.code in (401,403,404):return '仓库或文件不可公开访问，请核对名称、访问权限和版本。'
        if exc.code==429:return '请求过于频繁，请稍后再试。'
        return '下载服务返回 HTTP '+str(exc.code)+'，请稍后重试。'
    if isinstance(exc,(urllib.error.URLError,http.client.HTTPException,TimeoutError,ConnectionError,ssl.SSLError)):
        return '网络连接中断或不可用，已有进度会保留。请稍后重试。'
    return '无法完成操作，请检查模型目录、磁盘空间或仓库信息。'

class Manager:
    def __init__(self,root,settings,send):
        self.store=Store(root)
        self.settings=settings
        self.send=send
        self.stop=threading.Event()
        self.worker=None
        self.info=self.ticket=self.progress=None
        self.guard=threading.Lock()

    def emit(self,event,**data):
        self.send('modelHub30',event=event,**data)

    def update(self,**data):
        self.progress=data
        self.emit('progress',**data)

    def handle(self,m):
        cmd=m.get('cmd')
        with self.guard:
            if cmd=='pause':
                self.stop.set()
                return
            if self.worker is not None:
                self.emit('busy',progress=self.progress)
                return
            self.stop.clear()
            self.worker=threading.Thread(target=self.run,args=(m,),daemon=True,name='Fold.ModelHub')
            self.worker.start()

    def close(self):
        self.stop.set()
        thread=self.worker
        if thread:thread.join(1)

    def run(self,m):
        data={}
        cmd=m.get('cmd')
        try:
            data=self.dispatch(cmd,m)
        except Exception as exc:
            data=dict(error=error_message(exc),paused=isinstance(exc,Paused))
        try:data.update(self.store.listing())
        except Exception as exc:data.setdefault('error',error_message(exc))
        with self.guard:
            self.worker=self.progress=None
            self.emit('result',cmd=cmd,**data)

    def dispatch(self,cmd,m):
        if cmd=='list':return {}
        if cmd=='search':
            self.ticket=self.info=None
            return dict(results=search(m.get('query')))
        if cmd=='repo':
            self.ticket=self.info=None
            self.info=repository(m.get('repo'))
            return dict(detail=public_repo(self.info))
        if cmd=='quote':
            self.ticket=None
            require(self.info and m.get('rev')==self.info['rev'] and m.get('repo')==self.info['repo'],
                    '仓库信息已变化，请重新选择。')
            plan=manifest(self.info,m.get('index'),m.get('projection'))
            key=jobkey(plan)
            require(not safe(self.store.cache/(key+'.json')).exists(),'该版本已有记录，请在本机列表中继续或校验。')
            free=shutil.disk_usage(self.store.root).free
            require(free>=total(plan)+64*1024**2,'可用磁盘空间不足。')
            token=secrets.token_hex(16)
            self.ticket=(token,plan)
            return dict(quote=dict(token=token,name=basename(plan['files'][0]),size=total(plan),repo=plan['repo'],
                       rev=plan['rev'],files=plan['files'],**suitability(total(plan),self.info['hardware'])))
        if cmd=='start':
            require(self.ticket and m.get('token')==self.ticket[0],'下载确认已失效，请重新选择。')
            _,plan=self.ticket
            self.ticket=None
            key=self.store.save(plan)
        else:
            require(cmd in ('resume','verify','configure','retry'),'未知模型操作。')
            key=m.get('id')
            self.store.read(key)
        self.emit('jobs',**self.store.listing())
        self.store.execute(key,self.stop,self.update,verify=cmd in ('verify','configure'),retry=cmd=='retry')
        if cmd=='configure':
            return dict(config=self.store.draft(key,m.get('role'),self.settings.saved))
        return dict(message='文件完整，SHA-256 校验通过。' if cmd=='verify' else '全部文件已校验并加入本机模型。')
