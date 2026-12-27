using System;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows.Automation;

// Use a UI Automation client with implicit keyboard focus disabled. Never change
// system focus settings, and never try to activate a previous window afterwards.
internal static class BackgroundUI {
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr hwnd,uint flags);
    internal static void Check(long root){
        IntPtr current=GetForegroundWindow(),target=new IntPtr(root);
        if(current==IntPtr.Zero || current==target || GetAncestor(current,3)==target)
            throw new InvalidOperationException("foreground");
    }
    internal static DesktopUIA.IUIAutomationElement Locate(long hwnd,int pid,AutomationElement node,string name,string id){
        var api=(DesktopUIA.IUIAutomation2)new DesktopUIA.CUIAutomation8Class();
        api.AutoSetFocus=0;
        if(api.AutoSetFocus!=0)throw new InvalidOperationException("blocked");
        var root=api.ElementFromHandle(new IntPtr(hwnd));
        var runtime=node.GetRuntimeId();
        var condition=api.CreatePropertyCondition(AutomationElement.ControlTypeProperty.Id,node.Current.ControlType.Id);
        var all=root.FindAll(DesktopUIA.TreeScope.TreeScope_Descendants,condition);
        DesktopUIA.IUIAutomationElement found=null;
        int n=all.Length;
        if(n>700)throw new InvalidOperationException("large");
        for(int j=0;j<n;j++){
            var x=all.GetElement(j);
            if(x.CurrentProcessId!=pid||!x.GetRuntimeId().SequenceEqual(runtime))continue;
            if(found!=null)throw new InvalidOperationException("ambiguous");
            found=x;
        }
        if(found==null||found.CurrentIsEnabled==0||found.CurrentIsOffscreen!=0||found.CurrentIsPassword!=0||
            (found.CurrentName??"").Trim()!=name||(found.CurrentAutomationId??"")!=id)
            throw new InvalidOperationException("changed");
        return found;
    }
}
