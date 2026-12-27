"""Bounded local Python import analysis. Modules are parsed only, never imported."""
import ast
import os
from pathlib import Path
import stat
from agents91 import _safe
from sharing94 import check, Denied, key
import git99
import project96 as single

SKIP={'venv','env','node_modules','build','dist','vendor','site-packages','__pycache__','__pypackages__'}
LIMIT=64


def validate(root):
    check(root.is_absolute() and root.parent!=root and '..' not in root.parts and
          not any(part.startswith('.') for part in root.parts) and str(root).isprintable(),'scope')
    if os.name=='nt':
        import ctypes
        check(len(root.drive)==2 and root.drive[1]==':' and ':' not in str(root)[2:]
              and ctypes.windll.kernel32.GetDriveTypeW(str(root.anchor))==3,'scope')
    for p in reversed([root,*root.parents]):
        _safe(p)
    check(root.is_dir() and root.resolve(strict=True)==root,'scope')


def collect(root):
    validate(root)
    pending=[root]
    sources={}
    seen=skipped=total=0
    while pending:
        folder=pending.pop()
        _safe(folder)
        with os.scandir(folder) as stream:
            for ent in stream:
                seen+=1
                check(seen<=1200,'scope')
                if ent.name.startswith('.') or ent.name.casefold() in SKIP:
                    continue
                try:
                    p=Path(ent.path)
                    _safe(p)
                    info=p.lstat()
                    if getattr(info,'st_file_attributes',0)&(stat.FILE_ATTRIBUTE_HIDDEN|stat.FILE_ATTRIBUTE_SYSTEM):
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        if len(p.relative_to(root).parts)<=6 and not os.path.lexists(p/'.git'):
                            pending.append(p)
                        else:
                            skipped+=1
                    elif p.suffix.lower()=='.py':
                        name=p.relative_to(root).as_posix()
                        if info.st_size==0:
                            sources[name]=b''
                        else:
                            sources[name]=single.read_file(p)
                        total+=len(sources[name])
                except (ValueError,OSError):
                    skipped+=1
                check(len(sources)<=LIMIT and total<=2*1024*1024,'scope')
    return sources,skipped


def module_name(path):
    parts=list(Path(path).with_suffix('').parts)
    if parts[-1]=='__init__':
        parts.pop()
    return '.'.join(parts) if all(p.isidentifier() for p in parts) else ''


def imports(tree,path,modules):
    deps=set()
    bindings={}
    prefix=list(Path(path).parent.parts)
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            deps.update(modules[a.name] for a in node.names if a.name in modules)
        if not isinstance(node,ast.ImportFrom):
            continue
        if node.level>len(prefix):
            continue
        base=prefix[:len(prefix)-node.level+1] if node.level else []
        origin='.'.join(base+([node.module] if node.module else []))
        if origin in modules:
            deps.add(modules[origin])
        for a in node.names:
            sub=(origin+'.' if origin else '')+a.name
            if sub in modules:
                deps.add(modules[sub])
            if node in tree.body and not a.asname and origin in modules:
                bindings.setdefault(a.name,[]).append(modules[origin])
    return sorted(deps),bindings


def expand(links,starts):
    seen=set(starts)
    queue=list(starts)
    while queue:
        for item in links.get(queue.pop(),()):
            if item not in seen:
                seen.add(item)
                queue.append(item)
    return sorted(seen-set(starts))


class Index:
    def __init__(self,root):
        self.root=Path(root)
        self.sources,self.skipped=collect(self.root)
        self.git,self.status,self.stamp=git99.compare(self.root,self.sources)
        self.trees={}
        mods={}
        for name,data in sorted(self.sources.items()):
            try:
                self.trees[name]=ast.parse(data.decode('utf-8-sig'))
            except (ValueError,SyntaxError,RecursionError):
                self.skipped+=1
                continue
            mod=module_name(name)
            if mod:
                mods.setdefault(mod,[]).append(name)
        modules={k:v[0] for k,v in mods.items() if len(v)==1}
        self.files=sorted(self.trees)
        self.deps,self.bindings,self.reverse,self.functions={},{},{},{}
        for path,tree in self.trees.items():
            self.deps[path],self.bindings[path]=imports(tree,path,modules)
            self.functions[path]=[n.name for n in tree.body if isinstance(n,ast.FunctionDef) and not n.decorator_list][:32]
            for item in self.deps[path]:
                self.reverse.setdefault(item,[]).append(path)
        self.chosen=[]
        self.example=False

    def current(self):
        sources,skipped=collect(self.root)
        check(sources==self.sources and skipped==self.skipped,'changed')
        check(git99.compare(self.root,sources)==(self.git,self.status,self.stamp),'changed')

    def view(self):
        ids={name:i for i,name in enumerate(self.files)}
        return dict(folder=str(self.root),git=self.git,skipped=self.skipped,chosen=self.chosen,
                    impact=expand(self.reverse,self.chosen),example=self.example,
                    files=[dict(id=ids[name],path=name,functions=self.functions[name],state=self.status.get(name,''),
                                dependencies=[ids[d] for d in self.deps[name]],affected=[ids[d] for d in expand(self.reverse,[name])])
                           for name in self.files])

    def select(self,ids):
        from bundle98 import Group
        check(type(ids) is list and 2<=len(ids)<=4 and all(type(i) is int and 0<=i<len(self.files) for i in ids)
              and len(set(ids))==len(ids),'selection99')
        self.current()
        chosen=[self.files[i] for i in ids]
        check(all(self.functions[n] for n in chosen),'selection99')
        check(self.git!='busy' and not any(self.status.get(n)=='conflict' for n in chosen),'gitConflict')
        g=Group([str(self.root/n) for n in chosen],root99=self.root)
        check(g.originals==[self.sources[n] for n in chosen],'changed')
        self.chosen=chosen
        g.index99=self
        return g

    def edges(self,names):
        """Permit only unaliased imports of another target with an unambiguous binding."""
        result={}
        for path,name in zip(self.chosen,names):
            tree=self.trees[path]
            fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
            check(len(fn)==1,'function')
            uses={c.func.id for c in ast.walk(fn[0]) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name)}
            for target,dep in zip(self.chosen,names):
                if dep not in uses or dep==name:
                    continue
                check(self.bindings[path].get(dep)==[target],'links')
                check(not any((isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and n.name==dep)
                              or (isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id==dep)
                              or (isinstance(n,ast.arg) and n.arg==dep)
                              or (isinstance(n,ast.alias) and (n.asname==dep or n.name=='*'))
                              for n in ast.walk(tree)),'links')
                result.setdefault(name,[]).append(dep)
        return result


def example(root):
    for item in reversed([root,*root.parents]):
        _safe(item)
    folder=root/('Project-'+key()[:10])
    folder.mkdir()
    (folder/'prices').mkdir()
    for rel,text in [('prices/base.py','def subtotal(price, count):\n    return price + count\n\nLABEL = "local-only"\n'),
                     ('checkout.py','from prices.base import subtotal\n\ndef payable(price, count, coupon):\n    return subtotal(price, count) + coupon\n'),
                     ('receipt.py','from checkout import payable\n\ndef receipt():\n    return payable(7, 3, 5)\n')]:
        with (folder/rel).open('xb') as f:
            f.write(text.encode())
    index=Index(folder)
    index.example=True
    return index


def prefill(group):
    cases={'prices/base.py':single.EXAMPLES,
           'checkout.py':'payable(1, 4, 6) == 0\npayable(3, 3, 3) == 6\npayable(3, 3, 9) == 0'}
    if group.index99.example and set(group.index99.chosen)==set(cases):
        group.prepare('Fix subtotal to multiply price by count. In payable call subtotal(price, count), subtract coupon and return at least zero. Keep signatures.',
                      [cases[n] for n in group.index99.chosen],
                      'payable(7, 3, 5) == 16\npayable(0, 3, 5) == 0\npayable(4, 2, 9) == 0\npayable(1, 1, 0) == 1')
