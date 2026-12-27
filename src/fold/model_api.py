"""Small loopback-only adapter for the OpenAI chat and model-list wire format."""
import base64,io,json,urllib.error,urllib.request
from model_config import endpoint,ConfigError,LABEL,key_for,require

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())

def chat_body(spec,payload):
    body=dict(payload,model=spec['id'])
    if spec['mode']=='api':
        for name in ('chat_template_kwargs','parallel_tool_calls','seed'):
            body.pop(name,None)
    if not spec.get('images',bool(spec.get('projector'))):
        for message in body.get('messages',[]):
            content=message.get('content')
            if isinstance(content,list) and any(p.get('type')=='image_url' for p in content):
                raise ConfigError('此规划模型未启用图片输入，已停止需要二次视觉核验的步骤。')
    return body

def request(spec,key,path,payload=None,timeout=45):
    base=endpoint(spec['url'])
    require(path in ('/v1/models','/v1/chat/completions','/health','/props'),'不支持此模型接口。')
    if path=='/props':return {'default_generation_settings':{'n_ctx':spec['context']}}
    url=base+('/chat/completions' if path=='/v1/chat/completions' else '/models')
    data=None if payload is None else json.dumps(chat_body(spec,payload),ensure_ascii=False).encode('utf-8')
    headers={'Content-Type':'application/json'}
    if key:headers['Authorization']='Bearer '+key
    try:
        with opener.open(urllib.request.Request(url,data,headers),timeout=timeout) as response:
            raw=response.read(4*1024*1024+1)
        require(len(raw)<=4*1024*1024,'模型回复过大。')
        obj=json.loads(raw)
    except urllib.error.HTTPError as exc:
        exc.close()
        raise ConfigError('本机模型接口返回 HTTP '+str(exc.code)+'，请检查接口及授权。') from None
    except (OSError,UnicodeError,json.JSONDecodeError,RecursionError):
        raise ConfigError('本机接口不可用，请确认服务已启动，且提供 /v1/models 和 /v1/chat/completions。') from None
    require(type(obj) is dict,'模型接口回复格式不正确。')
    if path in ('/health','/v1/models'):
        require(isinstance(obj.get('data'),list) and any(isinstance(m,dict) and m.get('id')==spec['id'] for m in obj['data']),
                '模型列表中没有指定的 ID。请按服务返回的名称填写。')
        if path=='/health':return {'status':'ok'}
    else:
        require(isinstance(obj.get('choices'),list) and obj['choices'] and type(obj['choices'][0]) is dict
                and type(obj['choices'][0].get('message')) is dict,'没有收到有效的对话回复。')
    return obj

def check_calls(role,images,ask):
    """Validate synthetic tool or image replies without executing model output."""
    if role=='planner':
        tool=dict(type='function',function=dict(name='fold_probe',description='Local compatibility test, no actions.',
                  parameters=dict(type='object',properties={},additionalProperties=False)))
        msg=ask('Call fold_probe exactly once with no arguments. Do not answer in text.',tools=[tool],tool_choice='auto')
        try:
            calls=msg['tool_calls']
            fn=calls[0]['function']
            ok=len(calls)==1 and calls[0]['id'] and fn['name']=='fold_probe' and json.loads(fn['arguments'])=={}
        except (TypeError,ValueError,IndexError,KeyError):ok=False
        require(ok,'未通过工具调用测试，需要支持标准 tools 和 tool_calls。')
    if images:
        import struct,zlib
        def chunk(name,body):
            return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body))
        white=b'\0'+b'\xff'*1920
        marked=b'\0'+b'\xff'*(384*3)+b'\0'*(161*3)+b'\xff'*(95*3)
        png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',640,384,8,2,0,0,0))+
             chunk(b'IDAT',zlib.compress(white*72+marked*113+white*199))+chunk(b'IEND',b''))
        data='data:image/png;base64,'+base64.b64encode(png).decode('ascii')
        msg=ask([dict(type='image_url',image_url={'url':data}),dict(type='text',
            text='Point to the center of the black rectangle. Only output [x,y] in integers normalized from 0 to 1000.')])
        try:x,y=json.loads(msg['content'])
        except (ValueError,KeyError,TypeError):x=y=None
        require(type(x) is int and type(y) is int and 600<=x<=850 and 188<=y<=480,
                '未通过图片定位测试，需要按 0–1000 坐标返回 [x,y]。')

def probe(role,spec):
    """Use synthetic input only. Never dispatch a tool supplied by a model."""
    try:
        key=key_for(role,spec)
        request(spec,key,'/health',timeout=5)
        def ask(content,**kw):
            payload=dict(messages=[dict(role='user',content=content)],temperature=0,stream=False,max_tokens=160,**kw)
            return request(spec,key,'/v1/chat/completions',payload,timeout=45)['choices'][0]['message']
        check_calls(role,spec['images'],ask)
        return key
    except ConfigError as exc:raise ConfigError(LABEL[role]+' · '+str(exc)) from None
