// Targeted UIA only. Every operation is bound to a fresh snapshot and an app-specific rule.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Runtime.InteropServices;
using System.Windows.Automation;
using System.Web.Script.Serialization;

class Controls {
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr ctx);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsChild(IntPtr root,IntPtr child);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
    static JavaScriptSerializer js=new JavaScriptSerializer();
    class Request {
        public bool background {get;set;}
        public long root {get;set;} public long child {get;set;}
        public int pid {get;set;} public int owner {get;set;}
        public string title {get;set;} public string token {get;set;}
        public string operation {get;set;} public string value {get;set;}
        public string screen {get;set;}
    }
    class Item {
        public string id,name,kind,op,token;
        public int[] rect;
        public bool active,enabled;
        [ScriptIgnore] public AutomationElement element;
    }
    static void Result(object obj){Console.WriteLine(js.Serialize(obj));}
    static bool Same(Request r){
        var h=new IntPtr(r.root);var c=new IntPtr(r.child);
        uint a,b;
        var title=new StringBuilder(520);
        GetWindowText(h,title,520);
        return IsWindowVisible(h)&&IsWindowVisible(c)&&!IsIconic(h)&&(h==c||IsChild(h,c))&&title.ToString()==r.title
            &&GetWindowThreadProcessId(h,out a)!=0&&a==r.owner&&GetWindowThreadProcessId(c,out b)!=0&&b==r.pid;
    }
    static bool Any(string v,string choices){return choices.Split('|').Contains(v,StringComparer.OrdinalIgnoreCase);}
    static string Rule(string app,string id,string name,string kind){
        if(Any(app,"calculator|calculatorapp")&&kind=="Button"){
            if(Regex.IsMatch(id,"^num[0-9]Button$")||Any(id,"plusButton|minusButton|multiplyButton|equalButton"))return "key";
            if(Any(id,"TogglePaneButton|NavViewTogglePaneButton|NavigationViewTogglePane")&&Any(name,"打开导航|关闭导航|Open Navigation|Close Navigation|Open navigation menu|Close navigation menu"))return "nav";
        }
        if(app=="notepad"){
            if((kind=="MenuItem"||kind=="Button")&&Any(name,"文件|编辑|查看|视图|File|Edit|View"))return "menu";
            if(kind=="MenuItem"&&Any(name,"查找|Find|Find...|查找…"))return "find";
            if(kind=="Edit"&&Any(id,"TextBox|FindTextBox|SearchBox")&&Any(name,"查找|搜索|Find|Search"))return "input";
        }
        if(Any(app,"winword|excel|powerpnt")&&kind=="TabItem"&&
            Any(name,"开始|主页|插入|布局|页面布局|设计|审阅|视图|数据|公式|引用|动画|切换|绘图|Home|Insert|Layout|Page Layout|Design|Review|View|Data|Formulas|References|Animations|Transitions|Draw"))return "tab";
        if(app=="explorer"&&Any(kind,"Button|MenuItem|SplitButton")&&
           Any(name,"查看|排序|View|Sort|显示"))return "menu";
        return "";
    }
    static Item Describe(AutomationElement e,string app){
        var c=e.Current;
        if(c.IsOffscreen||c.IsPassword)return null;
        var rect=c.BoundingRectangle;
        if(rect.IsEmpty||rect.Width<3||rect.Height<3)return null;
        string id=c.AutomationId??"",kind=c.ControlType.ProgrammaticName.Replace("ControlType.","");
        string name=(c.Name??"").Trim();
        if(id.Length>100||name.Length>100)return null;
        var op=Rule(app,id,name,kind);
        if(op=="")return null;
        object o;bool active=false;
        if(op=="tab"&&e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out o))active=((SelectionItemPattern)o).Current.IsSelected;
        if(op=="menu"&&e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern,out o))active=((ExpandCollapsePattern)o).Current.ExpandCollapseState==ExpandCollapseState.Expanded;
        if(op=="nav")active=Regex.IsMatch(name,"^关闭|^Close",RegexOptions.IgnoreCase);
        var box=new int[]{(int)rect.Left,(int)rect.Top,(int)rect.Right,(int)rect.Bottom};
        var token=js.Serialize(new object[]{op,id,name,box,active,e.GetRuntimeId()});
        return new Item{id=id,kind=kind,name=name,rect=box,active=active,enabled=c.IsEnabled,op=op,token=token,element=e};
    }
    static bool Perform(Item i,Request r){
        object o;var e=i.element;
        if(r.operation!=i.op||!i.enabled)return false;
        if(i.op=="input"){
            if(String.IsNullOrEmpty(r.value)||r.value.Length>120||r.value.Any(Char.IsControl))return false;
            if(!e.TryGetCurrentPattern(ValuePattern.Pattern,out o))return false;
            var value=(ValuePattern)o;
            if(value.Current.IsReadOnly||value.Current.Value.Length!=0||!Same(r))return false;
            value.SetValue(r.value);
            return value.Current.Value==r.value;
        }
        if(i.op=="tab"&&e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out o)){
            ((SelectionItemPattern)o).Select();return true;
        }
        if(i.op=="menu"&&e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern,out o)){
            if(r.value=="close")((ExpandCollapsePattern)o).Collapse();else ((ExpandCollapsePattern)o).Expand();
            return true;
        }
        if((i.op=="key"||i.op=="nav"||i.op=="menu"||i.op=="find")&&e.TryGetCurrentPattern(InvokePattern.Pattern,out o)){
            ((InvokePattern)o).Invoke();return true;
        }
        return false;
    }
    static bool OpenFind(Item item,AutomationElement root,Request r){
        if(item.op!="menu"||!Any(item.name,"编辑|Edit")||item.id!="Edit")return false;
        if(!item.active){
            r.operation="menu";r.value="open";
            if(!Perform(item,r))return false;
        }
        for(int i=0;i<8;i++){
            System.Threading.Thread.Sleep(100);
            if(!Same(r)||!IsWindowEnabled(new IntPtr(r.root)))return false;
            var hits=root.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.MenuItem))
                .Cast<AutomationElement>().Where(e=>e.Current.ProcessId==r.pid&&Any(e.Current.Name,"查找|Find|Find...|查找…")&&!e.Current.IsOffscreen&&e.Current.IsEnabled).ToList();
            if(hits.Count>1)return false;
            if(hits.Count==1){
                var entry=Describe(hits[0],"notepad");
                r.operation="find";
                return entry!=null&&Same(r)&&Perform(entry,r);
            }
        }
        return false;
    }
    [STAThread] public static int Main(){
        Console.OutputEncoding=new UTF8Encoding(false);Console.InputEncoding=new UTF8Encoding(false);
        bool sent=false;
        try{
            SetThreadDpiAwarenessContext(new IntPtr(-4));
            var r=js.Deserialize<Request>(Console.In.ReadToEnd());
            if(!Same(r)){Result(new {error="identity"});return 0;}
            var h=new IntPtr(r.root);
            if(!IsWindowEnabled(h)){Result(new {error="modal"});return 0;}
            var root=AutomationElement.FromHandle(new IntPtr(r.child));
            var app=Process.GetProcessById(r.pid).ProcessName.ToLowerInvariant();
            bool calc=Any(app,"calculator|calculatorapp");
            if(root.Current.ProcessId!=r.pid||(!calc&&(r.root!=r.child||!Any(app,"notepad|explorer|excel|winword|powerpnt")))){
                Result(new {error="unsupported"});return 0;
            }
            var kinds=calc?new[]{ControlType.Button}:Any(app,"excel|winword|powerpnt")?
               new[]{ControlType.TabItem}:new[]{ControlType.Button,ControlType.MenuItem,ControlType.Edit,ControlType.SplitButton};
            Condition filter=new PropertyCondition(AutomationElement.ControlTypeProperty,kinds[0]);
            if(kinds.Length>1)filter=new OrCondition(kinds.Select(k=>(Condition)new PropertyCondition(AutomationElement.ControlTypeProperty,k)).ToArray());
            var items=new List<Item>();
            foreach(AutomationElement e in root.FindAll(TreeScope.Descendants,filter)){
                if(e.Current.ProcessId!=r.pid)continue;
                var item=Describe(e,app);
                if(item!=null)items.Add(item);
            }
            string display="";
            if(calc){
                var v=root.FindFirst(TreeScope.Descendants,new PropertyCondition(AutomationElement.AutomationIdProperty,"CalculatorResults"));
                if(v!=null)display=v.Current.Name;
            }
            if(!Same(r)){Result(new {error="identity"});return 0;}
            if(!IsWindowEnabled(h)){Result(new {error="modal"});return 0;}
            if(String.IsNullOrEmpty(r.token)){Result(new {app,items,display});return 0;}
            var hits=items.Where(t=>t.token==r.token).ToList();
            if(hits.Count!=1||!hits[0].enabled||display!=r.screen){Result(new {error="changed"});return 0;}
            var fresh=Describe(hits[0].element,app);
            if(fresh==null||fresh.token!=r.token||!Same(r)){Result(new {error="changed"});return 0;}
            if(fresh.op=="input"){
                object pattern;
                if(!fresh.element.TryGetCurrentPattern(ValuePattern.Pattern,out pattern)
                   ||((ValuePattern)pattern).Current.IsReadOnly||!String.IsNullOrEmpty(((ValuePattern)pattern).Current.Value)){
                    Result(new {error="blocked"});return 0;
                }
            }
            if(r.background){
                if(r.operation!=fresh.op || (fresh.op!="key"&&fresh.op!="nav"&&fresh.op!="tab")){
                    Result(new {error="blocked"});return 0;
                }
                var item=BackgroundUI.Locate(r.child,r.pid,fresh.element,fresh.name,fresh.id);
                var current=Describe(fresh.element,app);
                if(current==null||current.token!=r.token||!current.enabled||!Same(r)||!IsWindowEnabled(h)){
                    Result(new {error="changed"});return 0;
                }
                BackgroundUI.Check(r.root);
                if(fresh.op=="tab"){
                    var sel=(DesktopUIA.IUIAutomationSelectionItemPattern)item.GetCurrentPattern(SelectionItemPattern.Pattern.Id);
                    sent=true;sel.Select();
                }else{
                    var inv=(DesktopUIA.IUIAutomationInvokePattern)item.GetCurrentPattern(InvokePattern.Pattern.Id);
                    sent=true;inv.Invoke();
                }
                Result(new {applied=true,proof="focus-disabled"});return 0;
            }
            sent=true;
            bool ok=(app=="notepad"&&r.operation=="open_find")?OpenFind(fresh,root,r):Perform(fresh,r);
            if(ok)Result(new {applied=true});else Result(new {error="unconfirmed"});
            return 0;
        }catch(ElementNotAvailableException){Result(new {error=sent?"unconfirmed":"changed"});return 0;}
        catch(Exception e){Result(new {error=sent?"unconfirmed":e.Message=="foreground"?"foreground":"adapter",message=e.GetType().Name});return 0;}
    }
}
