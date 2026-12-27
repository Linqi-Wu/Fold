"""Per-chat recall policy. Only text can enter recall. No tools or agent grants."""
import re
import time
import unicodedata

LAYERS = ('working', 'episode', 'project', 'preference', 'skill')
SCOPE = {'chat':'working','project':'project','preference':'preference','skill':'skill'}
LIFETIMES = {'always':0, 'hour':3600, 'day':86400, 'week':604800, 'month':2592000}
SCHEMA = """
CREATE TABLE IF NOT EXISTS layers93(
 chat TEXT PRIMARY KEY REFERENCES chats(id) ON DELETE CASCADE,
 project TEXT NOT NULL, mask INTEGER NOT NULL CHECK(mask BETWEEN 0 AND 31),
 revision INTEGER NOT NULL CHECK(revision>0));
CREATE TABLE IF NOT EXISTS deadlines93(
 seq INTEGER PRIMARY KEY REFERENCES notes48(seq) ON DELETE CASCADE,
 deadline INTEGER NOT NULL CHECK(deadline>0));
CREATE INDEX IF NOT EXISTS expires93 ON deadlines93(deadline);
CREATE INDEX IF NOT EXISTS source93 ON links48(src);
CREATE INDEX IF NOT EXISTS target93 ON links48(dest);
"""


def require(ok):
    if not ok:
        raise ValueError('分层记忆已变化或输入无效，请刷新后重新核对。')


def enabled(mask, name):
    return bool(mask & (1 << LAYERS.index(name)))


def group(value):
    from memory48 import valid
    require(type(value) is str and len(value)<=40)
    name = unicodedata.normalize('NFC',value.strip())
    require(not name or valid(name) and re.fullmatch(r'[\w .-]{1,40}',name))
    return name


class Layers:
    def __init__(self, memory):
        self.memory = memory
        self.db = memory.db
        self.db.executescript(SCHEMA)

    def settings(self,sid):
        row = self.db.execute('SELECT project,mask,revision FROM layers93 WHERE chat=?',(sid,)).fetchone()
        return tuple(row) if row else ('',31,0)

    def expire(self):
        # Expiration is checked on use, including after a restart. Keep the transcript,
        # but never let an expired note return through recent turns or a derived reply.
        rows = self.db.execute("""SELECT d.seq,t.chat FROM deadlines93 d JOIN turns t ON t.seq=d.seq
            JOIN chats c ON c.id=t.chat WHERE c.root=? AND d.deadline<=?""",
            (self.memory.a.root,int(time.time()))).fetchall()
        for seq,sid in rows:
            self.memory.invalidate(sid,seq)
            self.db.execute('INSERT OR IGNORE INTO omit48 VALUES(?)',(seq,))
            self.db.execute('DELETE FROM notes48 WHERE seq=?',(seq,))

    def deadline(self,seq,duration):
        if duration=='keep':
            row = self.db.execute('SELECT deadline FROM deadlines93 WHERE seq=?',(seq,)).fetchone()
            return row[0] if row else 0
        require(type(duration) is str and duration in LIFETIMES)
        seconds = LIFETIMES[duration]
        return int(time.time())+seconds if seconds else 0

    def configure(self,sid,m):
        require(not set(m)-{'action','cmd','id','serial','project','revision','enabled'})
        old,mask,rev = self.settings(sid)
        require(type(m.get('revision')) is int and rev==m['revision'])
        name = group(m.get('project'))
        flags = m.get('enabled')
        require(type(flags) is dict and set(flags)==set(LAYERS) and all(type(v) is bool for v in flags.values()))
        new = sum(int(flags[k])<<i for i,k in enumerate(LAYERS))
        if old==name and mask==new:
            return
        owned = self.db.execute("""SELECT n.seq,n.scope FROM notes48 n JOIN turns t ON t.seq=n.seq
                                  WHERE t.chat=?""",(sid,)).fetchall()
        # A project switch must never publish existing notes into another group.
        if old!=name:
            require(not any(s in ('project','skill') for _,s in owned))
        removed = mask & ~new
        if old!=name or removed:
            # Invalidate replies relying on disabled sources, including chained answers.
            for seq,scope in owned:
                if enabled(removed,SCOPE[scope]):
                    self.memory.invalidate(sid,seq)
            kinds = set()
            if old!=name:
                kinds.update(('project','skill','once'))
            for i,items in enumerate((('recent','chat'),('match','answer','once','summary'),('project',),
                                      ('preference',),('skill',))):
                if removed & (1<<i):
                    kinds.update(items)
            if kinds:
                params = ','.join('?' for _ in kinds)
                self.db.execute("""WITH RECURSIVE affected(id) AS (
                    SELECT l.dest FROM links48 l JOIN turns t ON l.dest=t.seq
                    WHERE t.chat=? AND l.kind IN ("""+params+""")
                    UNION SELECT l.dest FROM links48 l JOIN affected a ON l.src=a.id)
                    INSERT OR IGNORE INTO stale48 SELECT id FROM affected""",(sid,*kinds))
        self.db.execute('INSERT OR REPLACE INTO layers93 VALUES(?,?,?,?)',(sid,name,new,rev+1))

    def can_quote(self,sid,source):
        name,mask,_ = self.settings(sid)
        other,source_mask,_ = self.settings(source)
        return name==other and enabled(mask,'episode') and enabled(source_mask,'episode')

    def notes(self,sid,manage=False):
        from memory48 import valid
        group_name,mask,_ = self.settings(sid)
        result=[]
        rows=self.db.execute("""SELECT n.*,t.chat,t.stamp,coalesce(p.mask,31) AS source_mask,
            coalesce(p.project,'') AS project_name,coalesce(d.deadline,0) AS expires
            FROM notes48 n JOIN turns t ON t.seq=n.seq JOIN chats c ON c.id=t.chat
            LEFT JOIN layers93 p ON p.chat=t.chat LEFT JOIN deadlines93 d ON d.seq=t.seq
            WHERE c.root=? AND (t.chat=? OR n.scope='preference' OR
                (n.scope IN ('project','skill') AND coalesce(p.project,'')=?))
            AND NOT EXISTS(SELECT 1 FROM pause48 WHERE chat=t.chat)
            AND NOT EXISTS(SELECT 1 FROM omit48 WHERE seq=t.seq) ORDER BY n.seq DESC""",
            (self.memory.a.root,sid,group_name))
        for row in rows:
            r=dict(row)
            layer=SCOPE[r['scope']]
            source_mask=r.pop('source_mask')
            available=enabled(mask,layer) and enabled(source_mask,layer)
            r.pop('project_name')
            if (available or manage and r['chat']==sid) and valid(r['label']+' '+r['value']):
                r['active']=available
                result.append(r)
        return result

    def conflict(self,sid,seq,scope,label):
        name=self.settings(sid)[0]
        for row in self.db.execute("""SELECT n.label,n.scope,t.chat,coalesce(l.project,'')
                FROM notes48 n JOIN turns t ON n.seq=t.seq JOIN chats c ON t.chat=c.id
                LEFT JOIN layers93 l ON l.chat=t.chat WHERE c.root=? AND n.seq!=?""",
                (self.memory.a.root,seq)):
            other,kind,source,project=row
            if other.casefold()!=label.strip().casefold():
                continue
            if source==sid or ('chat' not in (kind,scope) and
                    ('preference' in (kind,scope) or name==project)):
                return True
        return False

    def partition(self,sid,rows):
        _,mask,_=self.settings(sid)
        recent=rows[:6] if enabled(mask,'working') else []
        older=rows[6:] if enabled(mask,'episode') else []
        return recent+older,len(recent)

    def info(self,sid,raw,notes):
        project,mask,rev=self.settings(sid)
        counts=dict.fromkeys(LAYERS,0)
        counts['working']=min(6,len(raw))
        counts['episode']=max(0,len(raw)-6)
        for n in notes:
            counts[SCOPE[n['scope']]]+=1
        return dict(project=project,revision=rev,enabled={k:enabled(mask,k) for k in LAYERS},
                    counts=counts,locked=any(n['local'] and n['scope'] in ('project','skill') for n in notes))
