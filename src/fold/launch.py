"""Run locally with the already installed Python environment."""
import sys, socket, time, secrets, threading
from contextlib import contextmanager
import qwen
from server import RUN, PORT, HERE, PrivateServer, planner_args,model_args,free_port
from model_config import defaults,validate_config,ConfigError,ModelStore
import model_api
from deployment import DATA,STANDALONE
from agent import WORK, interactive

def listening(port):
    with socket.socket() as s:
        s.settimeout(.4)
        return s.connect_ex(('127.0.0.1',port))==0

def check():
    models=qwen.api('/v1/models',timeout=8)['data']
    if not any(m['id']==qwen.MODEL for m in models):
        raise RuntimeError('本机端口的模型 ID 不匹配，未发送任务。')
    props=qwen.api('/props',timeout=8)
    if not props.get('chat_template_caps',{}).get('supports_tool_calls'):
        raise RuntimeError('本机推理模板没有声明工具支持。')
    context=props['default_generation_settings']['n_ctx']
    if qwen.profile['mode']=='gguf':
        if context!=qwen.profile['context'] or (qwen.profile['projector'] and not props.get('modalities',{}).get('vision')):
            raise ConfigError('规划模型实际上下文或投影文件不匹配。')
    print('已就绪',qwen.MODEL,qwen.BASE,'上下文',context)
    return context

def connect_planner(owned,stop,progress):
    spec=qwen.profile
    if spec['mode']=='api':
        progress('connecting')
        qwen.BASE=spec['url'][:-3]
        qwen.local_session=model_api.probe('planner',spec)
        return spec['context']
    custom=spec['mode']=='gguf'
    ports=[] if custom else [p for p in (PORT,8080) if listening(p)]
    if ports:
        progress('connecting')
    else:
        progress('planner')
        port=free_port() if custom else PORT
        qwen.BASE='http://127.0.0.1:'+str(port)
        qwen.local_session=secrets.token_urlsafe(32)
        owned.spawn(model_args('planner',spec,port) if custom else planner_args(),qwen.local_session,RUN/'server.log')
        ports=[port]
    deadline=time.monotonic()+240
    while time.monotonic()<deadline:
        if stop.is_set():raise InterruptedError('已取消启动')
        if owned.process is not None and not owned.running():
            raise RuntimeError('模型服务退出，请检查 '+str(RUN/'server.log'))
        loading=False
        responded=False
        for port in ports:
            qwen.BASE='http://127.0.0.1:'+str(port)
            try:
                if qwen.api('/health',timeout=2).get('status')=='ok':
                    responded=True
                    return check()
            except (RuntimeError,OSError,KeyError,ValueError,AttributeError,TypeError) as exc:
                # A llama.cpp instance already starting on the machine returns 503.
                if str(exc).startswith('HTTP 503'):loading=True
        if not loading and (owned.process is None or responded):
            raise RuntimeError('本机端口上的服务未通过规划模型校验')
        stop.wait(.6)
    raise RuntimeError('模型服务启动超时')

def _check_resources(pair,stop):
    """Commit from a previous local pair can take a moment to become available."""
    from compat33 import preflight, LOW_RAM
    for wait in (2,4,None):
        if stop.is_set():raise InterruptedError('已取消启动')
        try:
            return preflight(pair)
        except ConfigError as exc:
            if (wait is None or str(exc)!=LOW_RAM or pair.get('serial') or
                    not all(pair[k]['mode']=='gguf' for k in ('planner','vision'))):raise
            if stop.wait(wait):raise InterruptedError('已取消启动')

@contextmanager
def local_model(*,warm=False,stop=None,progress=lambda phase:None,config=None,strict=False):
    stop=stop or threading.Event()
    owned=PrivateServer()
    previous=qwen.BASE,qwen.local_session,qwen.profile
    pair=validate_config(defaults() if config is None else config,files=True)
    _check_resources(pair,stop)
    if STANDALONE:
        from discovery29 import duplicate
        duplicate(pair)
    from holo import vision
    old_vision=vision.profile
    rotation=None
    RUN.mkdir(parents=True,exist_ok=True)
    try:
        if stop.is_set():raise InterruptedError('已取消启动')
        qwen.local_session=None
        qwen.configure(pair['planner'])
        vision.configure(pair['vision'])
        if pair.get('serial'):
            from win_pair38 import Rotation
            progress('planner')
            rotation=Rotation(pair,stop)
            qwen.rotation=vision.rotation=rotation
            if warm:vision.start(stop)
            yield dict(nctx=pair['planner']['context'],owned=True,warning='')
            return
        context=connect_planner(owned,stop,progress)
        if stop.is_set():raise InterruptedError('已取消启动')
        warning=''
        if warm:
            progress('vision')
            try:vision.start(stop)
            except Exception as exc:
                if stop.is_set() or strict:raise
                print('视觉模型预加载失败',type(exc).__name__,file=sys.stderr)
                warning='视觉模型加载失败，仍可使用文字任务。请在「模型与资源」重试。'
        if stop.is_set():raise InterruptedError('已取消启动')
        yield dict(nctx=context,owned=owned.running(),warning=warning)
    finally:
        try:
            if 'holo' in sys.modules:sys.modules['holo'].vision.close()
        finally:
            if rotation is not None:
                rotation.close()
                qwen.rotation=vision.rotation=None
            qwen.BASE,qwen.local_session,old=previous
            qwen.configure(old)
            owned.close()
            vision.configure(old_vision)
if __name__=='__main__':
    try:
        store=ModelStore(DATA/'LocalData')
        if STANDALONE and not store.path.exists():raise ConfigError('请先在折页的「模型与资源」中配置两个模型。')
        if store.problem:raise ConfigError(store.problem)
        with local_model(config=store.saved):
            if '--smoke' in sys.argv:qwen.smoke()
            elif '--evaluate' in sys.argv:
                from evaluate import run
                from datetime import datetime
                run(RUN/('run-'+datetime.now().strftime('%Y%m%d-%H%M%S')),range(1,21),3)
            else:interactive()
    except KeyboardInterrupt:
        print('已中断。')
    except Exception as e:
        print('启动或执行失败。',str(e))
        sys.exit(1)
