"""Development checks on independent fixtures. No model, network or onscreen UI."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock,patch
from decimal import Decimal
from planning import digest
from workspace40 import select
from center_core import Controller,row_state
from scope41 import read_guard
import tables50 as t
import bounds50 as b
import delivery50 as d
from quality42 import NeedsInput
from operations41 import collect,exact

class Contract(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.root=self.base/'Workspace'
        self.root.mkdir()
        (self.root/'总览.txt').write_text('果园',encoding='utf8')

    def test_content(self):
        for suffix in ('如果遇到下雨怎么办。','若有欠款则标明差额。','不要写入姓名。','为零的行别生成记录。'):
            self.assertEqual(select(self.root,'按材料给我准备「交接.md」，'+suffix),(['总览.txt'],'交接.md'))

    def test_conditional_not_permission(self):
        for f in ('如果明天下雨才建文件','如果审核通过就标明并创建','先问我','先别写','别生成文件','如果已批准就写','只有开会才能做','不要保存','先不做'):
            g='根据材料新建「交接.md」。'+f
            self.assertFalse((select(self.root,g) or ([],None))[1],g)
            with self.assertRaises(ValueError):d.contract(g,[dict(op='create',workspace=True,path='交接.md')])

    def test_contract_wrong(self):
        for steps in ([],[dict(op='create',path='副本.txt')],[dict(op='answer',workspace=True)]):
            with self.assertRaises(ValueError):d.contract('请新建「交接.md」',steps)

    def test_read_only(self):
        g='根据「总览.txt」回答覆盖主题有哪些，不要修改。'
        self.assertFalse(read_guard(g))
        self.assertFalse(read_guard('比较哪份讲稿覆盖主题，然后覆盖原文件。'))
        self.assertTrue(read_guard('比较哪份讲稿覆盖主题，告诉我选哪份。'))

    def test_rename_intent(self):
        for g in ('请重命名资料并新建「对照.txt」。','新建「对照.txt」，不要真的改名，再重命名原件。'):
            self.assertIn('重命名',d.draft_only(g))

    def test_final_receipt(self):
        p=self.root/'交接.md'
        p.write_bytes(b'test')
        w=Mock(root=self.root)
        w.job.return_value=dict(goal='新建「交接.md」',steps=[dict(op='create',verified41=True,path=p.name),dict(op='answer')])
        w.milestones.return_value={1:dict(state='done',hash=digest(p)),2:dict(state='done')}
        with patch('reason41.verified',return_value='test'):
            d.final_check(w,1)
            w.milestones.return_value[1]['state']='intent'
            with self.assertRaises(ValueError):d.final_check(w,1)
            w.milestones.return_value[1]['state']='done'
            p.write_bytes(b'replaced')
            with self.assertRaises(ValueError):d.final_check(w,1)
            w.milestones.return_value[1]['hash']=digest(p)
            with self.assertRaises(ValueError):d.final_check(w,1)
            p.unlink()
            with self.assertRaises(ValueError):d.final_check(w,1)

    def test_no_completion_when_condition_unmet(self):
        c=Controller(self.root,self.base/'state',test=True)
        self.addCleanup(c.close)
        with patch('reason41.infer',side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError,'未创建文件'):
                c.perform(dict(action='ask',mode='smart',text='根据材料，如果上级批准就新建「总结.md」。'),lambda n:None)
        self.assertFalse((self.root/'总结.md').exists())

    def test_approval_before_grid(self):
        from openpyxl import Workbook,load_workbook
        book=Workbook()
        book.active.append(['乡镇','苹果','梨'])
        book.active.append(['山村',7,0])
        book.save(self.root/'种植.xlsx')
        book.close()
        c=Controller(self.root,self.base/'state',test=True)
        self.addCleanup(c.close)
        goal='根据「种植.xlsx」新建「农产.xlsx」，做成长表，非零数量按从左到右三列「乡镇」「品种」「数量」。'
        ids=[]
        with patch('reason41.infer',side_effect=AssertionError):
            c.perform(dict(action='ask',mode='smart',text=goal),ids.append)
            n,=ids
            status=row_state(c.w,n)
            self.assertEqual(status['review'],'pending')
            out=self.root/'农产.xlsx'
            self.assertFalse(out.exists())
            c.perform(dict(action='approve',id=n,ticket=status['ticket']),lambda _:None)
            self.assertEqual(c.w.job(n)['status'],'done',c.w.job(n))
            wb=load_workbook(out,read_only=True)
            try:self.assertEqual(list(wb.active.values),[('乡镇','品种','数量'),('山村','苹果',7)])
            finally:wb.close()

class Math(TestCase):
    def test_percentage_equation(self):
        from quality42 import check_equations
        for good in ('核验：7÷12＝58.3％','(5+2)/25 = 28%','6÷8×100=75%','1÷4=25.00%'):
            check_equations(good)
        for bad in ('比例：36÷72=51%','7/12=58.5％','(4+1)/10=55%','8÷0=70%','5÷6×100=90%'):
            with self.assertRaises(ValueError):check_equations(bad)

    def test_enrichment(self):
        self.assertEqual(b.enrichment(120,25,50),(30,90,60,90,180))
        for a,c in [(50,40),(30,100)]:
            with self.assertRaises(NeedsInput):b.enrichment(10,a,c)
        goal='只能加纯乙液，最少加多少毫升使乙占五成？列出最终重量。'
        card='当前液体共120毫升，其中甲占75%，乙占25%。目标是乙占50%，两液体积直接相加；无损耗。'
        self.assertIn('加入纯乙60毫升',b.blend(goal,card))
        with self.assertRaises(NeedsInput):b.blend(goal.replace('五成','六成'),card)
        self.assertIsNone(b.blend(goal,card.replace('无损耗','损耗待定')))

    def test_unpivot(self):
        v=t.unpivot(['仓','北','南'],[['01','1.5','0'],['02','0','5']],['仓','方向','数量'])
        self.assertEqual(json.loads(v)[1:],[['01','北',1.5],['02','南',5]])
        with self.assertRaises(NeedsInput):t.unpivot(['仓','北','北'],[],['仓','方向','数量'])

    def test_bad_numbers(self):
        for n in ('NaN','10e5','-1','1/2','','=1+1','12块','0.01'):
            with self.assertRaises(NeedsInput):t.count(n)

    def test_stock(self):
        h=['区域','北已占','北空格锁定','北额定']
        self.assertEqual(json.loads(t.capacity(h,[['B',2,4,9]],['区域','总','锁','余']))[1],['B',9,4,3])
        with self.assertRaises(NeedsInput):t.capacity(h,[['B',2,4,5]],['区域','总','锁','余'])

    def test_distinct(self):
        attempts=[['11',what,'正式','合格'] for what in ('急救','识图','测量','识图')]
        attempts+=[['22','识图','演示','合格']]
        self.assertEqual(t.qualified([['夜','11'],['夜','11'],['早','22']],attempts,['识图','测量','急救']),[['夜',1],['早',0]])

    def test_freight(self):
        r=[['a','3.01',1,1,2],['b',1,30,20,60],['c',1,1,2,3]]
        self.assertEqual(t.freight(r,6000,7,4),[['a',4,19],['b',6,27],['c',1,7]])
        with self.assertRaises(NeedsInput):t.freight(r,0,5,4)

    def test_time(self):
        starts=[['7','4月30日','23:55'],['8','5月1日','09:00']]
        events=[['7','5月1日','00:25','人工'],['7','4月30日','23:55','人工'],['7','5月1日','00:05','人工'],['8','5月1日','09:10','自动']]
        self.assertEqual(t.first_response(starts,events,10,'缺'),[['7',10,'达标'],['8','缺','未达标']])
        with self.assertRaises(NeedsInput):t.first_response(starts,events+[['7','4月31日','00:05','人工']],10,'缺')

    def test_sample(self):
        rec=[(str(i),'作废' if i==0 else '有效') for i in range(8)]
        self.assertEqual(t.sample(rec,1,2,True),['1','3','5','7'])
        self.assertEqual(t.sample(rec,2,2,True),['2','4','6','7'])
        with self.assertRaises(NeedsInput):t.sample(rec,1,0,False)

    def test_prefix(self):
        r=t.prefix_map([['一','T1Z'],['二','PT1']],{'T':'橙','T1':'蓝'},'无')
        self.assertEqual(r,[['一','蓝'],['二','无']])

    def test_incomplete_rules(self):
        with self.assertRaises(NeedsInput):t.join_actions([['1','无盖','待处理']],{})

    def test_varied_ranges(self):
        for width in range(1,9):
            for excluded in ([1,2,6,6],[1,5,8],[6],[]):
                candidates=[(i,i+width-1) for i in range(1,10-width) if not set(range(i,i+width)).intersection(excluded)]
                self.assertEqual(b.interval(1,8,excluded,width),next(iter(candidates),None))

    def test_intersection(self):
        self.assertEqual(b.intersection(20,5,6),(0,5))
        self.assertEqual(b.intersection(30,15,20,11),(24,6,4,9))
        with self.assertRaises(NeedsInput):b.intersection(30,15,20,3)

    def test_rate(self):
        self.assertIn('通过3件',b.rate([['北',8,5],['南',3,'待报']],Decimal('70')))
        with self.assertRaises(NeedsInput):b.rate([['北',8,10],['南',3,'待报']],Decimal('65'))

    def test_fallback(self):
        g='汇总表格，做成长表非零数量按从左到右三列「仓」「类别」「数量」，只保留库存超过五件的。'
        c=collect(g,[dict(op='read',path='入库.xlsx',data=dict(sheets=[dict(rows=[['仓','大','小'],['西','6','2']])]))])
        self.assertIsNone(exact(g,c,'.xlsx'))
