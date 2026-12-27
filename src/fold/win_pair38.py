"""On-demand CPU inference in the Windows controller. Only the pinned small pair is eligible."""
from pathlib import Path
import threading
import time

from model_config import ConfigError,require,ROLES
from pair_core import COMPACT,COMPACT_CONTEXT,COMPACT_MIN_FREE,GIB,targets


def compact_files(pair):
    files={}
    error='轮换模式仅支持指定的两款轻量模型、CPU 和 2,048 上下文。'
    for role,plan in zip(ROLES,targets(COMPACT)):
        spec=pair[role]
        require(spec['mode']=='gguf' and spec['context']==COMPACT_CONTEXT and spec['layers']==0,error)
        group=[Path(spec['file'])]
        if spec['projector']:group.append(Path(spec['projector']))
        require([p.name.casefold() for p in group]==[f['path'].casefold() for f in plan['files']],error)
        files[role]=group
    return files


def check_budget(hw=None):
    if hw is None:
        import psutil
        from compat33 import commit_available
        ram=psutil.virtual_memory()
        hw=dict(total=ram.total/GIB,free=ram.available/GIB,commit=commit_available())
    commit=hw.get('commit')
    require(hw['total']>=8 and hw['free']>=COMPACT_MIN_FREE and (commit is None or commit>=COMPACT_MIN_FREE),
            '轮换模式需要至少 8 GiB 内存及 4.5 GiB 可用内存和提交额度。请释放内存后重试。')


class Rotation:
    def __init__(self,pair,stop):
        import modelhub30 as hub
        from portable_agent import LocalPair
        self.pair=pair
        self.stop=stop
        self.lock=threading.Lock()
        self.closed=False
        self.active=None
        self.files=compact_files(pair)
        self.stamps={}
        for role,plan in zip(ROLES,targets(COMPACT)):
            files=self.files[role]
            self.stamps[role]=LocalPair._snapshot(files)
            for path,entry in zip(files,plan['files'],strict=True):
                hub.verify_file(path,entry,stop)

    def close(self):
        self.closed=True
        with self.lock:pass

    def request(self,role,path,payload=None,timeout=120):
        import model_api
        from portable_agent import LocalPair
        require(not self.closed and not self.stop.is_set(),'轮换会话已停止。')
        spec=self.pair[role]
        # The UI samples health every six seconds. Polling must never launch a model.
        if path=='/health':
            if self.active is None:check_budget()
            return dict(status='ok')
        if path=='/props':return dict(default_generation_settings=dict(n_ctx=spec['context']))
        require(path=='/v1/chat/completions' and isinstance(payload,dict),'轮换模式不支持此请求。')
        body=model_api.chat_body(spec,payload)
        with self.lock:
            require(not self.closed and not self.stop.is_set(),'轮换会话已停止。')
            check_budget()
            require(LocalPair._snapshot(self.files[role])==self.stamps[role],'模型文件已变化，请重新验证。')
            return self._infer(role,spec,body,timeout)

    def _infer(self,role,spec,body,timeout):
        import secrets
        import psutil
        import model_api
        from deployment import HOME,ENGINE,STANDALONE,STATE
        from portable_agent import command
        from server import PrivateServer,free_port
        server=PrivateServer()
        from deployment import cpu_engine
        engine=(cpu_engine(HOME) if STANDALONE else ENGINE)/'llama-server.exe'
        port=free_port()
        key=secrets.token_urlsafe(32)
        conf=dict(spec,url='http://127.0.0.1:'+str(port)+'/v1')
        args=command(engine,self.files[role],role,port,psutil.cpu_count(logical=False) or 2,True)
        args[args.index('--alias')+1]=spec['id']
        try:
            server.spawn(args,key,STATE/('serial-'+role+'.log'))
            self.active=role,server.process.pid
            deadline=time.monotonic()+180
            while not self.stop.wait(.25) and not self.closed:
                require(server.running() and time.monotonic()<deadline,'轻量模型启动失败，请检查引擎和可用内存。')
                try:model_api.request(conf,key,'/health',timeout=2)
                except ConfigError:continue
                return model_api.request(conf,key,'/v1/chat/completions',body,timeout=max(180,timeout))
            raise InterruptedError('已取消轮换加载。')
        finally:
            try:server.close()
            except BaseException:
                self.closed=True
                raise
            finally:self.active=None
