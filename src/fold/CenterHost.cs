using System;
using System.Text;
using System.Reflection;
using System.Runtime.InteropServices;
using System.IO;
using System.Drawing;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using System.Windows.Forms;
using System.Linq;
using System.Web.Script.Serialization;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;

[assembly: AssemblyTitle("折页")]
[assembly: AssemblyProduct("折页 · 桌面助手")]
[assembly: AssemblyDescription("本地桌面任务与对话")]
[assembly: AssemblyFileVersion("1.0.0.28")]


internal static class UserLanguage {
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    static extern ushort GetUserDefaultUILanguage();
    public static readonly bool Chinese = (GetUserDefaultUILanguage() & 0x3ff)==4;
    public static bool English = !Chinese;
    public static string Pick(string zh,string en){return English?en:zh;}
}
internal static class MainApp {
    internal static readonly string Home=AppDomain.CurrentDomain.BaseDirectory;
    internal static readonly string Data=Path.GetFullPath(Path.Combine(Home,@"..\Data"));
    internal static readonly string State=Path.Combine(Data,"State");
    internal static readonly string Binding=Path.Combine(Home,"WebView2");
    internal static readonly string Python=Path.Combine(Home,@"Runtime\python.exe");
    internal static readonly string AppId="Fold.Standalone."+Convert.ToBase64String(System.Security.Cryptography.SHA256.Create().ComputeHash(Encoding.UTF8.GetBytes(Home.ToUpperInvariant()))).Replace('/','_');

    internal static string Test="",Dir;
    internal static EventWaitHandle ShowRequest;
    internal static void Log(string s) {
        try{File.AppendAllText(Path.Combine(Dir,"host.log"),DateTime.Now.ToString("HH:mm:ss ")+s+Environment.NewLine,Encoding.UTF8);}catch{}
    }
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [STAThread] static int Main(string[] args) {
        if(args.Length!=0 || !File.Exists(Path.Combine(Home,"fold.install")))return 2;

        Dir=Path.Combine(State,Test!=""?Test:"Center");
        if(Test.StartsWith("stage25-") && Directory.Exists(Path.Combine(Dir,"second")))Dir=Path.Combine(Dir,"second");
        Directory.CreateDirectory(Dir);
        try{
            AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{
                string n=new AssemblyName(e.Name).Name;
                if(n!="Microsoft.Web.WebView2.Core" && n!="Microsoft.Web.WebView2.WinForms")return null;
                return Assembly.LoadFrom(Path.Combine(Binding,n+".dll"));
            };
            if(!SetProcessDpiAwarenessContext(new IntPtr(-4)))throw new InvalidOperationException("DPI mode unavailable");
            bool owns;
            using(ShowRequest=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\Fold.Show"+AppId+Test))
            using(var mutex=new Mutex(true,@"Local\"+AppId+Test,out owns)){
                if(!owns){ShowRequest.Set();return 0;}
                return Run();
            }
        }catch(Exception e){Log(e.ToString());return 1;}
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static int Run(){
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
        CoreWebView2Environment.SetLoaderDllFolderPath(Binding);
        Log("WebView2 "+CoreWebView2Environment.GetAvailableBrowserVersionString());
        using(var form=new CenterHost())
        using(var wake=new System.Windows.Forms.Timer{Interval=300}){
            wake.Tick+=(s,e)=>{if(ShowRequest.WaitOne(0))form.RestoreCenter();};
            wake.Start();
            Application.Run(form);
        }
        return 0;
    }
}

internal sealed class CenterHost: Form {
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hwnd,int command);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd,IntPtr after,int x,int y,int w,int h,uint flags);
    readonly bool test=MainApp.Test!="";
    // Startup, task notifications and duplicate launches never request keyboard focus.
    protected override bool ShowWithoutActivation {get{return true;}}
    protected override CreateParams CreateParams {
        get {
            var p=base.CreateParams;
            p.ExStyle|=0x00040000; // WS_EX_APPWINDOW
            // Suppress activation only while the WebView starts. Keeping
            // WS_EX_NOACTIVATE here permanently routes typing to another app.
            if(!loaded)p.ExStyle|=0x08000000;
            return p;
        }
    }
    // Form.MinimumSize calls SetWindowPos without SWP_NOACTIVATE even when
    // the form is still hidden. Supply the tracking limit without moving it.
    [StructLayout(LayoutKind.Sequential)]
    struct WindowLimits { public Point Reserved,MaxSize,MaxPosition,MinTrack,MaxTrack; }
    Size minTrack;
    protected override void WndProc(ref Message m){
        if(test && (m.Msg==7 || (m.Msg==6&&(m.WParam.ToInt64()&65535)!=0)))
            MainApp.Log("native activation "+m.Msg);
        if(m.Msg==0x24 && !minTrack.IsEmpty){ // WM_GETMINMAXINFO
            base.WndProc(ref m);
            var limits=(WindowLimits)Marshal.PtrToStructure(m.LParam,typeof(WindowLimits));
            limits.MinTrack=new Point(minTrack.Width,minTrack.Height);
            Marshal.StructureToPtr(limits,m.LParam,false);
            return;
        }
        // The person can still deliberately click the window to edit a prompt.
        if(m.Msg==0x21 && !closing){ // WM_MOUSEACTIVATE
            int mouse=(int)((m.LParam.ToInt64()>>16)&0xffff);
            if(mouse==0x201 || mouse==0xa1){m.Result=new IntPtr(1);return;}
        }
        base.WndProc(ref m);
    }
    readonly WebView2 web=new WebView2();
    readonly JavaScriptSerializer js=new JavaScriptSerializer(){MaxJsonLength=4000000};
    readonly Screen screen;
    Process worker;
    bool closing,done,loaded;
    NotifyIcon tray;
    internal void RestoreCenter(){
        if(closing)return;
        if(test)CheckPosition("restore");
        if(!Visible)Show();
        if(WindowState==FormWindowState.Minimized)ShowWindow(Handle,4); // SW_SHOWNOACTIVATE
        if(tray!=null)tray.Visible=false;
    }
    void Background(){
        if(!test){
            if(tray==null){
                tray=new NotifyIcon{Icon=this.Icon,Text=UserLanguage.Pick("折页 · 后台运行","Fold · Running in background")};
                tray.DoubleClick+=(s,e)=>RestoreCenter();
                tray.BalloonTipClicked+=(s,e)=>RestoreCenter();
                tray.ContextMenuStrip=new ContextMenuStrip();
                tray.ContextMenuStrip.Items.Add(UserLanguage.Pick("打开控制中心","Open Fold"),null,(s,e)=>RestoreCenter());
                tray.ContextMenuStrip.Items.Add(UserLanguage.Pick("退出并停止调度","Quit and stop schedules"),null,(s,e)=>Close());
            }
            tray.Visible=true;
        }
        Hide();
        if(test)CheckPosition("background");
    }
    int index=0;
    public CenterHost(){
        Text=UserLanguage.Pick("折页 · 桌面助手","Fold · Desktop assistant");
        Icon=System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        ShowIcon=true;
        BackColor=Color.FromArgb(247,247,247);
        StartPosition=FormStartPosition.Manual;
        AutoScaleMode=AutoScaleMode.None;
        screen=Screen.AllScreens.Where(s=>!s.Primary).OrderByDescending(s=>s.WorkingArea.Width*s.WorkingArea.Height).FirstOrDefault();
        if(screen==null){
            if(test)throw new InvalidOperationException("No secondary display");
            screen=Screen.PrimaryScreen;
        }
        Rectangle r=screen.WorkingArea;
        Bounds=new Rectangle(r.X+80,r.Y+80,760,530);
        web.Dock=DockStyle.Fill;web.DefaultBackgroundColor=BackColor;
        Controls.Add(web);
        IntPtr handle=Handle;
        // An owner window may have been constructed at the primary screen's
        // scale. Move the hidden form before asking for its destination DPI.
        if(!SetWindowPos(handle,IntPtr.Zero,r.X+80,r.Y+80,760,530,0x14))
            throw new InvalidOperationException("Initial placement failed");
        double scale=GetDpiForWindow(handle)/96.0;
        int w=Math.Min((int)(1380*scale),r.Width-80);
        int h=Math.Min((int)(840*scale),r.Height-80);
        if(w<700||h<500)throw new InvalidOperationException("Insufficient screen size");
        minTrack=new Size(Math.Min(w,(int)(850*scale)),Math.Min(h,(int)(610*scale)));
        if(!SetWindowPos(handle,IntPtr.Zero,r.X+(r.Width-w)/2,r.Y+(r.Height-h)/2,w,h,0x14))
            throw new InvalidOperationException("Positioning failed");
        double placedScale=GetDpiForWindow(handle)/96.0;
        if(Math.Abs(placedScale-scale)>.01){
            w=Math.Min((int)(1380*placedScale),r.Width-80);h=Math.Min((int)(840*placedScale),r.Height-80);
            minTrack=new Size(Math.Min(w,(int)(850*placedScale)),Math.Min(h,(int)(610*placedScale)));
            if(!SetWindowPos(handle,IntPtr.Zero,r.X+(r.Width-w)/2,r.Y+(r.Height-h)/2,w,h,0x14))
                throw new InvalidOperationException("DPI adjustment failed");
        }
        CheckPosition("hidden");
        Shown+=Initialize;
        FormClosing+=OnClosing;
        FormClosed+=(s,e)=>{if(tray!=null){tray.Visible=false;tray.Dispose();}};
    }
    void CheckPosition(string step){
        Screen current=Screen.FromHandle(Handle);
        if(test && (current.Primary||current.DeviceName!=screen.DeviceName||!current.WorkingArea.Contains(Bounds)))
            throw new InvalidOperationException("Outside secondary screen");
        if(test)MainApp.Log(step+" "+current.DeviceName+" "+Bounds+" dpi "+GetDpiForWindow(Handle));
    }
    async void Initialize(object sender,EventArgs args) {
        try{
            CheckPosition("visible");
            var options=new CoreWebView2EnvironmentOptions("--disable-background-networking --disable-extensions --no-first-run --disable-component-update --disable-lcd-text");
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(MainApp.State,test?"CenterTestBrowser":"CenterBrowser"),options);
            await web.EnsureCoreWebView2Async(env);
            var v=web.CoreWebView2;
            v.Settings.AreDefaultContextMenusEnabled=false;
            v.Settings.AreDevToolsEnabled=false;
            v.Settings.AreHostObjectsAllowed=false;
            v.Settings.AreDefaultScriptDialogsEnabled=false;
            v.Settings.IsZoomControlEnabled=false;
            v.Settings.IsStatusBarEnabled=false;
            v.Settings.IsWebMessageEnabled=true;
            v.Settings.AreBrowserAcceleratorKeysEnabled=false;
            v.NewWindowRequested+=(o,e)=>e.Handled=true;
            v.DownloadStarting+=(o,e)=>e.Cancel=true;
            v.PermissionRequested+=(o,e)=>e.State=CoreWebView2PermissionState.Deny;
            bool sentPage=false;
            v.NavigationStarting+=(o,e)=>{
                if(test)MainApp.Log("navigation "+e.Uri.Substring(0,Math.Min(e.Uri.Length,25)));
                if(sentPage || loaded||!e.Uri.StartsWith("data:text/html",StringComparison.OrdinalIgnoreCase)){e.Cancel=true;return;}
                sentPage=true;
            };
            v.WebMessageReceived+=Receive;
            v.NavigationCompleted+=(o,e)=>{
                if(!e.IsSuccess){Fail("Navigation "+e.WebErrorStatus);return;}
                loaded=true;
                UpdateStyles(); // Allow the next user click, never request focus.
                MainApp.Log("renderer ready");
                if(!MainApp.Test.StartsWith("stagefocus-"))StartWorker();
            };
            string page=File.ReadAllText(Path.Combine(MainApp.Home,"center.html"),Encoding.UTF8);
            page=page.Replace("/*CENTER_CSS*/",File.ReadAllText(Path.Combine(MainApp.Home,"center.css"),Encoding.UTF8))
                     .Replace("/*CENTER_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"center.js"),Encoding.UTF8))
                     .Replace("/*DESKTOP_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"desk.js"),Encoding.UTF8));
            page=page.Replace("/*ACTION_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"action.js"),Encoding.UTF8));
            page=page.Replace("/*EXPLORE_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"explore.js"),Encoding.UTF8));
            page=page.Replace("/*MISSION_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"mission24.js"),Encoding.UTF8));
            page=page.Replace("/*MODELS_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"models27.js"),Encoding.UTF8));
            page=page.Replace("/*AGENTS_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"agents91.js"),Encoding.UTF8));
            page=page.Replace("/*PERMISSIONS_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"permissions92.js"),Encoding.UTF8));
            page=page.Replace("/*LAYERS_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"layers93.js"),Encoding.UTF8));
            page=page.Replace("/*PROJECT_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"project96.js"),Encoding.UTF8));
            page=page.Replace("/*COLLAB_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"collab95.js"),Encoding.UTF8));
            page=page.Replace("/*SHARING_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"sharing94.js"),Encoding.UTF8));
            page=page.Replace("/*PRACTICE_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"practice23.js"),Encoding.UTF8));
            page=page.Replace("/*ADAPT_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"adapt22.js"),Encoding.UTF8));
            page=page.Replace("/*PARAM_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"sequence21.js"),Encoding.UTF8));
            page=page.Replace("/*TEACH_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"teaching20.js"),Encoding.UTF8));
            page=page.Replace("/*STUDIO_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"studio19.js"),Encoding.UTF8));
            page=page.Replace("/*SCHEDULE_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"scheduler.js"),Encoding.UTF8));
            page=page.Replace("/*REPAIR_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"recovery.js"),Encoding.UTF8));
            page=page.Replace("/*AUTO_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"orchestration.js"),Encoding.UTF8));
            page=page.Replace("/*PIPE_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"pipeline.js"),Encoding.UTF8));
            page=page.Replace("/*BENCH_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"real_bench.js"),Encoding.UTF8));
            page=page.Replace("/*MCP_JS*/",File.ReadAllText(Path.Combine(MainApp.Home,"plugins.js"),Encoding.UTF8));
            if(MainApp.Test.StartsWith("stagefocus-"))
                page=page.Replace("/*TEST_DRIVER*/","setTimeout(()=>post('background'),2200)");
            else if(MainApp.Test.StartsWith("stage27-"))
                page=page.Replace("/*TEST_DRIVER*/",File.ReadAllText(Path.Combine(MainApp.Home,File.Exists(Path.Combine(MainApp.Dir,"managed.flag"))?"center_ui_test.js":"center27_test.js"),Encoding.UTF8));
            else if(test)page=page.Replace("/*TEST_DRIVER*/",File.ReadAllText(Path.Combine(MainApp.Home,MainApp.Test.StartsWith("stageui-")?"center_ui_test.js":MainApp.Test.StartsWith("stage26-")?"center26_test.js":MainApp.Test.StartsWith("stage25-")?"center25_test.js":MainApp.Test.StartsWith("stage24-")?"center24_test.js":MainApp.Test.StartsWith("stage23-")?"center23_test.js":MainApp.Test.StartsWith("stage22-")?"center22_test.js":MainApp.Test.StartsWith("stage21-")?"center21_test.js":MainApp.Test.StartsWith("stage20-")?"center20_test.js":MainApp.Test.StartsWith("stage19-")?"center19_test.js":MainApp.Test.StartsWith("stage18-")?"center18_test.js":MainApp.Test.StartsWith("stage17-")?"center17_test.js":MainApp.Test.StartsWith("stage16-")?"center16_test.js":MainApp.Test.StartsWith("stage15-")?"center15_test.js":MainApp.Test.StartsWith("stage14-")?"center14_test.js":MainApp.Test.StartsWith("stage13-")?"center13_test.js":MainApp.Test.StartsWith("stage12-")?"center12_test.js":MainApp.Test.StartsWith("stage11-")?"center11_test.js":MainApp.Test.StartsWith("stage10-")?"center10_test.js":MainApp.Test.StartsWith("stage9-")?"center9_test.js":"center_test.js"),Encoding.UTF8));
            page=page.Replace("/*WINDOWS_UI*/",UserLanguage.Chinese?"window.foldWindowsUI='zh';":"window.foldWindowsUI='en';");
            v.NavigateToString(page);
        }catch(Exception e){Fail(e.ToString());}
    }
    void StartWorker(){
        var psi=new ProcessStartInfo(MainApp.Python,"-X utf8 -B -u center.py"+(test?" --test "+MainApp.Test:""));
        psi.WorkingDirectory=MainApp.Home;psi.CreateNoWindow=true;psi.UseShellExecute=false;
        psi.RedirectStandardInput=psi.RedirectStandardOutput=psi.RedirectStandardError=true;
        psi.StandardOutputEncoding=psi.StandardErrorEncoding=Encoding.UTF8;
        psi.EnvironmentVariables["PYTHONUTF8"]="1";
        psi.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
        foreach(string k in new[]{"PYTHONPATH","PYTHONHOME","VIRTUAL_ENV","TCL_LIBRARY","TK_LIBRARY"})psi.EnvironmentVariables.Remove(k);

        worker=new Process{StartInfo=psi,EnableRaisingEvents=true};
        worker.OutputDataReceived+=(o,e)=>{
            if(e.Data==null||IsDisposed)return;
            try{BeginInvoke((Action)(()=>{
                if(IsDisposed)return;
                try{
                    if(!Visible && !closing && e.Data.EndsWith("\"type\":\"scheduler\"}")){
                        var obj=js.Deserialize<Dictionary<string,object>>(e.Data);
                        if(obj.ContainsKey("alert") && true.Equals(obj["alert"])){
                            if(test && MainApp.Test.StartsWith("stage18-"))RestoreCenter();
                            else if(tray!=null)tray.Text=UserLanguage.Pick("折页 · 定时任务有新结果","Fold · New scheduled results");
                        }
                    }
                    web.CoreWebView2.PostWebMessageAsJson(e.Data);
                }catch{MainApp.Log("Ignored malformed reply");}
            }));}catch{}
        };
        worker.ErrorDataReceived+=(o,e)=>{if(e.Data!=null && test)MainApp.Log("python "+e.Data);};
        worker.Exited+=(o,e)=>{
            try{BeginInvoke((Action)(()=>{
                done=true;MainApp.Log("backend stopped "+worker.ExitCode);
                if(closing)Close();else Fail("Backend stopped");
            }));}catch{}
        };
        worker.Start();worker.BeginOutputReadLine();worker.BeginErrorReadLine();
    }
    void Send(string s){
        if(worker==null||worker.HasExited)return;
        // stdin on Windows uses the system code page. Write explicit UTF-8.
        var bytes=Encoding.UTF8.GetBytes(s+"\n");
        worker.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
        worker.StandardInput.BaseStream.Flush();
    }
    async void Receive(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        try{
            if(e.Source!="about:blank"){if(test)MainApp.Log("origin "+e.Source.Substring(0,Math.Min(e.Source.Length,28)));return;}
            string raw=e.TryGetWebMessageAsString();
            if(raw==null||raw.Length>12000||raw.Contains("\n")||raw.Contains("\r"))return;
            var obj=js.Deserialize<Dictionary<string,object>>(raw);
            string action=obj.ContainsKey("action")?obj["action"] as string:"";
            // A page cannot assert that the user picked an arbitrary path.
            if(action=="nativePick96"||action=="nativePick98"||action=="nativeFolder99")return;
            if(action=="pickFolder99"){
                object seq;
                if(test||closing||obj.Count!=2||!obj.TryGetValue("serial",out seq)||!(seq is int)||(int)seq<1)return;
                using(var dialog=new FolderBrowserDialog()){
                    dialog.ShowNewFolderButton=false;
                    dialog.Description=UserLanguage.Pick("在本机分析此目录的 Python 文件与 Git 索引，最多 64 个 Python 文件","Analyze this folder's Python files and Git index locally (up to 64 Python files)");
                    string folder=dialog.ShowDialog(this)==DialogResult.OK?dialog.SelectedPath:"";
                    if(!closing)Send(js.Serialize(new{action="nativeFolder99",serial=(int)seq,folder=folder}));
                }
                return;
            }
            if(action=="pickProject96"||action=="pickProject98"){
                object seq;
                if(test||closing||obj.Count!=2||!obj.TryGetValue("serial",out seq)||!(seq is int)||(int)seq<1)return;
                using(var dialog=new OpenFileDialog()){
                    bool multi=action=="pickProject98";
                    dialog.Multiselect=multi;
                    dialog.RestoreDirectory=true;
                    dialog.DereferenceLinks=false;
                    dialog.CheckFileExists=true;
                    dialog.Filter="Python (*.py)|*.py";
                    dialog.Title=multi?UserLanguage.Pick("选择同一文件夹内的 2 到 4 个 Python 文件","Select 2–4 Python files from one folder"):UserLanguage.Pick("选择项目中的 Python 文件","Select a Python file in your project");
                    string path=dialog.ShowDialog(this)==DialogResult.OK?dialog.FileName:"";
                    if(!closing && multi)Send(js.Serialize(new{action="nativePick98",serial=(int)seq,files=path==""?new string[0]:dialog.FileNames}));
                    else if(!closing)Send(js.Serialize(new{action="nativePick96",serial=(int)seq,file=path}));
                }
                return;
            }
            if(action=="localeChanged31"){
                object language;
                if(!obj.TryGetValue("lang",out language) || !(language is string) || ((string)language!="zh"&&(string)language!="en"))return;
                UserLanguage.English=(string)language=="en";
                Text=UserLanguage.Pick("折页 · 桌面助手","Fold · Desktop assistant");
                if(tray!=null){
                    tray.Text=UserLanguage.Pick("折页 · 后台运行","Fold · Running in background");
                    tray.ContextMenuStrip.Items[0].Text=UserLanguage.Pick("打开控制中心","Open Fold");
                    tray.ContextMenuStrip.Items[1].Text=UserLanguage.Pick("退出并停止调度","Quit and stop schedules");
                }
            } else if(test && action=="capture"){
                CheckPosition("capture");
                string path=Path.Combine(MainApp.Dir,"view-"+(++index)+".png");
                using(var stream=File.Open(path,FileMode.CreateNew,FileAccess.Write))
                    await web.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
                web.CoreWebView2.PostWebMessageAsJson("{\"type\":\"captured\",\"index\":"+index+"}");
            } else if(test && action=="tested"){
                File.WriteAllText(Path.Combine(MainApp.Dir,"gui.json"),raw,new UTF8Encoding(false));
                Close();
            } else if(action=="background"&&!closing){
                Background();
            } else if(action=="openPlugins"&&!test){
                var folder=Path.Combine(MainApp.Home,"MCPPlugins");
                if(Directory.Exists(folder)&&(File.GetAttributes(folder)&FileAttributes.ReparsePoint)==0)
                    Process.Start(new ProcessStartInfo(folder){UseShellExecute=true});
            } else if(action=="openWorkspace"&&!test){
                var folder=Path.Combine(MainApp.Data,"Workspace");
                if(Directory.Exists(folder))Process.Start(new ProcessStartInfo(folder){UseShellExecute=true});
            } else if(!closing)Send(raw);
        }catch(Exception exc){MainApp.Log(exc.GetType().Name);}
    }
    void Fail(string message){
        MainApp.Log(message);
        if(test){Close();return;}
        RestoreCenter();
        Text=UserLanguage.Pick("控制中心启动失败 · 请查看 ","Startup failed. See ")+Path.Combine(MainApp.Dir,"host.log");
        web.Visible=false;
        Controls.Add(new Label{Dock=DockStyle.Fill,Text=Text,TextAlign=ContentAlignment.MiddleCenter});
    }
    void OnClosing(object s,FormClosingEventArgs e){
        if(worker==null||done||worker.HasExited)return;
        e.Cancel=true;
        if(!closing){
            closing=true;Text=UserLanguage.Pick("正在保存进度并退出…","Saving and closing…");
            try{Send("{\"action\":\"shutdown\"}");}catch{}
        }
    }
}
