"""Reversible, offline migration of the daily development core. Never replace an installed package."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

import core54


def check(ok, why):
    if not ok:
        raise ValueError(why)


def _hash(value):
    return sha256(value).hexdigest() if value is not None else None


def current(root, name):
    try:
        return core54._read(root, name)
    except FileNotFoundError:
        return None


def _save(root, name, contents):
    path = root/name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(contents)
        f.flush()
        os.fsync(f.fileno())
    check(core54._read(root,name) == contents, 'Snapshot verification failed')


def _swap(root, name, old, new):
    """Compare immediately before replacement. Never use a path from the journal."""
    path = root/name
    check(current(root,name) == old, 'File changed since review: '+name)
    if new is None:
        # Rollback only removes a new file whose contents still exactly match this update.
        path.unlink()
        return
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.fold-update-',suffix='.pending')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        check(current(root,name) == old, 'Concurrent edit: '+name)
        if old is None and os.name == 'nt':
            os.rename(tmp,path)
        elif old is None:
            os.link(tmp,path)
        else:
            os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def transaction(app, revision, vault, *, undo=False, guard=lambda:None):
    """In-memory trusted paths only. Durable saved copies allow rollback after interruption."""
    root = core54._root(app)
    _,names,_=core54._inventory(core54._root(core54.SOURCE))
    allowed=set(names)|{'CenterHost.cs','Fold.exe','QwenCenter.exe'}
    check(revision and set(revision)<=allowed,'Only reviewed application paths may change')
    for old,new in revision.values():
        check((old is None or type(old) is bytes) and type(new) is bytes,'Invalid file contents')
    folder = core54._root(vault.parent) / vault.name
    check(not folder.is_relative_to(root) and not root.is_relative_to(folder),
          'Keep recovery files outside the application')
    check(not (root/'fold.install').exists(), 'Do not patch signed or standalone payloads')
    check(vault.name not in ('', '.', '..'), 'Invalid recovery directory')
    entries = {n:(_hash(old),_hash(new)) for n,(old,new) in revision.items()}
    journal = json.dumps(entries,sort_keys=True,ensure_ascii=True).encode('ascii')
    guard()
    if not undo:
        for n,(old,_) in revision.items():
            check(current(root,n) == old, 'Unreviewed local changes: '+n)
        folder.mkdir()
        for n,(old,new) in revision.items():
            if old is not None and old!=new:
                _save(folder,'original/'+n,old)
        _save(folder,'changes.json',journal)
    else:
        check(core54._read(core54._root(folder),'changes.json') == journal,'Different update')
        for n,(old,new) in revision.items():
            if old is not None and old!=new:
                check(core54._read(folder,'original/'+n) == old, 'Damaged backup')
            check(current(root,n) in (old,new),'Preserve post-update edits: '+n)
    changed = []
    try:
        for n,(old,new) in revision.items():
            if old == new:
                continue
            guard()
            if undo:
                if current(root,n) == old:
                    continue
                old,new = new,old
            _swap(root,n,old,new)
            changed.append((n,old,new))
            check(current(root,n) == new,'Failed readback: '+n)
        for n,pair in revision.items():
            check(current(root,n) == pair[0 if undo else 1],'Final verification failed: '+n)
    except BaseException as error:
        unresolved = []
        for n,old,new in reversed(changed):
            try:
                _swap(root,n,new,old)
            except (ValueError,OSError):
                unresolved.append(n)
        if unresolved:
            raise RuntimeError('Manual recovery required: '+', '.join(unresolved)) from error
        raise
    return len(changed)


def revision(previous, previous_sha, target_sha):
    """Both releases are local trusted source trees. Pins must come from separate review."""
    old = core54._root(previous)
    version,names,_ = core54._inventory(old)
    target = core54.make_manifest()
    check(target['sha256']==target_sha and set(names)<=set(target['files']),
          'Version mismatch or removed files, manual migration required')
    source = core54._root(core54.SOURCE)
    original = {n:core54._read(old,n) for n in names}
    check(core54._digest({n:_hash(content) for n,content in original.items()})==previous_sha,
          'Baseline core mismatch')
    pairs = {}
    for name,h in target['files'].items():
        value = core54._read(source,name)
        check(_hash(value)==h,'New release changed during preparation')
        pairs[name] = original.get(name),value
    return pairs


def main():
    parser = argparse.ArgumentParser(description='Compare or sync the shared daily core with Fold closed.')
    for n in ('previous','app','vault'):
        parser.add_argument(n,type=Path)
    parser.add_argument('--previous-sha',required=True)
    parser.add_argument('--target-sha',required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply',action='store_true')
    mode.add_argument('--rollback',action='store_true')
    args=parser.parse_args()
    pairs=revision(args.previous,args.previous_sha,args.target_sha)
    root=core54._root(args.app)
    if args.apply or args.rollback:
        print('Updated',transaction(root,pairs,args.vault,undo=args.rollback))
    else:
        print(json.dumps(dict(changes=[n for n,(a,b) in pairs.items() if a!=b],
                              drift=[n for n,(a,_) in pairs.items() if current(root,n)!=a])))


if __name__=='__main__':
    main()
