using System;
using System.Text;
using System.Diagnostics;
using System.Windows.Automation;
using System.Linq;
using System.Runtime.InteropServices;

// Narrow UIA adapter. Restricted to an existing Notepad window and an exact tab.
class Tabs {
    [DllImport("user32.dll")]
    static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
    static AutomationElement[] Find(AutomationElement e,ControlType t) {
        return e.FindAll(TreeScope.Descendants, new PropertyCondition(AutomationElement.ControlTypeProperty,t)).Cast<AutomationElement>().ToArray();
    }
    static bool Match(AutomationElement e,string name) {
        string n=e.Current.Name.Trim();
        return n==name || n.StartsWith(name+". ") || n.StartsWith(name+", ") || n.EndsWith("\\"+name) || Find(e,ControlType.Text).Any(t=>t.Current.Name==name);
    }
    [STAThread] public static int Main(string[] args) {
        Console.OutputEncoding=new UTF8Encoding(false);
        try {
            var handle=new IntPtr(long.Parse(args[0]));
            var w=AutomationElement.FromHandle(handle);
            if(args[1]=="outline"){
                string process=Process.GetProcessById(w.Current.ProcessId).ProcessName.ToLowerInvariant();
                if(!new[]{"notepad","explorer","calculator","calculatorapp","winword","excel","powerpnt","mspaint","paint","wordpad"}.Contains(process))return 12;
                Console.WriteLine(process);
                var types=new[]{ControlType.Button,ControlType.MenuItem,ControlType.MenuBar,ControlType.Tab,ControlType.ToolBar,ControlType.ComboBox,ControlType.CheckBox,ControlType.Document,ControlType.Edit,ControlType.List,ControlType.Tree,ControlType.DataGrid,ControlType.Slider,ControlType.RadioButton};
                var filters=types.Select(t=>(Condition)new PropertyCondition(AutomationElement.ControlTypeProperty,t)).ToArray();
                int count=0;
                foreach(AutomationElement el in w.FindAll(TreeScope.Descendants,new OrCondition(filters))){
                    try {
                        var cur=el.Current;
                        if(cur.IsOffscreen||cur.IsPassword)continue;
                        string label=(cur.ControlType==ControlType.Edit||cur.ControlType==ControlType.Document||cur.ControlType==ControlType.ComboBox)?"":cur.Name;
                        label=label.Replace("\n"," ").Replace("\r"," ").Replace("\t"," ");
                        Console.WriteLine(cur.ControlType.ProgrammaticName.Replace("ControlType.","")+"\t"+label.Substring(0,Math.Min(label.Length,56)));
                        if(++count>=60)break;
                    }catch(ElementNotAvailableException){}
                }
                return 0;
            }
            if(args[1]=="test-focus"){
                var caption=new StringBuilder(100);
                GetWindowText(GetAncestor(handle,2),caption,caption.Capacity);
                if(caption.ToString()!="Qwen \u00b7 \u7126\u70b9\u5207\u6362\u6d4b\u8bd5" || w.Current.ControlType!=ControlType.Edit || w.Current.ProcessId!=int.Parse(args[2]))return 11;
                w.SetFocus();
                return 0;
            }
            if(!Process.GetProcessById(w.Current.ProcessId).ProcessName.Equals("notepad",StringComparison.OrdinalIgnoreCase))return 3;
            var tabs=Find(w,ControlType.TabItem);
            if(args[1]=="count"){Console.WriteLine(tabs.Length);return 0;}
            var matches=tabs.Where(t=>Match(t,args[2])).ToArray();
            if(args[1]=="exists")return matches.Length>0?0:1;
            if(matches.Length!=1){Console.WriteLine("tabs="+tabs.Length+" matches="+matches.Length);return 4;}
            var target=matches[0];
            var selection=(SelectionItemPattern)target.GetCurrentPattern(SelectionItemPattern.Pattern);
            if(args[1]=="switch"){selection.Select();return 0;}
            if(!selection.Current.IsSelected)return 5;
            if(args[1]=="selected")return 0;
            if(args[1]=="close"){
                var buttons=Find(target,ControlType.Button).Where(b=>b.Current.AutomationId.IndexOf("Close",StringComparison.OrdinalIgnoreCase)>=0 || b.Current.Name.Contains("关闭") || b.Current.Name.StartsWith("Close")).ToArray();
                if(buttons.Length!=1)return 6;
                ((InvokePattern)buttons[0].GetCurrentPattern(InvokePattern.Pattern)).Invoke();return 0;
            }
            return 9;
        }catch(Exception ex){Console.WriteLine(ex.GetType().Name);return 10;}
    }
}
