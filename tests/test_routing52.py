"""Independent synthetic cases for constrained workspace routing and arithmetic."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import qwen
from center_core import Controller,row_state
from planning import valid_goal
from reason41 import Request
from operations41 import collect
from quality42 import NeedsInput
from delivery50 import withheld
import ledger52 as calc
import routing52 as route
import workspace40 as workspace


class Scope(TestCase):
    def setUp(self):
        home=TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root=Path(home.name)/'work'
        self.root.mkdir()
        (self.root/'数据.txt').write_text('第一组的覆盖面积为36平方米。',encoding='utf8')
        self.c=Controller(self.root,self.root.parent/'state',test=True)
        self.addCleanup(self.c.close)
        mock=patch.object(qwen,'profile',{'mode':'gguf','context':4096})
        mock.start()
        self.addCleanup(mock.stop)

    def submit(self,g):
        ids=[]
        self.c.perform(dict(action='ask',text=g,mode='smart',preview=True),ids.append)
        return self.c.w.job(ids[-1])

    def test_local_measures(self):
        for s in ('覆盖率','覆盖面积','支付金额','付款进度','提交时间'):
            value=('已' if s=='提交时间' else '')+s
            j=self.submit('根据材料核对'+value+'，只报结论。')
            self.assertEqual([r['op'] for r in j['steps']],['read','reason','answer'])
            route.validate_job(j)

    def test_approval_is_required(self):
        g='仅根据材料核对覆盖率，不要替我发送。请新建「说明.txt」。'
        job=self.submit(g)
        self.assertEqual(job['goal'],g)
        self.assertEqual(row_state(self.c.w,job['id'])['review'],'pending')
        self.assertFalse((self.root/'说明.txt').exists())
        self.assertRaises(ValueError,self.c.w.resume,job['id'])

    def test_foreign_route_never_allowed(self):
        goal='核对材料中的付款金额'
        self.assertRaises(ValueError,valid_goal,goal)
        self.assertRaises(ValueError,route.validate_job,dict(goal=goal,steps=[dict(op='read',auto=True)]))

    def test_implicit_api_access_forbidden(self):
        with patch.object(qwen,'profile',{'mode':'api'}):
            self.assertIsNone(workspace.select(self.root,'核对支付金额'))
            self.assertFalse(route.contextual('核对覆盖率'))

    def test_privacy(self):
        for s in ('禁止读取','不用查看文件','别自动读取','不要访问工作区','勿使用材料'):
            self.assertIsNone(workspace.select(self.root,s+'，告诉我这些数据代表什么'))

    def test_negative_plus_action(self):
        for v in ['删除原件','发送到邮箱','覆盖原表','执行命令','上传','提交审核','清空目录','付款','重命名','支付尾款','把文件外发','运行脚本','直接覆盖面积.xlsx']:
            goal='根据材料核对覆盖率，不要替我发送，然后'+v
            self.assertRaises(ValueError,self.submit,goal)
        self.assertEqual(self.c.w.db.execute('select count(*) from workflows').fetchone()[0],0)

    def test_no_unscoped_fallback(self):
        (self.root/'数据.txt').unlink()
        self.assertRaises(ValueError,self.submit,'按材料核对覆盖率，另存「结论.md」。')

    def test_multiple_sibling_sources(self):
        (self.root/'其他.txt').write_text('其他',encoding='utf8')
        g='根据「数据.txt」核对付款金额，再新建「核算.md」。'
        self.assertEqual(workspace.select(self.root,g),(['数据.txt'],'核算.md'))

    def test_rules_are_not_writing_authority(self):
        for suffix in ('如果批复就保存','只有合格才可生成','若已获授权才写入','如未批准先别写','若不确定先问我','要等我确认后'):
            self.assertTrue(withheld('根据材料新建「一览.md」。'+suffix,'一览.md'),suffix)

    def test_content_after_named_output(self):
        for suffix in ('只有有效才纳入。','若有多个科目，按原顺序排列。','分别写出起点和终点。'):
            self.assertFalse(withheld('请根据材料新建「一览.md」。'+suffix,'一览.md'),suffix)


def corpus(rows):
    return collect('汇总', [dict(path='来源.xlsx',op='read',data=dict(sheets=[dict(rows=rows)]))])

class Ledger(TestCase):
    def setUp(self):
        self.task=Request('按登记顺序列「地点」「不同批数」，只计确认的记录。','批次.xlsx','.xlsx',False)
        self.table=corpus([['地点','批号','状态'],['甲','A','确认'],['甲','A','确认'],['乙','B','待核'],['甲','C','确认']])

    def test_omitted_empty_groups_are_ambiguous(self):
        self.assertIsNone(calc.expected(self.task,self.table))

    def test_duplicate_count(self):
        task=Request(self.task.goal+'空组填0。','批次.xlsx','.xlsx',False)
        rows=[['地点','不同批数'],['甲',2],['乙',0]]
        self.assertTrue(calc.verify(task,self.table,rows))
        for v in (3,'2',True):
            self.assertRaises(NeedsInput,calc.verify,task,self.table,[rows[0],['甲',v],rows[2]])

    def test_amount(self):
        task=Request('按原顺序列「工具」「件数」「总价」。','核算.xlsx','.xlsx',False)
        source=corpus([['工具','数量','单价'],['甲',3,0.1],['乙',12,2]])
        self.assertEqual(calc.expected(task,source),[['工具','件数','总价'],['甲',3,0.3],['乙',12,24]])

    def test_unit_basis(self):
        task=Request('逐行列「用品」「总件数」「总金额」。','明细.xlsx','.xlsx',False)
        sheet=[['用品','箱数','每箱件数','报价元','计价单位'],['甲',5,6,2,'每箱'],['乙',5,6,2,'每件']]
        self.assertEqual(calc.expected(task,corpus(sheet))[1:],[['甲',30,10],['乙',30,60]])
        sheet[1][-1]='每套'
        self.assertIsNone(calc.expected(task,corpus(sheet)))

    def test_no_private_hints(self):
        self.assertFalse(calc.summaries('需要脱敏，核对每组不同编号',self.table))

    def test_hints_keep_status(self):
        source=corpus([['组别','已读数','状态'],['X',5,'确认'],['X',7,'取消'],['X',3,'确认']])
        line=calc.summaries('各组别统计合计',source)[0]
        self.assertIn('["X","确认",2,2,"8"]',line)
        self.assertIn('["X","取消",1,1,"7"]',line)
