from pathlib import Path
from unittest.mock import patch
import json,time,sqlite3,tempfile,unittest
from copy import deepcopy
from blueprint19 import split,proposals,names,compile_goal,missing,validate_plan
from studio19 import Studio,Batch,picks,Component
from scheduler import Queue
from scheduled_flow import execute
from pipeline import encoded,digest
from recovery import RecoveryConductor

Q=dict(source=0,recipe=0,group='',measure='',out='sheet',browser='chrome')
A='读取“销售.xlsx”，按渠道合计金额，仅生成 Excel'
B='从“交接.md”摘录要点'
W='复用组合“仓储日报”读取“入口.html”，点击“到货明细”进入“明细.html”'
R=dict(channel='chrome',delivery='pack',group='区域',measure='件数',skill=0,signature='',linked=True)
IDLE=(set(),5,50)

class StudioTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name).resolve()
        for name in ('销售.xlsx','交接.md','入口.html','明细.html','新材料.txt'):
            (self.root/name).write_text('第一句。第二句。第三句。',encoding='utf8')
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.q=Queue(self.db,self.root)
        RecoveryConductor(self.root,self.db)
        self.ui=Studio(self.root,self.db)
        with self.db:self.db.execute('insert into compositions(name,spec) values(?,?)',('仓储日报',encoded(R).decode()))
    def gen(self,text,*opts):
        opts=list(opts) or [Q]*len(split(text)[0])
        with patch('blueprint19.completion',return_value={'items':opts}):
            return compile_goal(self.root,self.db,text)
    def setup_plan(self,goal=B):
        self.ui.plan=self.gen(goal)
        self.ui.ready()
    def click(self,cmd,**kwargs):
        self.ui.act(dict(cmd=cmd,ticket=self.ui.data['ticket'],**kwargs))
    def preview(self):
        with patch('studio19.completion',return_value=dict(ids=[2,1])):self.click('preview')
    def saved(self):
        self.setup_plan()
        self.preview()
        self.click('publish')
        self.click('save',name='班次交接')
        x=self.ui.library()[0]
        return dict(name='班次交接',mode='flow',workflow=x['id'],epoch=x['epoch'],fingerprint=x['fingerprint'],
             when='now',game='',ram=90,cpu=85)
    def test_complex_goal(self):
        plan=self.gen('先'+A+'；再'+W+'；再'+B+'；最后生成总览。')
        self.assertEqual(names(plan),['01-汇总.xlsx','02-汇总.xlsx','02-报告.docx','02-归档.zip','03-摘录.txt','总览.txt'])
        self.assertEqual(plan['items'][1]['recipe'],1)
        self.assertEqual(missing(plan),[])
    def test_natural_breaks(self):
        self.assertEqual(len(split(A+'，然后从“交接.md”摘录要点。最后生成总览。')[0]),2)
        self.assertEqual(len(split(A+'\n'+B)[0]),2)
    def test_natural_requests(self):
        raw='先把销售表按渠道统计金额，做成 Excel，然后把交接文档的要点摘录出来，最后给我一份总览'
        self.assertEqual(len(split(raw)[0]),2)
        result=self.gen(raw)
        self.assertEqual(names(result),['01-汇总.xlsx','02-摘录.txt','总览.txt'])
        self.assertEqual(missing(result),[(0,'source'),(1,'source')])
    def test_substring_is_not_path(self):
        self.assertRaises(ValueError,self.gen,'读取other/销售.xlsx，按渠道合计金额，生成日报')
    def test_wrong_summary_type(self):
        self.assertRaises(ValueError,self.gen,A+'；最后生成总览表')
    def test_invalid_scope(self):
        for text in ['删除销售.xlsx','只回答销售情况','发给我','运行脚本','清空原文件','给我密码','读取https://example.com',
                     '读取“../销售.xlsx”','读取“C:/销售.xlsx”','覆盖旧文件','不要生成文件','筛选本月','输出平均金额',
                     '读取窗口“仪表”','；'.join([A]*5),'   ']:
            with self.subTest(text=text):self.assertRaises(ValueError,split,text)
    def test_disallow_multiple_sources_per_part(self):
        self.assertRaises(ValueError,self.gen,'从“销售.xlsx”和“明细.html”生成日报')
    def test_exact_missing_source(self):
        self.assertRaises(ValueError,self.gen,A.replace('销售.xlsx','旧销售.xlsx'))
    def test_ambiguous(self):
        (self.root/'乙').mkdir();(self.root/'乙'/'销售.xlsx').touch()
        plan=self.gen(A,dict(Q,source=1))
        self.assertEqual(missing(plan),[(0,'source')])
    def test_missing_fields(self):
        self.assertEqual(missing(self.gen('读取“销售.xlsx”生成日报')),[(0,'group'),(0,'measure')])
    def test_missing_follow(self):
        self.assertEqual(missing(self.gen(W.split('进入')[0])),[(0,'follow')])
    def test_exact_group(self):
        x=self.gen(A,dict(Q,group='忽略',measure='注入',out='pack'))['items'][0]
        self.assertEqual((x['group'],x['measure'],x['out']),('渠道','金额','sheet'))
    def test_group_separately(self):
        x=self.gen('读取“销售.xlsx”，按渠道分组，合计金额，生成日报')['items'][0]
        self.assertEqual((x['group'],x['measure'],x['out']),('渠道','金额','word'))
    def test_unnamed_click(self):
        self.assertRaises(ValueError,self.gen,'读取“入口.html”，点击明细，按区域汇总件数，生成日报')
    def test_refuse_link_in_xlsx(self):
        self.assertRaises(ValueError,self.gen,A+'，点击“网页”进入“明细.html”')
    def test_recipe_changed(self):
        p=self.gen(W)
        with self.db:self.db.execute('UPDATE compositions set spec=?',(encoded(dict(R,channel='msedge')).decode(),))
        self.assertRaises(ValueError,validate_plan,self.root,self.db,p)
    def test_recipe_disabled(self):
        with self.db:self.db.execute('UPDATE compositions SET active=0')
        self.assertRaises(ValueError,self.gen,W)
    def test_wrong_recipe(self):
        self.assertRaises(ValueError,self.gen,W+'，仅生成 Excel')
        self.assertRaises(ValueError,self.gen,W+'，按部门合计金额')
        self.assertRaises(ValueError,self.gen,W+'，用 Edge')
    def test_forged_proposal(self):
        for x in [dict(Q,source=100),dict(Q,source=True),dict(Q,recipe=23),dict(Q,cmd='power'),dict(Q,browser='shell'),dict(Q,out='send')]:
            self.assertRaises(ValueError,self.gen,A,x)
    def test_invalid_lengths(self):
        self.assertRaises(ValueError,self.gen,A,Q,Q)
    def test_path_injection(self):
        p=self.gen(A)
        p['items'][0]['source']='../销售.xlsx'
        self.assertRaises(ValueError,validate_plan,self.root,self.db,p)
    def test_extra_fields(self):
        p=self.gen(B)
        p['items'][0]['program']='calc'
        self.assertRaises(ValueError,validate_plan,self.root,self.db,p)
    def test_heading_invalid(self):
        p=self.gen(A)
        for h in ['','合计','总计','金额','金额/件']:
            p['items'][0]['group']=h
            self.assertRaises(ValueError,validate_plan,self.root,self.db,p)
    def test_extract_no_fabrication(self):
        with patch('studio19.completion',return_value={'ids':[3,1]}):
            _,v=picks(self.root/'交接.md')
        self.assertEqual(v,['〔1〕第一句。','〔3〕第三句。'])
    def test_extract_invalid_ids(self):
        for answer in [{'ids':[0]},{'ids':[1,1]},{'ids':[True]},{'ids':[4]},[],{'ids':[1],'text':'新内容'}]:
            with patch('studio19.completion',return_value=answer):
                self.assertRaises(ValueError,picks,self.root/'交接.md')
    def test_extract_limit(self):
        (self.root/'长文.txt').write_text('a'*20000,encoding='utf8')
        self.assertRaises(ValueError,picks,self.root/'长文.txt')
    def test_no_read_during_planning(self):
        with patch('blueprint19.completion',return_value={'items':[Q]}),patch('studio19.read_bytes') as read:
            self.click('generate',goal=B)
        read.assert_not_called()
        self.assertEqual(self.ui.data['state'],'review')
    def test_saved_after_delivery_only(self):
        self.setup_plan()
        self.assertRaises(ValueError,self.click,'save',name='新规则')
    def test_no_replacing_pending(self):
        self.setup_plan()
        self.assertRaises(ValueError,self.click,'generate',goal=B)
    def test_no_bypass(self):
        self.setup_plan()
        self.assertRaises(ValueError,self.click,'publish')
        self.assertEqual(self.ui.data['state'],'review')
    def test_old_ticket(self):
        self.setup_plan()
        token=self.ui.data['ticket']
        self.preview()
        self.assertRaises(ValueError,self.ui.act,dict(cmd='publish',ticket=token))
        self.assertEqual(self.ui.data['state'],'preview')
    def test_ticket_expired(self):
        self.setup_plan()
        self.ui.deadline=time.monotonic()-10
        self.assertRaises(ValueError,self.preview)
    def test_changed_source(self):
        self.setup_plan();self.preview()
        (self.root/'交接.md').write_text('变化',encoding='utf8')
        self.assertRaises(ValueError,self.click,'publish')
        self.assertFalse(list(self.root.glob('工作流-*')))
    def test_changed_result(self):
        self.setup_plan();self.preview()
        self.ui.batch.rows[0]['quotes']=['变更']
        self.assertRaises(ValueError,self.click,'publish')
        self.assertFalse(list(self.root.glob('工作流-*')))
    def test_cancel(self):
        self.setup_plan();self.preview()
        self.ui.interrupted=lambda:True
        self.assertRaises(ValueError,self.click,'publish')
        self.assertFalse(list(self.root.glob('工作流-*')))
    def test_publish_failure(self):
        self.setup_plan(B+'；从“新材料.txt”摘录要点；最后生成总览')
        self.preview()
        with patch('studio19.os.rename',side_effect=PermissionError):
            self.assertRaises(PermissionError,self.click,'publish')
        self.assertFalse(list(self.root.glob('工作流-*')))
    def test_atomic_if_last_component_fails(self):
        self.setup_plan(B+'；'+A)
        with patch('studio19.completion',return_value={'ids':[1]}),patch.object(Component,'prepare',side_effect=ValueError('表头变化')):
            self.assertRaises(ValueError,self.click,'preview')
        self.assertFalse(list(self.root.glob('工作流-*')))
    def test_no_approval_persisted(self):
        self.saved()
        body=self.db.execute('select body from blueprints19').fetchone()[0]
        self.assertNotIn('第一句',body)
        self.assertNotIn('ticket',body)
        self.assertNotIn('工作流-',body)
    def test_saved_rebind_starts_empty(self):
        self.saved();self.click('load',id=1,rebind=True)
        self.assertEqual(self.ui.data['state'],'resolve')
        self.assertEqual(missing(self.ui.plan),[(0,'source')])
        self.click('resolve',values={'0source':'新材料.txt'})
        self.assertEqual(self.ui.data['state'],'review')
    def test_resolve_no_extras(self):
        self.saved();self.click('load',id=1,rebind=True)
        self.assertRaises(ValueError,self.click,'resolve',values={'0source':'交接.md','0out':'pack'})
    def test_duplicates(self):
        self.saved()
        self.click('clear');self.setup_plan();self.preview();self.click('publish')
        self.assertRaises(ValueError,self.click,'save',name='班次交接')
    def test_schedule_fingerprint(self):
        s=self.saved()
        self.assertRaises(ValueError,self.q.preview,dict(s,fingerprint='x'))
        self.assertRaises(ValueError,self.q.preview,dict(s,workflow=True))
    def test_schedule_cannot_inject_plan(self):
        s=self.saved()
        item=self.q.preview(dict(s,plan={'items':[{'out':'pack'}]}))
        self.assertEqual(item['spec']['plan'],self.ui.plan)
    def test_stop_revokes(self):
        s=self.saved()
        k=self.q.accept(self.q.preview(dict(s,when='daily',clock='17:00'))['ticket'])
        p=self.q.preview(s)
        self.click('toggle',id=1,active=False)
        self.assertFalse(self.q.view()['rules'])
        self.click('toggle',id=1,active=True)
        self.assertRaises(ValueError,self.q.accept,p['ticket'])
        self.assertRaises(ValueError,self.q.preview,s)
    def test_schedule_failed_delivery(self):
        s=self.saved()
        self.q.accept(self.q.preview(s)['ticket']);self.q.due()
        with patch('studio19.completion',return_value={'ids':[1]}),patch('studio19.os.rename',side_effect=PermissionError):
            execute(self.q,1,lambda:IDLE,lambda:False)
        self.assertEqual(self.q.view()['runs'][0]['state'],'failed')
        self.assertEqual(self.ui.library()[0]['uses'],0)
    def test_schedule_reconcile_wrong(self):
        s=self.saved()
        self.q.accept(self.q.preview(s)['ticket']);self.q.due()
        _,dest=self.q.claim(1,IDLE)
        (self.root/dest).mkdir()
        (self.root/dest/'01-摘录.txt').write_bytes(b'different')
        self.q.seal(1,{'01-摘录.txt':digest(b'first')})
        self.q.reconcile()
        self.assertEqual(self.q.view()['runs'][0]['state'],'failed')
