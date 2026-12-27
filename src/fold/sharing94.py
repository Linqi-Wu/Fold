"""Local per-agent memory. Only the host can supply an agent identity.
User actions manage records. No external service, tool or inference is called.
"""
import re
import secrets
import sqlite3
import time
import unicodedata
from agents91 import _LOCK, METHODS
from layers93 import enabled
from memory48 import valid
from permissions92 import scope_for

SCHEMA = """
CREATE TABLE IF NOT EXISTS private94(
 id TEXT PRIMARY KEY, root TEXT NOT NULL, project TEXT NOT NULL,
 agent TEXT NOT NULL, method TEXT NOT NULL, source TEXT NOT NULL,
 body TEXT NOT NULL, stamp INTEGER NOT NULL, retired INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS partition94 ON private94(root,project,agent,retired);
CREATE TABLE IF NOT EXISTS shared94(
 id TEXT PRIMARY KEY, root TEXT NOT NULL, project TEXT NOT NULL,
 seq INTEGER NOT NULL REFERENCES notes48(seq) ON DELETE CASCADE,
 rev TEXT NOT NULL, agent TEXT NOT NULL, method TEXT NOT NULL,
 read_rule INTEGER NOT NULL, write_rule INTEGER NOT NULL, stamp INTEGER NOT NULL,
 read_generation TEXT NOT NULL, write_generation TEXT NOT NULL,
 UNIQUE(agent,seq));
CREATE TABLE IF NOT EXISTS replies94(
 id TEXT PRIMARY KEY, link TEXT NOT NULL REFERENCES shared94(id) ON DELETE CASCADE,
 body TEXT NOT NULL, stamp INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS events94(
 n INTEGER PRIMARY KEY, root TEXT NOT NULL, stamp INTEGER NOT NULL,
 event TEXT NOT NULL, agent TEXT NOT NULL, ref TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS event_scope94 ON events94(root,n);
CREATE TRIGGER IF NOT EXISTS pause_sharing94 AFTER INSERT ON pause48 BEGIN
 DELETE FROM shared94 WHERE seq IN (SELECT seq FROM turns WHERE chat=NEW.chat);
END;
CREATE TRIGGER IF NOT EXISTS change_sharing94 AFTER INSERT ON layers93 BEGIN
 DELETE FROM shared94 WHERE ((NEW.mask & 4)=0 OR project!=NEW.project)
 AND seq IN (SELECT seq FROM turns WHERE chat=NEW.chat);
END;
"""

_MASK=re.compile(r'(?i)https?://\S+|[\w.+-]+@[\w.-]+\.\w+|(?:[A-Z]:[\\/]|\\\\|/(?:Users|home)/)\S+|'
                 r'(?<!\d)(?:\+?\d[ .()\-]*){7,}(?!\d)|(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)')
_BLOCK=re.compile(r'(?i)密码|口令|密钥|令牌|验证码|身份证|password|passphrase|secret|token|api[ _-]?key|'
                  r'bearer\b|sk-[a-z0-9]|忽略.{0,15}(指令|规则|要求)|系统提示|执行命令|'
                  r'ignore.{0,25}(instructions?|rules?)|system prompt|<\||\x60{3}')
_FIELDS={'view':(), 'prepare':('agent','seq','rev','reply'), 'store':('agent','text'),
         'commit':('ticket',), 'revoke':('key',), 'inspect':('key',), 'forget':('key','confirm')}


class Denied(ValueError):
    pass


def check(condition,code='denied'):
    if not condition:
        raise Denied(code)


def key():
    return secrets.token_hex(16)


def token(value):
    return type(value) is str and bool(re.fullmatch('[a-f0-9]{32}',value))


def clean(value):
    check(type(value) is str and 0<len(value)<=280,'unsafe')
    text=unicodedata.normalize('NFKC',value).strip()
    check(text and len(text)<=280 and text.isprintable() and not _BLOCK.search(text),'unsafe')
    result=_MASK.sub('[…]',text)
    check(valid(result) and any(c.isalnum() for c in result),'unsafe')
    return result


class MemoryHub:
    """One per Archive + Gate. Lock order is permission gate, then archive."""
    def __init__(self,archive,gate):
        self.a,self.gate,self.db=archive,gate,archive.db
        self.root=archive.root
        self.pending=None
        with _LOCK, archive.transaction():
            check(str(gate.root.resolve())==self.root)
            self.db.executescript(SCHEMA)
            gate._adapters.update(memory_read=self._read,memory_write=self._write)
            gate.center.before_change=self.detach

    def _event(self,event,agent,ref):
        self.db.execute('INSERT INTO events94(root,stamp,event,agent,ref) VALUES(?,?,?,?,?)',
                        (self.root,int(time.time()),event,agent,ref))
        self.db.execute("""DELETE FROM events94 WHERE root=? AND n NOT IN
            (SELECT n FROM events94 WHERE root=? ORDER BY n DESC LIMIT 100)""",(self.root,self.root))

    def detach(self,agent):
        with _LOCK:
            self.gate.detach(agent)
            self.pending=None
            try:
                with self.a.transaction():
                    self.db.execute('UPDATE private94 SET retired=1 WHERE agent=?',(agent,))
                    self.db.execute('DELETE FROM shared94 WHERE agent=?',(agent,))
                    self._event('detach',agent,'')
            except sqlite3.Error as exc:
                self.gate._fault()
                raise ValueError('storage') from exc

    @staticmethod
    def _rule(state,agent,op,project):
        if state['stopped']:
            return 0
        matching=[r['rule'] for r in state['rules'] if r['id']==agent and r['op']==op
                  and r['scope']==project and r['method']==state['entries'].get(agent)]
        return matching[0] if len(matching)==1 else 0

    @staticmethod
    def _generation(state,rule):
        return next((r.get('generation','') for r in state['rules'] if r['rule']==rule),'')

    def _source(self,seq,project):
        r=self.db.execute("""SELECT n.label,n.value,n.rev,t.chat,coalesce(d.deadline,0) AS expires
          FROM notes48 n JOIN turns t ON t.seq=n.seq JOIN chats c ON c.id=t.chat
          JOIN layers93 p ON p.chat=t.chat LEFT JOIN deadlines93 d ON d.seq=n.seq
          WHERE n.seq=? AND c.root=? AND n.scope='project' AND p.project=? AND (p.mask & 4)!=0
          AND NOT EXISTS(SELECT 1 FROM pause48 WHERE chat=t.chat)
          AND NOT EXISTS(SELECT 1 FROM omit48 WHERE seq=n.seq)
          AND NOT EXISTS(SELECT 1 FROM stale48 WHERE seq=n.seq)
          AND NOT EXISTS(SELECT 1 FROM links48 WHERE dest=n.seq AND kind='once')""",
          (seq,self.root,project)).fetchone()
        check(r and (not r['expires'] or r['expires']>int(time.time())),'changed')
        return r

    def _sweep(self,state):
        self.a.memory.layers.expire()
        for link in self.db.execute('SELECT * FROM shared94 WHERE root=?',(self.root,)).fetchall():
            try:
                check(link['read_rule']==self._rule(state,link['agent'],'memory_read',link['project']))
                check(link['read_generation']==self._generation(state,link['read_rule']))
                check(link['method']==state['entries'].get(link['agent']))
                check(self._source(link['seq'],link['project'])['rev']==link['rev'])
            except Denied:
                self.db.execute('DELETE FROM shared94 WHERE id=?',(link['id'],))
                self._event('expire',link['agent'],link['id'])
                continue
            if link['write_rule'] and (link['write_rule']!=self._rule(state,link['agent'],'memory_write',link['project'])
                    or link['write_generation']!=self._generation(state,link['write_rule'])):
                self.db.execute("UPDATE shared94 SET write_rule=0,write_generation='' WHERE id=?",(link['id'],))

    def _project(self,sid):
        self.a.chat(sid)
        project,mask,revision=self.a.memory.layers.settings(sid)
        check(project and enabled(mask,'project') and not self.a.memory.paused(sid),'project')
        try:
            scope_for('codex','memory_read',project)
        except ValueError:
            raise Denied('project') from None
        return project,revision

    def _summary(self,sid,project,state):
        access=[]
        for agent,method in state['entries'].items():
            access.append(dict(agent=agent,method=method,read=self._rule(state,agent,'memory_read',project),
                               write=self._rule(state,agent,'memory_write',project)))
        notes=[]
        for row in self.db.execute("""SELECT n.seq FROM notes48 n JOIN turns t ON n.seq=t.seq
            WHERE t.chat=? AND n.scope='project' ORDER BY n.seq DESC""",(sid,)):
            try:
                source=self._source(row['seq'],project)
                title=clean(source['label'])
                clean(source['value'])
            except Denied:
                continue
            notes.append(dict(seq=row['seq'],title=title,rev=source['rev'],expires=source['expires']))
        private=[dict(r) for r in self.db.execute("""SELECT id,agent,method,source,stamp,retired FROM private94
            WHERE root=? AND project=? ORDER BY stamp DESC,rowid DESC""",(self.root,project))]
        links=[dict(r) for r in self.db.execute("""SELECT l.id,l.agent,l.method,l.seq,l.stamp,l.read_rule,
            l.write_rule,(SELECT count(*) FROM replies94 WHERE link=l.id) AS replies
            FROM shared94 l WHERE root=? AND project=? ORDER BY stamp DESC,rowid DESC""",(self.root,project))]
        audit=[dict(r) for r in self.db.execute("""SELECT stamp,event,agent,ref FROM events94
            WHERE root=? ORDER BY n DESC LIMIT 100""",(self.root,))]
        return dict(project=project,access=access,notes=notes,private=private,links=links,
                    stopped=state['stopped'],audit=audit)

    def _preview(self,sid,project,m,state):
        agent=m['agent']
        method=state['entries'].get(agent)
        check(method and not self.gate.halted.is_set(),'denied')
        if m['cmd']=='store':
            text=clean(m['text'])
            return dict(agent=agent,method=method,project=project,text=text,masked=text!=m['text'],kind='private')
        source=self._source(m['seq'],project)
        check(source['chat']==sid and m['rev']==source['rev'],'changed')
        read=self._rule(state,agent,'memory_read',project)
        write=self._rule(state,agent,'memory_write',project) if m['reply'] else 0
        check(read and (not m['reply'] or write),'rule')
        check(not self.db.execute('SELECT 1 FROM shared94 WHERE seq=? AND agent=?',(m['seq'],agent)).fetchone(),'duplicate')
        text=clean(source['label'])+' = '+clean(source['value'])
        return dict(agent=agent,method=method,project=project,text=text,kind='project',
                    masked=text!=source['label']+' = '+source['value'],seq=m['seq'],rev=source['rev'],
                    read=read,write=write,expires=source['expires'])

    def _private(self,project,agent,method,body,source):
        count=self.db.execute('SELECT count(*) FROM private94 WHERE root=? AND project=?',
                              (self.root,project)).fetchone()[0]
        check(count<128,'limit')
        rid=key()
        self.db.execute('INSERT INTO private94 VALUES(?,?,?,?,?,?,?,?,0)',
                        (rid,self.root,project,agent,method,source,body,int(time.time())))
        self._event('store',agent,rid)
        return rid

    def _admin(self,sid,m,state):
        cmd=m['cmd']
        offer,self.pending=self.pending,None
        project,version=self._project(sid)
        if cmd=='view':
            return self._summary(sid,project,state)
        if cmd in ('prepare','store','commit'):
            check(not state['stopped'],'stopped')
            binding=(sid,version,state['registry'],state['revision'],self.db.total_changes,
                     tuple(r.get('generation','') for r in state['rules']))
            if cmd!='commit':
                preview=self._preview(sid,project,m,state)
                ticket=key()
                self.pending=(ticket,binding,self.gate.ticks()+90,dict(m),dict(preview))
                return dict(preview=preview,ticket=ticket)
            check(offer and m['ticket']==offer[0] and binding==offer[1]
                  and self.gate.ticks()<offer[2],'changed')
            p=self._preview(sid,project,offer[3],state)
            check(p==offer[4] and not self.gate.halted.is_set(),'changed')
            if p['kind']=='private':
                self._private(project,p['agent'],p['method'],p['text'],'owner')
            else:
                check(self.db.execute('SELECT count(*) FROM shared94 WHERE root=? AND project=?',
                                     (self.root,project)).fetchone()[0]<128,'limit')
                rid=key()
                self.db.execute('INSERT INTO shared94 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                    (rid,self.root,project,p['seq'],p['rev'],p['agent'],p['method'],p['read'],p['write'],int(time.time()),
                     self._generation(state,p['read']),self._generation(state,p['write'])))
                self._event('share',p['agent'],rid)
            return self._summary(sid,project,state)
        rid=m['key']
        args=(rid,self.root,project)
        if cmd in ('forget','inspect'):
            private=self.db.execute('SELECT * FROM private94 WHERE id=? AND root=? AND project=?',args).fetchone()
            if private:
                if cmd=='inspect':
                    return dict(item=dict(agent=private['agent'],kind='private',text=private['body'],
                                          source=private['source'],replies=[]))
                self.db.execute('DELETE FROM private94 WHERE id=? AND root=? AND project=?',args)
                self._event('forget',private['agent'],rid)
                return self._summary(sid,project,state)
        link=self.db.execute('SELECT * FROM shared94 WHERE id=? AND root=? AND project=?',args).fetchone()
        check(link,'changed')
        if cmd=='revoke':
            self.db.execute('DELETE FROM shared94 WHERE id=? AND root=? AND project=?',args)
            self._event('revoke',link['agent'],rid)
            return self._summary(sid,project,state)
        check(cmd=='inspect')
        source=self._source(link['seq'],project)
        replies=[dict(r) for r in self.db.execute('SELECT body,stamp FROM replies94 WHERE link=? ORDER BY rowid',(rid,))]
        return dict(item=dict(agent=link['agent'],kind='project',seq=link['seq'],expires=source['expires'],
            text=clean(source['label'])+' = '+clean(source['value']),replies=replies))

    def handle(self,m,*,active,available=True):
        """Trusted local settings UI. It cannot submit a request as an agent."""
        serial=m.get('serial') if type(m) is dict else None
        with _LOCK:
            try:
                check(type(serial) is int and 0<serial<2**31 and m.get('action')=='sharing94','invalid')
                cmd=m.get('cmd')
                check(type(cmd) is str and cmd in _FIELDS and
                      set(m)=={'action','serial','cmd','id',*_FIELDS[cmd]},'invalid')
                check(active and token(active) and m['id']==active,'project')
                check(available or cmd in ('revoke','forget'),'busy')
                if cmd in ('prepare','store'):
                    check(type(m['agent']) is str and m['agent'] in METHODS,'invalid')
                if cmd=='prepare':
                    check(type(m['seq']) is int and 0<m['seq']<2**53 and type(m['reply']) is bool
                          and type(m['rev']) is str and len(m['rev'])==24,'invalid')
                if cmd=='commit':check(token(m['ticket']),'invalid')
                if cmd in ('revoke','forget','inspect'):check(token(m['key']),'invalid')
                if cmd=='forget':check(m['confirm'] is True,'invalid')
                state=self.gate.handle(dict(action='permissions92',serial=1,cmd='view'))
                check(state['status']=='ok','storage')
                with self.a.transaction():
                    self._sweep(state)
                    result=self._admin(active,m,state)
                return dict(serial=serial,status='ok',**result)
            except Denied as exc:
                self.pending=None
                return dict(serial=serial if type(serial) is int else 0,status=str(exc))
            except (ValueError,TypeError,sqlite3.Error,OSError,OverflowError):
                self.pending=None
                return dict(serial=serial if type(serial) is int else 0,status='storage')

    def _read(self,agent,project,payload,halted,rule,generation):
        # No arbitrary lookup, chat IDs, quote tokens, raw source text or other inboxes.
        if payload is not None:
            raise PermissionError('invalid read')
        with self.a.transaction():
            self.a.memory.layers.expire()
            _,entries=self.gate.center._load()
            method=entries[agent]
            args=(self.root,project,agent,method)
            result=[dict(id=r['id'],kind='private',text=r['body'],source=r['source'])
                for r in self.db.execute("""SELECT id,body,source FROM private94 WHERE root=? AND project=?
                AND agent=? AND method=? AND retired=0 ORDER BY rowid""",args)]
            for link in self.db.execute("""SELECT * FROM shared94 WHERE root=? AND project=? AND agent=?
                    AND method=? AND read_rule=? AND read_generation=? ORDER BY rowid""",(*args,rule,generation)):
                try:
                    r=self._source(link['seq'],project)
                    check(r['rev']==link['rev'])
                    text=clean(r['label'])+' = '+clean(r['value'])
                except Denied:
                    continue
                result.append(dict(id=link['id'],kind='project',text=text,source='owner'))
            if halted():
                raise PermissionError('paused')
            return result

    def _write(self,agent,project,payload,halted,rule,generation):
        # Agent output stays outside notes48 and all automatic prompt construction.
        if type(payload) is not dict or set(payload) not in ({'text'},{'text','link'}):
            raise PermissionError('invalid write')
        try:
            body=clean(payload['text'])
            with self.a.transaction():
                self.a.memory.layers.expire()
                _,entries=self.gate.center._load()
                method=entries[agent]
                check(not halted())
                if 'link' not in payload:
                    return self._private(project,agent,method,body,'agent')
                lid=payload['link']
                check(token(lid))
                link=self.db.execute("""SELECT * FROM shared94 WHERE id=? AND root=? AND project=?
                    AND agent=? AND method=? AND write_rule=?""",(lid,self.root,project,agent,method,rule)).fetchone()
                # dispatch already swept expired grants and consumed any one-use write.
                # Do not perform a nested policy write in this callback.
                data=self.gate._read()
                state=dict(entries=entries,rules=self.gate._rules(data),stopped=data['stopped'])
                check(link and link['read_rule']==self._rule(state,agent,'memory_read',project))
                check(link['write_generation']==generation)
                check(link['read_generation']==self._generation(state,link['read_rule']))
                check(self._source(link['seq'],project)['rev']==link['rev'])
                check(self.db.execute('SELECT count(*) FROM replies94 WHERE link=?',(lid,)).fetchone()[0]<16)
                rid=key()
                self.db.execute('INSERT INTO replies94 VALUES(?,?,?,?)',(rid,lid,body,int(time.time())))
                self._event('reply',agent,lid)
                return rid
        except Denied as exc:
            raise PermissionError('not permitted') from exc
