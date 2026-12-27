"""Agent-owned save prompt for delayed controls and visual fallback.
The capture reads only its own client DC. No desktop pixels or global clicks."""
import tkinter as tk
from pathlib import Path
import base64, ctypes, time, secrets, io, threading, queue
import win32gui, win32ui
from PIL import Image
import ctypes.wintypes

def client_image(h):
    _,_,w,height=win32gui.GetClientRect(h)
    if w<16 or height<16 or w*height>18000000:raise ValueError('窗口尺寸不支持')
    dc=win32gui.GetDC(h)
    src=win32ui.CreateDCFromHandle(dc)
    dst=src.CreateCompatibleDC()
    bm=win32ui.CreateBitmap()
    try:
        bm.CreateCompatibleBitmap(src,w,height)
        dst.SelectObject(bm)
        if not ctypes.windll.user32.PrintWindow(ctypes.wintypes.HWND(h),ctypes.wintypes.HDC(dst.GetSafeHdc()),3):
            raise ValueError('无法捕获指定窗口')
        im=Image.frombytes('RGB',(w,height),bm.GetBitmapBits(True),'raw','BGRX',0,1)
        if max(hi-lo for lo,hi in im.getextrema())<60:raise ValueError('窗口图像为空')
        return im
    finally:
        dst.DeleteDC()
        src.DeleteDC()
        win32gui.ReleaseDC(h,dc)
        win32gui.DeleteObject(bm.GetHandle())

class SaveView:
    def __init__(self,name,slow=False,secondary=False):
        self.secondary=secondary
        self.action=queue.Queue()
        self.done=threading.Event()
        self.ready=threading.Event()
        self.accepted=False
        self.point_verified=False
        self.bounds=[]
        self.err=None
        self.url=''
        start=time.monotonic()
        self.t=threading.Thread(target=self.render,args=(name,slow),daemon=True)
        self.t.start()
        if not self.ready.wait(10):raise RuntimeError('保存确认窗口超时')
        if self.err:raise RuntimeError(self.err)
        self.delay=round(time.monotonic()-start,3)
    def render(self,name,slow):
        if self.secondary:
            import secondary_screen as screen
            with screen.pixels():return self._render(name,slow,screen)
        return self._render(name,slow,None)
    def _render(self,name,slow,screen):
        try:
            if slow: time.sleep(2)
            root=tk.Tk()
            root.withdraw()
            root.title('折页 · 保存新文件')
            try:root.iconbitmap(str(Path(__file__).with_name('Fold.ico')))
            except tk.TclError:pass
            placement='660x240'
            if screen:
                x,y,w,h=screen.box(screen.target(),660,240)
                placement+='+'+str(x)+'+'+str(y)
                root.tk.call('tk','scaling',96/72)
            root.geometry(placement)
            root.resizable(False,False)
            root.configure(bg='#f4f4f4')
            tk.Label(root,text='新文件  /  '+name,font=('Microsoft YaHei',18),bg='#f4f4f4',fg='#262626').place(x=36,y=32)
            tk.Label(root,text='请选择操作',font=('Microsoft YaHei',12),bg='#f4f4f4',fg='#515151').place(x=38,y=88)
            def accept():
                self.accepted=True
                root.quit()
            buttons=[]
            save_left=secrets.choice([True,False])
            self.save_index=0 if save_left else 1
            for i in range(2):
                save=save_left==(i==0)
                b=tk.Button(root,text='保存  Save' if save else '取消  Cancel',font=('Microsoft YaHei',17,'bold'),
                        relief=tk.FLAT,fg='white',bg='#141414',command=accept if save else root.quit)
                b.place(x=36+i*306,y=144,width=280,height=64)
                buttons.append(b)
            root.protocol('WM_DELETE_WINDOW',root.quit)
            def geometry():
                return [(b.winfo_x(),b.winfo_y(),b.winfo_x()+b.winfo_width(),b.winfo_y()+b.winfo_height()) for b in buttons]
            def check():
                try:cmd=self.action.get_nowait()
                except queue.Empty:
                    root.after(60,check)
                    return
                if cmd=='stop':root.quit()
                elif cmd=='approve' and slow:accept()
                elif isinstance(cmd,tuple):
                    from grounding import inside
                    try:
                        if screen:screen.verify(self.frame)
                        button=buttons[self.save_index]
                        # The target is in this client, never the foreground window.
                        hits=[child for child in root.winfo_children() if child.winfo_viewable()
                              and child.winfo_x()<=cmd[0]<child.winfo_x()+child.winfo_width()
                              and child.winfo_y()<=cmd[1]<child.winfo_y()+child.winfo_height()]
                        if (geometry()==self.bounds and inside(cmd,self.bounds[self.save_index])
                            and hits==[button] and button.cget('text')=='保存  Save'
                            and str(button.cget('state'))=='normal' and root.winfo_id()==self.client
                            and win32gui.GetClientRect(self.client)==self.client_rect):
                            self.point_verified=True
                            button.invoke()
                        else:root.quit()
                    except Exception:root.quit()
                elif cmd in ('left','right'):
                    buttons[int(cmd=='right')].invoke()
                else:root.quit()
            def ready():
                try:
                    if screen:
                        self.frame=win32gui.GetParent(root.winfo_id()) or root.winfo_id()
                        self.location=screen.verify(self.frame)
                    if not slow:
                        h=root.winfo_id()
                        self.client=h
                        self.client_rect=win32gui.GetClientRect(h)
                        self.bounds=geometry()
                        im=client_image(h)
                        sink=io.BytesIO()
                        im.save(sink,format='PNG')
                        self.url='data:image/png;base64,'+base64.b64encode(sink.getvalue()).decode()
                    self.ready.set()
                    check()
                except Exception as exc:
                    self.err=str(exc)
                    root.quit()
            root.after(320,ready)
            root.after(120000,root.quit)
            if screen:
                root.update_idletasks()
                frame=win32gui.GetParent(root.winfo_id()) or root.winfo_id()
                # The top-level is still withdrawn. Validate its intended
                # rectangle again before allowing Tk to map the window.
                if not screen.inside(screen.target(),(x,y,x+w,y+h),32):
                    root.destroy()
                    raise RuntimeError('副屏已变化，未显示保存提示')
                screen.position_hidden(frame,w+18,h+47)
                l,t,r,bottom=win32gui.GetWindowRect(frame)
                _,_,cw,ch=win32gui.GetClientRect(frame)
                if (cw,ch)!=(w,h):
                    screen.position_hidden(frame,w+(r-l)-cw,h+(bottom-t)-ch)
                root.geometry(placement)
            root.deiconify()
            root.mainloop()
            root.destroy()
            # Drop Tcl objects on the same thread that created them.
            del buttons,b,root
        except Exception as exc:self.err=str(exc)
        finally:
            self.done.set()
            self.ready.set()
    def capture(self):return self.url
    def select_point(self,x,y):
        self.action.put((x,y))
        return self.done.wait(5) and self.point_verified and self.accepted
    def choose(self,side):
        self.action.put(side if side in ('left','right') else 'stop')
        return self.done.wait(5) and self.accepted
    def accept(self):
        self.action.put('approve')
        if not self.done.wait(5) or not self.accepted:raise RuntimeError('保存未获通过')
    def stop(self):
        self.action.put('stop')
        self.done.wait(5)
