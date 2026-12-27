"""Fetch verified inputs and prepare a clean cache on a Mac with Xcode and CMake."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
from urllib.request import urlopen

from mac_bundle import LOCK,MAC,ROOT,APP,ARCH,check,pinned

COMMIT='07fd344e190e8ff149f62648f70cabeefe08a1c7'


def url_for(name):
    if name=='llama.tar.gz':
        return 'https://codeload.github.com/ggml-org/llama.cpp/tar.gz/'+COMMIT
    if name.endswith('.tar.gz'):
        cpu=name.split('.')[0]
        return ('https://github.com/astral-sh/python-build-standalone/releases/download/20261215/'
                'cpython-3.12.16+20261215-'+cpu+'-apple-darwin-install_only_stripped.tar.gz')
    package,version=name.split('-')[:2]
    with urlopen('https://pypi.org/pypi/'+package+'/'+version+'/json',timeout=30) as f:
        rows=json.load(f)['urls']
    return next(p['url'] for p in rows if p['filename']==name and p['digests']['sha256']==LOCK[name]
                and p['url'].startswith('https://files.pythonhosted.org/'))


def fetch(cache):
    for name in LOCK:
        folder=cache/'wheels' if name.endswith('.whl') else cache
        folder.mkdir(exist_ok=True,parents=True)
        dst=folder/name
        if not dst.exists():
            with urlopen(url_for(name),timeout=120) as src,dst.open('xb') as out:
                shutil.copyfileobj(src,out)
        pinned(dst)


def icon():
    data=(APP/'Fold.ico').read_bytes()
    ids={16:b'icp4',32:b'icp5',64:b'icp6',128:b'ic07',256:b'ic08'}
    parts=[]
    for i in range(struct.unpack_from('<H',data,4)[0]):
        width,_,_,_,_,_,size,pos=struct.unpack_from('<BBBBHHII',data,6+16*i)
        tag=ids.get(width or 256)
        if tag:
            png=data[pos:pos+size]
            check(png.startswith(b'\x89PNG\r\n\x1a\n'),'Expected PNG')
            parts.append(tag+struct.pack('>I',8+len(png))+png)
    check(len(parts)==len(ids),'Missing icon sizes')
    body=b''.join(parts)
    return b'icns'+struct.pack('>I',8+len(body))+body


def prepare(cache):
    check(sys.platform=='darwin','Requires Xcode on macOS')
    for name in LOCK:pinned(cache/('wheels' if name.endswith('.whl') else '.')/name)
    src=cache/('llama.cpp-'+COMMIT)
    check(not src.exists(),'Choose a fresh build cache')
    with tarfile.open(cache/'llama.tar.gz') as archive:
        archive.extractall(cache,filter='data')
    with (cache/'Fold.icns').open('xb') as f:f.write(icon())
    for folder,arch,cpu,version in ARCH:
        build=cache/folder
        build.mkdir()
        target='10.15' if folder=='intel' else '11.0'
        subprocess.run(['xcrun','clang','-arch',arch,'-mmacosx-version-min='+target,'-O2',
                        MAC/'launcher.c','-o',build/'Fold'],check=True)
        args=['cmake','-S',src,'-B',build/'obj','-DCMAKE_BUILD_TYPE=Release',
              '-DCMAKE_C_FLAGS=-ffile-prefix-map='+str(cache)+'=/build/fold',
              '-DCMAKE_CXX_FLAGS=-ffile-prefix-map='+str(cache)+'=/build/fold',
              '-DCMAKE_OSX_ARCHITECTURES='+arch,'-DCMAKE_OSX_DEPLOYMENT_TARGET='+target,
              '-DLLAMA_BUILD_COMMIT='+COMMIT[:8],'-DLLAMA_BUILD_NUMBER=13556']
        for flag in ('BUILD_SHARED_LIBS GGML_NATIVE GGML_ACCELERATE GGML_METAL GGML_BLAS GGML_OPENMP '
                     'GGML_RPC LLAMA_BUILD_UI LLAMA_USE_PREBUILT_UI LLAMA_BUILD_APP LLAMA_OPENSSL '
                     'LLAMA_BUILD_EXAMPLES LLAMA_BUILD_TESTS').split():
            args.append('-D'+flag+'=OFF')
        if folder=='intel':args+=['-DGGML_AVX2=ON','-DGGML_AVX=ON','-DGGML_FMA=ON','-DGGML_F16C=ON']
        subprocess.run(args,check=True)
        subprocess.run(['cmake','--build',build/'obj','--target','llama-server','--parallel','4'],check=True)
        shutil.copy2(build/'obj/bin/llama-server',build/'llama-server')
        for name in ('Fold','llama-server'):
            subprocess.run(['codesign','--force','--sign','-',build/name],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cache',type=Path)
    parser.add_argument('--fetch',action='store_true',help='Download locked public dependencies')
    opt=parser.parse_args()
    cache=opt.cache.resolve()
    check(not cache.is_relative_to(ROOT),'Keep runtime artifacts outside the repository')
    if opt.fetch:fetch(cache)
    prepare(cache)
