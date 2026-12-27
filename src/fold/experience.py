"""Store method labels and outcomes only. Hints never authorize actions."""
from journal import now
from agent import require
APPS={'excel','word','powerpnt','winword','notepad','explorer','calculatorapp','calculator'}
ACTIONS={'sum','docx','pdf','key','nav','menu','tab','input','find'}
METHODS={'office','library','controls','vision','observe'}
RESULTS={'ok','changed','modal','waiting','unconfirmed','unsupported','timeout','unavailable','mismatch','ambiguous','missing','blocked','identity','adapter','miss'}
class Experience:
    def __init__(self,journal):
        self.db=journal.conn
        self.db.execute('''CREATE TABLE IF NOT EXISTS routes(
         id INTEGER PRIMARY KEY, stamp TEXT, app TEXT, action TEXT, method TEXT,
         result TEXT, reused INTEGER)''')
    def record(self,app,action,method,result,reused=False):
        require(app in APPS and action in ACTIONS and method in METHODS and result in RESULTS,'无效的经验分类')
        with self.db:
            self.db.execute('insert into routes(stamp,app,action,method,result,reused) values(?,?,?,?,?,?)',
                         (now(),app,action,method,result,int(reused)))
    def pick(self,app,action):
        # Recover from temporary Office failures by probing the native route again after two reuses.
        last=self.db.execute('select method,result,reused from routes where app=? and action=? order by id desc limit 3',
                      (app,action)).fetchall()
        if not last or last[0][1]!='ok':return 'office',False
        if last[0][0]=='library' and len(last)>=2 and all(r==('library','ok',1) for r in last[:2]):
            return 'office',False
        if last[0][0] in ('office','library'):return last[0][0],True
        return 'office',False
    def should_wait(self,app,action):
        last=self.db.execute('select result from routes where app=? and action=? order by id desc limit 5',
                             (app,action)).fetchall()
        return any(r[0] in ('waiting','modal','changed') for r in last)
    def summary(self):
        rows=self.db.execute("select app,action,method,sum(result='ok'),sum(result!='ok'),sum(reused) from routes group by app,action,method order by max(id) desc")
        return [dict(应用=a,动作=b,路径=c,通过=n,异常或重观察=m,复用=r) for a,b,c,n,m,r in rows]
    def recent(self):
        return [dict(时间=t,应用=a,动作=b,路径=c,状态=s,复用=bool(r)) for t,a,b,c,s,r in self.db.execute('select stamp,app,action,method,result,reused from routes order by id desc limit 20')]
