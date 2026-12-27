"""Local wall-clock queue for the single-instance Windows host. No model or UI calls."""
from datetime import datetime,timedelta
import json,re,secrets,time
import psutil
from agent import require,safe,validate
from journal import SECRET
from orchestration import validate_goal,eligible
from pipeline import OUTPUTS,digest

ACTIVE="('queued','waiting','running','publishing')"
GAMES={'palworld.exe','palworld-win64-shipping.exe','pal.exe','pal-win64-shipping.exe'}
def enc(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def stamp(dt):return dt.isoformat(sep=' ',timespec='seconds')
def occurrence(s,dt,previous=False):
    if s['when']=='now':return stamp(dt)
    if s['when']=='once':return s['date']+' '+s['clock']+':00'
    h,m=map(int,s['clock'].split(':'))
    t=dt.replace(hour=h,minute=m,second=0,microsecond=0)
    step=timedelta(days=-1 if previous else 1)
    if (t>dt if previous else t<=dt):t+=step
    while s['when']=='weekday' and t.weekday()>4:t+=step
    return stamp(t)

def _read_load():
    names={(p.info['name'] or '').casefold() for p in psutil.process_iter(['name'])}
    return names,psutil.cpu_percent(),psutil.virtual_memory().percent

class Sampler:
    """Use one CPU time interval for every checkpoint in the same short burst."""
    def __init__(self):
        self.next=0
    def __call__(self):
        if time.monotonic()>=self.next:
            self.last=_read_load()
            self.next=time.monotonic()+2.5
        return self.last

sample_load=Sampler()

def gate(s,load):
    if load is None:return '等待资源采样'
    names,cpu,ram=load
    if names & GAMES or (s['game'] and s['game'].casefold() in names):return '游戏运行中'
    if cpu>=s['cpu']:return 'CPU 占用较高'
    if ram>=s['ram']:return '内存占用较高'
    return ''

def clean(v):
    require(type(v)==str,'请核对输入格式')
    return v.strip()

def spec(root,m,db=None):
    validate(root)
    def get(k):return clean(m.get(k,''))
    s={k:get(k) for k in ('name','mode','when','game')}
    require(0<len(s['name'])<=32 and not SECRET.search(s['name']) and s['name'].isprintable(),'请填写简短的非敏感任务名')
    require(s['when'] in ('now','once','daily','weekday'),'时间类型无效')
    if s['when']!='now':
        s['clock']=get('clock')
        require(re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',s['clock']),'请填写 24 小时时间')
        if s['when']=='once':
            s['date']=get('date')
            require(re.fullmatch(r'\d{4}-\d\d-\d\d',s['date']),'请选择日期')
            datetime.fromisoformat(s['date'])
    require(not s['game'] or re.fullmatch(r'[\w. ()-]{1,70}\.exe',s['game'],re.I),'请填写游戏进程名，例如 Game.exe')
    for k in ('cpu','ram'):
        n=m.get(k)
        require(type(n)==int and 10<=n<=99,'CPU 和内存阈值应为 10 到 99 之间的整数')
        s[k]=n
    if s['mode']=='flow':
        from blueprint19 import scheduled
        require(db is not None,'缺少工作流库')
        return scheduled(root,db,s,m)
    if s['mode']=='plan':
        s['goal']=get('goal')
        validate_goal(s['goal'])
        return s
    require(s['mode']=='auto','请先选择授权方式')
    for k in ('source','link','follow','group','measure','out','prefix'):s[k]=get(k)
    for k in ('source','follow'):
        if k=='follow' and not s[k]:continue
        path=s[k]=s[k].replace('\\','/')
        require(eligible(path) and safe(root,path,True).is_file(),'请选择工作区已有的本地 HTML 或 XLSX 文件')
    if s['source'].lower().endswith('.xlsx'):
        require(not s['link'] and not s['follow'],'XLSX 不支持网页链接')
    else:
        require(bool(s['link'])==bool(s['follow']) and not s['follow'].lower().endswith('.xlsx'),'请同时指定链接文字和落地 HTML 文件，或两项都留空')
    for k in ('link','group','measure','prefix'):
        if k=='link' and not s[k]:continue
        require(re.fullmatch(r'[\w（）() \-]{1,32}',s[k]) and not SECRET.search(s[k]),'请使用简短的列名、链接文字和目录前缀')
    require(len(s['prefix'])<=14 and s['group']!=s['measure'] and s['out'] in OUTPUTS,'请核对交付范围、不同列名和前缀（最多 14 字）')
    validate_goal(instruction(s,'示例'))
    return s

def instruction(s,dest):
    if s['mode']=='plan':return s['goal']
    web='' if s['source'].lower().endswith('.xlsx') else '用 Chrome '
    link='，点击“'+s['link']+'”' if s['link'] else ''
    output={'sheet':'仅生成 Excel','word':'生成日报','pack':'生成日报并归档'}[s['out']]
    return f"{web}读取“{s['source']}”{link}，按{s['group']}合计{s['measure']}，{output}，新建目录“{dest}”。"

def destination(s,slot,key):
    return '' if s['mode']=='plan' else s['prefix']+'-'+datetime.fromisoformat(slot).strftime('%Y%m%d-%H%M')+'-'+str(key)

SCHEMA="""
CREATE TABLE IF NOT EXISTS clocks(
 id INTEGER PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL, due TEXT);
CREATE TABLE IF NOT EXISTS ticks(
 id INTEGER PRIMARY KEY, rule INTEGER NOT NULL, slot TEXT NOT NULL, state TEXT NOT NULL,
 note TEXT NOT NULL DEFAULT '', dest TEXT NOT NULL DEFAULT '', seal TEXT, attempts INTEGER DEFAULT 0,
 ended TEXT, unread INTEGER DEFAULT 0, evidence TEXT, UNIQUE(rule,slot));
CREATE INDEX IF NOT EXISTS ticks_state ON ticks(state,id);
"""
class Queue:
    def __init__(self,db,root,clock=datetime.now):
        self.db=db
        self.root=root
        self.clock=clock
        self.pending=None
        db.executescript(SCHEMA)
    def preview(self,m):
        self.pending=None
        s=spec(self.root,m,self.db)
        due=occurrence(s,self.clock())
        require(s['when']!='once' or due>stamp(self.clock()),'单次任务请选择未来的日期和时间')
        token=secrets.token_urlsafe(20)
        self.pending=(token,s,time.monotonic()+300)
        return dict(ticket=token,spec=s,due=due,files=OUTPUTS.get(s.get('out'),[]))
    def accept(self,ticket):
        p=self.pending
        self.pending=None
        require(p and p[0]==ticket and time.monotonic()<p[2],'确认已过期，请重新预览')
        s=p[1]
        due=occurrence(s,self.clock())
        require(s['when']!='once' or due>stamp(self.clock()),'预约时间已过，请重新选择')
        with self.db as db:
            db.execute('BEGIN IMMEDIATE')
            require(spec(self.root,s,db)==s,'任务定义已变化')
            require(db.execute("SELECT count(*) FROM clocks WHERE state IN ('on','paused')").fetchone()[0]<50,'最多保留 50 条有效计划')
            return db.execute("INSERT INTO clocks(spec,state,due) VALUES(?,'on',?)",(enc(s),due)).lastrowid
    def command(self,m):
        cmd=m['cmd']
        with self.db as db:
            db.execute('BEGIN IMMEDIATE')
            if cmd=='read':
                db.execute('UPDATE ticks SET unread=0 WHERE id<=?',(m['id'],))
                return
            k=m['id']
            require(type(k)==int and k>0,'编号无效')
            if cmd=='skip':
                row=db.execute('SELECT state FROM ticks WHERE id=?',(k,)).fetchone()
                require(row and row[0] in ('queued','waiting','running'),'此轮已结束或已开始发布，无法取消')
                self.finish(k,'skipped','已取消本轮')
                return
            row=db.execute('SELECT spec,state,due FROM clocks WHERE id=?',(k,)).fetchone()
            require(row,'找不到任务')
            s,state,due=row
            s=json.loads(s)
            if cmd=='resume':
                require(state=='paused','任务未暂停')
                if s['when'] in ('daily','weekday'):due=occurrence(s,self.clock())
                if s['when']=='now' or (s['when']=='once' and due<=stamp(self.clock())):
                    due=stamp(self.clock())
                    require(not db.execute('SELECT 1 FROM ticks WHERE rule=? AND slot=?',(k,due)).fetchone(),'请稍后再恢复')
                db.execute("UPDATE clocks SET state='on',due=? WHERE id=?",(due,k))
            else:
                require(cmd in ('pause','retire') and state in ('on','paused','spent'),'无法停用此任务')
                require(not db.execute("SELECT 1 FROM ticks WHERE rule=? AND state='publishing'",(k,)).fetchone(),'已开始发布，待本轮核验结束后再停用')
                if cmd=='pause':
                    require(state=='on' and s['when'] in ('daily','weekday'),'只有周期任务可暂停')
                db.execute('UPDATE clocks SET state=? WHERE id=?',('paused' if cmd=='pause' else 'off',k))
                for i, in db.execute("SELECT id FROM ticks WHERE rule=? AND state IN ('queued','waiting','running')",(k,)).fetchall():
                    self.finish(i,'skipped','计划已停用或暂停')
    def due(self):
        now=self.clock()
        with self.db as db:
            db.execute('BEGIN IMMEDIATE')
            for k,raw,slot in db.execute("SELECT id,spec,due FROM clocks WHERE state='on' AND due<=? ORDER BY due,id",(stamp(now),)).fetchall():
                s=json.loads(raw)
                recurring=s['when'] in ('daily','weekday')
                if recurring:
                    slot=occurrence(s,now,True)
                    db.execute('UPDATE clocks SET due=? WHERE id=?',(occurrence(s,now),k))
                else:db.execute("UPDATE clocks SET state='spent',due=NULL WHERE id=?",(k,))
                if db.execute('SELECT 1 FROM ticks WHERE rule=? AND slot>=?',(k,slot)).fetchone():continue
                # Collapse backlogs to the latest slot, preserving the original audit trail.
                for i, in db.execute("SELECT id FROM ticks WHERE rule=? AND state IN ('queued','waiting')",(k,)).fetchall():
                    self.finish(i,'skipped','已合并至较新的时段')
                db.execute("INSERT INTO ticks(rule,slot,state,dest) VALUES(?,?,'queued',?)",(k,slot,destination(s,slot,k)))
    def startup_delay(self,load):
        # A cold start can consume tens of GiB before the first due time.
        rows=self.db.execute("""SELECT spec FROM clocks WHERE state='on' OR id IN
            (SELECT rule FROM ticks WHERE state IN ('queued','waiting'))""")
        reasons=[gate(json.loads(raw),load) for raw, in rows]
        if '游戏运行中' in reasons:return '游戏运行中'
        return reasons[0] if reasons and all(reasons) else ''
    def candidate(self,load,online):
        pick=None
        with self.db as db:
            rows=db.execute("""SELECT t.id,c.spec,t.note FROM ticks t JOIN clocks c ON c.id=t.rule
                WHERE t.state IN ('queued','waiting') AND c.state IN ('on','spent') ORDER BY t.slot,t.id""").fetchall()
            for i,raw,old in rows:
                why=gate(json.loads(raw),load) or ('' if online else '等待模型连接')
                if old!=why:
                    db.execute("UPDATE ticks SET state=?,note=? WHERE id=? AND state IN ('queued','waiting')",
                               ('waiting' if why else 'queued',why,i))
                if not why and pick is None:pick=i
        return pick
    def claim(self,i,load):
        with self.db as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("""SELECT c.spec,t.dest,t.slot,c.id FROM ticks t JOIN clocks c ON c.id=t.rule
                WHERE t.id=? AND t.state='queued' AND c.state IN ('on','spent')""",(i,)).fetchone()
            if not row:return
            raw,dest,slot,k=row
            s=json.loads(raw)
            if gate(s,load):return
            require(dest==destination(s,slot,k),'交付路径不符')
            db.execute("UPDATE ticks SET state='running',attempts=attempts+1,note='正在规划' WHERE id=?",(i,))
            return s,dest
    def active(self,i):
        r=self.db.execute("SELECT state FROM ticks WHERE id=?",(i,)).fetchone()
        return r and r[0] in ('running','publishing')
    def progress(self,i,text):
        with self.db as db:
            db.execute("UPDATE ticks SET note=? WHERE id=? AND state='running'",(text[:100],i))
    def seal(self,i,hashes):
        with self.db as db:
            require(db.execute("UPDATE ticks SET state='publishing',seal=?,note='正在核验交付' WHERE id=? AND state='running'",
                               (enc(hashes),i)).rowcount==1,'已中止本轮')
    def finish(self,i,state,note,evidence=None):
        self.db.execute(f"UPDATE ticks SET state=?,note=?,ended=?,unread=1,evidence=? WHERE id=? AND state IN {ACTIVE}",
            (state,note[:240],stamp(self.clock()),enc(evidence or {}),i))
    def reconcile(self):
        # Called only at host startup. The host mutex excludes another live worker.
        with self.db as db:
            for i,state,dest,seal,n,raw,slot,k in db.execute("""SELECT t.id,t.state,t.dest,t.seal,t.attempts,c.spec,t.slot,c.id
                  FROM ticks t JOIN clocks c ON c.id=t.rule WHERE t.state IN ('running','publishing')""").fetchall():
                if state=='running' and n<2:
                    db.execute("UPDATE ticks SET state='queued',note='' WHERE id=?",(i,))
                    continue
                if state=='publishing':
                    try:
                        s=json.loads(raw)
                        validate(self.root)
                        require(dest==destination(s,slot,k) and dest,'交付位置异常')
                        target=safe(self.root,dest,True)
                        hashes=json.loads(seal)
                        from blueprint19 import names
                        expected=names(s['plan']) if s['mode']=='flow' else OUTPUTS[s['out']]
                        require(set(hashes)==set(expected)=={p.name for p in target.iterdir()},'清单异常')
                        for name,value in hashes.items():
                            f=safe(target,name,True)
                            require(f.stat().st_size<=32*1024*1024 and digest(f.read_bytes())==value,'校验失败')
                    except (OSError,ValueError,TypeError,KeyError):pass
                    else:
                        self.finish(i,'done','重启后已核对全部交付文件，未重复创建')
                        continue
                self.finish(i,'failed','上次运行中断，需人工核对，未重复执行')
    def view(self):
        rules=[dict(id=i,spec=json.loads(raw),state=st,due=due) for i,raw,st,due in self.db.execute(
            "SELECT id,spec,state,due FROM clocks WHERE state IN ('on','paused') ORDER BY due,id")]
        runs=[dict(id=i,rule=k,name=name,slot=slot,state=st,note=note,dest=d,unread=bool(u),end=end,attempts=n)
            for i,k,name,slot,st,note,d,u,end,n in self.db.execute(f"""SELECT t.id,c.id,json_extract(c.spec,'$.name'),t.slot,t.state,t.note,t.dest,t.unread,t.ended,t.attempts
            FROM ticks t JOIN clocks c ON c.id=t.rule ORDER BY (t.state IN {ACTIVE}) DESC,t.id DESC LIMIT 80""")]
        unread=self.db.execute('SELECT count(*) FROM ticks WHERE unread=1').fetchone()[0]
        return dict(rules=rules,runs=runs,unread=unread)
    def reopen(self,i):
        row=self.db.execute("""SELECT c.spec FROM ticks t JOIN clocks c ON c.id=t.rule WHERE t.id=? AND t.state='review'""",(i,)).fetchone()
        require(row and json.loads(row[0])['mode']=='plan','此项没有待确认计划')
        return json.loads(row[0])['goal']
