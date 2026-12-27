"""On-demand private local Holo3.1 service for visual grounding only."""
from pathlib import Path
import atexit,base64,io,json,secrets,socket,time,urllib.error,urllib.request
from hashlib import sha256
from server import RUN,PrivateServer,model_args,free_port
import model_api
from model_config import DEFAULT_IDS,CONTEXTS,role_spec,builtin
from qwen import opener

DIR=Path(builtin('vision')['file']).parent
MODEL=DEFAULT_IDS['vision']
CONTEXT=CONTEXTS['vision']
WEIGHTS=Path(builtin('vision')['file'])
PROJ=Path(builtin('vision')['projector'])
ARTIFACTS={WEIGHTS:(3512031264,'2d943b85707e971e9ca16410bf52b5187b599444f9b9d6ed86da2ca2a113dab4'),
           PROJ:(672424256,'4eca6e6633c5384c4f6e220e1076fd6b96c53bc75baf421c553a8d8ba9649f5f')}
def verify(full=False):
    for path,(length,wanted) in ARTIFACTS.items():
        if not path.is_file() or path.stat().st_size!=length:raise RuntimeError('Holo 模型文件缺失或长度错误 '+path.name)
        if full:
            h=sha256()
            with path.open('rb') as f:
                for block in iter(lambda:f.read(4194304),b''):h.update(block)
            if h.hexdigest()!=wanted:raise RuntimeError('Holo 文件校验失败 '+path.name)
    return True

def image_url(im):
    sink=io.BytesIO()
    im.convert('RGB').save(sink,format='PNG')
    return 'data:image/png;base64,'+base64.b64encode(sink.getvalue()).decode('ascii')

class Vision(PrivateServer):
    def __init__(self):
        super().__init__()
        self.key=None
        self.props={}
        self.calls=0
        self.profile={'mode':'builtin'}
        self.rotation=None
        self.model=MODEL
        self.context=CONTEXT
        self.connected=False
    def configure(self,spec):
        if self.running():raise RuntimeError('请先断开视觉模型。')
        self.profile=spec
        self.model=spec.get('id',MODEL)
        self.context=spec.get('context',CONTEXT)
        self.calls=0
    def running(self):
        if self.rotation is not None:return self.connected and not self.rotation.closed
        if self.profile['mode']=='api':return self.connected
        return super().running()
    def display_name(self):return 'Holo3.1-4B' if self.profile['mode']=='builtin' else self.model
    def request(self,path,payload=None,timeout=45):
        if not self.running():raise RuntimeError('Holo 服务未启动')
        if self.rotation is not None:return self.rotation.request('vision',path,payload,timeout)
        if self.profile['mode']=='api':
            return model_api.request(self.profile,self.key,path,payload,timeout)
        if self.profile['mode']=='gguf' and payload is not None:payload=model_api.chat_body(self.profile,payload)
        data=json.dumps(payload,ensure_ascii=False).encode('utf8') if payload is not None else None
        req=urllib.request.Request(self.url+path,data,{'Content-Type':'application/json','Authorization':'Bearer '+self.key})
        try:
            with opener.open(req,timeout=timeout) as res:return json.load(res)
        except urllib.error.HTTPError as e:
            raise RuntimeError('Holo 本地接口返回 HTTP '+str(e.code)) from e
    def start(self,stop=None):
        if self.running() and self.props:return
        if self.rotation is not None:
            self.props=self.rotation.request('vision','/props')
            self.connected=True
            return
        self.close()
        if self.profile['mode']=='api':
            self.url=self.profile['url']
            self.key=model_api.probe('vision',self.profile)
            self.props={'model_alias':self.model,'modalities':{'vision':True},
                        'default_generation_settings':{'n_ctx':self.context}}
            self.connected=True
            return
        if self.profile['mode']=='builtin':verify()
        else:role_spec('vision',self.profile,files=True)
        port=free_port()
        self.url='http://127.0.0.1:'+str(port)
        self.key=secrets.token_urlsafe(32)
        args=model_args('vision',self.profile,port)
        try:
            self.spawn(args,self.key,RUN/'holo-startup.log')
            end=time.monotonic()+100
            while time.monotonic()<end:
                if stop and stop.is_set():raise InterruptedError('已取消启动')
                if not self.running():raise RuntimeError('Holo 加载失败，请查看 work/state/holo-startup.log')
                try:
                    if self.request('/health',timeout=2).get('status')=='ok':break
                except (OSError,RuntimeError):pass
                time.sleep(.35)
            else:raise RuntimeError('Holo 加载超时')
            p=self.request('/props',timeout=5)
            if p.get('model_alias')!=self.model or not p.get('modalities',{}).get('vision') or p['default_generation_settings']['n_ctx']!=self.context:
                raise RuntimeError('Holo 本机服务或视觉组件不匹配')
            self.props=p
        except BaseException:
            self.close()
            raise
    def close(self):
        self.connected=False
        super().close()
        self.key=None
        self.props={}
    def ask(self,im,prompt,limit=100):
        self.start()
        result=self._ask_once(im,prompt,limit)
        # A single coordinate has no safe interpretation. Only retry a local
        # point request on the same image. A missing target [] stays missing.
        if (self.profile.get('mode') in ('builtin','gguf') and self.rotation is None
                and '[x,y]' in prompt and result.isascii() and result.isdecimal()):
            extra=(' Return one JSON array with exactly two integers: horizontal coordinate first, '
                   'vertical coordinate second. No label or explanation. Return [] if not visible.')
            result=self._ask_once(im,prompt+extra,limit)
            from grounding import parse
            parse(result)
        return result

    def _ask_once(self,im,prompt,limit):
        self.calls+=1
        data=[dict(type='image_url',image_url=dict(url=image_url(im))),dict(type='text',text=prompt)]
        response=self.request('/v1/chat/completions',dict(model=self.model,messages=[dict(role='user',content=data)],
             temperature=0,seed=98,max_tokens=limit,stream=False,chat_template_kwargs=dict(enable_thinking=False)))
        choice=response['choices'][0]
        if choice.get('finish_reason')=='length':raise ValueError('Holo 回复截断')
        return (choice['message'].get('content') or '').strip()

vision=Vision()
atexit.register(vision.close)
