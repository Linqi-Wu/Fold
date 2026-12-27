// UIA discovery and one-shot actions. No pointer, focus or clipboard manipulation.
using System;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows.Automation;
using System.Globalization;
using System.Runtime.InteropServices;

partial class Relay {
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW",ExactSpelling=true)]
    static extern IntPtr SetText(IntPtr hwnd,uint message,IntPtr w,string value,uint flags,uint ms,out IntPtr result);
    [DllImport("user32.dll")] static extern bool IsChild(IntPtr parent,IntPtr child);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll",EntryPoint="SendMessageTimeoutW",ExactSpelling=true)]
    static extern IntPtr ChildEvent(IntPtr h,uint message,IntPtr w,IntPtr l,uint flags,uint ms,out IntPtr result);
    [DllImport("user32.dll")] static extern IntPtr GetParent(IntPtr h);
    [DllImport("user32.dll")] static extern int GetDlgCtrlID(IntPtr h);
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h,int index);
    static IntPtr ParentFor(IntPtr child,Target t){
        IntPtr parent=GetParent(child),root=new IntPtr(t.root);
        uint pid;
        Check(t);
        if(!IsChild(root,child)||(parent!=root&&!IsChild(root,parent))||
           GetWindowThreadProcessId(child,out pid)==0||pid!=t.pid||
           GetWindowThreadProcessId(parent,out pid)==0||pid!=t.pid)
            throw new InvalidOperationException("identity");
        return parent;
    }
    static void NotifyControl(IntPtr h,IntPtr parent,Target t,uint message,int code){
        IntPtr result;
        if(ParentFor(h,t)!=parent||ChildEvent(parent,message,(IntPtr)code,h,0x23,650,out result)==IntPtr.Zero)
            throw new Exception();
    }
    static bool SelectWinList(Request r,Item i,SelectionItemPattern sel,ref bool issued){
        // Some providers expose an anonymous selection container. Only accept
        // a real list ancestor of the authorized item inside this window.
        var list=TreeWalker.ControlViewWalker.GetParent(i.node);
        for(int depth=0;list!=null&&depth<5;depth++){
            if(list.Current.ProcessId!=r.window.pid||list.Current.NativeWindowHandle==r.window.root)return false;
            if(list.Current.NativeWindowHandle!=0&&list.Current.ControlType==ControlType.List)break;
            list=TreeWalker.ControlViewWalker.GetParent(list);
        }
        if(list==null||list.Current.ControlType!=ControlType.List||!Regex.IsMatch(list.Current.ClassName??"",@"^(?:WindowsForms10\.)?LISTBOX(?:\.|$)",RegexOptions.IgnoreCase))return false;
        var h=new IntPtr(list.Current.NativeWindowHandle);
        var parent=ParentFor(h,r.window);
        IntPtr idx,result;
        // Read the item index from the same single-select string list. Reject
        // owner-drawn lists without stored strings, multi-select and virtual lists.
        int style=GetWindowLong(h,-16);
        if((style&0x6808)!=0||((style&0x30)!=0&&(style&0x40)==0)||
            SetText(h,0x1a2,new IntPtr(-1),i.name,0x23,650,out idx)==IntPtr.Zero||
            idx.ToInt64()<0||idx.ToInt64()>100000)throw new InvalidOperationException("blocked");
        IntPtr next;
        if(SetText(h,0x1a2,idx,i.name,0x23,650,out next)==IntPtr.Zero||idx!=next)
            throw new InvalidOperationException("ambiguous");
        Fresh(i,r.window);
        if(ParentFor(h,r.window)!=parent)throw new InvalidOperationException("changed");
        issued=true;
        if(ChildEvent(h,0x186,idx,IntPtr.Zero,0x23,650,out result)==IntPtr.Zero||result!=idx)throw new Exception();
        NotifyControl(h,parent,r.window,0x111,0x10000|(GetDlgCtrlID(h)&0xffff));
        if(!sel.Current.IsSelected)throw new Exception();
        return true;
    }
    static void SpaceOnCheckbox(Request r,Item i,ref bool issued){
        // The WinForms TogglePattern proxy can bring a background form to the front.
        // Deliver Space to the verified checkbox only. Never send a fallback click.
        var h=new IntPtr(i.hwnd);var root=new IntPtr(r.window.root);
        IntPtr result; uint pid;
        Fresh(i,r.window);
        if(!IsChild(root,h)||GetWindowThreadProcessId(h,out pid)==0||pid!=r.window.pid)
            throw new InvalidOperationException("identity");
        issued=true;
        try{
            if(ChildEvent(h,256,(IntPtr)32,(IntPtr)1,0x23,650,out result)==IntPtr.Zero)throw new Exception();
        }finally{
            if(!IsChild(root,h)||GetWindowThreadProcessId(h,out pid)==0||pid!=r.window.pid||
               ChildEvent(h,257,(IntPtr)32,new IntPtr(0xc0000001L),0x23,650,out result)==IntPtr.Zero)throw new Exception();
        }
    }
    static bool engine;
    const string Entry=@"(?:备注|标签|筛选|关键字|关键词|过滤|查找|搜索|检索|名称|标题|说明|Notes?|Search|Filter|Find|Keywords?|Name|Label|Title|Description)";
    const string Surface=@"(?:[\p{L}\p{N}_ .-]{0,25})(?:画布|绘图区|视图|示意图|Canvas|Diagram|Viewport|Chart)";
    static string Number(double n){return n.ToString("R",CultureInfo.InvariantCulture);}
    static Item DescribeAction(AutomationElement e,Target t){
        var c=e.Current;
        if(c.ProcessId!=t.pid||c.IsOffscreen||c.IsPassword||!c.IsEnabled)return null;
        var b=c.BoundingRectangle;
        if(b.IsEmpty||b.Width<6||b.Height<6)return null;
        var type=c.ControlType;
        if(type==ControlType.TabItem||type==ControlType.TreeItem||type==ControlType.ListItem||type==ControlType.Group)
            return Describe(e,t);
        string id=c.AutomationId??"",name=(c.Name??"").Trim(),val="",op="";
        if(!Match(name,@"[\p{L}\p{N}_ .\-\uE000-\uF8FF]{1,40}")||id.Length>120||Regex.IsMatch(name,Risk,RegexOptions.IgnoreCase))return null;
        long hwnd=c.NativeWindowHandle;
        bool active=false,blank=false;
        object o;
        if(type==ControlType.CheckBox && e.TryGetCurrentPattern(TogglePattern.Pattern,out o)){
            var state=((TogglePattern)o).Current.ToggleState;
            if(state==ToggleState.Indeterminate)return null;
            active=state==ToggleState.On;op="tick";
        }else if(type==ControlType.Edit && Match(name,Entry) && e.TryGetCurrentPattern(ValuePattern.Pattern,out o)){
            var v=((ValuePattern)o).Current;
            if(v.IsReadOnly||v.Value!="")return null;
            blank=true;op="type";
        }else if(type==ControlType.Slider && e.TryGetCurrentPattern(RangeValuePattern.Pattern,out o)){
            var v=((RangeValuePattern)o).Current;
            if(v.IsReadOnly||v.Maximum<=v.Minimum)return null;
            op="slider";val=Number(v.Value)+"/"+Number(v.Minimum)+"/"+Number(v.Maximum);
        }else if((type==ControlType.Pane||type==ControlType.Custom||type==ControlType.Image)&&
                hwnd!=0 && hwnd!=t.root && Match(name,Surface) && b.Width>=120 && b.Height>=80 &&
                e.FindFirst(TreeScope.Children,Condition.TrueCondition)==null){
            op="surface";
        }else if(type==ControlType.List && hwnd!=0 && hwnd!=t.root &&
                 Regex.IsMatch(c.ClassName??"",@"^(?:WindowsForms10\.)?LISTBOX(?:\.|$)",RegexOptions.IgnoreCase)){
            op="keys";
        }else if((type==ControlType.List||type==ControlType.Tree||type==ControlType.DataGrid||
            type==ControlType.Document||type==ControlType.Pane) && e.TryGetCurrentPattern(ScrollPattern.Pattern,out o)){
            var v=((ScrollPattern)o).Current;
            if(!v.VerticallyScrollable)return null;
            op="scroll";val=Number(v.VerticalScrollPercent);
        }else return null;
        int[] rect={(int)b.Left,(int)b.Top,(int)b.Right,(int)b.Bottom};
        var tok=js.Serialize(new object[]{op,name,id,active,blank,val,rect,hwnd,e.GetRuntimeId()});
        return new Item{id=id,op=op,name=name,value=val,active=active,enabled=true,blank=blank,
                        rect=rect,token=tok,node=e,hwnd=hwnd};
    }
    static void RunAction(Request r,Item i,ref bool issued){
        Fresh(i,r.window);
        var node=i.node;
        string proof="";
        if(i.op=="tick"){
            var a=(TogglePattern)node.GetCurrentPattern(TogglePattern.Pattern);
            if(r.value!=(i.active?"off":"on"))throw new InvalidOperationException("changed");
            if(i.hwnd!=0&&node.Current.ClassName.StartsWith("WindowsForms10.BUTTON.",StringComparison.OrdinalIgnoreCase))
                SpaceOnCheckbox(r,i,ref issued);
            else if(r.background){
                var el=BackgroundUI.Locate(r.window.root,r.window.pid,node,i.name,i.id);
                var toggle=(DesktopUIA.IUIAutomationTogglePattern)el.GetCurrentPattern(TogglePattern.Pattern.Id);
                Fresh(i,r.window);issued=true;toggle.Toggle();
            }else{issued=true;a.Toggle();}
            var expected=i.active?ToggleState.Off:ToggleState.On;
            if(a.Current.ToggleState!=expected)throw new Exception();
            proof=r.value;
        }else if(i.op=="type" && i.blank && Match(i.name,Entry) &&
            Match(r.value,@"[\p{L}\p{N} _.,，。-]{1,64}")&&!Regex.IsMatch(r.value,Risk,RegexOptions.IgnoreCase)){
            var a=(ValuePattern)node.GetCurrentPattern(ValuePattern.Pattern);
            if(node.Current.IsPassword||a.Current.IsReadOnly||a.Current.Value!="")throw new InvalidOperationException("changed");
            if(i.hwnd!=0 && Regex.IsMatch(node.Current.ClassName??"",@"^(?:WindowsForms10\.)?EDIT(?:\.|$)",RegexOptions.IgnoreCase)){
                // ValuePattern on certain Win32 edit proxies activates the app.
                // WM_SETTEXT addresses just this verified, empty, single edit.
                IntPtr h=new IntPtr(i.hwnd),result;
                uint pid;
                if(!IsChild(new IntPtr(r.window.root),h)||GetWindowThreadProcessId(h,out pid)==0||pid!=r.window.pid)
                    throw new InvalidOperationException("identity");
                Fresh(i,r.window);
                issued=true;
                if(SetText(h,12,IntPtr.Zero,r.value,0x23,850,out result)==IntPtr.Zero||result==IntPtr.Zero)throw new Exception();
            }else{
                if(r.background||GetForegroundWindow()!=new IntPtr(r.window.root))throw new InvalidOperationException("blocked");
                Fresh(i,r.window);
                issued=true;
                a.SetValue(r.value);
            }
            if(a.Current.Value!=r.value)throw new Exception();
            proof="equal";
        }else if(i.op=="slider" && Match(r.value,@"(?:100|[1-9]?[0-9])")){
            var a=(RangeValuePattern)node.GetCurrentPattern(RangeValuePattern.Pattern);
            var v=a.Current;
            double target=v.Minimum+(v.Maximum-v.Minimum)*Int32.Parse(r.value)/100.0;
            if(target==v.Value)throw new InvalidOperationException("changed");
            if(i.hwnd!=0&&Regex.IsMatch(node.Current.ClassName??"",@"^(?:WindowsForms10\.)?msctls_trackbar32(?:\.|$)",RegexOptions.IgnoreCase)){
                if(target!=Math.Truncate(target)||target<0||target>65535)throw new InvalidOperationException("blocked");
                IntPtr h=new IntPtr(i.hwnd),result;
                var parent=ParentFor(h,r.window);
                bool vertical=(GetWindowLong(h,-16)&2)!=0;
                Fresh(i,r.window);
                issued=true;
                if(ChildEvent(h,0x405,(IntPtr)1,(IntPtr)(int)target,0x23,650,out result)==IntPtr.Zero)throw new Exception();
                NotifyControl(h,parent,r.window,vertical?0x115u:0x114u,5|((int)target<<16));
                NotifyControl(h,parent,r.window,vertical?0x115u:0x114u,8);
            }else if(r.background){
                var el=BackgroundUI.Locate(r.window.root,r.window.pid,node,i.name,i.id);
                var range=(DesktopUIA.IUIAutomationRangeValuePattern)el.GetCurrentPattern(RangeValuePattern.Pattern.Id);
                Fresh(i,r.window);issued=true;range.SetValue(target);
            }else{
                issued=true;a.SetValue(target);
            }
            if(Math.Abs(a.Current.Value-target)>1e-6)throw new Exception();
            proof=Number(a.Current.Value);
        }else if(i.op=="scroll" && (r.value=="down"||r.value=="up")){
            var a=(ScrollPattern)node.GetCurrentPattern(ScrollPattern.Pattern);
            double old=a.Current.VerticalScrollPercent;
            bool down=r.value=="down";
            if(down?old>=100:old<=0)throw new InvalidOperationException("changed");
            if(r.background){
                var el=BackgroundUI.Locate(r.window.root,r.window.pid,node,i.name,i.id);
                var scroll=(DesktopUIA.IUIAutomationScrollPattern)el.GetCurrentPattern(ScrollPattern.Pattern.Id);
                Fresh(i,r.window);issued=true;
                scroll.Scroll((DesktopUIA.ScrollAmount)ScrollAmount.NoAmount,(DesktopUIA.ScrollAmount)(down?ScrollAmount.LargeIncrement:ScrollAmount.LargeDecrement));
            }else{
                issued=true;
                a.Scroll(ScrollAmount.NoAmount,down?ScrollAmount.LargeIncrement:ScrollAmount.LargeDecrement);
            }
            double next=a.Current.VerticalScrollPercent;
            if(next<0||next>100||(down?next<=old:next>=old))throw new Exception();
            proof=Number(next);
        }else{Result(new {error="blocked"});return;}
        Check(r.window);
        Result(new {applied=true,proof});
    }
}
