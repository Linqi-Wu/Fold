// Generate interop metadata from the installed Windows UI Automation typelib only.
using System;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.IO;
class UiaTypes : ITypeLibImporterNotifySink {
    [DllImport("oleaut32.dll",CharSet=CharSet.Unicode,PreserveSig=false)]
    static extern void LoadTypeLibEx(string path,int regkind,out ITypeLib library);
    public void ReportEvent(ImporterEventKind kind,int code,string message) {}
    public Assembly ResolveRef(object library){throw new InvalidOperationException("Unexpected external reference");}
    static void Main(){
        ITypeLib library;
        LoadTypeLibEx(Path.Combine(Environment.SystemDirectory,"UIAutomationCore.dll"),2,out library);
        var assembly=new TypeLibConverter().ConvertTypeLibToAssembly(library,"DesktopUIA.dll",
             TypeLibImporterFlags.None,new UiaTypes(),null,null,"DesktopUIA",null);
        assembly.Save("DesktopUIA.dll");
    }
}
