"""Synthetic Smart requests made without a picker, through the Windows archive."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from binding61 import NeedSources
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels


class NaturalLookup(TestCase):
    chinese = '「蓝帆.txt」里的席位是什么？'
    english = 'Who is the curator in Zenith.md?'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base / 'Workspace'
        self.root.mkdir()
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for name in ('qwen.api', 'reason41.infer', 'holo.vision.request',
                     'server.PrivateServer.spawn', 'socket.create_connection', 'autonomy.plan'):
            trap = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(trap.assert_not_called)
        self.c = Controller(self.root, base / 'State', test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.archive = Archive(self.root, base / 'State')
        self.addCleanup(self.archive.close)
        self.panels = LinkedPanels(self.root, None)
        self.raw = {}

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root / name).write_bytes(self.raw[name])

    def exhibits(self):
        self.put('蓝帆.txt', '馆名：西廊\r\n席位备注：备用\r\n\r\n席位：0006')
        self.put('白鹭.txt', '席位：0018\n馆名：南园')
        self.put('蓝帆备份.txt', '席位：0789\n馆名：旧园\n值班员：向阳')

    def submit(self, text):
        jobs, views = [], []
        request = dict(action='ask', text=text, mode='smart', preview=True, thread47='')
        self.archive.ask(self.c, request, jobs.append, self.panels, views.append)
        self.job, = jobs
        view, = views
        self.sid = view['id']
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertFalse(view['sources'])

    def plan(self, question, *names):
        self.names = list(names)
        self.question = question
        self.submit(question)
        job = self.w.job(self.job)
        self.assertEqual(set(job['sources']), set(names))
        self.assertEqual([s['op'] for s in job['steps']], ['read']*len(names) + ['reason', 'answer'])
        self.assertEqual(job['steps'][-2]['project56']['sources'], self.names)
        self.assertEqual(details(self.w, self.job)['review'], '')

    def act(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def history(self):
        return self.archive.view(self.w, self.sid)

    def done(self, answer, positions):
        result = self.act()
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], answer)
        self.assertTrue(result['validation55']['lookup58']['verified'])
        self.assertEqual(len(positions), len(self.names))
        proof = self.w.milestones(self.job)[len(self.names)+1]['result']['proof56']
        self.assertEqual(proof, [dict(source=n, lines=ls) for n, ls in zip(self.names, positions)])
        history = self.history()
        self.assertEqual(history['turns'][0]['ask'], self.question)
        self.assertEqual(history['jobs'], [self.job])
        self.assertEqual({f['path'] for f in history['files']}, set(self.names))
        self.assertEqual([s['path'] for s in history['sources']], self.names)
        for index, source in enumerate(history['sources']):
            self.assertTrue(source['cited'])
            self.assertEqual(source['project56']['row'], index+1)
            self.assertEqual([f['line'] for f in source['project56']['fields']], positions[index])
            lines = self.raw[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'].splitlines(), [lines[n-1] for n in positions[index]])
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, self.raw)
        return history['sources']

    def test_english_bare_filename_ignores_similarly_named_files(self):
        self.put('Zenith.md', 'Curator ID: 10\n\nCURATOR: Morgan')
        self.put('Old-Zenith.md', 'Curator: Sky')
        self.put('Zenith.txt', 'Curator: Hazel')
        self.plan(self.english, 'Zenith.md')
        self.done('Morgan', [[3]])

    def test_quoted_filename_reads_only_named_source(self):
        self.exhibits()
        original, opened = Path.open, []

        def observe(path, *args, **kwargs):
            if path.parent == self.root:
                opened.append(path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', observe):
            self.plan(self.chinese, '蓝帆.txt')
            self.assertEqual(self.act()['answer'], '0006')
        self.assertEqual(set(opened), {'蓝帆.txt'})
        self.assertEqual(self.history()['sources'][0]['excerpt'], '席位：0006')

    def test_chinese_field_order_not_file_order(self):
        self.exhibits()
        self.plan('请列出「蓝帆.txt」中的席位和馆名。', '蓝帆.txt')
        self.done('0006｜西廊', [[4, 1]])

    def test_named_files_follow_mention_order_not_alphabetical_order(self):
        self.exhibits()
        self.plan('分别列出「蓝帆.txt」和「白鹭.txt」的席位。', '蓝帆.txt', '白鹭.txt')
        self.done('蓝帆.txt｜0006\n白鹭.txt｜0018', [[4], [1]])

    def test_unique_document_chinese(self):
        self.put('亭.md', '馆名：静园\n席位：0032')
        self.plan('这份资料里的席位是什么？', '亭.md')
        self.done('0032', [[2]])

    def test_unique_document_english(self):
        self.put('New.txt', 'Curator: Rosa\nCurator ID: 24')
        self.plan('Who is the curator in this document?', 'New.txt')
        self.done('Rosa', [[1]])

    def test_saved_evidence_is_not_read_again_from_disk(self):
        self.exhibits()
        self.plan(self.chinese, '蓝帆.txt')
        sources = self.done('0006', [[4]])
        self.put('蓝帆.txt', '席位：9999')
        with patch.object(Path, 'open', side_effect=AssertionError('history reopened a source')):
            self.assertEqual(self.history()['sources'], sources)

    def test_duplicate_field_requires_line_selection_then_replay(self):
        self.put('Zenith.md', 'Curator: Dana\nHall: 501\n\nCurator: Kai')
        self.put('Unrelated.txt', 'Curator: Alex')
        self.plan(self.english, 'Zenith.md')
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))
        token = paused['clarify']
        for reply in ('Curator: Kelly', 'File 2 column 1 line 4', 'File 1 column 1 line 2'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.act('clarify', ticket=token, text=reply)
        new = self.act('clarify', ticket=token, text='File 1 column 1 line 4')
        self.assertEqual(new['state'], 'planned')
        self.done('Kai', [[4]])

    def test_requested_label_cannot_come_from_another_file(self):
        self.exhibits()
        self.plan('「蓝帆.txt」里的值班员是谁？', '蓝帆.txt')
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertIn('值班员', paused['error'])
        self.assertNotIn('向阳', str(paused))
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))

    def reasoned(self):
        self.exhibits()
        self.plan(self.chinese, '蓝帆.txt')
        self.act('step')
        self.act('step')
        result = self.w.milestones(self.job)[2]['result']
        self.assertEqual(result['content'], '0006')
        return result

    def rejected(self):
        result = self.act()
        self.assertIn(result['state'], ('failed', 'paused'))
        self.assertTrue(result['error'])
        self.assertNotEqual(result['answer'], '0006')
        self.assertFalse(result['validation55']['lookup58']['verified'])
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))

    def test_changed_source_blocks_delivery(self):
        self.reasoned()
        self.put('蓝帆.txt', '席位：0389')
        self.rejected()

    def test_altered_source_proof_blocks_delivery(self):
        result = self.reasoned()
        result['proof56'][0]['source'] = '白鹭.txt'
        with self.w.db:
            changed = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=2',
                                        (json.dumps(result, ensure_ascii=False), self.job))
            self.assertEqual(changed.rowcount, 1)
        self.rejected()

    def blocked(self, *questions, error=ValueError):
        with patch('workspace40.digest', side_effect=AssertionError('unexpected digest')) as digest:
            for question in questions:
                with self.subTest(question=question), self.assertRaises(error):
                    self.submit(question)
            digest.assert_not_called()
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertFalse(self.archive.index()['items'])

    def test_single_reference_needs_selection_with_multiple_candidates(self):
        self.exhibits()
        self.blocked('这份资料里的席位是什么？', 'Who is the curator in this file?', error=NeedSources)

    def test_missing_named_document_never_uses_a_similar_file(self):
        self.put('Zenith.txt', 'Curator: Pat')
        self.put('蓝帆旧版.txt', '席位：0061')
        self.blocked(self.english, self.chinese)

    def test_read_permission_must_be_resolved_even_for_a_single_candidate(self):
        self.put('蓝帆.txt', '席位：0006')
        self.blocked('读取「蓝帆.txt」前请先问我，席位是什么？', '等我确认后再读这份资料里的席位。')

    def test_excluded_source_must_not_be_bound(self):
        self.exhibits()
        self.blocked('不要读「蓝帆.txt」，它的席位是什么？',
                     '排除「白鹭.txt」，其余文件的席位分别是什么？')
