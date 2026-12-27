"""System-specific probes and explicit handoff to Finder or TextEdit."""
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

import modelhub30 as hub
from pair_core import GIB
from model_config import require


def free_memory(stats):
    size=re.search(r'page size of (\d+) bytes',stats)
    if not size:return 0
    pages=dict(re.findall(r'^Pages (free|inactive):\s+(\d+)',stats,re.M))
    return round(sum(int(x) for x in pages.values())*int(size[1])/GIB,2)


def supported(arch,version,avx2):
    if arch=='x86_64':return version>=(10,15) and avx2
    return arch=='arm64' and version>=(11,0)


def read(*argv):
    return subprocess.check_output(argv,timeout=6,encoding='utf8',
        env={'LC_ALL':'C','PATH':'/usr/bin:/bin:/usr/sbin:/sbin'}).strip()


def available():
    return free_memory(read('/usr/bin/vm_stat'))


def install_state(path):
    parts=Path(path).parts
    if 'AppTranslocation' in parts or parts[:2]==('/','Volumes'):return 'image'
    if 'Applications' in parts:return 'copied'
    return 'other'


def engine_path():
    return Path(__file__).resolve().parent.parent/'MacOS'/'llama-server'


def hardware():
    require(sys.platform=='darwin','platform')
    def sysctl(item):return read('/usr/sbin/sysctl','-n',item)
    arch=platform.machine()
    version=tuple(int(v) for v in platform.mac_ver()[0].split('.')[:2])
    flags=sysctl('machdep.cpu.leaf7_features').upper().split() if arch=='x86_64' else []
    compatible=supported(arch,version,'AVX2' in flags)
    engine=engine_path()
    if compatible and engine.is_file() and os.access(engine,os.X_OK):
        try:
            compatible=subprocess.run([engine,'--version'],timeout=10,stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        except (OSError,subprocess.TimeoutExpired):compatible=False
    else:compatible=False
    return dict(arch=arch,version='.'.join(map(str,version)),total=round(int(sysctl('hw.memsize'))/GIB,2),
                free=available(),cores=int(sysctl('hw.physicalcpu')),
                location=install_state(engine),backend='cpu' if compatible else 'missing')


def root_folder():
    return Path.home()/'Library'/'Application Support'/'Fold'


def verified_file(root,path,original):
    require(path is not None and path.parent==root/'Notes' and path.suffix=='.txt','scope')
    require(hub.size_of(path)==len(original) and path.read_bytes()==original,'changed')
    return path


def handoff(root,path,original,app):
    path=verified_file(root,path,original)
    require(app in ('finder','edit'),'app')
    if app=='finder':
        subprocess.run(['/usr/bin/open','-R',str(path)],check=True,
                       stdin=subprocess.DEVNULL,timeout=12)
    else:
        subprocess.run(['/usr/bin/open','-g','-b','com.apple.TextEdit',str(path)],check=True,
                       stdin=subprocess.DEVNULL,timeout=12)


def trusted():
    from ApplicationServices import AXIsProcessTrusted
    return bool(AXIsProcessTrusted())


def textedit_matches(root,path,original):
    """Read only the AX document URL, then the value of our own TextEdit document."""
    from AppKit import NSRunningApplication,NSURL
    import ApplicationServices as ax
    path=verified_file(root,path,original)
    require(trusted(),'ax')
    def get(element,key):
        code,value=ax.AXUIElementCopyAttributeValue(element,key,None)
        if code==0:return value
    def matches(node,remaining,depth=0):
        if depth>8 or remaining[0]<=0:return False
        remaining[0]-=1
        if get(node,'AXRole')=='AXTextArea':
            value=get(node,'AXValue')
            return value is not None and str(value).encode('utf8')==original
        return any(matches(c,remaining,depth+1) for c in list(get(node,'AXChildren') or [])[:24])
    for app in NSRunningApplication.runningApplicationsWithBundleIdentifier_('com.apple.TextEdit'):
        ui=ax.AXUIElementCreateApplication(app.processIdentifier())
        ax.AXUIElementSetMessagingTimeout(ui,1.0)
        for win in list(get(ui,'AXWindows') or [])[:32]:
            doc=get(win,'AXDocument')
            if not doc:continue
            url=NSURL.URLWithString_(str(doc))
            if url and url.isFileURL() and str(url.path())==str(path):
                return matches(win,[64])
    return False
