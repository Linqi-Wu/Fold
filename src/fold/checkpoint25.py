"""Local checkpoints. Encrypt each task and its list entry for this Windows user."""
from datetime import datetime
import json
import win32crypt
from agent import require
from pipeline import digest,encoded

LIVE=('plan','work','publishing')
STALE='断点已由其他会话更新，请返回待续列表重新选择'
LIMIT=8*1024*1024

def timestamp():
    return datetime.now().isoformat(timespec='microseconds')

def protect(value,key):
    raw=encoded(value)
    require(len(raw)<=LIMIT,'暂存内容过大，已停止执行')
    try:return win32crypt.CryptProtectData(raw,'QwenDesktop',key,None,None,1)
    except Exception as e:raise ValueError('Windows 无法保护任务进度，已停止执行') from e

def unpack(blob,key):
    try:
        require(type(blob)==bytes and 0<len(blob)<LIMIT+65536,'断点长度异常')
        raw=win32crypt.CryptUnprotectData(blob,key,None,None,1)[1]
        result=json.loads(raw)
        require(type(result)==dict,'记录格式异常')
        return result
    except Exception as e:raise ValueError('此断点损坏或不属于当前 Windows 用户，无法续做') from e

class Ledger:
    def __init__(self,root,db):
        self.db=db
        self.space=digest(str(root).casefold().encode())
        self.db.execute('''CREATE TABLE IF NOT EXISTS missions25(
            id INTEGER PRIMARY KEY AUTOINCREMENT, space TEXT NOT NULL, rev INTEGER NOT NULL,
            stamp TEXT NOT NULL, phase TEXT NOT NULL, card BLOB, body BLOB)''')
        self.db.execute('CREATE INDEX IF NOT EXISTS missions25_pending ON missions25(space,phase,stamp)')

    def key(self,k,r,t,phase,kind):
        return encoded(['QwenDesktop/25/1',self.space,k,r,t,phase,kind])

    def verify(self,k,r):
        require(type(k)==int and type(r)==int and 0<k<2**63 and 0<r<2**63,'无效的任务编号或版本')
        row=self.db.execute('SELECT stamp,phase FROM missions25 WHERE space=? AND id=? AND rev=?',
                            (self.space,k,r)).fetchone()
        require(row and row[1] in LIVE,STALE)
        return row

    def put(self,k,r,phase,value=None):
        require(phase in LIVE+('done','cancelled'),'不支持的断点状态')
        t=timestamp()
        with self.db:
            if k is None:
                require(phase=='plan' and r==0,'尚无有效计划')
                k=self.db.execute("INSERT INTO missions25(space,rev,stamp,phase) VALUES (?,0,?,'plan')",
                                  (self.space,t)).lastrowid
            else:
                old=self.verify(k,r)[1]
                require(old!='publishing' or phase in ('done','cancelled'),'交付待核对，不能再次生成')
            card=body=None
            if phase in LIVE:
                d=value['data']
                summary=dict(goal=d['goal'],count=len(d['done']),total=len(d['steps']),next=d['steps'][len(d['done'])])
                card=protect(summary,self.key(k,r+1,t,phase,'list'))
                body=protect(value,self.key(k,r+1,t,phase,'data'))
            q=self.db.execute('''UPDATE missions25 SET rev=rev+1,stamp=?,phase=?,card=?,body=?
                WHERE space=? AND id=? AND rev=?''',(t,phase,card,body,self.space,k,r))
            require(q.rowcount==1,STALE)
        return k,r+1

    def get(self,k,r):
        t,phase=self.verify(k,r)
        row=self.db.execute('SELECT body FROM missions25 WHERE space=? AND id=? AND rev=?',
                            (self.space,k,r)).fetchone()
        require(row,STALE)
        return phase,t,unpack(row[0],self.key(k,r,t,phase,'data'))

    def items(self):
        items=[]
        for k,r,t,phase,blob in self.db.execute("""SELECT id,rev,stamp,phase,card FROM missions25
            WHERE space=? AND phase IN ('plan','work','publishing') ORDER BY stamp DESC,id DESC""",(self.space,)):
            try:
                s=unpack(blob,self.key(k,r,t,phase,'list'))
                items.append(dict(**s,id=k,rev=r,stamp=t[:19].replace('T',' '),phase=phase))
            except ValueError:
                items.append(dict(id=k,rev=r,stamp='',phase='broken',goal='此断点无法读取'))
        return items
