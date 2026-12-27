"""Build an inventory from the locked Python environment. No package downloads."""
from importlib import metadata
import argparse,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def inventory():
    rows=[]
    lines=(ROOT/'src/fold/Deployment/runtime.lock').read_text(encoding='utf8').splitlines()
    lines+= [s for s in (ROOT/'requirements-build.txt').read_text().splitlines() if '==' in s]
    for line in lines:
        name,version=line.split('==')
        dist=metadata.distribution(name)
        if dist.version!=version:raise ValueError('Version mismatch for '+name)
        m=dist.metadata
        licenses=[]
        for entry in dist.files or []:
            if not re.search('^(license|licence|copying|notice)([.-]|$)',entry.name,re.I):continue
            if '..' in entry.parts or entry.is_absolute() or {'adodbapi','isapi','Demos','demos','test','tests','samples'}&set(entry.parts):continue
            path=Path(dist.locate_file(entry))
            if path.is_file():licenses.append(dict(path=entry.as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        license=m.get('License-Expression') or m.get('License') or 'review'
        if len(license)>90:license='see bundled notices'
        rows.append(dict(name=name,version=version,usage='build' if name=='packaging' else 'runtime',
                         declared=license,files=sorted(licenses,key=lambda x:x['path'])))
    return {'format':1,'platform':'CPython 3.12 / Windows x64','distributions':rows}
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true',help='Regenerate the reviewed inventory')
    args=parser.parse_args()
    result=inventory()
    file=ROOT/'docs/DEPENDENCIES.json'
    if args.write:file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    elif json.loads(file.read_text(encoding='utf8'))!=result:raise ValueError('Dependency inventory differs')
    print('Locked distributions',len(result['distributions']),'without identified license files',[r['name'] for r in result['distributions'] if not r['files']])
