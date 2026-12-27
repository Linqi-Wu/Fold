"""Local OpenAI-compatible tool calls. No remote fallback or third party proxy."""
import json, urllib.request, urllib.error, secrets, sys, os
from contextvars import ContextVar
from contextlib import contextmanager
_meter=ContextVar('local_inference_meter',default=None)

@contextmanager
def measure_requests():
    counts={'qwen':0}
    token=_meter.set(counts)
    try:yield counts
    finally:_meter.reset(token)
from server import PORT
from model_config import DEFAULT_IDS
import model_api
MODEL=DEFAULT_IDS['planner']
BASE='http://127.0.0.1:'+str(PORT)
local_session=None
rotation=None
NoRedirect=model_api.NoRedirect
opener=model_api.opener
profile={'mode':'builtin'}
def configure(spec):
    global MODEL,profile
    profile=spec
    MODEL=spec.get('id',DEFAULT_IDS['planner'])
def display_name():return 'Qwen4' if profile['mode']=='builtin' else MODEL
def api(path,payload=None,timeout=120):
    if path=='/v1/chat/completions' and _meter.get() is not None:_meter.get()['qwen']+=1
    serial=rotation
    if serial is not None:return serial.request('planner',path,payload,timeout)
    spec,session,base=profile,local_session,BASE
    if spec['mode']=='api':
        return model_api.request(spec,session,path,payload,timeout)
    if spec['mode']=='gguf' and payload is not None:payload=model_api.chat_body(spec,payload)
    data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode()
    r=urllib.request.Request(base+path,data,{'Content-Type':'application/json'})
    if session:r.add_header('Authorization','Bearer '+session)
    try:
        with opener.open(r,timeout=timeout) as res:return json.load(res)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code}: '+e.read(420).decode('utf8','replace')) from e

def call(history,tools,seed=31,limit=400):
    result=api('/v1/chat/completions',dict(model=MODEL,messages=history,tools=tools,tool_choice='auto',
        max_tokens=limit,temperature=0.1,top_p=.95,seed=seed,stream=False,parallel_tool_calls=False,
        chat_template_kwargs={'enable_thinking':False,'reasoning_effort':'off'}))
    choice=result['choices'][0]
    msg=choice['message']
    msg.pop('reasoning_content',None)
    msg.pop('reasoning',None)
    if choice['finish_reason']=='length' and not msg.get('tool_calls'):raise RuntimeError('模型输出截断')
    return msg

def vision_point(im,text):
    """Independent local second look, with no tool calls or access to the first guess."""
    from holo import image_url
    parts=[dict(type='image_url',image_url=dict(url=image_url(im))),dict(type='text',text=text)]
    args=dict(model=MODEL,messages=[dict(role='user',content=parts)],temperature=0,max_tokens=64,seed=98,
              chat_template_kwargs={'enable_thinking':False,'reasoning_effort':'off'},stream=False)
    r=api('/v1/chat/completions',args,timeout=75)['choices'][0]
    if r['finish_reason']=='length':return ''
    return r['message'].get('content') or ''

def tool(name,description,**props):
    return dict(type='function',function=dict(name=name,description=description,parameters=dict(type='object',
        properties={k:{'type':'string','description':v} for k,v in props.items()},
        required=list(props),additionalProperties=False)))
def reply(c,value):
    return dict(role='tool',tool_call_id=c['id'],content=json.dumps(value,ensure_ascii=False))
def smoke():
    ts=[tool('read_ticket','读取当前测试票号，无参数')]
    nonce=secrets.token_hex(5)
    history=[dict(role='user',content='请用工具获取当前测试票号，只返回票号。')]
    a=call(history,ts)
    print(a)
    c=a['tool_calls'][0]
    assert c['function']['name']=='read_ticket'
    history += [a,reply(c,{'ticket':nonce})]
    b=call(history,ts)
    print('observed:',nonce,'answer:',b.get('content'))
    assert b.get('content','').strip()==nonce and not b.get('tool_calls')
    print('PASS')
if __name__=='__main__':smoke()
