"""A real top-level EDIT focus fixture for Windows, isolated from user input."""
import time
import win32gui as g
import win32con as c
import win32api
import threading
from contextlib import contextmanager,ExitStack

class FocusUnavailable(RuntimeError):
    pass

def pump():
    g.PumpWaitingMessages()
    time.sleep(.032)

@contextmanager
def distract(record,path,target):
    # Wait for Notepad's asynchronous tab activation. Never retry the write.
    time.sleep(.5)
    with ExitStack() as resources:
        for attempt in range(3):
            try:
                resources.enter_context(_foreground(record,path,target))
                break
            except FocusUnavailable:
                if attempt==2:raise
                record('focus_retry',path,attempt=attempt+2)
                time.sleep(.6)
        yield

@contextmanager
def _foreground(record,path,target,timeout=4):
    instance=win32api.GetModuleHandle(None)
    before=g.GetForegroundWindow()
    w=g.CreateWindowEx(c.WS_EX_APPWINDOW,'STATIC','Qwen · 焦点切换测试',
        c.WS_OVERLAPPED|c.WS_CAPTION|c.WS_SYSMENU,110,150,510,172,0,0,instance,None)
    try:
        g.CreateWindow('STATIC','测试输入框应当始终为空，程序核验后自动关闭。',
            c.WS_CHILD|c.WS_VISIBLE,20,20,470,34,w,0,instance,None)
        e=g.CreateWindowEx(c.WS_EX_CLIENTEDGE,'EDIT','',
            c.WS_CHILD|c.WS_VISIBLE|c.WS_TABSTOP,20,64,455,35,w,101,instance,None)
        g.ShowWindow(w,c.SW_SHOWNORMAL)
        g.UpdateWindow(w)
        pump()
        try:g.SetForegroundWindow(w)
        except Exception:pass
        if g.GetForegroundWindow()!=w:
            def activate():
                from desktop import tabs
                try:
                    res=tabs(e,'test-focus')
                    record('focus_request',path,exit=res.returncode,detail=res.stdout.strip())
                except Exception as exc:
                    record('focus_request_failed',path,detail=str(exc))
            threading.Thread(target=activate,daemon=True).start()
        deadline=time.monotonic()+timeout
        retry=time.monotonic()+1.5
        while time.monotonic()<deadline:
            pump()
            if not g.IsWindow(w):raise RuntimeError('测试窗口已关闭')
            if time.monotonic()>retry:
                retry=deadline+1
                try:g.SetForegroundWindow(w)
                except Exception:pass
            if g.GetForegroundWindow()==w:
                g.SetFocus(e)
                pump()
                if g.GetForegroundWindow()==w and g.GetFocus()==e:break
        else:
            record('focus_timeout',path,own_focus=g.GetFocus()==e,foreground=g.GetForegroundWindow()==w)
            raise FocusUnavailable('Windows 未授予测试窗口前台焦点，未发送输入')
        if target==w or before==w or g.GetWindowText(e):raise RuntimeError('测试条件不成立')
        record('focus_changed',path,decoy=w,target=target,foreground=True,edit_focused=True)
        yield
        pump()
        if not g.IsWindow(e) or g.GetWindowText(e):raise RuntimeError('非目标窗口发生变化')
        if g.GetForegroundWindow()!=w or g.GetFocus()!=e:raise RuntimeError('输入时测试焦点未保持')
        record('focus_recovered',path,decoy=w,target=target,decoy_empty=True,focused_during_write=True)
    finally:
        if g.IsWindow(w):g.DestroyWindow(w)
