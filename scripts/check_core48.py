"""Compare the Windows application payloads against the canonical package manifest."""
from pathlib import Path
from hashlib import sha256
import argparse
import sys

def check(app):
    source=Path(__file__).resolve().parents[1]/'src'/'fold'
    sys.path.insert(0,str(source/'Deployment'))
    try:from package28 import modules,scripts,assets
    finally:sys.path.pop(0)
    names=[x+'.py' for x in modules]+[x+'.js' for x in scripts]+assets
    names+=['MCPPlugins/'+name+'/'+file for name in ('lines','numbers') for file in ('server.py','plugin.json')]
    errors=[]
    digest=sha256()
    for name in sorted(names):
        data=(source/name).read_bytes()
        digest.update(name.encode()+b'\0'+sha256(data).digest())
        p=app/name
        if not p.is_file() or p.read_bytes()!=data:errors.append(name)
    if errors:raise ValueError('Mismatched application files: '+', '.join(errors))
    return dict(files=len(names),sha256=digest.hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('application',type=Path)
    print(check(parser.parse_args().application))
