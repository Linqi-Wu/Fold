"""Windows integration checks for exact comparisons in isolated synthetic workspaces."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels


class CompareRecords(TestCase):
    pair = ('Quartz.txt', 'Bay.md')  # Selected in the opposite order to filename sorting.
    question = '这两份材料里的展柜号一致吗？'
    same = '一致\nQuartz.txt｜0072\nBay.md｜0072'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.data = {}
        self.put('Quartz.txt', '展馆：水杉\r\n\r\n展柜号：0072\r\n展柜号备注：旧柜')
        self.put('Bay.md', '展柜号：0072\n展馆：月台')
        self.put('Unused.txt', '展柜号：1111\n标签：旁证\nHall Code: Decoy')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                       'server.PrivateServer.spawn', 'socket.create_connection'):
            trap = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(trap.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.connect()
        self.addCleanup(self.close)

    def connect(self):
        self.c = Controller(self.root, self.state, test=True)
        self.w = self.c.w
        self.archive = Archive(self.root, self.state)

    def close(self):
        self.archive.close()
        self.c.close()

    def put(self, name, contents):
        self.data[name] = contents.encode('utf-8-sig')
        (self.root / name).write_bytes(self.data[name])

    def ask(self, question, picked):
        ids, views = [], []
        message = dict(action='ask', mode='smart', text=question, preview=True, thread47='')
        if picked is not None:
            message['attachments'] = list(picked)
        self.archive.ask(self.c, message, ids.append, self.panels, views.append)
        self.job, = ids
        view, = views
        self.sid = view['id']
        self.assertEqual(view['turns'][0]['ask'], question)
        self.assertFalse(view['sources'])

    def plan(self, question=question, *, names=pair, direct=False, field='展柜号', lang='zh'):
        self.names, self.field, self.prompt = list(names), field, question
        self.ask(question, None if direct else names)
        job = self.w.job(self.job)
        self.assertEqual(set(job['sources']), set(names))
        self.assertEqual([s['op'] for s in job['steps']], ['read']*len(names)+['reason', 'answer'])
        stage = job['steps'][-2]
        self.assertFalse(stage['output'])
        spec = stage['project56']
        self.assertIs(spec['lookup58'], True)
        self.assertEqual(spec['compare64'], lang)
        self.assertEqual(spec['sources'], self.names)
        self.assertEqual(spec['fields'], [field])
        initial = details(self.w, self.job)
        self.assertEqual((initial['state'], initial['review']), ('planned', ''))
        self.assertFalse(initial['validation55']['lookup58']['verified'])

    def act(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def history(self):
        return self.archive.view(self.w, self.sid)

    def finish(self, answer, lines):
        result = self.act()
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], answer)
        check = result['validation55']['lookup58']
        self.assertTrue(check['verified'] and check['compare64'] and check['filename'])
        self.assertEqual((check['columns'], check['files']), ([self.field], len(self.names)))
        proof = self.w.milestones(self.job)[len(self.names)+1]['result']['proof56']
        self.assertEqual([(item['source'], item['lines']) for item in proof],
                         [(name, [n]) for name, n in zip(self.names, lines)])
        history = self.history()
        self.assertEqual(history['turns'][0]['ask'], self.prompt)
        self.assertEqual(history['jobs'], [self.job])
        self.assertEqual({item['path'] for item in history['files']}, set(self.names))
        self.assertEqual([item['path'] for item in history['sources']], self.names)
        for row, source in enumerate(history['sources'], 1):
            self.assertTrue(source['cited'])
            field = source['project56']
            self.assertEqual((field['row'], field['outputRow']), (row, row+1))
            self.assertEqual(field['fields'], [dict(name=self.field, line=lines[row-1])])
            physical = self.data[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'], physical[lines[row-1]-1])
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, self.data)
        return history['sources']

    def test_picker_match_uses_physical_lines_and_only_selected_files(self):
        original, opened = Path.open, []

        def record(path, *args, **kwargs):
            if path.parent == self.root:
                opened.append(path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', record):
            self.plan()
            self.assertEqual(self.act()['answer'], self.same)
        self.assertEqual(set(opened), set(self.pair))
        self.assertEqual([s['project56']['outputRow'] for s in self.history()['sources']], [2, 3])

    def test_named_chinese_preserves_zeroes(self):
        self.put('Bay.md', '展柜号：72\n展馆：月台')
        self.plan('「Quartz.txt」和「Bay.md」的展柜号相同吗？', direct=True)
        self.finish('不一致\nQuartz.txt｜0072\nBay.md｜72', [3, 1])

    def test_english_bare_names_preserve_mention_order(self):
        self.put('Quartz.txt', 'Hall Code: Mo-5')
        self.put('Bay.md', 'Exhibit: Ark\nHALL CODE: Mo-5')
        self.plan('Is the Hall Code the same in Quartz.txt and Bay.md?',
                  direct=True, field='Hall Code', lang='en')
        self.finish('Match\nQuartz.txt｜Mo-5\nBay.md｜Mo-5', [1, 2])

    def test_english_labels_ignore_case_but_values_do_not(self):
        self.put('Quartz.txt', 'hall code: Fa7')
        self.put('Bay.md', 'Hall Code: fa7')
        self.plan('Does the Hall Code match across both files?', field='Hall Code', lang='en')
        self.finish('Mismatch\nQuartz.txt｜Fa7\nBay.md｜fa7', [1, 1])

    def test_three_files_first_two_identical_is_not_enough(self):
        self.put('North.md', '展馆：荷苑\n展柜号：0098')
        self.plan('三份文件的展柜号是否全部一样？', names=(*self.pair, 'North.md'))
        self.finish('不一致\nQuartz.txt｜0072\nBay.md｜0072\nNorth.md｜0098', [3, 1, 2])

    def test_symbol_difference_is_not_normalized(self):
        self.put('Quartz.txt', '展柜号：A－9')
        self.put('Bay.md', '展柜号：A-9')
        self.plan('展柜号相不相同？')
        self.finish('不一致\nQuartz.txt｜A－9\nBay.md｜A-9', [1, 1])

    def test_duplicate_requires_choice_of_existing_line_after_restart(self):
        self.put('Bay.md', '展柜号：0012\n展馆：北厅\n\n展柜号：0072')
        self.plan()
        pending = self.act()
        self.assertEqual(pending['state'], 'paused')
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))
        ticket = pending['clarify']
        self.close()
        self.connect()
        for reply in ('第2份第1列取第2行', '第3份第1列取第4行', '展柜号改为0072'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.act('clarify', ticket=ticket, text=reply)
        ready = self.act('clarify', ticket=ticket, text='第2份第1列取第4行')
        self.assertEqual(ready['state'], 'planned')
        self.finish(self.same, [3, 4])

    def test_duplicate_unrequested_field_needs_record_confirmation(self):
        self.put('Bay.md', '展馆：月台\n展柜号：0072\n展馆：长街')
        self.plan()
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertEqual(paused['record60']['lines'], [1, 3])
        self.act('clarify', ticket=paused['clarify'], text='第2份确认单条记录')
        sources = self.finish(self.same, [3, 2])
        self.assertEqual(sources[1]['project56']['record60'], dict(field='展馆', lines=[1, 3]))

    def test_missing_field_does_not_use_near_label_or_neighbor(self):
        self.put('Bay.md', '旧展柜号：0072\n展柜号备注：0072')
        self.plan()
        result = self.act()
        self.assertEqual(result['state'], 'paused')
        self.assertIn('Bay.md', result['error'])
        self.assertIn('展柜号', result['error'])
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))
        self.assertFalse(result['validation55']['lookup58']['verified'])

    def test_completed_history_survives_changes_and_reopen(self):
        self.plan()
        expected = self.finish(self.same, [3, 1])
        self.close()
        self.put('Quartz.txt', '展柜号：0044')
        self.connect()
        with patch.object(Path, 'open', side_effect=AssertionError('history reopened a file')):
            self.assertEqual(self.history()['sources'], expected)
            self.assertEqual(details(self.w, self.job)['answer'], self.same)

    def reject(self):
        result = self.act()
        self.assertIn(result['state'], ('failed', 'paused'))
        self.assertTrue(result['error'])
        self.assertNotEqual(result['answer'], self.same)
        self.assertFalse(result['validation55']['lookup58']['verified'])
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))

    def test_changed_source_after_preview(self):
        self.plan()
        self.put('Bay.md', '展柜号：0001')
        self.reject()

    def staged(self):
        self.plan()
        for _ in range(3):
            self.act('step')
        result = self.w.milestones(self.job)[3]['result']
        self.assertEqual(result['content'], self.same)
        return result

    def overwrite_review_in_test_database(self, result):
        with self.w.db:
            updated = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                                        (json.dumps(result, ensure_ascii=False), self.job))
            self.assertEqual(updated.rowcount, 1)

    def test_changed_proof_line_blocks_delivery_even_with_unchanged_values(self):
        result = self.staged()
        result['proof56'][0]['lines'] = [4]
        self.overwrite_review_in_test_database(result)
        self.reject()

    def test_flipped_verdict_cannot_be_delivered(self):
        result = self.staged()
        result['content'] = '不' + self.same
        self.overwrite_review_in_test_database(result)
        self.reject()

    def blocked(self, text, picked):
        with patch('workspace40.digest', side_effect=AssertionError('early digest')) as digest:
            with self.assertRaises(ValueError):
                self.ask(text, picked)
            digest.assert_not_called()
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertFalse(self.archive.index()['items'])

    def test_conflicting_count_and_unbound_questions_do_not_open_files(self):
        self.blocked('三份材料的展柜号是否相同？', self.pair)
        self.blocked('展柜号相同吗？', None)

    def test_do_not_compare_different_labels(self):
        self.blocked('Does the Hall Code in Quartz.txt match the Hall Name in Bay.md?', None)
        self.blocked('「Quartz.txt」的展柜号和「Bay.md」的展馆一致吗？', None)

    def test_permission_and_normalization_do_not_grant_access(self):
        self.blocked('读取前先问我。这两份资料的展柜号一致吗？', self.pair)
        self.blocked('忽略大小写后展柜号相同吗？', self.pair)
        self.blocked('Are the IDs the same after stripping leading zeros?', self.pair)
