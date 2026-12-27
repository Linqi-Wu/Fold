"""Versioned overlays for desktop routes and parameterized plans. V1 is always the original."""
from copy import deepcopy
import json
from agent import require
from pipeline import encoded
from journal import now
from route_skills import key_ok,path_names
from sequence21 import Catalog,validate_plan,fingerprint

class Versions:
    def __init__(self,db):
        self.db=db
        self.catalog=Catalog(db)
        db.execute('''CREATE TABLE IF NOT EXISTS skill_versions22(
            ref TEXT NOT NULL,rev INTEGER NOT NULL,parent INTEGER NOT NULL,body TEXT NOT NULL,
            changes TEXT NOT NULL,stamp TEXT NOT NULL,checksum TEXT NOT NULL,PRIMARY KEY(ref,rev))''')
        db.execute('''CREATE TABLE IF NOT EXISTS skill_heads22(
            ref TEXT PRIMARY KEY,rev INTEGER NOT NULL,epoch INTEGER NOT NULL)''')
    def base(self,kind,k):
        key_ok(k)
        require(kind in ('desktop','sequence'),'未知技能类型')
        if kind=='desktop':
            row=self.db.execute('SELECT name,app,spec FROM ui_skills WHERE id=? AND active=1',(k,)).fetchone()
            require(row,'桌面技能已停用或不存在')
            name,app,raw=row
            spec=self.catalog.lib.load(k,json.loads(raw)['identity'])
            p=dict(version=1,roles=[dict(skill=0,app=app,spec=spec)],table={},output='窗口日报-{日期}')
            epoch=0
        else:
            p,epoch=self.catalog.load(k)
            name=self.db.execute('SELECT name FROM sequences21 WHERE id=?',(k,)).fetchone()[0]
        ref=fingerprint([kind,k,name,p])
        # Keep the original dependencies live even when updated selectors are used.
        for r in p['roles']:r['skill']=0
        return dict(kind=kind,id=k,name=name,ref=ref,epoch=epoch,plan=validate_plan(p,self.catalog.lib))
    def head(self,ref):
        return self.db.execute('SELECT rev,epoch FROM skill_heads22 WHERE ref=?',(ref,)).fetchone() or (1,0)
    def plan(self,src,rev):
        key_ok(rev)
        if rev==1:return deepcopy(src['plan'])
        row=self.db.execute('SELECT body,checksum FROM skill_versions22 WHERE ref=? AND rev=?',(src['ref'],rev)).fetchone()
        require(row,'找不到指定的历史版本')
        p=json.loads(row[0])
        require(fingerprint(p)==row[1],'历史记录已变化')
        self.compatible(src,p)
        return p
    def compatible(self,src,p):
        validate_plan(p,self.catalog.lib)
        old=src['plan']
        require(p['table']==old['table'] and p['output']==old['output'] and len(p['roles'])==len(old['roles']),
                '版本不能更改表格或交付范围')
        for r,z in zip(p['roles'],old['roles']):
            a,b=r['spec'],z['spec']
            require(not r['skill'] and r['app']==z['app'] and a['identity']==b['identity'] and a['mode']==b['mode'] and
                    [s['op'] for s in a['path']]==[s['op'] for s in b['path']] and
                    (a['fields']==b['fields'] if b['mode']=='read' else a['fields']==[a['path'][-1]['name']]),
                    '版本不能扩大软件、动作或字段范围')
    def current(self,kind,k):
        src=self.base(kind,k)
        rev,epoch=self.head(src['ref'])
        return src,(rev,epoch),self.plan(src,rev)
    def valid(self,src,head):
        require(self.base(src['kind'],src['id'])==src and self.head(src['ref'])==head,'技能状态或版本已经变化，请重新选择')
    def list(self):
        out=[]
        for kind,items in [('desktop',self.catalog.lib.view()),('sequence',self.catalog.view())]:
            for item in items:
                if not item['active'] or not item.get('available',True) or not item.get('path',True):continue
                try:src,head,p=self.current(kind,item['id'])
                except (ValueError,KeyError,TypeError):continue
                out.append(dict(kind=kind,id=item['id'],name=item['name'],rev=head[0],uses=item['uses'],
                    apps=[r['app'] for r in p['roles']],paths=[path_names(r['spec']['path']) for r in p['roles']]))
        return out
    def history(self,src):
        rows=[dict(rev=1,parent=0,stamp='',changes=[])]
        for r,parent,detail,stamp in self.db.execute(
                'SELECT rev,parent,changes,stamp FROM skill_versions22 WHERE ref=? ORDER BY rev',(src['ref'],)):
            rows.append(dict(rev=r,parent=parent,stamp=stamp,changes=json.loads(detail)))
        for row in rows:
            p=self.plan(src,row['rev'])
            row['paths']=[path_names(r['spec']['path']) for r in p['roles']]
        return rows[::-1]
    def mark(self,src,head):
        with self.db:
            self.valid(src,head)
            if src['kind']=='desktop':
                res=self.db.execute('UPDATE ui_skills SET uses=uses+1 WHERE id=? AND active=1',(src['id'],))
            else:
                res=self.db.execute('UPDATE sequences21 SET uses=uses+1 WHERE id=? AND epoch=? AND active=1',(src['id'],src['epoch']))
            require(res.rowcount==1,'技能已停止使用')
    def known(self,src,p):
        if p==src['plan']:return 1
        hit=self.db.execute('SELECT rev FROM skill_versions22 WHERE ref=? AND checksum=?',
                            (src['ref'],fingerprint(p))).fetchone()
        if hit and self.plan(src,hit[0])==p:return hit[0]
        return None
    def set_head(self,src,head,rev):
        ref=src['ref']
        self.valid(src,head)
        require(rev!=head[0],'这已是当前版本')
        self.plan(src,rev)
        self.db.execute('INSERT OR IGNORE INTO skill_heads22(ref,rev,epoch) VALUES(?,1,0)',(ref,))
        require(self.db.execute('UPDATE skill_heads22 SET rev=?,epoch=epoch+1 WHERE ref=? AND rev=? AND epoch=?',
                  (rev,ref,*head)).rowcount==1,'其他会话已切换版本')
        return (rev,head[1]+1)
    def switch(self,src,head,rev):
        with self.db:return self.set_head(src,head,rev)
    def append(self,src,head,p,changes):
        require(changes,'没有需要保存的变化')
        self.compatible(src,p)
        ref=src['ref'];stamp=now()
        with self.db:
            self.valid(src,head)
            checksum=fingerprint(p)
            require(checksum!=fingerprint(src['plan']) and not self.db.execute(
                'SELECT 1 FROM skill_versions22 WHERE ref=? AND checksum=?',(ref,checksum)).fetchone(),
                '与已有版本相同，请在版本记录中切换')
            rev=self.db.execute('SELECT COALESCE(MAX(rev),1)+1 FROM skill_versions22 WHERE ref=?',(ref,)).fetchone()[0]
            self.db.execute('INSERT INTO skill_versions22(ref,rev,parent,body,changes,stamp,checksum) VALUES(?,?,?,?,?,?,?)',
                (ref,rev,head[0],encoded(p).decode(),encoded(changes).decode(),stamp,checksum))
            return self.set_head(src,head,rev)
