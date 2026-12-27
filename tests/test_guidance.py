"""Task guidance with local synthetic records and no model or desktop actions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from center_core import Controller, details


class TaskGuidance(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        workspace = root / 'workspace'
        workspace.mkdir()
        self.source = workspace / '茶单.txt'
        self.target = workspace / '样本.txt'
        self.source.write_bytes('编号：04\n备注：试饮区青瓷杯'.encode())
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        model = self.enterContext(patch.object(qwen, 'api', side_effect=AssertionError('Unexpected inference')))
        self.addCleanup(model.assert_not_called)
        self.ctrl = Controller(workspace, root / 'state', test=True)
        self.addCleanup(self.ctrl.close)
        self.w = self.ctrl.w

    def submit(self, *, write=True, field='编号'):
        tail = '只写原值，新建样本.txt。' if write else '只回答原值。'
        ids = []
        self.ctrl.perform(dict(action='ask', mode='smart', preview=True,
                               text=f'读取茶单.txt，提取{field}，{tail}'), ids.append)
        self.key, = ids
        item = self.check_view('planned')
        self.assertEqual(item['review'], 'pending' if write else '')
        self.assertFalse(self.target.exists())
        return item['ticket']

    def act(self, action, **params):
        self.ctrl.perform(dict(action=action, id=self.key, **params), lambda _: None)

    def check_view(self, state, guidance=''):
        item = details(self.w, self.key)
        rows = self.ctrl.snapshot()['jobs']
        row, = [r for r in rows if r['id'] == self.key]
        for view in (item, row):
            self.assertEqual(view['state'], state)
            self.assertEqual(view.get('guidance', ''), guidance)
        self.assertFalse(set(row) & {'error', 'answer', 'ticket', 'clarify', 'log', 'sources', 'record60'})
        for value in ('试饮区青瓷杯', item['error'], item['ticket'], item.get('clarify')):
            if value:
                self.assertNotIn(value, repr(rows))
        return item

    def check_pause_preserves(self, item):
        for _ in range(2):
            self.w.pause(self.key)
            again = self.check_view(item['state'], item['guidance'])
            self.assertEqual(again['error'], item['error'])
            self.assertEqual(again.get('clarify'), item.get('clarify'))

    def test_clarification_is_private_and_requires_new_approval(self):
        self.source.write_bytes('编号：04\n\n编号：09'.encode())
        first = self.submit()
        self.act('approve', ticket=first)
        item = self.check_view('paused', 'clarify')
        self.assertTrue(item['clarify'])
        self.assertNotEqual(item['clarify'], first)
        self.check_pause_preserves(item)
        self.act('clarify', ticket=item['clarify'], text='第1份第1列取第3行')
        pending = self.check_view('planned')
        self.assertEqual(pending['review'], 'pending')
        self.assertNotEqual(pending['ticket'], first)
        self.assertFalse(self.target.exists())
        self.act('approve', ticket=pending['ticket'])
        self.check_view('done')
        self.assertEqual(self.target.read_bytes(), b'09')

    def test_missing_field_needs_a_new_task_even_after_resume(self):
        self.act('approve', ticket=self.submit(field='批号'))
        item = self.check_view('paused', 'recheck')
        self.assertIn('批号', item['error'])
        self.assertFalse(item.get('clarify'))
        self.check_pause_preserves(item)
        self.act('resume')
        self.assertEqual(self.check_view('paused', 'recheck')['error'], item['error'])
        self.assertFalse(self.target.exists())
        self.act('cancel')
        self.check_view('cancelled')

    def test_exhausted_clarification_is_not_an_offer_to_retry(self):
        labels = ['编号', '品名', '色号', '站点']
        self.source.write_bytes(''.join(f'{name}：甲\n{name}：乙\n' for name in labels).encode())
        self.submit(write=False, field='、'.join(labels) + '，用竖线分隔')
        for column in range(1, 4):
            self.act('resume')
            item = self.check_view('paused', 'clarify')
            self.act('clarify', ticket=item['clarify'], text=f'第1份第{column}列取第{column * 2}行')
        self.act('resume')
        exhausted = self.check_view('paused', 'recheck')
        self.assertFalse(exhausted.get('clarify'))
        self.assertIn('站点', exhausted['error'])
        self.assertFalse(self.target.exists())

    def test_user_pause_and_one_step_allow_resume(self):
        self.submit(write=False)
        self.w.pause(self.key)
        self.assertFalse(self.check_view('paused', 'paused')['error'])
        self.act('step')
        self.assertEqual(self.check_view('paused', 'paused')['count'], 1)
        self.act('resume')
        self.assertEqual(self.check_view('done')['answer'], '04')
        self.assertFalse(self.target.exists())

    def test_conflict_after_approval_flags_destination_for_review(self):
        self.act('approve', ticket=self.submit(), hold=True)
        self.assertEqual(self.check_view('planned')['review'], 'approved')
        self.target.write_bytes(b'preserve existing contents')
        self.act('resume')
        item = self.check_view('failed', 'verify')
        self.assertTrue(item['error'])
        self.assertFalse(item['answer'])
        self.check_pause_preserves(item)
        self.assertEqual(self.target.read_bytes(), b'preserve existing contents')

    def test_read_failure_is_distinct_from_an_approved_write(self):
        self.submit(write=False)
        self.source.write_bytes('编号：05'.encode())
        self.act('resume')
        item = self.check_view('failed', 'failed')
        self.assertTrue(item['error'])
        self.check_pause_preserves(item)
        self.assertFalse(self.target.exists())
