// Snapshot and perform ONE targeted UIA operation. No global input or clipboard.
using System;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Windows.Automation;
using System.Web.Script.Serialization;

partial class Relay {
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr v);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Rect r);
    struct Rect {public int l,t,r,b;}
    class Target {
        public long root {get;set;} public int pid {get;set;}
        public string title {get;set;} public int[] work {get;set;}
    }
    class Request {
        public bool sight {get;set;}
        public bool observeOnly {get;set;}
        public bool quiet {get;set;}
        public bool background {get;set;}
        public string[] labels {get;set;}
        public bool engine {get;set;}
        public Target window {get;set;} public Target source {get;set;}
        public string token {get;set;} public string origin {get;set;}
        public string op {get;set;} public string value {get;set;}
    }
    class Item {
        public long hwnd;
        public string id,op,name,value,token;
        public bool active,enabled,blank;
        public int[] rect;
        [ScriptIgnore] public AutomationElement node;
    }
    static JavaScriptSerializer js=new JavaScriptSerializer();
    static long backgroundRoot;
    static void Result(object o){Console.WriteLine(js.Serialize(o));}
    static void Check(Target t) {
        if(backgroundRoot!=0 && t.root==backgroundRoot)BackgroundUI.Check(t.root);
        IntPtr h=new IntPtr(t.root);uint p;
        var title=new StringBuilder(520);
        GetWindowText(h,title,520);
        if(GetWindowThreadProcessId(h,out p)==0||p!=t.pid||title.ToString()!=t.title||!IsWindowVisible(h)||IsIconic(h))
            throw new InvalidOperationException("identity");
        if(!IsWindowEnabled(h))throw new InvalidOperationException("modal");
        if(t.work!=null){
            Rect rect;var b=t.work;
            if(b.Length!=4||!GetWindowRect(h,out rect)||rect.l<b[0]||rect.t<b[1]||rect.r>b[2]||rect.b>b[3])
                throw new InvalidOperationException("screen");
        }
    }
    const string Numeric=@"(?:0|[1-9][0-9]{0,6})";
    static bool surveying=false;
    static bool observing=false;
    static string[] labels=new string[0];
    const string Risk=@"删除|支付|提交|上传|外发|发送|购买|覆盖|密码|令牌|密钥|下单|确认|同意|授权|登录|执行|运行|安装|清空|关闭|退出|同步|结算|分享|付款|重置|启用|保存|应用更改|剪切|delete|pay|submit|send|upload|password|secret|token|confirm|install|execute|buy|remove|invoke|reset|share|purchase|checkout|login|sign in|overwrite|publish|accept|approve|apply|run\b|save\b";
    const string Field=@"(?:合计|总计|件数|数量|总量|总数|总件数|库存|箱数|金额|结果|数值|总数量|Total|Quantity|Count|Qty|Amount|Result|Units)";
    static bool Match(string s,string p){return Regex.IsMatch(s,@"\A"+p+@"\z",RegexOptions.IgnoreCase|RegexOptions.CultureInvariant);}
    static Item Describe(AutomationElement e,Target t){
        var c=e.Current;
        if(c.ProcessId!=t.pid||c.IsOffscreen||c.IsPassword)return null;
        var b=c.BoundingRectangle;
        if(b.IsEmpty||b.Width<4||b.Height<4)return null;
        string id=c.AutomationId??"",name=(c.Name??"").Trim(),val="",op="";
        if(name.Length==0||name.Length>72||id.Length>120||name.Any(Char.IsControl))return null;
        bool active=false,blank=false;
        object o;
        if(surveying && (c.ControlType==ControlType.ListItem||c.ControlType==ControlType.TreeItem||c.ControlType==ControlType.Group)){
            if(!Match(name,@"[\p{L}\p{N}_ .-]{1,36}")||Regex.IsMatch(name,Risk,RegexOptions.IgnoreCase))return null;
            if(c.ControlType!=ControlType.ListItem && e.TryGetCurrentPattern(ExpandCollapsePattern.Pattern,out o)
               &&((ExpandCollapsePattern)o).Current.ExpandCollapseState!=ExpandCollapseState.LeafNode){
                op="expand";active=((ExpandCollapsePattern)o).Current.ExpandCollapseState!=ExpandCollapseState.Collapsed;
            }else if(c.ControlType!=ControlType.Group && e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out o)){
                var selection=((SelectionItemPattern)o).Current;
                object container;
                if(selection.SelectionContainer==null||!selection.SelectionContainer.TryGetCurrentPattern(SelectionPattern.Pattern,out container)||
                   ((SelectionPattern)container).Current.CanSelectMultiple)return null;
                op="list";active=selection.IsSelected;
            }else return null;
        }else if(c.ControlType==ControlType.TabItem && e.TryGetCurrentPattern(SelectionItemPattern.Pattern,out o)){
            if(surveying&&Regex.IsMatch(name,Risk,RegexOptions.IgnoreCase))return null;
            if(!Match(name,@"[\p{L}\p{N}_ .-]{1,36}")||Regex.IsMatch(name,"删除|支付|提交|上传|外发|发送|购买|覆盖|密码|令牌|密钥|delete|pay|submit|send|upload|password|secret|token",RegexOptions.IgnoreCase))return null;
            op="tab";active=((SelectionItemPattern)o).Current.IsSelected;
        }else if(c.ControlType==ControlType.Text){
            var m=Regex.Match(name,@"\A("+Field+@")(?:\s*[:：]\s*|\s+)("+Numeric+@")\z",RegexOptions.IgnoreCase);
            op="read";
            if(!m.Success&&surveying&&!Regex.IsMatch(name,Risk,RegexOptions.IgnoreCase)){
                m=Regex.Match(name,@"\A([\p{L}][\p{L} _-]{0,24}?)(?:\s*[:：]\s*|\s+)("+Numeric+@")\z");
                op="metric";
            }
            if(m.Success){name=m.Groups[1].Value;val=m.Groups[2].Value;}
            else{
                // Explicitly named, short, non-editable label/value pairs only.
                var pair=Regex.Match(name,@"\A([\p{L}][\p{L} _-]{0,24}?)\s*[:：]\s*([\p{L}\p{N} ._-]{1,32})\z");
                if(!pair.Success||!labels.Contains(pair.Groups[1].Value)||Regex.IsMatch(name,Risk,RegexOptions.IgnoreCase))return null;
                op="caption";name=pair.Groups[1].Value;val=pair.Groups[2].Value;
            }
        }else if(c.ControlType==ControlType.Edit&&Match(name,Field)&&e.TryGetCurrentPattern(ValuePattern.Pattern,out o)){
            var v=((ValuePattern)o).Current;
            if(observing&&!v.IsReadOnly)return null;
            if(v.IsReadOnly){
                if(!Match(v.Value,Numeric))return null;
                op="read";val=v.Value;
            }else{
                op="fill";blank=v.Value=="";
                // A nonempty input is never returned to the controller.
            }
        }else return null;
        if(observing)return new Item{op=op,name=name,active=active,enabled=c.IsEnabled};
        int[] rect={(int)b.Left,(int)b.Top,(int)b.Right,(int)b.Bottom};
        string tok=js.Serialize(new object[]{op,name,id,active,blank,val,rect,e.GetRuntimeId()});
        return new Item{id=id,op=op,name=name,active=active,blank=blank,value=val,enabled=c.IsEnabled,rect=rect,token=tok,node=e};
    }
    static List<Item> Scan(Target t){
        Check(t);
        var root=AutomationElement.FromHandle(new IntPtr(t.root));
        if(root.Current.ProcessId!=t.pid)throw new InvalidOperationException("identity");
        var kinds=new List<ControlType>{ControlType.TabItem,ControlType.Edit,ControlType.Text};
        if(surveying){
            if(root.FindFirst(TreeScope.Descendants,new PropertyCondition(AutomationElement.IsPasswordProperty,true))!=null)
                throw new InvalidOperationException("private");
            kinds.AddRange(new[]{ControlType.ListItem,ControlType.TreeItem,ControlType.Group});
        }
        if(engine)kinds.AddRange(new[]{ControlType.CheckBox,ControlType.List,ControlType.Slider,ControlType.Pane,
            ControlType.Custom,ControlType.Image,ControlType.Document,ControlType.DataGrid,ControlType.Tree});
        var filter=new OrCondition(kinds
            .Select(k=>(Condition)new PropertyCondition(AutomationElement.ControlTypeProperty,k)).ToArray());
        var nodes=root.FindAll(TreeScope.Descendants,filter);
        if(nodes.Count>700)throw new InvalidOperationException("large");
        var list=new List<Item>();
        foreach(AutomationElement node in nodes){
            var item=engine?DescribeAction(node,t):Describe(node,t);
            if(item!=null)list.Add(item);
        }
        if(list.Count>64)throw new InvalidOperationException("large");
        Check(t);
        return list;
    }
    static Item Pick(List<Item> items,string tok,string op){
        var item=items.SingleOrDefault(i=>i.token==tok&&i.op==op);
        if(item==null||!item.enabled)throw new InvalidOperationException("changed");
        if(items.Count(c=>c.name==item.name&&c.op==op)!=1)throw new InvalidOperationException("ambiguous");
        return item;
    }
    static void Fresh(Item i,Target t){
        Check(t);
        var v=engine?DescribeAction(i.node,t):Describe(i.node,t);
        if(v==null||!v.enabled||i.token!=v.token)throw new InvalidOperationException("changed");
    }
    static void QuietNavigation(Item item,Target target,ref bool issued){
        // The older managed client implicitly focuses a control before Select.
        // Use the Windows client with automatic focus disabled for this dispatch.
        var found=BackgroundUI.Locate(target.root,target.pid,item.node,item.name,item.id);
        if(item.op=="expand"){
            var exp=(DesktopUIA.IUIAutomationExpandCollapsePattern)found.GetCurrentPattern(ExpandCollapsePattern.Pattern.Id);
            Fresh(item,target);
            issued=true;exp.Expand();
        }else{
            var sel=(DesktopUIA.IUIAutomationSelectionItemPattern)found.GetCurrentPattern(SelectionItemPattern.Pattern.Id);
            Fresh(item,target);
            issued=true;sel.Select();
        }
        Result(new {applied=true,proof="focus-disabled"});
    }
    [STAThread] static void Main(){
        bool issued=false;
        Console.InputEncoding=Console.OutputEncoding=new UTF8Encoding(false);
        try{
            if(SetThreadDpiAwarenessContext(new IntPtr(-4))==IntPtr.Zero)throw new Exception();
            var r=js.Deserialize<Request>(Console.In.ReadToEnd());
            if(r.background && !String.IsNullOrEmpty(r.op))backgroundRoot=r.window.root;
            engine=r.engine;
            observing=r.observeOnly;
            if(observing&&(!r.sight||engine||r.op!=null||r.source!=null||r.value!=null))
                throw new InvalidOperationException("blocked");
            surveying=r.sight||engine;
            if(r.sight&&!engine&&r.op==null&&r.labels!=null&&r.labels.Length<=3)labels=r.labels;
            var items=Scan(r.window);
            if(observing){
                Result(new {items=items.Select(x=>new {x.op,x.name,x.active,x.enabled}).ToArray()});
                return;
            }
            if(r.op==null){Result(new {items});return;}
            var i=Pick(items,r.token,r.op);
            if(r.quiet){
                if(!r.sight||r.engine||i.active||(i.op!="list"&&i.op!="tab"&&i.op!="expand"))throw new InvalidOperationException("blocked");
                QuietNavigation(i,r.window,ref issued);
                return;
            }
            if(engine && i.op!="tab" && i.op!="list" && i.op!="expand"){
                RunAction(r,i,ref issued);
                return;
            }
            if(surveying&&i.op=="expand"&&!i.active){
                if(r.background){QuietNavigation(i,r.window,ref issued);return;}
                var exp=(ExpandCollapsePattern)i.node.GetCurrentPattern(ExpandCollapsePattern.Pattern);
                Fresh(i,r.window);
                issued=true;
                exp.Expand();
                Result(new {applied=true});
                return;
            }
            if((i.op=="tab"||(surveying&&i.op=="list"))&&!i.active){
                var sel=(SelectionItemPattern)i.node.GetCurrentPattern(SelectionItemPattern.Pattern);
                Fresh(i,r.window);
                if(engine&&i.op=="list"&&SelectWinList(r,i,sel,ref issued)){
                    Result(new {applied=true,proof="native-list"});
                    return;
                }
                if(engine&&i.op=="list"&&sel.Current.SelectionContainer!=null&&
                    sel.Current.SelectionContainer.Current.FrameworkId!="WPF"){
                    Result(new {error="blocked",kind=sel.Current.SelectionContainer.Current.ClassName});
                    return;
                }
                if(r.background){QuietNavigation(i,r.window,ref issued);return;}
                issued=true;
                sel.Select();
                Result(new {applied=true});
                return;
            }
            if(!surveying&&i.op=="fill"&&i.blank&&r.source!=null&&r.source.root!=r.window.root&&Match(r.value,Numeric)){
                var src=Pick(Scan(r.source),r.origin,"read");
                var val=(ValuePattern)i.node.GetCurrentPattern(ValuePattern.Pattern);
                Fresh(src,r.source);
                Fresh(i,r.window);
                if(src.value!=r.value||val.Current.IsReadOnly||val.Current.Value!="")throw new InvalidOperationException("changed");
                if(r.background){
                    var entry=BackgroundUI.Locate(r.window.root,r.window.pid,i.node,i.name,i.id);
                    var field=(DesktopUIA.IUIAutomationValuePattern)entry.GetCurrentPattern(ValuePattern.Pattern.Id);
                    Fresh(src,r.source);Fresh(i,r.window);
                    if(field.CurrentIsReadOnly!=0||field.CurrentValue!="")throw new InvalidOperationException("changed");
                    issued=true;field.SetValue(src.value);
                }else{
                    issued=true;val.SetValue(src.value);
                }
                Check(r.window);
                if(val.Current.Value!=src.value)throw new Exception();
                Result(new {applied=true});
                return;
            }
            Result(new {error="blocked"});
        }catch(Exception e){
            string code=new[]{"identity","modal","changed","ambiguous","screen","large","private","foreground","blocked"}.Contains(e.Message)?e.Message:
                (e is ElementNotAvailableException?"changed":"adapter");
            Result(new {error=issued?"unconfirmed":code});
        }
    }
}
