"""Offline state and failure tests. Native windows are only used in phase9_test.py."""
import copy,json,sqlite3,unittest
from unittest.mock import patch
from desktop_flow import DesktopFlow,check_steps,choose

def item(op,name,value='',active=False):
    return dict(op=op,name=name,id=name,enabled=True,active=active,blank=True,value=value,token=name)

class Fake:
    def __init__(self):
        self.data={'A':[item('tab','明细',active=True),item('tab','汇总'),item('read','合计','71')],
                   'B':[item('tab','换算',active=True),item('fill','数量')]}
        self.requests=[];self.errors=[];self.actions=[];self.hits=0
        self.ignore=False
    def connect(self,title):
        return dict(title=title,app=title,root=ord(title),identity='identity'+title)
    def exchange(self,window,**kw):
        r=window['app']
        if not kw:
            if self.errors:return dict(error=self.errors.pop(0))
            return dict(items=copy.deepcopy(self.data[r]))
        self.requests.append(kw)
        if self.actions:return dict(error=self.actions.pop(0))
        if kw['op']=='tab' and not self.ignore:
            for c in self.data[r]:
                if c['op']=='tab':c['active']=kw['token']==c['token']
        elif kw['op']=='fill':
            self.data[r][-1]['blank']=False
            self.data[r].append(item('read','箱数','6'))
        return dict(applied=True)
    def visual(self,*_):
        self.hits+=1
        return None if self.hits==1 else dict(model='Holo3.1-4B')

class DesktopChecks(unittest.TestCase):
    def setUp(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        fake=Fake()
        self.d=db;self.native=fake;self.bot=DesktopFlow(db,native=fake)
        sleeper=patch('desktop_flow.time.sleep');sleeper.start();self.addCleanup(sleeper.stop)
        self.act('attach',titles=['A','B'])
    def act(self,cmd,**kw):self.bot.act(dict(cmd=cmd,**kw))
    def tab(self,visual=False):self.act('tab',role='A',name='汇总',visual=visual)
    def runplan(self):self.act('run',ticket=self.bot.ticket)
    def prep(self):self.act('transfer',src='合计',dst='数量')
    def fill(self):self.act('fill',ticket=self.bot.ticket)
    def store(self):
        self.tab();self.runplan();self.prep();self.fill();self.act('save',name='合计装箱')
    def test_titles(self):
        for t in [[],None,['A','A'],['A','B','C'],['\r'],[False],['']]:
            self.assertRaises(ValueError,self.act,'attach',titles=t)
    def test_unknown(self):
        self.assertRaises(ValueError,self.act,'click',name='确认支付')
    def test_unsupported_steps(self):
        for s in [[],[dict(op='key',role='A',name='删除')],[dict(op='tab',role='A',name='上传')],
                  [dict(op='tab',role='C',name='明细')],[dict(op='tab',role='B',name='密码')],
                  [dict(op='transfer',src='合计',dst='数量')]*2,[dict(op='tab',role='A',name='汇总',point=[1,2])]]:
            self.assertRaises(ValueError,check_steps,s,'AB')
    def test_no_hidden_tokens(self):
        self.assertNotIn('token',str(self.bot.view()['windows']))
    def test_scope(self):
        self.act('attach',titles=['A'])
        self.assertRaises(ValueError,self.prep)
    def test_bad_model(self):
        for result in [None,{},dict(tabs=['Z4']),dict(tabs=[True]),dict(tabs=['A2'],click='run'),dict(tabs=[])]:
            with patch('desktop_flow.completion',return_value=result):
                self.assertRaises(ValueError,choose,'A 汇总',self.bot.items)
    def test_planner_cannot_expand(self):
        with patch('desktop_flow.completion',return_value={'tabs':['A2','B1']}):
            self.assertRaises(ValueError,choose,'A 汇总',self.bot.items)
    def test_planner_missing(self):
        with patch('desktop_flow.completion',return_value={'tabs':['A2']}):
            self.assertRaises(ValueError,choose,'窗口 A 切换到汇总，窗口 B 切换到换算',self.bot.items)
    def test_no_high_risk(self):
        with patch('desktop_flow.completion') as model:
            for s in ('点击提交','删除原件','上传文档','支付','覆盖原文件','我的密码'):
                self.assertRaises(ValueError,choose,s,self.bot.items)
            model.assert_not_called()
    def test_plan_approval(self):
        with patch('desktop_flow.completion',return_value=dict(tabs=['A2'])):
            self.act('plan',goal='A 汇总')
        self.assertEqual(self.native.requests,[])
        self.assertRaises(ValueError,self.act,'run',ticket='wrong')
        self.assertEqual(self.native.requests,[])
    def test_reject(self):
        self.tab();key=self.bot.ticket;self.act('cancel')
        self.assertRaises(ValueError,self.act,'run',ticket=key)
        self.assertFalse(self.native.requests)
    def test_delayed(self):
        self.tab();self.native.errors=['modal','changed'];self.runplan()
        self.assertEqual(self.bot.done,1);self.assertEqual(len(self.native.requests),1)
    def test_persistent_modal(self):
        self.tab();self.native.errors=['modal']*4
        self.assertRaises(ValueError,self.runplan)
        self.assertEqual(len(self.native.errors),1)
        self.assertFalse(self.native.requests)
    def test_identity(self):
        self.tab();self.native.errors=['identity'];self.assertRaises(ValueError,self.runplan)
        self.assertFalse(self.native.requests)
    def test_ambiguous(self):
        self.tab();self.native.data['A'].append(item('tab','汇总'))
        self.assertRaises(ValueError,self.runplan);self.assertFalse(self.native.requests)
    def test_stale_recover(self):
        self.tab();self.native.actions=['changed'];self.runplan()
        self.assertEqual(len(self.native.requests),2);self.assertEqual(self.bot.done,1)
    def test_no_double_select(self):
        self.tab();self.native.ignore=True;self.assertRaises(ValueError,self.runplan)
        self.assertEqual(len(self.native.requests),1)
    def test_skip_existing(self):
        self.act('tab',role='A',name='明细');self.runplan()
        self.assertEqual(self.bot.done,1);self.assertFalse(self.native.requests)
    def test_visual_recovery(self):
        self.tab(True);self.runplan()
        self.assertEqual(self.native.hits,2);self.assertEqual(len(self.native.requests),1)
    def test_copy_two_step(self):
        self.prep();self.assertFalse(self.native.requests)
        self.assertEqual(self.bot.amount,'71')
        self.fill();self.assertEqual(self.native.requests[0]['value'],'71')
    def test_copy_changed(self):
        self.prep();self.native.data['A'][2]['value']='15'
        self.assertRaises(ValueError,self.fill);self.assertFalse(self.native.requests)
    def test_destination_changed(self):
        self.prep();self.native.data['B'][1]['id']='other'
        self.assertRaises(ValueError,self.fill);self.assertFalse(self.native.requests)
    def test_new_tab(self):
        self.prep();self.native.data['A'][0]['active']=False
        self.assertRaises(ValueError,self.fill);self.assertFalse(self.native.requests)
    def test_no_overwrite(self):
        self.prep();self.native.data['B'][-1]['blank']=False
        self.assertRaises(ValueError,self.fill);self.assertFalse(self.native.requests)
    def test_unconfirmed(self):
        self.prep();self.native.actions=['unconfirmed'];self.assertRaises(ValueError,self.fill)
        self.assertEqual(len(self.native.requests),1)
    def test_expired(self):
        self.prep();self.bot.deadline=0;self.assertRaises(ValueError,self.fill)
        self.assertFalse(self.native.requests)
    def test_replay(self):
        self.prep();k=self.bot.ticket;self.fill()
        self.assertRaises(ValueError,self.act,'fill',ticket=k)
        self.assertEqual(len(self.native.requests),1)
    def test_number_only(self):
        for v in ['12x','0.2','-1',' 3','06','10000000','1\n','八']:
            self.native.data['A'][-1]['value']=v
            self.assertRaises(ValueError,self.prep)
        self.assertFalse(self.native.requests)
    def test_record(self):
        self.act('begin');self.assertRaises(ValueError,self.act,'record')
        self.native.data['A'][0]['active']=False
        self.native.data['A'][1]['active']=True
        self.act('record');self.act('save',name='导航')
        self.assertEqual(self.bot.load(1),[dict(op='tab',role='A',name='汇总')])
        self.assertFalse(self.native.requests)
    def test_multiple_changes(self):
        self.act('begin')
        self.native.data['A'][1]['active']=True
        self.native.data['B'].append(item('tab','目录',active=True))
        self.assertRaises(ValueError,self.act,'record');self.assertFalse(self.bot.steps)
    def test_save_verified(self):
        self.tab();self.assertRaises(ValueError,self.act,'save',name='未核对')
    def test_redaction(self):
        self.store()
        spec=json.loads(self.d.execute('select spec from desktop_recipes').fetchone()[0])
        self.assertEqual(set(spec),{'steps','apps'})
        self.assertFalse(any(k in str(spec) for k in ['71','title','token','root','rect','ticket','value']))
        self.assertRaises(ValueError,self.act,'save',name='合计装箱')
    def test_disabled(self):
        self.store();self.act('use',id=1);self.act('toggle',id=1,active=False)
        self.assertRaises(ValueError,self.runplan)
        self.assertRaises(ValueError,self.act,'use',id=1)
    def test_rebind(self):
        self.store();self.act('clear')
        self.assertEqual(self.bot.view()['windows'],[])
        self.assertEqual(self.bot.amount,'')
        self.act('attach',titles=['B','A'])
        self.assertRaises(ValueError,self.act,'use',id=1)
    def test_stored_rule(self):
        self.store();self.d.execute("update desktop_recipes set spec=replace(spec,'transfer','submit')")
        self.assertRaises(ValueError,self.act,'use',id=1)
    def test_reload(self):
        self.store();self.native=Fake();self.native.data['A'][-1]['value']='10'
        self.bot=DesktopFlow(self.d,native=self.native)
        self.act('attach',titles=['A','B']);self.act('use',id=1);self.runplan()
        self.assertEqual(self.bot.amount,'10');self.assertEqual(self.bot.state,'value')
        self.assertEqual(len(self.native.requests),1)
        self.fill();self.assertEqual(self.native.requests[-1]['value'],'10')
