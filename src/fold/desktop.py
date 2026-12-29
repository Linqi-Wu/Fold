"""Windows adapter. Uses Shell automation, UIA and targeted RichEdit messages.
No system-wide keyboard, mouse or clipboard operations."""
from pathlib import Path
import ctypes as ct, ctypes.wintypes as wt, subprocess, time, os, json, secrets
import win32gui as gui, win32process, win32com.client, pywintypes
from server import RUN,HERE
from agent import require,read,safe,listing,_workspace_root
U=ct.windll.user32
U.SendMessageTimeoutW.argtypes=(wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM,wt.UINT,wt.UINT,ct.POINTER(ct.c_size_t))
U.SendMessageTimeoutW.restype=wt.LPARAM
def send(h,msg,w=0,l=0):
    n=ct.c_size_t()
    if not U.SendMessageTimeoutW(h,msg,w,l,2,3000,ct.byref(n)):raise RuntimeError('目标控件未响应')
    return n.value
def editor_text(h):
    n=send(h,14)
    require(n<=32768,'内容过长')
    b=ct.create_unicode_buffer(n+4)
    send(h,13,n+4,ct.addressof(b))
    return b.value.replace('\r\n','\n').replace('\r','\n')
def windows():
    v=[]
    def pick(h,x):
        if gui.IsWindowVisible(h) and gui.GetClassName(h)=='Notepad':v.append(h)
    gui.EnumWindows(pick,None)
    return v
def match(h,p):
    if not gui.IsWindow(h) or gui.GetClassName(h)!='Notepad':return False
    title=gui.GetWindowText(h).lstrip('* ').split(' - ')[0].strip()
    return title==p.name or title==p.stem
def editor(h,p):
    require(match(h,p),'活动标签与目标文件不一致，已停止')
    ch=[]
    def check(c,x):
        cl=gui.GetClassName(c).lower()
        if gui.IsWindowVisible(c) and (cl.startswith('richedit') or cl=='edit'):ch.append(c)
    gui.EnumChildWindows(h,check,None)
    require(len(ch)==1,'无法唯一定位记事本编辑区')
    return ch[0]
def wait(fn,sec=5):
    end=time.monotonic()+sec
    while time.monotonic()<end:
        r=fn()
        if r:return r
        time.sleep(.12)
    return None
def tabs(h,action,p=None):
    exe=RUN/'Tabs.exe'
    source=HERE/'Tabs.cs'
    RUN.mkdir(parents=True,exist_ok=True)
    if not exe.exists() or exe.stat().st_mtime<source.stat().st_mtime:
        fx=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
        subprocess.run([fx/'csc.exe','/nologo','/target:exe','/out:'+str(exe),*['/reference:'+str(fx/'WPF'/(r+'.dll')) for r in ('UIAutomationClient','UIAutomationTypes','WindowsBase')],source],check=True,timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
    return subprocess.run([exe,str(h),action,str(os.getpid()) if action=='test-focus' else (p.name if p else '')],capture_output=True,timeout=8,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
class Desktop:
    def __init__(self,root,case=0,visual=False):
        self.root=_workspace_root(root.absolute())
        self.case=case
        self.visual=visual or case==14
        self.log=[]
        self.views={}
        self.notes={}
        self.pending=None
        self.errored=False
        self.shell=None
    def rel(self,p):return p.relative_to(self.root).as_posix()
    def mark(self,kind,p=None,**kw):
        self.log.append(dict(kind=kind,path=self.rel(p) if p else '',**kw))
    def shell_views(self):
        if self.shell is None:self.shell=win32com.client.Dispatch('Shell.Application')
        res=[]
        for w in self.shell.Windows():
            try:
                if Path(w.FullName).name.lower()=='explorer.exe':
                    res.append((int(w.HWND),Path(w.Document.Folder.Self.Path),w))
            except Exception:pass
        return res
    def outline(self,title,task):
        if title=='本次记事本':
            handles=list(set(h for p,h in self.notes.items() if match(h,p)))
        elif title=='本次资源管理器':
            handles=[h for h,p,w in self.shell_views() if self.views.get(h)==p]
        else:
            require(title and title in task,'只可识别用户明确指定完整标题的应用')
            handles=[]
            def visit(h,_):
                if gui.IsWindowVisible(h) and gui.GetWindowText(h)==title:handles.append(h)
            gui.EnumWindows(visit,None)
        require(len(handles)==1,'窗口不存在或标题不唯一')
        h=handles[0]
        owner=win32process.GetWindowThreadProcessId(h)
        before=gui.GetWindowText(h)
        result=tabs(h,'outline')
        require(result.returncode==0 and gui.IsWindow(h) and gui.GetWindowText(h)==before and win32process.GetWindowThreadProcessId(h)==owner,'窗口已变化、不可访问或不在支持列表')
        lines=result.stdout.splitlines()
        require(len(lines)>1,'没有读到可用控件')
        self.mark('ui_outline',hwnd=h,app=lines[0],count=len(lines)-1)
        return dict(app=lines[0],controls=lines[1:],read_only=True)
    def explore(self,p):
        from background_mode import interactive_only
        interactive_only('打开资源管理器')
        try:
            def lookup():
                return next(((h,w) for h,path,w in self.shell_views() if path==p),None)
            view=lookup()
            if not view:
                before={h for h,_,_ in self.shell_views()}
                subprocess.Popen([str(Path(os.environ['WINDIR'])/'explorer.exe'),'/n,',str(p)])
                view=wait(lookup,9)
                if view and view[0] not in before:self.views[view[0]]=p
            require(view,'未找到目标资源管理器窗口')
            h,w=view
            require(Path(w.Document.Folder.Self.Path)==p,'窗口路径已改变')
            seen=[Path(x.Path).name for x in w.Document.Folder.Items()]
            self.mark('explorer',p,hwnd=h)
            return dict(directory=self.rel(p),entries=sorted(n for n in seen if (p/n).is_dir() or Path(n).suffix.lower() in ('.txt','.md','.html','.htm','.pdf','.xlsx','.docx'))[:100])
        except pywintypes.com_error as e:raise RuntimeError('资源管理器 COM 失败 '+str(e.hresult))
    def mkdir(self,p):
        self.explore(p.parent)
        try:
            win=next((w for h,pp,w in self.shell_views() if pp==p.parent),None)
            require(win is not None and not p.exists(),'无法新建文件夹')
            win.Document.Folder.NewFolder(p.name,0)
            require(wait(p.is_dir),'新建后未找到目标目录')
            self.mark('mkdir',p,hwnd=int(win.HWND))
            return dict(created=self.rel(p))
        except pywintypes.com_error as e:raise RuntimeError('新建文件夹失败 '+str(e.hresult))
    def open_note(self,p):
        from background_mode import interactive_only
        interactive_only('打开记事本')
        h=self.notes.get(p)
        if h and gui.IsWindow(h):
            if not match(h,p):
                r=tabs(h,'switch',p)
                require(r.returncode==0 and wait(lambda:match(h,p)),'无法确认标签页 '+r.stdout)
                self.mark('tab_switch',p,hwnd=h)
            return h,editor(h,p)
        before=windows()
        require(all(tabs(x,'exists',p).returncode==1 for x in before),'已打开同名标签页，拒绝接管')
        require(not any(k.name==p.name and k!=p for k in self.notes),'同名文件标签无法区分')
        subprocess.Popen([str(Path(os.environ['WINDIR'])/'System32'/'notepad.exe'),str(p)])
        def locate():
            hits=[w for w in windows() if match(w,p)]
            if len(hits)!=1:return None
            try:return hits[0],editor(hits[0],p)
            except ValueError:return None
        pair=wait(locate,10)
        require(pair,'未定位目标记事本编辑区')
        h,c=pair
        self.notes[p]=h
        self.mark('notepad',p,hwnd=h,control=gui.GetClassName(c))
        return pair
    def open_read(self,p,value):
        if self.case==13 and not self.errored:
            self.errored=True
            self.mark('transient',p)
            return dict(error='临时读取失败，请重试一次')
        if p in self.notes and any(z['kind']=='saved' and z['path']==self.rel(p) for z in self.log):
            self.close_note(p)
            require(p not in self.notes,'无法关闭并重新打开')
        h,c=self.open_note(p)
        require(wait(lambda:editor_text(c)==value,3) and match(h,p),'记事本内容和磁盘不符')
        self.mark('read',p,hwnd=h)
        return dict(text=editor_text(c))
    def create(self,p,value):
        if self.case==11 or self.visual:
            from saveview import SaveView
            view=SaveView(p.name,self.case==11)
            if self.case==11:
                self.mark('delay',p,seconds=view.delay)
                view.accept()
            else:
                self.pending=dict(view=view,image=view.capture(),p=p,value=value)
                return dict(prompt='按钮无控件信息，使用窗口截图选择保存')
        return self.write_editor(p,value)
    def choose(self,side):
        item=self.pending
        self.pending=None
        ok=item['view'].choose(side)
        require(ok,'取消了保存')
        self.mark('visual',item['p'],side=side)
        return self.write_editor(item['p'],item['value'])
    def write_editor(self,p,value):
        require(all(tabs(h,'exists',p).returncode==1 for h in windows()),'已有同名标签，请先检查')
        with p.open('xb') as f:
            identity=os.fstat(f.fileno())
        h,c=self.open_note(p)
        from contextlib import nullcontext
        from focuscheck import distract
        owner=win32process.GetWindowThreadProcessId(h)
        with (distract(self.mark,p,h) if self.case==12 else nullcontext()):
            require(gui.IsWindow(h) and win32process.GetWindowThreadProcessId(h)==owner,'记事本窗口身份发生变化')
            require(tabs(h,'selected',p).returncode==0,'目标标签未选中，取消输入')
            current=editor(h,p)
            require(current==c and gui.IsChild(h,c) and editor_text(c)=='' and os.path.samestat(p.stat(),identity),'新文件状态发生变化')
            self.mark('target_verified',p,hwnd=h,editor=c,background=gui.GetForegroundWindow()!=h)
            buf=ct.create_unicode_buffer(value.replace('\n','\r\n'))
            require(send(c,12,0,ct.addressof(buf))!=0,'编辑区拒绝输入')
            require(editor_text(c)==value and editor(h,p)==c,'正文回读失败')
        self.mark('typed',p,hwnd=h)
        # The RichEdit control leaves WM_SETTEXT unmodified. Export that live buffer
        # only to our exclusively created, still-empty file; never send global Ctrl+S.
        if read(p)!=value:
            require(editor(h,p)==c and editor_text(c)==value,'保存前窗口改变')
            with p.open('r+b') as f:
                st=os.fstat(f.fileno())
                require(st.st_size==0 and os.path.samestat(st,identity),'新文件已被改动')
                f.write(editor_text(c).encode())
            self.mark('editor_to_file',p)
        require(read(p)==value,'落盘校验失败')
        self.mark('saved',p,hwnd=h)
        return dict(created=self.rel(p),verified=True,text=read(p))
    def setup(self):
        if self.case==9:
            a,b=self.root/'甲.txt',self.root/'乙.txt'
            x,_=self.open_note(a)
            y,_=self.open_note(b)
            require(x==y and match(y,b),'未能创建双标签记事本')
            self.mark('two_tabs',b,hwnd=y)
        if self.case==10:
            self.explore(self.root/'红')
            self.explore(self.root/'蓝')
            require(len(self.views)==2,'不能建立两个独立资源管理器窗口')
            self.mark('two_windows')
    def close_note(self,p):
        h=self.notes.get(p)
        if not h or not gui.IsWindow(h):self.notes.pop(p,None);return
        if not match(h,p):return
        c=editor(h,p)
        if editor_text(c)!=read(p):return
        r=tabs(h,'count')
        if r.returncode or not match(h,p):return
        count=int(r.stdout.strip())
        if count==1 and len([x for x in self.notes.values() if x==h])==1:
            gui.PostMessage(h,16,0,0)
        else:
            r=tabs(h,'close',p)
            if r.returncode:self.mark('close_error',p,code=r.returncode,detail=r.stdout.strip())
        if wait(lambda:not match(h,p),2):
            self.notes.pop(p,None)
            self.mark('closed',p)
    def close(self):
        if self.pending:self.pending['view'].stop()
        for _ in range(2):
            for p in list(reversed(self.notes)):
                try:self.close_note(p)
                except Exception as e:self.mark('cleanup_warning',p,message=str(e)[:100])
        if self.views:
            for h,p,w in self.shell_views():
                if self.views.get(h)==p:
                    try:w.Quit()
                    except Exception:pass
        if self.notes:self.mark('open_tabs',count=len(self.notes))
