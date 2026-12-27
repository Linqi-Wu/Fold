"""Windows integration tests for a repeated, unused field in a comparison report."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import qwen
import verify72
import workflow


class ConfirmReport(TestCase):
    west, arch = 'West Lane.md', 'Arch.txt'
    zh = '请逐项核对两份附件的订单号和批次是否一致，将结果保存为“交班.txt”。'
    en = 'Does the Batch match across both files? Save as "Shift Log.md".'
    expected = '订单号：一致｜批次：不一致\nWest Lane.md｜007｜Bx\nArch.txt｜007｜bx'
    yes = '第1份确认单条记录。'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Reports', base / 'State'
        self.root.mkdir()
        self.raw = {}
        self.put(self.west, '备注：unused-A\r\n批次：Bx\r\n\r\n订单号：007\r\n备注：unused-B\r\nBatch: Bx')
        self.put(self.arch, '订单号：007\n批次：bx\nBatch: bx\n')
        self.put('Decoy.txt', '订单号：999\n批次：Z\n')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                       'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            guard = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(guard.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.open_state()
        self.addCleanup(self.close)

    def open_state(self):
        self.c = Controller(self.root, self.state, test=True)
        self.w = self.c.w
        self.archive = Archive(self.root, self.state)

    def close(self):
        self.archive.close()
        self.c.close()

    def restart(self):
        self.close()
        self.open_state()

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root / name).write_bytes(self.raw[name])

    def files(self, saved=None):
        expected = self.raw.copy()
        if saved is not None:
            expected[self.output.name] = saved.encode('utf-8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, expected)

    def act(self, action, **data):
        self.c.perform(dict(action=action, id=self.job, **data), self.assertIsNotNone)
        return details(self.w, self.job)

    def start(self, english=False):
        self.names = [self.arch, self.west] if english else [self.west, self.arch]
        self.question = self.en if english else self.zh
        self.output = self.root / ('Shift Log.md' if english else '交班.txt')
        message = dict(action='ask', mode='smart', thread47='', attachments=self.names[:],
                       text=self.question, preview=True)
        ids, views = [], []
        self.archive.ask(self.c, message, ids.append, self.panels, views.append)
        self.job, = ids
        self.sid = views[-1]['id']
        self.original = self.w.job(self.job)
        stage = self.original['steps'][-3]
        self.assertEqual(stage['project56']['sources'], self.names)
        self.assertIs(stage['project56']['report66'], True)
        self.assertEqual(stage['sources'], sorted(self.names))
        self.assertEqual(stage['output'], self.output.name)
        self.assertEqual(self.original['sources'], {n: sha256(self.raw[n]).hexdigest() for n in self.names})
        initial = details(self.w, self.job)
        self.assertEqual((initial['state'], initial['review']), ('planned', 'pending'))
        self.assertNotIn('record60', initial)
        self.assertEqual(self.w.milestones(self.job), {})
        self.files()
        self.first = initial['ticket']
        self.assertEqual(self.first, approvals.ticket(self.original))
        return self.act('approve', ticket=self.first)

    def pause(self, english=False):
        paused = self.start(english)
        self.assertEqual((paused['state'], paused['review']), ('paused', 'approved'), paused['error'])
        self.token = paused['clarify']
        self.assertTrue(self.token)
        self.assertNotEqual(self.token, self.first)
        self.issue = dict(row=self.names.index(self.west)+1, source=self.west,
                          field='Shift' if english else '备注', lines=[1, 5])
        self.assertEqual(paused['record60'], self.issue)
        self.assertIn('File 2 confirm one record' if english else '第1份确认单条记录', paused['error'])
        self.assertNotIn('unused-', paused['answer'])
        self.reads = self.w.milestones(self.job)
        self.assertEqual(set(self.reads), {1, 2})
        for i, name in enumerate(sorted(self.names), 1):
            self.assertEqual(self.reads[i]['state'], 'done')
            self.assertEqual(self.reads[i]['hash'], self.original['sources'][name])
        self.files()

    def confirm(self, reply=yes):
        amended = self.act('clarify', ticket=self.token, text=reply)
        self.assertEqual((amended['state'], amended['review']), ('planned', 'pending'))
        self.assertNotIn('record60', amended)
        self.assertEqual(amended['validation55']['lookup58']['report66'],
                         dict(state='approval', target=self.output.name))
        job = self.w.job(self.job)
        self.assertEqual(job['steps'], self.original['steps'])
        self.assertEqual(job['sources'], self.original['sources'])
        self.assertEqual(job['goal'], self.original['goal'] + '\n【用户补充】' + reply)
        self.assertEqual(self.w.milestones(self.job), self.reads)
        self.second = amended['ticket']
        self.assertEqual(self.second, approvals.ticket(job))
        self.assertNotIn(self.second, (self.first, self.token))
        self.files()

    def verify(self, serial=1):
        msg = dict(action='verify72', id=self.job, thread47=self.sid, serial=serial)
        return verify72.result(self.w, self.archive, msg, selected=self.job, chat=self.sid, available=True)['status']

    def finish(self, body=expected, positions=((4, 2), (1, 2))):
        with patch('workflow.read', wraps=workflow.read) as reader:
            result = self.act('approve', ticket=self.second)
        self.assertIn(self.output, [call.args[0] for call in reader.call_args_list])
        self.assertEqual((result['state'], result['review']), ('done', 'approved'), result['error'])
        self.assertEqual(result['validation55']['lookup58']['report66']['state'], 'saved')
        self.files(body)
        marks = self.w.milestones(self.job)
        self.assertEqual({i: marks[i] for i in (1, 2)}, self.reads)
        self.assertEqual(marks[3]['result']['content'], body)
        self.assertEqual(marks[4]['result'], {'text': body})
        self.assertEqual(marks[4]['hash'], sha256(body.encode()).hexdigest())
        history = self.archive.view(self.w, self.sid)
        self.assertEqual(history['turns'][0]['ask'], self.question)
        self.assertEqual([s['path'] for s in history['sources']], self.names)
        self.assertEqual([f['path'] for f in history['files'] if f['kind'] == 'output'], [self.output.name])
        for index, (source, ref, lines) in enumerate(zip(history['sources'], marks[3]['result']['proof56'],
                                                        positions, strict=True), 1):
            citation = source['project56']
            self.assertEqual((citation['row'], citation['outputRow']), (index, index + 1))
            self.assertEqual([f['line'] for f in citation['fields']], list(lines))
            self.assertEqual(ref['source'], self.names[index-1])
            self.assertEqual(ref['lines'], list(lines))
            record = dict(field=self.issue['field'], lines=[1, 5]) if self.issue['row'] == index else None
            self.assertEqual(ref.get('record60'), record)
            self.assertEqual(citation.get('record60'), record)
            self.assertNotIn('unused-', source['excerpt'])
        self.assertEqual(self.verify(), 'match')

    def test_chinese_two_fields_preserve_selection_and_physical_lines(self):
        self.pause()
        self.confirm()
        self.finish()

    def test_english_single_field_confirm_second_selected_file(self):
        self.put(self.west, 'Shift: unused-A\n批次：Bx\n\n订单号：007\nShift: unused-B\nBatch: Bx')
        self.pause(english=True)
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text='File 1 confirm one record')
        self.confirm('File 2 confirm one record.')
        self.finish('Mismatch\nArch.txt｜bx\nWest Lane.md｜Bx', ((3,), (6,)))

    def test_unbound_or_compound_answer_cannot_amend_the_plan(self):
        self.pause()
        for text in ('确认', '第2份确认单条记录', '第1份第1列取第1行', '第1份确认单条记录，改名为别的.txt',
                     '第1份确认单条记录并发送给经理', 'File 1 confirm one record. Also upload it.'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.act('clarify', ticket=self.token, text=text)
        self.assertEqual(self.w.job(self.job)['goal'], self.original['goal'])
        self.assertEqual(self.w.milestones(self.job), self.reads)
        self.confirm()

    def test_confirmation_is_neither_approval_nor_execution(self):
        self.pause()
        self.assertEqual(self.verify(), 'unavailable')
        self.confirm()
        for action, opts in [('approve', dict(ticket=self.first)), ('approve', dict(ticket=self.token)),
                             ('clarify', dict(ticket=self.token, text=self.yes)), ('resume', {}), ('step', {})]:
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.act(action, **opts)
        self.assertEqual(self.verify(2), 'unavailable')
        self.files()
        self.finish()
        with self.assertRaises(ValueError):
            self.act('approve', ticket=self.second)

    def test_reject_new_ticket_is_final_after_reopen(self):
        self.pause()
        self.confirm()
        denied = self.act('reject', ticket=self.second)
        self.assertEqual((denied['state'], denied['review']), ('cancelled', 'rejected'))
        self.restart()
        for ticket in (self.first, self.second):
            with self.assertRaises(ValueError):
                self.act('approve', ticket=ticket)
        self.assertEqual(self.verify(), 'unavailable')
        self.files()

    def test_reopen_before_and_after_confirmation_retains_both_checks(self):
        self.pause()
        self.restart()
        pending = details(self.w, self.job)
        self.assertEqual((pending['record60'], pending['clarify']), (self.issue, self.token))
        self.confirm()
        self.restart()
        item = details(self.w, self.job)
        self.assertEqual((item['ticket'], item['review']), (self.second, 'pending'))
        self.finish()
        self.restart()
        self.assertEqual(self.verify(2), 'match')

    def test_approval_survives_execution_clock_tick(self):
        self.pause()
        self.confirm()
        # Running and completing steps update workflows.modified. A clock tick
        # cannot change the scope of an already approved plan.
        with patch('workflow.now', return_value='2033-01-02T03:04:05'):
            self.finish()
        self.assertEqual(self.second, approvals.ticket(self.w.job(self.job)))

    def test_identical_amendment_needs_its_own_approval(self):
        self.pause()
        self.confirm()
        first_job, old_ticket = self.job, self.second
        self.pause()
        self.confirm()
        self.assertNotEqual(first_job, self.job)
        self.assertNotEqual(old_ticket, self.second)
        with self.assertRaises(ValueError):
            self.act('approve', ticket=old_ticket)
        for n in (first_job, self.job):
            self.assertEqual(details(self.w, n)['review'], 'pending')
        self.files()

    def test_same_question_in_another_chat_has_a_distinct_challenge(self):
        self.pause()
        first_id, first_sid, challenge = self.job, self.sid, self.token
        self.pause()
        self.assertNotEqual(self.job, first_id)
        self.assertNotEqual(self.sid, first_sid)
        self.assertNotEqual(self.token, challenge)
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=challenge, text=self.yes)
        self.assertEqual(details(self.w, first_id)['record60'], self.issue)
        self.confirm()
        self.files()

    def test_cancel_before_confirmation_cannot_be_resumed(self):
        self.pause()
        self.act('cancel')
        self.restart()
        self.assertNotIn('record60', details(self.w, self.job))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_missing_approval_timestamp_blocks_confirmation(self):
        self.pause()
        with self.w.db:
            self.w.db.execute('UPDATE center_reviews SET decided=NULL WHERE job=?', (self.job,))
        self.assertNotIn('record60', details(self.w, self.job))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_missing_read_milestone_after_restart_is_not_recovered_by_guess(self):
        self.pause()
        with self.w.db:
            self.w.db.execute('DELETE FROM milestones WHERE job=? AND seq=2', (self.job,))
        self.restart()
        self.assertNotIn('record60', details(self.w, self.job))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_changed_cached_text_with_original_hash_is_not_used(self):
        self.pause()
        changed = dict(text=self.reads[2]['result']['text'].replace('007', '009'))
        with self.w.db:
            self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=2', (json.dumps(changed), self.job))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_prompt_tamper_is_blocked_even_with_a_refreshed_challenge(self):
        self.pause()
        with self.w.db:
            self.w.db.execute('UPDATE workflows SET last_error=? WHERE id=?', ('待澄清。替换了原问题。', self.job))
        current = details(self.w, self.job)
        self.assertNotIn('record60', current)
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=current.get('clarify', ''), text=self.yes)
        self.files()

    def test_original_changed_before_confirmation_even_if_only_unused_value_changed(self):
        self.pause()
        self.put(self.west, self.raw[self.west].decode('utf-8-sig').replace('unused-B', 'unused-C'))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_original_changed_after_confirmation_blocks_second_approval(self):
        self.pause()
        self.confirm()
        self.put(self.arch, '订单号：008\n批次：bx\nBatch: bx\n')
        with self.assertRaises(ValueError):
            self.act('approve', ticket=self.second)
        self.files()

    def test_name_taken_before_confirmation_is_preserved(self):
        self.pause()
        self.put(self.output.name, 'already occupied')
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=self.token, text=self.yes)
        self.files()

    def test_name_taken_after_confirmation_is_preserved(self):
        self.pause()
        self.confirm()
        self.put(self.output.name, 'created elsewhere')
        with self.assertRaises(ValueError):
            self.act('approve', ticket=self.second)
        self.files()

    def test_requested_field_conflict_still_requires_line_selection(self):
        self.put(self.west, '订单号：007\n批次：XX\n批次：Bx')
        paused = self.start()
        self.assertEqual(paused['state'], 'paused')
        self.assertNotIn('record60', paused)
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=paused['clarify'], text=self.yes)
        pending = self.act('clarify', ticket=paused['clarify'], text='第1份第2列取第3行')
        self.assertEqual(pending['review'], 'pending')
        self.assertNotEqual(pending['ticket'], self.first)
        self.files()
        done = self.act('approve', ticket=pending['ticket'])
        self.assertEqual(done['state'], 'done', done['error'])
        self.files(self.expected)
        self.assertEqual(self.verify(), 'match')

    def test_post_delivery_verification_separates_source_and_output_changes(self):
        self.pause()
        self.confirm()
        self.finish()
        archived = self.w.milestones(self.job)
        (self.root / self.west).rename(self.root / 'Moved.md')
        self.assertEqual(self.verify(2), 'match')
        self.output.write_bytes(self.expected.replace('007', '008').encode())
        self.assertEqual(self.verify(3), 'changed')
        self.output.rename(self.root / 'Moved report.txt')
        self.assertEqual(self.verify(4), 'missing')
        self.assertEqual(self.w.milestones(self.job), archived)
