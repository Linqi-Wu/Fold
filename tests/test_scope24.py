"""A complete named comparison still needs independent access and creation checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import project56
from center_core import Controller, details
from conversations47 import Archive


PAIR = ['北坡.txt', '南坡.md']
READ = ('分别读取「北坡.txt」和「南坡.md」的「样本编号」，'
        '只有这两份原值完全一致才新建「核验.txt」，正文只写一次原值。')
VIEW = ('请分别查看「北坡.txt」、「南坡.md」和「西坡.txt」的「样本编号」，'
        '只有这三份原值完全一致才新建「核验.txt」，正文只写一次原值。')
LAYOUT = ('来源：「北坡.txt」和「南坡.md」。核对「样本编号」。'
          '只有原值完全一致才新建「核验.txt」。正文只写原值，不用换行。')
MSG = dict(action='ask', mode='smart', thread47='', request61=24, preview=False)


class NamedComparisonScope(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base/'Docs'
        self.root.mkdir()
        self.target = self.root/'核验.txt'
        for name in PAIR + ['西坡.txt']:
            (self.root/name).write_bytes('旧样本编号：51\n样本编号：0051\n'.encode())
        (self.root/'散页.txt').write_bytes('样本编号：73\n'.encode())
        for name in ('qwen.api', 'qwen.call', 'model_api.request', 'socket.create_connection'):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)
        self.ctrl = Controller(self.root, base/'State', test=True)
        self.addCleanup(self.ctrl.close)
        self.archive = Archive(self.root, base/'State')
        self.addCleanup(self.archive.close)

    def assert_delivery(self, text, names):
        spec = dict(sources=names, fields=['样本编号'], separator='|', agreement=True)
        self.assertEqual(project56.agreement(text), dict(spec, target=self.target.name))
        before = {p:p.read_bytes() for p in self.root.iterdir()}
        allowed = {self.root/name for name in names}
        original_open = Path.open
        opened = set()

        def checked_open(path, *args, **kwargs):
            if path.parent == self.root:
                self.assertIn(path, allowed)
                opened.add(path)
            return original_open(path, *args, **kwargs)

        with patch.object(Path, 'open', checked_open):
            self.assertEqual(binding61.initial(text, dispatch=True), ('auto', None))
            jobs = []
            self.archive.ask(self.ctrl, dict(MSG, text=text), jobs.append, None, lambda _:None)
            job, = jobs
            plan = self.ctrl.w.job(job)
            self.assertEqual(plan['goal'], text)
            self.assertEqual(set(plan['sources']), set(names))
            self.assertEqual(plan['steps'][-3]['project56'], spec)
            self.assertEqual(plan['steps'][-2]['path'], self.target.name)
            view = details(self.ctrl.w, job)
            self.assertEqual(view['review'], 'pending')
            self.assertFalse(self.target.exists())
            self.assertFalse(self.ctrl.w.milestones(job))
            allowed.add(self.target)
            self.ctrl.perform(dict(action='approve', id=job, ticket=view['ticket']), lambda _:None)
            self.assertTrue(details(self.ctrl.w, job)['agreement18']['verified'])
        self.assertEqual(opened, allowed)
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()}, {**before, self.target:b'0051'})

    def test_read_each_named_source(self):
        self.assert_delivery(READ, PAIR)

    def test_view_each_of_three_named_sources(self):
        self.assert_delivery(VIEW, PAIR + ['西坡.txt'])

    def test_no_line_break_is_a_content_rule(self):
        self.assert_delivery(LAYOUT, PAIR)

    def test_access_conditions_stop_before_discovery(self):
        delayed = ('核对「样本编号」。只有这两份原值完全一致，再分别读取「北坡.txt」和「南坡.md」，'
                   '才新建「核验.txt」。正文只写一次原值。')
        for text in ('读取前先问我。'+READ, READ+'不要读取「南坡.md」。', VIEW+'还要核对上轮文件。',
                     delayed, LAYOUT+'只允许读取第一份。', READ+'只允许读取「北坡.txt」。'):
            with self.subTest(text=text), patch.object(Path, 'iterdir', side_effect=AssertionError('listing')), \
                    patch.object(Path, 'open', side_effect=AssertionError('access')):
                self.assertIsNone(project56.agreement(text))
                with self.assertRaises(ValueError):
                    self.archive.ask(self.ctrl, dict(MSG, text=text), self.fail, None, self.fail)
                self.assertFalse(self.ctrl.w.db.execute('SELECT 1 FROM workflows').fetchone())
                self.assertFalse(self.target.exists())
