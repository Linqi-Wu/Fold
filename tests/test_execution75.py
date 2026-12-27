"""Rename a colliding comparison report in an isolated Windows conversation."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import pending69
import qwen
import verify72
import workflow


class ComparisonNameRetry(TestCase):
    names = ('West Pier.md', 'East.txt')
    zh = '逐项核对这两份附件里的站号和车次是否一致？'
    en = 'Does Gate match in both files?'
    save = '把刚才的核对结果保存为“Filed.txt”。'
    english_save = 'Save the last comparison as "Filed.txt".'
    rename = '新文件名是“Review 02.md”。'
    english_name = 'New filename: "Review 02.md".'
    expected = '站号：不一致｜车次：一致\nWest Pier.md｜007｜Az\nEast.txt｜7｜Az'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.state, self.root = base/'State', base/'Workspace'
        self.root.mkdir()
        self.old = self.root/'Filed.txt'
        self.new = self.root/'Review 02.md'
        self.raw = {}
        self.put(self.names[0], '车次：Az\r\n\r\n站号：007\r\nGate: 007\r\n')
        self.put(self.names[1], 'Gate: 7\n站号：7\n车次：Az\n')
        self.put('Other.txt', '站号：888\n车次：Y')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                       'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            guard = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(guard.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.sid = ''
        self.connect()
        self.addCleanup(self.close)

    def connect(self):
        self.c = Controller(self.root, self.state, test=True)
        self.w = self.c.w
        self.a = Archive(self.root, self.state)

    def close(self):
        self.a.close()
        self.c.close()

    def restart(self):
        self.close()
        self.connect()

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root/name).write_bytes(self.raw[name])

    def files(self, *, saved=False):
        expected = self.raw.copy()
        if saved:
            expected[self.new.name] = self.body.encode('utf-8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}, expected)
        if self.old.name in self.raw:
            self.assertEqual((self.old.stat().st_ino, self.old.stat().st_mtime_ns), self.identity)

    def turns(self):
        return [dict(row) for row in self.a.db.execute(
            'SELECT * FROM turns WHERE chat=? ORDER BY seq', (self.sid,))]

    def jobs(self):
        return [row[0] for row in self.w.db.execute('SELECT id FROM workflows ORDER BY id')]

    def send(self, text, **extra):
        self.ids, self.updates = [], []
        msg = dict(action='ask', text=text, mode='smart', thread47=self.sid, preview=True)
        self.a.ask(self.c, dict(msg, **extra), self.ids.append, self.panels, self.updates.append)

    def compare(self, english=False):
        self.question = self.en if english else self.zh
        self.body = 'Mismatch\nWest Pier.md｜007\nEast.txt｜7' if english else self.expected
        self.send(self.question, attachments=list(self.names))
        self.sid = self.updates[-1]['id']
        self.parent, = self.ids
        self.c.perform(dict(action='resume', id=self.parent), self.assertIsNotNone)
        self.initial = self.w.job(self.parent)
        self.evidence = self.w.milestones(self.parent)
        self.assertEqual(self.initial['status'], 'done')
        self.assertEqual(self.evidence[4]['result']['answer'], self.body)
        self.prior = self.turns()[-1]

    def collide(self, english=False):
        self.put(self.old.name, 'Existing content never supplied to the new plan.')
        self.identity = self.old.stat().st_ino, self.old.stat().st_mtime_ns
        self.compare(english)
        self.request = self.english_save if english else self.save
        before = self.jobs()
        start = time.monotonic()
        with self.assertRaises(pending69.NeedName):
            self.send(self.request)
        pending = self.a.pending69
        self.assertIsInstance(pending, pending69.PendingName)
        self.assertEqual((pending.chat, pending.target, pending.ask), (self.sid, self.old.name, self.request))
        self.assertGreaterEqual(pending.until, start + 299)
        self.assertLessEqual(pending.until, time.monotonic() + 301)
        self.assertEqual(self.ids, [])
        view, = self.updates
        self.assertIs(view['retry71'], True)
        self.assertIs(view['retry75'], True)
        first, self.collision = self.turns()
        self.assertEqual(first, self.prior)
        self.assertEqual((self.collision['seq'], self.collision['job'], self.collision['ask']),
                         (pending.seq, None, self.request))
        self.assertEqual(self.collision['reply'], pending.reply)
        self.assertIn(self.old.name, pending.reply)
        self.assertNotIn('Existing content', pending.reply)
        self.assertEqual(view['turns'][-1]['reply'], pending.reply)
        self.assertEqual(self.jobs(), before)
        self.assertFalse(self.w.db.execute('SELECT job FROM center_reviews').fetchall())
        self.files()

    def plan(self, text=rename):
        self.send(text, preview=False)
        self.job, = self.ids
        self.assertIsNone(self.a.pending69)
        self.assertEqual(self.updates[-1]['id'], self.sid)
        parent, collision, last = self.turns()
        self.assertEqual((parent, collision), (self.prior, self.collision))
        self.assertEqual((last['ask'], last['job'], last['reply']), (text, self.job, ''))
        self.assertEqual(json.loads(last['files']), list(self.names))
        job = self.w.job(self.job)
        self.assertEqual(job['sources'], self.initial['sources'])
        self.assertEqual(approvals.scope(job)['outputs'], [self.new.name])
        stage = job['steps'][-3]
        self.assertEqual(stage['fromJob67'], self.parent)
        self.assertRegex(stage['receipt67'], '^[0-9a-f]{64}$')
        self.assertEqual(stage['project56'], dict(self.initial['steps'][-2]['project56'], report66=True))
        self.assertNotIn(self.old.name, job['goal'])
        item = details(self.w, self.job)
        self.assertEqual((item['state'], item['review']), ('planned', 'pending'))
        report = item['validation55']['lookup58']['report66']
        self.assertEqual((report['state'], report['target']), ('approval', self.new.name))
        self.ticket = item['ticket']
        self.assertEqual(self.ticket, approvals.ticket(job))
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def decide(self, action='approve', hold=False):
        self.c.perform(dict(action=action, id=self.job, ticket=self.ticket, hold=hold), self.assertIsNotNone)

    def verify(self, serial=1):
        request = dict(action='verify72', thread47=self.sid, id=self.job, serial=serial)
        return verify72.result(self.w, self.a, request, selected=self.job, chat=self.sid, available=True)['status']

    def deliver(self):
        with patch('workflow.read', wraps=workflow.read) as reader:
            self.decide()
        paths = [call.args[0] for call in reader.call_args_list]
        self.assertIn(self.new, paths)
        self.assertNotIn(self.old, paths)
        self.assertNotIn(self.root/'Other.txt', paths)
        self.files(saved=True)
        self.assertEqual(self.w.job(self.parent), self.initial)
        self.assertEqual(self.w.milestones(self.parent), self.evidence)
        marks = self.w.milestones(self.job)
        self.assertEqual(marks[3]['result']['proof56'], self.evidence[3]['result']['proof56'])
        self.assertEqual(marks[3]['result']['content'], self.body)
        self.assertEqual(marks[4]['hash'], sha256(self.body.encode('utf-8')).hexdigest())
        self.assertEqual(marks[4]['result'], dict(text=self.body))
        view = self.a.view(self.w, self.sid)
        self.assertEqual(view['jobs'], [self.parent, self.job])
        self.assertEqual([v['path'] for v in view['files'] if v['kind'] == 'output'], [self.new.name])
        self.assertEqual([v['path'] for v in view['sources']], list(self.names) * 2)
        self.assertEqual(self.verify(), 'match')

    def blocked_name(self, text=rename, **opts):
        before = self.jobs()
        with self.assertRaises(ValueError):
            self.send(text, **opts)
        self.assertEqual(self.ids, [])
        self.assertEqual(self.jobs(), before)
        self.files()

    def blocked_approval(self):
        with self.assertRaises(ValueError):
            self.decide()
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def test_chinese_new_name_replays_exact_value_order_and_citations(self):
        self.collide()
        self.plan()
        self.assertEqual(self.verify(), 'unavailable')
        self.deliver()
        self.assertEqual(self.evidence[3]['result']['proof56'], [
            dict(source=self.names[0], lines=[3, 1]), dict(source=self.names[1], lines=[2, 3])])

    def test_english_new_name_pending_review_survives_restart(self):
        self.collide(english=True)
        self.plan(self.english_name)
        self.restart()
        self.assertEqual(details(self.w, self.job)['ticket'], self.ticket)
        self.deliver()

    def test_full_save_request_still_works_at_name_prompt(self):
        self.collide()
        self.plan('把刚才的核对结果保存为“Review 02.md”。')
        self.deliver()

    def test_directory_is_not_a_filename_offer(self):
        self.old.mkdir()
        self.compare()
        self.blocked_name(self.save)
        self.assertIsNone(self.a.pending69)
        self.assertTrue(self.old.is_dir())
        self.assertEqual(self.turns(), [self.prior])

    def test_another_collision_preserves_both_occupied_files(self):
        self.collide()
        self.put(self.new.name, 'also occupied')
        self.blocked_name()
        self.assertFalse(self.w.db.execute('SELECT job FROM center_reviews').fetchall())

    def test_restart_invalidates_pending_name_only(self):
        self.collide()
        self.restart()
        self.assertIsNone(self.a.pending69)
        self.blocked_name()
        self.assertEqual(self.turns(), [self.prior, self.collision])

    def test_timeout_is_enforced_without_sleep(self):
        self.collide()
        with patch('pending69.time.monotonic', return_value=self.a.pending69.until + 1):
            self.blocked_name()
        self.assertIsNone(self.a.pending69)

    def test_cancel_does_not_leave_a_usable_name_prompt(self):
        self.collide()
        self.send('取消保存。')
        self.assertEqual(self.ids, [])
        self.assertIsNone(self.a.pending69)
        self.assertIsNone(self.turns()[-1]['job'])
        self.blocked_name()

    def test_wrong_chat_cannot_use_an_identical_preceding_comparison(self):
        self.compare()
        other = self.sid
        self.sid = ''
        self.collide()
        self.blocked_name(thread47=other)
        self.assertIsNone(self.a.pending69)

    def test_switching_away_and_back_cannot_resurrect_the_prompt(self):
        self.collide()
        self.a.command(self.w, self.panels, dict(cmd='fresh'))
        self.a.command(self.w, self.panels, dict(cmd='open', id=self.sid))
        self.blocked_name()

    def test_a_new_turn_before_renaming_breaks_adjacency(self):
        self.collide()
        self.a.append(self.sid, '下一条普通消息', reply='收到。')
        self.blocked_name()

    def test_changing_the_recorded_prompt_prevents_renaming(self):
        self.collide()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET reply=? WHERE seq=?', ('另一条提示', self.collision['seq']))
        self.blocked_name()

    def test_omitting_parent_comparison_prevents_new_plan(self):
        self.collide()
        with self.a.db:
            self.a.db.execute('INSERT INTO omit48(seq) VALUES(?)', (self.prior['seq'],))
        self.blocked_name()

    def test_omitting_name_collision_after_preview_prevents_approval(self):
        self.collide()
        self.plan()
        with self.a.db:
            self.a.db.execute('INSERT INTO omit48(seq) VALUES(?)', (self.collision['seq'],))
        self.blocked_approval()

    def test_tampered_collision_after_preview_is_not_equivalent(self):
        self.collide()
        self.plan()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET ask=? WHERE seq=?',
                              ('把刚才的核对结果保存为“Other.txt”。', self.collision['seq']))
        self.blocked_approval()

    def test_swapped_parent_with_identical_result_cannot_take_over(self):
        self.compare()
        other = self.parent
        self.sid = ''
        self.collide()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET job=CASE WHEN job=? THEN ? ELSE ? END WHERE job IN (?,?)',
                              (other, self.parent, other, other, self.parent))
        self.blocked_name()

    def test_tampered_original_answer_prevents_new_plan(self):
        self.collide()
        with self.w.db:
            self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=4',
                              (json.dumps(dict(answer=self.body.replace('007', '008'))), self.parent))
        self.blocked_name()

    def test_changed_line_proof_after_preview_prevents_approval(self):
        self.collide()
        self.plan()
        changed = self.w.milestones(self.parent)[3]['result']
        changed['proof56'][0]['lines'].reverse()
        with self.w.db:
            self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                              (json.dumps(changed), self.parent))
        self.blocked_approval()

    def test_original_changed_before_new_name(self):
        self.collide()
        self.put(self.names[1], 'Gate: 7\n站号：8\n车次：Az\n')
        self.blocked_name()

    def test_original_changed_while_awaiting_approval(self):
        self.collide()
        self.plan()
        self.put(self.names[1], 'Gate: 7\n站号：8\n车次：Az\n')
        self.blocked_approval()

    def test_target_taken_before_approval_is_never_overwritten(self):
        self.collide()
        self.plan()
        self.put(self.new.name, 'created independently')
        self.blocked_approval()

    def test_unauthorized_path_reply_and_injected_context_are_rejected(self):
        self.collide()
        self.blocked_name('新文件名是“../Escaped.md”。')
        self.assertFalse((self.root.parent/'Escaped.md').exists())
        self.sid = ''
        self.collide()
        self.blocked_name(attachments=[self.names[1]])

    def test_rejected_plan_cannot_resume_or_reuse_name_request(self):
        self.collide()
        self.plan()
        self.decide('reject')
        self.restart()
        self.assertEqual(self.w.job(self.job)['status'], 'cancelled')
        self.blocked_approval()
        self.blocked_name()

    def test_later_unrelated_turn_blocks_unexecuted_write(self):
        self.collide()
        self.plan()
        self.a.append(self.sid, '插入的消息', reply='占位')
        self.blocked_approval()

    def test_later_message_does_not_replace_the_completed_receipt(self):
        self.collide()
        self.plan()
        self.deliver()
        saved = self.w.milestones(self.job)
        self.a.append(self.sid, '接下来做件别的事', reply='待处理。')
        self.restart()
        self.assertEqual(self.verify(2), 'match')
        self.new.write_bytes(self.body.replace('007', '008').encode('utf8'))
        self.assertEqual(self.verify(3), 'changed')
        self.assertEqual(self.w.milestones(self.job), saved)

    def test_post_delivery_prompt_edit_invalidates_recheck(self):
        self.collide()
        self.plan()
        self.deliver()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET reply=? WHERE seq=?', ('altered', self.collision['seq']))
        self.assertEqual(self.verify(2), 'unavailable')
        self.files(saved=True)
