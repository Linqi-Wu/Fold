"""Check the private runtime without downloading, loading weights, or touching user files."""
import sys,os,json,subprocess
from pathlib import Path

def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def verify():
    import deployment as layout
    home=layout.HOME
    require(layout.STANDALONE and Path(sys.executable).resolve()==home/'Runtime'/'python.exe','Python 路径错误')
    require(sys.flags.isolated and all(Path(p).resolve().is_relative_to(home) for p in sys.path),'检测到外部 Python 路径')
    require(layout.STATE==home.parent/'Data'/'State','状态目录不匹配')
    machine=layout.native_machine()
    full,cpu=layout.engine_dirs(home,machine)
    layout.check_engine(full,machine)
    # Exercise CPU even if CUDA was selected on the machine building this installer.
    for engine in sorted({layout.cpu_engine(home),layout.ENGINE}):
        result=subprocess.run([engine/'llama-server.exe','--version'],cwd=engine,capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,timeout=20)
        require(result.returncode==0,'FOLD_ENGINE_ARCH: engine self-test failed '+engine.name)
    import win32gui,win32api
    import PIL,psutil,sqlite3,ssl,pythoncom,pywintypes,win32ui,win32crypt,win32com.client
    import mcp,jsonschema,pypdf,docx,fpdf,openpyxl,playwright.sync_api
    import agent,center_core,scheduler,real_bench,practice23,mcp_hub,mission24,studio19,teaching20,saveview
    import server,model_config,discovery29,modelhub30,language31,first_run32,compat33,acceptance34,amount34
    import autopair35,win_pair38,portable_agent,precise39,task39,workspace40,calculations40,evidence40,scope41,operations41,reason41,quality42,semantic43,proof43,constraints44,preflight44,watch45,capture45,scene46,readframe46,panels47,conversations47
    import pair_core,memory48,general49,delivery50,tables50,bounds50,transfer51,routing52,ledger52,scope53,sheet53,program53,intent55,tools55,loop55,agreement,agreement_parts,understand31,permissions32,language33,assist,project56,attachments57,lookup58,followup59,record60,request61,binding61,field62,named63,comparison64,comparison65,report66,save67,replay67,literal68,output68,inline68,supply69,pending69,allow70,local70,filename71,receipt72,verify72,report_receipt73,report74,report_retry75,reuse76,table77,naming78,named_report78,compare79,diff80,missing82,listing83,files84,local84,agents90,agents91,permissions92,layers93,sharing94,collab95,project96,bundle98,context99,git99,checks96
    import document_records, text_policy, conditional_policy
    modelhub30.validate(pair_core.COMPACT_VISION)
    for plan in autopair35.CATALOG:modelhub30.validate(plan)
    require(server.RUN==layout.STATE and agent.WORK==layout.DATA/'Workspace','数据目录错误')
    for p in (PIL,psutil,mcp,win32com.client,openpyxl,agent,model_config,document_records,text_policy,
              language33,conditional_policy):
        require(Path(p.__file__).resolve().is_relative_to(home),'模块不属于安装目录')
    for name in ['WebView2/Microsoft.Web.WebView2.Core.dll','WebView2/Microsoft.Web.WebView2.WinForms.dll',
                 'WebView2/WebView2Loader.dll','Fold.exe','Engine/llama-server.exe','center.html','center.py','models27.js','agents91.js','permissions92.js','layers93.js','sharing94.js','collab95.js','project96.js']:
        require((home/name).is_file(),'安装不完整 '+name)
    import io
    stream=io.BytesIO()
    book=openpyxl.Workbook()
    book.active.append(['折页',28]);book.save(stream);book.close()
    stream.seek(0)
    check=openpyxl.load_workbook(stream,read_only=True)
    require(list(check.active.values)==[('折页',28)],'表格自检失败')
    check.close()
    if '--build' in sys.argv or '--full' in sys.argv:
        import tkinter
        require(tkinter.Tcl().eval('expr 14+14')=='28','Tcl 运行环境加载失败')
        from mcp_link import invoke
        for key in ['lines','numbers']:
            meta=invoke((home/'MCPPlugins'/key/'server.py').read_bytes())
            require(bool(meta['tools']),'缺少示例工具')
    return dict(version='v1.0.0-alpha.37',native=hex(machine),engine=layout.ENGINE.name,python=sys.version.split()[0],isolated=True,spreadsheet=True,packages=len((home/'runtime.lock').read_text().splitlines()),full='--build' in sys.argv or '--full' in sys.argv)
if __name__=='__main__':print(json.dumps(verify(),ensure_ascii=False))
