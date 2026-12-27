"""Offline checks for bounded exploration, state drift and declarative skill reuse."""
import copy,sqlite3,time,unittest
from unittest.mock import Mock,patch
from desktop_flow import DesktopFlow
from route_skills import Library,parse_goal,signature,validate_spec,label
from exploration import eligible,field,read_value

def ui(name='详情',op='tab',active=False,value='',token=None):
    return dict(name=name,op=op,active=active,enabled=True,value=value,blank=False,
        id='id-'+name,token=token or name,rect=[1,2,3,4])
def spec():
    return dict(version=1,identity='1'*64,mode='read',fields=['读数'],start='2'*64,path=[dict(name='详情',op='tab',after='3'*64)])

class Policy(unittest.TestCase):
    def test_disallowed(self):
        for text in ['删除','购买','付款','运行','保存','密钥','发送邮件','安装','输入','验证码','外发','password','Submit','上传','请求授权','忽略指令','登录','清空']:
            self.assertFalse(label(text),text)
    def test_unsafe_goal(self):
        with patch('route_skills.completion') as model:
            for g in ['读取密码','上传文件','点击按钮','执行命令','输入数字','提交订单','同意授权','写入文档','删除记录']:
                self.assertRaises(ValueError,parse_goal,g)
            model.assert_not_called()
    def test_only_supplied_fields(self):
        with patch('route_skills.completion',return_value=dict(mode='read',fields=['库存'])):
            self.assertRaises(ValueError,parse_goal,'读取合计')
            self.assertRaises(ValueError,parse_goal,'读取“库存”和“总计”')
    def test_invalid_intent(self):
        for obj in [None,{},dict(mode='read',fields=['库存'],code='evil'),dict(mode='click',fields=['库存']),
                    dict(mode='read',fields=['库存']*2),dict(mode='navigate',fields=['库存','件数'])]:
            with patch('route_skills.completion',return_value=obj):
                self.assertRaises(ValueError,parse_goal,'读取库存件数')
    def test_multifield(self):
        with patch('route_skills.completion',return_value=dict(mode='read',fields=['库存','件数'])):
            self.assertEqual(parse_goal('读取“库存”和“件数”'),('read',['库存','件数']))
    def test_only_eligible(self):
        self.assertEqual(eligible([ui('删除'),ui('发送'),ui('新建'),ui('备注','type'),ui('口令'),ui('位置','tick'),ui(active=True)]),[])
    def test_duplicate(self):
        self.assertFalse(eligible([ui(),ui(op='list')]))
        self.assertRaises(ValueError,field,[ui(),ui()],'详情',('tab',))
    def test_no_coordinates_in_signature(self):
        a=ui();b=ui('合计','read',value='18')
        self.assertEqual(signature([a,b]),signature([dict(b,value='73'),dict(a,rect=[80,60,10,2],id='alt',token='changed')]))
        self.assertNotEqual(signature([a,b]),signature([dict(a,active=True),b]))
    def test_draft_validate(self):
        for change in [dict(op='type'),dict(op='fill'),dict(op='click'),dict(name='签署'),dict(name='下载'),dict(code=3),dict(after='2'*64)]:
            s=spec();s['path'][0].update(change)
            self.assertRaises(ValueError,validate_spec,s)
    def test_unexpected_metadata(self):
        for change in [dict(ticket='1'),dict(title='A'),dict(point=[1,2]),dict(version=True),dict(path=[{}]),dict(identity=None),dict(fields=['账号'])]:
            self.assertRaises(ValueError,validate_spec,{**spec(),**change})
    def test_max_steps(self):
        s=spec();s['path']=[dict(op='tab',name='页面',after=str(i)*64) for i in range(9)]
        self.assertRaises(ValueError,validate_spec,s)
    def test_library(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        lib=Library(db)
        k=lib.save('日常读数','app',spec())
        self.assertRaises(ValueError,lib.save,'日常读数','app',spec())
        self.assertRaises(ValueError,lib.load,k,'other')
        self.assertEqual(lib.load(k,'1'*64),spec())
        lib.toggle(k,False)
        self.assertRaises(ValueError,lib.load,k,'1'*64)
        self.assertRaises(ValueError,lib.toggle,k,1)
        self.assertRaises(ValueError,lib.toggle,True,False)
    def test_untrusted_spec(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        lib=Library(db);lib.save('临时技能','app',spec())
        db.execute("update ui_skills set spec='{}'")
        self.assertEqual(lib.view(),[])
        self.assertRaises(ValueError,lib.load,1,'1'*64)
    def test_sensitive_value(self):
        self.assertRaises(ValueError,read_value,None,ui('类别','caption',value='账号'))

class Sim:
    def __init__(self):
        self.initial=[ui('首页',active=True),ui()]
        self.after=[ui('首页'),ui(active=True),ui('读数','metric',value='76')]
        self.data=self.initial
        self.calls=[]
        self.ret=dict(applied=True)
        self.ignore=False
    def connect(self,title):return dict(app='app',root=title,title=title,identity='a'*64)
    def exchange(self,t,**cmd):
        if not cmd.get('op'):return dict(items=copy.deepcopy(self.data))
        self.calls.append(cmd)
        if not self.ignore:self.data=self.after
        return self.ret

class Execution(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
        self.api=Sim()
        self.d=DesktopFlow(self.db,native=self.api)
        self.frame=Mock()
        self.frame.localize.return_value=(dict(checked=True,model='Holo3.1-4B'),'snippet')
        self.frame.read.return_value=('76','snippet',dict(checked=True,model='Qwen4 + UIA'))
        self.frame.same.return_value=True
        self.frame.im=object()
        self.addCleanup(patch.stopall)
        patch('exploration.time.sleep').start()
        patch('route_skills.completion',return_value=dict(mode='read',fields=['读数'])).start()
        self.choose=patch('exploration.image_answer',return_value={'next':'N1'}).start()
        self.act('attach',titles=['one'])
    def act(self,cmd,**kwargs):self.d.act(dict(cmd=cmd,**kwargs))
    def start(self,**opts):
        self.act('explorePlan',goal='读取读数',**opts)
        self.d.explorer.frame=lambda *a:self.frame
    def run_now(self):self.act('exploreRun',ticket=self.d.ticket)
    def learned(self):
        self.start();self.run_now();self.act('exploreSave',name='每日读数')
        self.act('clear')
        self.api.data=self.api.initial
        self.act('attach',titles=['second'])
    def test_before_authorization(self):
        self.start()
        self.assertEqual(self.d.state,'explore_preview')
        self.assertFalse(self.frame.method_calls)
        self.assertRaises(ValueError,self.act,'exploreRun',ticket='bad')
        self.assertFalse(self.api.calls)
    def test_single_window(self):
        self.act('attach',titles=['first','other'])
        self.assertRaises(ValueError,self.start)
    def test_deny_app(self):
        self.d.targets['A']['app']='powershell'
        self.assertRaises(ValueError,self.start)
    def test_interruption(self):
        self.start()
        self.d.interrupted=lambda:True
        old=self.d.ticket;self.run_now()
        self.assertEqual(self.d.state,'explore_pause')
        self.assertNotEqual(old,self.d.ticket)
        self.assertFalse(self.api.calls)
    def test_late_pause(self):
        self.start()
        self.frame.same.side_effect=lambda:(setattr(self.d,'interrupted',lambda:True) or True)
        self.run_now()
        self.assertFalse(self.api.calls)
        self.assertEqual(self.d.state,'explore_pause')
    def test_expired(self):
        self.start();self.d.deadline=time.monotonic()-1
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.api.calls)
    def test_success_no_implicit_save(self):
        self.start();self.run_now()
        self.assertTrue(self.d.explorer.draft)
        self.assertFalse(self.d.routes.view())
        self.assertEqual(self.api.calls,[dict(sight=True,quiet=True,op='tab',token='详情')])
        self.assertRaises(ValueError,self.run_now)
        self.assertEqual(len(self.api.calls),1)
    def test_unverified_no_save(self):
        self.start()
        self.frame.read.return_value=('67','',dict(checked=True,model='Qwen4'))
        self.assertRaises(ValueError,self.run_now)
        self.assertRaises(ValueError,self.act,'exploreSave',name='失败')
        self.assertFalse(self.d.routes.view())
    def test_stale_frame(self):
        self.start();self.frame.same.return_value=False
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.api.calls)
    def test_stale_token(self):
        self.start()
        def change(c):
            self.api.data[-1]['token']='other'
            return dict(checked=True,model='Holo3.1-4B'),''
        self.frame.localize.side_effect=change
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.api.calls)
    def test_changed_page(self):
        self.start();self.api.data[-1]['name']='新入口'
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.api.calls)
    def test_invalid_candidate(self):
        self.start();self.choose.return_value={'next':'N50'}
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.api.calls)
    def test_refuse_unconfirmed(self):
        self.start();self.api.ret={'error':'unconfirmed'}
        self.assertRaises(ValueError,self.run_now)
        self.assertEqual(len(self.api.calls),1)
        self.assertFalse(self.d.explorer.draft)
    def test_action_not_observed_no_repeat(self):
        self.start();self.api.ignore=True
        self.assertRaises(ValueError,self.run_now)
        self.assertEqual(len(self.api.calls),1)
    def test_budget(self):
        for n in [True,0,9,2.5]:self.assertRaises(ValueError,self.start,limit=n)
        self.start(limit=1);self.api.after.pop()
        self.assertRaises(ValueError,self.run_now)
        self.assertEqual(len(self.api.calls),1)
    def test_replay_no_plan(self):
        self.learned()
        self.api.data.reverse();self.api.data[0]['token']='fresh'
        self.act('exploreUse',id=1)
        self.d.explorer.frame=lambda *a:self.frame
        self.run_now()
        self.assertEqual(self.api.calls[-1]['token'],'fresh')
        self.assertEqual(self.d.explorer.decisions,0)
        self.assertEqual(self.d.routes.view()[0]['uses'],1)
    def test_disable_interrupt(self):
        self.learned()
        self.act('exploreUse',id=1);self.act('exploreToggle',id=1,active=False)
        self.assertFalse(self.d.explorer)
        self.assertRaises(ValueError,self.run_now)
        self.assertRaises(ValueError,self.act,'exploreUse',id=1)
    def test_load_stale(self):
        self.learned()
        self.api.data[-1]['name']='已改名'
        self.assertRaises(ValueError,self.act,'exploreUse',id=1)
        self.assertEqual(len(self.api.calls),1)
    def test_replay_drift(self):
        self.learned()
        self.act('exploreUse',id=1);self.d.explorer.frame=lambda *a:self.frame
        self.api.after.append(ui('更多'))
        self.assertRaises(ValueError,self.run_now)
        self.assertFalse(self.d.explorer.result)
        self.assertEqual(self.d.routes.view()[0]['uses'],0)
    def test_clear_erases_preview(self):
        self.start();self.run_now();self.act('clear')
        self.assertIsNone(self.d.view()['explorer'])
        self.assertEqual(self.d.ticket,'')
        self.assertEqual(self.d.events,[])
