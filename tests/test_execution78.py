"""Choosing a filename for one explicitly scoped, as-yet unapproved comparison."""
from contextlib import ExitStack, closing
from hashlib import sha256
import json
import os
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


class MissingReportName(TestCase):
    names = ('West Pier.md', 'East.txt', 'North.md', 'Lime.txt', 'Grove.md', 'Bay.txt')
    plain = '两份附件的站号是否一致？请保存核对结果。'
    table = '请逐项核对两份附件的站号和车次是否一致，将结果保存为 Markdown 表格。'
    plain_en = 'Does Gate match in both files? Save the result.'
    table_en = 'Compare Gate and Badge field by field in both files. Save the result as a Markdown table.'
    txt = '新文件名是“核对 03.txt”。'
    md = '新文件名是“核对 03.md”。'
    md_en = 'New filename: "Review 03.md".'
    plain_body = '不一致\nWest Pier.md｜007\nEast.txt｜7'
    table_body = ('| 文件 | 站号 | 车次 |\n| --- | --- | --- |\n'
                  '| West Pier.md | 007 | M8 |\n| East.txt | 7 | M8 |\n| 结论 | 不一致 | 一致 |')
    english_table = ('| File | Gate | Badge |\n| --- | --- | --- |\n'
                     '| West Pier.md | 007 | M8 |\n| East.txt | 7 | M8 |\n| Result | Mismatch | Match |')

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.raw = {}
        self.put(self.names[0], '站号：007\r\n\r\n车次：M8\r\nGate: 007\r\nBadge: M8')
        self.put(self.names[1], 'Badge: M8\n车次：M8\n站号：7\nGate: 7')
        for name in self.names[2:]:
            self.put(name, '车次：M8\nGate: 007\n站号：007\nBadge: M8')
        self.put('Other.txt', '站号：888\nGate: 888\n车次：Other\nBadge: Other')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for key in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                    'server.PrivateServer.spawn', 'socket.create_connection', 'workflow.Agent.execute'):
            trap = self.enterContext(patch(key, side_effect=AssertionError(key)))
            self.addCleanup(trap.assert_not_called)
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

    def files(self, body=None):
        expected = self.raw.copy()
        if body is not None:
            expected[self.target] = body.encode('utf8')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}, expected)

    def turns(self):
        return [dict(t) for t in self.a.db.execute('SELECT * FROM turns WHERE chat=? ORDER BY seq', (self.sid,))]

    def decisions(self):
        return [tuple(t) for t in self.w.db.execute('SELECT job, ticket, decision FROM center_reviews ORDER BY job')]

    def send(self, text, **opts):
        msg = dict(action='ask', mode='smart', thread47=self.sid, text=text, preview=True)
        self.ids, self.pages = [], []
        self.a.ask(self.c, dict(msg, **opts), self.ids.append, self.panels, self.pages.append)

    def no_plan(self):
        self.assertEqual(self.ids, [])
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertEqual(self.decisions(), [])
        self.files()

    def begin(self, question=plain, *, table=False, count=2):
        self.selected = list(self.names[:count])
        self.question, self.is_table = question, table
        self.hashes = {n: sha256(self.raw[n]).hexdigest() for n in self.selected}
        scans, opened = [], []
        original = Path.open

        def observe(fn):
            def scan(path='.', *args, **opts):
                if isinstance(path, (str, os.PathLike)) and Path(path).absolute() == self.root:
                    scans.append(fn.__name__)
                return fn(path, *args, **opts)
            return scan

        def watch(path, mode='r', *args, **opts):
            if path.parent == self.root:
                opened.append((path.name, mode))
            return original(path, mode, *args, **opts)

        with patch.object(os, 'scandir', observe(os.scandir)), patch.object(os, 'listdir', observe(os.listdir)), \
                patch.object(Path, 'open', watch):
            with self.assertRaises(pending69.NeedName):
                self.send(question, attachments=self.selected.copy())
        self.assertEqual(scans, [])
        self.assertTrue(all(n in self.selected and not set(mode) & set('awx+') for n, mode in opened), opened)
        self.no_plan()
        view, = self.pages
        self.sid = view['id']
        self.assertTrue(self.sid)
        self.assertIs(view['retry71'], True)
        self.assertEqual(view['naming78'], dict(names=self.selected, table=table))
        self.assertIs(view['naming78']['table'], table)
        self.original, = self.turns()
        self.assertEqual((self.original['job'], self.original['ask'], json.loads(self.original['files'])),
                         (None, question, self.selected))
        self.assertTrue(self.original['reply'].strip())
        self.assertEqual(view['turns'][-1]['reply'], self.original['reply'])
        self.assertNotIn('007', self.original['reply'])
        self.assertNotIn('Other.txt', self.original['reply'])

    def report(self, item, state):
        report = item['validation55']['lookup58']['report66']
        self.assertIs(report['named78'], True)
        self.assertIs(report.get('table77', False), self.is_table)
        self.assertEqual((report['target'], report['state']), (self.target, state))

    def plan(self, answer=txt, target='核对 03.txt'):
        self.answer, self.target = answer, target
        self.send(answer, preview=False)
        self.job, = self.ids
        self.assertEqual(self.pages[-1]['id'], self.sid)
        prior, self.named = self.turns()
        self.assertEqual(prior, self.original)
        self.assertEqual((self.named['ask'], self.named['job'], self.named['reply']), (answer, self.job, ''))
        job = self.w.job(self.job)
        scope = approvals.scope(job)
        self.assertEqual(scope['sources'], self.hashes)
        self.assertEqual(scope['input'], sorted(['read', name] for name in self.selected))
        self.assertEqual(scope['outputs'], [target])
        d = details(self.w, self.job)
        self.assertEqual((d['state'], d['review']), ('planned', 'pending'))
        self.report(d, 'approval')
        self.ticket = d['ticket']
        self.assertEqual(self.ticket, approvals.ticket(job))
        self.assertEqual(self.decisions(), [(self.job, self.ticket, 'pending')])
        self.assertFalse(self.w.milestones(self.job))
        self.assertEqual(self.verify(), 'unavailable')
        self.files()

    def act(self, action, **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def approve(self, hold=False):
        return self.act('approve', ticket=self.ticket, hold=hold)

    def verify(self, serial=1):
        r = dict(action='verify72', thread47=self.sid, id=self.job, serial=serial)
        return verify72.result(self.w, self.a, r, selected=self.job, chat=self.sid, available=True)['status']

    def saved(self, item, body=plain_body, lines=((1,), (3,))):
        self.assertEqual((item['state'], item['review']), ('done', 'approved'), item.get('error'))
        self.report(item, 'saved')
        self.files(body)
        marks = self.w.milestones(self.job)
        n = len(self.selected)
        self.assertEqual(marks[n+1]['result']['content'], body)
        self.assertEqual(marks[n+1]['result']['proof56'],
                         [dict(source=k, lines=list(v)) for k, v in zip(self.selected, lines, strict=True)])
        self.assertEqual(marks[n+2]['result'], dict(text=body))
        self.assertEqual(marks[n+2]['hash'], sha256(body.encode('utf8')).hexdigest())
        self.assertEqual(self.turns(), [self.original, self.named])
        view = self.a.view(self.w, self.sid)
        self.assertEqual([t['ask'] for t in view['turns']], [self.question, self.answer])
        self.assertEqual(view['jobs'], [self.job])
        self.assertEqual([f['path'] for f in view['files'] if f['kind'] == 'output'], [self.target])
        self.assertEqual([r['path'] for r in view['sources']], self.selected)
        for i, ref in enumerate(view['sources'], 1):
            self.assertTrue(ref['cited'])
            proof = ref['project56']
            self.assertEqual((proof['row'], proof['outputRow']), (i, i + (2 if self.is_table else 1)))
            self.assertEqual([f['line'] for f in proof['fields']], list(lines[i-1]))
        self.assertEqual(self.verify(2), 'match')

    def blocked(self, reply=txt, **options):
        with self.assertRaises(ValueError):
            self.send(reply, **options)
        self.no_plan()

    def deny_approval(self):
        with self.assertRaises(ValueError):
            self.approve()
        self.assertNotEqual(self.decisions()[0][2], 'approved')
        self.assertFalse(self.w.milestones(self.job))
        self.files()

    def omit(self, turn):
        with self.a.db:
            self.a.db.execute('INSERT INTO omit48(seq) VALUES(?)', (turn['seq'],))

    def test_plain_txt_requires_two_separate_decisions(self):
        self.begin()
        self.plan()
        with self.assertRaises(ValueError):
            self.act('resume')
        self.files()
        self.saved(self.approve())
        with self.assertRaises(ValueError):
            self.approve()
        self.files(self.plain_body)

    def test_english_single_field_md_stays_plain(self):
        self.begin(self.plain_en)
        self.plan(self.md_en, 'Review 03.md')
        self.saved(self.approve(), 'Mismatch\nWest Pier.md｜007\nEast.txt｜7', ((4,), (4,)))

    def test_chinese_multiple_fields_table_after_reopening_approval(self):
        self.begin(self.table, table=True)
        self.plan(self.md, '核对 03.md')
        self.restart()
        self.assertEqual(details(self.w, self.job)['ticket'], self.ticket)
        self.saved(self.approve(), self.table_body, ((1, 3), (3, 2)))

    def test_english_table_held_approval_resumes_after_restart(self):
        self.begin(self.table_en, table=True)
        self.plan(self.md_en, 'Review 03.md')
        held = self.approve(hold=True)
        self.report(held, 'running')
        self.files()
        self.restart()
        self.saved(self.act('resume'), self.english_table, ((4, 5), (4, 1)))

    def test_six_selected_files_keep_original_picker_order(self):
        self.begin('六份附件的站号是否一致？请保存核对结果。', count=6)
        self.plan()
        self.saved(self.approve(), self.plain_body + '\nNorth.md｜007\nLime.txt｜007\nGrove.md｜007\nBay.txt｜007',
                   ((1,), (3,), (3,), (3,), (3,), (3,)))

    def test_no_picker_cannot_reuse_files_from_earlier_chat(self):
        self.sid = self.a.append('', '上一条对话', reply='上一条答复', files=self.names[:2])
        with patch('agent.listing', side_effect=AssertionError('listed workspace')) as listing:
            with self.assertRaises(ValueError) as refused:
                self.send(self.plain)
            self.assertNotIsInstance(refused.exception, pending69.NeedName)
            self.blocked()
            listing.assert_not_called()

    def test_denial_conditional_or_unsupported_actions_never_offer_a_filename(self):
        for text in ('两份附件的站号是否一致？只回答，不要保存文件。',
                     '两份附件的站号是否一致？可以保存核对结果吗？',
                     'Does Gate match in both files? Save the result if the fields match.',
                     'Does Gate match in both files? Save the result and send it to the team.'):
            with self.subTest(text=text):
                self.sid = ''
                try:
                    self.send(text, attachments=list(self.names[:2]))
                except pending69.NeedName:
                    self.fail('unconditional saving intent was not established')
                except ValueError:
                    pass
                self.assertFalse(any(p.get('naming78') for p in self.pages))
                if self.pages:
                    self.sid = self.pages[-1]['id']
                self.assertTrue(all(not approvals.scope(self.w.job(n))['outputs'] for n in self.ids))
                prior = self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone()[0]
                with self.assertRaises(ValueError):
                    self.send(self.txt)
                self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone()[0], prior)
                self.assertFalse(self.decisions())
                self.files()

    def test_named_target_already_occupied(self):
        self.put('核对 03.txt', '不可覆盖')
        self.begin()
        self.blocked()

    def test_table_requires_md_not_txt(self):
        self.begin(self.table, table=True)
        self.blocked()

    def test_original_cannot_become_destination(self):
        self.begin()
        self.blocked('新文件名是“West Pier.md”。')

    def test_explicit_name_may_not_include_another_action(self):
        self.begin(self.plain_en)
        self.blocked(self.md_en + ' Delete the originals.')

    def test_followup_cannot_change_the_attachment_set(self):
        self.begin()
        self.blocked(attachments=[self.names[0], 'Other.txt'])

    def test_cross_chat_reply_not_authorized(self):
        other = self.a.append('', 'Separate chat', reply='No request')
        self.begin()
        self.blocked(thread47=other)

    def test_pending_prompt_expires_without_sleeping(self):
        self.begin()
        with patch('pending69.time.monotonic', return_value=time.monotonic()+301):
            self.blocked()

    def test_restart_loses_temporary_offer_but_not_original_utterance(self):
        self.begin()
        self.restart()
        self.assertEqual(self.turns(), [self.original])
        self.blocked()

    def test_cancel_consumes_the_name_request(self):
        self.begin()
        self.send('取消保存。')
        self.no_plan()
        self.assertIsNone(self.turns()[-1]['job'])
        self.blocked()

    def test_intervening_message_invalidates_the_prompt(self):
        self.begin()
        self.a.append(self.sid, 'Another question', reply='Another answer')
        self.blocked()

    def test_hidden_original_is_ineligible_for_naming(self):
        self.begin()
        self.omit(self.original)
        self.blocked()

    def test_changed_selected_bytes_before_reply_even_if_values_match(self):
        self.begin()
        self.put(self.names[0], '站号：007\n\n车次：M8\nGate: 007\nBadge: M8')
        self.blocked()

    def test_reordering_recorded_files_prevents_reply(self):
        self.begin()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET files=? WHERE seq=?',
                              (json.dumps(self.selected[::-1]), self.original['seq']))
        self.blocked()

    def test_edited_prompt_invalidates_pending_approval(self):
        self.begin()
        self.plan()
        with self.a.db:
            self.a.db.execute('UPDATE turns SET reply=? WHERE seq=?', ('另一条提示', self.original['seq']))
        self.deny_approval()

    def test_hidden_name_turn_invalidates_pending_approval(self):
        self.begin()
        self.plan()
        self.omit(self.named)
        self.deny_approval()

    def test_held_approval_does_not_survive_change_to_original_intent(self):
        self.begin(self.table, table=True)
        self.plan(self.md, '核对 03.md')
        self.approve(hold=True)
        with self.a.db:
            self.a.db.execute('UPDATE turns SET ask=? WHERE seq=?', (self.plain, self.original['seq']))
        self.restart()
        self.assertIn(self.act('resume')['state'], ('failed', 'paused'))
        self.assertEqual(self.verify(2), 'unavailable')
        self.files()

    def test_rejected_ticket_is_not_reusable(self):
        self.begin()
        self.plan()
        self.act('reject', ticket=self.ticket)
        self.restart()
        self.assertEqual(self.decisions(), [(self.job, self.ticket, 'rejected')])
        self.deny_approval()

    def test_historical_receipt_survives_later_message_and_missing_inputs(self):
        self.begin()
        self.plan()
        self.saved(self.approve())
        self.a.append(self.sid, '另一个问题', reply='无关答复')
        for name in self.selected:
            (self.root / name).rename(self.root.parent / name)
        self.restart()
        self.assertEqual(self.verify(3), 'match')
        (self.root / self.target).write_bytes(b'changed')
        self.assertEqual(self.verify(4), 'changed')

    def test_changed_archived_filename_disables_historical_receipt(self):
        self.begin()
        self.plan()
        self.saved(self.approve())
        with self.a.db:
            self.a.db.execute('UPDATE turns SET ask=? WHERE seq=?', (self.md, self.named['seq']))
        self.assertEqual(self.verify(3), 'unavailable')
        self.files(self.plain_body)
