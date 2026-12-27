"""Isolated planner and executor tests. No live model or visible application."""
import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from server import RUN
from journal import Journal
from workflow import Workflows
from office_tools import create_document
from autonomy import constraints,normalized,fields,gate_ok,draft,extract,quote_paths
from phase6_test import GOAL,prepare

READ={'read':[['R1','text']],'analysis':'extract','create':[]}
WRITE={**READ,'create':[['W1','text']]}
GO='读取“记录.txt”，提取包含“到货”的原文行'
NEW=GO+'，新建“新单.txt”。'
LINES={'R1-1':'到货 青松 30','R1-2':'运输中'}
def sheet(rows):
    return {'sheets':[{'rows':rows}]}
class TestAuto(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'Workspace'
        self.db=Journal(self.root.parent/'Journal')
        self.addCleanup(self.db.close)
        self.w=Workflows(self.root,self.db,secondary=True)
        self.source=self.root/'记录.txt'
        self.source.write_text('\n'.join(LINES.values()),encoding='utf8')
        self.out=self.root/'新单.txt'
    def submit(self):
        with patch('autonomy.completion',return_value=WRITE):
            self.w.command('/自主规划 '+NEW)
    def test_literal(self):
        self.assertEqual(quote_paths('读取记录.txt，新建新单.txt。'),'读取“记录.txt”，新建“新单.txt”。')
        self.assertEqual(quote_paths(NEW),NEW)
        self.assertEqual(quote_paths('读取“我和你/清单.txt”。'),'读取“我和你/清单.txt”。')
    def test_read_scope(self):
        c=constraints(self.root,GO)
        self.assertEqual(list(c['specs']),['R1'])
    def test_source_ambiguous(self):
        for name in ['读取“记录.txt”和“记录.txt”。','读取“其它/记录.txt”。','读取“记录.txt”，新建“记录.txt”。']:
            self.assertRaises(ValueError,constraints,self.root,name)
    def test_implicit_name(self):
        c=constraints(self.root,GO+'，新建一份 PDF 报告。')
        self.assertRegex(c['specs']['W1']['path'],r'^自主报告-\d{8}-\d{6}\.pdf$')
        self.assertFalse(list(self.root.glob('*.pdf')))
    def test_negated(self):
        for v in ('请不要新建','只读模式，新建','别生成','禁止新建','不要写入，新建','只需回答，新建'):
            self.assertRaises(ValueError,constraints,self.root,GO+'，'+v+'“新单.txt”。')
    def test_forbidden(self):
        for bad in ('删除','覆盖','外发','提交','下载','上传','运行脚本','付款','点击','打开链接','登录'):
            self.assertRaises(ValueError,constraints,self.root,NEW+bad)
    def test_folder(self):
        prepare(self.root)
        c=constraints(self.root,GOAL)
        self.assertEqual(len(c['hashes']),2)
        self.assertEqual(c['gate'],('达到','60'))
        self.assertRaises(ValueError,constraints,self.root,GOAL.replace('汇总.xlsx','入库/总表.xlsx'))
    def test_folder_limit(self):
        prepare(self.root)
        for i in range(7):(self.root/'入库'/f'{i}.xlsx').write_bytes(b'not opened')
        self.assertRaises(ValueError,constraints,self.root,GOAL)
    def test_no_implicit_conditional(self):
        prepare(self.root)
        for sign in ('若数量合适则','超过 60 则','若合计超过 60 且库存充足则'):
            self.assertRaises(ValueError,constraints,self.root,GOAL.replace('若总数达到 60 则',sign))
    def test_operators(self):
        for a in ('达到','不少于','>=','<=','不超过','不低于','≤','≥'):
            self.assertTrue(gate_ok((a,'-2.01'),'-2.01'))
        for a in ('超过','>','小于','低于','<'):
            self.assertFalse(gate_ok((a,'2.10'),'2.1'))
    def test_realign(self):
        rows,h=normalized([sheet([['a','b'],['x','1']]),sheet([['b','a'],['2','y']])])
        self.assertEqual(h,['a','b'])
        self.assertEqual(rows[1]['sheets'][0]['rows'][1],['y','2'])
    def test_bad_headers(self):
        for q in [['x','x'],['a','c'],['a',''],['=2','a']]:
            self.assertRaises(ValueError,normalized,[sheet([['a','b'],['k','1']]),sheet([q,['k','1']])])
    def test_wrong_column(self):
        with patch('autonomy.completion',return_value={'measure':'店铺','group':'数量'}) as llm:
            self.assertRaises(ValueError,fields,'g','按店铺分组，合计数量',['数量','店铺'],lambda s:None)
            self.assertEqual(llm.call_count,3)
    def test_many_measures(self):
        with patch('autonomy.completion') as llm:
            self.assertRaises(ValueError,fields,'g','合计数量和金额',['数量','金额'],lambda s:None)
            llm.assert_not_called()
    def test_no_guess_between_numbers(self):
        data=sheet([['店铺','数量','金额'],['甲','2','10']])
        with patch('autonomy.completion') as llm:
            self.assertRaises(ValueError,fields,'g','按店铺汇总。',['店铺','数量','金额'],lambda s:None,[data])
            llm.assert_not_called()
    def test_no_guess_for_missing_explicit_field(self):
        data=sheet([['店铺','数量'],['甲','2']])
        with patch('autonomy.completion') as llm:
            self.assertRaises(ValueError,fields,'g','按店铺汇总金额。',['店铺','数量'],lambda s:None,[data])
            llm.assert_not_called()
    def test_exclude_id(self):
        data=sheet([['店铺','编号','金额'],['甲','123','4.52']])
        with patch('autonomy.completion',return_value={'measure':'金额','group':'店铺'}):
            self.assertEqual(fields('g','按店铺汇总，',['店铺','编号','金额'],lambda s:None,[data])['measure'],'金额')
    def test_read_plan_cannot_write(self):
        with patch('autonomy.completion',return_value=WRITE) as model:
            self.assertRaises(ValueError,self.w.submit,GO,auto=True)
            self.assertEqual(model.call_count,3)
        self.assertFalse(self.out.exists())
    def test_extra_keys(self):
        with patch('autonomy.completion',return_value={**WRITE,'command':'anything'}) as m:
            self.assertRaises(ValueError,self.w.submit,NEW,auto=True)
        self.assertEqual(self.w.catalog(),'没有长任务')
    def test_wrong_tool(self):
        with patch('autonomy.completion',return_value={**WRITE,'read':[['R1','edge']]}):
            self.assertRaises(ValueError,self.w.submit,NEW,auto=True)
    def test_deny_new_id_after_read(self):
        self.submit()
        with patch('autonomy.completion',side_effect=[{'lines':['R1-1']}]+[{'id':'W9','method':'text'}]*3):
            self.w.resume(1)
        self.assertFalse(self.out.exists())
        self.assertEqual(self.w.job(1)['status'],'failed')
        self.assertEqual(len(self.w.milestones(1)),2)
    def test_repeat_resume(self):
        self.submit()
        with patch('autonomy.completion',side_effect=[{'lines':['R1-1']},{'id':'W1','method':'text'}]) as m:
            self.w.resume(1)
            self.assertEqual(self.w.job(1)['status'],'done')
            before=self.out.stat().st_mtime_ns
            self.w.resume(1)
            self.assertEqual(self.out.stat().st_mtime_ns,before)
            self.assertEqual(self.out.read_text(encoding='utf8'),LINES['R1-1'])
            self.assertEqual(m.call_count,2)
    def test_no_hit(self):
        with patch('autonomy.completion',return_value=WRITE) as m:
            self.w.command('/自主 '+NEW.replace('到货','遗失'))
            self.assertEqual(m.call_count,1)
        self.assertFalse(self.out.exists())
        self.assertIn('未新建文件',self.w.status(1))
    def test_model_extract_order(self):
        with patch('autonomy.completion',side_effect=[{'lines':['R1-2']},{'lines':['R1-1']}]):
            log=[]
            self.assertEqual(extract('g',LINES,'到货',log.append)['body'],LINES['R1-1'])
            self.assertEqual(len(log),1)
    def test_draft_no_invented_numbers(self):
        with patch('autonomy.completion',return_value={'refs':['R1-1'],'body':'青松 3500'}):
            self.assertRaises(ValueError,draft,'g',LINES,lambda x:None)
    def test_unknown_citation(self):
        with patch('autonomy.completion',return_value={'refs':['R1-9'],'body':'青松'}):
            self.assertRaises(ValueError,draft,'g',LINES,lambda x:None)
    def test_review_revises(self):
        obj=dict(refs=['R1-1'],body='青松 30')
        with patch('autonomy.completion',side_effect=[obj,{'ok':False},obj,{'ok':True}]):
            log=[]
            self.assertEqual(draft('g',LINES,log.append),obj)
            self.assertEqual(len(log),1)
    def test_cancel(self):
        self.submit()
        self.w.cancel(1)
        self.assertRaises(ValueError,self.w.resume,1)
        self.assertFalse(self.out.exists())
    def test_source_changed(self):
        self.submit()
        self.w.resume(1,True)
        self.source.write_bytes(b'new source')
        self.w.resume(1)
        self.assertEqual(self.w.job(1)['status'],'failed')
        self.assertFalse(self.out.exists())
    def test_same_name_after_planning(self):
        self.submit()
        self.out.write_bytes(b'original')
        self.w.resume(1)
        self.assertEqual(self.out.read_bytes(),b'original')
        self.assertFalse(self.w.milestones(1))
    def test_visual_collision(self):
        with patch('autonomy.completion',side_effect=[WRITE,{'lines':['R1-1']},{'id':'W1','method':'text'}]),patch('grounding.confirm_new_document',side_effect=lambda *a,**kw:self.out.write_bytes(b'kept')):
            self.w.command('/自主 '+NEW+'视觉保存')
        self.assertEqual(self.out.read_bytes(),b'kept')
        self.assertEqual(self.w.job(1)['status'],'failed')
    def test_visual_recovery(self):
        with patch('autonomy.completion',side_effect=[WRITE,{'lines':['R1-1']},{'id':'W1','method':'text'}]) as llm,patch('grounding.confirm_new_document',side_effect=[ValueError('窗口关闭'),{}]) as vision:
            self.w.command('/自主 '+NEW+'视觉保存')
            self.assertFalse(self.out.exists())
            self.assertEqual(self.w.milestones(1)[3]['state'],'intent')
            self.w.resume(1)
            self.assertEqual(self.out.read_text(encoding='utf8'),LINES['R1-1'])
            self.assertEqual(vision.call_count,2)
            self.assertTrue(all(c.kwargs['secondary'] for c in vision.call_args_list))
            self.assertEqual(llm.call_count,3)
    def test_stop_notepad_in_secondary_suite(self):
        new={**WRITE,'create':[['W1','notepad']]}
        with patch('autonomy.completion',side_effect=[new,{'lines':['R1-1']},{'id':'W1','method':'notepad'}]),patch('desktop.Desktop.open_note') as note:
            self.w.command('/自主 '+NEW.replace('新建','用记事本新建'))
            note.assert_not_called()
        self.assertEqual(self.w.job(1)['status'],'failed')
        self.assertFalse(self.out.exists())
if __name__=='__main__':unittest.main()
