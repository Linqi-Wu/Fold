"""Offline tests for authorization, recovery, stopping rules and independent reads."""
import sqlite3,time,unittest
from unittest.mock import patch,Mock
from desktop_flow import DesktopFlow
from test_stage9 import Fake,item
from visual_pilot import parse,options,safe
from grounding import VisualStop
from sight import Frame,digits
from PIL import Image

class NativeFake(Fake):
    def exchange(self,window,**kw):
        kw.pop('sight',None)
        if kw.get('op') in ('list','expand'):
            self.requests.append(kw)
            for c in self.data[window['app']]:
                if c['token']==kw['token']:c['active']=True
            return dict(applied=True)
        return super().exchange(window,**kw)

class VisionChecks(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
        self.api=NativeFake()
        self.bot=DesktopFlow(self.db,native=self.api)
        self.act('attach',titles=['A','B'])
        self.frame=Mock()
        self.frame.same.return_value=True
        self.frame.decide.return_value={'next':'C1'}
        self.frame.read.return_value=('71','snippet',dict(model='Qwen4 + UIA'))
        self.frame.localize.return_value=({'model':'Holo3.1-4B'},'thumb')
        self.frame.confirm_chart.return_value=('23','thumb',dict(model='Holo3.1-4B + Qwen4'))
        delay=patch('time.sleep');delay.start();self.addCleanup(delay.stop)
    def act(self,cmd,**kw):self.bot.act(dict(cmd=cmd,**kw))
    def plan(self,mode='read',name='合计',limit=6):
        goal='将合计填入 B 的数量' if mode=='transfer' else '查找'+name
        with patch('visual_pilot.completion',return_value=dict(mode=mode,name=name,dst='数量' if mode=='transfer' else '')):
            self.act('pilotPlan',goal=goal,limit=limit)
        self.p=self.bot.pilot
        self.p.frame=lambda *a:self.frame
    def run_task(self,step=False):
        self.act('pilotStep' if step else 'pilotRun',ticket=self.bot.ticket,resume=True)
    def test_no_observation_before_approval(self):
        self.plan()
        self.assertFalse(self.api.requests);self.assertEqual(self.p.rounds,0)
        self.assertRaises(ValueError,self.act,'pilotRun',ticket='bad')
        self.assertFalse(self.api.requests)
    def test_parse_extra_keys(self):
        with patch('visual_pilot.completion',return_value=dict(mode='read',name='合计',dst='',button='OK')):
            self.assertRaises(ValueError,parse,'合计',True)
    def test_goal_input(self):
        with patch('visual_pilot.completion') as fn:
            for bad in ['提交表单','支付','运行脚本','删除','密码','上传','x'*300,'a\nb',None]:
                self.assertRaises(ValueError,parse,bad,True)
            fn.assert_not_called()
    def test_literal_only(self):
        with patch('visual_pilot.completion',return_value=dict(mode='read',name='净额',dst='')):
            self.assertRaises(ValueError,parse,'查看合计',False)
    def test_transfer_intent(self):
        with patch('visual_pilot.completion',return_value=dict(mode='transfer',name='合计',dst='数量')):
            for goal,b in [('查看合计和 B 数量',True),('合计填入数量',True),('合计填入 B 的数量',False),('合计填入 B 的件数',True)]:
                self.assertRaises(ValueError,parse,goal,b)
    def test_stop_without_approval(self):
        self.plan()
        self.act('cancel')
        self.assertRaises(ValueError,self.run_task)
        self.assertFalse(self.api.requests)
    def test_expired_grant(self):
        self.plan();self.bot.deadline=0
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_modes(self):
        self.plan()
        for cmd in ['tab','save','pilotPlan','transfer','begin','run']:
            self.assertRaises(ValueError,self.act,cmd)
    def test_bad_limits(self):
        for limit in (0,-3,True,'4',11,None):self.assertRaises(ValueError,self.plan,limit=limit)
    def test_credential(self):
        self.plan();self.api.errors=['private']
        self.assertRaises(ValueError,self.run_task)
        self.frame.read.assert_not_called();self.frame.decide.assert_not_called()
    def test_modal_stop(self):
        self.plan();self.api.errors=['modal']*8
        self.assertRaises(ValueError,self.run_task)
        self.assertFalse(self.api.requests);self.assertEqual(self.p.rounds,4)
    def test_duplicate(self):
        self.api.data['A'].append(item('read','合计','42'));self.plan()
        self.assertRaises(ValueError,self.run_task)
        self.assertFalse(self.api.requests)
    def test_selection(self):
        self.plan('navigate','汇总');self.run_task()
        self.assertEqual(self.bot.state,'pilot_done')
        self.assertEqual(len(self.p.path),1)
    def test_lists_and_groups(self):
        for op in ['list','expand']:
            self.api.data['A']=[item(op,'季度回顾')]
            self.plan('navigate','季度回顾');self.run_task()
            self.assertEqual(self.bot.state,'pilot_done')
            self.assertEqual(self.api.requests[-1]['op'],op)
    def test_skip_selected(self):
        self.plan('navigate','明细');self.run_task()
        self.assertFalse(self.api.requests);self.frame.localize.assert_called_once()
    def test_deny_raw_coordinates(self):
        self.plan('navigate','汇总');self.frame.decide.return_value={'next':'C1','x':124}
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_bad_choice(self):
        self.plan('navigate','汇总');self.frame.decide.return_value={'next':'C53'}
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_disabled_unknown_ambiguous(self):
        items=[item('tab','发送'),item('tab','薪资密码'),item('key','添加'),item('tab','点击'),item('tab','点击'),item('tab','资料',active=True)]
        self.assertEqual(options(items,'A',set()),{})
        self.assertFalse(safe('保存'));self.assertFalse(safe('运行命令'))
    def test_visual_miss(self):
        self.plan('navigate','汇总')
        self.frame.localize.side_effect=VisualStop('no')
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_pixel_change_replan(self):
        self.plan('navigate','汇总')
        self.frame.same.side_effect=[False,True]
        self.run_task()
        self.assertEqual(len(self.api.requests),1);self.assertEqual(self.p.replans,1)
        self.assertEqual(self.frame.decide.call_count,2)
    def test_target_changed(self):
        self.plan('navigate','汇总');self.api.actions=['changed']
        self.run_task();self.assertEqual(self.p.replans,1);self.assertEqual(self.frame.decide.call_count,2)
    def test_not_confirmed(self):
        self.plan('navigate','汇总');self.api.actions=['unconfirmed']
        self.assertRaises(ValueError,self.run_task);self.assertEqual(len(self.api.requests),1)
    def test_no_replay_when_verify_fails(self):
        self.plan('navigate','汇总');self.api.ignore=True
        self.assertRaises(ValueError,self.run_task);self.assertEqual(len(self.api.requests),1)
    def test_steps_bounded(self):
        self.plan('navigate','不存在',limit=1)
        self.assertRaises(ValueError,self.run_task);self.assertEqual(len(self.api.requests),1)
    def test_pause_after_model(self):
        self.plan('navigate','汇总')
        def decision(*args):
            self.bot.interrupted=lambda:True
            return dict(next='C1')
        self.frame.decide.side_effect=decision
        self.run_task()
        self.assertEqual(self.bot.state,'pilot_pause');self.assertFalse(self.api.requests)
        self.bot.interrupted=lambda:False;self.frame.decide.side_effect=None
        self.run_task();self.assertEqual(self.bot.state,'pilot_done')
    def test_pause_expired(self):
        self.plan('navigate','汇总');self.bot.interrupted=lambda:True
        self.run_task();self.p.expires=0;self.bot.interrupted=lambda:False
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_single_step(self):
        self.plan('navigate','另一页')
        self.run_task(True);self.assertEqual(self.bot.state,'pilot_pause')
        self.assertEqual(len(self.api.requests),1)
    def test_window_metric(self):
        self.plan();self.run_task()
        self.assertIn('71',self.p.result);self.assertFalse(self.api.requests)
    def test_chart_is_read_only(self):
        self.plan('read','峰值')
        self.frame.decide.return_value=dict(next='READ',value='23')
        self.run_task();self.assertIn('仅供核对',self.p.result)
        self.assertRaises(ValueError,self.act,'fill',ticket='');self.assertFalse(self.api.requests)
    def test_untrusted_chart(self):
        self.plan('transfer')
        self.api.data['A'].pop()
        self.frame.decide.return_value=dict(next='READ',value='23')
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_text_denied(self):
        self.plan('text','单位');self.frame.decide.return_value=dict(next='QUOTE',text='密码123')
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_reject_chart_mismatch(self):
        f=Frame.__new__(Frame);f.im=Image.new('RGB',(600,200))
        with patch('sight.propose',return_value=(300,100)),patch('sight.image_answer',return_value=dict(label='峰值',value='22')):
            self.assertRaises(ValueError,f.confirm_chart,'峰值','23')
    def test_reject_metric_mismatch(self):
        f=Frame.__new__(Frame);f.im=Image.new('RGB',(600,200));f.pos=(0,0)
        with patch('sight.image_answer',return_value=dict(value='18')):
            self.assertRaises(ValueError,f.read,'合计',dict(rect=(20,30,110,65),value='71'))
    def test_transfer(self):
        self.plan('transfer');self.run_task()
        self.assertEqual(self.bot.state,'value');self.assertFalse(self.api.requests)
        self.act('fill',ticket=self.bot.ticket)
        self.assertEqual(len(self.api.requests),1)
        self.assertRaises(ValueError,self.act,'fill',ticket='')
        self.assertEqual(len(self.api.requests),1)
    def test_guard_approval(self):
        self.plan('transfer');self.run_task()
        self.api.data['A'].append(item('list','其他项目',active=True))
        self.assertRaises(ValueError,self.act,'fill',ticket=self.bot.ticket)
        self.assertFalse(self.api.requests)
    def test_no_copy_if_changed(self):
        self.plan('transfer');self.run_task();self.api.data['A'][-1]['value']='45'
        self.assertRaises(ValueError,self.act,'fill',ticket=self.bot.ticket)
        self.assertFalse(self.api.requests)
    def test_occupied(self):
        self.api.data['B'][-1]['blank']=False;self.plan('transfer')
        self.assertRaises(ValueError,self.run_task);self.assertFalse(self.api.requests)
    def test_cleanup(self):
        self.plan();self.run_task();self.act('cancel')
        self.assertIsNone(self.bot.view()['pilot'])
        self.assertNotIn('snippet',str(self.bot.view()))
        self.assertFalse(self.bot.recipes())
    def test_digits(self):
        for bad in (True,1.3,'-21','003','12345678','十一','1\n'):self.assertFalse(digits(bad))
