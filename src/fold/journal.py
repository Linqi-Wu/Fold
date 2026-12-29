"""Local task journal. Only explicitly demonstrated, replay-checked turns enter review."""
import json,sqlite3,datetime,re,copy
from pathlib import Path
from agent import require,_workspace_root
from agents91 import _safe
from text_policy import SECRET
def now():return datetime.datetime.now().isoformat(timespec='seconds')

def checked_workspace(root):
    """Check the original workspace before opening storage, without creating it."""
    root=Path(root).absolute()
    require(root.is_absolute() and all(v==v.rstrip(' .') for v in root.parts),'工作区路径不合法')
    for part in (*reversed(root.parents),root):
        _safe(part)
    require(not root.exists() or root.is_dir(),'工作区不是目录')
    return root

def database_path(directory,name):
    folder=_workspace_root(Path(directory).absolute(),create=True)
    for suffix in ('','-journal','-wal','-shm'):
        _safe(folder/(name+suffix))
    return folder/name

class Journal:
    def __init__(self,directory):
        db=database_path(directory,'journal.sqlite3')
        self.directory=db.parent
        self.conn=sqlite3.connect(db,timeout=5)
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS facts(k TEXT PRIMARY KEY, v TEXT NOT NULL, stamp TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, stamp TEXT, status TEXT, actions TEXT, errors INTEGER);
        CREATE TABLE IF NOT EXISTS examples(id INTEGER PRIMARY KEY, stamp TEXT, body TEXT UNIQUE, approved INTEGER DEFAULT 0);
        """)
    def close(self):self.conn.close()
    def remember(self,k,v):
        require(bool(re.fullmatch(r'[\w .-]{1,36}',k)) and 0<len(v)<=300 and not SECRET.search(k+v),'只记录简短非敏感偏好')
        with self.conn:
            require(self.lookup(k) is None,'已有同名记忆，未覆盖')
            self.conn.execute('insert into facts values (?,?,?)',(k,v,now()))
        require(self.lookup(k)==v,'记忆未保存')
        return dict(key=k,stored=True)
    def lookup(self,k):
        row=self.conn.execute('select v from facts where k=?',(k,)).fetchone()
        return row[0] if row else None
    def recent(self):
        rows=self.conn.execute('select id,stamp,status,actions,errors from history order by id desc limit 10')
        return [dict(id=i,time=t,status=s,tools=json.loads(a),errors=e) for i,t,s,a,e in rows]
    def record(self,bot,teach=False):
        names=[e['name'] for e in bot.events]
        failed=sum('error' in e['result'] for e in bot.events)
        with self.conn:
            self.conn.execute('insert into history(stamp,status,actions,errors) values (?,?,?,?)',
                     (now(),bot.status,json.dumps(names),failed))
        if not teach or getattr(bot,'dual',False):return None
        if bot.status!='answered' or bot.blocked or failed or not bot.answer or not names:return None
        if set(names)-{'doc_create','doc_read','note_new','note_read','inspect_file','mkdir','explorer'}:return None
        incomplete,verified=bot.verify_changes()
        if incomplete or not verified or any(e['result'].get('normalization') for e in bot.events):return None
        msgs=copy.deepcopy(bot.history)
        # Strip unrelated workspace filenames. Keep only the user's original task.
        msgs[1]['content']=bot.task
        msgs[-1]['content']=bot.answer
        for m in msgs:
            if m.get('role')=='assistant':
                for c in m.get('tool_calls') or []:
                    if isinstance(c['function']['arguments'],str):
                        c['function']['arguments']=json.loads(c['function']['arguments'])
        from quality import inspect_sample
        example={'tools':bot.toolset,'messages':msgs}
        verdict=inspect_sample(example)
        if not verdict['eligible']:return None
        body=json.dumps(example,ensure_ascii=False)
        with self.conn:
            result=self.conn.execute('insert or ignore into examples(stamp,body) values(?,?)',(now(),body))
            return result.lastrowid if result.rowcount else None
    def review(self,n=None):
        if n is None:
            return [dict(id=i,time=t,task=json.loads(b)['messages'][1]['content'],approved=bool(a)) for i,t,b,a in self.conn.execute('select id,stamp,body,approved from examples order by id desc limit 15')]
        row=self.conn.execute('select body from examples where id=?',(n,)).fetchone()
        require(row is not None,'样本不存在')
        return json.loads(row[0])
    def approve(self,n):
        from quality import show
        verdict=show(self.conn,n)
        require(verdict['可进入人工审核'],'未通过自动检查，不能批准。请用 /质检 查看。')
        with self.conn:self.conn.execute('update examples set approved=1 where id=?',(n,))
    def export(self):
        from quality import audit
        records=audit(self.conn)
        require(not any(r['approved'] and not r['eligible'] for r in records),'已批准样本中有未通过质检的记录，已停止导出。')
        body=[x[0] for x in self.conn.execute('select body from examples where approved=1 order by id')]
        require(body,'没有审核通过的样本')
        p=self.directory/('SFT-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.jsonl')
        with p.open('x',encoding='utf8') as f:f.write('\n'.join(body)+'\n')
        return p
    def command(self,task):
        cmd,_,params=task.partition(' ')
        if cmd=='/质检':
            from quality import show
            return show(self.conn,int(params) if params.strip() else None)
        if cmd=='/历史':return self.recent()
        if cmd=='/记住':
            key,sep,value=params.partition('=')
            require(sep,'格式为 /记住 键=值')
            return self.remember(key.strip(),value.strip())
        if cmd=='/回忆':return self.lookup(params.strip()) or '未找到'
        if cmd=='/样本':return self.review(int(params)) if params else self.review()
        if cmd=='/通过':
            self.approve(int(params))
            return '已通过本地审核'
        if cmd=='/导出':return str(self.export())
        raise ValueError('未知命令。输入 /帮助 查看可用指令。')
