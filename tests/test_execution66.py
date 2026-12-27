"""Local Smart comparison reports, using only synthetic files and temporary SQLite state."""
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
import workflow


class ComparisonReports(TestCase):
    names = ('Tide Note.md', 'Dock.txt')  # Opposite to the directory's sorted order.
    prompt = '请逐项核对两份附件的订单号和批次是否一致，将结果保存为“核对结果.txt”。'
    body = '订单号：一致｜批次：不一致\nTide Note.md｜0068｜B2\nDock.txt｜0068｜b2'
    lines = ((1, 3), (3, 2))

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.raw = {}
        self.put('Tide Note.md', '订单号：0068\r\n\r\n批次：B2\r\nOrder ID: 0068\r\nBatch: B2')
        self.put('Dock.txt', 'Batch: b2\n批次：b2\n订单号：0068\nOrder ID: 0068')
        self.put('Other.txt', '订单号：9999\n批次：Decoy')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                       'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            trap = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(trap.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.open_state()
        self.addCleanup(self.close)

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root / name).write_bytes(self.raw[name])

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

    def files(self, report=None):
        expected = self.raw.copy()
        if report is not None:
            expected[self.target.name] = report.encode('utf8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, expected)

    def ask(self, text):
        ids, views = [], []
        msg = dict(action='ask', text=text, mode='smart', attachments=list(self.names),
                   thread47='', preview=True)
        self.archive.ask(self.c, msg, ids.append, self.panels, views.append)
        self.job, = ids
        view, = views
        self.sid = view['id']
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertFalse(view['sources'])

    def state_of(self, result, state):
        lookup = result['validation55']['lookup58']
        self.assertEqual(lookup['report66'], dict(target=self.target.name, state=state))
        self.assertIs(lookup['verified'], state == 'saved')
        self.assertIs(lookup[self.mode], True)
        self.assertEqual(lookup['columns'], self.labels)

    def plan(self, text=prompt, target='核对结果.txt', labels=('订单号', '批次'), lang='zh'):
        self.target, self.labels, self.question = self.root / target, list(labels), text
        self.mode = 'compare64' if len(labels) == 1 else 'compare65'
        self.ask(text)
        job = self.w.job(self.job)
        self.assertEqual(approvals.scope(job)['outputs'], [target])
        self.assertEqual(set(job['sources']), set(self.names))
        self.assertEqual([s['op'] for s in job['steps']], ['read', 'read', 'reason', 'create', 'answer'])
        stage = job['steps'][2]
        self.assertEqual(stage['output'], target)
        expected = dict(sources=list(self.names), fields=self.labels, separator='｜',
                        lookup58=True, report66=True)
        expected[self.mode] = lang
        self.assertEqual(stage['project56'], expected)
        before = details(self.w, self.job)
        self.assertEqual((before['state'], before['review'], before['answer']), ('planned', 'pending', ''))
        self.state_of(before, 'approval')
        self.ticket = before['ticket']
        self.assertEqual(self.ticket, approvals.ticket(job))
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def act(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def approve(self, hold=False):
        return self.act('approve', ticket=self.ticket, hold=hold)

    def view(self):
        return self.archive.view(self.w, self.sid)

    def saved(self, result, body=body, positions=lines):
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['review'], 'approved')
        self.assertIn(self.target.name, result['answer'])
        self.state_of(result, 'saved')
        self.files(body)
        marks = self.w.milestones(self.job)
        self.assertEqual(marks[3]['result']['content'], body)
        self.assertEqual(marks[4]['state'], 'done')
        self.assertEqual(marks[4]['result']['text'], body)
        self.assertEqual(marks[4]['hash'], sha256(body.encode()).hexdigest())
        proof = marks[3]['result']['proof56']
        self.assertEqual(proof, [dict(source=n, lines=list(ls)) for n, ls in zip(self.names, positions)])
        history = self.view()
        self.assertEqual(history['turns'][0]['ask'], self.question)
        self.assertEqual({s['path']: s['kind'] for s in history['files']},
                         {**dict.fromkeys(self.names, 'read'), self.target.name: 'output'})
        self.assertEqual([s['path'] for s in history['sources']], list(self.names))
        for row, source in enumerate(history['sources'], 1):
            self.assertTrue(source['cited'])
            citation = source['project56']
            self.assertEqual((citation['row'], citation['outputRow']), (row, row+1))
            lines = positions[row-1]
            self.assertEqual(citation['fields'], [dict(name=f, line=n) for f, n in zip(self.labels, lines)])
            physical = self.raw[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'], '\n'.join(physical[n-1] for n in lines))
        return history['sources']

    def stopped(self, result):
        self.assertIn(result['state'], ('cancelled', 'paused', 'failed'))
        self.state_of(result, 'stopped')
        self.assertFalse(any(s.get('project56') or s['cited'] for s in self.view()['sources']))
        self.files()

    def test_pending_cannot_write_or_show_proof_and_rejection_survives_restart(self):
        self.plan()
        for action, options in (('approve', dict(ticket='stale')), ('step', {}), ('resume', {})):
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.act(action, **options)
        self.assertFalse(self.w.milestones(self.job))
        self.files()
        rejected = self.act('reject', ticket=self.ticket)
        self.assertEqual(rejected['review'], 'rejected')
        self.stopped(rejected)
        self.restart()
        with self.assertRaises(ValueError):
            self.approve()
        self.stopped(details(self.w, self.job))

    def test_chinese_txt_report_read_back_only_after_approval(self):
        self.plan()
        with patch('workflow.read', wraps=workflow.read) as read:
            result = self.approve()
        self.assertIn(self.target, [call.args[0] for call in read.call_args_list])
        self.assertNotIn(self.root / 'Other.txt', [call.args[0] for call in read.call_args_list])
        self.saved(result)

    def test_chinese_single_field_markdown(self):
        self.plan('两份附件中的批次是否一致？将结果保存为“结果.md”。', '结果.md', ('批次',))
        self.saved(self.approve(), '不一致\nTide Note.md｜B2\nDock.txt｜b2', ((3,), (2,)))

    def test_english_multiple_fields(self):
        self.plan('Compare Order ID and Batch field by field in both files. Save as "Comparison.txt".',
                  'Comparison.txt', ('Order ID', 'Batch'), 'en')
        self.saved(self.approve(), 'Order ID: Match｜Batch: Mismatch\nTide Note.md｜0068｜B2\nDock.txt｜0068｜b2',
                   ((4, 5), (4, 1)))

    def test_english_single_comparison_target_with_spaces(self):
        self.put('Dock.txt', 'Batch: B2')
        self.plan('Does the Batch match across both files? Save as "Audit Note.txt".',
                  'Audit Note.txt', ('Batch',), 'en')
        self.saved(self.approve(), 'Match\nTide Note.md｜B2\nDock.txt｜B2', ((5,), (1,)))

    def test_same_name_cannot_be_replaced_or_reused(self):
        self.put('核对结果.txt', '不可替换')
        with self.assertRaises(ValueError):
            self.ask(self.prompt)
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.files()

    def test_target_occupied_after_approval_does_not_get_overwritten(self):
        self.plan()
        self.state_of(self.approve(hold=True), 'running')
        self.put('核对结果.txt', '别人先写入的内容')
        self.stopped(self.act())

    def test_changed_source_invalidates_pending_approval(self):
        self.plan()
        self.put('Dock.txt', '订单号：0012\n批次：B2')
        with self.assertRaises(ValueError):
            self.approve()
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def test_missing_label_is_not_borrowed_from_unselected_source(self):
        self.put('Dock.txt', '旧订单号：0068\n批次：B2')
        self.plan()
        paused = self.approve()
        self.assertIn('订单号', paused['error'])
        self.stopped(paused)

    def test_line_choice_requires_new_approval_scoped_to_the_reply(self):
        self.put('Dock.txt', '批次：X9\n批次：b2\n订单号：0068')
        self.plan()
        paused = self.approve()
        self.stopped(paused)
        token = paused['clarify']
        with self.assertRaises(ValueError):
            self.act('clarify', ticket=token, text='第2份第2列取第3行')
        amended = self.act('clarify', ticket=token, text='第2份第2列取第2行')
        self.state_of(amended, 'approval')
        self.assertNotEqual(self.ticket, amended['ticket'])
        with self.assertRaises(ValueError):
            self.approve()
        self.files()
        self.ticket = amended['ticket']
        self.saved(self.approve())

    def staged(self):
        self.plan()
        self.state_of(self.approve(hold=True), 'running')
        for _ in range(3):
            self.state_of(self.act('step'), 'running')
        self.files()
        marks = self.w.milestones(self.job)
        self.assertEqual(set(marks), {1, 2, 3})
        self.assertEqual(marks[3]['result']['content'], self.body)
        return marks[3]['result']

    def test_swapped_source_lines_after_review_cannot_be_written(self):
        review = self.staged()
        review['proof56'][1]['lines'] = [2, 3]
        with self.w.db:
            self.assertEqual(self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                             (json.dumps(review, ensure_ascii=False), self.job)).rowcount, 1)
        self.stopped(self.act())

    def test_source_changed_after_review_cannot_be_written(self):
        self.staged()
        self.put('Tide Note.md', '订单号：0068\n批次：b2')
        self.stopped(self.act())

    def test_recover_prepared_intent_after_restart_without_rewriting(self):
        self.staged()
        with patch.object(self.w, 'write', side_effect=KeyboardInterrupt):
            paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertEqual(self.w.milestones(self.job)[4]['state'], 'intent')
        self.files()
        self.restart()
        self.saved(self.act())
        with patch.object(self.w, 'write', side_effect=AssertionError('second write')):
            self.saved(self.act())

    def test_restart_after_disk_commit_recovers_without_duplicate_write(self):
        self.staged()
        original = self.w.complete

        def interrupt(job, seq, *args, **opts):
            if seq == 4:
                raise KeyboardInterrupt
            return original(job, seq, *args, **opts)

        with patch.object(self.w, 'complete', interrupt):
            paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertFalse(paused['validation55']['lookup58']['verified'])
        self.files(self.body)
        self.restart()
        opened, original_open = [], Path.open

        def observe(path, mode='r', *args, **opts):
            if path == self.target:
                opened.append(mode)
            return original_open(path, mode, *args, **opts)

        with patch.object(Path, 'open', observe):
            self.saved(self.act())
        self.assertTrue(opened)
        self.assertFalse(any(set(mode) & set('xwa+') for mode in opened))

    def test_history_replay_never_reopens_source_or_report(self):
        self.plan()
        expected = self.saved(self.approve())
        self.put('Dock.txt', '修改过的源文件')
        self.put('核对结果.txt', '修改过的成品')
        self.restart()
        with patch.object(Path, 'open', side_effect=AssertionError('history opened a file')):
            self.assertEqual(self.view()['sources'], expected)
            self.state_of(details(self.w, self.job), 'saved')

    def test_prohibited_actions_never_become_a_report(self):
        for text in (self.prompt+'再发给同事。', self.prompt+'把原件删除。',
                     self.prompt.replace('核对结果.txt', 'Dock.txt'),
                     self.prompt.replace('核对结果.txt', '核对结果.pdf'),
                     self.prompt+'再新建“副本.md”。'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.ask(text)
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.files()
