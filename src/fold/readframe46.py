"""Optional Windows OCR, fed only the caller's in-memory window pixels."""
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile


def build(cache):
    source = Path(__file__).with_name('ReadFrame46.cs')
    cache.mkdir(parents=True, exist_ok=True)
    exe = cache/'ReadFrame46.exe'
    if exe.is_file() and exe.stat().st_mtime_ns >= source.stat().st_mtime_ns:
        return exe
    windows = Path(os.environ['WINDIR'])
    fx = windows/'Microsoft.NET/Framework64/v4.0.30319'
    metadata = windows/'System32/WinMetadata'
    refs = [fx/'System.Runtime.WindowsRuntime.dll', fx/'System.Web.Extensions.dll']
    refs += [fx/('System.'+n+'.dll') for n in ('Runtime','Collections','Runtime.InteropServices.WindowsRuntime','Threading.Tasks','ObjectModel')]
    refs += [metadata/('Windows.'+n+'.winmd') for n in
             ('Foundation', 'Storage', 'Media', 'Graphics', 'Globalization')]
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        new = Path(tmp)/exe.name
        cmd = [fx/'csc.exe', '/nologo', '/codepage:65001', '/platform:x64', '/target:exe',
               '/out:'+str(new), *['/reference:'+str(r) for r in refs], source]
        proc = subprocess.run(cmd, timeout=25, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if proc.returncode:
            raise RuntimeError(proc.stdout.decode('utf8','replace')[:620])
        os.replace(new, exe)
    return exe


def lines(im, english, cache=None):
    if cache is None:
        from deployment import STATE
        cache = STATE
    exe = build(cache)
    if im.width*im.height > 8_800_000 or max(im.size) > 4096:
        im = im.copy()
        im.thumbnail((3072, 2160))
    rgba = im.convert('RGBA')
    blob = struct.pack('<ii', *im.size)+rgba.tobytes()
    proc = subprocess.run([exe, 'en' if english else 'zh'], input=blob, capture_output=True,
                          timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode:
        raise RuntimeError('local OCR unavailable')
    return json.loads(proc.stdout.decode('utf-8-sig'))
