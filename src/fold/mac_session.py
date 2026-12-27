"""Serial worker that only accepts user actions from the local app."""
from pathlib import Path
import secrets
import threading

import mac_adapter as native
import modelhub30 as hub
from model_config import require, ConfigError
from portable_agent import LocalPair, ExistingPair, prepare, create_note
from pair_core import desktop_offer,COMPACT

ACTIONS={'inspect','start','connect','draft','locate','save','finder','edit','verify','stop'}


class Session:
    def __init__(self,emit,root=None,pair=None):
        self.emit=emit
        self.root=Path(root or native.root_folder())
        self.store=hub.Store(self.root)
        self.pair=pair or LocalPair(native.engine_path())
        self.local=self.pair
        self.stop=threading.Event()
        self.active=False
        self.ready=False
        self.offer=None
        self.preview=None
        self.confirm=None
        self.path=None
        self.original=None
        self.closed=False
        self.step='inspect'

    def progress(self,role):
        self.step=role
        self.send('status',code=role)

    def send(self,event,**data):
        if not self.closed:self.emit(dict(event=event,**data))

    def dispatch(self,body):
        if self.closed or type(body) is not dict:return
        action=body.get('action')
        if type(action) is not str or action not in ACTIONS:return
        if action=='stop':
            self.stop.set()
            if self.active:
                self.send('status',code='stop')
                self.pair.interrupt()
                return
        if self.active:return
        self.active=True
        if action!='stop':self.stop.clear()
        self.send('busy',action=action)
        threading.Thread(target=self.run,args=(action,body),daemon=True).start()

    def run(self,action,body):
        self.step=action
        try:
            self.execute(action,body)
        except hub.Paused:
            self.send('status',code='stopped')
        except FileExistsError:
            self.send('error',code='exists')
        except hub.Damaged:
            self.send('error',code='damaged')
        except ConfigError as e:
            if self.stop.is_set():return
            code=str(e)
            if action=='connect':code='api'
            if code not in ('changed','ram','disk','damaged','engine','draft','ax','goal','offline','image','api'):
                code=('probe' if self.step in ('planner','vision') else 'download') if action=='start' else 'failed'
            self.send('error',code=code)
        except Exception:
            if not self.stop.is_set():
                code='access' if action in ('edit','finder','verify') else 'failed'
                if action=='start':code='probe' if self.step in ('planner','vision') else 'download'
                self.send('error',code=code)
        finally:
            if self.stop.is_set() or self.closed:
                self.pair.close()
                self.pair=self.local
                self.ready=False
                self.preview=self.confirm=None
                self.send('status',code='stopped')
            self.active=False
            self.send('idle',ready=self.ready,canSave=self.confirm is not None,hasFile=self.path is not None,
                      connected=self.pair is not self.local)

    def execute(self,action,body):
        if action=='stop':return
        if action=='inspect':
            hub.ensure_folder(self.root)
            hw=native.hardware()
            if not self.ready:self.offer=desktop_offer(self.store,hw)
            self.send('system',hw=hw,offer=self.offer,ax=native.trusted())
        elif action=='connect':
            require(not self.ready,'offline')
            client=ExistingPair()
            self.pair=client
            try:client.connect(body.get('roles'),self.stop,self.progress)
            except BaseException:
                self.pair=self.local
                raise
            self.ready=True
            self.send('status',code='connected')
        elif action=='start':
            require(not self.ready and self.offer and 'index' in self.offer,'offline')
            chosen=self.offer['index']
            files=prepare(self.store,native.hardware,chosen,self.stop,lambda **data:self.send('progress',**data))
            hw=native.hardware()
            self.offer=desktop_offer(self.store,hw,chosen)
            require(self.offer.get('index')==chosen,self.offer.get('problem','changed'))
            self.send('system',hw=hw,offer=self.offer,ax=native.trusted())
            if chosen==COMPACT:
                self.pair.start(files,hw['cores'],self.stop,self.progress,available=native.available)
            else:
                self.pair.start(files,hw['cores'],self.stop,self.progress)
            self.ready=True
            self.send('status',code='serialReady' if chosen==COMPACT else 'ready')
        elif action=='draft':
            require(self.ready,'offline')
            self.preview=self.confirm=None
            draft=self.pair.draft(body.get('goal'))
            if self.stop.is_set():raise hub.Paused
            self.preview=draft
            self.send('preview',**draft)
        elif action=='locate':
            require(self.ready and self.preview and not self.confirm,'draft')
            if not self.pair.locate(body.get('image')):
                self.send('error',code='miss')
                return
            if self.stop.is_set():raise hub.Paused
            self.confirm=secrets.token_hex(12)
            self.send('located',ticket=self.confirm)
        elif action=='save':
            require(self.ready and self.preview and self.confirm and self.confirm==body.get('ticket'),'draft')
            if self.stop.is_set():raise hub.Paused
            draft=self.preview
            self.confirm=None
            self.preview=None
            self.path=create_note(self.root,draft)
            self.original=draft['text'].encode('utf8')
            self.send('saved',name=self.path.name)
        elif action in ('finder','edit'):
            native.handoff(self.root,self.path,self.original,action)
            self.send('status',code='opened')
        elif action=='verify':
            ok=native.textedit_matches(self.root,self.path,self.original)
            self.send('status',code='matched' if ok else 'unavailable')
        else:raise ConfigError('action')

    def shutdown(self):
        self.closed=True
        self.stop.set()
        self.pair.close()
