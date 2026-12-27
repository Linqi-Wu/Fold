"""Physical coordinates for test-owned windows. Never alter the primary display."""
from contextlib import contextmanager
import ctypes,win32api,win32gui as gui,time

@contextmanager
def pixels():
    switch=ctypes.windll.user32.SetThreadDpiAwarenessContext
    switch.argtypes=[ctypes.c_void_p];switch.restype=ctypes.c_void_p
    old=switch(ctypes.c_void_p(-4))
    if not old:raise RuntimeError('不能核对物理像素坐标')
    try:yield
    finally:switch(old)

def target():
    with pixels():
        screens=[win32api.GetMonitorInfo(h) for h,_,_ in win32api.EnumDisplayMonitors()]
    def area(s):
        x,y,r,b=s['Work']
        return (r-x)*(b-y)
    choices=[s for s in screens if not (s['Flags']&1)]
    if not choices:raise RuntimeError('没有可用副屏，已停止窗口测试')
    return max(choices,key=area)

def inside(screen,rect,inset=0):
    l,t,r,b=screen['Work']
    x,y,u,v=rect
    return not screen['Flags']&1 and l+inset<=x<u<=r-inset and t+inset<=y<v<=b-inset

def box(screen,w,h):
    l,t,r,b=screen['Work']
    x,y=(l+r-w)//2,(t+b-h)//2
    if not inside(screen,(x,y,x+w,y+h),32):raise RuntimeError('副屏空间不足')
    return x,y,w,h

def verify(hwnd):
    with pixels():
        s=target()
        rect=gui.GetWindowRect(hwnd)
        if not inside(s,rect):raise RuntimeError('测试窗口未完整处于指定副屏，停止操作')
        return {'显示器':s['Device'],'屏幕边界':s['Monitor'],'窗口边界':rect}

def position_hidden(hwnd,w,h):
    with pixels():
        if gui.IsWindowVisible(hwnd):raise RuntimeError('仅允许预置尚未显示的测试窗口')
        for _ in range(3):
            gui.SetWindowPos(hwnd,0,*box(target(),w,h),0x0014)
            time.sleep(.12)
            if inside(target(),gui.GetWindowRect(hwnd)):return verify(hwnd)
            if gui.IsWindowVisible(hwnd):break
        raise RuntimeError('无法在显示前将测试窗口放到副屏')
