"""Local JSON lines bridge. One serialized model worker and independent live status reads."""
import sys,os,threading,queue,json,subprocess,re,time,traceback
import sqlite3
from pathlib import Path
from contextlib import redirect_stdout
import psutil
from server import HERE,RUN,PORT
from deployment import DATA,STANDALONE
from launch import local_model,listening
from center_core import Controller,details,number,text as task_text
from holo import vision
from model_config import ModelStore,ConfigError,validate_config,ROLES,LABEL
import model_api
from scheduler import Queue as Schedule,sample_load
import qwen
import background_mode
import binding61
import assist
import pending69
import filename71
import local70
import listing83
import agents90
from agents91 import AgentCenter
from permissions92 import Gate
from sharing94 import MemoryHub
from collab95 import Collaboration
from project96 import Project

pipe=sys.stdout
sys.stdout=sys.stderr
lock=threading.Lock()
def send(kind=None,/,**msg):
    if kind is None:kind=msg.pop('type')
    line=json.dumps(dict(msg,type=kind),ensure_ascii=False,allow_nan=False,separators=(',',':'))
    with lock:
        pipe.write(line+'\n')
        pipe.flush()
def gpu():
    try:
        args=[str(Path(os.environ['WINDIR'])/'System32'/'nvidia-smi.exe'),
              '--query-gpu=name,memory.total,memory.used,utilization.gpu','--format=csv,noheader,nounits']
        result=subprocess.run(args,capture_output=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW)
        for row in result.stdout.decode('utf8','replace').splitlines():
            name,total,used,pct=[x.strip() for x in row.split(',')]
            if total.isdigit() and used.isdigit():
                return dict(name=name,total=int(total),used=int(used),pct=int(pct) if pct.isdigit() else None)
    except (OSError,subprocess.SubprocessError,ValueError):pass
    return None
def rss():
    rotation=qwen.rotation
    if rotation is not None:
        values=dict(q=0,h=0)
        active=rotation.active
        if active:
            try:values['q' if active[0]=='planner' else 'h']=round(psutil.Process(active[1]).memory_info().rss/1048576)
            except psutil.Error:pass
        return values
    values={'q':[],'h':[]}
    for p in psutil.process_iter(['name']):
        if (p.info['name'] or '').lower()!='llama-server.exe':continue
        try:
            proc=vision.process
            args=p.cmdline()
            if proc and proc.pid==p.pid:name='h'
            elif qwen.MODEL in args and qwen.BASE.rsplit(':',1)[-1] in args:name='q'
            else:continue
            values[name].append(round(p.memory_info().rss/1048576))
        except (psutil.Error,OSError):pass
    return {k:v[0] if len(v)==1 else None for k,v in values.items()}

def main(test):
    background_mode.configure(True)
    # On Windows openpyxl may initialize NumPy's native runtime on first import.
    # Do it before the main thread waits on stdin and other threads start subprocesses.
    try:import openpyxl
    except ImportError:pass  # Non-Office workflows still work without this dependency.
    if test:
        from secondary_screen import target
        target()
        base=RUN/test
        second=test.startswith('stage25-') and (base/'second').is_dir() and (base/'gui.json').is_file() and not (base/'second'/'gui.json').exists()
        if test.startswith('stage8-'):
            from phase8_test import seed
            seed(base)
        elif (base/'LocalData').exists() and not second:raise ValueError('拒绝复用测试库')
        folder=base/'Workspace';mem=base/'LocalData'
    else:folder=DATA/'Workspace';mem=DATA/'LocalData'
    from language31 import preference
    send('language31',**preference(mem))
    settings=ModelStore(mem)
    from first_run32 import FirstRun, GuideError, diagnose, report as alpha_report
    guide=FirstRun(folder)
    from modelhub30 import Manager
    hub30=Manager(base if test else DATA,settings,send)
    if test.startswith('stage27-'):
        settings.commit(json.loads((base/'fixture.json').read_text(encoding='utf8')))
    switching={'next':None,'checking':False,'auto':False}
    scans={'running':False,'request':None,'result':None}
    def scan_models(request,folder,url):
        try:
            from discovery29 import discovery
            snapshot=discovery(settings.saved,folder,url)
            snapshot['checks32']=diagnose(guide.folder,snapshot['hardware'])
            if first_use() and not switching['next']:
                snapshot['auto35']=pair35.quote(snapshot['hardware'],snapshot['checks32']['workspace'])
            scans.update(result=snapshot,request=request)
            send('discovered29',request=request,**snapshot)
        except Exception as exc:
            send('discovered29',request=request,error=str(exc) if isinstance(exc,ConfigError) else '本机检测未完成，请稍后重试或手动配置。')
        finally:scans['running']=False
    def first_use():
        return STANDALONE and not settings.path.exists() and not settings.problem
    def publish_config(message='',error=False):
        initial=first_use()
        send('modelConfig',**settings.view(),switching=switching['next'] is not None,message=message,error=error,
             standalone=STANDALONE,firstUse=initial,
             local70=initial and archive47 is not None and switching['next'] is None)
    def check_draft(pair,request):
        try:
            from compat33 import preflight
            preflight(pair,live=ready.is_set())
            results=[]
            for role in ROLES:
                spec=pair[role]
                if spec['mode']=='api':
                    model_api.probe(role,spec)
                    verdict='工具调用通过' if role=='planner' else '合成图片定位通过'
                    if role=='planner' and spec['images']:verdict+='，图片定位通过'
                elif spec['mode']=='gguf':verdict='文件头和参数有效，应用时加载验证'
                else:verdict='沿用原有启动配置'
                results.append(LABEL[role]+' · '+verdict)
            send('modelCheck',request=request,message='\n'.join(results),error=False)
        except Exception as exc:
            send('modelCheck',request=request,message=str(exc) if isinstance(exc,ConfigError) else '接口不兼容，请检查模型服务。',error=True)
        finally:switching['checking']=False
    stop=threading.Event()
    refresh=threading.Event()
    files_changed=threading.Event()
    picker_requests=queue.Queue(maxsize=1)
    busy=threading.Event()
    ready=threading.Event()
    reconnect=threading.Event()
    pause_vision=threading.Event()
    stop_bench=threading.Event()
    stop_mission=threading.Event()
    observing=threading.Event()
    from watch45 import Watch, private_pair, intent
    watch = Watch(send, diagnostic=(lambda err, line: print('watch45', err, line)) if test else None,
                  allowed=lambda: ready.is_set() and not stop.is_set()
                  and not observing.is_set() and private_pair())
    queue_in=queue.Queue()
    review=assist.Review()
    def review_enabled():
        return (state.get('owned') is True and ready.is_set() and not stop.is_set()
                and not permissions.halted.is_set() and not observing.is_set()
                and switching['next'] is None and not switching['checking'])
    state={'id':0,'thread72':'','status':'starting','nctx':None,'err':'','phase':'','active':0,
           'startup':'connecting','owned':None,'warning':''}
    def report(exc,request=None):
        if test:traceback.print_exc()
        error=str(exc)[:260] if isinstance(exc,ValueError) else '操作未完成，请检查本地服务和输入。'+type(exc).__name__
        event=binding61.picker_event(exc,request)
        if event.get('editAgreement') and review_enabled():
            review.issue(exc,request,event,state['thread72'])
        send('error',text=error,**event)
    def controller():
        c=Controller(folder,mem,bool(test))
        c.intent_enabled=review_enabled
        return c
    # This connection is used only by the pipe reader for pause requests.
    reader=controller()
    from conversations47 import Archive,LinkedPanels
    panels47=LinkedPanels(reader.w.root,send)
    try:archive47=Archive(reader.w.root,mem)
    except Exception:archive47=None
    initial_files=local70.Local(reader,archive47)
    def initial_detail(item):
        if STANDALONE and not ready.is_set():
            initial_files.decorate(item)
        return item
    def recent47():
        if archive47 is None:
            send('history47',event='unavailable')
        else:
            send('history47',event='recent',**archive47.index(limit=4))
    def saved47(data):
        state['thread72']=data.get('id','')
        send('history47',event='saved',data=data)
        recent47()
    calendar=Schedule(reader.db.conn,folder)
    calendar.reconcile()
    dispatch=threading.Lock()
    health={'load':None,'online':False,'sampled':0}
    from autopair35 import PairInstall
    def apply_first_pair(pair):
        with dispatch:
            if (not first_use() or ready.is_set() or stop.is_set() or switching['next'] is not None or
                    switching['checking'] or observing.is_set() or busy.is_set() or hub30.stop.is_set()):
                raise ConfigError('busy')
            pair=validate_config(pair,files=True)
            initial_files.clear()
            guide.proof={}
            switching.update(next=pair,auto=True)
            state.update(status='starting',err='',startup='connecting')
            send('pair35',event='loading')
            publish_config()
            reconnect.set()
    pair35=PairInstall(hub30,send,apply_first_pair)
    def current_load():
        return health['load'] if time.monotonic()-health['sampled']<12 else None
    def submit(m,phase):
        with dispatch:
            if permissions.halted.is_set():
                if m['action']=='tick':return
                raise ValueError('已紧急停止。请先在权限中心解除停止。')
            if observing.is_set() and m['action'] not in ('teach','sequence'):
                if m['action']=='tick':return
                raise ValueError('请先在「操作示教」结束观察或取消，再执行其他任务')
            if busy.is_set() or not ready.is_set() or stop.is_set() or switching['next'] is not None:
                if m['action']=='tick':return
                raise ValueError('已有任务正在处理或模型正在连接，请稍后重试')
            state.update(phase=phase,active=0)
            busy.set()
            send('busy',value=True,phase=phase)
            queue_in.put(m)
    def focus(n):
        if stop.is_set() or permissions.halted.is_set():raise ValueError('任务已暂停，未执行后续步骤。')
        state.update(id=n,active=n)
        refresh.set()
        send('focus',id=n)
    def before_setup(message):
        # The model worker is waiting for configuration. Only the short local
        # path runs on this thread, serialized with model switches and approvals.
        with dispatch:
            if (not first_use() or state['status']!='setup' or stop.is_set() or ready.is_set()
                    or busy.is_set() or observing.is_set() or switching['next'] is not None
                    or switching['checking'] or pair35.running or hub30.worker is not None):
                raise ValueError(local70.BUSY)
            if message['action']!='ask' and message.get('id')!=state['id']:
                raise ValueError(local70.EXPIRED)
            busy.set()
            send('busy',value=True,phase='正在核对本地文件 / Checking local file')
            try:
                initial_files.handle(message,focus,saved47)
                if state['active']:
                    send('detail',item=initial_detail(details(reader.w,state['active'])))
            finally:
                state.update(phase='',active=0)
                if listing83.may_change(message):files_changed.set()
                busy.clear()
                refresh.set()
            # Errors are reported by the pipe reader before its single idle event.
            send('busy',value=False,phase='')
    def work():
        import pythoncom
        pythoncom.CoInitialize()
        c=controller()
        from mcp_hub import Hub
        from real_bench import run as benchmark,new_folder,recent
        send('benchmark',history=recent())
        import acceptance34
        send('quality34',history=acceptance34.recent())
        import practice23
        send('practice',data=practice23.latest())
        hub=Hub(c.db.conn)
        jobs=Schedule(c.db.conn,folder)
        if test.startswith('stage17-'):
            from phase17_injections import TestHost as Conductor
        else:
            from recovery import RecoveryConductor as Conductor
        flow=Conductor(folder,c.db.conn,bool(test))
        if test.startswith('stage23-'):
            from phase23_test import seed_recipe
            seed_recipe(flow)
        flow.progress=lambda:send('pipeline',data=flow.view())
        flow.interrupted=lambda:stop.is_set() or pause_vision.is_set()
        flow.progress()
        from studio19 import Studio
        studio=Studio(folder,c.db.conn,bool(test))
        studio.progress=lambda:send('studio',data=studio.view())
        studio.interrupted=lambda:stop.is_set() or pause_vision.is_set()
        studio.progress()
        from teaching20 import Teacher
        from sequence21 import Sequence
        teacher=Teacher(folder,c.db.conn,bool(test))
        seq=Sequence(folder,c.db.conn,bool(test))
        from adapt22 import Adapter
        adapter=Adapter(folder,c.db.conn,bool(test),scope=set() if test else None)
        from dialogue26 import Dialogue as Mission
        mission=Mission(folder,c.db.conn,bool(test),scope=set() if test else None)
        if test.startswith(('stage24-','stage25-','stage26-')):
            from phase22_test import seed,scope
            mission.bot.scope=scope(test[-6:])
            if not second:seed(mission.bot)
        mission.progress=lambda:send('mission',data=mission.view())
        mission.interrupted=stop_mission.is_set
        mission.stopping=stop.is_set
        mission.progress()
        if test.startswith('stage22-'):
            from phase22_test import seed,scope
            adapter.scope=scope(test[-6:])
            seed(adapter)
        def adapt_view():send('adaptation',data=adapter.view())
        adapter.progress=adapt_view
        def sync_observation():
            if teacher.recording or seq.recording:observing.set()
            else:observing.clear()
        def sequence_view():
            sync_observation()
            send('sequence',data=seq.view())
        def teach_view():
            sync_observation()
            send('teaching',data=teacher.view())
        teacher.progress=teach_view
        teacher.interrupted=lambda:stop.is_set() or pause_vision.is_set()
        seq.progress=sequence_view
        seq.interrupted=teacher.interrupted
        adapter.interrupted=teacher.interrupted
        adapt_view()
        sequence_view()
        teach_view()
        send('hub',data=hub.view())
        c.desk.progress=lambda:send('desktop',data=c.desk.view())
        c.desk.interrupted=lambda:stop.is_set() or pause_vision.is_set()
        try:
            while not stop.is_set():
                try:
                    state.update(status='starting',err='',startup='connecting',nctx=None,owned=None,warning='')
                    candidate=switching['next']
                    if settings.problem and candidate is None:raise ConfigError(settings.problem)
                    if first_use() and candidate is None:
                        state.update(status='setup',startup='',err='请先在「模型与资源」中配置两个模型。')
                        while not stop.is_set() and not reconnect.wait(.5):pass
                        reconnect.clear()
                        continue
                    pair=candidate or settings.saved
                    if STANDALONE and any(pair[r]['mode']=='builtin' for r in ROLES):
                        raise ConfigError('独立版请为两个角色选择本机文件或本机接口。')
                    planner_mode=pair['planner']['mode']
                    if planner_mode=='gguf' or (planner_mode=='builtin' and not (listening(PORT) or listening(8080))):
                        delay=jobs.startup_delay(current_load())
                        if delay:
                            if candidate is not None:raise ConfigError(delay+'，暂不更换模型。')
                            state.update(err=delay+'，已延后加载本机模型')
                            stop.wait(2)
                            continue
                    guide.proof={}
                    with local_model(config=pair,strict=candidate is not None,warm=True,stop=stop,progress=lambda stage:state.update(startup=stage)) as models:
                        if pair.get('serial') or switching['auto']:
                            if switching['auto']:send('pair35',event='testing')
                            checks=guide.probe(qwen,vision)
                            if stop.is_set():break
                            if not (checks.get('planner') and checks.get('vision')):
                                raise ConfigError('双模型能力检查未通过，已保留已校验的文件。')
                        if candidate is not None:
                            if switching['auto'] and settings.path.exists():raise ConfigError('已有模型设置，请重新打开折页。')
                            settings.commit(candidate)
                            switching['next']=None
                            if switching['auto']:
                                switching['auto']=False
                                send('pair35',event='ready')
                            c.dialog=[]
                            publish_config('双模型已切换并保存。新对话将使用当前配置。')
                        c.window48=models.get('nctx')
                        state.update(status='ready',startup='',**models)
                        ready.set()
                        while not stop.is_set():
                            try:cmd=queue_in.get(timeout=.15 if observing.is_set() else .3)
                            except queue.Empty:
                                if not busy.is_set() and ready.is_set() and not stop.is_set() and not permissions.halted.is_set():
                                    watch.step()
                                if observing.is_set() and not stop.is_set() and not permissions.halted.is_set():
                                    try:(seq if seq.recording else teacher).poll()
                                    except Exception as exc:report(exc)
                                continue
                            if cmd is None:break
                            try:
                                if cmd['action']=='reviewAgreement':
                                    result=review.result(cmd,state['thread72'],review_enabled)
                                    send('reviewAgreement',**result,**assist.correlation(cmd))
                                    continue
                                if permissions.halted.is_set():raise ValueError('已紧急停止。')
                                if cmd['action']=='probe32':
                                    send('guide32',event='proof',checks=guide.probe(qwen,vision))
                                    result=''
                                elif cmd['action']=='tick':
                                    from scheduled_flow import execute
                                    execute(jobs,cmd['id'],current_load,lambda:stop.is_set() or permissions.halted.is_set(),bool(test))
                                    send('studioLibrary',library=studio.library())
                                    result=''
                                elif cmd['action']=='mission':
                                    try:mission.act(cmd)
                                    finally:
                                        mission.progress()
                                        if cmd.get('cmd') in ('run','step'):adapt_view()
                                    result=''
                                elif cmd['action']=='adapt':
                                    if any(v.state not in ('idle','verified','failed') for v in (teacher,seq)):
                                        raise ValueError('请先完成或取消当前示教')
                                    try:adapter.act(cmd)
                                    finally:
                                        adapt_view()
                                        if cmd.get('cmd') in ('run','step'):
                                            teach_view()
                                            sequence_view()
                                            c.desk.progress()
                                    result=''
                                elif cmd['action']=='sequence':
                                    if teacher.state not in ('idle','failed','verified'):
                                        raise ValueError('请先结束单窗口示教')
                                    try:seq.act(cmd)
                                    finally:
                                        sequence_view()
                                        if cmd.get('cmd') in ('save','toggle','run','step'):adapt_view()
                                    result=''
                                elif cmd['action']=='teach':
                                    if seq.state not in ('idle','failed','verified'):
                                        raise ValueError('请先结束参数示教')
                                    try:teacher.act(cmd)
                                    finally:
                                        teach_view()
                                        if cmd.get('cmd') in ('save','run','step'):
                                            c.desk.progress()
                                            adapt_view()
                                    result=''
                                elif cmd['action']=='studio':
                                    try:studio.act(cmd)
                                    finally:studio.progress()
                                    result=''
                                elif cmd['action']=='practiceRun':
                                    try:
                                        practice23.run(cmd.get('policy'),cmd.get('repeat',''),
                                            lambda d:send('practice',data=d),
                                            lambda:stop.is_set() or stop_bench.is_set(),
                                            os.getppid() if test else None,
                                            base if test.startswith('stage23-') else None)
                                    except Exception:
                                        send('practice',data=practice23.latest())
                                        raise
                                    result=''
                                elif cmd['action']=='benchReplay':
                                    from real_bench import replay
                                    data=replay(cmd.get('run'),cmd.get('key'),os.getppid() if test else None)
                                    if not data['complete']:raise ValueError('复测中断，请核对副屏')
                                    send('benchmark',replay=data)
                                    result=''
                                elif cmd['action']=='quality34':
                                    try:
                                        acceptance34.run(lambda data:send('quality34',current=data),
                                            lambda:stop.is_set() or stop_bench.is_set(),host=os.getppid() if test else None)
                                    except Exception:
                                        send('quality34',history=acceptance34.recent())
                                        raise
                                    result=''
                                elif cmd['action']=='runBenchmark':
                                    try:
                                        d=base if test.startswith('stage13-') else new_folder()
                                        benchmark(d,lambda data:send('benchmark',current=data),
                                                  lambda:stop.is_set() or stop_bench.is_set(),os.getppid() if test else None)
                                    except Exception:
                                        send('benchmark',history=recent())
                                        raise
                                    result=''
                                elif cmd['action']=='mcp':
                                    try:hub.act(cmd)
                                    finally:send('hub',data=hub.view())
                                    result=''
                                elif cmd['action']=='pipeline':
                                    try:flow.act(cmd)
                                    finally:flow.progress()
                                    result=''
                                elif cmd['action']=='desktop':
                                    try:c.desk.act(cmd)
                                    finally:
                                        c.desk.progress()
                                        if cmd.get('cmd') in ('exploreToggle','exploreSave','exploreRun','exploreStep'):
                                            teach_view()
                                            sequence_view()
                                            adapt_view()
                                    result=''
                                elif cmd['action']=='ask' and 'thread47' in cmd:
                                    if archive47 is None:raise ValueError('本地历史不可用，请检查存储位置。')
                                    try:result=archive47.ask(c,cmd,focus,panels47,saved47)
                                    except pending69.NeedText:result=''
                                else:result=c.perform(cmd,focus)
                                if result:send('reply' if cmd['action']=='ask' else 'notice',text=result)
                            except Exception as exc:report(exc,cmd)
                            finally:
                                if vision.running() and vision.props:state['warning']=''
                                state.update(phase='',active=0)
                                with dispatch:
                                    if listing83.may_change(cmd):files_changed.set()
                                    busy.clear();refresh.set()
                                    send('busy',value=False,phase='')
                        ready.clear()
                except Exception as exc:
                    if stop.is_set():break
                    if test:traceback.print_exc()
                    ready.clear()
                    why=str(exc) if isinstance(exc,ConfigError) else ('视觉模型加载失败，请检查文件或接口。' if state['startup']=='vision' else '规划模型连接失败，请检查本机服务和模型文件。')
                    if switching['next'] is not None:
                        switching['next']=None
                        if switching['auto']:
                            switching['auto']=False
                            send('pair35',event='error',reason='proof' if guide.proof else 'load')
                        publish_config(why+(' 未保存更改，请检查两个角色的设置。' if first_use() else ' 未保存更改，正在恢复原配置。'),True)
                        continue
                    state.update(status='offline',startup='',err=why)
                    if not stop.is_set():
                        while not stop.is_set() and not reconnect.wait(.5):pass
                        reconnect.clear()
        finally:
            if test.startswith(('stage24-','stage25-','stage26-')):
                directory=base/'second' if second else base
                (directory/'dispatch.json').write_text(json.dumps(mission.bot.native.applied),encoding='utf8')
            if test.startswith('stage22-'):
                (base/'dispatch.json').write_text(json.dumps(adapter.native.applied),encoding='utf8')
            if test.startswith('stage21-'):
                (base/'dispatch.json').write_text(json.dumps(seq.native.applied),encoding='utf8')
            if test.startswith('stage20-'):
                (base/'dispatch.json').write_text(json.dumps(teacher.d.native.applied),encoding='utf8')
            if test.startswith(('stage10-','stage11-','stage14-')):
                (base/'dispatch.json').write_text(json.dumps(c.desk.native.applied),encoding='utf8')
            c.close()
            pythoncom.CoUninitialize()
    def monitor():
        c=controller()
        jobs=Schedule(c.db.conn,folder)
        previous_jobs=None
        check_jobs=0
        last=None;previous=None;tick=0
        try:
            while not stop.is_set():
                try:
                    now=time.monotonic()
                    if now>=check_jobs or refresh.is_set():
                        check_jobs=now+2
                        jobs.due()
                        key=jobs.candidate(current_load(),ready.is_set() and health['online'])
                        view=jobs.view()
                        if view!=previous_jobs:
                            send('scheduler',data=view,alert=bool(previous_jobs and view['unread']>previous_jobs['unread']))
                            previous_jobs=view
                        if key and not busy.is_set() and not permissions.halted.is_set():
                            submit(dict(action='tick',id=key),'正在执行定时任务 #'+str(key))
                    # A job selection or preview refreshes the task state, not
                    # the workspace. The 2 s file timer runs independently.
                    if (refresh.is_set() or now>=tick or files_changed.is_set()
                            or display_files.due(now) or not picker_requests.empty()):
                        refresh.clear()
                        try:
                            serial83=picker_requests.get_nowait()
                        except queue.Empty:
                            serial83=None
                        force=files_changed.is_set()
                        if force:files_changed.clear()
                        try:
                            names=display_files.read(now,c.file_names,force=force or serial83 is not None)
                        except Exception:
                            if serial83 is not None:send('files83',serial=serial83,status='error')
                            raise
                        finally:
                            if serial83 is not None:picker_requests.task_done()
                        if serial83 is not None:
                            send('files83',serial=serial83,status='ok',files=names)
                        obj=c.snapshot(state['id'],display_files=names)
                        initial_detail(obj.get('detail'))
                        if obj!=last:send(**obj);last=obj
                        tick=now+2
                    elif busy.is_set() and state['id']:
                        item=initial_detail(details(c.w,state['id']))
                        if item!=previous:send('detail',item=item);previous=item
                except Exception:
                    if test:traceback.print_exc()
                stop.wait(.32)
        finally:c.close()
    def telemetry():
        psutil.cpu_percent()
        alive=None;next_check=0;visual_ok=True;checked_pair=None
        while not stop.is_set():
            try:
                if not ready.is_set() or checked_pair is not qwen.profile:
                    alive=None;next_check=0;visual_ok=True;checked_pair=qwen.profile
                if ready.is_set() and time.monotonic()>=next_check:
                    try:alive=qwen.api('/health',timeout=2).get('status')=='ok'
                    except ConfigError as exc:
                        alive=False
                        if qwen.rotation is not None:state['err']=str(exc)
                    except Exception:alive=False
                    if alive and qwen.rotation is not None:state['err']=''
                    visual_ok=True
                    if vision.profile['mode']=='api' and vision.running():
                        try:vision.request('/health',timeout=2)
                        except Exception:visual_ok=False
                    next_check=time.monotonic()+6
                if not ready.is_set() or checked_pair is not qwen.profile:alive=None
                health['load']=sample_load()
                health['sampled']=time.monotonic()
                health['online']=alive is True
                ram=psutil.virtual_memory()
                send('metrics',cpu=health['load'][1],ram=dict(total=round(ram.total/1048576),used=round((ram.total-ram.available)/1048576),pct=ram.percent),
                     gpu=gpu(),rss=rss(),status='lost' if ready.is_set() and alive is False else state['status'],
                     serial=qwen.rotation is not None,error=state['err'],nctx=state['nctx'],hctx=vision.context,
                     visual=visual_ok and vision.running() and bool(vision.props),calls=vision.calls,
                     startup=state['startup'],owned=state['owned'],warning=state['warning'] if visual_ok else '视觉接口失去连接，请检查本机服务。')
            except Exception:
                health.update(load=None,online=False)
                if test:traceback.print_exc()
            stop.wait(2.5)
    publish_config()
    send('quiet',enabled=background_mode.enabled())
    initial_state=reader.snapshot()
    display_files=listing83.View(initial_state['files'],time.monotonic())
    agent_registry=agents90.Registry()
    agent_center=AgentCenter(mem,agent_registry)
    permissions=Gate(agent_center,folder)
    sharing=None
    if archive47 is not None:
        try:sharing=MemoryHub(archive47,permissions)
        except (OSError,ValueError,sqlite3.Error):permissions._fault()
    collab=Collaboration(permissions)
    project=Project(permissions)
    def signal92():
        if permissions.halted.is_set():
            collab.cancel()
            project.cancel()
            stop_mission.set()
            stop_bench.set()
            pause_vision.set()
            watch.stop()
            if state['active']:
                try:reader.w.pause(state['active'])
                except (ValueError,KeyError):pass
            refresh.set()
        send('safety92',stopped=permissions.halted.is_set())
    signal92()
    send(**initial_state)
    del initial_state
    recent47()
    if test.startswith(('stage9-','stageui-','stage27-')):send('testReady',suffix=test[-6:])
    if test.startswith(('stage10-','stage11-','stage12-','stage13-','stage14-','stage15-','stage16-','stage17-','stage18-','stage19-','stage20-','stage21-','stage22-','stage23-','stage24-','stage25-','stage26-')):send('testReady',suffix=test[-6:])
    threads=[threading.Thread(target=fn,daemon=True) for fn in (work,monitor,telemetry)]
    for t in threads:t.start()
    try:
        format_offer = None
        for line in sys.stdin:
            # Any new command spends the offer, including a malformed request.
            prior_offer, format_offer = format_offer, None
            m=None
            try:
                if len(line)>16000:raise ValueError('输入过长')
                m=json.loads(line)
                if type(m)!=dict:raise ValueError('消息无效')
                action=m.get('action')
                if (action in ('ask','models27','reconnect','shutdown','permissions92','reset','select',
                               'watch45','approve','reject','pipeline','pair35')
                        or action=='history47' and m.get('cmd') in ('open','lookup','fresh','remove')):
                    review.clear()
                if action=='reviewAgreement':
                    ref=assist.correlation(m)
                    if not ref:
                        review.clear()
                        continue
                    try:
                        if not review_enabled():raise ValueError()
                        submit(m,'正在用本机模型整理原请求 / Reviewing your request locally')
                    except ValueError:
                        review.clear()
                        send('reviewAgreement',draft='',reason='unavailable',**ref)
                        if not busy.is_set():send('busy',value=False,phase='')
                    continue
                if action in ('project96','nativePick96','nativePick98','nativeFolder99'):
                    available=not (busy.is_set() or observing.is_set() or stop.is_set() or collab.running() or
                                   switching['checking'] or switching['next'] is not None)
                    result96=project.handle(m,available=available,native=action in ('nativePick96','nativePick98','nativeFolder99'))
                    if m.get('cmd') in ('example','example98','example99','export','apply','undo'):refresh.set()
                    if permissions.fault:signal92()
                    send('project96',**result96)
                    continue
                if action=='collab95':
                    available=not (project.running() or busy.is_set() or observing.is_set() or stop.is_set() or
                                   switching['checking'] or switching['next'] is not None)
                    result95=collab.handle(m,available=available)
                    if result95.get('created'):refresh.set()
                    if permissions.fault:signal92()
                    send('collab95',**result95)
                    continue
                if action=='sharing94':
                    available=not (busy.is_set() or observing.is_set() or stop.is_set() or
                                   switching['checking'] or switching['next'] is not None)
                    result94=(sharing.handle(m,active=state['thread72'],available=available)
                              if sharing else dict(serial=m.get('serial'),status='storage'))
                    if permissions.fault:signal92()
                    send('sharing94',**result94)
                    continue
                if action=='permissions92':
                    available=(not busy.is_set() and not stop.is_set() and switching['next'] is None
                               and not switching['checking'] and (not observing.is_set() or m.get('cmd')=='resume'))
                    result92=permissions.handle(m,available=available and not collab.running() and not project.running())
                    if result92.get('status')=='ok' and m.get('cmd')=='revoke':
                        collab.cancel()
                        project.cancel()
                    if result92.get('stopped') is True or m.get('cmd')=='resume':signal92()
                    send('permissions92',**result92)
                    continue
                if action in ('agents90','agents91'):
                    available=(not busy.is_set() and not stop.is_set() and not observing.is_set()
                               and switching['next'] is None and not switching['checking']
                               and not pair35.running and hub30.worker is None)
                    if collab.running() or project.running():available=False
                    handler=agent_center if action=='agents91' else agent_registry
                    result=handler.handle(m,available=available)
                    if action=='agents90' and result.get('status')=='ok':
                        result['codexCli']=agents90.codex_status(collab.find,agent_center)
                    send(action,**result)
                    if permissions.fault:signal92()
                    continue
                if permissions.halted.is_set() and (action in (
                        'ask','approve','resume','step','watch45','desktop','pipeline','studio','teach',
                        'sequence','adapt','practiceRun','mission','runBenchmark','benchReplay','quality34',
                        'skill','mcp','vision','sample')
                        or action=='schedule' and m.get('cmd') in ('accept','open','resume','run')
                        or action=='guide32' and m.get('cmd') in ('create','probe')):
                    if action=='guide32':send('guide32',event='problem',reason='busy')
                    else:
                        report(ValueError('已紧急停止。请先在权限中心解除停止。'),m)
                        # The composer optimistically entered busy before posting.
                        # A rejected ask bypasses the worker's completion event.
                        if action=='ask' and not busy.is_set():send('busy',value=False,phase='')
                    continue
                if action=='ask' and 'queued97' in m:
                    # Bypass all implicit routes, including window observation.
                    from conversations47 import queued_chat
                    queued_chat(m)
                    submit(m,'正在回答排队消息 / Answering queued message')
                    continue
                if action=='refreshFiles83':
                    serial83=listing83.serial(m)
                    if not serial83:
                        send('files83',serial=0,status='invalid')
                    elif busy.is_set() or stop.is_set() or observing.is_set():
                        send('files83',serial=serial83,status='busy')
                    else:
                        try:picker_requests.put_nowait(serial83)
                        except queue.Full:send('files83',serial=serial83,status='busy')
                    continue
                if action in ('compare79','compareFiles84','checkFormat87'):
                    import compare79
                    try:
                        with dispatch:
                            free=(not busy.is_set() and not stop.is_set() and not observing.is_set()
                                  and switching['next'] is None and not switching['checking']
                                  and not pair35.running and hub30.worker is None
                                  and (ready.is_set() or (first_use() and state['status']=='setup')))
                            if action=='compareFiles84':
                                import local84, files84
                                response=local84.result(folder,m,available=free)
                                format_offer=files84.offer(m,response,folder)
                            elif action=='checkFormat87':
                                import local84
                                response=local84.check_format(folder,m,available=free,ticket=prior_offer)
                            else:
                                response=compare79.result(m,available=free)
                        send(action,**response)
                    finally:
                        # Release this one-shot payload before waiting for more input.
                        line=m=response=prior_offer=None
                    continue
                if action=='verify72':
                    import verify72
                    with dispatch:
                        checkable=(not busy.is_set() and not stop.is_set() and not observing.is_set()
                                   and switching['next'] is None and not switching['checking'])
                        reply=verify72.result(reader.w,archive47,m,selected=state['id'],
                                              chat=state['thread72'],available=checkable)
                    send('verify72',**reply)
                    continue
                if action in ('models27','pair35','reconnect','approve','reject','reset','pipeline','watch45'):
                    pending69.discard_name(archive47)
                if action=='ask' and ('thread47' not in m or m.get('mode','smart')!='smart'
                                      or 'attachments' in m):
                    pending69.discard_name(archive47)
                    if filename71.labelled(m.get('text')):
                        raise ValueError(pending69.NEW_NAME)
                if action in ('ask','approve','reject') and not ready.is_set() and first_use():
                    before_setup(m)
                    continue
                if 'reuse59' in m and (action!='ask' or not m.get('thread47') or 'attachments' not in m):
                    raise ValueError('请在原对话中选择来源。 / Select sources in the original chat.')
                if action=='ask' and 'attachments' not in m and m.get('mode','smart')=='smart':
                    import save67,inline68,understand31
                    instruction=task_text(m.get('text'))
                    local_intent=review_enabled() and understand31.eligible(m)
                    if not local_intent:instruction=binding61.smart_plan(instruction,m)
                    if pending69.route(m,archive47):
                        if 'thread47' not in m:raise ValueError(pending69.NEW_REQUEST)
                        route61='pending69'
                    elif inline68.request(m):
                        route61='literal68'
                    elif save67.parse(instruction,clarify=True):
                        route61='save67'
                    elif local_intent:
                        # The worker owns inference. Never block the input or stop channel.
                        route61='intent31'
                    else:
                        route61,_=binding61.initial(instruction,dispatch=True)
                        import output68
                        if route61=='auto' and output68.unbound(instruction):
                            raise binding61.NeedSources(output68.HELP)
                else:
                    route61='auto'
                if action=='watch45':
                    watch.command(m)
                    continue
                if action=='ask' and 'attachments' not in m and route61=='auto' and not m.get('temporary47'):
                    shortcut=m.get('text')
                    if m.get('mode','smart')=='smart':shortcut=binding61.shortcut_text(shortcut)
                    command=intent(shortcut) if m.get('mode','smart') in ('smart','chat') else ''
                    if command:
                        watch.command(dict(cmd=command, goal=m['text']))
                        if not busy.is_set():send('busy',value=False,phase='')
                        continue
                if action=='shutdown':break
                if action=='guide32':
                    try:
                        command=m.get('cmd')
                        if command=='probe':
                            if not ready.is_set():raise GuideError('models')
                            try:submit(dict(action='probe32'),'正在检查双模型能力')
                            except ValueError:raise GuideError('busy') from None
                        elif command=='cancel':
                            guide.pending=None
                        elif command=='preview':
                            summary=None
                            if m.get('kind')=='feedback':
                                scan=scans['result']
                                if not scan or scans['running']:raise GuideError('scan')
                                summary=alpha_report(scan['checks32'],scan,state['status'],
                                    vision.running() and bool(vision.props),guide.proof)
                            info=guide.preview(m.get('kind'),m.get('lang'),summary)
                            send('guide32',event='preview',**info)
                        elif command=='create':
                            with dispatch:
                                if busy.is_set() or observing.is_set() or switching['next'] is not None or stop.is_set():
                                    raise GuideError('busy')
                                output=guide.confirm(m.get('ticket'))
                            send('guide32',event='created',**output)
                            refresh.set()
                        else:raise GuideError('invalid')
                    except GuideError as exc:send('guide32',event='problem',reason=str(exc))
                    except FileExistsError:send('guide32',event='problem',reason='exists')
                    except Exception:send('guide32',event='problem',reason='busy' if busy.is_set() else 'workspace')
                    continue
                if action=='language31':
                    send('language31',**preference(mem,m.get('choice')))
                    continue
                if action=='pair35':
                    if m.get('cmd')=='pause':
                        if pair35.running:hub30.stop.set()
                    elif (m.get('cmd')=='install' and first_use() and switching['next'] is None and
                          not switching['checking'] and not scans['running']):
                        initial_files.clear()
                        pair35.start(m.get('token'))
                    else:send('pair35',event='busy')
                    continue
                if action=='modelHub30':
                    hub30.handle(m)
                    continue
                if action=='discover29':
                    request=m.get('request')
                    if type(request) is not int:continue
                    if scans['running']:
                        send('discovered29',request=request,error='本机检测尚未结束，请稍后刷新。')
                    else:
                        scans['running']=True
                        threading.Thread(target=scan_models,args=(request,m.get('folder',''),m.get('url','')),daemon=True).start()
                    continue
                if action=='estimate29':
                    from discovery29 import estimate
                    request=m.get('request')
                    if type(request) is not int or request!=scans['request'] or scans['running']:continue
                    snapshot=scans['result']
                    try:
                        info=estimate(snapshot['hardware'],snapshot['items'],m.get('planner'),m.get('vision'),m.get('profile','auto'))
                        send('estimated29',request=request,suggestion=info)
                    except ConfigError as exc:send('estimated29',request=request,error=str(exc))
                    continue
                if action=='models27':
                    request=m.get('request')
                    try:
                        if type(request) is not int or m.get('cmd') not in ('check','apply'):
                            raise ConfigError('模型设置操作无效。')
                        pair=validate_config(m.get('config'),files=True)
                        if STANDALONE and any(pair[r]['mode']=='builtin' for r in ROLES):
                            raise ConfigError('独立版请为两个角色选择本机文件或本机接口。')
                        if m['cmd']=='apply' and ready.is_set() and scans['result']:
                            # Reject impossible drafts before disconnecting a working pair.
                            from compat33 import preflight
                            preflight(pair,hw=scans['result']['hardware'],live=True)
                        with dispatch:
                            if pair35.running or switching['next'] is not None or switching['checking'] or busy.is_set() or observing.is_set():
                                raise ConfigError('请在任务、示教或配置检查结束后再试。')
                            if m['cmd']=='check':
                                switching['checking']=True
                                threading.Thread(target=check_draft,args=(pair,request),daemon=True).start()
                            else:
                                if state['status']=='starting' and not state['err']:
                                    raise ConfigError('正在加载模型，请在启动完成后应用。')
                                if first_use():initial_files.clear()
                                guide.proof={}
                                switching['next']=pair
                                health['online']=False
                                state.update(status='starting',err='',startup='connecting')
                                publish_config('正在验证两项服务，请等待切换完成。')
                                if ready.is_set():
                                    ready.clear()
                                    watch.stop()
                                    queue_in.put(None)
                                elif reconnect.is_set() is False:reconnect.set()
                    except ConfigError as exc:send('modelCheck',request=request,message=str(exc),error=True)
                    continue
                if action=='quiet':
                    with dispatch:
                        if busy.is_set() or observing.is_set():
                            send('quiet',enabled=background_mode.enabled(),message='请在任务或示教结束后切换模式。')
                            continue
                        background_mode.configure(m.get('enabled'))
                        send('quiet',enabled=background_mode.enabled(),message='纯后台已开启，窗口保持可见。' if background_mode.enabled() else '已切换为普通模式，部分操作可能切换窗口。')
                    continue
                if action=='schedule':
                    cmd=m['cmd']
                    if cmd=='preview':
                        send('schedulePreview',data=calendar.preview(m['spec']))
                        continue
                    if cmd=='open':
                        if busy.is_set() or not ready.is_set():raise ValueError('请等待模型就绪')
                        goal=calendar.reopen(m['id'])
                        send('composeFocus')
                        action='pipeline'
                        m=dict(action=action,cmd='plan16',goal=goal)
                    else:
                        if cmd=='accept':calendar.accept(m.get('ticket'))
                        else:calendar.command(m)
                        refresh.set()
                        continue
                if action=='reconnect':
                    if observing.is_set():raise ValueError('请先结束示教观察')
                    with dispatch:
                        if not busy.is_set() and switching['next'] is None:
                            if ready.is_set():
                                ready.clear()
                                state.update(status='starting',startup='connecting')
                                watch.stop()
                                queue_in.put(None)
                            elif state['status']=='offline':reconnect.set()
                    continue
                if action=='history47':
                    op=m.get('cmd')
                    serial=m.get('serial')
                    if type(serial) is not int:continue
                    if archive47 is None:
                        send('history47',event='unavailable',serial=serial)
                        continue
                    try:
                        if busy.is_set() and op not in ('browse','sync','code','attach','saveDiff'):
                            send('history47',event='blocked',serial=serial)
                            continue
                        if (initial_files.preview and (op in ('fresh','remove') or
                                op=='lookup' and m.get('job')!=initial_files.preview.job or
                                op=='open' and m.get('id')!=initial_files.preview.chat)):
                            initial_files.clear()
                            refresh.set()
                        answer=archive47.command(reader.w,panels47,m)
                        if op in ('open','lookup','fresh') or (op=='remove' and m.get('id')==state['thread72']):
                            state['thread72']=(answer.get('data') or {}).get('id','')
                        send('history47',event=op,serial=serial,id=m.get('id',''),**answer)
                        if op in ('remove','pin','rename','attach','saveDiff'):recent47()
                    except Exception:
                        if test:traceback.print_exc()
                        send('history47',event='invalid',serial=serial)
                    continue
                if action=='panels47':
                    panels47.submit(m)
                    continue
                if action=='select':
                    n=m['id']
                    if n!=0:reader.w.job(number(n))
                    state['id']=n;refresh.set()
                    send('focus',id=n)
                    if n:send('detail',item=initial_detail(details(reader.w,n)))
                    continue
                if action=='refresh':
                    files_changed.set();refresh.set();continue
                if action=='benchHistory':
                    if not busy.is_set():
                        from real_bench import recent
                        send('benchmark',history=recent())
                        import acceptance34
                        send('quality34',history=acceptance34.recent())
                        from practice23 import latest
                        send('practice',data=latest())
                    continue
                if action=='stopBenchmark':
                    stop_bench.set()
                    send('notice',text='将在当前项目结束后停止评测。')
                    continue
                if action=='sample':
                    send('sample',**reader.sample(m.get('id')))
                    continue
                if action=='pause':
                    send('notice',text=reader.w.pause(number(m['id'])))
                    refresh.set();continue
                if action=='pauseMission':
                    stop_mission.set()
                    send('notice',text='将在当前步骤核验后交还控制，请等暂停提示再操作。')
                    continue
                if action=='pauseVision':
                    if busy.is_set():
                        pause_vision.set()
                        send('notice',text='已请求暂停，当前核验结束后生效。')
                    continue
                if busy.is_set():raise ValueError('已有任务正在处理，请等待本步结束')
                if not ready.is_set():raise ValueError('模型正在连接，请稍后再试')
                if action=='ask':
                    from orchestration import routes_here
                    if 'attachments' not in m and route61=='auto' and not m.get('temporary47') and routes_here(dict(m,text=shortcut)):
                        action='pipeline'
                        m=dict(action=action,cmd='plan16',goal=m.get('text'))
                        send('composeFocus')
                phase={'ask':'正在理解任务','skill':'正在准备技能计划','vision':'正在调整视觉模型','approve':'正在核对计划','resume':'正在继续执行','step':'正在执行单步'}.get(action,'正在处理')
                if action=='desktop':
                    phase='正在核对窗口与控件'
                    pause_vision.clear()
                if action=='pipeline':
                    phase='正在执行跨应用组合'
                    pause_vision.clear()
                if action=='studio':
                    phase='正在处理工作流'
                    pause_vision.clear()
                if action in ('teach','sequence'):
                    phase='正在核对示教窗口与路径'
                    pause_vision.clear()
                if action=='adapt':
                    phase='正在核对窗口、页面与技能版本'
                    pause_vision.clear()
                if action=='practiceRun':
                    phase='正在进行实战对照评测'
                    stop_bench.clear()
                if action=='mission':
                    phase='正在处理接管任务'
                    stop_mission.clear()
                if action in ('runBenchmark','benchReplay','quality34'):
                    from secondary_screen import target,box
                    try:box(target(),1320,680)
                    except RuntimeError as exc:raise ValueError('未找到足够大的副屏，未启动评测') from exc
                    phase='正在评测真实软件' if action in ('runBenchmark','quality34') else '正在重新生成原样本并复测'
                    stop_bench.clear()
                if action=='mcp':
                    phase={'enable':'正在连接 MCP 并发现工具','approve':'正在核对权限并调用工具','plan':'正在选择已授权工具'}.get(m.get('cmd'),'正在核对插件')
                submit(m,phase)
            except Exception as exc:
                if isinstance(m,dict) and m.get('action')=='ask' and not isinstance(exc,pending69.NeedName):
                    pending69.discard_name(archive47)
                report(exc,m)
                if not busy.is_set():send('busy',value=False,phase='')
    finally:
        watch.stop()
        stop.set();reconnect.set()
        collab.close()
        project.close()
        hub30.close()
        if state['active']:
            try:reader.w.pause(state['active'])
            except Exception:pass
        reader.close()
        for t in threads:t.join()
        if archive47 is not None:archive47.close()
if __name__=='__main__':
    scope=''
    if sys.argv[1:]:
        if len(sys.argv)!=3 or sys.argv[1]!='--test' or not re.fullmatch('stage(?:[89]|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|ui)-[0-9]{8}-[0-9]{6}',sys.argv[2]):sys.exit(2)
        scope=sys.argv[2]
    main(scope)
