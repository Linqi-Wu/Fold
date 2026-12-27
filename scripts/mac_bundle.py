"""Assemble Universal 2 staging files and an offline developer signing kit."""
import argparse
from hashlib import sha256
from pathlib import Path,PurePosixPath
import plistlib
import re
import stat
import struct
import tempfile
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'src'/'fold'
MAC=ROOT/'macos'
LOCK=dict(line.split() for line in (MAC/'artifacts.lock').read_text('utf8').splitlines())
SOURCES="""deployment.py model_api.py model_config.py modelhub30.py pair_core.py portable_agent.py
mac_adapter.py mac_session.py mac_window.py mac.html mac.js mac.css Fold.svg""".split()
ARCH=[('intel','x86_64',0x1000007,0xa0f00),('arm','arm64',0x100000c,0xb0000)]


def check(ok,reason):
    if not ok:raise ValueError(reason)


def pinned(path):
    check(sha256(path.read_bytes()).hexdigest()==LOCK[path.name],'Unexpected input '+path.name)
    return path


def mach(data):
    check(data[:4]==b'\xcf\xfa\xed\xfe','Not little-endian Mach-O 64')
    cpu,sub,kind,ncmd=struct.unpack_from('<IIII',data,4)
    pos=32
    minimum=None
    signed=False
    for i in range(ncmd):
        cmd,size=struct.unpack_from('<II',data,pos)
        check(size>=8 and pos+size<=len(data),'Load command bounds')
        if cmd==0x32:
            check(struct.unpack_from('<I',data,pos+8)[0]==1,'Wrong Apple platform')
            minimum=struct.unpack_from('<I',data,pos+12)[0]
        if cmd==0x24:minimum=struct.unpack_from('<I',data,pos+8)[0]
        if cmd==0x1d:signed=True
        pos+=size
    return cpu,sub,kind,minimum,signed


def universal(cache,name):
    data=bytearray(16384)
    struct.pack_into('>II',data,0,0xcafebabe,2)
    for i,(folder,arch,cpu,version) in enumerate(ARCH):
        thin=(cache/folder/name).read_bytes()
        actual,sub,kind,minimum,signed=mach(thin)
        check(actual==cpu and kind==2 and 0<minimum<=version,'Wrong target '+name)
        check(not i or signed,'Apple silicon slice needs an ad-hoc signature')
        data.extend(b'\0'*(-len(data)%16384))
        struct.pack_into('>5I',data,8+i*20,cpu,sub,len(data),len(thin),14)
        data.extend(thin)
    return bytes(data)


def put(base,name,data,mode=0o644):
    path=PurePosixPath(name)
    check(not path.is_absolute() and '..' not in path.parts and not any(i in name for i in '\\:\0'),'Invalid archive path')
    dest=base/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write(data)
    dest.chmod(mode)


def check_private_paths(out):
    home=Path.home()
    private={str(home),home.as_posix()}
    patterns=[text.encode(enc).lower() for text in private if len(text)>5
              for enc in ('utf8','utf-16le')]
    for path in out.rglob('*'):
        check(not path.is_symlink(),'Linked file in staging')
        if not path.is_file():continue
        blob=path.read_bytes().lower()
        check(not any(mark in blob for mark in patterns),'Private build path in '+path.name)
        if path.parent.name=='MacOS':
            check(not re.search(rb'(?:[a-z]:[/\\]users[/\\]|/users/|/home/)[a-z0-9_.-]+[/\\]',blob),
                  'Personal path in executable '+path.name)


def assemble(cache,out):
    check(not out.exists() and not out.is_relative_to(ROOT),'Choose a new directory outside the repository')
    dest=out/'Fold.app'/'Contents'
    resources=dest/'Resources'
    for name in ('Fold','llama-server'):
        put(dest,'MacOS/'+name,universal(cache,name),0o755)
    info=dict(CFBundleName='Fold',CFBundleDisplayName='Fold',CFBundleExecutable='Fold',CFBundleIconFile='Fold.icns',
              CFBundleInfoDictionaryVersion='6.0',CFBundleShortVersionString='0.37.0',CFBundleVersion='37',
              CFBundlePackageType='APPL',CFBundleIdentifier='org.fold.desktop.preview',
              CFBundleDevelopmentRegion='en',CFBundleLocalizations=['en','zh-Hans'],
              LSMinimumSystemVersion='10.15',LSMinimumSystemVersionByArchitecture={'x86_64':'10.15','arm64':'11.0'},
              NSHighResolutionCapable=True,NSSupportsAutomaticGraphicsSwitching=True)
    put(dest,'Info.plist',plistlib.dumps(info))
    put(resources,'zh-Hans.lproj/InfoPlist.strings','"CFBundleDisplayName" = "折页";\n'.encode('utf-16'))
    icon=(cache/'Fold.icns').read_bytes()
    check(icon[:4]==b'icns' and int.from_bytes(icon[4:8],'big')==len(icon),'Invalid icon')
    put(resources,'Fold.icns',icon)
    for f in SOURCES:
        content=(APP/f).read_bytes()
        if f.endswith('.py'):compile(content,f,'exec')
        put(resources,f,content)
    for f in ('LICENSE','THIRD_PARTY_NOTICES.md','docs/MACOS.md'):
        put(resources,'Notices/'+Path(f).name,(ROOT/f).read_bytes())
    for _,arch,cpu,version in ARCH:
        archive='aarch64' if arch=='arm64' else arch
        with tarfile.open(pinned(cache/(archive+'.tar.gz'))) as tar:
            for member in tar:
                if not member.isfile():continue
                n=member.name.removeprefix('python/')
                if n!='lib/libpython3.12.dylib' and not n.startswith('lib/python3.12/'):continue
                if any(p in PurePosixPath(n).parts for p in ('site-packages','ensurepip','idlelib','tkinter','__pycache__','turtledemo')):continue
                if '/_tkinter.' in n or n.endswith(('.a','.pyc')):continue
                data=tar.extractfile(member).read()
                if n.endswith(('.so','.dylib')):
                    a,_,_,v,sig=mach(data)
                    check(a==cpu and 0<v<=version and (arch!='arm64' or sig),'Wrong runtime '+n)
                put(resources/arch,n,data)
        for n in ['lib/libpython3.12.dylib','lib/python3.12/encodings/__init__.py','lib/python3.12/LICENSE.txt']:
            check((resources/arch/n).is_file(),n)
    for name in LOCK:
        if not name.endswith('.whl'):continue
        with zipfile.ZipFile(pinned(cache/'wheels'/name)) as wheel:
            for row in wheel.infolist():
                if row.is_dir():continue
                check(not stat.S_ISLNK(row.external_attr>>16),'Unexpected wheel link')
                data=wheel.read(row)
                if row.filename.endswith('.so'):
                    check(data[:4]==b'\xca\xfe\xba\xbe' and struct.unpack_from('>I',data,4)[0]==2,'Thin PyObjC')
                    for i in range(2):
                        a,sub,off,size,align=struct.unpack_from('>5I',data,8+i*20)
                        code,_,_,minimum,sig=mach(data[off:off+size])
                        check(a==code and any(code==cpu and minimum<=v for _,_,cpu,v in ARCH),'Bridge target')
                        check(a!=0x100000c or sig,'Unsigned ARM bridge')
                put(resources/'bridge',row.filename,data)
    with tarfile.open(pinned(cache/'llama.tar.gz')) as tar:
        for member in tar:
            if not member.isfile():continue
            n=member.name.split('/',1)[1]
            if n=='LICENSE' or n.startswith('licenses/') or (n.startswith('vendor/') and 'LICENSE' in Path(n).name):
                put(resources/'Notices'/'llama.cpp',n,tar.extractfile(member).read())
    put(out,'Read me - 安装前请读.txt',(ROOT/'docs/MACOS.md').read_bytes())
    check_private_paths(out)
    print('Assembled',sum(p.is_file() for p in out.rglob('*')),'files')


def private_preview(out,directory):
    """Separate internal test image input. It can never be submitted as a signed build."""
    import shutil
    from mac_release import inventory
    inventory(out/'Fold.app')
    check(not directory.exists() and not directory.is_relative_to(ROOT) and not directory.is_relative_to(out),
          'Choose an empty private preview directory outside the source and staging trees')
    directory.mkdir(parents=True)
    app=directory/'Fold 37 Preview.app'
    shutil.copytree(out/'Fold.app',app)
    info=app/'Contents/Info.plist'
    meta=plistlib.loads(info.read_bytes())
    meta.update(CFBundleDisplayName='Fold 37 Preview',CFBundleName='Fold 37 Preview',
                CFBundleIdentifier='org.fold.desktop.internal37')
    info.write_bytes(plistlib.dumps(meta))
    (app/'Contents/Resources/zh-Hans.lproj/InfoPlist.strings').write_bytes(
        '"CFBundleDisplayName" = "折页 37 内测";\n'.encode('utf-16'))
    # The Windows cross-writer maps only this root marker to an HFS+ Applications symlink.
    (directory/'Applications').write_bytes(b'/Applications')
    notice=('未公证内测版。请先退出旧版，将“折页 37 内测”拖入 Applications。若系统阻止打开，请停止并反馈。\n'
            'Private preview without Developer ID or notarization. Quit Fold first. Drag the app into Applications. '
            'If macOS blocks launch, stop and report the warning.\n\n')
    (directory/'Read me - 安装前请读.txt').write_bytes(notice.encode()+(ROOT/'docs/MACOS.md').read_bytes())
    check_private_paths(directory)


def signing_kit(out,directory):
    from mac_release import inventory,unpack,PAYLOAD,digest
    app=out/'Fold.app'
    check(not directory.exists() and not directory.is_relative_to(ROOT) and not directory.is_relative_to(out),
          'Choose a fresh directory outside source and staging for the kit')
    items=inventory(app)
    directory.mkdir(parents=True)
    def write(z,name,data,exe=False):
        item=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
        item.create_system=3
        item.external_attr=(0o100755 if exe else 0o100644)<<16
        z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        tmp=Path(tmp)
        payload=tmp/PAYLOAD
        with zipfile.ZipFile(payload,'x') as z:
            for p in sorted(app.rglob('*')):
                if p.is_file():write(z,p.relative_to(out).as_posix(),p.read_bytes(),p.parent.name=='MacOS')
        checksum=payload.with_suffix('.sha256')
        checksum.write_text(digest(payload)+'  '+PAYLOAD+'\n',encoding='ascii')
        recovered=unpack(payload,tmp/'check')
        check(len(inventory(recovered))==len(items),'Kit inventory failed')
        output=directory/'Fold-37-Developer-Kit.zip'
        with zipfile.ZipFile(output,'x') as z:
            for f in [ROOT/'scripts/mac_release.py',ROOT/'docs/MAC_BUILD.md',payload,checksum]:
                write(z,'Fold-37-Developer-Kit/'+f.name,f.read_bytes())
        with zipfile.ZipFile(output) as z:check(z.testzip() is None,'Kit archive error')
        output.with_suffix('.sha256').write_text(digest(output)+'  '+output.name+'\n',encoding='ascii')
        print('Unreleased signing kit',len(items)+1,'code objects',digest(output))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--kit',type=Path,help='Build a private kit. No distribution DMG or submission.')
    parser.add_argument('--private-preview-stage',type=Path,help='Separate, explicitly unsigned internal test staging')
    args=parser.parse_args()
    out=args.out.resolve()
    assemble(args.cache.resolve(),out)
    if args.kit:signing_kit(out,args.kit.resolve())
    if args.private_preview_stage:private_preview(out,args.private_preview_stage.resolve())


if __name__=='__main__':main()
