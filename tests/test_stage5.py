"""Deterministic stage 5 safety, routing and recovery checks. No live windows."""
import os,time,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from decimal import Decimal
from server import RUN
from journal import Journal
from experience import Experience
from office_tools import create_document,inspect_document
from office_flow import office_plan,buckets,aggregate,office_content,routed
from wincontrols import ControlSession,window_command
from workflow import Workflows
import agent

STEP={'measure':'件数','group':'店铺'}
def sample(*rows):return {'sheets':[{'rows':[['店铺','件数'],*rows]}]}
def calc(value='0',token='one',**extra):
    item={'op':'key','id':'num5Button','name':'五','enabled':True,'token':token,'active':False}
    return dict(app='calculatorapp',display='显示为 '+value,items=[item],**extra)
class Tests(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        td=tempfile.TemporaryDirectory(dir=RUN);self.addCleanup(td.cleanup)
        self.root=Path(td.name)/'Workspace'
        self.db=Journal(Path(td.name)/'Journal');self.addCleanup(self.db.close)
        self.w=Workflows(self.root,self.db)
        self.exp=Experience(self.db)
    def mock_window(self):
        session=ControlSession.__new__(ControlSession)
        session.app='calculatorapp';session.initial=calc();session.binding={'title':'test'}
        session.exp=self.exp;session.events=[]
        return session
    def src(self):
        f=self.root/'明细.xlsx'
        create_document(f,'[["店铺","件数"],["北仓",10],["西仓",5]]')
        return f
    def cmd(self):
        with patch('office_flow.completion',return_value=STEP):
            return self.w.command('/办公规划 读取“明细.xlsx”，按店铺分组，合计件数，新建“复核.docx”。')
    def test_grouping(self):
        b=buckets(STEP,[sample(['甲','1.25'],['乙','-0.5']),sample(['甲','0.1'])])
        self.assertEqual(sum(b['甲']),Decimal('1.35'))
        self.assertEqual(sum(b['乙']),Decimal('-0.5'))
    def test_bad_numeric(self):
        for bad in ('=12+1','NaN','0x10','00','','.42','1,000','1.00001','3个'):
            self.assertRaises(ValueError,buckets,STEP,[sample(['甲',bad])])
    def test_no_totals(self):
        for t in ('合计','小计','total','=B1'):
            self.assertRaises(ValueError,buckets,STEP,[sample([t,'10'])])
    def test_truncated_source(self):
        v=sample(['甲','7'])
        v['sheets'][0]['clipped']=True
        self.assertRaises(ValueError,buckets,STEP,[v])
    def test_plan(self):
        self.src();out=self.cmd()
        self.assertIn('按店铺分组',out)
        self.assertFalse((self.root/'复核.docx').exists())
        self.assertEqual(self.w.milestones(1),{})
    def test_unsupported(self):
        self.src()
        with patch('office_flow.completion') as llm:
            for g in ('读取“明细.xlsx”，合计件数，新建“外部.cmd”。','读取“明细.xlsx”，合计件数，新建“../其他.pdf”。',
                 '读取“明细.xlsx”，合计件数，新建“新.pdf”，然后提交。','读取“明细.xlsx”，平均件数，新建“新.pdf”。',
                 '合计件数，新建“明细.xlsx”。','读取“明细.xlsx”，合计件数，新建“明细.xlsx”。'):
                self.assertRaises(ValueError,office_plan,self.root,g)
            llm.assert_not_called()
    def test_missing(self):
        self.src()
        self.assertRaises(ValueError,office_plan,self.root,'读取“明细.xlsx”和“别处.xlsx”，合计件数，新建“复核.pdf”。')
    def test_field_gate(self):
        self.src()
        with patch('office_flow.completion',return_value={'measure':'虚构','group':'店铺'}) as llm:
            self.assertRaises(ValueError,office_plan,self.root,'读取“明细.xlsx”，按店铺分组，合计件数，新建“复核.pdf”。')
            self.assertEqual(llm.call_count,2)
    def test_injected_plan(self):
        self.src()
        with patch('office_flow.completion',return_value={**STEP,'path':'额外.txt'}):
            self.assertRaises(ValueError,office_plan,self.root,'读取“明细.xlsx”，按店铺分组，合计件数，新建“复核.pdf”。')
        self.assertEqual(len(list(self.root.iterdir())),1)
    def test_fallback_and_reprobe(self):
        events=[]
        def run():return routed(self.db,'sum',[],lambda r:r==12,lambda:12,events.append)
        with patch('office_flow.native',side_effect=[999,12]) as native:
            for i in range(3):self.assertEqual(run()[1],'library')
            self.assertEqual(run()[1],'office')
            self.assertEqual(native.call_count,2)
        self.assertEqual(events.count('reuse_library_ok'),2)
        self.assertIn('office_mismatch',events)
    def test_both_fail(self):
        with patch('office_flow.native',return_value=0):
            self.assertRaises(ValueError,routed,self.db,'pdf','',lambda r:False,lambda:0,lambda e:None)
        self.assertFalse(list(self.root.iterdir()))
    def test_bad_pdf(self):
        from office_flow import office_document
        log=[]
        path=self.root/'test.docx'
        with patch('office_flow.native',return_value=b'not a document'):
            data=office_document(path,'标题\n正文',self.db,log.append)
        self.assertIn('replan',log)
        self.assertTrue(data.startswith(b'PK') and not path.exists())
    def test_collision(self):
        self.src();self.cmd()
        (self.root/'复核.docx').write_bytes(b'existing')
        with patch('office_flow.native') as api:
            self.w.resume(1)
            api.assert_not_called()
        self.assertEqual(self.w.job(1)['status'],'failed')
        self.assertEqual((self.root/'复核.docx').read_bytes(),b'existing')
    def test_recovery_once(self):
        self.src();self.cmd()
        with patch('office_flow.native',side_effect=RuntimeError('busy')) as native:
            self.w.resume(1,True)
            self.w.resume(1,True)
            self.assertEqual(native.call_count,1)
            self.w.resume(1);self.w.resume(1)
            self.assertEqual(native.call_count,2)
        self.assertIn('合计 15',inspect_document(self.root/'复核.docx')['text'])
        self.assertNotIn('北仓',str(self.exp.recent()))
    def test_no_private_record(self):
        self.assertRaises(ValueError,self.exp.record,'excel','sum','office','私密内容')
        self.assertFalse(self.exp.summary())
    def test_modal_wait(self):
        s=self.mock_window()
        with patch('wincontrols.time.sleep'),patch('wincontrols.exchange',side_effect=[{'error':'modal'},calc(),{'applied':True},calc('5')]) as api:
            s.perform('点击 5')
            self.assertEqual(sum(bool(call.kwargs) for call in api.call_args_list),1)
        self.assertTrue(self.exp.should_wait('calculatorapp','key'))
    def test_modal_blocked(self):
        s=self.mock_window()
        with patch('wincontrols.time.sleep'),patch('wincontrols.exchange',return_value={'error':'modal'}) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertEqual(api.call_count,3)
            self.assertFalse(any(c.kwargs for c in api.call_args_list))
    def test_new_target_token(self):
        s=self.mock_window()
        with patch('wincontrols.time.sleep'),patch('wincontrols.exchange',side_effect=[calc(),{'error':'changed'},calc(token='two'),{'applied':True},calc('5')]) as api:
            s.perform('点击 5')
            ids=[c.kwargs['token'] for c in api.call_args_list if c.kwargs]
            self.assertEqual(ids,['one','two'])
    def test_no_replay(self):
        s=self.mock_window()
        with patch('wincontrols.time.sleep'),patch('wincontrols.exchange',side_effect=[calc(),{'applied':True},calc('7'),calc('7'),calc('7')]) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertEqual(sum(bool(c.kwargs) for c in api.call_args_list),1)
    def test_uncertain(self):
        s=self.mock_window()
        with patch('wincontrols.exchange',side_effect=[calc(),{'error':'unconfirmed'}]) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertEqual(api.call_count,2)
    def test_identity(self):
        s=self.mock_window()
        with patch('wincontrols.exchange',return_value={'error':'identity'}) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertEqual(api.call_count,1)
    def test_duplicate(self):
        s=self.mock_window()
        window=calc();window['items']*=2
        with patch('wincontrols.exchange',return_value=window) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertEqual(api.call_count,1)
    def test_invalid_op(self):
        s=self.mock_window()
        with patch('wincontrols.exchange') as api:
            for action in ('点击 提交','点击 删除','填写 正文','计算 8/4','计算 1;2','点击 42','运行 a','视觉点击 发送'):
                self.assertRaises(ValueError,s.perform,action)
            api.assert_not_called()
    def test_read_guard(self):
        with patch('wincontrols.bind') as bind:
            self.assertRaises(ValueError,window_command,'标题 | 点击 5 | 发送',self.db)
            bind.assert_not_called()
    def test_no_primary_or_crossing(self):
        import secondary_screen as screen
        a=dict(Work=(0,0,1600,800),Flags=1)
        b=dict(Work=(-1400,-250,0,1100),Flags=0)
        self.assertFalse(screen.inside(a,(20,20,200,200)))
        self.assertFalse(screen.inside(b,(-800,40,1,240)))
        self.assertTrue(screen.inside(b,(-800,40,-1,240)))
        self.assertRaises(RuntimeError,screen.box,a,660,240)
        self.assertRaises(RuntimeError,screen.box,b,1600,600)
    def test_no_secondary(self):
        import secondary_screen as screen
        with patch.object(screen.win32api,'EnumDisplayMonitors',return_value=[]):
            self.assertRaises(RuntimeError,screen.target)
    def test_no_key_after_external_edit(self):
        s=self.mock_window()
        with patch('wincontrols.exchange',return_value=calc('9')) as api:
            self.assertRaises(ValueError,s.perform,'点击 5')
            self.assertFalse(any(x.kwargs for x in api.call_args_list))
    def test_swapped_fields(self):
        self.src()
        with patch('office_flow.completion',return_value=dict(group='件数',measure='店铺')):
            self.assertRaises(ValueError,self.w.submit,'读取“明细.xlsx”，按店铺分组，合计件数，新建“表.xlsx”。',True)
    def test_visual_cancel_and_resume(self):
        self.src()
        with patch('office_flow.completion',return_value=STEP):
            n=self.w.submit('读取“明细.xlsx”，按店铺分组，合计件数，新建“表.xlsx”，双模型视觉保存。',True)
        with patch('office_flow.native',side_effect=RuntimeError()),patch('grounding.confirm_new_document',side_effect=[ValueError('取消'),{}]) as vision:
            self.w.resume(n)
            self.assertFalse((self.root/'表.xlsx').exists())
            self.assertEqual(self.w.job(n)['status'],'failed')
            self.w.resume(n)
            self.w.resume(n)
            self.assertEqual(self.w.job(n)['status'],'done')
            self.assertEqual(vision.call_count,2)
    def test_visual_collision(self):
        self.src()
        with patch('office_flow.completion',return_value=STEP):
            n=self.w.submit('读取“明细.xlsx”，按店铺分组，合计件数，新建“表.xlsx”，视觉保存。',True)
        with patch('office_flow.native',side_effect=RuntimeError()),patch('grounding.confirm_new_document',side_effect=lambda name:(self.root/name).write_bytes(b'existing')):
            self.w.resume(n)
        self.assertEqual(self.w.job(n)['status'],'failed')
        self.assertEqual((self.root/'表.xlsx').read_bytes(),b'existing')
    def test_late_verification(self):
        s=self.mock_window()
        with patch('wincontrols.time.sleep'),patch('wincontrols.exchange',side_effect=[calc(),{'applied':True},calc(),calc(),calc('5')]) as api:
            self.assertEqual(s.perform('点击 5')['计算器回读'],5)
            self.assertEqual(sum(bool(x.kwargs) for x in api.call_args_list),1)
if __name__=='__main__':unittest.main(verbosity=2)
