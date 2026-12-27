"""Two-turn Smart file delivery in a synthetic local workspace. No live model or GUI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest import TestCase
from unittest.mock import patch

import qwen
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels


class SaveComparison(TestCase):
    names = ['West.md', 'East.txt']
    prompt = '逐项核对这两份附件里的站号和车次是否一致？'
    request = '把刚才的核对结果保存为“核对报告.txt”。'
    expected = '站号：不一致｜车次：一致\nWest.md｜6｜B2\nEast.txt｜006｜B2'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.state, self.root = base/'State', base/'Workspace'
        self.root.mkdir()
        self.target = self.root/'核对报告.txt'
        for name, body in zip(self.names+['Other.txt'], [
                '车次：B2\r\n站号：6\nGate: 6\nTrain: B2',
                '站号：006\n车次：B2\nGate: 006\nTrain: B2', '站号：123\nGate: 123']):
            (self.root/name).write_bytes(body.encode('utf-8-sig'))
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for api in ('socket.create_connection', 'qwen.api', 'holo.vision.request',
                    'reason41.infer', 'server.PrivateServer.spawn', 'autonomy.plan'):
            mock = self.enterContext(patch(api, side_effect=AssertionError(api)))
            self.addCleanup(mock.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.connect()
        self.addCleanup(self.close)
        self.sid = ''

    def connect(self):
        self.c = Controller(self.root, self.state, test=True)
        self.w = self.c.w
        self.a = Archive(self.root, self.state)

    def close(self):
        self.a.close()
        self.c.close()

    def ask(self, text, **extra):
        ids, pages = [], []
        msg = dict(action='ask', mode='smart', thread47=self.sid, preview=True, text=text)
        self.a.ask(self.c, dict(msg, **extra), ids.append, self.panels, pages.append)
        self.sid = pages[0]['id']
        return ids[0]

    def compare(self, question=prompt):
        self.first = self.ask(question, attachments=self.names)
        self.c.perform(dict(action='resume', id=self.first), self.assertIsNotNone)
        info = details(self.w, self.first)
        self.assertTrue(info['validation55']['lookup58']['verified'])
        self.first_marks = self.w.milestones(self.first)
        return info['answer']

    def plan(self, text=request, **kwargs):
        self.job = self.ask(text, **kwargs)
        preview = details(self.w, self.job)
        self.assertEqual((preview['state'], preview['review']), ('planned', 'pending'))
        self.assertEqual(preview['validation55']['lookup58']['report66']['fromJob67'], self.first)
        self.assertEqual(self.w.job(self.job)['sources'], self.w.job(self.first)['sources'])
        self.assertFalse(self.w.milestones(self.job))
        self.assertFalse(self.target.exists())
        self.ticket = preview['ticket']

    def approve(self, hold=False):
        self.c.perform(dict(action='approve', id=self.job, ticket=self.ticket, hold=hold), self.assertIsNotNone)

    def test_original_order_and_restart(self):
        self.assertEqual(self.compare(), self.expected)
        self.plan(origin47=self.first, preview=False)
        self.close()
        self.connect()
        self.approve()
        self.assertEqual(self.target.read_bytes(), self.expected.encode())
        page = self.a.view(self.w, self.sid)
        self.assertEqual([r['ask'] for r in page['turns']], [self.prompt, self.request])
        self.assertEqual([r['job'] for r in page['turns']], [self.first, self.job])
        self.assertEqual([r['path'] for r in page['sources']], self.names*2)
        self.assertEqual(self.w.milestones(self.first), self.first_marks)
        self.assertEqual(self.w.milestones(self.job)[3]['result']['proof56'],
                         self.first_marks[3]['result']['proof56'])
        before = self.target.stat().st_mtime_ns
        self.c.perform(dict(action='resume', id=self.job), self.assertIsNotNone)
        self.assertEqual(before, self.target.stat().st_mtime_ns)

    def test_language_of_followup_does_not_translate_or_summarize(self):
        original = self.compare('Does Gate match in both files?')
        self.plan('将上一次的对比结果另存为报告.md', origin47=0)
        self.approve()
        self.assertIn('Mismatch', original)
        self.assertEqual((self.root/'报告.md').read_text('utf8'), original)

    def test_cannot_take_archive_shortcut_via_direct_controller(self):
        self.compare()
        with patch('workspace40.select', side_effect=AssertionError):
            with self.assertRaises(ValueError):
                self.c.perform(dict(action='ask', mode='smart', thread47=self.sid,
                                    text=self.request), self.fail)

    def test_attachment_rollover_and_stale_origins(self):
        self.compare()
        reuse = self.a.view(self.w, self.sid)['reuse59']['token']
        for msg in (dict(origin47=self.first+1), dict(temporary47=True), dict(thread47=''),
                    dict(attachments=self.names), dict(reuse59=reuse, attachments=self.names),
                    dict(mode='auto'), dict(once48='1'), dict(fromJob67=self.first)):
            with self.subTest(msg=msg), self.assertRaises(ValueError):
                self.ask(self.request, **msg)
        self.assertEqual(self.a.view(self.w, self.sid)['jobs'], [self.first])

    def test_no_duplicate_plan_or_later_turn(self):
        self.compare()
        self.plan()
        with self.assertRaises(ValueError):
            self.ask(self.request)
        self.a.append(self.sid, '下一条', reply='OK')
        with self.assertRaises(ValueError):
            self.approve()
        self.assertFalse(self.target.exists())

    def test_pause_memory_after_planning(self):
        self.compare()
        self.plan()
        with self.a.db:
            self.a.db.execute('insert into pause48(chat) values(?)', (self.sid,))
        with self.assertRaises(ValueError):
            self.approve()

    def test_changed_recent_instruction(self):
        self.compare()
        self.plan()
        with self.a.db:
            self.a.db.execute('update turns set ask=? where job=?', ('变更', self.job))
        with self.assertRaises(ValueError):
            self.approve()

    def test_replay_disallows_answer_edit_before_planning(self):
        self.compare()
        with self.w.db:
            self.w.db.execute('update milestones set result=? where job=? and seq=4',
                              (json.dumps(dict(answer='changed')), self.first))
        with patch('workspace40.plan', side_effect=AssertionError):
            with self.assertRaises(ValueError):
                self.ask(self.request)

    def test_changed_lines_between_approval_and_execution(self):
        self.compare()
        self.plan()
        self.approve(hold=True)
        data = self.first_marks[3]['result']
        data['proof56'][0]['lines'].reverse()
        with self.w.db:
            self.w.db.execute('update milestones set result=? where job=? and seq=3',
                              (json.dumps(data), self.first))
        self.c.perform(dict(action='resume', id=self.job), self.assertIsNotNone)
        self.assertEqual(self.w.job(self.job)['status'], 'failed')
        self.assertFalse(self.target.exists())

    def test_cross_chat_aliases_rejected(self):
        self.compare()
        self.a.append('', self.prompt, job=self.first, files=self.names)
        with self.assertRaises(ValueError):
            self.ask(self.request)

    def test_noncomparison_not_eligible(self):
        self.compare('这两份附件中的站号和车次分别是什么？')
        with self.assertRaises(ValueError):
            self.ask(self.request)

    def test_approval_cannot_rebind_to_another_task(self):
        self.compare()
        self.plan()
        steps = self.w.job(self.job)['steps']
        steps[2]['fromJob67'] = self.job
        with self.w.db:
            self.w.db.execute('update workflows set steps=? where id=?', (json.dumps(steps), self.job))
        with self.assertRaises(ValueError):
            self.approve()
        self.assertFalse(self.target.exists())
