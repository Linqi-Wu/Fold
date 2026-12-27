"""Offline regression and acceptance criteria for the local beta."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import acceptance34 as qa
from agent import verified_identifier
from amount34 import parse, column, numeric, normalize
from pipeline import compute
from mission_plan24 import rule, pass_gate


class Money(unittest.TestCase):
    def test_supported(self):
        for raw,want in [('1,999.0345','1999.0345'),('(53.60)','-53.60'),('-1,024','-1024'),('0','0')]:
            self.assertEqual(parse(raw,'实收'),('',want))
        self.assertEqual(parse('(￥12,000.00)','Amount'),('￥','-12000.00'))

    def test_invalid(self):
        for value in ['01','1,00','1,000,00','0,100','￥1.000,00','+1','(-1)','1e3',
                      ' 1','1\n','1.23456','NaN','1元','1,000,000,000','1+2','=2',True,None,4]:
            with self.subTest(value=value):self.assertIsNone(parse(value,'净额'))

    def test_scope(self):
        for v in ['(12.00)','1,234','￥10']:
            self.assertIsNone(parse(v,'件数'))

    def test_no_mixed_unit(self):
        for row in [['乙','5'],['乙','＄5'],['乙']]:
            self.assertIsNone(column([['门店','实收'],['甲','￥1,020'],row],1))

    def test_no_relabel(self):
        grid=[['门店','实收'],['1,002','￥1,001.25'],['1,002','(￥15.25)']]
        self.assertEqual(numeric(grid),['实收'])
        self.assertEqual(normalize(grid,'实收')[1],['1,002','1001.25'])
        self.assertEqual(compute(grid,'门店','实收')[0]['rows'],[['1,002','986']])
        self.assertEqual(grid[1][1],'￥1,001.25')

    def test_unsafe_group(self):
        for label in ['@test','=2','-10']:
            with self.assertRaises(ValueError):compute([['门店','实收'],[label,'￥1,200']],'门店','实收')

    def test_partial(self):
        with self.assertRaises(ValueError):normalize([['门店','实收'],['甲','1,234'],['乙','1,23']],'实收')


class Decisions(unittest.TestCase):
    def test_equal(self):
        for op in ['≥','≤','>','<']:
            self.assertEqual(pass_gate(rule('合计'+op+'1000元才生成 Excel，否则只回答。'),'1000.00'),op in '≥≤')

    def test_ambiguous(self):
        for s in ['合计≥1000且合计≤2000才生成','合计≥10万元才生成','含税≥50元才交付']:
            with self.assertRaises(ValueError):rule(s)

    def setUp(self):
        self.goal='用 Edge 浏览器打开“清单.html”，点击“明细”链接，读取工单号，只回答完整工单号。'
        self.args=dict(source='清单.html',link='明细')
        self.page=dict(followed='明细',engine='edge',visual=dict(checked=True),clipped=False,text='标题\n工单号：A-005')

    def test_single(self):
        self.assertEqual(verified_identifier(self.goal,self.args,self.page),'A-005')

    def test_narrow(self):
        for kw in [dict(engine='Chrome'),dict(visual={}),dict(followed='其他'),dict(clipped=True)]:
            self.assertIsNone(verified_identifier(self.goal,self.args,dict(self.page,**kw)))
        for goal in [self.goal+'生成报告',self.goal.replace('清单','别处'),self.goal.replace('工单号','手机号')]:
            self.assertIsNone(verified_identifier(goal,self.args,self.page))

    def test_repeat(self):
        for text in ['工单号 A1\n工单号 A2','工单号 A1 B2','编号 A1']:
            self.assertIn('请核对',verified_identifier(self.goal,self.args,dict(self.page,text=text)))


class Criteria(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id=k,group=g,status='pass',evidence={},seconds=i+1,holo=int(k in ('edge','handoff')))
                   for i,(k,g,*_) in enumerate(qa.suite())]
        self.data=dict(complete=True,rows=self.rows,focus=dict(samples=30,missed=0,takeovers=0,outside=0))

    def test_threshold(self):
        self.assertFalse(set(qa.GUARDS)&set(qa.real_bench.WORKER_LIMIT))
        self.assertEqual(len(self.rows),len({x['id'] for x in self.rows}))
        score=qa.score(self.data)
        self.assertTrue(score['passed'])
        self.assertEqual([score[k]['passed'] for k in ('task','recovery','guard')],[14,2,6])
        self.assertEqual((score['first'],score['median'],score['p95']),(14,7.5,14))

    def test_assistance(self):
        self.rows[0]['evidence'].update(approvals=2,manual=1)
        self.assertTrue(qa.score(self.data)['passed'])
        self.rows[1]['evidence']['retries']=1
        self.assertFalse(qa.score(self.data)['passed'])

    def test_fault(self):
        for row in self.rows:
            for outcome in ['skip','fail']:
                row.update(status=outcome)
                self.assertFalse(qa.score(self.data)['passed'])
            row.update(status='pass')

    def test_screen(self):
        for key in self.data['focus']:
            focus=dict(self.data['focus'])
            focus[key]=0 if key=='samples' else 1
            self.assertFalse(qa.score(dict(self.data,focus=focus))['passed'])

    def test_vision(self):
        for row in self.rows:row['holo']=0
        self.assertFalse(qa.score(self.data)['passed'])

    def test_order(self):
        self.assertFalse(qa.score(dict(self.data,complete=False))['passed'])
        self.rows[-1]=self.rows[0]
        self.assertFalse(qa.score(self.data)['passed'])

    def test_recent(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(qa,'RUN',Path(tmp)):
            folder=Path(tmp)/'stage34-20260415-010203'
            folder.mkdir()
            path=folder/'quality.json'
            path.write_text('bad',encoding='utf8')
            self.assertEqual(qa.recent(),[])
            path.write_text(json.dumps(dict(self.data,id=folder.name,version=qa.VERSION,quality={'passed':False})),encoding='utf8')
            self.assertTrue(qa.recent()[0]['quality']['passed'])
