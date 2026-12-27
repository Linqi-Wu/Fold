"""Exercise the Windows attachment path through Archive and Controller, offline."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details, row_state
from conversations47 import Archive, LinkedPanels
import qwen


class AttachmentDelivery(TestCase):
    zh = '新建“摘要.txt”。按文件提及顺序，每个文件一行，每行格式为「地点｜编号」，只写原值，不加标题。'
    en = 'Create “Visit.txt”. One line per file in selection order. Use the format “Place|ID”.'
    names = ['甲.txt', '乙.txt']  # Deliberately opposite the directory sort order.
    answer = '西湾｜007\n东桥｜010'

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root, self.mem = base / 'Workspace', base / 'LocalData'
        self.root.mkdir()
        self.target = self.root / '摘要.txt'
        self.extra = self.root / '未选.txt'
        self.extra.write_text('地点：北堤\n编号：999', encoding='utf8')
        (self.root / '甲.txt').write_text('编号：007\n地点：西湾\n备注：冬季', encoding='utf8')
        (self.root / '乙.txt').write_text('地点：东桥\n编号：010', encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for name in ('qwen.api', 'holo.vision.request', 'server.PrivateServer.spawn'):
            call = self.enterContext(patch(name, side_effect=AssertionError('Unexpected model request')))
            self.addCleanup(call.assert_not_called)
        self.focus, self.saved = [], []
        self.connect()

    def connect(self):
        self.c = Controller(self.root, self.mem, test=True)
        self.addCleanup(self.c.close)
        self.a = Archive(self.root, self.mem)
        self.addCleanup(self.a.close)
        self.panel = LinkedPanels(self.root, None)

    def reopen(self):
        self.a.close()
        self.c.close()
        self.connect()

    @contextmanager
    def forbid_open(self, *files):
        # Keep real filesystem operations. Detect even a hash-only read of an excluded path.
        original, seen = Path.open, []

        def observe(path, *args, **kwargs):
            if path in files:
                seen.append(path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', observe):
            yield
        self.assertEqual(seen, [])

    def ask(self, **opts):
        request = dict(action='ask', mode='smart', text=self.zh, attachments=self.names.copy(),
                       thread47='', preview=True)
        request.update(opts)
        return self.a.ask(self.c, request, self.focus.append, self.panel, self.saved.append)

    def command(self, action, job, **values):
        return self.c.perform(dict(action=action, id=job, **values), lambda _: None)

    def files(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def stage(self, text, names, output):
        before = self.files()
        with self.forbid_open(self.extra):
            self.assertEqual(self.ask(text=text, attachments=names), '')
        job, = self.focus
        view, = self.saved
        self.assertEqual(view['jobs'], [job])
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertEqual(view['files'], [dict(path=name, kind='linked') for name in names])
        self.assertFalse(view['sources'])
        self.assertEqual(self.files(), before)
        state = row_state(self.c.w, job)
        self.assertEqual((state['state'], state['review']), ('planned', 'pending'))
        plan = self.c.w.job(job)
        self.assertEqual(state['ticket'], approvals.ticket(plan))
        self.assertEqual(plan['sources'], {name: sha256(before[name]).hexdigest() for name in names})
        self.assertEqual(approvals.scope(plan)['outputs'], [output])
        return job, view['id'], state['ticket']

    def deliver(self, text, names, output, expected):
        before = self.files()
        job, sid, ticket = self.stage(text, names, output)
        self.reopen()
        self.assertEqual(self.a.linked(job), sid)
        row, = self.a.db.execute('SELECT ask,files FROM turns WHERE chat=? AND job=?', (sid, job))
        self.assertEqual((row['ask'], json.loads(row['files'])), (text, names))
        self.assertEqual(row_state(self.c.w, job)['ticket'], ticket)
        with self.forbid_open(self.extra):
            self.command('approve', job, ticket=ticket)
        state = row_state(self.c.w, job)
        self.assertEqual((state['review'], state['state']), ('approved', 'done'), state['error'])
        self.assertEqual(self.files(), {**before, output: expected.encode()})
        # Historical citations must come from the completed reads even after an edit.
        (self.root / names[0]).write_text('Changed after delivery', encoding='utf8')
        self.reopen()
        with self.forbid_open(*self.root.iterdir()):
            view = self.a.command(self.c.w, self.panel, dict(cmd='lookup', job=job))['data']
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertEqual(view['files'], [dict(path=n, kind='read') for n in names] +
                         [dict(path=output, kind='output')])
        self.assertEqual([s['path'] for s in view['sources']], names)
        for i, source in enumerate(view['sources']):
            self.assertTrue(source['cited'])
            self.assertEqual(source['job'], job)
            self.assertEqual(source['project56']['row'], i+1)
            lines = [f['line'] for f in source['project56']['fields']]
            self.assertEqual(lines, ([2, 1], [1, 2])[i])
            original = before[names[i]].decode().splitlines()
            self.assertEqual(source['excerpt'].splitlines(), [original[k-1] for k in lines])

    def test_chinese_approval_after_restart(self):
        self.deliver(self.zh, self.names, '摘要.txt', self.answer)

    def test_english_approval_after_restart(self):
        (self.root / 'West.txt').write_bytes(b'ID: 001\nPlace: Cedar')
        (self.root / 'East.txt').write_bytes(b'Place: Birch\nID: 002')
        self.deliver(self.en, ['West.txt', 'East.txt'], 'Visit.txt', 'Cedar|001\nBirch|002')

    def test_read_only_continuation_does_not_create(self):
        before = self.files()
        sid = self.a.append('', '普通对话', '收到')
        with self.forbid_open(self.extra):
            self.ask(text=self.zh.replace('新建“摘要.txt”', '直接回复'), thread47=sid, preview=False)
        job, = self.focus
        self.assertEqual(self.a.linked(job), sid)
        self.assertEqual(details(self.c.w, job)['answer'], self.answer)
        self.assertEqual(row_state(self.c.w, job)['review'], '')
        self.assertEqual(self.files(), before)

    def test_approval_bound_to_selected_order(self):
        job, sid, first = self.stage(self.zh, self.names, self.target.name)
        self.ask(thread47=sid, attachments=self.names[::-1])
        other = self.focus[-1]
        self.assertNotEqual(job, other)
        self.assertNotEqual(first, row_state(self.c.w, other)['ticket'])
        with self.assertRaises(ValueError):
            self.command('approve', other, ticket=first)
        self.assertEqual(row_state(self.c.w, other)['review'], 'pending')
        self.assertFalse(self.target.exists())

    def test_source_change_before_approval(self):
        job, _, ticket = self.stage(self.zh, self.names, self.target.name)
        (self.root / self.names[1]).write_bytes(b'changed before first read')
        before = self.files()
        with self.assertRaises(ValueError):
            self.command('approve', job, ticket=ticket)
        self.assertEqual(row_state(self.c.w, job)['review'], 'pending')
        self.assertFalse(self.c.w.milestones(job))
        self.assertEqual(self.files(), before)

    def test_source_change_between_review_and_write(self):
        job, _, ticket = self.stage(self.zh, self.names, self.target.name)
        self.command('approve', job, ticket=ticket, hold=True)
        for _ in range(3):  # Two real read steps and the reviewed result, stopping before create.
            self.command('step', job)
        self.assertEqual(self.c.w.milestones(job)[3]['result']['content'], self.answer)
        self.assertFalse(self.target.exists())
        (self.root / self.names[0]).write_bytes(b'changed after review')
        before = self.files()
        self.command('resume', job)
        state = row_state(self.c.w, job)
        self.assertIn(state['state'], ('paused', 'failed'))
        self.assertTrue(state['error'])
        self.assertEqual(self.files(), before)

    def rejected(self, **options):
        previous = self.a.db.execute('SELECT COUNT(*) FROM turns').fetchone()[0]
        with self.forbid_open(*self.root.iterdir()), self.assertRaises(ValueError):
            self.ask(**options)
        self.assertFalse(self.c.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertEqual(self.a.db.execute('SELECT COUNT(*) FROM turns').fetchone()[0], previous)
        self.assertFalse(self.focus or self.saved or self.c.dialog)
        self.assertIsNone(self.c.recall48)
        self.assertFalse(self.target.exists())

    def test_no_chat_or_temporary_attachment_disclosure(self):
        for mode, private in (('chat', False), ('chat', True), ('smart', True)):
            with self.subTest(mode=mode, private=private):
                self.rejected(mode=mode, temporary47=private)

    def test_no_attachment_with_one_turn_recall(self):
        sid = self.a.append('', '本轮上下文', '收到')
        other = self.a.append('', '其他对话', '独立记录')
        seq = self.a.view(self.c.w, other)['turns'][0]['seq']
        token = self.a.command(self.c.w, None, dict(cmd='borrow48', id=sid, seq=seq))['token']
        for mode in ('chat', 'smart'):
            with self.subTest(mode=mode):
                self.rejected(mode=mode, thread47=sid, once48=token)

    def test_malformed_source_list_does_not_fall_back(self):
        for names in (None, [], '甲.txt', ['甲.txt', '甲.txt'], ['不存在.txt'], ['甲.txt', '摘要.txt']):
            with self.subTest(names=names):
                self.rejected(attachments=names)
        self.rejected(text='不要读取第二份文件，只回答第一份的地点。')
        self.rejected(text='Do not read the second file. Answer only from the first.')

    def test_api_profile_cannot_receive_attachment_task(self):
        with patch.object(qwen, 'profile', dict(mode='api')):
            self.rejected()
