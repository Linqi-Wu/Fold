"""Per-window UI Automation bridge. All visible acceptance windows stay on the secondary screen."""
from pathlib import Path
import os,subprocess,json,hashlib,time
import psutil,win32gui
from wincontrols import bind
from agent import require
from server import HERE,RUN
import secondary_screen as monitor

def interop_assembly():
    interop=RUN/'DesktopUIA.dll'
    types=HERE/'UiaTypes.cs'
    fx=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
    if not interop.exists() or interop.stat().st_mtime<types.stat().st_mtime:
        RUN.mkdir(parents=True,exist_ok=True)
        for command in ([fx/'csc.exe','/nologo','/platform:x64','/out:UiaTypes.exe',types],[RUN/'UiaTypes.exe']):
            proc=subprocess.run(command,cwd=RUN,capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
            if proc.returncode:raise ValueError('无法初始化本机 Windows 自动化接口')
    return interop

def build():
    exe=RUN/'Relay.exe'
    src=HERE/'Relay.cs'
    extra=HERE/'ActionRelay.cs'
    quiet=HERE/'BackgroundUI.cs'
    interop=interop_assembly()
    fx=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
    if not exe.exists() or exe.stat().st_mtime<max(p.stat().st_mtime for p in (src,extra,quiet,interop)):
        RUN.mkdir(parents=True,exist_ok=True)
        cmd=[fx/'csc.exe','/nologo','/codepage:65001','/target:exe','/out:'+str(exe),'/reference:'+str(interop),
             *['/reference:'+str(fx/'WPF'/(k+'.dll')) for k in ('UIAutomationClient','UIAutomationTypes','WindowsBase')],
             '/reference:System.Web.Extensions.dll',src,extra,quiet]
        p=subprocess.run(cmd,capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode:raise ValueError('无法构建窗口接口 '+p.stdout.decode('utf8','replace')[:450])
    return exe

def signature(pid):
    try:
        p=psutil.Process(pid)
        path=Path(p.exe())
        return path.stem,hashlib.sha256(str(path).casefold().encode()).hexdigest(),p.create_time()
    except (psutil.Error,OSError):raise ValueError('应用身份未确认') from None

class Native:
    def __init__(self,secondary=False):
        self.secondary=secondary
        self.locations=[]
        self.applied=[]
    def connect(self,title):
        target=bind(title)
        require(target['root']==target['child'],'此窗口使用嵌套应用，请改用专用窗口工具')
        app,identity,birth=signature(target['pid'])
        require(app.lower() not in ('fold','qwencenter','palworld','palworld-win64-shipping','pal','credentialuibroker','consent','logonui','lockapp'),
                '不能指定该程序')
        t=dict(target,app=app,identity=identity,birth=birth)
        self.verify(t)
        return t
    def verify(self,t):
        found=bind(t['title'])
        require(all(t[k]==v for k,v in found.items()) and signature(t['pid'])==(t['app'],t['identity'],t['birth']),
                '窗口身份或进程已改变，请重新指定')
        if self.secondary:
            loc=monitor.verify(t['root'])
            if len(self.locations)<320:self.locations.append(dict(app=t['app'],**loc))
            return dict(t,work=monitor.target()['Work'])
        return t
    def exchange(self,t,**action):
        payload=dict(window=self.verify(t),**action)
        if action.get('op'):
            import background_mode
            if background_mode.enabled():
                background_mode.protect_target(t['root'])
                payload['background']=True
        if 'source' in payload:payload['source']=self.verify(payload['source'])
        try:
            proc=subprocess.run([build()],input=json.dumps(payload,ensure_ascii=False).encode('utf8'),
                capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9)
            if proc.returncode==0:
                obj=json.loads(proc.stdout)
                if isinstance(obj,dict):
                    if self.secondary and action.get('op'):
                        self.applied.append(dict(op=action['op'],status='applied' if obj.get('applied') else obj.get('error','unknown')))
                    if obj.get('error')=='foreground':raise RuntimeError('纯后台已停止前台窗口操作')
                    return obj
        except (subprocess.SubprocessError,ValueError,OSError):pass
        return {'error':'unconfirmed' if action else 'adapter'}
    def visual(self,t,item,items):
        from saveview import client_image
        from grounding import checked_point
        from holo import vision
        vision.start()
        with monitor.pixels():
            self.verify(t)
            h=t['root']
            x,y=win32gui.ClientToScreen(h,(0,0))
            require(win32gui.IsWindowEnabled(h),'有弹窗阻挡，未操作')
            img=client_image(h)
            # Send only the tab strip to local models. Never read desktop pixels.
            l,u,r,b=item['rect']
            row=[i['rect'] for i in items if i['op']=='tab' and i['rect'][1]<(u+b)/2<i['rect'][3]]
            a=max(0,min(s[0] for s in row)-x-22)
            c=max(0,min(s[1] for s in row)-y-18)
            region=(a,c,min(img.width,max(s[2] for s in row)-x+22),min(img.height,max(s[3] for s in row)-y+22))
            box=[l-x-a,u-y-c,r-x-a,b-y-c]
            require(0<=box[0]<box[2]<=region[2]-a and 0<=box[1]<box[3]<=region[3]-c,'标签超出窗口，未定位')
            strip=img.crop(region)
            # Very small tab text is unreliable at native size. The proposal is
            # checked in the scaled frame, then discarded before UIA dispatch.
            scale=3 if strip.width<400 and strip.height<180 else 1
            sample=strip.resize((strip.width*scale,strip.height*scale)) if scale>1 else strip
            result=checked_point(sample,item['name']+' tab',[v*scale for v in box])
            result['scale']=scale
            self.verify(t)
            if (not win32gui.IsWindowEnabled(h) or win32gui.ClientToScreen(h,(0,0))!=(x,y)
                or client_image(h).crop(region).tobytes()!=strip.tobytes()):return None
            return result
