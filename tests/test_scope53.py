"""Synthetic local examples only. No services, UI, or model inference."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, row_state
from delivery50 import contract, withheld
from planning import digest
import qwen
import routing52
import workspace40


class ScopeTests(TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name) / 'work'
        self.root.mkdir()
        for n in ('南坡.txt', '影印.md', '前次.txt'):
            (self.root/n).write_text('标本七件', encoding='utf8')
        self.c = Controller(self.root, self.root.parent/'state', test=True)
        self.addCleanup(self.c.close)
        for mocked in (patch.object(qwen, 'profile', {'mode':'gguf', 'context':4096}),
                       patch('reason41.infer', side_effect=AssertionError('no inference')),
                       patch.object(qwen, 'api', side_effect=AssertionError('no calls'))):
            mocked.start()
            self.addCleanup(mocked.stop)

    def preview(self, goal):
        ids = []
        self.c.perform(dict(action='ask', mode='smart', text=goal, preview=True), ids.append)
        n, = ids
        return self.c.w.job(n)

    def test_literal_roles_and_narrowing(self):
        for goal in ('参照「南坡.txt」，请整理一张「馆藏.xlsx」。',
                     '请以「南坡.txt」为依据，整理成一张「馆藏.xlsx」。',
                     '交付物为「馆藏.xlsx」，仅参考「南坡.txt」。',
                     '根据南坡.txt核对，整理成一张「馆藏.xlsx」。',
                     '根据「南坡.txt」，我需要一份「馆藏.xlsx」。'):
            with self.subTest(goal=goal):
                self.assertEqual(workspace40.select(self.root,goal), (['南坡.txt'], '馆藏.xlsx'))
                job = self.preview(goal)
                self.assertEqual(job['goal'], goal)
                self.assertEqual(job['sources'], {'南坡.txt':digest(self.root/'南坡.txt')})
                self.assertEqual(job['steps'][-1]['scope53']['source_mode'], 'named')
                self.assertEqual(row_state(self.c.w,job['id'])['review'], 'pending')
                self.assertFalse((self.root/'馆藏.xlsx').exists())

    def test_plural_sources(self):
        for goal in ('来源是「南坡.txt」和「影印.md」。交付物为「馆藏.xlsx」。',
                     '把「南坡.txt」与「影印.md」合并为「馆藏.xlsx」。'):
            self.assertEqual(workspace40.select(self.root,goal), (['南坡.txt','影印.md'], '馆藏.xlsx'))

    def test_prior_results_and_speculation(self):
        for label in ('交付物','成品','输出文件','新文件'):
            job = self.preview('根据上一版'+label+'「南坡.txt」核对数量。')
            self.assertEqual(job['steps'][-1]['scope53']['approval'],'read_only')
            self.assertEqual(set(job['sources']),{'南坡.txt'})
        for goal in ('请根据材料，准备一张「馆藏.xlsx」是否可行？',
                     '根据材料，是否可以整理一份「馆藏.xlsx」？',
                     '依据材料，考虑整理一张「馆藏.xlsx」。'):
            self.assertTrue(withheld(goal,'馆藏.xlsx'),goal)
            self.assertFalse(workspace40.select(self.root,goal)[1],goal)

    def test_existing_workspace_and_free_composition(self):
        job = self.preview('请新建「馆藏.xlsx」，结合现有数据整理表格。')
        self.assertEqual(set(job['sources']), {'南坡.txt','前次.txt','影印.md'})
        self.assertEqual(job['steps'][-1]['scope53']['source_mode'], 'workspace')
        for goal in ('新建「记录.txt」，内容是一首诗。', '我需要一份「说明.txt」。',
                     '只参考「南坡.txt」，不要参考「前次.txt」，请生成「馆藏.xlsx」。'):
            self.assertIsNone(workspace40.select(self.root,goal),goal)

    def test_conditions_and_preconditions(self):
        for g in ('根据材料，只有已签收的才计入。请生成「馆藏.xlsx」。',
                  '根据材料新建「馆藏.xlsx」。如果没有数量，留空。',
                  '根据材料新建「馆藏.xlsx」。若编号相同，取日期最晚的一条。'):
            self.assertFalse(withheld(g,'馆藏.xlsx'),g)
            self.assertTrue(self.preview(g)['steps'][-1]['scope53']['field_rules'])
        for g in ('根据材料，若有记录，留空，再新建「馆藏.xlsx」。',
                  '如果数量相同，按天排序，再新建「馆藏.xlsx」。',
                  '根据材料新建「馆藏.xlsx」。只有材料齐全才做。',
                  '根据材料新建「馆藏.xlsx」。如果记录批准，留空。',
                  '根据材料新建「馆藏.xlsx」。若编号相同，取日期最晚的一条。先问我。'):
            self.assertTrue(withheld(g,'馆藏.xlsx'),g)
            with self.assertRaises(ValueError):
                contract(g,[dict(op='create',workspace=True,path='馆藏.xlsx')])

    def test_prohibitions_are_bounded(self):
        prefix = '根据材料新建「馆藏.xlsx」。'
        for text in ('不要进行任何实际支付','不要真的发送或提交','不要删除或覆盖原文件',
                     '别做真实的外部操作','别做任何真实支付'):
            with self.subTest(text=text):
                job = self.preview(prefix+text+'。')
                self.assertEqual([s['op'] for s in job['steps']],['read']*3+['reason','create','answer'])
                self.assertEqual(job['steps'][-1]['scope53']['approval'],'create_only')
                self.assertTrue(job['steps'][-1]['scope53']['prohibited'])
                routing52.validate_job(job)
        for text in ('别做任何真实支付，再付款','不要真的发送或提交，发给同事',
                     '不要删除或覆盖原文件，然后上传','不要禁止发送','不用不提交','不要发送，提交'):
            with self.assertRaises(ValueError):
                self.preview(prefix+text+'。')

    def test_audit_must_agree(self):
        goal = '参照「南坡.txt」，请整理一张「馆藏.xlsx」。'
        job = self.preview(goal)
        for key, value in [('sources',['前次.txt']),('target','副本.xlsx'),('approval','read_only')]:
            steps = deepcopy(job['steps'])
            steps[-1]['scope53'][key] = value
            self.assertRaises(ValueError,contract,goal,steps)
        self.assertRaises(ValueError,contract,goal,[dict(op='answer',workspace=True)])
        self.assertRaises(ValueError,contract,goal,[dict(op='create',workspace=True,path='副本.xlsx')])

    def test_api_and_missing_sources(self):
        with patch.object(qwen,'profile',{'mode':'api'}):
            self.assertIsNone(workspace40.select(self.root,'根据材料，我需要一份「馆藏.xlsx」。'))
            self.assertFalse(routing52.contextual('根据材料，请整理一张「馆藏.xlsx」。不要真的发送或提交。'))
        for g in ('根据「佚失.txt」，我需要一份「馆藏.xlsx」。',
                  '参照「南坡.txt」，请整理一张「前次.txt」。'):
            self.assertRaises(ValueError,workspace40.select,self.root,g)

    def test_changed_source_blocks_approval(self):
        job = self.preview('参照「南坡.txt」，请整理一张「馆藏.xlsx」。')
        n = job['id']
        ticket = row_state(self.c.w,n)['ticket']
        (self.root/'南坡.txt').write_text('更新后的清点记录',encoding='utf8')
        with self.assertRaises(ValueError):
            self.c.perform(dict(action='approve',id=n,ticket=ticket),lambda _:None)
        self.assertFalse((self.root/'馆藏.xlsx').exists())
        self.assertEqual(row_state(self.c.w,n)['review'],'pending')

    def test_related_file_is_a_source_only_after_an_explicit_input(self):
        from general49 import named
        for verb in ('关联','联结','匹配到'):
            goal='按「材料.xlsx」的代码'+verb+'「规格.xlsx」的编号，生成「分布.xlsx」。'
            self.assertEqual(named(goal)[:2],(['材料.xlsx','规格.xlsx'],['分布.xlsx']))
            self.assertIsNone(named(goal.replace(verb,'不要'+verb)))
            self.assertIsNone(named(goal.replace('规格.xlsx','规格.txt')))
        self.assertIsNone(named('关联「规格.xlsx」的编号，生成「分布.xlsx」。'))

    def test_approved_output_readback(self):
        from openpyxl import Workbook, load_workbook
        book = Workbook()
        for row in [['场馆','花草','木材'],['东厅',4,0],['西厅',0,7]]:
            book.active.append(row)
        book.save(self.root/'展品.xlsx')
        book.close()
        before = {p.name:digest(p) for p in self.root.iterdir()}
        goal = ('仅根据「展品.xlsx」，请整理一张「分布.xlsx」，做成长表，'
                '非零数量按从左到右三列「场馆」「品种」「数量」。不要真的发送或提交。')
        job = self.preview(goal)
        n = job['id']
        state = row_state(self.c.w,n)
        self.assertEqual(state['review'],'pending')
        self.assertEqual(set(job['sources']),{'展品.xlsx'})
        out = self.root/'分布.xlsx'
        self.assertFalse(out.exists())
        self.c.perform(dict(action='approve',id=n,ticket=state['ticket']),lambda _:None)
        self.assertEqual(self.c.w.job(n)['status'],'done',self.c.w.job(n)['error'])
        self.assertEqual({p.name:digest(p) for p in self.root.iterdir() if p!=out}, before)
        result = load_workbook(out,read_only=True)
        try:
            self.assertEqual(list(result.active.values), [('场馆','品种','数量'),('东厅','花草',4),('西厅','木材',7)])
        finally:
            result.close()
