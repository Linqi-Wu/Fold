"""Read-only views for the local Windows UI. No tools are exposed to models."""
from hashlib import sha256
import os
from pathlib import Path
import queue
import re
import shutil
import sqlite3
import stat
import subprocess
import threading
from urllib.parse import urlsplit, urlunsplit


def lines(data):
    if isinstance(data.get('text'), str):
        return data['text'].splitlines()
    if 'excerpt' in data:
        return str(data['excerpt']).splitlines()
    return ['  '.join(map(str, row)) for sheet in data.get('sheets', []) for row in sheet.get('rows', [])]


def display_path(name):
    if not re.match(r'(?i)^https?://', name):
        return name
    try:
        parsed = urlsplit(name)
        return urlunsplit((parsed.scheme, parsed.netloc.split('@')[-1], parsed.path, '', ''))
    except ValueError:
        return '…'


def _project56(job, marks, w):
    """Derive row/line labels from an accepted snapshot only. No workspace I/O."""
    if not job or w is None or job.get('status')!='done':
        return {}
    steps=job['steps']
    reasons=[i for i,s in enumerate(steps,1) if s.get('op')=='reason']
    if len(reasons)!=1 or not steps[reasons[0]-1].get('project56'):
        return {}
    if set(marks)!=set(range(1,len(steps)+1)) or any(m.get('state')!='done' for m in marks.values()):
        return {}
    import approvals
    import reason41
    n=reasons[0]
    step=steps[n-1]
    plan=step['project56']
    reviewed=marks[n]['result']
    if (reviewed['kind']!='project56' or 'intent55' not in step or 'proof55' not in reviewed
            or not 1<=len(plan['sources'])==n-1<=6
            or (n==2 and not plan.get('selected62'))):
        return {}
    if step['output']:
        row=w.db.execute('SELECT ticket,decision,decided FROM center_reviews WHERE job=?',(job['id'],)).fetchone()
        if not row or tuple(row[:2])!=(approvals.ticket(job),'approved') or not row[2]:
            return {}
    # Replays the signed-off plan, the stored read payloads and both proof records.
    # Unlike w.check, this operation never consults the current workspace.
    content=reason41.verify_delivery(w,job,marks)
    answer=marks[len(steps)]['result']['answer']
    if not isinstance(answer,str) or not answer:
        return {}
    if step['output']:
        if step['output'] not in answer or not marks[n+1].get('hash'):
            return {}
        if step['output'].lower().endswith(('.txt','.md')):
            text=content.replace('\r\n','\n')
            if marks[n+1]['result'].get('text')!=text or marks[n+1]['hash']!=sha256(text.encode()).hexdigest():
                return {}
    elif answer!=content:
        return {}
    counts={}
    for i,s in enumerate(steps[:n-1],1):
        name=s['path']
        item=marks[i]
        data=item['result']
        if (s['op']!='read' or item.get('hash')!=job['sources'][name] or not item.get('hash')
                or data.get('source',name)!=name or data.get('error') or data.get('clipped')
                or not isinstance(data.get('text'),str)):
            return {}
        counts[name]=len(data['text'].splitlines())
    fields=plan['fields']
    proof=reviewed['proof56']
    if (not fields or not all(isinstance(f,str) and f.strip() for f in fields)
            or len(set(fields))!=len(fields) or set(counts)!=set(plan['sources'])
            or [r['source'] for r in proof]!=plan['sources']):
        return {}
    rows={}
    for row,ref in enumerate(proof,1):
        name=ref['source']
        numbers=ref['lines']
        if (not isinstance(numbers,list) or len(numbers)!=len(fields) or len(set(numbers))!=len(fields)
                or not all(type(i) is int and 1<=i<=counts[name] for i in numbers)):
            return {}
        rows[name]=dict(row=row,fields=[dict(name=f,line=i) for f,i in zip(fields,numbers)])
        if plan.get('table77') is True:
            rows[name].update(table77=True,outputRow=row+2)
        elif plan.get('compare64') or plan.get('compare65'):
            rows[name]['outputRow']=row+1
        if 'record60' in ref:
            rows[name]['record60']=dict(ref['record60'])
    return rows


def _restricted_history(job, w):
    """A lost reason step must not turn a field result into a full preview.

    The normalized goal and original approval ticket live outside the step
    list. Neither can grant a citation. Both can prevent a fallback preview.
    """
    if not job:
        return False
    import project56
    import approvals
    try:
        if project56.agreement(job['goal']):
            return True
        if w is not None:
            review = w.db.execute('SELECT ticket FROM center_reviews WHERE job=?', (job['id'],)).fetchone()
            if review and review[0] != approvals.ticket(job):
                return True
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, sqlite3.Error):
        return True
    return False


def sources(steps, marks, job=None, w=None):
    """Use completed step results, never re-read an input to reconstruct past evidence."""
    try:
        rows=_project56(job,marks,w) if job and job.get('steps')==steps else {}
    except (KeyError, ValueError, TypeError, AttributeError, IndexError):
        # Damaged or incomplete history may still show reads, never a verified link.
        rows={}
    # A failed or unverifiable single-field check must not fall back to
    # showing the whole document, including notes unrelated to the request.
    agreement = any('recordSchema' in s or 'read32' in s or 'interpretation31' in s
                    or (isinstance(s.get('project56'),dict) and 'agreement' in s['project56'])
                    for s in steps)
    if not rows and not agreement and any(s.get('op') == 'read' for s in steps):
        agreement = _restricted_history(job, w)
    # _project56 has replayed the exact content against all approved rows.
    # A horizontal table's physical line can include unrelated private cells.
    literal = marks[len(rows)+1]['result']['content'] if agreement and rows else None
    refs = set()
    for index, step in enumerate(steps, 1):
        mark = marks.get(index, {})
        if step['op'] == 'analyze' and mark.get('state') == 'done':
            refs.update(k for k in (mark.get('result') or {}).get('refs', []) if isinstance(k, str))
    out = []
    for index, step in enumerate(steps, 1):
        mark = marks.get(index, {})
        data = mark.get('result')
        if step['op'] not in ('read', 'web') or mark.get('state') != 'done':
            continue
        if not isinstance(data, dict) or data.get('error'):
            continue
        name = display_path(data.get('source') or step['path'])
        web = step['op'] == 'web' or step.get('tool') == 'edge'
        text = lines(data)
        keys = []
        for i, line in enumerate(text, 1):
            key = str(step.get('ref', '')) + '-' + str(i)
            if key in refs and line.strip():
                keys.append(key + '  ' + line)
        if agreement:
            # Build the display from the verified label and literal only.
            # A Markdown row can include several unrelated fields.
            fields = rows.get(name, {}).get('fields', [])
            keys = [fields[0]['name'] + '：' + literal] if literal and len(fields) == 1 else []
        elif name in rows:
            keys=[text[f['line']-1] for f in rows[name]['fields']]
        excerpt = '\n'.join(keys if agreement else (keys or text)).strip()
        title = '' if agreement else str(data.get('title', ''))[:150]
        out.append(dict(step=index, path=name, web=web, title=title,
                        cited=bool(keys), excerpt=excerpt[:1200], clipped=len(excerpt)>1200 or bool(data.get('clipped'))))
        if name in rows:
            out[-1].update(project56=rows[name],title='')
    if rows:
        out.sort(key=lambda item:item['project56']['row'])
    return out


def preview(root, name):
    from agent import safe, listing
    from office_tools import FORMATS, inspect_document
    if not isinstance(name, str) or name not in listing(root) or name.endswith('/'):
        raise PanelError('missing')
    p = safe(root, name, True)
    if p.suffix.lower() in FORMATS:
        doc = inspect_document(p)
        text = '\n'.join(lines(doc))
        clipped = doc.get('clipped') or doc.get('more_sheets') or any(s.get('clipped') for s in doc.get('sheets', []))
    else:
        # HTML is displayed as inert text, never loaded by a browser.
        with p.open('rb') as stream:
            raw = stream.read(32769)
        text = raw.decode('utf-8-sig', 'replace')
        clipped = len(raw) > 32768
    return dict(text=text[:12000], clipped=bool(clipped or len(text)>12000))


class PanelError(Exception):
    pass


def git_executable():
    # GUI launches need not inherit a terminal's PATH.
    for folder in os.get_exec_path():
        if folder and Path(folder).is_absolute():
            found = shutil.which('git', path=folder)
            if found and Path(found).suffix.lower() in ('.exe', ''):
                return found
    if os.name == 'nt':
        import winreg
        programs = Path(os.environ['ProgramFiles'])
        for base in (programs, Path(os.environ['LOCALAPPDATA'])/'Programs'):
            candidate = base/'Git'/'cmd'/'git.exe'
            if candidate.is_file():
                return str(candidate)
        # A registered local Codex runtime may provide Git even without a standalone install.
        try:
            key = r'Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as reg:
                names = [winreg.EnumKey(reg, i) for i in range(winreg.QueryInfoKey(reg)[0])]
            for name in sorted(names, reverse=True):
                if re.fullmatch(r'OpenAI\.CodexPrimaryRuntime\.[\w.-]+__3k8sg7r9htsxt', name):
                    candidate = programs/'WindowsApps'/name/'dependencies/native/git/cmd/git.exe'
                    if candidate.is_file():
                        return str(candidate)
        except OSError:
            pass
    raise PanelError('nogit')


def regular(p):
    info = p.lstat()
    return not (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def repo_root(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 1024:
        raise PanelError('repo')
    p = Path(value)
    if not p.is_absolute() or '..' in p.parts or value.startswith(('\\', '//')):
        raise PanelError('repo')
    if os.name == 'nt':
        import ctypes
        if not re.fullmatch('[A-Za-z]:', p.drive) or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (2, 3, 6):
            raise PanelError('repo')
    if any(not regular(d) for d in (*reversed(p.parents), p)) or not (p/'.git').is_dir() or not regular(p/'.git'):
        raise PanelError('repo')
    return p


class Repository:
    """The renderer can choose a repository and an existing row, never a command."""
    def __init__(self, path):
        try:
            self.root = repo_root(path)
        except (OSError, ValueError):
            raise PanelError('repo')
        self.git = git_executable()
        self.env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
        self.env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS='0',
                        GIT_TERMINAL_PROMPT='0', GIT_ALLOW_PROTOCOL='', GIT_NO_LAZY_FETCH='1',
                        GIT_LITERAL_PATHSPECS='1', GIT_NO_REPLACE_OBJECTS='1', LC_ALL='C')
        self.changes = []
        self.history = []

    def call(self, *args, limit=1024*1024, codes=(0,)):
        cmd = [self.git, '--no-pager', '--git-dir='+str(self.root/'.git'), '--work-tree='+str(self.root),
               '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath='+os.devnull,
               '-c', 'core.untrackedCache=false', '-c', 'color.ui=false', '-c', 'core.quotePath=false',
               '-c', 'log.showSignature=false', *args]
        with subprocess.Popen(cmd, cwd=self.root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=self.env,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as child:
            timer = threading.Timer(7, child.kill)
            timer.daemon = True
            timer.start()
            try:
                raw = child.stdout.read(limit+1)
                if len(raw) > limit:
                    child.kill()
                    if limit != 64000:
                        raise PanelError('large')
                    return raw[:limit].decode('utf8', 'replace') + '\n…'
                if child.wait() not in codes:
                    raise PanelError('git')
                return raw.decode('utf8', 'replace')
            finally:
                timer.cancel()

    def guard(self):
        repo_root(str(self.root))
        # Status can run clean/process filters. Do not invoke repository-provided helpers.
        if self.call('config', '--includes', '--name-only', '--get-regexp',
                     r'^filter\..*\.(clean|process)$', codes=(0, 1)):
            raise PanelError('filters')

    def status(self):
        self.guard()
        data = self.call('status', '--porcelain=v1', '-z', '--no-renames',
                         '--ignore-submodules=all', '--untracked-files=all')
        branch = self.call('symbolic-ref', '-q', '--short', 'HEAD', codes=(0, 1)).strip()
        changes = []
        for row in data.split('\0'):
            if not row:
                continue
            x, y, name = row[0], row[1], row[3:]
            if row[:2] == '??':
                changes.append(dict(path=name, part='new', code='?'))
            elif row[:2] in ('DD','AU','UD','UA','DU','AA','UU'):
                changes.append(dict(path=name, part='conflict', code='U'))
            else:
                if y != ' ':
                    changes.append(dict(path=name, part='work', code=y))
                if x != ' ':
                    changes.append(dict(path=name, part='index', code=x))
        changes.sort(key=lambda row: (row['part']=='index', row['path'].casefold()))
        self.changes = changes[:1000]
        self.history = []
        if self.call('rev-parse', '-q', '--verify', 'HEAD', codes=(0, 1)).strip():
            log = self.call('log', '-12', '--no-show-signature', '--format=%H%x00%as%x00%s', '-z', 'HEAD', '--')
            it = iter(log.split('\0'))
            for oid, date, subject in zip(it,it,it):
                if re.fullmatch(r'[a-f0-9]{40,64}', oid):
                    self.history.append(dict(oid=oid, date=date, subject=subject[:250]))
        return dict(branch=branch or 'HEAD', root=str(self.root), changes=self.changes,
                    history=self.history, limited=len(changes)>len(self.changes))

    def diff(self, kind, index):
        entries = self.history if kind=='commit' else self.changes
        if type(index) is not int or not 0 <= index < len(entries):
            raise PanelError('stale')
        self.guard()
        entry = entries[index]
        flags = ['--no-ext-diff', '--no-textconv', '--no-renames', '--ignore-submodules=all', '--no-color']
        if kind == 'commit':
            text = self.call('show', '--format=', '--no-show-signature', *flags, entry['oid'], '--', limit=64000)
        elif entry['part'] == 'new':
            path = self.root / entry['path']
            if not path.is_relative_to(self.root) or '..' in path.parts:
                raise PanelError('missing')
            part = self.root
            for piece in path.relative_to(self.root).parts:
                part = part/piece
                if not regular(part):
                    raise PanelError('missing')
            if not path.is_file() or path.stat().st_nlink != 1:
                raise PanelError('missing')
            with path.open('rb') as f:
                raw = f.read(32001)
            if b'\0' in raw:
                raise PanelError('binary')
            text = '\n'.join('+' + v for v in raw[:32000].decode('utf8', 'replace').splitlines())
            if len(raw)>32000:
                text += '\n…'
        else:
            if entry['part']=='index':
                flags.append('--cached')
            text = self.call('diff', *flags, '--', entry['path'], limit=64000)
        return dict(text=text, clipped=text.endswith('\n…'))


class Panels:
    """One background reader per Fold instance. Old requests cannot replace newer views."""
    def __init__(self, root, send):
        self.root = root
        self.send = send
        self.repo = None
        self.pending = queue.Queue(1)
        self.worker = None

    def submit(self, m):
        if type(m.get('request')) is not int:
            return
        if self.worker is None:
            self.worker = threading.Thread(target=self.run, daemon=True, name='Fold panels')
            self.worker.start()
        try:
            self.pending.get_nowait()
        except queue.Empty:
            pass
        self.pending.put_nowait(m)

    def handle(self, m):
        cmd = m.get('cmd')
        if cmd == 'preview':
            return preview(self.root, m.get('name'))
        if cmd == 'status':
            self.repo = None
            repo = Repository(m.get('root') or str(self.root))
            view = repo.status()
            self.repo = repo
            return view
        if cmd in ('diff','commit') and self.repo and m.get('root') == str(self.repo.root):
            return self.repo.diff(cmd, m.get('index'))
        raise PanelError('stale')

    def run(self):
        while True:
            m = self.pending.get()
            try:
                response = self.handle(m)
            except PanelError as error:
                response = dict(error=str(error))
            except Exception:
                response = dict(error='missing' if m.get('cmd')=='preview' else 'git')
            self.send('panels47', request=m['request'], **response)
