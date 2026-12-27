"""Offline regression tests. All documents and SQLite records are synthetic."""
from pathlib import Path
import tempfile,unittest,json,copy
from unittest.mock import patch
from journal import Journal
from agent import TOOLS
from server import RUN
from planning import compile_plan,literal_names,sheet_totals,plan
from workflow import Workflows
from quality import inspect_sample

def example():
    return {'tools':TOOLS,'messages':[
        {'role':'user','content':'新建作业.txt，正文为今日完成。'},
        {'role':'assistant','tool_calls':[{'type':'function','id':'abc','function':{'name':'note_new','arguments':{'path':'作业.txt','content':'今日完成'}}}]},
        {'role':'tool','tool_call_id':'abc','content':json.dumps(dict(created='作业.txt',verified=True,text='今日完成'))},
        {'role':'assistant','content':'已新建作业.txt。'}]}
def step(op='create',path='作业.txt'):
    return dict(op=op,path=path,purpose='执行测试')
class Checks(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.db=Journal(self.d/'private')
        self.addCleanup(self.db.close)
        self.root=self.d/'workspace'
        self.w=Workflows(self.root,self.db)
    def insert(self,x):
        with self.db.conn:return self.db.conn.execute("insert into examples(stamp,body) values('test',?)",(json.dumps(x),)).lastrowid
    def one(self):
        g='新建作业.txt'
        with patch('workflow.plan',return_value=compile_plan(self.root,g,[step()])):
            return self.w.submit(g)
    def test_preview(self):
        i=self.one()
        self.assertFalse(list(self.root.iterdir()))
        self.assertEqual(self.w.job(i)['status'],'planned')
        self.assertIn('#1',self.w.command('/任务列表'))
    def test_scope(self):
        for p in ('../作业.txt','C:/Files/a.md','run.cmd','file.ps1','x.txt:stream'):
            with self.subTest(p=p):
                self.assertRaises(ValueError,compile_plan,self.root,'新建'+p,[step(path=p)])
    def test_unmentioned(self):
        self.assertRaises(ValueError,compile_plan,self.root,'生成日报.txt',[step()])
    def test_missing_output(self):
        self.assertRaises(ValueError,compile_plan,self.root,'生成作业.txt 和 汇总.docx',[step()])
    def test_no_permission(self):
        for task in ('只读模式，新建作业.txt','删除后创建作业.txt','发送作业.txt','读取作业.txt','覆盖作业.txt'):
            self.assertRaises(ValueError,compile_plan,self.root,task,[step()])
    def test_repeated(self):
        self.assertRaises(ValueError,compile_plan,self.root,'创建作业.txt',[step(),step()])
    def test_hints(self):
        self.assertEqual(literal_names('新建已有.docx，标题为清单'),['已有.docx'])
    def test_direct_filename(self):
        with patch('planning.completion',side_effect=AssertionError('unnecessary model rewrite')):
            for name in ('已有.docx','原件.pdf','现有.txt','旧文件.xlsx'):
                steps,_=plan(self.root,'新建'+name+'，内容为简报。')
                self.assertEqual([(s['op'],s['path']) for s in steps],[('create',name),('answer','')])
    def test_full_literal(self):
        for name in ('园艺作业.txt','“五一 作业.txt”'):
            self.assertRaises(ValueError,compile_plan,self.root,'新建'+name,[step()])
    def test_source_order(self):
        (self.root/'输入.txt').write_text('测试',encoding='utf8')
        goal='读取输入.txt，新建作业.txt'
        self.assertRaises(ValueError,compile_plan,self.root,goal,[step(),step('read','输入.txt')])
    def test_web_omission(self):
        self.assertRaises(ValueError,compile_plan,self.root,'读取 https://example.com/ ，生成作业.txt',[step()])
    def test_read_intent(self):
        for goal in ('不要新建作业.txt','禁止保存作业.txt','不生成作业.txt','不得写入作业.txt'):
            self.assertRaises(ValueError,compile_plan,self.root,goal,[step()])
    def test_sheet_clipping(self):
        from openpyxl import Workbook
        from office_tools import inspect_document
        p=self.root/'长表.xlsx'
        wb=Workbook()
        wb.active['A1']='a'*501
        wb.save(p)
        self.assertTrue(inspect_document(p)['sheets'][0]['clipped'])
    def test_extra_fields(self):
        a=copy.deepcopy(example())
        a['tools'][0]['function']['description']='未授权内容'
        self.assertFalse(inspect_sample(a)['eligible'])
        a=example();a['messages'][1]['extra']='person@example.com'
        self.assertFalse(inspect_sample(a)['eligible'])
    def test_lock(self):
        i=self.one()
        with self.w.lock(i):
            self.assertRaises(ValueError,self.w.resume,i)
        self.assertEqual(self.w.job(i)['status'],'planned')
    def test_pending_conflict(self):
        i=self.one()
        self.w.prepare(i,1,self.root/'作业.txt','正式内容')
        p=self.root/'作业.txt'
        p.write_text('其他内容',encoding='utf8')
        self.w.resume(i)
        self.assertEqual(self.w.job(i)['status'],'failed')
        self.assertEqual(p.read_text(encoding='utf8'),'其他内容')
    def test_altered_output(self):
        i=self.one()
        p=self.root/'作业.txt'
        self.w.prepare(i,1,p,'初版')
        p.write_text('初版',encoding='utf8')
        self.w.resume(i,True)
        self.assertEqual(self.w.job(i)['status'],'paused')
        p.write_text('改动',encoding='utf8')
        self.w.resume(i)
        self.assertEqual(self.w.job(i)['status'],'failed')
        self.assertEqual(p.read_text(encoding='utf8'),'改动')
    def test_cancelled(self):
        i=self.one()
        self.w.cancel(i)
        self.assertRaises(ValueError,self.w.resume,i)
    def test_totals(self):
        v=sheet_totals({'sheets':[{'sheet':'表','rows':[['编号','数量'],['1','1.2'],['2','2.4']]}]})
        self.assertEqual(v,[{'工作表':'表','列':'数量','全列数值和':'3.6'}])
    def test_good(self):
        n=self.insert(example())
        self.assertEqual(self.db.command('/质检 1')['结构分'],100)
        self.assertRaises(ValueError,self.db.export)
        self.db.approve(n)
        self.assertEqual(json.loads(self.db.export().read_text(encoding='utf8')),example())
    def test_dedupe(self):
        a=example();b=example()
        b['messages'][1]['tool_calls'][0]['id']='alt'
        b['messages'][2]['tool_call_id']='alt'
        self.insert(a);n=self.insert(b)
        self.assertEqual(self.db.command('/质检')['重复数'],1)
        self.assertRaises(ValueError,self.db.approve,n)
    def test_invalid_pair(self):
        a=example();a['messages'][2]['tool_call_id']='z'
        self.assertFalse(inspect_sample(a)['eligible'])
        self.assertRaises(ValueError,self.db.approve,self.insert(a))
    def test_bad_schema(self):
        a=example();a['messages'][1]['tool_calls'][0]['function']['arguments']['extra']=12
        self.assertFalse(inspect_sample(a)['eligible'])
    def test_bad_tool(self):
        a=example();a['messages'][1]['tool_calls'][0]['function']['name']='mock_send'
        self.assertFalse(inspect_sample(a)['eligible'])
    def test_missing_receipt(self):
        for invalid in ({'error':'failure'},{'verified':False},{'created':'作业.txt','text':'wrong','verified':True}):
            a=example();a['messages'][2]['content']=json.dumps(invalid)
            self.assertFalse(inspect_sample(a)['eligible'])
    def test_malformed(self):
        for item in (None, [], {}, {'messages':[],'tools':[]}):
            self.assertFalse(inspect_sample(item)['eligible'])
    def test_private(self):
        a=example();a['messages'][0]['content']='私人邮箱 person@example.com'
        self.assertFalse(inspect_sample(a)['eligible'])
        self.assertRaises(ValueError,self.db.approve,self.insert(a))
    def test_export_recheck(self):
        a=example();n=self.insert(a)
        self.db.approve(n)
        a['messages'][2]['tool_call_id']='bad'
        with self.db.conn:self.db.conn.execute('update examples set body=? where id=?',(json.dumps(a),n))
        self.assertRaises(ValueError,self.db.export)
if __name__=='__main__':unittest.main(verbosity=2)
