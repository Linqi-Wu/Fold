"""Targeted Win32 events for child controls. No system cursor, focus requests or clipboard."""
import ctypes,math,re,time
from ctypes import wintypes as wt
import win32gui as gui,win32process
from agent import require
from sight import capture,region,thumbnail
from grounding import propose
import secondary_screen as screen

KEYS={'向下':40,'向上':38,'首页':36,'末页':35,'下一页':34,'上一页':33}
SCROLL={'向下':-120,'向上':120}
MOVED='目标位置、身份或画面变化，请重新预览'
UNCERTAIN='动作可能已发出，结果不确定。请检查窗口，不会自动重发。'
send=ctypes.WinDLL('user32',use_last_error=True).SendMessageTimeoutW
send.argtypes=[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM,wt.UINT,wt.UINT,ctypes.POINTER(ctypes.c_size_t)]
send.restype=wt.LPARAM

def pack(x,y):
    require(-32768<=x<=32767 and -32768<=y<=32767,'目标坐标超出 Windows 消息范围')
    return (x & 65535)|((y & 65535)<<16)

def msg(h,k,w=0,l=0):
    result=ctypes.c_size_t()
    if not send(h,k,w,l,0x23,450,ctypes.byref(result)):raise ValueError(UNCERTAIN)
    return ctypes.c_ssize_t(result.value).value

def check_child(t,c):
    root=t['root'];h=c['hwnd']
    require(h and h!=root and gui.IsWindow(root) and gui.IsChild(root,h) and
        gui.IsWindowVisible(h) and gui.IsWindowEnabled(h) and gui.IsWindowEnabled(root)
        and not gui.IsIconic(root) and gui.GetWindowText(root)==t['title']
        and win32process.GetWindowThreadProcessId(h)[1]==t['pid'] and
        win32process.GetWindowThreadProcessId(root)[1]==t['pid']
        and tuple(c['rect'])==gui.GetWindowRect(h),MOVED)
    if 'work' in t:screen.verify(root)
    cls=gui.GetClassName(h).casefold()
    if c['op']=='keys':
        require(re.match(r'^(?:windowsforms10\.)?listbox(?:\.|$)',cls)
                and not gui.GetWindowLong(h,-16)&(0x8|0x800|0x4000),'需要单选标准列表框')
    else:
        require(c['op']=='surface' and not gui.GetWindow(h,5)
                and re.match(r'^(windowsforms10\.window\.|.*(?:canvas|viewport|drawing|chart|diagram))',cls),
                '需要独立的自绘画布，不能向按钮、网页或顶层窗口发送鼠标动作')
    return h

def list_state(h):
    # LB_GETCURSEL, LB_GETTOPINDEX, LB_GETCOUNT
    idx,top,n=msg(h,0x188),msg(h,0x18e),msg(h,0x18b)
    require(0<=idx<n<=100000 and 0<=top<n,'列表为空或未选中起始项')
    return idx,top,n

def list_action(t,c,old,kind,arg):
    h=check_child(t,c)
    require(list_state(h)==old,'列表项已变化，请重新预览')
    i,top,n=old
    if kind=='key':
        key=KEYS[arg]
        require(i!=(0 if key in (36,38,33) else n-1),'已到列表边界')
        try:msg(h,0x100,key,1)
        finally:
            if gui.IsChild(t['root'],h) and win32process.GetWindowThreadProcessId(h)[1]==t['pid']:
                msg(h,0x101,key,0xc0000001)
    else:
        require(kind=='wheel' and arg in SCROLL,'滚动方向无效')
        x,y,r,b=c['rect']
        msg(h,0x20a,(SCROLL[arg]&65535)<<16,pack((x+r)//2,(y+b)//2))
    time.sleep(.17)
    check_child(t,c)
    j,after,total=list_state(h)
    require(total==n,UNCERTAIN)
    if kind=='wheel':
        require(j==i and (after>top if arg=='向下' else after<top),UNCERTAIN)
        return '已回读列表首行，第 %d 行 → 第 %d 行'%(top+1,after+1)
    expected={'首页':0,'末页':n-1,'向下':i+1,'向上':i-1}
    require((j==expected[arg] if arg in expected else j>i if arg=='下一页' else j<i),UNCERTAIN)
    return '已回读选中项，第 %d 项 → 第 %d 项'%(i+1,j+1)

def concordant(im,label):
    a=propose(im,label)
    b=propose(im,label,again=True)
    require(all(6<=p[0]<im.width-6 and 6<=p[1]<im.height-6 for p in (a,b))
            and math.dist(a,b)<=min(32,max(12,min(im.size)*.10)),
            '两个模型的落点不一致或过于靠近边缘，已停止')
    return a

def path(points):
    if len(points)==1:return []
    a,b=points
    require(math.dist(a,b)>=28,'拖动起点和终点太近')
    return [tuple(round(u+(v-u)*i/12) for u,v in zip(a,b)) for i in range(1,13)]

class Surface:
    def __init__(self,native,target,c,labels):
        self.native=native;self.target=target;self.c=c
        self.origin,self.full,self.canvas=self.snapshot()
        self.points=[concordant(self.canvas,label) for label in labels]
        self.moves=path(self.points)
        self.same()
    def snapshot(self):
        with screen.pixels():
            t=self.native.verify(self.target)
            h=check_child(t,self.c)
            pos,im=capture(self.native,t)
            x,y=gui.ClientToScreen(h,(0,0))
            _,_,w,b=gui.GetClientRect(h)
            require(120<=w<=2048 and 80<=b<=1600,'画布尺寸不适用')
            a=x-pos[0];v=y-pos[1]
            canvas,_=region(im,(a,v,a+w,v+b),0,0)
            require(max(hi-lo for lo,hi in canvas.getextrema())>=50,'画布为空')
            return (pos,x,y),im,canvas
    def same(self):
        origin,full,_=self.snapshot()
        require(origin==self.origin and self.full.size==full.size and self.full.tobytes()==full.tobytes(),MOVED)
    def preview(self):
        return dict(image=thumbnail(self.canvas),points=self.points,size=list(self.canvas.size))
    def dispatch(self,interrupted):
        self.same()
        with screen.pixels():
            t=self.native.verify(self.target)
            c=self.c
            h=check_child(t,c)
            def guard():
                require(not interrupted(),'已停止')
                check_child(t,c)
                require(gui.ClientToScreen(h,(0,0))==self.origin[1:],MOVED)
            guard()
            last=self.points[0]
            # WM_LBUTTONDOWN followed by bounded WM_MOUSEMOVE and a paired release.
            try:
                msg(h,513,1,pack(*last))
                for point in self.moves:
                    time.sleep(.014)
                    guard()
                    last=point
                    msg(h,512,1,pack(*point))
            finally:
                if gui.IsChild(t['root'],h) and win32process.GetWindowThreadProcessId(h)[1]==t['pid']:
                    msg(h,514,0,pack(*last))
            time.sleep(.23)
            origin,_,after=self.snapshot()
            require(origin==self.origin and after.size==self.canvas.size and after.tobytes()!=self.canvas.tobytes(),UNCERTAIN)
            return thumbnail(after)
