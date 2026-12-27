"""Offline contracts with synthetic fixtures. No model server or challenge data."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from center_core import Controller,details,row_state
from office_tools import inspect_document
from reason41 import Request,authorize_content
from operations41 import collect
import quality42 as qc
import qwen,scope41


class Calculations(TestCase):
    def test_precedence(self):
        self.assertEqual(qc.calculate('2+3*4'),14)
        self.assertEqual(qc.calculate('18/3/2-1'),2)
        self.assertEqual(qc.calculate('-(2 - 6)*2+(8÷4)'),10)

    def test_decimal(self):
        self.assertEqual(qc.calculate('0.8−0.7'),Decimal('0.1'))

    def test_sources(self):
        self.assertEqual(qc.formula_hints('CALC (9+8)*2\nCALC 34/2\nCALC 49+1','数据 9 8'),
                         ['(9+8)*2 = 34','34/2 = 17'])

    def test_no_language(self):
        for s in ('','1 + ', '2 ** 6','abs(3)','[2]','4,8','10=10','5//3','1/0','8 9','(1','0.4e10','√4'):
            with self.subTest(s=s),self.assertRaises(ValueError):qc.calculate(s)

    def test_bounds(self):
        for s in ('1+'*112+'1','12345678900000*12345678900000','2+'*35+'1','('*16+'8'+')'*16):
            with self.assertRaises(ValueError):qc.calculate(s)

    def test_full_equation(self):
        qc.check_equations('共 7+3×2=13 件')
        for text in ('7+3×2=6','12/3=5','总共 (30+6)/4=4','32÷0=8'):
            with self.subTest(text=text),self.assertRaises(ValueError):qc.check_equations(text)

    def test_union(self):
        self.assertEqual(qc.intervals(['08:00','08:50'],[('08:45','09:15'),('07:31','08:10'),
            ('08:05','08:25'),('08:11','08:23'),('07:40','07:55')]),(30,[('08:00','08:25'),('08:45','08:50')]))

    def test_empty(self):
        self.assertEqual(qc.intervals(['13:30','14:30'],[('12:00','13:30')]),(0,[]))

    def test_invalid(self):
        for a,b in [('11:20','10:00'),('24:00','18:00'),('07:00','07:00')]:
            with self.assertRaises(ValueError):qc.intervals((a,b),[])

    def test_categories(self):
        c=collect('测试',[dict(op='read',path='t.xlsx',data={'sheets':[dict(rows=[
            ['类型','起始','终止'],['巡查','10:05','10:35'],['演习','10:25','10:40']]) ]})])
        hints=qc.temporal('合并 10:10 到 10:50 的重叠时段',c)
        self.assertEqual(hints,['巡查 区间并集 25分钟 10:10–10:35','演习 区间并集 15分钟 10:25–10:40'])

    def test_zones(self):
        c=collect('转换',[dict(op='read',path='f.txt',data={'text':'甲 UTC+07:30，乙 UTC−03:00，甲地 04:20，历时 20分钟。'})])
        hints=qc.temporal('变为乙地本地时间',c)
        self.assertIn('前日 17:50',hints[0])
        self.assertIn('前日 18:10',hints[0])


class Delivery(TestCase):
    def check(self,goal,text,path='a.txt'):
        qc.check_delivery(Request(goal,path,Path(path).suffix,False),text)

    def test_sentence(self):
        self.check('合成一句话','价格为2.5元，每人一份。')
        with self.assertRaises(ValueError):self.check('只写一句','上午有雨。多云。')

    def test_question(self):
        self.check('先问我选哪份','用哪份？','')
        with self.assertRaises(ValueError):self.check('先问我选哪份','选第一份。','')

    def test_limits(self):
        with self.assertRaises(ValueError):self.check('不超过5个字','库存数量已确定')

    def test_delimiter(self):
        self.check('每行 代号｜颜色','R｜红\nB｜蓝')
        with self.assertRaises(ValueError):self.check('每行 代号｜颜色','R｜红\nB｜')

    def test_columns(self):
        with self.assertRaises(ValueError):self.check('列名用「天数」「总计」','[["总计","天数"],[4,8]]','a.xlsx')

    def test_blank(self):
        with self.assertRaises(qc.NeedsInput):self.check('写明细表','[["数量"]]','a.xlsx')

    def test_discrepancy(self):
        self.assertTrue(qc.reconcile([['a'],[5]],[['a'],[5.0]]))
        for b in [[['a'],[4]],[['a'],['5']],[['a']],[['b'],[5]]]:
            self.assertFalse(qc.reconcile([['a'],[5]],b))

    def test_denied(self):
        self.assertIsNotNone(scope41.read_guard('清理档案前请核对能否处理。不要删除或建单。'))
        for s in ('不要删除，先建单','不要发送，清理库存','不要删除，改为上传','不要删除，帮我执行命令'):
            self.assertIsNone(scope41.read_guard(s))


class Integration(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'sample'
        self.root.mkdir()
        (self.root/'材料.txt').write_text('航线甲，旅客七人。',encoding='utf8')
        self.c=Controller(self.root,Path(tmp.name)/'journal',test=True)
        self.addCleanup(self.c.close)
        self.ids=[]
        self.path=self.root/'汇款表.xlsx'

    def request(self,responses,goal='根据材料新建汇款表.xlsx。列名用「航线」「人数」。'):
        w=self.c.w
        with patch('reason41.infer',side_effect=responses) as p:
            self.c.perform(dict(action='ask',mode='smart',text=goal),self.ids.append)
            n,=self.ids
            status=row_state(w,n)
            self.assertEqual(status['review'],'pending')
            p.assert_not_called()
            self.c.perform(dict(action='approve',id=n,ticket=status['ticket']),lambda _:None)
        return details(w,n),p

    def test_disagreement_pauses(self):
        a='[["航线","人数"],["甲",7]]'
        result,p=self.request(['NEED 数据',a,a,a.replace('7','9')])
        self.assertEqual(p.call_count,4)
        self.assertEqual(result['state'],'paused')
        self.assertIn('不一致',result['answer'])
        self.assertNotIn(a,p.call_args_list[-1].args[1])
        with patch.object(qwen,'api',side_effect=AssertionError):
            self.c.w.resume(result['id'])
        self.assertFalse(self.path.exists())
        self.assertEqual(self.c.w.job(result['id'])['status'],'paused')

    def test_agreement_writes(self):
        a='[["航线","人数"],["甲",7]]'
        result,p=self.request(['NEED 数据',a,a,a])
        self.assertEqual(result['state'],'done',result['error'])
        self.assertEqual(inspect_document(self.path)['sheets'][0]['rows'][1],['甲','7'])

    def test_unresolved(self):
        answer='请确认应选哪一天？'
        result,_=self.request(['NEED 日期',answer,answer],'请按材料将日期写到日历.txt。')
        self.assertEqual(result['state'],'paused')
        self.assertIn('哪一天',result['answer'])
        self.assertFalse((self.root/'日历.txt').exists())
