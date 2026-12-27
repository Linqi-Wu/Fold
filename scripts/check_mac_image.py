"""Read-only independent check of our compressed UDIF and unfragmented HFS+ file forks."""
import argparse
from pathlib import Path
import plistlib
import struct
import unicodedata
import zlib

from mac_bundle import check


def read_blocks(data):
    trailer=data[-512:]
    check(trailer[:4]==b'koly','Missing UDIF trailer')
    x,n=struct.unpack_from('>QQ',trailer,216)
    check(x+n==len(data)-512,'Unexpected XML range')
    pl=plistlib.loads(data[x:x+n])
    chunks=[p['Data'] for p in pl['resource-fork']['blkx'] if 'Apple_HFS' in p['Name']]
    check(len(chunks)==1,'Expected one HFS volume')
    table=chunks[0]
    check(table[:4]==b'mish','Bad block descriptor')
    sectors,base=struct.unpack_from('>QQ',table,16)
    check(0<sectors<1024*1024,'Unexpected volume size')
    volume=bytearray()
    for off in range(204,len(table),40):
        kind,_,start,count,offset,size=struct.unpack_from('>IIQQQQ',table,off)
        if kind==0xffffffff:break
        check(start*512==len(volume) and start+count<=sectors,'Unexpected run')
        block=data[base+offset:base+offset+size]
        if kind==0x80000005:block=zlib.decompress(block)
        elif kind in (0,2):block=bytes(count*512)
        else:check(kind==1,'Unknown run type')
        check(len(block)==count*512,'Bad sector length')
        volume.extend(block)
    check(len(volume)==sectors*512,'Incomplete volume')
    if struct.unpack_from('>I',table,64)[0]==2:
        check(zlib.crc32(volume)==struct.unpack_from('>I',table,72)[0],'HFS checksum mismatch')
    return volume


def validate_image(disk,source):
    v=read_blocks(disk.read_bytes())
    check(v[1024:1026] in (b'H+',b'HX'),'HFS signature')
    block_size=struct.unpack_from('>I',v,1064)[0]
    check(block_size==4096,'Block size')
    def fork(buf,off):
        length=struct.unpack_from('>Q',buf,off)[0]
        start,count=struct.unpack_from('>II',buf,off+16)
        check(length<=count*block_size and (start+count)*block_size<=len(v),'Unexpected extent')
        return v[start*block_size:start*block_size+length]
    cat=fork(v,1024+272)
    first=struct.unpack_from('>I',cat,24)[0]
    size=struct.unpack_from('>H',cat,32)[0]
    dirs={2:''}
    files=[]
    seen=set()
    while first:
        check(first not in seen and (first+1)*size<=len(cat),'Leaf chain')
        seen.add(first)
        base=first*size
        node=cat[base:base+size]
        check(node[8]==255,'Leaf type')
        first=struct.unpack_from('>I',node,0)[0]
        for i in range(struct.unpack_from('>H',node,10)[0]):
            p=struct.unpack_from('>H',node,len(node)-2*(1+i))[0]
            n,parent,chars=struct.unpack_from('>HIH',node,p)
            name=unicodedata.normalize('NFC',node[p+8:p+8+chars*2].decode('utf-16be'))
            pos=p+2+n
            typ=struct.unpack_from('>H',node,pos)[0]
            if typ not in (1,2):continue
            ident=struct.unpack_from('>I',node,pos+8)[0]
            mode=struct.unpack_from('>H',node,pos+42)[0]
            if typ==1:
                check(mode==0o40755,'Invalid folder mode')
                if ident!=2:dirs[ident]=(parent,name)
            else:
                if parent==2 and name=='Applications':
                    check(mode==0o120777 and node[pos+48:pos+56]==b'slnkrhap' and
                          fork(cat,base+pos+88)==b'/Applications','Unexpected Applications link')
                else:
                    check(mode==(0o100755 if name in ('Fold','llama-server') else 0o100644),'Unexpected mode '+name)
                files.append((parent,name,base+pos+88))
    expected={p.relative_to(source).as_posix():p for p in source.rglob('*') if p.is_file()}
    total=len(expected)
    for parent,name,off in files:
        for _ in range(48):
            if parent==2:break
            parent,folder=dirs[parent]
            name=folder+'/'+name
        check(parent==2 and name in expected,'Unexpected file '+name)
        path=expected.pop(name)
        check(not path.is_symlink() and fork(cat,off)==path.read_bytes(),'Content mismatch '+name)
    check(not expected,'Missing files')
    print('Verified UDIF, HFS catalog, modes and all',total,'files')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('image',type=Path)
    parser.add_argument('source',type=Path)
    args=parser.parse_args()
    validate_image(args.image,args.source)
