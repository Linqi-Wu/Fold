"""Exercise Windows' IExplorerBrowser in a nonactivating, input-disabled test host."""
import time
import pythoncom as com
import win32gui as gui,win32con as wc
from win32com.shell import shell,shellcon as sc
import secondary_screen as screens

def pump(t=.05):
    end=time.monotonic()+t
    while time.monotonic()<end:
        com.PumpWaitingMessages()
        time.sleep(.01)

def select_in_view(root,wanted):
    """Navigate once to a test folder. Never open, rename or execute a file."""
    with screens.pixels():
        monitor=screens.target()
        bounds=screens.box(monitor,1320,680)
        host=gui.CreateWindowEx(wc.WS_EX_NOACTIVATE|wc.WS_EX_TOOLWINDOW,'STATIC',
            'Windows 文件夹视图  ·  仅核验选中项',wc.WS_DISABLED|wc.WS_CAPTION|wc.WS_CLIPCHILDREN,
            *bounds,0,0,0,None)
        try:
            before=screens.position_hidden(host,*bounds[2:])
            browser=com.CoCreateInstance(sc.CLSID_ExplorerBrowser,None,com.CLSCTX_INPROC_SERVER,shell.IID_IExplorerBrowser)
            browser.SetOptions(sc.EBO_NAVIGATEONCE|sc.EBO_NOTRAVELLOG)
            browser.Initialize(host,gui.GetClientRect(host),(sc.FVM_DETAILS,sc.FWF_SINGLESEL|sc.FWF_SHOWSELALWAYS|sc.FWF_NOWEBVIEW))
            try:
                pidl=shell.SHGetDesktopFolder().ParseDisplayName(0,None,str(root))[1]
                browser.BrowseToIDList(pidl,sc.SBSP_ABSOLUTE)
                screens.verify(host)
                gui.ShowWindow(host,wc.SW_SHOWNOACTIVATE)
                visible=screens.verify(host)
                for _ in range(90):
                    pump()
                    try:
                        v=browser.GetCurrentView(shell.IID_IFolderView)
                        if v.ItemCount(sc.SVGIO_ALLVIEW)==len(list(root.iterdir())):break
                    except com.com_error:pass
                else:raise ValueError('文件夹视图未加载')
                def path(item):
                    return shell.SHGetPathFromIDListW(pidl+([item] if isinstance(item,bytes) else item))
                from pathlib import Path
                paths=[Path(path(v.Item(i))) for i in range(v.ItemCount(sc.SVGIO_ALLVIEW))]
                if not all(p.parent==root for p in paths) or paths.count(root/wanted)!=1:
                    raise ValueError('文件夹视图变化或目标不唯一')
                screens.verify(host)
                v.SelectItem(paths.index(root/wanted),sc.SVSI_SELECT|sc.SVSI_NOTAKEFOCUS|sc.SVSI_DESELECTOTHERS|sc.SVSI_ENSUREVISIBLE|sc.SVSI_SELECTIONMARK)
                pump(.32)
                sv=browser.GetCurrentView(shell.IID_IShellView)
                selected=sv.GetItemObject(sc.SVGIO_SELECTION,com.IID_IDataObject)
                import win32clipboard
                cida=selected.GetData((win32clipboard.RegisterClipboardFormat('Shell IDList Array'),None,1,-1,1))
                parent,children=shell.StringAsCIDA(cida.data)
                names=[Path(shell.SHGetPathFromIDListW(parent+child)).name for child in children]
                return dict(selected=names,items=sorted(p.name for p in paths),
                            positions=[before,visible,screens.verify(host)])
            finally:browser.Destroy()
        finally:
            gui.DestroyWindow(host)
