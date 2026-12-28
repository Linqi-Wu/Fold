using System;
using System.IO;
using System.Linq;
using System.IO.Compression;
using System.Reflection;
using System.Drawing;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Windows.Forms;
[assembly: AssemblyTitle("折页安装程序")]
[assembly: AssemblyProduct("折页")]
[assembly: AssemblyFileVersion("1.0.0.31")]


internal static class UserLanguage {
    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    static extern ushort GetUserDefaultUILanguage();
    public static readonly bool Chinese = (GetUserDefaultUILanguage() & 0x3ff)==4;
    public static bool English = !Chinese;
    public static string Pick(string zh,string en){return English?en:zh;}
}
internal static class Install {
    internal static string Root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        Payload.CpuOnly?"Fold-v1.0.0-alpha.31-CPU":"Fold-v1.0.0-alpha.31"+(Payload.Arch.Length>0?"-"+Payload.Arch:""));
    internal static bool WrongPlatform;
    [DllImport("kernel32.dll",ExactSpelling=true,SetLastError=true)]
    static extern bool IsWow64Process2(IntPtr process,out ushort current,out ushort native);
    static string NativeArch(){
        ushort current,native;
        try{
            if(!IsWow64Process2(new IntPtr(-1),out current,out native))return "";
        }catch(EntryPointNotFoundException){return Environment.Is64BitOperatingSystem?"x64":"";}
        return native==0xAA64?"ARM64":native==0x8664?"x64":"";
    }
    internal static string PlatformError(string target,string native){
        if(target.Length==0 || target==native)return "";
        if(native.Length==0)return UserLanguage.Pick("无法识别系统类型。请检查 Windows 版本。","Could not identify the Windows system type.");
        return UserLanguage.Pick("请使用 "+native+" 版折页。这台电脑不适用 "+target+" 安装包。",
            "Use the "+native+" installer on this PC. You selected "+target+".");
    }
    internal static bool Recover;
    internal static string NextFolder(){
        for(int i=1;i<=99;i++){
            string candidate=Root+"-"+i;
            if(candidate.Length<=108 && NewDir(candidate))return candidate;
        }
        throw new InvalidOperationException(UserLanguage.Pick("请使用 --target 指定较短的新目录。","Use --target to choose a shorter new folder."));
    }
    internal static bool LocalLink,Silent,Secondary,NoLaunch,VerifyOnly;
    internal static int Result=1;
    internal static string Stage=UserLanguage.Pick("检查系统","Checking system");
    internal static Action<int,string> Progress=(n,s)=>{};
    internal static string LogPath=Path.Combine(Path.GetTempPath(),"FoldSetup-"+Process.GetCurrentProcess().Id+".log");
    internal static void Log(string text){
        try{File.AppendAllText(LogPath,DateTime.Now.ToString("HH:mm:ss")+" "+text+Environment.NewLine,Encoding.UTF8);}catch{}
    }
    static void Step(int n,string text){Stage=text;Log(text);Progress(n,text);}
    static void Check(bool v,string why){if(!v)throw new InvalidOperationException(why);}
    static void Local(string path){
        var di=new DirectoryInfo(path);
        for(;di!=null;di=di.Parent)if(di.Exists)
            Check((di.Attributes&FileAttributes.ReparsePoint)==0,UserLanguage.Pick("请使用本机普通目录，避开目录链接。","Use a local folder without links."));
    }
    static string Hash(Stream s){
        using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();
    }
    static string FileHash(string path){
        using(var stream=File.OpenRead(path))return Hash(stream);
    }
    static string Name(string folder,string name){
        Check(name.Length>0 && !Path.IsPathRooted(name) && name.IndexOfAny(new[]{':','\\','\0'})<0,UserLanguage.Pick("安装包路径异常。","Invalid package path."));
        foreach(var part in name.Split('/'))Check(part.Length>0 && part.TrimEnd('.',' ')==part,UserLanguage.Pick("安装包路径异常。","Invalid package path."));
        var full=Path.GetFullPath(Path.Combine(folder,name));
        Check(full.StartsWith(folder+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),UserLanguage.Pick("安装包路径越界。","Package path outside the folder."));
        Check(full.Length<255,UserLanguage.Pick("安装目录太长，请选择较短的本机目录。","Use a shorter installation path."));
        return full;
    }
    const string BlockPrefix="fold.blocks/";
    static string BlockSource(string name){
        var parts=name.Split('/');
        if(parts.Length==2 && parts[1].Length>0){
            if(parts[0]=="ArmEngine" || parts[0]=="CpuEngine")return "Engine/"+parts[1];
            if(parts[0]=="ArmCpuEngine")return "ArmEngine/"+parts[1];
        }
        throw new InvalidDataException("Invalid shared file.");
    }
    internal static void Restore(Stream input,Stream origin,Stream output,long size){
        // FB01. A positive count references previously verified bytes. A negative count is literal.
        var buffer=new byte[81920];
        using(var reader=new BinaryReader(input,Encoding.UTF8,true)){
            if(reader.ReadUInt32()!=0x31304246 || size<=0)throw new InvalidDataException();
            while(size>0){
                int run=reader.ReadInt32();
                long count=Math.Abs((long)run);
                if(count==0 || count>size)throw new InvalidDataException();
                Stream source=input;
                if(run>0){
                    long offset=reader.ReadUInt32();
                    if(offset>origin.Length-count)throw new InvalidDataException();
                    origin.Position=offset;
                    source=origin;
                }
                size-=count;
                while(count>0){
                    int n=source.Read(buffer,0,(int)Math.Min(count,buffer.Length));
                    if(n<=0)throw new EndOfStreamException();
                    output.Write(buffer,0,n);
                    count-=n;
                }
            }
            if(input.ReadByte()!=-1)throw new InvalidDataException();
        }
    }
    static void Expand(string app,bool existing){
        Step(5,UserLanguage.Pick("检查安装包完整性","Checking package integrity"));
        using(var packed=Assembly.GetExecutingAssembly().GetManifestResourceStream("Fold.zip")){
            Check(packed!=null && Hash(packed)==Payload.Sha,UserLanguage.Pick("安装包不完整，请重新获取完整安装包。","Package incomplete. Download again."));
            packed.Position=0;
            using(var zip=new ZipArchive(packed,ZipArchiveMode.Read)){
                var first=zip.Entries[0];
                Check(first.FullName=="fold.manifest" && first.Length<4000000,UserLanguage.Pick("文件清单无效。","Invalid manifest."));
                var entries=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
                string listing;
                using(var read=new StreamReader(first.Open(),Encoding.UTF8))listing=read.ReadToEnd();
                foreach(var line in listing.Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries)){
                    var parts=line.Split('\t');
                    Check(parts.Length==3 && parts[0].Length==64,UserLanguage.Pick("文件清单有误。","Invalid file list."));
                    entries.Add(parts[2],parts[0]+"\t"+parts[1]);
                }
                Check(entries.Count==zip.Entries.Count-1 && entries.ContainsKey("Fold.exe"),UserLanguage.Pick("文件数量不匹配。","File count mismatch."));
                Step(12,existing?UserLanguage.Pick("正在核验已安装文件","Verifying installation"):UserLanguage.Pick("正在安装折页和本机运行环境","Installing Fold and the local runtime"));
                var verified=new HashSet<string>(StringComparer.Ordinal);
                long bytes=0;int last=12;
                foreach(var item in zip.Entries.Skip(1)){
                    bool shared=item.FullName.StartsWith(BlockPrefix,StringComparison.Ordinal);
                    string name=shared?item.FullName.Substring(BlockPrefix.Length):item.FullName;
                    string spec;
                    Check(entries.TryGetValue(name,out spec),UserLanguage.Pick("发现清单外的项目。","Unexpected file."));
                    entries.Remove(name);
                    var parts=spec.Split('\t');
                    long length;
                    Check(long.TryParse(parts[1],out length) && length>=0 && length<=Payload.Size-bytes &&
                        (shared || item.Length==length),UserLanguage.Pick("文件大小不符。","File size mismatch."));
                    var dest=Name(app,name);
                    string origin=shared?BlockSource(name):null;
                    Check(!shared || verified.Contains(origin),UserLanguage.Pick("共享文件缺失。","Missing shared file."));
                    if(existing){
                        Check(File.Exists(dest) && (File.GetAttributes(dest)&FileAttributes.ReparsePoint)==0,UserLanguage.Pick("已有程序文件缺失或异常。已保留目录，请另选安装位置。","Some files are missing. Choose another location. Your files are unchanged."));
                        Local(Path.GetDirectoryName(dest));
                        Check(FileHash(dest)==parts[0],UserLanguage.Pick("已有程序版本不同或文件已变更。请另选安装位置，原文件已保留。","Different version or changed files. Choose another location. Your files are unchanged."));
                    }else{
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        using(var input=item.Open())
                        using(var output=new FileStream(dest,FileMode.CreateNew,FileAccess.Write,FileShare.None,81920)){
                            if(shared){
                                var path=Name(app,origin);
                                Local(Path.GetDirectoryName(path));
                                Check((File.GetAttributes(path)&FileAttributes.ReparsePoint)==0,UserLanguage.Pick("共享文件异常。","Invalid shared file."));
                                using(var source=File.OpenRead(path))Restore(input,source,output,length);
                            }else input.CopyTo(output,81920);
                        }
                        Check(new FileInfo(dest).Length==length && FileHash(dest)==parts[0],UserLanguage.Pick("安装文件校验失败。","Installation file verification failed."));
                    }
                    verified.Add(name);
                    bytes+=length;
                    int value=12+(int)(bytes*67/Payload.Size);
                    if(value>last){last=value;Progress(value,Stage);}
                }
                Check(entries.Count==0 && bytes+first.Length==Payload.Size,UserLanguage.Pick("安装文件不完整。","Incomplete installation."));
                var record=Name(app,"fold.manifest");
                if(!existing)File.WriteAllText(record,listing,new UTF8Encoding(false));
                else Check(File.Exists(record) && File.ReadAllText(record)==listing,UserLanguage.Pick("安装标记不匹配。","Installation marker mismatch."));
                Log("verified "+zip.Entries.Count+" entries "+bytes+" bytes");
            }
        }
    }
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr LoadLibraryW(string name);
    [DllImport("kernel32.dll",CharSet=CharSet.Ansi,ExactSpelling=true)] static extern IntPtr GetProcAddress(IntPtr lib,string name);
    [DllImport("kernel32.dll")] static extern bool FreeLibrary(IntPtr lib);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int GetVersion(IntPtr dir,out IntPtr p);
    static void Doctor(string app){
        Step(81,UserLanguage.Pick("检查 WebView2 与本机运行环境","Checking WebView2 and runtime"));
        IntPtr dll=LoadLibraryW(Path.Combine(app,@"WebView2\WebView2Loader.dll"));
        Check(dll!=IntPtr.Zero,UserLanguage.Pick("无法加载界面组件，请检查 Windows x64 运行环境。","Check the Windows x64 runtime."));
        try{
            var addr=GetProcAddress(dll,"GetAvailableCoreWebView2BrowserVersionString");
            Check(addr!=IntPtr.Zero,UserLanguage.Pick("WebView2 组件版本不兼容。","Incompatible WebView2 component."));
            var fn=(GetVersion)Marshal.GetDelegateForFunctionPointer(addr,typeof(GetVersion));
            IntPtr ptr;
            int code=fn(IntPtr.Zero,out ptr);
            Check(code==0 && ptr!=IntPtr.Zero,UserLanguage.Pick("请先安装 Microsoft Edge WebView2 Evergreen x64 运行时，再重试。","Install WebView2 Evergreen x64 and retry."));
            Log("WebView2 "+Marshal.PtrToStringUni(ptr));
            Marshal.FreeCoTaskMem(ptr);
        }finally{FreeLibrary(dll);}
        Step(88,UserLanguage.Pick("检查文档处理与双模型组件","Checking documents and model services"));
        var info=new ProcessStartInfo(Path.Combine(app,@"Runtime\python.exe"),"-I -B -X utf8 doctor28.py");
        info.WorkingDirectory=app;info.CreateNoWindow=true;info.UseShellExecute=false;
        info.RedirectStandardOutput=true;info.RedirectStandardError=true;
        info.StandardOutputEncoding=info.StandardErrorEncoding=Encoding.UTF8;
        info.EnvironmentVariables["PATH"]=Environment.SystemDirectory+";"+Environment.GetFolderPath(Environment.SpecialFolder.Windows);
        using(var p=Process.Start(info)){
            var stdout=p.StandardOutput.ReadToEndAsync();var stderr=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(90000)){
                p.Kill();p.WaitForExit();throw new InvalidOperationException(UserLanguage.Pick("组件自检超时。","Self-test timed out."));
            }
            Log(stdout.Result.Trim());
            if(p.ExitCode!=0)Log(stderr.Result);
            Check(p.ExitCode==0 || !stderr.Result.Contains("FOLD_ENGINE_ARCH"),UserLanguage.Pick("推理组件与这台电脑的处理器不匹配或不完整。请根据系统类型重新获取对应的 x64 或 ARM64 安装包。","The inference engine is incomplete or incompatible with this CPU. Download the x64 or ARM64 installer for your system type again."));
            Check(p.ExitCode==0,UserLanguage.Pick("运行环境自检失败。请检查系统组件，详见安装日志。","Runtime check failed. See the log."));
        }
    }
    [ComImport,Guid("000214F9-0000-0000-C000-000000000046"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ILink {
        void GetPath([Out,MarshalAs(UnmanagedType.LPWStr)]StringBuilder path,int count,IntPtr data,uint flags);
        void GetIDList(out IntPtr list);
        void SetIDList(IntPtr list);
        void GetDescription([Out,MarshalAs(UnmanagedType.LPWStr)]StringBuilder text,int count);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)]string text);
        void GetWorkingDirectory([Out,MarshalAs(UnmanagedType.LPWStr)]StringBuilder text,int count);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)]string path);
        void GetArguments([Out,MarshalAs(UnmanagedType.LPWStr)]StringBuilder text,int count);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)]string text);
        void GetHotkey(out short key);
        void SetHotkey(short key);
        void GetShowCmd(out int cmd);
        void SetShowCmd(int cmd);
        void GetIconLocation([Out,MarshalAs(UnmanagedType.LPWStr)]StringBuilder path,int count,out int index);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)]string path,int index);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)]string path,uint flags);
        void Resolve(IntPtr owner,uint flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)]string path);
    }
    static void Link(){
        string desktop=LocalLink?Root:Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        Check(Directory.Exists(desktop),UserLanguage.Pick("快捷方式目录不可用。","Shortcut folder unavailable."));
        string exe=Path.Combine(Root,@"App\Fold.exe");
        Type shell=Type.GetTypeFromCLSID(new Guid("00021401-0000-0000-C000-000000000046"),true);
        string label=UserLanguage.Pick("折页 v1.0.0-alpha.31 ","Fold v1.0.0-alpha.31 ")+Payload.Arch;
        var choices=Payload.Arch.Length>0?new[]{label+".lnk",label+" (2).lnk",label+" (3).lnk"}:
            new[]{UserLanguage.Pick("折页.lnk","Fold.lnk"),UserLanguage.Pick("折页（独立版）.lnk","Fold (Standalone).lnk"),UserLanguage.Pick("折页 v1.0.0-alpha.31","Fold v1.0.0-alpha.31")+(Payload.CpuOnly?" CPU":"")+".lnk"};
        foreach(string name in choices){
            string dest=Path.Combine(desktop,name);
            if(Directory.Exists(dest))continue;
            var link=(ILink)Activator.CreateInstance(shell);
            var persist=(System.Runtime.InteropServices.ComTypes.IPersistFile)link;
            if(File.Exists(dest)){
                if((File.GetAttributes(dest)&FileAttributes.ReparsePoint)!=0)continue;
                try{
                    persist.Load(dest,0);
                    var target=new StringBuilder(1024);var args=new StringBuilder(1024);
                    link.GetPath(target,target.Capacity,IntPtr.Zero,4);
                    link.GetArguments(args,args.Capacity);
                    if(String.Equals(target.ToString(),exe,StringComparison.OrdinalIgnoreCase) && args.Length==0){
                        Log("existing link "+name);return;
                    }
                }catch(COMException){Log("preserved existing link");}
                continue;
            }
            var tmp=Path.Combine(desktop,".fold-"+Guid.NewGuid().ToString("N")+".lnk");
            link.SetPath(exe);link.SetWorkingDirectory(Path.GetDirectoryName(exe));
            link.SetIconLocation(exe,0);link.SetDescription(UserLanguage.Pick("折页 · 本地双模型桌面助手","Fold · Local dual-model assistant"));link.SetShowCmd(1);
            persist.Save(tmp,true);File.Move(tmp,dest);Log("created link "+name);return;
        }
        throw new InvalidOperationException(UserLanguage.Pick("同名快捷方式已存在且指向其他程序。已保留，可直接打开安装目录中的 App\\Fold.exe。","Shortcut in use. Open App\\Fold.exe directly."));
    }

    static bool NewDir(string p){return !File.Exists(p) && !Directory.Exists(p);}
    static void Work(){
        Check(Environment.Is64BitOperatingSystem,UserLanguage.Pick("折页需要 64 位 Windows。","Fold requires 64-bit Windows."));
        var error=PlatformError(Payload.Arch,NativeArch());
        WrongPlatform=error.Length>0;
        Check(!WrongPlatform,error);
        var drive=new DriveInfo(Path.GetPathRoot(Root));
        Check(drive.DriveType==DriveType.Fixed || drive.DriveType==DriveType.Removable,UserLanguage.Pick("请选择本机磁盘。","Choose a local drive."));
        Check(Root.Length>drive.RootDirectory.FullName.Length && Root.Length<=108,UserLanguage.Pick("请选择较短的本地安装目录。","Choose a shorter local path."));
        Local(Root);
        var parent=Directory.GetParent(Root).FullName;
        var existing=Directory.Exists(Root);
        string app=Path.Combine(Root,"App");
        Check(!File.Exists(Root) && (!existing || File.Exists(Path.Combine(app,"fold.install"))),UserLanguage.Pick("位置已被占用，未改动原文件。请另选目录。","Location in use. Choose another folder."));
        if(existing){
            Local(app);
            Expand(app,true);
            Doctor(app);
        }else{
            Check(!VerifyOnly,UserLanguage.Pick("没有找到已安装的折页。","Installation not found."));
            long required=Payload.Size+150L*1024*1024;
            Check(drive.AvailableFreeSpace>=required,UserLanguage.Pick("安装所需剩余空间至少为 ","Free space required for setup: ")+((required+1048575)/1048576)+" MiB");
            Directory.CreateDirectory(parent);
            string slot=Path.Combine(parent,".fold-"+Guid.NewGuid().ToString("N").Substring(0,12));
            Check(NewDir(slot),UserLanguage.Pick("临时目录被占用。","Temporary path in use."));
            string scratch=Path.Combine(slot,"App");
            Directory.CreateDirectory(scratch);
            try{
                Expand(scratch,false);
                Doctor(scratch);
                foreach(string dir in new[]{"Workspace","LocalData","State"})Directory.CreateDirectory(Path.Combine(slot,"Data",dir));
                Step(94,UserLanguage.Pick("完成本地安装","Finishing installation"));
                for(int retry=0;;retry++){
                    try{Directory.Move(slot,Root);break;}
                    catch(IOException){
                        if(retry>=24 || !NewDir(Root))throw;
                        Thread.Sleep(350);
                    }
                }
            }catch{
                // Only remove the unique unpublished staging tree created by this invocation.
                if(Directory.Exists(slot) && Directory.GetParent(Path.GetFullPath(slot)).FullName==parent &&
                   Path.GetFileName(slot).StartsWith(".fold-") && (File.GetAttributes(slot)&FileAttributes.ReparsePoint)==0){
                    try{Directory.Delete(slot,true);}catch{Log("Staging directory retained");}
                }
                throw;
            }
        }
        if(!VerifyOnly){
            Step(98,UserLanguage.Pick("检查快捷方式","Checking shortcuts"));
            Link();
            if(!NoLaunch){
                if(Secondary)Check(Screen.AllScreens.Any(s=>!s.Primary),UserLanguage.Pick("副屏不可用，已取消启动。","Secondary screen missing. Launch canceled."));
                Process.Start(new ProcessStartInfo(Path.Combine(app,"Fold.exe")){UseShellExecute=false,WorkingDirectory=app});
            }
        }
        Step(100,VerifyOnly?UserLanguage.Pick("安装校验通过","Installation verified"):UserLanguage.Pick("折页已安装","Fold installed"));
        Result=0;
    }
    internal static void Run(){
        try{
            bool owned;
            using(var gate=new Mutex(true,@"Local\FoldSetup28",out owned)){
                Check(owned,UserLanguage.Pick("另一个安装程序正在运行。","Another installer is running."));
                if(Recover){
                    if(!NewDir(Root))Root=NextFolder();
                    Recover=false;
                    Log("New folder "+Root);
                }
                Work();
            }
        }catch(Exception e){
            Log(e.ToString());
            Stage=e is InvalidOperationException?e.Message:UserLanguage.Pick("安装未完成，请检查文件权限、位置和可用空间。","Check permissions, path and free space.");
            Result=1;
        }
    }
    [STAThread] static int Main(string[] args){
        try{
            for(int i=0;i<args.Length;i++){
                if(args[i]=="--target" && i+1<args.Length){
                    string path=args[++i];
                    if(!System.Text.RegularExpressions.Regex.IsMatch(path,@"^[a-zA-Z]:[\\/]"))return 2;
                    Root=Path.GetFullPath(path).TrimEnd('\\');
                }else if(args[i]=="--no-launch")NoLaunch=true;
                else if(args[i]=="--local-link")LocalLink=true;
                else if(args[i]=="--quiet")Silent=true;
                else if(args[i]=="--verify")VerifyOnly=true;
                else if(args[i]=="--recover")Recover=true;
                else if(args[i]=="--secondary")Secondary=true;
                else return 2;
            }
            if(Recover && VerifyOnly)return 2;
            if(Secondary && !Screen.AllScreens.Any(s=>!s.Primary))return 3;
            if(Silent)Run();
            else{
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new SetupWindow());
            }
            return Result;
        }catch(Exception e){Log(e.ToString());return 1;}
    }
}
internal sealed class SetupWindow:Form {
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hwnd);
    protected override bool ShowWithoutActivation {get{return true;}}
    protected override CreateParams CreateParams {
        get{var p=base.CreateParams;p.ExStyle|=0x08000000;return p;}
    }
    readonly Label status=new Label();
    readonly Label hint=new Label();
    readonly Button finish=new Button();
    readonly Button retry=new Button(),alternate=new Button();
    readonly Panel fill=new Panel();
    readonly Panel bar=new Panel();
    bool done;
    public SetupWindow(){
        Text=UserLanguage.Pick("折页 v1.0.0-alpha.31 · 安装","Fold v1.0.0-alpha.31 · Setup")+(Payload.Arch.Length>0?" · "+Payload.Arch:"");
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor=Color.White;ForeColor=Color.FromArgb(30,30,30);
        FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;MinimizeBox=false;ControlBox=false;
        AutoScaleMode=AutoScaleMode.None;StartPosition=FormStartPosition.Manual;
        var screen=Screen.AllScreens.Where(s=>!s.Primary).OrderByDescending(s=>s.WorkingArea.Width*s.WorkingArea.Height).FirstOrDefault()??Screen.PrimaryScreen;
        Rectangle r=screen.WorkingArea;
        Bounds=new Rectangle(r.X+50,r.Y+50,460,264);
        var h=Handle;
        double scale;
        scale=Math.Min(GetDpiForWindow(h)/96.0,Math.Min((r.Width-100)/490.0,(r.Height-120)/305.0));
        Func<int,int> px=i=>(int)(i*scale);
        ClientSize=new Size(px(484),px(290));
        Location=new Point(r.X+(r.Width-Width)/2,r.Y+(r.Height-Height)/2);
        if(Install.Secondary && (screen.Primary || !r.Contains(Bounds)))throw new InvalidOperationException("Secondary display unavailable");
        Install.Log("hidden "+screen.DeviceName+" "+Bounds);
        PictureBox icon=new PictureBox{Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom,Bounds=new Rectangle(px(29),px(28),px(39),px(39))};
        Controls.Add(icon);
        Label brand=new Label{Text=UserLanguage.Pick("折页","Fold"),Font=new Font("Microsoft YaHei UI",px(22),FontStyle.Bold,GraphicsUnit.Pixel),Bounds=new Rectangle(px(79),px(28),px(250),px(38)),TextAlign=ContentAlignment.MiddleLeft};
        Controls.Add(brand);
        brand.Text+=Payload.Arch.Length>0?" · "+Payload.Arch:
            Payload.CpuOnly?UserLanguage.Pick(" · CPU 轻量版"," · CPU edition"):UserLanguage.Pick(" · 通用版"," · Universal");
        status.Text=UserLanguage.Pick("准备安装","Preparing setup");status.Font=new Font("Microsoft YaHei UI",px(16),FontStyle.Bold,GraphicsUnit.Pixel);
        status.SetBounds(px(30),px(92),px(424),px(56));Controls.Add(status);
        bar.BackColor=Color.FromArgb(231,231,231);bar.SetBounds(px(32),px(151),px(420),px(4));Controls.Add(bar);
        fill.BackColor=Color.Black;fill.SetBounds(0,0,px(4),bar.Height);bar.Controls.Add(fill);
        hint.Text=UserLanguage.Pick("仅为当前用户安装。模型权重和个人数据由你管理。\n","For this user only. You control models and data.\n")+Install.Root;
        hint.Font=new Font("Microsoft YaHei UI",px(13),FontStyle.Regular,GraphicsUnit.Pixel);
        hint.ForeColor=Color.FromArgb(95,95,95);hint.AutoEllipsis=true;hint.SetBounds(px(30),px(177),px(426),px(63));Controls.Add(hint);
        finish.SetBounds(px(368),px(243),px(85),px(32));finish.Text=UserLanguage.Pick("关闭","Close");finish.Visible=false;finish.Click+=(s,e)=>Close();Controls.Add(finish);
        FormClosing+=(s,e)=>{if(!done)e.Cancel=true;};
        retry.SetBounds(px(30),px(243),px(100),px(32));retry.Text=UserLanguage.Pick("重试","Retry");
        alternate.SetBounds(px(136),px(243),px(218),px(32));alternate.Text=UserLanguage.Pick("改装到新目录","Install in new folder");
        Controls.Add(retry);Controls.Add(alternate);retry.Visible=alternate.Visible=false;
        retry.Click+=(s,e)=>Start(false);
        alternate.Click+=(s,e)=>Start(true);
        Shown+=(s,e)=>{
            Install.Log("visible "+Screen.FromHandle(Handle).DeviceName+" "+Bounds);
            Install.Progress=(n,t)=>BeginInvoke((Action)(()=>{fill.Width=bar.Width*n/100;status.Text=t;}));
            Start(Install.Recover);
        };
    }
    async void Start(bool alternateFolder){
            done=false;retry.Visible=alternate.Visible=finish.Visible=false;
            Install.Recover=alternateFolder;
            Install.Result=1;fill.Width=0;
            status.Text=UserLanguage.Pick("准备安装","Preparing setup");
            if(alternateFolder)hint.Text=UserLanguage.Pick("保留旧目录，在相邻的新目录安装。","Keep old files and use a new folder alongside them.");
            await Task.Run((Action)Install.Run);
            done=true;
            if(Install.Result==0){await Task.Delay(450);Close();}
            else{
                status.Text=Install.Stage;
                hint.Text=UserLanguage.Pick("安装日志　","Setup log  ")+Install.LogPath;
                finish.Visible=true;
                retry.Visible=!Install.WrongPlatform;
                alternate.Visible=!Install.WrongPlatform && !Install.VerifyOnly && (Directory.Exists(Install.Root)||File.Exists(Install.Root));
            }
    }
}
