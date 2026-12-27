"""Release-only Mac workflow. The default action is local inspection with no upload."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zipfile

VERSION='37'
BUNDLE='org.fold.desktop.preview'
APP='Fold.app'
TOOLS={'security':'/usr/bin/security','codesign':'/usr/bin/codesign','xcrun':'/usr/bin/xcrun',
       'spctl':'/usr/sbin/spctl','hdiutil':'/usr/bin/hdiutil'}
ARCH={0x1000007:0x0a0f00,0x100000c:0x0b0000}
MACH={b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe'}
DISK='Fold-Mac-37-Universal.dmg'
PAYLOAD='Fold-37.payload.zip'
ID_PATTERN=r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'


def require(value,message):
    if not value:raise ValueError(message)


def digest(path):
    with path.open('rb') as f:
        sha=sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''):sha.update(chunk)
        return sha.hexdigest()


def architectures(data,kind):
    """Validate executable type, CPU, platform, deployment targets, SDK and slice bounds."""
    slices=[]
    if data[:4]==b'\xca\xfe\xba\xbe':
        require(len(data)>=48 and struct.unpack_from('>I',data,4)[0]==2,'Expected Universal 2')
        ranges=[]
        for i in range(2):
            cpu,_,off,size,align=struct.unpack_from('>5I',data,8+i*20)
            require(0<=align<=24 and off>=48 and off%(1<<align)==0 and size>=32
                    and off+size<=len(data),'Invalid Mach-O slice')
            require(all(end<=off or begin>=off+size for begin,end in ranges),'Overlapping slices')
            ranges.append((off,off+size))
            slices.append((cpu,data[off:off+size]))
    else:slices=[(None,data)]
    seen=set()
    for claimed,blob in slices:
        require(len(blob)>=32 and blob[:4]==b'\xcf\xfa\xed\xfe','Missing Mach-O header')
        cpu,_,typ,count,length=struct.unpack_from('<5I',blob,4)
        require(cpu in ARCH and cpu not in seen and claimed in (None,cpu) and typ==kind,'Wrong CPU or Mach-O type')
        seen.add(cpu)
        pos=32
        minimum=sdk=None
        require(0<count<=512 and length<=len(blob)-32,'Invalid load command section')
        for _ in range(count):
            require(pos+8<=32+length,'Missing load command')
            cmd,n=struct.unpack_from('<II',blob,pos)
            require(n>=8 and pos+n<=32+length,'Bad Mach-O command size')
            if cmd in (0x32,0x24):
                require(minimum is None and n>=(24 if cmd==0x32 else 16),'Bad platform command')
                if cmd==0x32:require(struct.unpack_from('<I',blob,pos+8)[0]==1,'Expected macOS')
                minimum,sdk=struct.unpack_from('<II',blob,pos+(12 if cmd==0x32 else 8))
            pos+=n
        require(pos==32+length and minimum and minimum<=ARCH[cpu] and sdk>=0xa0900,'Incompatible SDK or OS target')
    return seen


def inventory(app):
    require(app.is_dir() and app.name==APP and not app.is_symlink(),'Expected Fold.app')
    plist=plistlib.loads((app/'Contents/Info.plist').read_bytes())
    require(plist.get('CFBundleIdentifier')==BUNDLE and plist.get('CFBundleVersion')==VERSION and
            plist.get('CFBundleExecutable')=='Fold' and plist.get('LSMinimumSystemVersionByArchitecture')==
            {'x86_64':'10.15','arm64':'11.0'},'Wrong app or version')
    nested=[]
    executables=set()
    for p in sorted(app.rglob('*')):
        require(not p.is_symlink(),'Unexpected symlink')
        if p.is_dir():continue
        require(p.is_file() and p.stat().st_nlink==1,'Unexpected filesystem entry')
        rel=p.relative_to(app).as_posix()
        with p.open('rb') as f:magic=f.read(4)
        if rel in ('Contents/MacOS/Fold','Contents/MacOS/llama-server'):
            kind=2
            executables.add(p.name)
        elif p.suffix in ('.so','.dylib'):kind=8 if p.suffix=='.so' else 6
        else:
            require(magic not in MACH and not rel.startswith('Contents/MacOS/') and
                    p.suffix.lower() not in ('.exe','.pyd','.dll','.gguf','.key','.p8','.p12','.log'),
                    'Unexpected code or private file '+p.name)
            continue
        expected=set(ARCH)
        if rel.startswith('Contents/Resources/x86_64/'):expected={0x1000007}
        if rel.startswith('Contents/Resources/arm64/'):expected={0x100000c}
        require(architectures(p.read_bytes(),kind)==expected,'Incompatible architecture '+p.name)
        if rel!='Contents/MacOS/Fold':nested.append(p)
    require(executables=={'Fold','llama-server'},'Missing executable')
    for arch in ('arm64','x86_64'):
        require(app/('Contents/Resources/'+arch+'/lib/libpython3.12.dylib') in nested,'Missing Python')
    require(len(nested)==152,'Native library count changed. Review the locked runtime.')
    return sorted(nested,key=lambda p:(p.name=='llama-server',-len(p.parts),str(p)))


def unpack(payload,stage):
    expected=payload.with_suffix('.sha256').read_text('ascii').split()
    require(expected==[digest(payload),PAYLOAD],'Signing payload checksum mismatch')
    require(not stage.exists(),'Choose a fresh staging folder')
    stage.mkdir(parents=True)
    names=set()
    with zipfile.ZipFile(payload) as z:
        require(len(z.infolist())<=3000 and sum(x.file_size for x in z.infolist())<=250*1024**2,'Unexpected size')
        for item in z.infolist():
            name=item.filename
            key=unicodedata.normalize('NFD',name).casefold()
            parts=PurePosixPath(name)
            require(parts.as_posix()==name and name.startswith(APP+'/Contents/') and '..' not in parts.parts and
                    not any(ch in name for ch in '\\:\0\n\r') and key not in names,'Unsafe payload path')
            names.add(key)
            mode=item.external_attr>>16
            executable=name in (APP+'/Contents/MacOS/Fold',APP+'/Contents/MacOS/llama-server')
            require(mode==(0o100755 if executable else 0o100644),'Unexpected file mode')
            dest=stage/parts
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:f.write(z.read(item))
            dest.chmod(stat.S_IMODE(mode))
    return stage/APP


def identities(output,team,requested):
    require(re.fullmatch('[A-Z0-9]{10}',team),'Enter your 10-character Team ID')
    pattern=r'^\s*\d+\)\s+([A-Fa-f0-9]{40})\s+"Developer ID Application: [^"\n]+ \('+team+r'\)"\s*$'
    valid=[s.upper() for s in re.findall(pattern,output,re.M)]
    if requested:valid=[x for x in valid if x==requested.upper()]
    require(len(valid)==1,'Select exactly one valid Developer ID Application identity for your team')
    return valid[0]


def command(*args,timeout=180):
    cmd=list(map(str,args))
    cmd[0]=TOOLS.get(cmd[0],cmd[0])
    result=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout,
                          env=dict(os.environ,LC_ALL='C',LANG='C'))
    text=(result.stdout+result.stderr).decode('utf8','replace')
    if result.returncode:
        # Do not persist Keychain labels, machine paths or notary response bodies.
        raise RuntimeError(Path(cmd[0]).name+' '+cmd[1]+' failed ('+str(result.returncode)+')')
    return result.stdout.decode('utf8','replace') if cmd[1]=='notarytool' else text


def verify_signed(run,path,team,code=True):
    requirement=('anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists '
                 'and certificate leaf[subject.OU] = "'+team+'"')
    run('codesign','--verify','--strict','--all-architectures','-R',requirement,path)
    details=run('codesign','--display','--verbose=4',path)
    require('Authority=Developer ID Application:' in details and ('TeamIdentifier='+team) in details
            and 'Timestamp=' in details,'Developer ID or secure timestamp absent')
    if code:require(re.search(r'flags=.*\bruntime\b',details),'Hardened Runtime absent')


def sign_app(run,app,items,team,identity):
    for path in [*items,app]:
        run('codesign','--force','--timestamp','--options','runtime','--sign',identity,path)
        verify_signed(run,path,team)
    run('codesign','--verify','--deep','--strict','--all-architectures',app)


def build_signed(run,kit,work,team,identity):
    require(not work.exists(),'Use a fresh work directory for signing')
    app=unpack(kit/PAYLOAD,work/'stage')
    items=inventory(app)
    require(not (work/'stage/Applications').exists(),'Unexpected target')
    sign_app(run,app,items,team,identity)
    # Only the nonvisual, offline bootstrap test. Never launch the GUI on a signing host.
    run(app/'Contents/MacOS/Fold','--self-test')
    os.symlink('/Applications',work/'stage/Applications')
    disk=work/'pending.dmg'
    run('hdiutil','create','-volname','Fold','-format','UDZO','-fs','HFS+','-srcfolder',app.parent,disk)
    run('codesign','--timestamp','--sign',identity,'--identifier',BUNDLE+'.dmg',disk)
    verify_signed(run,disk,team,False)
    run('hdiutil','verify',disk)
    write_record(work/'signed.json',dict(team=team,sha256=digest(disk),version=VERSION))
    return disk


def write_record(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)


def notarize(run,work,team,profile,resume=False):
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',profile),'Provide a Keychain profile name')
    disk=work/'pending.dmg'
    state=work/'submission.json'
    signed=json.loads((work/'signed.json').read_text('utf8'))
    require(not disk.is_symlink() and signed==dict(team=team,version=VERSION,sha256=digest(disk)),
            'Signed image changed or wrong release')
    verify_signed(run,disk,team,False)
    opts=['--keychain-profile',profile,'--output-format','json']
    if resume:
        entry=json.loads(state.read_text('utf8'))
        require(entry.get('sha256')==signed['sha256'],'Submission/image mismatch')
        uid=entry['id']
    else:
        require(not state.exists(),'Submission exists. Use resume.')
        result=json.loads(run('xcrun','notarytool','submit',disk,*opts,timeout=1200))
        uid=result.get('id','')
        require(re.fullmatch(ID_PATTERN,uid),'Missing submission ID')
        write_record(state,dict(id=uid,sha256=signed['sha256']))
    require(re.fullmatch(ID_PATTERN,uid),'Invalid submission ID')
    print('Apple submission',uid,flush=True)
    result=json.loads(run('xcrun','notarytool','wait',uid,*opts,'--timeout','30m',timeout=1900))
    require(result.get('id')==uid and result.get('status')=='Accepted',
            'No Apple acceptance. Inspect the notary log, or resume if still processing.')
    require(digest(disk)==signed['sha256'],'Image changed during submission')
    return uid


def finalize(run,work,team,uid):
    require(not (work/'release').exists(),'Already released')
    signed=json.loads((work/'signed.json').read_text('utf8'))
    entry=json.loads((work/'submission.json').read_text('utf8'))
    require(entry==dict(id=uid,sha256=signed['sha256']) and signed['team']==team,'Wrong submission')
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        ready=Path(tmp)/'ready'
        ready.mkdir()
        disk=ready/DISK
        shutil.copyfile(work/'pending.dmg',disk)
        require(digest(disk)==signed['sha256'],'Wrong image for stapling')
        run('xcrun','stapler','staple',disk)
        run('xcrun','stapler','validate',disk)
        verify_signed(run,disk,team,False)
        run('hdiutil','verify',disk)
        run('spctl','--assess','--type','open','--context','context:primary-signature','--verbose=4',disk)
        mount=Path(tmp)/'volume'
        mount.mkdir()
        run('hdiutil','attach','-nobrowse','-noautoopen','-readonly','-mountpoint',mount,disk)
        try:
            app=mount/APP
            require(app.is_dir() and not app.is_symlink(),'Mounted app missing')
            verify_signed(run,app,team)
            run('codesign','--verify','--deep','--strict','--all-architectures',app)
            run('spctl','--assess','--type','execute','--verbose=4',app)
        finally:run('hdiutil','detach',mount)
        sha=digest(disk)
        disk.with_suffix('.sha256').write_text(sha+'  '+DISK+'\n',encoding='ascii')
        write_record(ready/'verification.json',dict(version=VERSION,sha256=sha,submission=uid,
                     notarization='Accepted',stapled=True,gatekeeper=True,real_device='pending'))
        ready.rename(work/'release')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['inspect','preflight','sign','submit','resume'],nargs='?',default='inspect')
    parser.add_argument('--team',default='')
    parser.add_argument('--identity',default='')
    parser.add_argument('--profile',default='')
    parser.add_argument('--work',type=Path)
    parser.add_argument('--submit-to-apple',action='store_true')
    args=parser.parse_args()
    kit=Path(__file__).resolve().parent
    if args.action=='inspect':
        with tempfile.TemporaryDirectory() as tmp:
            app=unpack(kit/PAYLOAD,Path(tmp)/'stage')
            print('Native code items',len(inventory(app))+1,'/ local check only / not signed for distribution')
        return
    require(sys.platform=='darwin','Apple signing and notarization require the configured Mac')
    for tool in ('notarytool','stapler'):command('xcrun','--find',tool)
    if args.action=='preflight' and not args.team:
        data=command('security','find-identity','-v','-p','codesigning')
        count=sum('"Developer ID Application:' in line for line in data.splitlines())
        print('Valid Developer ID Application identities on this Mac',count)
        print('No Keychain secrets exported. Notarization access has not been checked.')
        require(count>0,'No usable Developer ID Application in this Mac keychain')
        return
    require(re.fullmatch(r'[A-Z0-9]{10}',args.team),'Team ID required')
    if args.action in ('preflight','sign'):
        signer=identities(command('security','find-identity','-v','-p','codesigning'),args.team,args.identity)
        if args.action=='preflight':
            print('Developer ID and tools available. Apple credentials have not been tested.')
            return
    require(args.work,'Choose --work for signing or submission')
    work=args.work.resolve()
    if args.action=='sign':
        build_signed(command,kit,work,args.team,signer)
        print('Signed locally. Pending Apple submission. Do not distribute yet.')
    else:
        require(args.submit_to_apple,'Explicit --submit-to-apple needed for this operation')
        uid=notarize(command,work,args.team,args.profile,args.action=='resume')
        finalize(command,work,args.team,uid)
        print('Apple and Gatekeeper checks passed. Test clean installation on both architectures.')


if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,OSError,subprocess.TimeoutExpired,zipfile.BadZipFile) as exc:
        sys.exit('Release stopped. '+str(exc))
