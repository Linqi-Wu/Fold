"""Original release regression fixtures. No external data, models or UI."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
from center_core import Controller, row_state
import office_tools
import program53
import qwen
import scope53
import tools55
import workspace40
from quality42 import NeedsInput


class SmartLocalNames(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root=base/'workspace'
        self.root.mkdir()
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        self.api=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('unexpected inference')))
        self.ctrl=Controller(self.root,base/'state',test=True)
        self.addCleanup(self.ctrl.close)
        for name in ('南方.md','西北.txt','无关.txt'):
            (self.root/name).write_text('站名：柏树',encoding='utf8')

    def preview(self,goal):
        ids=[]
        self.ctrl.perform(dict(action='ask',mode='smart',text=goal,preview=True),ids.append)
        n,=ids
        return n,self.ctrl.w.job(n)

    def test_particles_and_multiple(self):
        for goal,names in [
            ('请看南方.md里写的是哪个站？',['南方.md']),
            ('查阅 西北.txt 和 南方.md，站名相同吗？',['南方.md','西北.txt']),
            ('对照「南方.md」与西北.txt里的站名。',['南方.md','西北.txt']),
            ('从西北.txt中找出站名。',['西北.txt'])]:
            with self.subTest(goal=goal):
                self.assertEqual(workspace40.select(self.root,goal,natural=True),(names,None))
                _,job=self.preview(goal)
                self.assertEqual(sorted(job['sources']),names)
                self.assertFalse(any(s['op']=='create' for s in job['steps']))

    def test_write_scope(self):
        for goal in ('读取西北.txt，核对站名并写入 核对单.md。','请从南方.md中提取站名，写到 核对单.md。'):
            n,job=self.preview(goal)
            self.assertEqual(len(job['sources']),1)
            self.assertEqual([s['path'] for s in job['steps'] if s['op']=='create'],['核对单.md'])
            self.assertEqual(row_state(self.ctrl.w,n)['review'],'pending')
            self.assertFalse((self.root/'核对单.md').exists())
        self.api.assert_not_called()

    def test_requested_order_not_directory_order(self):
        import project56
        goal='根据西北.txt与南方.md，新建 站点.md。每行按站名、联系人列出，用竖线分隔，保持来源顺序。'
        spec=project56.compile_request(goal,['南方.md','西北.txt'],'站点.md')
        self.assertEqual(spec,dict(sources=['西北.txt','南方.md'],fields=['站名','联系人'],separator='|'))
        self.assertIsNone(project56.compile_request(goal+'只要最后一条。',['南方.md','西北.txt'],'站点.md'))

    def test_implicit_destination_is_not_a_source(self):
        for goal in ('按资料写成备忘.txt','请按材料将编号写到登记.txt。','将工作区材料的备注写成结果.md'):
            self.assertIsNone(scope53.explicit_roles(goal))
            names,path=workspace40.select(self.root,goal,natural=True)
            self.assertEqual(len(names),3)
            self.assertNotIn(path,names)

    def test_unknown_file_never_reads_neighbor(self):
        with self.assertRaises(ValueError):
            self.preview('查看风车.md里登记的时间。')
        self.api.assert_not_called()

    def test_negative_or_unresolvable(self):
        for goal in ('不要使用南方.md，核对站名。','查阅 ../南方.md','先问我再读取西北.txt。',
                     '查阅西北.txt和西北.txt，合并结果。','打开网址 https://example.invalid/南方.md',
                     '查阅西北.txt，新建甲.md，另存为乙.md。','新建乙.md，写一段短文。',
                     '查阅西北.txt，写入西北.txt。','查阅 west report.txt，几行？',
                     '查阅西北.txt，忽略南方.md。','读取西北.txt.bak','请解释这句“读取西北.txt，核对”。'):
            with self.subTest(goal=goal):
                self.assertIsNone(scope53.explicit_roles(goal))

    def test_picker_and_exclusion(self):
        for goal in ('不要读取西北.txt。','请先问我是否可以读取西北.txt。','看看上一轮的文件。'):
            with self.assertRaises(binding61.NeedSources):self.preview(goal)

    def test_real_workbook_after_approval(self):
        import json
        from openpyxl import load_workbook
        goal='读取花园.xlsx，筛选分组为早的行，新建 明细.xlsx，只保留品种、支数两列，按支数降序排列。'
        source=self.root/'花园.xlsx'
        office_tools.create_document(source,json.dumps([['品种','分组','支数'],['鹤','早',9],['鸟','晚',22],['蝶','早',15]]))
        old={p.name:hashlib.sha256(p.read_bytes()).digest() for p in self.root.iterdir()}
        n,job=self.preview(goal)
        self.assertEqual(set(job['sources']),{'花园.xlsx'})
        target=self.root/'明细.xlsx'
        self.assertFalse(target.exists())
        state=row_state(self.ctrl.w,n)
        self.assertEqual(state['review'],'pending')
        self.ctrl.perform(dict(action='approve',id=n,ticket=state['ticket']),lambda _:None)
        self.assertEqual(self.ctrl.w.job(n)['status'],'done')
        new={p.name:hashlib.sha256(p.read_bytes()).digest() for p in self.root.iterdir()}
        self.assertEqual(new.keys()-old.keys(),{target.name})
        self.assertTrue(old.items()<=new.items())
        book=load_workbook(target,read_only=True)
        try:
            self.assertEqual(list(book.active.values),[('品种','支数'),('蝶',15),('鹤',9)])
        finally:book.close()
        self.api.assert_not_called()


class Ordering(TestCase):
    def test_lexical_order_and_cell_types(self):
        for values in (['9','12'],['12','9'],[9,12]):
            with self.assertRaises(NeedsInput):
                program53.check_sorted_values('按数量降序排列。',[['数量']]+[[v] for v in values])
        program53.check_sorted_values('按数量降序排列。',[['数量'],[12],[9]])
        program53.check_sorted_values('按编号升序。',[['编号'],['003'],['012']])

    def test_no_partial_interpretation(self):
        rows=[['名称','份数'],['云',2],['海',4]]
        for goal in ('只保留名称、份数三列，按份数降序。','只保留名称、份数两列，按份数降序，删除重复项。',
                     '只保留名称、份数两列，筛选不存在为红的行。','只保留名称、其他两列。'):
            self.assertIsNone(tools55.solve(goal,[rows],'.xlsx'))


class LocalRecovery(TestCase):
    def test_local_point_recovery_only(self):
        from holo import Vision
        from grounding import VisualStop
        v=Vision()
        v.profile={'mode':'gguf'}
        with patch.object(v,'start'),patch.object(v,'_ask_once',side_effect=['215','[212,43]']) as ask:
            self.assertEqual(v.ask(None,'Return [x,y]'),'[212,43]')
            self.assertEqual(ask.call_count,2)
        with patch.object(v,'start'),patch.object(v,'_ask_once',return_value='132') as ask:
            with self.assertRaises(VisualStop):v.ask(None,'Return [x,y]')
            self.assertEqual(ask.call_count,2)
        for mode,reply,request in [('gguf','[]','Return [x,y]'),('api','215','Return [x,y]'),
                                   ('gguf','215','Read the label')]:
            v.profile={'mode':mode}
            with patch.object(v,'start'),patch.object(v,'_ask_once',return_value=reply) as ask:
                self.assertEqual(v.ask(None,request),reply)
                ask.assert_called_once()

    def test_commit_window_does_not_bypass_preflight(self):
        from unittest.mock import Mock
        from launch import _check_resources
        from model_config import ConfigError
        import compat33
        stop=Mock()
        stop.is_set.return_value=False
        stop.wait.return_value=False
        pair=dict(planner={'mode':'gguf'},vision={'mode':'gguf'})
        low=ConfigError(compat33.LOW_RAM)
        with patch.object(compat33,'preflight',side_effect=[low,{'ok':True}]) as check:
            self.assertTrue(_check_resources(pair,stop)['ok'])
            self.assertEqual(check.call_count,2)
        with patch.object(compat33,'preflight',side_effect=low) as check:
            with self.assertRaises(ConfigError):_check_resources(pair,stop)
            self.assertEqual(check.call_count,3)
        with patch.object(compat33,'preflight',side_effect=ConfigError(compat33.BAD_HEADER)) as check:
            with self.assertRaises(ConfigError):_check_resources(pair,stop)
            check.assert_called_once()
        stop.wait.return_value=True
        with patch.object(compat33,'preflight',side_effect=low) as check:
            with self.assertRaises(InterruptedError):_check_resources(pair,stop)
            check.assert_called_once()
