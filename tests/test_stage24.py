"""Offline lifecycle and permission tests for mission sessions. External tools are stubbed."""
import unittest,tempfile,sqlite3,json
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
from mission24 import Mission,Delivery,pick,name_check,report
from mission_plan24 import FILES,plan,graph,rule,pass_gate,validate_spec,Book
from pipeline import digest
from phase24_test import GOAL,SIMPLE

GRID=[['门店','金额','预算'],['南店','40','900'],['北店','60','700']]
BASE='读取“明细.xlsx”，按门店汇总金额'
DESK=dict(id=1,name='观测巡检',fields=['在线设备'],app='QwenAtlas16',rev=1,ref='f'*64)
def fake(system,request,limit,structured):return dict(browser=request['指定浏览器'],steps=request['所需步骤'])
def spec(**kw):
    s=dict(kinds=['sheet'],out='word',channel='chrome',gate=['>=','100'],group='门店',measure='金额',skill=None,linked=False)
    s.update(kw);return s

class Base(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.time=10
        self.m=Mission(self.root,self.db,True,set(),clock=lambda:self.time,model=fake)
        self.file=self.root/'明细.xlsx'
        self.file.write_bytes(b'fixture')
    def act(self,cmd,**kw):
        self.m.act(dict(cmd=cmd,ticket=self.m.data['ticket'],**kw))
    def deny(self,cmd,**kw):
        self.assertRaises(ValueError,self.act,cmd,**kw)
    def goal(self,text):return plan(self.root,text,[DESK],fake)
    def no(self,t):self.assertRaises(ValueError,self.goal,t)

class Planning(Base):
    def test_graph(self):
        self.assertEqual(self.goal(GOAL)['nodes'],['web','table','gate','doc','desktop','delivery'])
        self.assertEqual(self.goal(SIMPLE)['nodes'],['sheet','table','gate','desktop','delivery'])
    def test_operators(self):
        for words,expected in [('超过',False),('至少',True),('达到',True),('低于',False),('不超过',True),('>=',True),('<',False),('>',False),('<=',True)]:
            self.assertEqual(pass_gate(rule('合计'+words+' 100 元才生成报告'),'100'),expected)
    def test_exact_decimal(self):
        self.assertTrue(pass_gate(['>=','0.30'],'0.3'))
        self.assertFalse(pass_gate(['>','0.30'],'0.3'))
        self.assertFalse(pass_gate(['>=','1'],'0.9999'))
    def test_threshold_denied(self):
        for s in ['超过 100 生成报告','合计超过 5 万元才生成报告','总计高于3才生成简报','合计超过3.14567才生成报告',
                  '合计大于100且低于200才生成报告','若合计超过100元才生成报告，否则生成表格','合计超过-3时才生成报告']:
            self.no(BASE+'，'+s)
    def test_no_hidden_write(self):
        for s in ['只回答','不要新建文件','仅查看','只读','不生成报告','无需生成报告','不必输出文件','禁止导出 Excel']:
            self.assertEqual(self.goal(BASE+'，'+s)['out'],'read')
    def test_only_word(self):
        self.assertEqual(self.goal(BASE+'，仅生成 Word 报告')['out'],'report')
        self.assertEqual(self.goal(BASE+'，只要日报')['out'],'report')
        self.no(BASE+'，只生成报告并归档')
    def test_deny_negative_choices(self):
        for s in ['不要打开其他页面','别追加窗口','禁止查看文档','不要打包','无需操作技能']:
            self.no(BASE+'，'+s)
    def test_danger(self):
        for x in ['覆盖原文件','删除明细','发送给其他人','提交表单','执行脚本','发给同事','上传','登录账户','打印','移动目录','下载','打开 https://example.invalid','运行命令','密码']:
            self.no(BASE+'，'+x)
    def test_scope(self):
        for name in ['../明细.xlsx','C:\\明细.xlsx','A.csv','a.xls','凭证.exe','样本.ps1','token.xlsx']:
            self.no('读取“'+name+'”，按门店汇总金额')
    def test_unsupported(self):
        for t in ['求平均','去重','筛选','排序','取最大值','合并多个文件','求占比']:self.no(BASE+'，'+t)
    def test_explicit_desktop(self):
        self.assertEqual(self.goal('用技能“观测巡检”读取窗口数据，只回答。')['nodes'],['desktop','answer'])
        self.no('用技能“不存在”读取窗口数据。')
    def test_multiple_tables(self):self.no(BASE+'，再读取“新.xlsx”')
    def test_duplicate_doc(self):self.no('从“纪要.docx”和“纪要.docx”摘录')
    def test_doc_only(self):
        self.assertEqual(self.goal('从“甲.docx”和“乙.pdf”摘录要点，生成报告')['nodes'],['doc','doc','delivery'])
        self.no('从“甲.docx”摘录内容并归档')
    def test_wrong_browser(self):
        self.no('用 Chrome 和 Edge 读取“新品.html”')
        self.no('用 Edge 读取“明细.xlsx”')
        self.no('打开“网页.html”并点击链接')
    def test_invalid_proposal(self):
        p=plan(self.root,BASE,[],lambda *a:dict(steps=['send'],browser='invalid'))
        self.assertFalse(p['modelOK'])
        self.assertEqual(p['nodes'],['sheet','table','answer'])
    def test_options(self):
        (self.root/'乙').mkdir()
        (self.root/'乙'/'明细.xlsx').write_bytes(b'other')
        self.assertEqual(len(self.goal(BASE)['slots'][0]['options']),2)
        self.assertEqual(self.goal('读取“乙/明细.xlsx”')['slots'][0]['options'],['乙/明细.xlsx'])
    def test_pick(self):
        for n in [None,-1,1,False,'0',1.0]:self.assertRaises(ValueError,pick,['ok'],n)
    def test_dest(self):
        for x in ['','..','/a','CON','a/b','密码','C:\\资料','a.',' a','明细.xlsx']:self.assertRaises(ValueError,name_check,self.root,x)

class Session(Base):
    def setUp(self):
        super().setUp()
        for name,value in [('mission24.workbook',GRID),('mission24.columns',(GRID[0],['金额','预算'],'门店','金额'))]:
            p=patch(name,return_value=value)
            setattr(self,name.split('.')[-1],p.start())
            self.addCleanup(p.stop)
    def start(self,suffix='，生成报告'):
        self.act('start',goal=BASE+suffix)
    def read(self,dest='新建'):
        self.act('authorize',sources=[0],dest=dest)
    def prepare(self):
        self.start();self.read()
        self.assertEqual(self.m.state,'preview')
    def test_preview(self):
        self.start()
        self.workbook.assert_not_called()
        self.assertFalse(self.m.inputs)
        self.read()
        self.assertEqual(self.m.data['table']['total'],'100')
        self.assertFalse((self.root/'新建').exists())
        self.assertEqual(self.m.data['files'],FILES['word'])
    def test_mixed_source_is_declared(self):
        self.act('start',goal='按门店合计金额，只回答')
        self.assertEqual(self.m.data['steps'][0],'mixed')
        self.read('')
        self.assertEqual(self.m.data['steps'][0],'sheet')
        self.assertEqual(self.m.data['table']['total'],'100')
    def test_word_without_extra_workbook(self):
        self.start('，只生成 Word 报告');self.read()
        self.assertEqual(self.m.data['files'],['报告.docx'])
        self.assertIn('总计    100',self.m.data['body'])
    def test_runtime_scope(self):
        self.prepare()
        self.m.choice[0]['path']='另一张表.xlsx'
        self.deny('write')
        self.assertFalse((self.root/'新建').exists())
    def test_new_destination_needs_fresh_ticket(self):
        self.prepare()
        token=self.m.data['ticket']
        (self.root/'新建').mkdir()
        self.act('write');self.act('rename',dest='另选')
        self.assertRaises(ValueError,self.m.act,dict(cmd='write',ticket=token))
        self.assertFalse((self.root/'另选').exists())
    def test_stale(self):
        self.start()
        token=self.m.data['ticket'];self.read()
        self.assertRaises(ValueError,self.m.act,dict(cmd='write',ticket=token))
        self.assertEqual(self.m.state,'preview')
    def test_no_overwrite_active(self):
        self.prepare();old=self.m.data['ticket']
        self.deny('start',goal=BASE)
        self.assertEqual(old,self.m.data['ticket'])
    def test_source_missing(self):
        self.act('start',goal='读取“新.xlsx”，按门店合计金额')
        self.assertEqual(self.m.state,'missing')
        self.deny('authorize',sources=[0])
        (self.root/'新.xlsx').write_bytes(b'added')
        self.act('refresh');self.assertEqual(self.m.state,'review')
    def test_approval_timeout(self):
        self.start();self.time+=300
        self.deny('authorize',sources=[0],dest='新')
        self.workbook.assert_not_called()
    def test_cancel(self):
        self.prepare()
        self.act('clear');self.deny('write')
        self.assertFalse(self.m.inputs)
        self.assertFalse((self.root/'新建').exists())
    def test_header_ambiguity(self):
        self.columns.return_value=(GRID[0],['金额','预算'],'门店','')
        self.start();self.read()
        self.assertEqual(self.m.state,'columns')
        self.act('select',group=0,measure=1)
        self.assertEqual(self.m.data['table']['total'],'1600')
        self.assertEqual(self.m.data['manual'],1)
        self.workbook.assert_called_once()
    def test_same_column(self):
        self.columns.return_value=(GRID[0],['金额','预算'],'','')
        self.start();self.read()
        self.deny('select',group=1,measure=0)
        self.deny('write')
    def test_stale_on_resume(self):
        self.start()
        self.m.interrupted=lambda:len(self.m.data['done'])>=1
        self.read()
        self.assertEqual(self.m.state,'paused')
        self.file.write_bytes(b'updated')
        self.m.interrupted=lambda:False
        self.deny('resume')
        self.columns.assert_not_called()
        self.assertEqual(self.m.state,'failed')
    def test_no_repeated_read(self):
        self.start()
        self.m.interrupted=lambda:bool(self.m.inputs)
        self.read()
        self.m.interrupted=lambda:False
        self.act('resume')
        self.workbook.assert_called_once()
        self.assertEqual(self.m.state,'preview')
    def test_new_data_rejected(self):
        self.prepare()
        self.file.write_bytes(b'changed')
        self.deny('write')
        self.assertFalse((self.root/'新建').exists())
    def test_seal(self):
        for key,value in [('body','changed'),('dest','else'),('files',['额外.txt']),('metrics',[{'value':'999'}])]:
            self.act('clear');self.prepare()
            self.m.data[key]=value
            self.deny('write')
    def test_plan_seal(self):
        self.prepare()
        self.m.p['out']='pack'
        self.deny('write')
    def test_duplicate_directory(self):
        self.prepare()
        dest=self.root/'新建';dest.mkdir()
        (dest/'keep').write_text('keep')
        with patch.object(Delivery,'generate') as gen:
            self.act('write')
            self.assertEqual(self.m.state,'rename')
            self.assertEqual((dest/'keep').read_text(),'keep')
            self.act('rename',dest='新目录')
            self.assertEqual(self.m.state,'preview')
            gen.assert_not_called()
            self.assertFalse((self.root/'新目录').exists())
    def test_wrong_destination(self):
        self.start('，生成报告到目录“固定”')
        self.deny('authorize',sources=[0],dest='其他')
        self.assertEqual(self.m.state,'review')
    def test_extra_scope(self):
        self.start()
        for kw in [dict(sources=[0],skill=1),dict(sources=[0],link='明细'),dict(sources=[0,0]),dict(sources=['0'])]:
            self.deny('authorize',dest='新',**kw)
        self.workbook.assert_not_called()
    def test_no_write_before_ready(self):
        self.start()
        for cmd in ('select','run','inspect','write','save','rename','resume','step','recheck','take'):self.deny(cmd)
    def test_under(self):
        self.start('，合计超过 100 才生成报告，否则只回答');self.read()
        self.assertEqual(self.m.state,'done')
        self.assertFalse(self.m.data['met'])
        self.assertEqual(self.m.data['files'],[])
        self.deny('write');self.deny('save',name='不完整')
    def test_equal(self):
        self.start('，合计达到 100 才生成报告，否则只回答');self.read()
        self.assertEqual(self.m.state,'preview')
        self.assertTrue(self.m.data['met'])
    def test_spoof_read(self):
        self.start('，只回答')
        self.deny('authorize',sources=[0],dest='新')
        self.read('')
        self.assertEqual(self.m.state,'done')
        self.deny('write')
    def test_doc_not_touched(self):
        (self.root/'交班.txt').write_text('note')
        self.start('，合计超过 200 元才从“交班.txt”摘录并生成报告')
        with patch('mission24.picks') as load:
            self.act('authorize',sources=[0,0],dest='新')
            load.assert_not_called()
        self.assertEqual(self.m.data['omitted'],['doc','delivery'])
    def test_no_skill_before_delivery(self):
        self.prepare()
        self.deny('save',name='未完成')
        self.assertFalse(self.m.book.view())
    def test_rebind(self):
        self.start('，只回答')
        self.read('');self.act('save',name='早间核对')
        raw=self.db.execute('SELECT body FROM mission_skills24').fetchone()[0]
        self.assertNotIn('明细.xlsx',raw)
        self.assertNotIn('南店',raw)
        self.assertNotIn('ticket',raw)
        self.act('reuse',id=1)
        self.assertFalse(self.m.inputs)
        self.read('')
        self.assertEqual(self.m.book.view()[0]['uses'],1)
        self.deny('save',name='重复')
    def test_stale_skill(self):
        self.m.book.save('试验',spec())
        self.act('reuse',id=1)
        self.m.book.toggle(1,False);self.m.book.toggle(1,True)
        self.deny('authorize',sources=[0],dest='新')
        self.workbook.assert_not_called()
    def test_dependent_version(self):
        self.m.book.save('依赖',spec(skill=dict(id=1,ref='b'*64)))
        self.deny('reuse',id=1)
    def test_interrupt_before_publication(self):
        self.prepare()
        self.m.interrupted=lambda:True
        with patch.object(Delivery,'generate') as gen:
            self.act('write')
            gen.assert_not_called()
        self.assertFalse((self.root/'新建').exists())
        self.assertEqual(self.m.state,'preview')
    def test_termination(self):
        self.prepare()
        self.m.stopping=lambda:True
        self.deny('write')
    def test_invalid_skill(self):
        for d in [dict(out='send'),dict(kinds=['sheet','web']),dict(kinds=['doc']*5),dict(gate=['*','0']),dict(channel='shell'),
                  dict(group='金额'),dict(linked=True),dict(script='none'),dict(skill=dict(id=True,ref='a'*64))]:
            self.assertRaises(ValueError,validate_spec,spec(**d))
    def test_skill_name(self):
        k=self.m.book.save('甲表',spec())
        self.assertRaises(ValueError,self.m.book.save,'甲表',spec())
        self.assertRaises(ValueError,self.m.book.save,'密码',spec())
        self.m.book.toggle(k,False)
        self.assertRaises(ValueError,self.m.book.get,k)
