"""Bounded dual-model session. The platform supplies only storage and native handoff."""
import base64
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import threading
import time

import model_api
import modelhub30 as hub
from model_config import require, ConfigError, validate_config
from pair_core import ROLES, desktop_offer, targets, COMPACT_CONTEXT, COMPACT_MIN_FREE

CONTEXT=4096
DRAFT_TOOL=dict(type='function',function=dict(name='draft_note',
    description='Prepare one new plain text note for review. Never run a command.',
    parameters=dict(type='object',required=['title','text'],additionalProperties=False,
        properties=dict(title=dict(type='string',description='Short file title without extension'),
                        text=dict(type='string',description='Full text in the requested language')))))


def note(title,text):
    require(type(title) is str and re.fullmatch(r'[\w ()-]{1,64}',title) and title==title.strip()
            and title and not re.fullmatch(r'(?i)con|prn|aux|nul|com\d|lpt\d',title),'title')
    require(type(text) is str and 0<len(text)<=4096 and text.strip()
            and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',text),'text')
    return dict(title=title,text=text.replace('\r\n','\n').replace('\r','\n'))


def parse_draft(message):
    try:
        calls=message['tool_calls']
        require(type(calls) is list and len(calls)==1,'single')
        fn=calls[0]['function']
        require(fn['name']=='draft_note','tool')
        body=json.loads(fn['arguments'])
        require(type(body) is dict and set(body)=={'title','text'},'schema')
        return note(**body)
    except (TypeError,KeyError,ValueError,RecursionError):
        raise ConfigError('draft') from None


def create_note(root,draft):
    clean=note(**draft)
    folder=Path(root)/'Notes'
    hub.ensure_folder(folder)
    path=hub.safe(folder/(clean['title']+'.txt'))
    data=clean['text'].encode('utf8')
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(hub.safe(path).read_bytes()==data,'readback')
    return path


def prepare(store,hardware,chosen,stop,report):
    # Recheck available memory and disk without switching the user's choice.
    offer=desktop_offer(store,hardware(),chosen)
    require(offer.get('index')==chosen,offer.get('problem','changed'))
    paths=[]
    for role,plan in zip(ROLES,targets(chosen)):
        if stop.is_set():raise hub.Paused
        key=store.save(plan)
        require(store.read(key)==plan,'record')
        ready=store.row(key,plan)['status']=='ready'
        folder=store.execute(key,stop,lambda **row:report(role=role,**row),verify=ready)
        paths.append([folder/hub.basename(f) for f in plan['files']])
    return paths


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]


def command(engine,paths,role,port,cores,serial=False):
    from pair_core import server_options
    cmd=[str(engine),'-m',str(paths[0]),'-t',str(max(1,min(8,cores-1))),'--no-warmup']
    if role=='vision':cmd.extend(['--mmproj',str(paths[1])])
    conf=dict(id='fold-'+role,layers=0,context=COMPACT_CONTEXT if serial else CONTEXT)
    if serial:
        cmd+=['-b','256','-ub','128']
        if role=='vision':cmd+=['--image-min-tokens','512','--image-max-tokens','512']
    return cmd+server_options(role,conf,port,role=='vision' and not serial)


def box_center(message):
    """Normalize only a valid compact model box. The usual hit test still decides acceptance."""
    try:
        box=json.loads(message['content'])
        require(type(box) is list and len(box)==4 and all(type(n) is int for n in box),'image')
        x1,y1,x2,y2=box
        require(0<=x1<x2<=1000 and 0<=y1<y2<=1000,'image')
    except (TypeError,ValueError,KeyError,RecursionError):
        raise ConfigError('image') from None
    return dict(content=json.dumps([(x1+x2)//2,(y1+y2)//2]))


class LocalPair:
    def __init__(self,engine):
        self.engine=Path(engine)
        self.children={}
        self.lock=threading.Lock()
        self.serial=None
        self.task_lock=threading.Lock()

    def interrupt(self):
        with self.lock:
            for proc,_,_ in self.children.values():
                if proc.poll() is None:
                    try:proc.terminate()
                    except ProcessLookupError:pass

    def close(self):
        self.serial=None
        self._unload()

    def _unload(self):
        with self.lock:
            children=list(self.children.values())
            self.children.clear()
        for proc,_,_ in children:
            if proc.poll() is None:
                try:proc.terminate()
                except ProcessLookupError:pass
                try:proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(5)

    def ask(self,role,content,**kw):
        with self.task_lock:
            setup=self.serial
            if setup is None:return self._request(role,content,**kw)
            files,cores,stop,available,stamps=setup
            if stop.is_set():raise hub.Paused
            require(available()>=COMPACT_MIN_FREE,'ram')
            require(self._snapshot(files[role])==stamps[role],'changed')
            try:
                self._launch(role,files[role],cores,stop,True)
                if role=='vision':
                    target='button' if 'button' in content[1]['text'] else 'rectangle'
                    prompt='Locate the black '+target+'. Return just the bounding box [x_min,y_min,x_max,y_max] using coordinates normalized to 0-1000.'
                    return box_center(self._request(role,[content[0],dict(type='text',text=prompt)],**kw))
                return self._request(role,content,**kw)
            finally:self._unload()

    @staticmethod
    def _snapshot(files):
        return [(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
                for file in files for s in [hub.safe(file).stat()]]

    def _request(self,role,content,**kw):
        with self.lock:
            require(role in self.children,'offline')
            proc,spec,key=self.children[role]
        require(proc.poll() is None,'offline')
        return self._chat(spec,key,content,**kw)

    @staticmethod
    def _chat(spec,key,content,**kw):
        payload=dict(messages=[dict(role='user',content=content)],temperature=0,stream=False,
                     max_tokens=512,chat_template_kwargs={'enable_thinking':False},**kw)
        return model_api.request(spec,key,'/v1/chat/completions',payload,timeout=180)['choices'][0]['message']

    def _launch(self,role,files,cores,stop,serial):
        port=free_port()
        spec=dict(mode='gguf',id='fold-'+role,images=role=='vision',context=COMPACT_CONTEXT if serial else CONTEXT,
                  url='http://127.0.0.1:'+str(port)+'/v1')
        key=secrets.token_urlsafe(32)
        env={k:v for k,v in os.environ.items() if k.upper() in
             ('SYSTEMROOT','WINDIR','TMPDIR','TMP','TEMP','HOME','LANG','USERPROFILE')}
        env.update(LLAMA_API_KEY=key,PATH='/usr/bin:/bin' if os.name=='posix' else os.environ['SystemRoot']+'\\System32')
        with self.lock:
            if stop.is_set():raise hub.Paused
            proc=subprocess.Popen(command(self.engine,files,role,port,cores,serial),env=env,
                 cwd=self.engine.parent,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                 stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.children[role]=(proc,spec,key)
        end=time.monotonic()+180
        while True:
            if stop.wait(.3):raise hub.Paused
            require(proc.poll() is None and time.monotonic()<end,'engine')
            try:model_api.request(spec,key,'/health',timeout=2)
            except ConfigError:continue
            break

    def start(self,paths,cores,stop,status,available=None):
        self.close()
        files=dict(zip(ROLES,paths,strict=True))
        if available is not None:
            stamps={role:self._snapshot(group) for role,group in files.items()}
            self.serial=files,cores,stop,available,stamps
        try:
            for role in ROLES:
                status(role)
                if available is None:self._launch(role,files[role],cores,stop,False)
                model_api.check_calls(role,role=='vision',lambda content,**opts:self.ask(role,content,**opts))
                if stop.is_set():raise hub.Paused
        except BaseException:
            self.close()
            raise

    def draft(self,goal):
        require(type(goal) is str and 0<len(goal.strip())<=600,'goal')
        message=self.ask('planner','Use draft_note exactly once. Write a short note in the language of the user. '
            'Title must contain only letters, numbers and spaces. User request:\n'+goal,
            tools=[DRAFT_TOOL],tool_choice='auto')
        return parse_draft(message)

    def locate(self,image):
        # Only the app's own rendered action bar. Never accept model-provided coordinates as input events.
        require(type(image) is str and 0<len(image)<350000,'image')
        raw=base64.b64decode(image,validate=True)
        require(raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[16:24]==b'\0\0\2\x80\0\0\1\x80','image')
        message=self.ask('vision',[dict(type='image_url',image_url={'url':'data:image/png;base64,'+image}),
              dict(type='text',text='Point to the center of the black button. Only output [x,y] in integers normalized from 0 to 1000.')])
        try:x,y=json.loads(message['content'])
        except (KeyError,ValueError,TypeError):return False
        return type(x) is int and type(y) is int and 575<=x<=950 and 645<=y<=876


class ExistingPair(LocalPair):
    """Connect to two user-selected loopback APIs. Never own, launch or kill these services."""
    def __init__(self):
        super().__init__('unused')
        self.specs={}

    def connect(self,roles,stop,status):
        require(type(roles) is dict and set(roles)==set(ROLES),'api')
        config={'version':1}
        for role in ROLES:
            raw=roles[role]
            require(type(raw) is dict and set(raw)=={'url','id'},'api')
            config[role]=dict(**raw,mode='api',context=CONTEXT,auth=False,images=role=='vision')
        checked=validate_config(config)
        require(len({(checked[r]['url'],checked[r]['id']) for r in ROLES})==2,'api')
        with self.lock:self.specs={r:checked[r] for r in ROLES}
        try:
            for role in ROLES:
                if stop.is_set():raise hub.Paused
                status(role)
                model_api.request(checked[role],None,'/health',timeout=5)
                model_api.check_calls(role,role=='vision',lambda content,**opts:self.ask(role,content,**opts))
                if stop.is_set():raise hub.Paused
        except BaseException:
            self.close()
            raise

    def ask(self,role,content,**kw):
        with self.lock:spec=self.specs.get(role)
        require(spec is not None,'offline')
        result=self._chat(spec,None,content,**kw)
        with self.lock:
            if self.specs.get(role) is not spec:raise hub.Paused
        return result

    def close(self):
        with self.lock:self.specs.clear()

    interrupt=close
