"""Local chat history. Only the Windows chat bridge may bind a workflow or Git result."""
from collections import OrderedDict
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
import json
import re
import secrets
import sqlite3
import threading
import time

from panels47 import Panels, sources


def stamp():
    return datetime.now().isoformat(timespec='microseconds')


def check(test):
    if not test:
        raise ValueError('Invalid conversation request')


def queued_chat(m):
    """A queued turn can supply only text and its already acknowledged conversation."""
    check(set(m)=={'action','mode','text','thread47','queued97','after97'}
          and m['action']=='ask' and m['mode']=='chat' and m['queued97'] is True
          and type(m['after97']) is int and 0<=m['after97']<2**53
          and type(m['thread47']) is str
          and (re.fullmatch('[0-9a-f]{32}',m['thread47']) if m['after97'] else m['thread47']==''))
    from center_core import text
    text(m['text'])


def pack(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


class LinkedPanels(Panels):
    """Keep short-lived handles to data actually displayed. Never accept Git output from JS."""
    def __init__(self, root, send):
        super().__init__(root, send)
        self.cache = OrderedDict()
        self.last_status = None
        self.lock = threading.Lock()

    def handle(self, m):
        value = super().handle(m)
        cmd = m['cmd']
        if cmd not in ('status', 'diff', 'commit') or 'request' not in m:
            return value
        record = dict(root=str(self.repo.root), kind=cmd, date=stamp())
        if cmd == 'status':
            record.update(branch=value['branch'], head=value['history'][0]['oid'] if value['history'] else '',
                          changes=value['changes'], limited=value['limited'])
        else:
            entry = (self.repo.history if cmd == 'commit' else self.repo.changes)[m['index']]
            record.update(entry=entry, text=value['text'], clipped=value['clipped'])
        with self.lock:
            if cmd=='status':
                self.last_status = (m['request'], record)
            else:
                self.cache[m['request']] = record
                while len(self.cache)>4:
                    self.cache.popitem(last=False)
        return value

    def saved(self, request, diff=False):
        with self.lock:
            check(type(request) is int)
            item=self.cache.get(request) if diff else (
                self.last_status[1] if self.last_status and request==self.last_status[0] else None)
        check(item is not None and (item['kind']!='status') == diff)
        return item


class Archive:
    """Use a separate file. Never copy a transcript to the task journal, memory or training data."""
    def __init__(self, root, folder):
        from journal import checked_workspace,database_path
        self.root=str(checked_workspace(root).resolve())
        self.path=database_path(folder,'conversations47.sqlite3')
        self.lock=threading.RLock()
        self.private=[]
        self.ticket=None
        self.pending69=None
        self.db=sqlite3.connect(self.path,timeout=5,check_same_thread=False)
        self.db.row_factory=sqlite3.Row
        try:
            self.db.executescript("""
              PRAGMA foreign_keys=ON;
              PRAGMA secure_delete=ON;
              CREATE TABLE IF NOT EXISTS chats(
                id TEXT PRIMARY KEY, root TEXT NOT NULL, title TEXT NOT NULL,
                created TEXT NOT NULL, modified TEXT NOT NULL, pinned INTEGER NOT NULL DEFAULT 0);
              CREATE INDEX IF NOT EXISTS chat_list ON chats(root,pinned,modified);
              CREATE TABLE IF NOT EXISTS turns(
                seq INTEGER PRIMARY KEY AUTOINCREMENT, chat TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                ask TEXT NOT NULL, reply TEXT NOT NULL, job INTEGER, files TEXT NOT NULL, stamp TEXT NOT NULL);
              CREATE INDEX IF NOT EXISTS chat_order ON turns(chat,seq);
              CREATE INDEX IF NOT EXISTS job_link ON turns(job);
              CREATE TABLE IF NOT EXISTS captures(
                seq INTEGER PRIMARY KEY AUTOINCREMENT, chat TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                kind TEXT NOT NULL, label TEXT NOT NULL, body TEXT NOT NULL, stamp TEXT NOT NULL);
              CREATE INDEX IF NOT EXISTS chat_code ON captures(chat,seq);
            """)
            from memory48 import Memory
            self.memory=Memory(self)
        except Exception:
            self.db.close()
            raise

    @contextmanager
    def transaction(self):
        with self.lock, self.db:
            yield self.db

    def close(self):
        with self.lock:
            self.pending69=None
            self.private.clear()
            self.db.close()

    def chat(self, sid):
        check(isinstance(sid,str) and re.fullmatch('[a-f0-9]{32}',sid))
        row=self.db.execute('SELECT * FROM chats WHERE id=? AND root=?',(sid,self.root)).fetchone()
        check(row is not None)
        return row

    def index(self, query='', offset=0, limit=40):
        check(type(query) is str and len(query)<=160 and type(offset) is int and 0<=offset<2**31)
        with self.transaction() as db:
            query=query.strip()
            rows=db.execute("""SELECT c.id,c.title,c.modified,c.pinned,
                 (SELECT COUNT(*) FROM turns WHERE chat=c.id) AS count
                 FROM chats c WHERE c.root=? AND (?='' OR instr(lower(c.title),lower(?)) OR
                 EXISTS (SELECT 1 FROM turns WHERE chat=c.id AND
                         (instr(lower(ask),lower(?)) OR instr(lower(reply),lower(?)))))
                 ORDER BY c.pinned DESC,c.modified DESC,c.id LIMIT ? OFFSET ?""",
                 (self.root,query,query,query,query,limit+1,offset)).fetchall()
            return dict(items=[dict(r) for r in rows[:limit]],more=len(rows)>limit,offset=offset,query=query)

    def linked(self, job):
        check(type(job) is int and 0<job<2**53)
        with self.transaction() as db:
            row=db.execute("""SELECT t.chat FROM turns t JOIN chats c ON c.id=t.chat
                              WHERE c.root=? AND t.job=? ORDER BY t.seq DESC LIMIT 1""",(self.root,job)).fetchone()
            return row[0] if row else ''

    def context(self,sid):
        """Only successful text pairs from this thread enter model context."""
        if sid=='':return []
        with self.transaction() as db:
            self.chat(sid)
            rows=self.memory.rows(sid)[:6]
            return [dict(role=role,content=row[key]) for row in reversed(rows)
                    for role,key in (('user','ask'),('assistant','reply'))]

    def append(self,sid,question,reply='',job=None,files=(),capture=None,origin=None,refs=()):
        check(isinstance(question,str) and 0<len(question)<=1600)
        check((job is None and isinstance(reply,str) and reply.strip()) or (type(job) is int and job>0))
        now=stamp()
        with self.transaction() as db:
            if sid=='':
                sid=secrets.token_hex(16)
                title=' '.join(question.split())[:48]
                db.execute('INSERT INTO chats VALUES(?,?,?,?,?,0)',(sid,self.root,title,now,now))
                if origin:
                    db.execute('INSERT INTO turns(chat,ask,reply,job,files,stamp) VALUES(?,?,?,?,?,?)',
                               (sid,origin['goal'],'',origin['id'],'[]',now))
            else:
                self.chat(sid)
            dest=db.execute('INSERT INTO turns(chat,ask,reply,job,files,stamp) VALUES(?,?,?,?,?,?)',
                       (sid,question,reply,job,pack(files),now))
            if refs:self.memory.record(dest.lastrowid,refs)
            db.execute('UPDATE chats SET modified=? WHERE id=?',(now,sid))
            if capture:self._capture(sid,capture)
        return sid

    def _capture(self,sid,record):
        data=dict(record)
        date=data.pop('date')
        kind=data['kind']
        entry=data.get('entry',{})
        name=data.get('branch') or entry.get('path') or entry.get('subject') or 'HEAD'
        body=pack(data)
        last=self.db.execute('SELECT body FROM captures WHERE chat=? AND kind=? ORDER BY seq DESC LIMIT 1',
                             (sid,kind)).fetchone()
        if last and last[0]==body:return
        self.db.execute('INSERT INTO captures(chat,kind,label,body,stamp) VALUES(?,?,?,?,?)',
                        (sid,kind,name,body,date))
        self.db.execute('UPDATE chats SET modified=? WHERE id=?',(stamp(),sid))

    def capture(self,sid,record):
        with self.transaction():
            self.chat(sid)
            self._capture(sid,record)

    def code(self,sid,seq):
        check(type(seq) is int and 0<seq<2**53)
        with self.transaction() as db:
            self.chat(sid)
            row=db.execute('SELECT body,stamp FROM captures WHERE chat=? AND seq=?',(sid,seq)).fetchone()
            check(row)
            return dict(json.loads(row[0]),date=row[1])

    def _reuse59(self,sid,turn,files,job,refs):
        """Offer only the last verified read, without touching the live files."""
        from attachments57 import bind
        from semantic43 import MARK
        if (not turn or not job or turn['job']!=job['id'] or job['status']!='done'
                or self.memory.once is not None or self.memory.paused(sid)
                or self.db.execute('SELECT 1 FROM omit48 WHERE seq=?',(turn['seq'],)).fetchone()):
            return
        names=[r['path'] for r in refs]
        if (not 2<=len(names)<=6 or set(names)!=set(job['sources'])
                or not all(r.get('project56') and r['cited'] and not r['web'] for r in refs)
                or any(s['op'] not in ('read','reason','answer') for s in job['steps'])):
            return
        try:
            if (json.loads(files)!=names or
                    bind(turn['ask'],names)!=(job['goal'].split(MARK,1)[0],'')):
                return
        except ValueError:
            return
        # This is a stale-view check, never a substitute for replaying the receipt.
        identity=[self.root,sid,turn['seq'],turn['stamp'],job['id'],job['goal'],
                  [[n,job['sources'][n]] for n in names]]
        return dict(names=names,turn=turn['seq'],job=job['id'],
                    token=sha256(pack(identity).encode()).hexdigest())

    def _validate59(self,w,sid,m):
        from followup59 import validate_selection
        from agent import require
        message='上轮来源不可用，请刷新对话并重新选择。 / Refresh this chat and select the sources again.'
        require(sid and str(w.root)==self.root and m.get('mode','smart')=='smart'
                and m.get('once48') is None and not m.get('temporary47') and not m.get('origin47')
                and m.get('git47') is None and m.get('action')=='ask'
                and type(m['reuse59']) is str and re.fullmatch('[a-f0-9]{64}',m['reuse59']),message)
        self.chat(sid)
        turn=self.db.execute('SELECT * FROM turns WHERE chat=? ORDER BY seq DESC LIMIT 1',(sid,)).fetchone()
        require(turn and turn['job'],message)
        job=w.job(turn['job'])
        refs=sources(job['steps'],w.milestones(job['id']),job,w)
        grant=self._reuse59(sid,turn,turn['files'],job,refs)
        require(grant and secrets.compare_digest(grant['token'],m['reuse59']),message)
        validate_selection(grant['names'],m.get('attachments'))
        return job['id'],{key:job['sources'][key] for key in m['attachments']}

    def view(self,w,sid,before=0):
        check(type(before) is int and 0<=before<2**53 and str(w.root)==self.root)
        with self.transaction() as db:
            chat=self.chat(sid)
            turns=db.execute("""SELECT seq,ask,reply,job,stamp FROM turns WHERE chat=? AND (?=0 OR seq<?)
                              ORDER BY seq DESC LIMIT 51""",(sid,before,before)).fetchall()
            result=dict(id=sid,title=chat['title'],pinned=chat['pinned'],turns=[dict(r) for r in reversed(turns[:50])],
                        older=turns[49]['seq'] if len(turns)>50 else 0)
            # A historical control may bridge exactly one authenticated name
            # prompt. Never use a displayed message to infer that relationship.
            import replay67
            for i,item in enumerate(result['turns']):
                if item['job'] and (i==0 or not result['turns'][i-1]['job']):
                    seq=replay67.retry_sequence(w,db,sid,item)
                    if seq:item['retry75']=seq
            if before:return result
            result['memory48']=self.memory.info(sid,result['turns'])
            links=db.execute('SELECT job,files FROM turns WHERE chat=? ORDER BY seq',(sid,)).fetchall()
            codes=db.execute('SELECT seq,kind,label,stamp FROM captures WHERE chat=? ORDER BY seq DESC',(sid,)).fetchall()
        names={}
        evidence=[]
        jobs=[]
        for row in links:
            for f in json.loads(row['files']):names.setdefault(f,'linked')
            job=row['job']
            if not job or job in jobs:continue
            jobs.append(job)
            try:
                snapshot=w.job(job)
                steps=snapshot['steps']
                marks=w.milestones(job)
            except (KeyError,ValueError):
                continue
            for i,step in enumerate(steps,1):
                if step['op'] not in ('create','web','read') or marks.get(i,{}).get('state')!='done':continue
                name=step['path']
                if '://' in name:continue
                if step['op']=='create':names[name]='output'
                elif names.get(name)!='output':names[name]='read'
            refs=sources(steps,marks,snapshot,w)
            evidence.extend(dict(s,job=job) for s in refs)
            if turns and turns[0]['job']==job:
                with self.transaction():
                    offer=self._reuse59(sid,turns[0],links[-1]['files'],snapshot,refs)
                    if offer:result['reuse59']=offer
        return dict(result,files=[dict(path=k,kind=v) for k,v in names.items()],
                    sources=evidence,jobs=jobs,codes=[dict(r) for r in codes])

    def edit(self,sid,op,m):
        with self.transaction() as db:
            chat=self.chat(sid)
            if op=='rename':
                value=m.get('title')
                check(isinstance(value,str) and 0<len(value.strip())<=80 and all(ord(c)>=32 for c in value))
                db.execute('UPDATE chats SET title=? WHERE id=?',(value.strip(),sid))
            elif op=='pin':
                db.execute('UPDATE chats SET pinned=1-pinned WHERE id=?',(sid,))
            elif op=='confirm':
                self.ticket=(sid,secrets.token_hex(16),time.monotonic()+90,chat['modified'],db.total_changes)
                return dict(ticket=self.ticket[1],title=chat['title'])
            elif op=='remove':
                ticket,self.ticket=self.ticket,None
                check(ticket and ticket[0]==sid and ticket[1]==m.get('ticket') and ticket[2]>=time.monotonic()
                      and ticket[3]==chat['modified'] and ticket[4]==db.total_changes)
                self.memory.invalidate(sid)
                db.execute('DELETE FROM chats WHERE root=? AND id=?',(self.root,sid))
            else:raise ValueError('Unknown command')
        return {}

    def command(self,w,panels,m):
        op=m.get('cmd')
        sid=m.get('id','')
        if op in ('fresh','open','lookup','remove','attach','saveDiff','borrow48'):
            with self.lock:self.pending69=None
        if op in ('layers93','preview93','pause48','omit48','save48','forget48','search48','borrow48','trace48'):
            value=self.memory.command(sid,op,m)
            return value if value is not None else dict(data=self.view(w,sid))
        if op in ('fresh','open','lookup','remove','cancel48'):self.memory.once=None
        if op=='cancel48':return {}
        if op=='browse':return self.index(m.get('query',''),m.get('offset',0))
        if op=='fresh':
            self.private=[]
            return {}
        if op in ('lookup','open'):
            self.private=[]
        if op=='lookup':
            sid=self.linked(m['job'])
            if not sid:return dict(data=None)
        if op in ('open','older','lookup','sync'):
            return dict(data=self.view(w,sid,m.get('before',0) if op=='older' else 0))
        if op=='code':return dict(data=self.code(sid,m['seq']))
        if op in ('attach','saveDiff'):
            self.capture(sid,panels.saved(m['request'],op=='saveDiff'))
            return dict(data=self.view(w,sid))
        value=self.edit(sid,op,m)
        if op in ('rename','pin'):value['data']=self.view(w,sid)
        return value

    def ask(self,c,m,focus,panels,updated):
        c.last_read32=None
        c.route32='unset'
        c.reason33='none'
        c.decision37='none'
        """Bind a task immediately on submission, even if execution later pauses or fails."""
        from agent import listing
        from center_core import text
        from request61 import capability_request
        import pending69
        queued='queued97' in m
        if queued:queued_chat(m)
        with self.lock:
            try:
                question=text(m.get('text'))
                if m.get('mode','smart')!='chat':
                    # Resolve explicit limits before a pending source selection
                    # can open files. Literal bodies never request a source.
                    import permissions32
                    if self.pending69 is not None or 'attachments' in m:
                        permissions32.guard_comparison(question,c,selected=True)
            except ValueError:
                self.pending69=None
                raise
            if queued:
                if self.pending69 is not None or self.memory.once is not None:
                    raise ValueError('请先处理当前对话的待确认内容。 / Resolve the pending question first.')
                if m['thread47']:
                    with self.transaction() as db:
                        last=db.execute('SELECT seq,job FROM turns WHERE chat=? ORDER BY seq DESC LIMIT 1',(m['thread47'],)).fetchone()
                        check(last and last[0]==m['after97'] and not last[1])
            elif pending69.dispatch(self,c,m,focus,updated):
                return ''
        sid=m.get('thread47','')
        private=m.get('temporary47') is True
        token=m.get('once48')
        import inline68
        literal=inline68.request(m)
        if literal:
            question=m['text']
        elif m.get('mode','smart')!='chat':
            import save67,binding61,permissions32
            permissions32.guard_comparison(question,c,selected='attachments' in m)
            plan_text=question if permissions32.handles(m) else binding61.smart_plan(question,m)
            target=save67.parse(plan_text,clarify=m.get('mode','smart')=='smart' and 'attachments' not in m)
            if target:
                import replay67
                with self.lock:
                    job,names=replay67.submit(self,c.w,m,question,target,updated=updated)
                    self.append(sid,question,job=job,files=names)
                focus(job)
                updated(self.view(c.w,sid))
                return ''
        if 'reuse59' in m:
            check(sid and not private and token is None and 'attachments' in m and not m.get('origin47'))
        elif not literal and not private and m.get('mode','smart')=='smart' and 'attachments' not in m:
            # Never expand a contextual reference to everything in the folder.
            import binding61
            from followup59 import parse
            if not permissions32.handles(m):binding61.initial(plan_text)
            if sid and re.search(r'呢[？?。]?$|^(?:please )?(?:what about|how about|and)\b',question,re.I):
                with self.transaction() as db:
                    self.chat(sid)
                    previous=db.execute('SELECT job,files FROM turns WHERE chat=? ORDER BY seq DESC LIMIT 1',(sid,)).fetchone()
                if previous and previous['job'] and parse(question,len(json.loads(previous['files']))):
                    raise binding61.NeedSources('请先选用上轮来源或手动选择文件。 / Select the previous sources or attach files first.')
        if token is not None:check(not private and sid and m.get('mode')=='chat')
        if private:
            self.memory.once=None
            check(sid=='' and m.get('mode')=='chat')
            c.dialog=list(self.private)
            try:
                result=c.perform(m,focus)
                self.private=list(c.dialog[-12:])
                return result
            finally:c.dialog=[]
        self.private=[]
        if sid:
            with self.transaction():self.chat(sid)
        origin=None
        if sid=='' and m.get('origin47'):
            job=m['origin47']
            check(type(job) is int and 0<job<2**53)
            origin=c.w.job(job)
            sid=self.linked(job)
            if sid:
                origin=None
        capture=None
        if m.get('git47') is not None:
            # Only the first message may have a pre-existing, unbound Git view.
            if not m.get('thread47'):capture=panels.saved(m['git47'])
        # Smart-mode examples are not file links. Derive links from the resulting
        # plan instead of enumerating a directory just to archive a question.
        smart=m.get('mode','smart')=='smart'
        intro=capability_request(m)
        names=[] if queued or smart or intro or 'attachments' in m else [f for f in listing(c.w.root) if not f.endswith('/') and
               re.search(r'(?<![\w./\\-])'+re.escape(f)+r'(?![\w./\\-])',question,re.I)]
        saved=False
        def linked_focus(job):
            nonlocal sid,saved
            entry=c.w.job(job)
            files=names
            if 'attachments' in m:
                from attachments57 import roles
                bound=roles(entry['goal'])
                check(bound and set(bound[0])==set(entry['sources']))
                files=bound[0]
            elif smart:
                from planning import referenced
                files=[f for f in entry['sources'] if referenced(f,question)]
            sid=self.append(sid,question,job=job,files=files,capture=capture,origin=origin)
            saved=True
            focus(job)
        c.dialog=[]
        refs=[]
        def resolve(goal,system,window):
            result=self.memory.plan(sid,goal,system,window,token)
            refs.extend(result.pop('refs'))
            # Omitted turns (budget, recall settings) still make this a follow-up.
            result['freshThread']=not sid and not origin and token is None
            return result
        c.recall48=resolve
        try:
            # A local introduction bypasses memory.plan. Expire any unused
            # one-turn grant just as an ordinary chat turn would.
            if intro:self.memory.once=None
            if queued:
                reply=c.chat(question,intro=intro)
            elif 'reuse59' in m:
                with self.lock:
                    reuse=self._validate59(c.w,sid,m)
                    reply=c.perform(m,linked_focus,reuse=reuse)
            else:
                try:
                    reply=c.perform(m,linked_focus)
                except inline68.Occupied:
                    if literal and not saved:
                        with self.lock:pending69.offer_name(self,c,m,updated)
                    raise
            if not saved and reply:
                if smart and c.last_read32 and c.last_read32['reply']==reply:
                    names=list(c.last_read32['sources'])
                sid=self.append(sid,question,reply=reply,files=names,capture=capture,origin=origin,refs=refs)
                saved=True
            # The canonical page already contains the reply. Never send it twice.
            return ''
        finally:
            c.recall48=None
            c.dialog=[]
            if saved:updated(self.view(c.w,sid))
