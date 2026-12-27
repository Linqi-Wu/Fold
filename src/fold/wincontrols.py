"""Use UI Automation patterns on a single, named window. No mouse or key injection."""
import os,ctypes,re,subprocess,json,time
from contextlib import contextmanager
from pathlib import Path
import win32gui as gui,win32process
from server import HERE,RUN
from agent import require
from grounding import checked_point,VisualStop
from experience import Experience

@contextmanager
def physical():
    switch=ctypes.windll.user32.SetThreadDpiAwarenessContext
    switch.argtypes=[ctypes.c_void_p];switch.restype=ctypes.c_void_p
    old=switch(ctypes.c_void_p(-4))
    require(old,'无法使用物理像素')
    try:yield
    finally:switch(old)

def build():
    source=HERE/'Controls.cs'
    from relay_native import interop_assembly
    interop=interop_assembly()
    quiet=HERE/'BackgroundUI.cs'
    exe=RUN/'Controls.exe'
    RUN.mkdir(parents=True,exist_ok=True)
    if not exe.exists() or exe.stat().st_mtime<max(p.stat().st_mtime for p in (source,interop,quiet)):
        fx=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'
        deps=['/reference:'+str(fx/'WPF'/(r+'.dll')) for r in ('UIAutomationClient','UIAutomationTypes','WindowsBase')]
        cmd=[fx/'csc.exe','/nologo','/codepage:65001','/target:exe','/out:'+str(exe),*deps,'/reference:System.Web.Extensions.dll','/reference:'+str(interop),source,quiet]
        p=subprocess.run(cmd,capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode:raise RuntimeError(p.stdout.decode('utf8','replace')[:450])
    return exe

def bind(title):
    require(isinstance(title,str) and 0<len(title)<500,'需要完整窗口标题')
    matches=[]
    def visit(hwnd,_):
        if gui.IsWindowVisible(hwnd) and gui.GetWindowText(hwnd)==title:matches.append(hwnd)
    gui.EnumWindows(visit,None)
    require(len(matches)==1,'窗口未找到或标题不唯一')
    h=matches[0]
    require(not gui.IsIconic(h),'请先恢复窗口')
    child=h
    if gui.GetClassName(h)=='ApplicationFrameWindow':
        children=[]
        def core(c,_):
            if gui.GetClassName(c)=='Windows.UI.Core.CoreWindow' and gui.IsWindowVisible(c):children.append(c)
        gui.EnumChildWindows(h,core,None)
        require(len(children)==1,'无法确认窗口内唯一的应用')
        child=children[0]
    return dict(root=h,child=child,title=title,owner=win32process.GetWindowThreadProcessId(h)[1],
                pid=win32process.GetWindowThreadProcessId(child)[1])

def exchange(binding,**action):
    if action.get('operation'):
        import background_mode
        if background_mode.enabled():
            background_mode.protect_target(binding['root'])
            if action['operation'] not in ('tab','key','nav'):
                background_mode.interactive_only('打开菜单或填写查找框')
            action['background']=True
    try:
        p=subprocess.run([build()],input=json.dumps(dict(binding,**action),ensure_ascii=False).encode('utf8'),
            capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=12)
        require(p.returncode==0,'控件助手失败')
        return json.loads(p.stdout)
    except (subprocess.SubprocessError,ValueError,OSError):
        return {'error':'unconfirmed' if action else 'adapter'}

ERRORS={'foreground':'纯后台已停止操作当前前台窗口。切换到其他页面后再继续。','unconfirmed':'操作结果不确定，为避免重复执行，已停止。请检查窗口。','identity':'窗口身份或标题已变化',
        'blocked':'查找框有内容或不可编辑。保留原值，未填写。',
        'unsupported':'应用不在支持范围','adapter':'控件不可访问','modal':'弹窗正在阻挡目标，未确认或关闭弹窗',
        'missing':'找不到允许操作的目标控件','ambiguous':'存在多个同名控件，已停止',
        'changed':'目标发生变化，未执行','waiting':'目标尚未就绪','miss':'视觉定位没有通过校验'}
def calc_value(snapshot):
    txt=snapshot.get('display','').replace('−','-').replace(',','').replace(' ','')
    m=re.fullmatch(r'(?:显示为|显示是|Displayis)?(-?\d+)',txt,re.I)
    require(m,'只支持计算器标准模式整数结果')
    return int(m[1])

def selector(op,target):
    require(op in ('key','nav','menu','tab','input','find'),'操作类型不支持')
    if op=='key':
        if re.fullmatch('[0-9]',target):target='num'+target+'Button'
        require(re.fullmatch('num[0-9]Button|plusButton|minusButton|multiplyButton|equalButton',target),'仅支持算术按钮')
    return lambda c:c['op']==op and (op=='nav' or (op=='input' and target=='查找') or
                                     (c['id']==target if op=='key' else c['name']==target))

class ControlSession:
    def __init__(self,title,journal):
        self.binding=bind(title)
        self.exp=Experience(journal)
        self.events=[]
        self.initial=self.snapshot()
        self.app=self.initial['app']
    def raw(self):
        return exchange(self.binding)
    def snapshot(self):
        for attempt in range(3):
            snap=self.raw()
            reason=snap.get('error')
            if not reason:
                require(not hasattr(self,'app') or self.app==snap['app'],'应用已改变')
                return snap
            if reason not in ('changed','modal') or attempt==2:raise ValueError(ERRORS.get(reason,'无法识别窗口'))
            self.events.append('弹窗等待' if reason=='modal' else '重新观察')
            time.sleep(.4*(attempt+1))
    def listing(self):
        labels={'key':'按钮','nav':'菜单','tab':'选项卡','menu':'菜单','input':'输入框','find':'查找'}
        return dict(应用=self.app,可操作控件=[labels[x['op']]+' '+x['name']+('（已选）' if x['active'] else '')
                                           for x in self.initial['items'] if x['enabled']])
    def log(self,op,method,status,reused):
        self.exp.record(self.app,op,method,status,reused)
    def view(self,item,target):
        from saveview import client_image
        from holo import vision
        with physical():
            vision.start()
            h=self.binding['root']
            require(bind(self.binding['title'])==self.binding and gui.IsWindowEnabled(h),'窗口发生变化')
            ensure_calc=self.app in ('calculatorapp','calculator')
            require(ensure_calc,'视觉点击只支持计算器数字按钮')
            shot=client_image(h)
            x,y=gui.ClientToScreen(h,(0,0))
            box=[v-(x if i%2==0 else y) for i,v in enumerate(item['rect'])]
            decision=checked_point(shot,'number '+target+' button',box)
            same=(bind(self.binding['title'])==self.binding and gui.IsWindowEnabled(h)
                  and gui.ClientToScreen(h,(0,0))==(x,y) and client_image(h).tobytes()==shot.tobytes())
            if same:self.events.append(decision['model']+' 定位核验通过')
            return same
    def act(self,op,target,value='',visual=False,expected=None):
        pick=selector(op,target)
        require(not visual or (op=='key' and re.fullmatch('[0-9]',target)),'只能视觉点击数字键')
        method='vision' if visual else 'controls'
        learned=self.exp.should_wait(self.app,op)
        if learned:
            time.sleep(.45)
            self.events.append('按经验等待界面稳定')
        previous=None
        for attempt in range(3):
            snap=self.raw()
            error=snap.get('error')
            if not error:
                require(snap['app']==self.app,'应用发生变化')
                hits=[c for c in snap['items'] if pick(c)]
                if len(hits)>1:error='ambiguous'
                elif not hits:error='missing'
                elif not hits[0]['enabled']:error='waiting'
                else:
                    item=hits[0]
                    if op=='key':
                        require(self.app in ('calculatorapp','calculator') and not any(c['op']=='nav' and c['active'] for c in snap['items']),
                                '不是标准计算器或导航未关闭')
                        if previous is None:previous=getattr(self,'last_display',self.initial['display'])
                        require(snap['display']==previous,'计算器内容改变，停止重试')
                    if op in ('nav','menu','tab') and item['active']==(value!='close'):
                        self.events.append('目标状态已满足')
                        return snap
                    if visual:
                        try:
                            if not self.view(item,target):error='changed'
                        except VisualStop:
                            self.log(op,method,'miss',learned)
                            raise
                    if not error:
                        result=exchange(self.binding,operation=op,value=value,token=item['token'],screen=snap['display'])
                        if result.get('applied'):
                            self.events.append('已调用 '+op)
                            # No retransmission after Invoke, even if the UI changes.
                            if op=='input':
                                self.log(op,method,'ok',learned)
                                return snap
                            for pause in (.15,.4,.8):
                                time.sleep(pause)
                                after=self.raw()
                                if after.get('app')!=self.app:continue
                                if op=='key':
                                    if expected is not None:
                                        try:
                                            if calc_value(after)!=expected:continue
                                        except ValueError:continue
                                    elif not after['display']:continue
                                else:
                                    state=[c for c in after['items'] if pick(c)]
                                    if len(state)!=1 or state[0]['active']!=(value!='close'):continue
                                if op=='key':self.last_display=after['display']
                                self.log(op,method,'ok',learned)
                                return after
                            error='unconfirmed'
                        else:error=result.get('error','unconfirmed')
            self.log(op,method,error,learned)
            if error not in ('modal','missing','changed','waiting') or attempt==2:raise ValueError(ERRORS[error])
            self.events.append(ERRORS[error]+'，重新观察')
            time.sleep(.35*(attempt+1))
    def compute(self,expr):
        m=re.fullmatch(r'([1-9]\d{0,4})\s*([+*×-])\s*([1-9]\d{0,4})',expr)
        require(m,'示例 23+45，支持两项正整数加、减、乘')
        a,sign,b=m.groups()
        require(calc_value(self.initial)==0,'请先使用显示为 0 的独立标准计算器，助手不会清空已有输入')
        result={'+':int(a)+int(b),'-':int(a)-int(b),'*':int(a)*int(b),'×':int(a)*int(b)}[sign]
        for i,c in enumerate(a):self.act('key',c,expected=int(a[:i+1]))
        self.act('key',{'+':'plusButton','-':'minusButton','*':'multiplyButton','×':'multiplyButton'}[sign],expected=int(a))
        for i,c in enumerate(b):self.act('key',c,expected=int(b[:i+1]))
        final=self.act('key','equalButton',expected=result)
        return {'算式':expr,'计算器回读':calc_value(final),'已核验':True}
    def open_find(self):
        current=self.snapshot()
        if any(c['op']=='input' for c in current['items']):return
        menus=[i for i in current['items'] if i['op']=='menu' and i['id']=='Edit' and i['enabled']]
        require(len(menus)==1,'编辑菜单不存在或不唯一')
        result=exchange(self.binding,operation='open_find',value='',token=menus[0]['token'],screen=current['display'])
        if not result.get('applied'):
            self.log('find','controls','unconfirmed',False)
            raise ValueError('未确认编辑菜单内的查找操作，请确认窗口状态。没有填写。')
        self.events.append('已展开编辑并选择查找')
        self.log('find','controls','ok',False)
    def perform(self,action,arg=''):
        if action in ('列出','查看'):return self.listing()
        verb,_,label=action.partition(' ')
        label=label.strip()
        if verb=='计算':return self.compute(label)
        if verb in ('点击','视觉点击'):
            require(re.fullmatch('[0-9]',label),'仅支持明确的单个数字按钮')
            before=calc_value(self.initial)
            require(before>=0,'请使用非负整数输入')
            snap=self.act('key',label,visual=verb=='视觉点击',expected=before*10+int(label))
            return {'计算器回读':calc_value(snap),'过程':self.events}
        if verb in ('展开','收起') and label:
            self.act('nav' if label=='导航' else 'menu',label,'close' if verb=='收起' else 'open')
        elif verb=='切换' and label:self.act('tab',label)
        elif verb=='填写' and label=='查找' and arg.strip():
            require(self.app=='notepad' and len(arg)<=120 and not any(ord(c)<32 for c in arg),'仅支持记事本中的空白查找框')
            self.open_find()
            self.act('input',label,arg)
        else:raise ValueError('仅支持列出、点击数字、视觉点击数字、计算、展开或收起菜单、切换选项卡和填写空白查找框')
        return {'已核验':action,'过程':self.events}

def window_command(payload,journal):
    fields=[s.strip() for s in payload.split('|')]
    require(len(fields) in (2,3) and fields[0] and fields[1] and (len(fields)==2 or fields[1]=='填写 查找'),
            '格式 /窗口 完整标题 | 操作')
    return ControlSession(fields[0],journal).perform(*fields[1:])
