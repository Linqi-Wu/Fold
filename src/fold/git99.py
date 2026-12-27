"""Local, byte-level Git index comparison and patch export. No Git commands in the app."""
import difflib
import hashlib
import os
from pathlib import Path
import struct
from agents91 import _safe
from sharing94 import check


def index_entries(raw):
    # gitformat-index v2/v3, normal SHA-1 repositories only. Reject unknown mandatory extensions.
    check(len(raw)>=32 and raw[:4]==b'DIRC' and hashlib.sha1(raw[:-20]).digest()==raw[-20:],'index')
    version,count=struct.unpack_from('>II',raw,4)
    check(version in (2,3) and count<=30000,'index')
    pos,end=12,len(raw)-20
    entries={}
    for _ in range(count):
        start=pos
        check(pos+62<end,'index')
        oid=raw[pos+40:pos+60]
        flags=struct.unpack_from('>H',raw,pos+60)[0]
        pos+=62
        if flags&0x4000:
            check(version==3,'index')
            pos+=2
        stop=raw.index(b'\0',pos,end)
        name=raw[pos:stop].decode('utf8')
        check(name and min(stop-pos,4095)==flags&4095,'index')
        entries[name]=None if flags&0x3000 or name in entries else oid
        pos=start+((stop-start)//8+1)*8
    while pos<end:
        check(pos+8<=end and 65<=raw[pos]<=90,'index')
        pos+=8+struct.unpack_from('>I',raw,pos+4)[0]
    check(pos==end,'index')
    return entries


def compare(root,sources):
    """The index represents staged bytes, not necessarily HEAD or a filtered working tree."""
    folder=root/'.git'
    if not os.path.lexists(folder):
        return 'none',{},''
    try:
        _safe(folder)
        check(folder.is_dir(),'index')
        path=folder/'index'
        _safe(path)
        if os.path.lexists(folder/'index.lock'):
            return 'busy',{},''
        if not os.path.lexists(path):
            return 'empty',{},''
        with path.open('rb') as f:
            raw=f.read(4*1024*1024+1)
        check(len(raw)<=4*1024*1024,'index')
        entries=index_entries(raw)
        result={}
        for name,data in sources.items():
            if name not in entries:
                status='absent'
            elif entries[name] is None:
                status='conflict'
            else:
                oid=hashlib.sha1(b'blob %d\0'%len(data)+data).digest()
                status='same' if oid==entries[name] else 'different'
            result[name]=status
        return 'index',result,hashlib.sha256(raw).hexdigest()
    except (OSError,ValueError,struct.error):
        return 'unknown',{},''


def patch_bytes(group):
    """Unified patches against selected working bytes, including CRLF and missing final LF."""
    result=[]
    for path,original,(updated,_) in zip(group.paths,group.originals,group.proposal):
        rel=path.relative_to(group.root99).as_posix()
        check(rel and not any(n.startswith('.') for n in Path(rel).parts) and rel.isprintable()
              and '"' not in rel and '\\' not in rel,'file')
        left,right='"a/'+rel+'"','"b/'+rel+'"'
        result.append('diff --git '+left+' '+right+'\n')
        def lines(data):
            parts=data.decode('utf8').split('\n')
            return [line+'\n' for line in parts[:-1]]+([parts[-1]] if parts[-1] else [])
        for line in difflib.unified_diff(lines(original),lines(updated),left,right,n=3):
            result.append(line)
            if not line.endswith('\n'):
                result.append('\n\\ No newline at end of file\n')
    blob=''.join(result).encode('utf8')
    check(0<len(blob)<=2*1024*1024,'limit')
    return blob


def export(path,data,halted):
    for item in reversed([path,*path.parents]):
        _safe(item)
    check(not halted(),'stopped')
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    _safe(path)
    check(path.read_bytes()==data,'verify')
    return str(path)
