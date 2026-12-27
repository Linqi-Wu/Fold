"""Local deterministic tests for the checkpoint matcher, approvals and version history."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch,Mock
import sqlite3,tempfile,unittest
from adapt22 import match,projected,suffix,Adapter,Replay
from route_skills import signature
from test_stage21 import Fake,Frame,role,items,control,plan,VALUES,excel

def yes(*_):return {'decision':'review'}
def renamed(end=False):
    rows=items(end)
    rows[1]['name']='观测值'
    return rows

class Matcher(unittest.TestCase):
    def setUp(self):self.s=role()['spec']
    def test_same(self):
        model=Mock()
        self.assertEqual(match(self.s,items(),model),(0,None))
        self.assertFalse(model.called)
    def test_order(self):
        self.assertEqual(match(self.s,items()[::-1]),(0,None))
    def test_final(self):
        self.assertEqual(match(self.s,items(True)),(1,None))
        self.assertEqual(suffix(self.s,1,None)['path'],[])
    def test_values_and_coords(self):
        rows=items(True)
        rows[-1].update(value='234',rect=[1,2,3,4],token='other')
        self.assertEqual(match(self.s,rows),(1,None))
    def test_rename(self):
        i,c=match(self.s,renamed(),yes)
        self.assertEqual((i,c['old'],c['new']),(0,'读数','观测值'))
        p=suffix(self.s,i,c)
        self.assertEqual(p['path'][0]['name'],'观测值')
        self.assertEqual(p['fields'],['合计'])
        self.assertEqual(self.s['path'][0]['name'],'读数')
    def test_navigate_rename(self):
        self.s.update(mode='navigate',fields=['读数'])
        self.assertEqual(suffix(self.s,*match(self.s,renamed(),yes))['fields'],['观测值'])
    def test_vote(self):
        for vote in [{},{'decision':'stop'},{'decision':'review','op':'tap'},None]:
            with self.assertRaises(ValueError):match(self.s,renamed(),lambda *_:vote)
    def test_no_guess(self):
        for rows in [[],renamed()+[control('其他')],renamed()+[control('读数')],renamed()+[control('观测值')],renamed(True)]:
            model=Mock()
            with self.assertRaises(ValueError):match(self.s,rows,model)
            self.assertFalse(model.called)
    def test_wrong_type(self):
        rows=renamed();rows[1]['op']='tab'
        with self.assertRaises(ValueError):match(self.s,rows,yes)
    def test_disabled(self):
        rows=renamed();rows[1]['enabled']=False
        with self.assertRaises(ValueError):match(self.s,rows,yes)
    def test_dangerous_names(self):
        for name in ['删除','提交','上传','退出','密码','保存']:
            rows=renamed();rows[1]['name']=name
            with self.assertRaises(ValueError):match(self.s,rows,yes)
    def test_project_conflict(self):
        c=match(self.s,renamed(),yes)[1]
        with self.assertRaises(ValueError):projected(renamed()+[control('读数')],c)
    def test_bad_skip(self):
        for k in [-1,False,2]:
            with self.assertRaises(ValueError):suffix(self.s,k,None)
    def test_rename_does_not_confuse_checkpoint(self):
        c=match(self.s,renamed(),yes)[1]
        self.assertEqual(projected(renamed(True),c),signature(items(True)))
        self.assertNotEqual(projected(renamed(True),c),signature(renamed(True)))

class Simulator(Fake):
    def __init__(self):
        super().__init__()
        self.alias=False;self.private=False;self.removed=False;self.scans=[]
    def verify(self,t):
        if self.removed:raise ValueError('窗口已关闭')
    def exchange(self,t,**kw):
        self.verify(t);self.scans.append(kw)
        if self.private:return {'error':'private'}
        d=super().exchange(t,**kw)
        if self.alias and t['root']==1 and d.get('items'):d['items'][1]['name']='观测值'
        return d

class Sessions(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
        self.native=Simulator()
        self.now=0
        self.bot=Adapter(self.root,self.db,native=self.native,clock=lambda:self.now,model=yes,
            finder=lambda n,r,z:[n.connect('窗口甲' if r['app']=='Atlas' else '窗口乙')])
        self.book=self.bot.book
        self.lib=self.book.lib
        self.lib.save('观测','Atlas',role()['spec'])
        self.book.save('双窗口',plan())
        for p in [patch('exploration.time.sleep'),patch('adapt22.Replay',side_effect=lambda *a,**kw:Replay(*a,frame=Frame,**kw))]:
            p.start();self.addCleanup(p.stop)
    def cmd(self,cmd,**kw):self.bot.act(dict(cmd=cmd,ticket=self.bot.data['ticket'],**kw))
    def find(self,kind='desktop'):self.cmd('find',kind=kind,id=1)
    def inspect(self):
        self.find();self.cmd('inspect',picks=[0])
    def renamed(self):
        self.native.alias=True;self.inspect();self.cmd('run')
    def v2(self):
        self.renamed();self.cmd('promote')
    def history(self):
        self.cmd('history',kind='desktop',id=1)
    def test_discovery_only(self):
        self.find()
        self.assertFalse(self.native.scans)
        self.assertFalse(self.native.calls)
    def test_no_selection(self):
        self.find()
        for picks in [[],[-1],[1],[False],['0'],[0,0]]:
            with self.assertRaises(ValueError):self.cmd('inspect',picks=picks)
        self.assertFalse(self.native.scans)
    def test_metadata_only(self):
        self.inspect()
        self.assertEqual(self.native.scans,[dict(sight=True,observeOnly=True,labels=['合计'])])
        self.assertFalse(self.native.calls)
    def test_private(self):
        self.native.private=True
        with self.assertRaises(ValueError):self.inspect()
        self.assertFalse(self.native.calls)
    def test_same_window_two_roles(self):
        self.bot.finder=lambda n,r,z:[n.connect('窗口甲')]
        self.find('sequence')
        with self.assertRaisesRegex(ValueError,'同一窗口'):self.cmd('inspect',picks=[0,0],params=VALUES)
        self.assertFalse(self.native.scans)
    def test_wrong_app(self):
        self.bot.finder=lambda n,r,z:[n.connect('窗口乙')]
        with self.assertRaises(ValueError):self.inspect()
        self.assertFalse(self.native.calls)
    def test_closed(self):
        self.inspect();self.native.removed=True
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.native.calls)
    def test_changed(self):
        self.inspect();self.native.pages[0]=True
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.native.calls)
    def test_goal_ready(self):
        self.native.pages[0]=True;self.inspect()
        self.native.values[0]='234'
        self.cmd('run')
        self.assertEqual(self.bot.data['results'][0]['values'][0]['value'],'234')
        self.assertEqual(self.bot.data['skipped'],1)
        self.assertFalse(self.native.calls)
    def test_skip_mix(self):
        (self.root/'销售-2026-12-19.xlsx').write_bytes(excel())
        self.native.pages[0]=True;self.find('sequence')
        self.cmd('inspect',picks=[0,0],params=VALUES)
        self.cmd('run')
        self.assertEqual(self.native.calls,[1])
        self.assertEqual(self.bot.data['tableResult']['total'],'37.25')
        self.assertEqual(self.book.view()[0]['uses'],1)
    def test_expiry(self):
        self.inspect();self.now+=301
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.native.calls)
    def test_stale_confirmation(self):
        self.inspect();old=self.bot.data['ticket'];self.cmd('step')
        with self.assertRaises(ValueError):self.bot.act(dict(cmd='run',ticket=old))
        self.assertEqual(self.native.calls,[0])
    def test_stop_at_review(self):
        self.native.alias=True;self.inspect()
        self.assertFalse(self.native.calls)
        with self.assertRaises(ValueError):self.cmd('promote')
        self.cmd('step')
        with self.assertRaises(ValueError):self.cmd('promote')
    def test_interruption(self):
        self.inspect();self.bot.interrupted=lambda:True;self.cmd('run')
        self.assertEqual(self.bot.state,'step')
        self.assertFalse(self.native.calls)
        self.bot.interrupted=lambda:False;self.cmd('run')
        self.assertEqual(self.native.calls,[0])
    def test_disabled(self):
        self.inspect();self.lib.toggle(1,False)
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.native.calls)
        self.assertFalse(any(x['kind']=='desktop' for x in self.bot.view()['library']))
    def test_disabled_dependency(self):
        self.book.save('依赖',dict(plan(),roles=[role(k=1)]))
        self.lib.toggle(1,False)
        with self.assertRaises(ValueError):self.cmd('find',kind='sequence',id=2)
    def test_no_plain_save(self):
        self.inspect();self.cmd('run')
        with self.assertRaises(ValueError):self.cmd('promote')
        self.assertFalse(list(self.root.iterdir()))
    def test_rule_tampered(self):
        self.renamed();self.bot.proposal['roles'][0]['spec']['fields']=['结果']
        with self.assertRaises(ValueError):self.cmd('promote')
    def test_readback_tampered(self):
        self.renamed();self.bot.data['results'][0]['values'][0]['value']='0'
        with self.assertRaises(ValueError):self.cmd('promote')
        with self.assertRaises(ValueError):self.cmd('publish')
    def test_current_version(self):
        self.v2()
        self.assertEqual(self.bot.versions.current('desktop',1)[1],(2,1))
        self.assertEqual(self.lib.view()[0]['path'],['列表 · 读数'])
        self.assertEqual(self.bot.versions.current('sequence',1)[1],(1,0))
        with self.assertRaises(ValueError):self.cmd('promote')
    def test_reopen(self):
        self.v2();self.native.pages[0]=False;self.inspect()
        self.assertFalse(self.bot.data['changes'])
        self.cmd('run')
        self.assertFalse(self.bot.data['canSave'])
        self.assertEqual(self.lib.view()[0]['uses'],2)
    def test_previously_verified_version(self):
        self.v2();self.history();self.cmd('switch',revision=1)
        self.native.pages[0]=False
        self.inspect();self.cmd('run')
        self.assertEqual(self.bot.data['known'],2)
        self.assertFalse(self.bot.data['canSave'])
        self.assertEqual(self.bot.head[0],1)
    def test_matches_original(self):
        self.v2();self.native.alias=False;self.native.pages[0]=False
        self.inspect();self.cmd('run')
        self.assertEqual(self.bot.data['known'],1)
        self.assertFalse(self.bot.data['canSave'])
        self.assertEqual(self.bot.head[0],2)
    def test_snapshot(self):
        self.v2();self.cmd('publish')
        self.assertEqual(len(self.bot.data['hashes']),3)
        with self.assertRaises(ValueError):self.cmd('publish')
    def test_rollback_redo(self):
        self.v2();self.history()
        self.cmd('switch',revision=1)
        self.assertEqual(self.bot.head,(1,2))
        self.cmd('switch',revision=2)
        self.assertEqual(self.bot.head,(2,3))
        self.assertEqual(len(self.bot.data['versions']),2)
    def test_unknown_revision(self):
        self.v2();self.history()
        for v in [1.5,True,-1,0,3,2]:
            with self.assertRaises(ValueError):self.cmd('switch',revision=v)
        self.assertEqual(self.bot.head,(2,1))
    def test_previous_head_stale(self):
        self.v2();self.native.pages[0]=False;self.inspect()
        head=self.bot.versions.switch(self.bot.src,self.bot.head,1)
        self.bot.versions.switch(self.bot.src,head,2)
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertEqual(self.native.calls,[0])
    def test_version_cannot_expand(self):
        self.renamed()
        for key,new in [('fields',['数量']),('identity','c'*64)]:
            p=deepcopy(self.bot.proposal);p['roles'][0]['spec'][key]=new
            with self.assertRaises(ValueError):self.bot.versions.compatible(self.bot.src,p)
    def test_damaged_store(self):
        self.v2()
        self.db.execute("UPDATE skill_versions22 SET checksum='bad'")
        with self.assertRaises(ValueError):self.find()
    def test_no_runtime_values(self):
        self.v2()
        raw=self.db.execute('SELECT body FROM skill_versions22').fetchone()[0]
        for s in ['窗口甲','"token"','"value"','"ticket"','"title"','"rect"','"pid"','"root"','"33"']:
            self.assertNotIn(s,raw)
    def test_cancel_scope(self):
        self.inspect();self.cmd('clear')
        self.assertFalse(self.bot.targets or self.bot.options or self.bot.axes)
        self.assertFalse(self.native.calls)

if __name__=='__main__':unittest.main()
