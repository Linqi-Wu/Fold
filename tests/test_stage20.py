"""Deterministic checks for demonstration capture and the two review boundaries."""
from pathlib import Path
import sqlite3,tempfile,unittest
from unittest.mock import patch
from teaching20 import Teacher,Trace,documents,metadata,publish
from route_skills import signature

ID='a'*64
def c(name,active=False,op='list',enabled=True):
    return dict(name=name,active=active,op=op,enabled=enabled)
def page(i=0,n=2,op='list'):
    return [c('部门'+str(j),j==i,op) for j in range(n)]
def end():
    return page(1)+[c('采样次数',op='metric')]
def change(t,a):
    assert not t.observe(a)
    assert t.observe(a)

class Paths(unittest.TestCase):
    def test_only_metadata(self):
        for name in ['value','token','rect','id','hwnd','image','password']:
            with self.subTest(name=name),self.assertRaises(ValueError):
                metadata(dict(items=[dict(c('内容'),**{name:'x'})]))
    def test_no_ambiguous_types(self):
        for item in [c('内容',1),c('内容',op='edit'),c('内容',op='button'),c('内容',enabled=None)]:
            with self.assertRaises(ValueError):metadata(dict(items=[item]))
    def test_private(self):
        with self.assertRaisesRegex(ValueError,'密码'):metadata(dict(error='private',items=[]))
    def test_size(self):
        with self.assertRaises(ValueError):metadata(dict(items=page(n=65)))
    def test_sensitive_labels(self):
        self.assertEqual(metadata(dict(items=[c('账号'),c('密码'),c('登录'),c('付款'),c('导出'),c('列表')])),[c('列表')])
    def test_no_candidates(self):
        for items in [[],[c('概况',True)],[c('类别'),c('类别')],[c('信息',enabled=False)]]:
            with self.assertRaises(ValueError):Trace(items)
    def test_stable(self):
        t=Trace(page())
        for items in [end(),page(),list(reversed(page()))]:
            self.assertFalse(t.observe(items))
        self.assertFalse(t.path)
        self.assertIsNone(t.pending)
    def test_running_change(self):
        t=Trace(page())
        t.observe(end())
        with self.assertRaises(ValueError):t.draft(ID,'read',['采样次数'])
    def test_types(self):
        for op in ['tab','list','expand']:
            t=Trace(page(op=op))
            change(t,page(1,op=op))
            draft=t.draft(ID,'navigate',['部门1'])
            self.assertEqual(draft['path'],[dict(name='部门1',op=op,after=signature(page(1,op=op)))])
    def test_loop(self):
        t=Trace(page(0,3))
        for i in (1,2,1):change(t,page(i,3))
        self.assertEqual(t.count,3)
        self.assertEqual([x['name'] for x in t.path],['部门1'])
        change(t,page(0,3))
        self.assertFalse(t.path)
    def test_new_field_alone(self):
        t=Trace(page())
        with self.assertRaises(ValueError):change(t,page()+[c('数量',op='metric')])
    def test_multiple_changes(self):
        t=Trace(page(0,3))
        with self.assertRaises(ValueError):change(t,[c('部门0'),c('部门1',True),c('部门2',True)])
    def test_type_drift(self):
        with self.assertRaises(ValueError):change(Trace(page()),page(1,op='tab'))
    def test_inactive_candidate(self):
        with self.assertRaises(ValueError):change(Trace(page()),[c('部门0'),c('部门1',True,enabled=False)])
    def test_duplicate_fields(self):
        t=Trace(page())
        change(t,end()+[c('采样次数',op='metric')])
        with self.assertRaises(ValueError):t.draft(ID,'read',['采样次数'])
    def test_goals(self):
        t=Trace(page());change(t,end())
        self.assertEqual(t.draft(ID,'read',['采样次数'])['fields'],['采样次数'])
        for mode,values in [('read',[]),('read',['采样次数']*2),('read',['部门1']),('read',['概况']),
             ('navigate',['部门0']),('navigate',['采样次数']),('tap',['部门1']),('read',['甲','乙','丙','丁'])]:
            with self.assertRaises(ValueError):t.draft(ID,mode,values)
    def test_limit(self):
        t=Trace(page(0,10))
        for i in range(1,9):change(t,page(i,10))
        self.assertEqual(len(t.draft(ID,'navigate',['部门8'])['path']),8)
        with self.assertRaises(ValueError):change(t,page(9,10))
    def test_backtrack_budget(self):
        t=Trace(page())
        for i in range(24):change(t,page(1-i%2))
        with self.assertRaises(ValueError):change(t,page(1))

class Window:
    def __init__(self):
        self.items=page()
        self.app='Atlas'
        self.identity=ID
        self.calls=[]
        self.error=None
    def connect(self,title):
        return dict(title=title,app=self.app,identity=self.identity)
    def verify(self,t):
        if self.identity!=t['identity']:raise ValueError('窗口已变化')
    def exchange(self,t,**kwargs):
        self.verify(t)
        self.calls.append(kwargs)
        if self.error:return dict(error=self.error)
        return dict(items=self.items)

class Consent(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        self.now=1
        self.native=Window()
        self.bot=Teacher(self.root,db,native=self.native,clock=lambda:self.now)
    def cmd(self,cmd,**kw):
        self.bot.act(dict(cmd=cmd,ticket=self.bot.data['ticket'],**kw))
    def start(self):
        self.cmd('prepare',title='观测台')
        self.cmd('start')
    def advance(self):
        self.native.items=end()
        for _ in range(2):self.now+=1;self.bot.poll()
    def draft(self):
        self.start();self.advance()
        self.cmd('finish')
        self.cmd('choose',mode='read',fields=['采样次数'])
    def test_explicit_scope(self):
        self.cmd('prepare',title='观测台')
        self.bot.poll()
        self.assertFalse(self.native.calls)
        with self.assertRaises(ValueError):self.bot.act(dict(cmd='start'))
    def test_app_block(self):
        for name in ['Palworld','cmd','msedge','Outlook']:
            self.native.app=name
            with self.assertRaises(ValueError):self.cmd('prepare',title='观测台')
        self.assertFalse(self.native.calls)
    def test_title_block(self):
        for title in ['',None,'桌面\n数据','账号密码','a'*201]:
            with self.assertRaises(ValueError):self.cmd('prepare',title=title)
    def test_private_after_start(self):
        self.start()
        self.now+=1;self.native.error='private'
        with self.assertRaises(ValueError):self.bot.poll()
        self.assertEqual(self.bot.state,'failed')
        self.assertFalse(self.bot.recording)
        self.assertIsNone(self.bot.target)
    def test_expired_scope(self):
        self.cmd('prepare',title='观测台');self.now+=310
        with self.assertRaises(ValueError):self.cmd('start')
        self.assertFalse(self.native.calls)
    def test_pause_budget(self):
        self.start();self.cmd('pause')
        self.now+=301
        with self.assertRaises(ValueError):self.bot.poll()
        self.assertIsNone(self.bot.trace)
    def test_pause_change(self):
        self.start();self.cmd('pause')
        before=len(self.native.calls)
        self.advance()
        self.assertEqual(before,len(self.native.calls))
        with self.assertRaises(ValueError):self.cmd('resume')
        self.assertEqual(self.bot.state,'failed')
    def test_no_effect(self):
        self.start()
        with self.assertRaises(ValueError):self.cmd('finish')
        self.assertTrue(self.bot.recording)
    def test_cancel(self):
        self.start();self.cmd('clear')
        self.advance()
        self.assertFalse(self.bot.recording)
        self.assertEqual(len(self.native.calls),1)
        self.assertFalse(self.bot.data['steps'])
        self.assertFalse(self.bot.view()['library'])
    def test_replacement(self):
        self.start()
        self.native.identity='b'*64
        with self.assertRaises(ValueError):self.advance()
        self.assertFalse(self.bot.recording)
    def test_stale_ticket(self):
        self.start();old=self.bot.data['ticket'];self.cmd('pause')
        with self.assertRaises(ValueError):self.bot.act(dict(cmd='resume',ticket=old))
        self.assertEqual(self.bot.state,'paused')
    def test_restricted_scans(self):
        self.draft()
        self.assertTrue(all(x==dict(sight=True,observeOnly=True,labels=[]) for x in self.native.calls))
        self.assertFalse(self.bot.data['result'])
        self.assertEqual(self.bot.data['steps'],['列表 · 部门1'])
    def test_wrong_app(self):
        self.draft();self.native.identity='b'*64
        with self.assertRaises(ValueError):self.cmd('bind',title='另一个窗口')
        self.assertIsNone(self.bot.bound)
    def test_draft_not_committed(self):
        self.draft()
        self.cmd('bind',title='观测台')
        for cmd in ('export','save','choose','start'):
            with self.assertRaises(ValueError):self.cmd(cmd)
        self.assertFalse(self.bot.view()['library'])
    def test_goal_not_in_demo(self):
        self.start();self.advance();self.cmd('finish')
        with self.assertRaises(ValueError):self.cmd('choose',mode='read',fields=['温度'])
        self.cmd('choose',mode='navigate',fields=['部门1'])
        self.assertEqual(self.bot.spec['mode'],'navigate')
    def test_declared_goal(self):
        with patch('teaching20.parse_goal',return_value=('read',['采样次数'])):
            self.cmd('prepare',title='观测台',goal='读取采样次数')
        self.cmd('start');self.advance();self.cmd('finish')
        self.assertEqual(self.bot.state,'draft')
        self.assertTrue(all(x['labels']==['采样次数'] for x in self.native.calls))
    def test_wrong_start(self):
        self.draft();self.cmd('bind',title='观测台')
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertEqual(self.bot.state,'draft')
        self.assertFalse(any('op' in x for x in self.native.calls))
    def verified(self):
        self.draft()
        self.bot.data.update(result=[dict(name='采样次数',value='731')],stamp='2026-12-19',dest='新日报',exported=False)
        self.bot.seal=self.bot.digest()
        self.bot.challenge('verified','通过')
    def test_result_changed(self):
        self.verified()
        self.bot.data['result'][0]['value']='0'
        with self.assertRaises(ValueError):self.cmd('save',name='巡检')
        with self.assertRaises(ValueError):self.cmd('export')
        self.assertFalse(list(self.root.iterdir()))
    def test_name_and_repeat(self):
        self.verified()
        with self.assertRaises(ValueError):self.cmd('save',name='密码')
        self.cmd('save',name='巡检')
        with self.assertRaises(ValueError):self.cmd('save',name='巡检二')
        self.assertEqual(len(self.bot.view()['library']),1)
        self.assertFalse(list(self.root.iterdir()))
    def test_disabled_after_bind(self):
        self.verified()
        self.cmd('save',name='巡检')
        self.cmd('use',title='观测台',id=1)
        self.bot.d.routes.toggle(1,False)
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(any('op' in x for x in self.native.calls))
    def test_new_directory(self):
        self.verified();self.cmd('export')
        with self.assertRaises(ValueError):self.cmd('export')
        self.assertEqual({p.name for p in (self.root/'新日报').iterdir()},{'读数.xlsx','日报.docx'})
        self.assertFalse(self.bot.view()['library'])
    def test_existing_directory(self):
        self.verified()
        (self.root/'新日报').mkdir()
        p=self.root/'新日报'/'日报.docx'
        p.write_bytes(b'old')
        with self.assertRaises(ValueError):self.cmd('export')
        self.assertEqual(p.read_bytes(),b'old')
        self.assertFalse(self.bot.data['exported'])
    def test_reject_formula(self):
        with self.assertRaises(ValueError):documents([dict(name='数量',value='=1+1')],'Atlas','今天')
    def test_scope(self):
        with self.assertRaises(ValueError):publish(self.root,'新日报',{'别的文件':b''})
        with self.assertRaises(ValueError):publish(self.root,'../新日报',{'读数.xlsx':b'','日报.docx':b''})

if __name__=='__main__':unittest.main()
