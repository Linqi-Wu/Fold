"""A question selects the field. Only a separate condition permits a write."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details
from conversations47 import Archive


NAMES = ['校样.md', '排印单.txt', '装帧单.md']
ORIGINALS = '原件：' + '、'.join(f'「{name}」' for name in NAMES) + '。'
QUESTION = '核对这组文件里的「印次号」是否一致？'
FIELD = '请核对上述文档中的「印次号」的值。'
GATE = '三份原值完全一致才'
OUTPUT = '新建「新文件.txt」。原值只写一次。'
MSG = dict(action='ask', mode='smart', thread47='', request61=28, preview=False)


class QuestionWorkflow(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.docs = base / 'Docs'
        self.docs.mkdir()
        self.target = self.docs / '新文件.txt'
        for name in NAMES:
            (self.docs / name).write_bytes('馆藏：东架\n印次号：00083\n'.encode())
        (self.docs / '另册.txt').write_bytes('印次号：921\n'.encode())
        for name in ('qwen.api', 'qwen.call', 'model_api.request', 'socket.create_connection'):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)
        self.ctrl = Controller(self.docs, base / 'State', test=True)
        self.addCleanup(self.ctrl.close)
        self.write = self.enterContext(patch.object(self.ctrl.w, 'write', wraps=self.ctrl.w.write))
        self.archive = Archive(self.docs, base / 'State')
        self.addCleanup(self.archive.close)

    def pending(self, field):
        goal = ORIGINALS + field + GATE + OUTPUT
        ids = []
        self.archive.ask(self.ctrl, dict(MSG, text=goal), ids.append, None, lambda _: None)
        job, = ids
        plan = self.ctrl.w.job(job)
        self.assertCountEqual(plan['sources'], NAMES)
        self.assertEqual([s['path'] for s in plan['steps'] if s['op'] == 'create'], [self.target.name])
        view = details(self.ctrl.w, job)
        self.assertEqual((view['goal'], view['review']), (goal, 'pending'))
        self.assertEqual(view['agreement18'], dict(field='印次号', count=3, defaultBody=False, verified=False))
        self.assertFalse(self.ctrl.w.milestones(job))
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())
        return dict(action='approve', id=job, ticket=view['ticket'])

    def test_question_and_explicit_condition_deliver_once_with_three_citations(self):
        before = {p: p.read_bytes() for p in self.docs.iterdir()}
        approval = self.pending(QUESTION)
        self.ctrl.perform(approval, lambda _: None)
        with self.assertRaises(ValueError):
            self.ctrl.perform(approval, lambda _: None)
        self.write.assert_called_once()
        result = details(self.ctrl.w, approval['id'])
        self.assertTrue(result['agreement18']['verified'])
        self.assertCountEqual([(s['path'], s['excerpt']) for s in result['sources']],
                              [(name, '印次号：00083') for name in NAMES])
        self.assertEqual({p: p.read_bytes() for p in self.docs.iterdir()}, {**before, self.target: b'00083'})

    def test_one_missing_zero_stops_delivery(self):
        (self.docs / NAMES[1]).write_bytes('馆藏：东架\n印次号：0083\n'.encode())
        approval = self.pending(FIELD)
        self.ctrl.perform(approval, lambda _: None)
        result = details(self.ctrl.w, approval['id'])
        self.assertEqual(result['state'], 'paused')
        self.assertFalse(result['agreement18']['verified'])
        for text in ('印次号', '不一致', NAMES[1]):
            self.assertIn(text, result['error'])
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_neither_question_nor_value_request_authorizes_unconditional_creation(self):
        for field in (QUESTION, FIELD):
            msg = dict(MSG, text=ORIGINALS + field + OUTPUT)
            with self.subTest(field=field), patch.object(Path, 'iterdir', side_effect=AssertionError('listing')), \
                    patch.object(Path, 'open', side_effect=AssertionError('access')):
                with self.assertRaises(ValueError):
                    self.archive.ask(self.ctrl, msg, self.fail, None, self.fail)
                self.assertFalse(self.ctrl.w.db.execute('SELECT 1 FROM workflows').fetchone())
                self.assertFalse(self.target.exists())

    def test_changed_original_invalidates_approval_even_if_field_still_matches(self):
        approval = self.pending(QUESTION)
        (self.docs / NAMES[2]).write_bytes('馆藏：西架\n印次号：00083\n'.encode())
        with self.assertRaisesRegex(ValueError, '源文件已改变'):
            self.ctrl.perform(approval, lambda _: None)
        self.write.assert_not_called()
        self.assertFalse(self.ctrl.w.milestones(approval['id']))
        self.assertFalse(self.target.exists())
