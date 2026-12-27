"""First-use pair installation. Only pinned public weights, with no network on detection."""
import secrets
import shutil
import threading
import time

import compat33
import discovery29
import modelhub30 as hub
from model_config import ConfigError,require

from pair_core import CATALOG, GIB, ROLES, targets, pending, recommend, desktop_offer, COMPACT


def windows_offer(store,hw,workspace=True,selected=None):
    if not workspace:return dict(problem='workspace')
    if hw.get('backend')=='cpu':return desktop_offer(store,hw,selected)
    offer=recommend(store,hw)
    if selected==COMPACT or (selected is None and offer.get('problem') in ('ram','disk')):
        if hw.get('backend') in ('cuda','unmetered'):
            return desktop_offer(store,dict(hw,backend='cpu',gpu=None),COMPACT)
    return offer


def hardware():
    return compat33.enrich(discovery29.hardware())


def configure(store,offer,hw):
    items=[]
    paths=discovery29.active()[0]
    for role,plan in zip(ROLES,targets(offer['index'])):
        key=hub.jobkey(plan)
        rows=discovery29.file_items([store.models/key],paths,[])
        require(len(rows)==1,'file')
        item=rows[0]
        require(not item['occupied'],'occupied')
        require(bool(item['spec']['projector'])==(role=='vision'),'file')
        items.append(item)
    if offer['index']==COMPACT:
        pair=dict(version=1,serial=True,planner=items[0]['spec'],vision=items[1]['spec'])
        compat33.preflight(pair,hw=hw)
        return pair
    result=discovery29.estimate(hw,items,0,1,offer['profile'])
    require(result['status']=='ok','budget')
    pair=result['config']
    compat33.preflight(pair,hw=hw)
    return pair


class PairInstall:
    def __init__(self,manager,send,apply):
        self.hub=manager
        self.store=manager.store
        self.send=send
        self.apply=apply
        self.lock=threading.Lock()
        self.ticket=None
        self.running=False

    def emit(self,event,**data):
        self.send('pair35',event=event,**data)

    def quote(self,hw,workspace):
        with self.lock:
            self.ticket=None
            if self.running:return dict(problem='busy')
            offer=windows_offer(self.store,hw,workspace)
            if 'problem' not in offer:
                token=secrets.token_hex(16)
                self.ticket=(token,time.monotonic()+1800,offer.copy())
                offer['token']=token
            return offer

    def start(self,token):
        # The same store, lock, stop signal and worker slot are used by manual downloads.
        with self.hub.guard,self.lock:
            if self.hub.worker is not None or self.running:
                self.emit('busy')
                return
            ticket,self.ticket=self.ticket,None
            if not ticket or ticket[0]!=token or time.monotonic()>=ticket[1]:
                self.emit('error',reason='expired')
                return
            self.hub.stop.clear()
            self.running=True
            self.hub.worker=threading.Thread(target=self.run,args=(ticket[2],),daemon=True,name='Fold.Pair')
            self.hub.worker.start()

    def install(self,offer):
        stop=self.hub.stop
        self.emit('checking')
        current=windows_offer(self.store,hardware(),selected=offer['index'])
        require(current.get('index')==offer['index'] and current['remaining']<=offer['remaining'],'changed')
        size=offer['total']
        before=0
        for role,plan in zip(ROLES,targets(offer['index'])):
            if stop.is_set():raise hub.Paused
            key=self.store.save(plan)
            ready=self.store.row(key,plan)['status']=='ready'
            def report(**p):
                self.emit('progress',role=role,phase=p['phase'],done=p['done'],size=p['size'],
                    speed=p['speed'],before=before,total=size)
            self.store.execute(key,stop,report,verify=ready)
            before+=hub.total(plan)
        if stop.is_set():raise hub.Paused
        self.emit('configuring')
        pair=configure(self.store,current,hardware())
        if stop.is_set():raise hub.Paused
        self.apply(pair)

    def run(self,offer):
        error=None
        try:self.install(offer)
        except hub.Paused:error='paused'
        except hub.Damaged:error='damaged'
        except ConfigError as exc:
            reason=str(exc)
            error=reason if reason in ('occupied','budget','changed','busy','file','damaged') else 'check'
        except OSError as exc:error='disk' if getattr(exc,'errno',None)==28 else 'network'
        except Exception:error='check'
        finally:
            with self.hub.guard,self.lock:
                self.hub.worker=None
                self.running=False
        if error:self.emit('error',reason=error)
