"""Real archive, approvals and verified readback after exactly one explicit source reuse."""
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import pending69
import qwen
import verify72


class ReusedComparisonReport(TestCase):
    names = ('West Pier.md', 'Middle.txt', 'East.txt')
    save = '把刚才的核对结果保存为“Filed.txt”。'
    save_en = 'Save the last comparison as "Filed.txt".'
    rename = '新文件名是“Review 02.md”。'
    rename_en = 'New filename: "Review 02.md".'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.state, self.root = base / 'State', base / 'Workspace'
        self.root.mkdir()
        self.raw = {}
        self.put('Outside.txt', '站号：905\n车次：unused\nBadge: unrelated')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for key in ('qwen.api', 'holo.vision.request', 'reason41.infer', 'autonomy.plan',
                    'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            guard = self.enterContext(patch(key, side_effect=AssertionError(key)))
            self.addCleanup(guard.assert_not_called)
        self.sid = ''
        self.session = self.enterContext(ExitStack())
        self.restart()

    def restart(self):
        self.session.close()
        self.c = self.session.enter_context(closing(Controller(self.root, self.state, test=True)))
        self.w = self.c.w
        self.a = self.session.enter_context(closing(Archive(self.root, self.state)))
        self.panels = LinkedPanels(self.root, None)

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root / name).write_bytes(self.raw[name])

    def files(self, saved=False):
        expected = self.raw.copy()
        if saved:
            expected[self.target.name] = self.body.encode('utf8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}, expected)

    def turns(self):
        return [dict(row) for row in self.a.db.execute(
            'SELECT * FROM turns WHERE chat=? ORDER BY seq', (self.sid,))]

    def jobs(self):
        return [r[0] for r in self.w.db.execute('SELECT id FROM workflows ORDER BY id')]

    def reviews(self):
        return [tuple(r) for r in self.w.db.execute(
            'SELECT job, ticket, decision FROM center_reviews ORDER BY job')]

    def send(self, text, **opts):
        self.ids, self.pages = [], []
        msg = dict(action='ask', mode='smart', thread47=self.sid, text=text, preview=True)
        self.a.ask(self.c, dict(msg, **opts), self.ids.append, self.panels, self.pages.append)

    def compare(self, question, names, expected, lines, **opts):
        self.send(question, attachments=list(names), **opts)
        job, = self.ids
        self.sid = self.pages[-1]['id']
        row = self.turns()[-1]
        self.assertEqual((row['job'], row['ask'], json.loads(row['files'])), (job, question, list(names)))
        scope = approvals.scope(self.w.job(job))
        self.assertEqual(scope['input'], sorted(['read', name] for name in names))
        self.assertEqual(scope['outputs'], [])
        self.assertEqual(set(scope['sources']), set(names))
        self.c.perform(dict(action='resume', id=job), self.assertIsNotNone)
        done = details(self.w, job)
        self.assertEqual(done['state'], 'done', done['error'])
        self.assertEqual(done['answer'], expected)
        marks = self.w.milestones(job)
        proof = [dict(source=n, lines=v) for n, v in zip(names, lines, strict=True)]
        self.assertEqual(marks[len(names)+1]['result']['proof56'], proof)
        self.assertEqual(marks[len(names)+2]['result']['answer'], expected)
        self.assertEqual(self.reviews(), [])
        self.files()
        return job

    def start(self, english=False):
        self.english = english
        self.target = self.root / 'Filed.txt'
        self.request = self.save_en if english else self.save
        gate, badge, room = ('Gate', 'Badge', 'Room ID') if english else ('站号', '车次', '区号')
        self.put(self.names[0], f'{badge}: Az\r\n\r\n{gate}: 007\r\n{room}: H-5\r\n')
        self.put(self.names[1], f'{gate}: 007\n{badge}: B0\n{room}: H-4')
        self.put(self.names[2], f'{room}: H-5\n{gate}: 007\n\n{badge}: az')
        self.initial = 'Does Gate match in all three files?' if english else '这三份附件的站号是否一致？'
        self.old_body = ('Match' if english else '一致') + '\nWest Pier.md｜007\nMiddle.txt｜007\nEast.txt｜007'
        self.first = self.compare(self.initial, self.names, self.old_body, [[3], [1], [2]])
        self.initial_marks = self.w.milestones(self.first)
        self.offer = self.a.view(self.w, self.sid)['reuse59']
        self.assertEqual(self.offer['names'], list(self.names))

    def reuse(self, subset=True, multi=False):
        selected = [0, 2] if subset else [0, 1, 2]
        self.keep = [self.names[i] for i in selected]
        if multi:
            question = ('Compare Badge and Room ID field by field in both files.' if self.english
                        else '逐项核对这两份附件的车次和区号是否一致？')
            self.body = ('Badge: Mismatch｜Room ID: Match' if self.english else '车次：不一致｜区号：一致')
            self.body += '\nWest Pier.md｜Az｜H-5\nEast.txt｜az｜H-5'
            lines = [[1, 4], [4, 1]]
        else:
            question = 'Does Badge match across the files?' if self.english else '这些附件的车次是否一致？'
            rows = ['West Pier.md｜Az', 'Middle.txt｜B0', 'East.txt｜az']
            self.body = ('Mismatch' if self.english else '不一致') + ''.join('\n' + rows[i] for i in selected)
            lines = [[[1], [2], [4]][i] for i in selected]
        self.latest = self.compare(question, self.keep, self.body, lines, reuse59=self.offer['token'])
        self.latest_marks = self.w.milestones(self.latest)
        self.assertEqual(details(self.w, self.latest)['validation55']['reuse59']['job'], self.first)
        self.assertEqual(self.a.view(self.w, self.sid)['reuse59']['names'], self.keep)
        first = self.w.job(self.first)
        self.assertEqual(self.w.job(self.latest)['sources'], {n: first['sources'][n] for n in self.keep})
        self.assertNotEqual(self.body, self.old_body)
        self.read_turns = self.turns()

    def collide(self):
        self.put('Filed.txt', 'Occupied. Keep intact.')
        with self.assertRaises(pending69.NeedName):
            self.send(self.request)
        self.assertEqual(self.ids, [])
        self.assertTrue(self.pages[-1]['retry75'])
        self.assertEqual(self.reviews(), [])
        self.assertEqual(self.turns()[:-1], self.read_turns)
        self.assertIsNone(self.turns()[-1]['job'])
        self.assertEqual(self.turns()[-1]['ask'], self.request)
        self.target = self.root / 'Review 02.md'
        self.files()

    def plan(self, rename=False, **opts):
        instruction = (self.rename_en if self.english else self.rename) if rename else self.request
        before = self.turns()
        self.send(instruction, preview=False, **opts)
        self.report, = self.ids
        report = self.w.job(self.report)
        last = self.turns()[-1]
        self.assertEqual(self.turns()[:-1], before)
        self.assertEqual((last['job'], last['ask'], json.loads(last['files'])), (self.report, instruction, self.keep))
        self.assertEqual(report['sources'], self.w.job(self.latest)['sources'])
        self.assertEqual(approvals.scope(report)['outputs'], [self.target.name])
        self.assertEqual(approvals.scope(report)['input'], sorted(['read', n] for n in self.keep))
        item = details(self.w, self.report)
        self.assertEqual((item['state'], item['review']), ('planned', 'pending'))
        info = item['validation55']['lookup58']['report66']
        self.assertEqual((info['fromJob67'], info['target'], info['state']), (self.latest, self.target.name, 'approval'))
        self.ticket = item['ticket']
        self.assertEqual(self.ticket, approvals.ticket(report))
        self.assertEqual(self.reviews(), [(self.report, self.ticket, 'pending')])
        self.assertFalse(self.w.milestones(self.report))
        self.files()

    def decide(self, action='approve', hold=False):
        self.c.perform(dict(action=action, id=self.report, ticket=self.ticket, hold=hold), self.assertIsNotNone)

    def verify(self, serial=1):
        request = dict(action='verify72', thread47=self.sid, id=self.report, serial=serial)
        return verify72.result(self.w, self.a, request, selected=self.report, chat=self.sid, available=True)['status']

    def deliver(self):
        self.assertEqual(self.verify(), 'unavailable')
        self.decide()
        self.assertEqual(self.reviews(), [(self.report, self.ticket, 'approved')])
        self.assertEqual(self.w.job(self.report)['status'], 'done')
        self.files(saved=True)
        self.assertEqual(self.w.milestones(self.first), self.initial_marks)
        self.assertEqual(self.w.milestones(self.latest), self.latest_marks)
        marks = self.w.milestones(self.report)
        reason = len(self.keep) + 1
        self.assertEqual(marks[reason]['result']['proof56'], self.latest_marks[reason]['result']['proof56'])
        self.assertEqual(marks[reason]['result']['content'], self.body)
        self.assertEqual(marks[reason+1]['result'], dict(text=self.body))
        self.assertEqual(marks[reason+1]['hash'], sha256(self.body.encode('utf8')).hexdigest())
        view = self.a.view(self.w, self.sid)
        self.assertEqual(view['jobs'], [self.first, self.latest, self.report])
        self.assertEqual([v['path'] for v in view['files'] if v['kind'] == 'output'], [self.target.name])
        self.assertEqual([v['path'] for v in view['sources']], list(self.names) + self.keep * 2)
        self.assertEqual(self.verify(2), 'match')

    def blocked(self, text=None, **opts):
        before = self.jobs(), self.reviews()
        with self.assertRaises(ValueError):
            self.send(text or self.request, **opts)
        self.assertEqual(self.ids, [])
        self.assertEqual((self.jobs(), self.reviews()), before)
        self.files()

    def deny_approval(self):
        with self.assertRaises(ValueError):
            self.decide()
        self.assertFalse(self.w.milestones(self.report))
        self.assertNotEqual(self.reviews()[0][2], 'approved')
        self.files()

    def omit(self, job):
        with self.a.db:
            row = self.a.db.execute('INSERT INTO omit48(seq) SELECT seq FROM turns WHERE job=?', (job,))
            self.assertEqual(row.rowcount, 1)

    def tamper(self, job, seq, change):
        data = self.w.milestones(job)[seq]['result']
        change(data)
        with self.w.db:
            updated = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=?',
                                        (json.dumps(data), job, seq))
            self.assertEqual(updated.rowcount, 1)

    def test_keep_all_after_reopening_both_read_turns(self):
        self.start()
        self.restart()
        self.offer = self.a.view(self.w, self.sid)['reuse59']
        self.reuse(subset=False)
        self.restart()
        self.plan(origin47=self.latest)
        self.deliver()

    def test_english_reuse_all_then_new_name_and_restart(self):
        self.start(english=True)
        self.reuse(subset=False)
        self.collide()
        self.plan(rename=True)
        self.restart()
        self.assertEqual(details(self.w, self.report)['ticket'], self.ticket)
        self.deliver()

    def test_subset_reordered_fields_retain_physical_lines(self):
        self.start(english=True)
        self.reuse(multi=True)
        self.plan()
        self.deliver()

    def test_missing_removed_file_is_never_reopened_even_on_retry(self):
        self.start()
        removed = self.root / self.names[1]
        removed.rename(self.root.parent / 'Parked.txt')
        self.raw.pop(removed.name)
        original, attempts = Path.open, []

        def watch(path, *args, **kwargs):
            if path == removed:
                attempts.append(path)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', watch):
            self.reuse(multi=True)
            self.collide()
            self.plan(rename=True)
            self.restart()
            self.deliver()
            self.restart()
            self.assertEqual(self.verify(3), 'match')
        self.assertEqual(attempts, [])

    def test_subset_english_later_dialogue_does_not_rebind_receipt(self):
        self.start(english=True)
        self.reuse()
        self.plan()
        self.deliver()
        original = self.w.milestones(self.report)
        self.a.append(self.sid, 'Another question', reply='Another reply')
        self.restart()
        self.assertEqual(self.verify(3), 'match')
        self.target.write_bytes(self.old_body.encode('utf8'))
        self.assertEqual(self.verify(4), 'changed')
        self.assertEqual(self.w.milestones(self.report), original)

    def test_explicit_reuse_does_not_authorize_same_turn_writing(self):
        self.start()
        self.blocked('这些附件的车次是否一致？将结果保存为“Filed.txt”。',
                     reuse59=self.offer['token'], attachments=list(self.names), preview=False)
        self.assertEqual(len(self.turns()), 1)

    def test_no_reordering_replacement_or_duplicate(self):
        self.start(english=True)
        for names in ([self.names[2], self.names[0]], [self.names[0], 'Outside.txt'], [self.names[0]] * 2):
            with self.subTest(names=names):
                self.blocked('Does Badge match in both files?', attachments=names, reuse59=self.offer['token'])
        self.assertEqual(len(self.turns()), 1)

    def test_save_cannot_override_latest_scope_or_choose_the_first_job(self):
        self.start()
        self.reuse()
        self.blocked(origin47=self.first)
        self.blocked(attachments=list(self.names))
        self.blocked(reuse59=self.offer['token'], attachments=self.keep)
        self.assertEqual(self.turns(), self.read_turns)

    def test_first_read_missing_cached_answer(self):
        self.start()
        self.reuse()
        with self.w.db:
            deleted = self.w.db.execute('DELETE FROM milestones WHERE job=? AND seq=5', (self.first,))
            self.assertEqual(deleted.rowcount, 1)
        self.blocked()

    def test_earlier_citation_of_removed_source_edited_in_history(self):
        self.start()
        self.reuse()
        self.tamper(self.first, 4, lambda r: r['proof56'][1].update(lines=[2]))
        self.blocked()

    def test_latest_answer_replaced_by_valid_first_answer(self):
        self.start()
        self.reuse(subset=False)
        self.tamper(self.latest, 5, lambda r: r.update(answer=self.old_body))
        self.blocked()

    def test_first_turn_files_reordered_before_save(self):
        self.start()
        self.reuse()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET files=? WHERE job=?', (json.dumps(self.names[::-1]), self.first))
        self.blocked()

    def test_aliased_first_turn_in_another_chat(self):
        self.start()
        self.reuse()
        other = self.a.append('', self.initial, job=self.first, files=self.names)
        self.assertNotEqual(other, self.sid)
        self.blocked()

    def test_first_turn_moved_to_another_chat_after_preview(self):
        self.start()
        self.reuse()
        self.plan()
        other = self.a.append('', 'Independent chat', reply='Test only')
        with self.a.db:
            self.a.db.execute('UPDATE turns SET chat=? WHERE job=?', (other, self.first))
        self.deny_approval()

    def test_more_conversation_cannot_fall_back_to_older_read(self):
        self.start()
        self.reuse()
        self.a.append(self.sid, '另一个问题', reply='无关答复')
        self.blocked()

    def test_omitted_first_read_before_save(self):
        self.start()
        self.reuse()
        self.omit(self.first)
        self.blocked()

    def test_omitted_latest_read_during_name_prompt(self):
        self.start()
        self.reuse()
        self.collide()
        self.omit(self.latest)
        self.blocked(self.rename)

    def test_omitted_first_read_disables_pending_approval(self):
        self.start()
        self.reuse()
        self.plan()
        self.omit(self.first)
        self.deny_approval()

    def test_changed_kept_original_before_save(self):
        self.start()
        self.reuse()
        self.put(self.names[-1], '区号: H-5\n站号: 007\n\n车次: Az')
        self.blocked()

    def test_changed_first_answer_during_name_prompt(self):
        self.start()
        self.reuse()
        self.collide()
        self.tamper(self.first, 5, lambda r: r.update(answer=self.old_body.replace('007', '008')))
        self.blocked(self.rename)

    def test_occupied_alternative_never_overwrites_either_file(self):
        self.start()
        self.reuse()
        self.collide()
        self.put(self.target.name, 'Second existing file')
        self.blocked(self.rename)

    def test_alternative_occupied_between_review_and_approval(self):
        self.start()
        self.reuse()
        self.collide()
        self.plan(rename=True)
        self.put(self.target.name, 'Arrived late')
        self.deny_approval()

    def test_changed_latest_citations_between_review_and_approval(self):
        self.start()
        self.reuse(multi=True)
        self.plan()
        self.tamper(self.latest, 3, lambda r: r['proof56'][0]['lines'].reverse())
        self.deny_approval()

    def test_changed_kept_bytes_even_if_values_still_match(self):
        self.start()
        self.reuse()
        self.plan()
        self.put(self.names[0], '车次: Az\n\n站号: 007\n区号: H-5\n')
        self.deny_approval()

    def test_tampered_first_proof_after_approval_before_resume(self):
        self.start()
        self.reuse()
        self.plan()
        self.decide(hold=True)
        self.assertEqual(self.reviews(), [(self.report, self.ticket, 'approved')])
        self.files()
        self.tamper(self.first, 4, lambda r: r['proof56'][0].update(lines=[1]))
        self.restart()
        self.c.perform(dict(action='resume', id=self.report), self.assertIsNotNone)
        self.assertIn(self.w.job(self.report)['status'], ('paused', 'failed'))
        self.assertEqual(self.verify(2), 'unavailable')
        self.files()

    def test_rejected_report_cannot_be_revived_after_restart(self):
        self.start(english=True)
        self.reuse()
        self.plan()
        self.decide('reject')
        self.restart()
        self.assertEqual(self.reviews(), [(self.report, self.ticket, 'rejected')])
        self.assertEqual(self.w.job(self.report)['status'], 'cancelled')
        self.deny_approval()
        self.assertEqual(self.verify(), 'unavailable')

    def test_earlier_evidence_tampered_after_success_invalidates_receipt(self):
        self.start()
        self.reuse()
        self.plan()
        self.deliver()
        self.tamper(self.first, 5, lambda r: r.update(answer=self.old_body.replace('007', '009')))
        self.assertEqual(self.verify(3), 'unavailable')
        self.files(saved=True)
