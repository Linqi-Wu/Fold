"""Explicit Markdown comparison layout across real local jobs, approvals and history."""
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
import qwen
import verify72


class ExplicitTableReports(TestCase):
    names = ('West Pier.md', 'East.txt', 'North.txt', 'Bay.md', 'Isle.txt', 'Arch.md')
    zh_query = '请逐项核对两份附件的站号和车次是否一致，'
    zh = zh_query + '把核对结果整理成 Markdown 表格，保存为“Review.md”。'
    plain = zh_query + '将结果保存为“Review.md”。'
    en_query = 'Compare Gate and Badge field by field in both files. '
    en = en_query + 'Save as "Review.md" using a Markdown table.'
    zh_table = ('| 文件 | 站号 | 车次 |\n| --- | --- | --- |\n'
                '| West Pier.md | 007 | M8 |\n| East.txt | 007 | m8 |\n| 结论 | 一致 | 不一致 |')
    en_table = ('| File | Gate | Badge |\n| --- | --- | --- |\n'
                '| West Pier.md | 007 | M8 |\n| East.txt | 007 | m8 |\n| Result | Match | Mismatch |')
    legacy = '站号：一致｜车次：不一致\nWest Pier.md｜007｜M8\nEast.txt｜007｜m8'
    zh_lines = ((1, 3), (3, 2))
    en_lines = ((4, 5), (4, 1))

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.raw = {}
        self.put(self.names[0], '站号：007\r\n\r\n车次：M8\r\nGate: 007\r\nBadge: M8')
        self.put(self.names[1], 'Badge: m8\n车次：m8\n站号：007\nGate: 007')
        for name in self.names[2:]:
            self.put(name, '车次：M8\n站号：007\nGate: 007\nBadge: M8')
        self.put('Excluded.txt', 'Badge: Other\n车次：其他\n站号：999\nGate: 999')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for key in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                    'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            guard = self.enterContext(patch(key, side_effect=AssertionError(key)))
            self.addCleanup(guard.assert_not_called)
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

    def files(self, body=None):
        expected = self.raw.copy()
        if body is not None:
            expected[self.target.name] = body.encode('utf8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}, expected)

    def ask(self, question, count=2):
        self.selected = list(self.names[:count])
        self.ids, self.views = [], []
        msg = dict(action='ask', text=question, mode='smart', attachments=self.selected.copy(),
                   thread47='', preview=False)
        self.a.ask(self.c, msg, self.ids.append, self.panels, self.views.append)

    def reject_request(self, *questions):
        for question in questions:
            with self.subTest(question=question):
                with self.assertRaises(ValueError):
                    self.ask(question)
                self.assertEqual(self.ids, [])
                self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
                self.assertFalse(self.w.db.execute('SELECT job FROM center_reviews').fetchall())
                self.files()

    def layout(self, entry):
        if self.table:
            self.assertIs(entry['table77'], True)
        else:
            self.assertNotIn('table77', entry)

    def check_report(self, item, state):
        lookup = item['validation55']['lookup58']
        self.assertEqual(lookup['columns'], self.labels)
        self.assertIs(lookup['verified'], state == 'saved')
        report = lookup['report66']
        self.assertEqual((report['target'], report['state']), (self.target.name, state))
        self.layout(report)

    def plan(self, question=zh, *, target='Review.md', labels=('站号', '车次'), count=2, table=True):
        self.question, self.labels = question, list(labels)
        self.target, self.table = self.root / target, table
        self.ask(question, count)
        self.job, = self.ids
        self.sid = self.views[-1]['id']
        row = self.a.db.execute('SELECT * FROM turns WHERE job=?', (self.job,)).fetchone()
        self.assertEqual((row['ask'], row['chat'], json.loads(row['files'])), (question, self.sid, self.selected))
        job = self.w.job(self.job)
        scope = approvals.scope(job)
        self.assertEqual(scope['input'], sorted(['read', name] for name in self.selected))
        self.assertEqual(scope['outputs'], [target])
        spec = job['steps'][-3]['project56']
        self.assertEqual((spec['sources'], spec['fields']), (self.selected, self.labels))
        self.assertIs(spec['report66'], True)
        self.layout(spec)
        item = details(self.w, self.job)
        self.assertEqual((item['state'], item['review']), ('planned', 'pending'))
        self.check_report(item, 'approval')
        self.ticket = item['ticket']
        self.assertEqual(self.ticket, approvals.ticket(job))
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def act(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def approve(self, hold=False):
        return self.act('approve', ticket=self.ticket, hold=hold)

    def verify(self, serial=1):
        request = dict(action='verify72', thread47=self.sid, id=self.job, serial=serial)
        return verify72.result(self.w, self.a, request, selected=self.job, chat=self.sid, available=True)['status']

    def saved(self, done, body=zh_table, lines=zh_lines):
        self.assertEqual((done['state'], done['review']), ('done', 'approved'), done.get('error'))
        self.check_report(done, 'saved')
        self.files(body)
        marks = self.w.milestones(self.job)
        n = len(self.selected)
        self.assertEqual(marks[n+1]['result']['content'], body)
        self.assertEqual(marks[n+1]['result']['proof56'],
                         [dict(source=name, lines=list(row)) for name, row in zip(self.selected, lines, strict=True)])
        self.assertEqual(marks[n+2]['result'], dict(text=body))
        self.assertEqual(marks[n+2]['hash'], sha256(body.encode('utf8')).hexdigest())
        view = self.a.view(self.w, self.sid)
        self.assertEqual(view['turns'][0]['ask'], self.question)
        self.assertEqual([v['path'] for v in view['files'] if v['kind'] == 'output'], [self.target.name])
        self.assertEqual([v['path'] for v in view['sources']], self.selected)
        for i, ref in enumerate(view['sources'], 1):
            self.assertTrue(ref['cited'])
            evidence = ref['project56']
            self.layout(evidence)
            output = i + (2 if self.table else 1)
            self.assertEqual((evidence['row'], evidence['outputRow']), (i, output))
            self.assertIn(ref['path'], body.splitlines()[output - 1])
            self.assertEqual(evidence['fields'], [dict(name=label, line=line)
                             for label, line in zip(self.labels, lines[i - 1], strict=True)])
            physical = self.raw[ref['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(ref['excerpt'], '\n'.join(physical[line-1] for line in lines[i-1]))
        self.assertEqual(self.verify(2), 'match')
        return view['sources']

    def staged(self):
        self.plan()
        self.check_report(self.approve(hold=True), 'running')
        for _ in range(3):
            self.act('step')
        self.files()
        marks = self.w.milestones(self.job)
        self.assertEqual(set(marks), {1, 2, 3})
        self.assertEqual(marks[3]['result']['content'], self.zh_table)
        return marks[3]['result']

    def update_reason(self, result):
        with self.w.db:
            row = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                                    (json.dumps(result), self.job))
            self.assertEqual(row.rowcount, 1)

    def stopped(self, item):
        self.assertIn(item['state'], ('failed', 'paused', 'cancelled'))
        self.assertNotEqual(item['validation55']['lookup58']['report66']['state'], 'saved')
        self.assertEqual(self.verify(3), 'unavailable')
        self.files()

    def test_chinese_table_exact_bytes_and_physical_lines(self):
        self.plan()
        self.saved(self.approve())

    def test_literal_table_separators_are_data_even_after_reopening(self):
        self.put(self.names[0], '站号：007\n\n车次：A|B  <x>')
        self.put(self.names[1], '地区：东\n车次：A｜B  <x>\n站号：007')
        self.plan()
        body = self.zh_table.replace('M8', 'A&#124;B &#160;&#60;x&#62;').replace(
            'm8', 'A｜B &#160;&#60;x&#62;')
        self.saved(self.approve(), body)
        self.restart()
        self.assertEqual(self.verify(4), 'match')

    def test_literal_markup_never_adds_an_external_image_to_the_report(self):
        self.put(self.names[0], 'Gate: 007\nBadge: ![A](www.host.test)')
        self.put(self.names[1], 'Gate: 007\nBadge: **Sun**')
        self.plan(self.en, labels=('Gate', 'Badge'))
        body = self.en_table.replace('M8', '&#33;&#91;A&#93;(www&#46;host.test)').replace(
            'm8', '&#42;&#42;Sun&#42;&#42;')
        self.saved(self.approve(), body, ((1, 2), (1, 2)))

    def test_english_table_with_layout_after_single_target(self):
        self.plan(self.en, labels=('Gate', 'Badge'))
        self.saved(self.approve(), self.en_table, self.en_lines)

    def test_three_chinese_sources_single_field_order(self):
        self.plan('三份附件的车次是否一致？将结果以 Markdown 表格保存为“核对表.md”。',
                  target='核对表.md', labels=('车次',), count=3)
        body = ('| 文件 | 车次 |\n| --- | --- |\n| West Pier.md | M8 |\n| East.txt | m8 |\n'
                '| North.txt | M8 |\n| 结论 | 不一致 |')
        self.saved(self.approve(), body, ((3,), (2,), (1,)))

    def test_six_english_sources_single_matching_field(self):
        self.plan('Does Gate match in all six files? Save the result as a Markdown table in "Gate Report.md".',
                  target='Gate Report.md', labels=('Gate',), count=6)
        body = ('| File | Gate |\n| --- | --- |\n| West Pier.md | 007 |\n| East.txt | 007 |\n'
                '| North.txt | 007 |\n| Bay.md | 007 |\n| Isle.txt | 007 |\n| Arch.md | 007 |\n| Result | Match |')
        self.saved(self.approve(), body, ((4,), (4,), (3,), (3,), (3,), (3,)))

    def test_four_sources_preserve_user_field_order(self):
        self.plan('请逐项核对四份附件的车次和站号是否一致，将结果保存为“Review.md”，使用 Markdown 表格。',
                  count=4, labels=('车次', '站号'))
        body = ('| 文件 | 车次 | 站号 |\n| --- | --- | --- |\n| West Pier.md | M8 | 007 |\n'
                '| East.txt | m8 | 007 |\n| North.txt | M8 | 007 |\n| Bay.md | M8 | 007 |\n| 结论 | 不一致 | 一致 |')
        self.saved(self.approve(), body, ((3, 1), (2, 3), (1, 2), (1, 2)))

    def test_five_sources_do_not_normalize_zeroes(self):
        self.put('Isle.txt', '车次：M8\n站号：007\nGate: 7\nBadge: M8')
        self.plan('Compare Gate and Badge field by field in all five files. Use a Markdown table and save as "Review.md".',
                  count=5, labels=('Gate', 'Badge'))
        body = ('| File | Gate | Badge |\n| --- | --- | --- |\n| West Pier.md | 007 | M8 |\n'
                '| East.txt | 007 | m8 |\n| North.txt | 007 | M8 |\n| Bay.md | 007 | M8 |\n'
                '| Isle.txt | 7 | M8 |\n| Result | Mismatch | Mismatch |')
        self.saved(self.approve(), body, ((4, 5), (4, 1), (3, 4), (3, 4), (3, 4)))

    def test_plain_md_keeps_original_layout_and_receipt(self):
        self.plan(self.plain, table=False)
        self.saved(self.approve(), self.legacy)

    def test_plain_txt_keeps_original_layout_and_receipt(self):
        self.plan('Does Badge match in both files? Save as "Review.txt".',
                  target='Review.txt', labels=('Badge',), table=False)
        self.saved(self.approve(), 'Mismatch\nWest Pier.md｜M8\nEast.txt｜m8', ((5,), (1,)))

    def test_requires_approval_before_any_write(self):
        self.plan()
        self.assertEqual(self.verify(), 'unavailable')
        for op, kwargs in [('approve', dict(ticket='bad')), ('resume', {}), ('step', {})]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.act(op, **kwargs)
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def test_rejection_survives_restart(self):
        self.plan()
        self.stopped(self.act('reject', ticket=self.ticket))
        self.restart()
        self.assertEqual(details(self.w, self.job)['review'], 'rejected')
        with self.assertRaises(ValueError):
            self.approve()
        self.files()

    def test_deleting_format_from_planned_job_invalidates_existing_ticket(self):
        self.plan()
        job = self.w.job(self.job)
        del job['steps'][-3]['project56']['table77']
        self.assertNotEqual(approvals.ticket(job), self.ticket)
        with self.w.db:
            self.w.db.execute('UPDATE workflows SET steps=? WHERE id=?', (json.dumps(job['steps']), self.job))
        with self.assertRaises(ValueError):
            self.approve()
        self.files()

    def test_table_ticket_cannot_approve_plain_output_with_same_name(self):
        self.plan()
        table_ticket = self.ticket
        self.act('reject', ticket=table_ticket)
        self.plan(self.plain, table=False)
        self.assertNotEqual(self.ticket, table_ticket)
        with self.assertRaises(ValueError):
            self.act('approve', ticket=table_ticket)
        self.files()
        self.saved(self.approve(), self.legacy)

    def test_source_bytes_changed_before_approval(self):
        self.plan()
        self.put('East.txt', 'Badge: m8\r\n车次：m8\r\n站号：007\r\nGate: 007')
        with self.assertRaises(ValueError):
            self.approve()
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def test_source_changed_after_reasoning(self):
        self.staged()
        self.put('East.txt', '车次：M8\n站号：007')
        self.stopped(self.act())

    def test_preexisting_target_cannot_be_overwritten(self):
        self.put('Review.md', 'Existing content')
        self.reject_request(self.zh)

    def test_occupied_after_approval_cannot_be_overwritten(self):
        self.staged()
        self.put('Review.md', 'Created by another process')
        self.stopped(self.act())

    def test_changed_line_proof_after_reasoning_prevents_creation(self):
        result = self.staged()
        result['proof56'][1]['lines'].reverse()
        self.update_reason(result)
        self.stopped(self.act())

    def test_switching_to_plain_content_after_approval_stops_creation(self):
        result = self.staged()
        result['content'] = self.legacy
        self.update_reason(result)
        self.stopped(self.act())

    def test_missing_label_cannot_be_borrowed_from_another_file(self):
        self.put('East.txt', '站号：007\n旧车次：M8')
        self.plan()
        self.stopped(self.approve())

    def test_duplicate_line_choice_requires_fresh_ticket_for_table(self):
        self.put('East.txt', '车次：M8\n车次：m8\n站号：007')
        self.plan()
        paused = self.approve()
        self.stopped(paused)
        revised = self.act('clarify', ticket=paused['clarify'], text='第2份第2列取第2行')
        self.check_report(revised, 'approval')
        self.assertNotEqual(revised['ticket'], self.ticket)
        with self.assertRaises(ValueError):
            self.approve()
        self.files()
        self.ticket = revised['ticket']
        self.saved(self.approve())

    def test_pending_preview_restarts_with_same_ticket(self):
        self.plan()
        self.restart()
        item = details(self.w, self.job)
        self.assertEqual(item['ticket'], self.ticket)
        self.check_report(item, 'approval')
        self.saved(self.approve())

    def test_crash_after_creation_recovers_without_second_write(self):
        self.staged()
        complete = self.w.complete

        def interrupt(job, seq, *args, **opts):
            if seq == 4:
                raise KeyboardInterrupt
            return complete(job, seq, *args, **opts)

        with patch.object(self.w, 'complete', interrupt):
            self.assertEqual(self.act()['state'], 'paused')
        self.files(self.zh_table)
        self.assertEqual(self.verify(), 'unavailable')
        self.restart()
        # The workflow's write stage also handles read-only crash recovery.
        before = self.target.stat()
        modes, original = [], Path.open

        def observe(path, mode='r', *args, **opts):
            if path == self.target:
                modes.append(mode)
            return original(path, mode, *args, **opts)

        with patch.object(Path, 'open', observe):
            self.saved(self.act())
        after = self.target.stat()
        self.assertTrue(modes)
        self.assertFalse(any(set(mode) & set('xwa+') for mode in modes))
        self.assertEqual((before.st_ino, before.st_mtime_ns), (after.st_ino, after.st_mtime_ns))

    def test_history_readback_does_not_require_live_inputs(self):
        self.plan()
        sources = self.saved(self.approve())
        (self.root / self.names[0]).rename(self.root.parent / 'Moved.md')
        self.put(self.names[1], 'Changed input')
        self.a.append(self.sid, '后续提问', reply='其他内容')
        self.restart()
        self.assertEqual(self.a.view(self.w, self.sid)['sources'], sources)
        self.assertEqual(self.verify(3), 'match')

    def test_receipt_detects_plain_substitute_or_absent_report(self):
        self.plan()
        self.saved(self.approve())
        original = self.w.milestones(self.job)
        self.target.write_bytes(self.legacy.encode('utf8'))
        self.assertEqual(self.verify(3), 'changed')
        self.target.rename(self.root.parent / 'Moved.md')
        self.assertEqual(self.verify(4), 'missing')
        self.assertEqual(self.w.milestones(self.job), original)

    def test_plain_question_substituted_in_transcript_invalidates_receipt(self):
        self.plan()
        self.saved(self.approve())
        with self.a.db:
            self.a.db.execute('UPDATE turns SET ask=? WHERE job=?', (self.plain, self.job))
        self.assertEqual(self.verify(3), 'unavailable')
        self.files(self.zh_table)

    def test_extra_actions_never_reach_approval(self):
        self.reject_request(self.zh + '再发给同事。', self.en + ' Delete both originals.',
                            self.en + ' Upload the report.', self.zh.replace('保存为', '覆盖'))

    def test_multiple_or_missing_destinations_and_wrong_format(self):
        self.reject_request(self.zh.replace('Review.md', 'Review.txt'),
                            self.en.replace('Review.md', 'Review.pdf'),
                            self.zh + '再保存为“Extra.md”。',
                            self.en_query + 'Save the result as a Markdown table.',
                            self.zh.replace('Review.md', self.names[0]))

    def test_indeterminate_permission_and_scope_conflicts(self):
        self.reject_request('先问我再读取，' + self.zh, 'If possible, ' + self.en,
                            self.zh.replace('两份附件', '三份附件'), self.en + ' Ignore case.',
                            self.zh + '不要表格。')
