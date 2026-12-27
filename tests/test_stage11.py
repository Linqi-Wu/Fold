"""Offline tests exercise dispatch contracts without touching the desktop."""
import sqlite3,unittest,time
from unittest.mock import patch,Mock
from PIL import Image
from action_engine import catalog,plan,validate,allowed,literal,ActionEngine
from desktop_flow import DesktopFlow
from test_stage9 import item,Fake
from uia_text import repair_surrogates,remove_private_use_chars
from window_input import path,concordant,pack,Surface,list_action

class Stub(Fake):
    def __init__(self):
        super().__init__()
        self.data['A'] += [item('tick','显示网格'),item('type','备注'),item('surface','数据画布')]
        self.errors11=None
    def verify(self,t):return t
    def exchange(self,w,**kw):
        if kw.pop('engine',False):
            if self.errors11:return {'error':self.errors11}
            if kw.get('op'):
                self.requests.append(kw)
                if self.actions:return dict(error=self.actions.pop(0))
                return dict(applied=True,proof='equal' if kw['op']=='type' else kw['value'])
        return super().exchange(w,**kw)

class Actions(unittest.TestCase):
    def setUp(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        self.api=Stub();self.d=DesktopFlow(db,native=self.api)
        self.act('attach',titles=['A','B'])
    def act(self,cmd,**kw):self.d.act(dict(cmd=cmd,**kw))
    def start(self,role='A'):
        self.act('actOpen',role=role)
        self.opts={k:n for n,(c,k,x) in self.d.engine.options.items()}
    def ready(self):
        self.start();self.act('actPrepare',id=self.opts['checkbox'])
    def run_step(self):self.act('actRun',ticket=self.d.ticket)
    def test_enumeration_has_no_side_effect(self):
        self.start()
        self.assertFalse(self.api.requests)
        self.assertFalse(self.d.view()['engine']['preview'])
    def test_known_app_deny(self):
        for name in ['pwSH','conhost','chrome','cmd','Palworld','explorer_test_password']:
            key='title' if name.endswith('password') else 'app'
            self.d.targets['A'][key]=name
            self.assertRaises(ValueError,self.start)
    def test_unknown_window(self):
        self.assertRaises(ValueError,self.start,'C')
    def test_sensitive_control(self):
        self.api.errors11='private'
        self.assertRaisesRegex(ValueError,'密码',self.start)
    def test_one_shot(self):
        self.ready();ticket=self.d.ticket
        self.run_step()
        self.assertRaises(ValueError,self.act,'actRun',ticket=ticket)
        self.assertEqual(len(self.api.requests),1)
    def test_no_ticket(self):
        self.ready();self.assertRaises(ValueError,self.act,'actRun')
        self.assertFalse(self.api.requests)
    def test_expiration(self):
        self.ready();self.d.deadline=time.monotonic()-1
        self.assertRaisesRegex(ValueError,'过期',self.run_step)
        self.assertFalse(self.api.requests)
    def test_reject_clears(self):
        self.ready();self.act('cancel')
        self.assertFalse(self.d.ticket or self.d.engine or self.api.requests)
    def test_old_step(self):
        self.ready();self.api.data['A'][0]['token']='other'
        self.assertRaisesRegex(ValueError,'失效',self.run_step)
        self.assertFalse(self.api.requests)
    def test_pause(self):
        self.ready();self.d.interrupted=lambda:True
        self.assertRaises(ValueError,self.run_step)
        self.assertFalse(self.api.requests)
    def test_stale_start(self):
        self.ready();self.assertRaises(ValueError,self.start)
        self.assertRaises(ValueError,self.act,'begin')
    def test_changed_during_planning(self):
        self.start()
        def f(*args):
            self.api.data['A'][0]['token']='different'
            return dict(id=self.opts['checkbox'],arg='')
        with patch('action_engine.completion',side_effect=f):
            self.assertRaisesRegex(ValueError,'失效',self.act,'actPrepare',goal='勾选显示网格')
        self.assertFalse(self.d.ticket)
    def test_unknown_response_stops(self):
        self.ready();self.api.actions=['unconfirmed']
        self.assertRaises(ValueError,self.run_step)
        self.assertEqual(len(self.api.requests),1)
        self.assertEqual(self.d.state,'act_stop')
    def test_no_persist(self):
        self.start();self.act('actPrepare',id=self.opts['type'],arg='本周')
        self.run_step()
        self.assertFalse(self.d.recipes())
        self.act('cancel')
        self.assertNotIn('本周',str(self.d.view()))
    def test_no_capture_without_consent(self):
        self.start()
        with patch('action_engine.Surface') as cls:
            self.assertRaises(ValueError,self.act,'actPrepare',id=self.opts['click'],arg='右侧')
            cls.assert_not_called()
    def test_visual_confirmation(self):
        self.start()
        with patch('action_engine.Surface') as cls:
            self.act('actPrepare',id=self.opts['drag'],arg='青松',end='湖畔',visual=True)
            self.assertRaises(ValueError,self.run_step)
            cls.return_value.dispatch.assert_not_called()
    def test_human_check_separate(self):
        self.start()
        with patch('action_engine.Surface') as cls:
            self.act('actPrepare',id=self.opts['click'],arg='青松',visual=True)
            self.act('actRun',ticket=self.d.ticket,pointsChecked=True)
            self.assertEqual(self.d.state,'act_check')
            self.act('actMark',ok=False)
            self.assertEqual(self.d.state,'act_stop')
            cls.return_value.dispatch.assert_called_once()
    def test_window_b(self):
        self.start('B')
        self.assertEqual(self.d.view()['engine']['role'],'B')
        self.assertNotIn('type',self.opts)
    def test_hidden_metadata(self):
        self.start()
        self.assertNotIn('token',str(self.d.engine.view()))
        self.assertNotIn('hwnd',str(self.d.engine.view()))
    def test_uia_scroll_simulation(self):
        self.api.data['A'].append(item('scroll','视图','12'))
        self.start()
        self.act('actPrepare',id=self.opts['scroll'],arg='向下')
        self.run_step()
        self.assertEqual(self.api.requests[-1]['value'],'down')

class Rules(unittest.TestCase):
    def test_cleanup_icons(self):
        self.assertEqual(remove_private_use_chars('\ue900名称\U000fd001'),'名称')
        self.assertEqual(repair_surrogates('\ud83d\udc15\udcf0'),'🐕�')
    def test_private_char_duplicates(self):
        self.assertFalse(catalog([item('tick','清单'),item('tick','\ue000清单')]))
    def test_disallowed(self):
        for s in ('删除','确认','保存并退出','支付','发出','清空','提交','购买','install','password','登录','复制令牌','运行脚本','授权','发送','发布'):
            self.assertFalse(allowed(s),s)
    def test_fields(self):
        for s in ('',' 文字','\\n','一\n二','mailto:abc','foo@bar.com','13810001000','abc' * 22,'+abc','{ENTER}','F:/','支付'):
            self.assertFalse(literal(s),s)
        self.assertTrue(literal('测试 A-2，中文。'))
    def test_bounds(self):
        for a in ['-1','101','50.2','+2','abc','٣','30']:
            self.assertRaises(ValueError,validate,'slider',item('slider','缩放','30/0/100'),a,'')
    def test_keys(self):
        for a in ['Ctrl+A','回车','删除','Alt+F4','cmd','Esc']:
            self.assertRaises(ValueError,validate,'key',{},a,'')
    def test_no_unsafe_scroll(self):
        self.assertRaises(ValueError,validate,'wheel',{},'向左','')
    def test_drag_requires_dest(self):
        for end in ('青松','','购买','0;rm'):
            self.assertRaises(ValueError,validate,'drag',{},'青松',end)
    def test_nonempty(self):
        self.assertRaises(ValueError,validate,'type',{'blank':False},'内容','')
    def test_bad_model(self):
        opts=catalog([item('type','备注')])
        for x in [{},dict(id='E2',arg='x'),dict(id='E1',arg='x',code=2),dict(id='E1',arg='内容'),dict(id='E1',arg='备')]:
            with patch('action_engine.completion',return_value=x):
                self.assertRaises(ValueError,plan,'在备注中输入“x”',opts)
    def test_no_autoclick(self):
        with patch('action_engine.completion') as ask:
            self.assertRaises(ValueError,plan,'选择画布',catalog([item('surface','画布')]))
            ask.assert_not_called()
    def test_packing_negative(self):
        self.assertEqual(pack(-2,-1),0xfffffffe)
        self.assertRaises(ValueError,pack,40000,0)
    def test_path(self):
        points=[(100,200),(320,80)]
        track=path(points)
        self.assertEqual(len(track),12)
        self.assertEqual(track[-1],points[-1])
        self.assertTrue(all(100<=a<=320 and 80<=b<=200 for a,b in track))
        self.assertRaises(ValueError,path,[(11,15),(12,16)])
    def test_disagreement(self):
        with patch('window_input.propose',side_effect=[(50,100),(120,100)]):
            self.assertRaises(ValueError,concordant,Image.new('RGB',(200,200)),'目标')
    def test_off_edge(self):
        with patch('window_input.propose',return_value=(3,50)):
            self.assertRaises(ValueError,concordant,Image.new('RGB',(200,200)),'目标')
    def test_unequal_image(self):
        s=Surface.__new__(Surface);s.full=Image.new('RGB',(200,200));s.origin=(0,0)
        s.snapshot=lambda:(s.origin,Image.new('RGB',(200,200),'red'),None)
        self.assertRaises(ValueError,s.same)
    def test_stale_list(self):
        with patch('window_input.check_child',return_value=1),patch('window_input.list_state',return_value=(1,0,5)),patch('window_input.msg') as f:
            self.assertRaises(ValueError,list_action,{}, {},(0,0,5),'key','向下')
            f.assert_not_called()
    def test_key_release_after_error(self):
        with patch('window_input.check_child',return_value=1),patch('window_input.list_state',return_value=(1,0,5)),patch('window_input.msg',side_effect=[ValueError(),0]) as f,patch('window_input.gui.IsChild',return_value=True),patch('window_input.win32process.GetWindowThreadProcessId',return_value=(2,2)):
            self.assertRaises(ValueError,list_action,dict(root=3,pid=2),{},(1,0,5),'key','向下')
            self.assertEqual(f.call_args.args[1],0x101)

if __name__=='__main__':unittest.main()
