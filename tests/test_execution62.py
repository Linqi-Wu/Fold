"""Synthetic Windows Smart workflows for selecting files and retrying the same question."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from binding61 import NeedSources
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels


class SelectedFields(TestCase):
    question = '那份资料里的灯号是什么？'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base / 'Workspace'
        self.root.mkdir()
        self.one = self.root / 'Tower.md'
        self.two = self.root / 'Dock.txt'
        self.one.write_bytes('灯号备注：后备\r\n站名：钟楼\r\n\r\n灯号：0017'.encode('utf-8-sig'))
        self.two.write_text('灯号：0024\n站名：码头', encoding='utf8')
        self.decoy = self.root / 'Unrelated.txt'
        self.decoy.write_text('灯号：9988\n值班员：南风', encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'reason41.infer', 'holo.vision.request',
                       'server.PrivateServer.spawn', 'socket.create_connection'):
            trap = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(trap.assert_not_called)
        self.c = Controller(self.root, base / 'State', test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.archive = Archive(self.root, base / 'State')
        self.addCleanup(self.archive.close)
        self.panels = LinkedPanels(self.root, None)

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def ask(self, text, names=None):
        request = dict(action='ask', mode='smart', preview=True, text=text, thread47='')
        if names is not None:
            request['attachments'] = names.copy()
        jobs, saved = [], []
        self.archive.ask(self.c, request, jobs.append, self.panels, saved.append)
        self.job, = jobs
        view, = saved
        self.sid = view['id']
        return view

    def start(self, text, fields, *, pair=False, legacy=False):
        self.before = self.snapshot()
        self.names = [self.one.name, self.two.name] if pair else [self.one.name]
        self.fields = fields
        view = self.ask(text, self.names)
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertEqual([item['path'] for item in view['files']], self.names)
        self.assertFalse(view['sources'])
        job = self.w.job(self.job)
        self.assertEqual(set(job['sources']), set(self.names))
        self.assertEqual([s['op'] for s in job['steps']], ['read'] * len(self.names) + ['reason', 'answer'])
        spec = job['steps'][-2]['project56']
        self.assertEqual(spec['fields'], fields)
        self.assertEqual(spec['sources'], self.names)
        self.assertEqual(spec.get('selected62', False), not legacy)
        self.assertNotIn('single59', spec)
        self.assertEqual(details(self.w, self.job)['review'], '')
        self.assertEqual(self.snapshot(), self.before)

    def action(self, action='resume', **args):
        self.c.perform(dict(action=action, id=self.job, **args), self.assertIsNotNone)
        return details(self.w, self.job)

    def history(self):
        return self.archive.view(self.w, self.sid)

    def finish(self, answer, positions):
        result = self.action()
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], answer)
        info = result['validation55']['lookup58']
        self.assertTrue(info['verified'])
        self.assertEqual(info['files'], len(self.names))
        self.assertEqual(info['columns'], self.fields)
        self.assertEqual(self.snapshot(), self.before)
        proof = self.w.milestones(self.job)[len(self.names)+1]['result']['proof56']
        self.assertEqual([(p['source'], p['lines']) for p in proof], list(zip(self.names, positions)))
        view = self.history()
        self.assertEqual(view['jobs'], [self.job])
        self.assertEqual([s['path'] for s in view['sources']], self.names)
        for i, source in enumerate(view['sources']):
            self.assertTrue(source['cited'])
            self.assertEqual(source['project56']['row'], i+1)
            fields = [dict(name=n, line=p) for n, p in zip(self.fields, positions[i])]
            self.assertEqual(source['project56']['fields'], fields)
            raw = self.before[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'].splitlines(), [raw[p-1] for p in positions[i]])
        return info

    def test_picker_retry_keeps_question_and_single_value_in_history(self):
        with patch('workspace40.digest', side_effect=AssertionError('premature digest')), \
                self.assertRaises(NeedSources):
            self.ask(self.question)
        self.assertFalse(self.archive.index()['items'])
        self.start(self.question, ['灯号'])
        self.assertNotIn('filename', self.finish('0017', [[4]]))
        view = self.history()
        self.assertEqual(len(view['turns']), 1)
        self.one.write_bytes(b'changed after delivery')
        with patch.object(Path, 'open', side_effect=AssertionError('read while browsing history')):
            self.assertEqual(self.history()['sources'], view['sources'])

    def test_one_file_multiple_columns_follow_question_order(self):
        self.start('请列出这份文件的灯号和站名。', ['灯号', '站名'])
        self.finish('0017｜钟楼', [[4, 2]])

    def test_english_single_source_casing_and_near_label(self):
        self.one.write_bytes(b'Keeper ID: 820\nKEEPER: Estelle\nDuty: dawn')
        self.start('Who is the keeper in the document?', ['keeper'])
        self.finish('Estelle', [[2]])

    def test_one_label_many_files_in_selection_order(self):
        self.start('每份文件的灯号是什么？', ['灯号'], pair=True)
        lookup = self.finish('Tower.md｜0017\nDock.txt｜0024', [[4], [1]])
        self.assertIs(lookup['filename'], True)

    def test_prior_two_label_lookup_has_no_filename_column(self):
        self.start('分别列出每份文件的站名和灯号。', ['站名', '灯号'], pair=True, legacy=True)
        self.assertNotIn('filename', self.finish('钟楼｜0017\n码头｜0024', [[2, 4], [2, 1]]))

    def test_only_a_real_matching_line_can_resolve_conflict(self):
        self.one.write_text('灯号：0017\n站名：钟楼\n\n灯号：0045', encoding='utf8')
        self.start(self.question, ['灯号'])
        result = self.action()
        self.assertEqual(result['state'], 'paused')
        token = result['clarify']
        for reply in ('改成0071', '第1份第1列取第2行', '第2份第1列取第4行'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.action('clarify', text=reply, ticket=token)
            self.assertEqual(details(self.w, self.job)['clarify'], token)
        valid = dict(text='第1份第1列取第4行', ticket=token)
        self.assertEqual(self.action('clarify', **valid)['state'], 'planned')
        with self.assertRaises(ValueError):
            self.action('clarify', **valid)
        self.finish('0045', [[4]])
        self.assertNotIn('0017', self.history()['sources'][0]['excerpt'])

    def test_unrequested_conflict_needs_record_confirmation(self):
        self.one.write_text('灯号：0017\n站名：钟楼\n站名：北塔', encoding='utf8')
        self.start(self.question, ['灯号'])
        result = self.action()
        self.assertEqual(result['state'], 'paused')
        self.assertEqual(result['record60']['lines'], [2, 3])
        self.action('clarify', ticket=result['clarify'], text='第1份确认单条记录')
        self.finish('0017', [[1]])
        self.assertEqual(self.history()['sources'][0]['project56']['record60'],
                         dict(field='站名', lines=[2, 3]))

    def test_missing_key_never_uses_unselected_document(self):
        self.start('这份文件的值班员是谁？', ['值班员'])
        result = self.action()
        self.assertEqual(result['state'], 'paused')
        self.assertIn('值班员', result['error'])
        self.assertNotIn('南风', str(result))
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))

    def reasoned(self):
        self.start(self.question, ['灯号'])
        self.action('step')
        self.action('step')
        self.assertEqual(self.w.milestones(self.job)[2]['result']['content'], '0017')

    def tamper(self, seq, mutate):
        data = self.w.milestones(self.job)[seq]['result']
        mutate(data)
        with self.w.db:
            row = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=?',
                                    (json.dumps(data, ensure_ascii=False), self.job, seq))
            self.assertEqual(row.rowcount, 1)

    def reject_answer(self):
        result = self.action()
        self.assertIn(result['state'], ('paused', 'failed'))
        self.assertTrue(result['error'])
        self.assertNotEqual(result['answer'], '0017')
        self.assertFalse(result['validation55']['lookup58']['verified'])
        self.assertFalse(any(s['cited'] for s in self.history()['sources']))

    def test_changed_original_before_delivery(self):
        self.reasoned()
        self.one.write_text('灯号：0018', encoding='utf8')
        self.reject_answer()

    def test_changed_read_snapshot_before_delivery(self):
        self.reasoned()
        self.tamper(1, lambda d: d.update(text=d['text'].replace('0017', '0018')))
        self.reject_answer()

    def test_altered_line_before_delivery(self):
        self.reasoned()
        self.tamper(2, lambda d: d['proof56'][0].update(lines=[1]))
        self.reject_answer()

    def test_damaged_history_loses_verified_citation(self):
        self.start(self.question, ['灯号'])
        self.finish('0017', [[4]])
        self.tamper(2, lambda d: d['proof56'][0].update(source=self.decoy.name))
        self.assertFalse(details(self.w, self.job)['validation55']['lookup58']['verified'])
        self.assertFalse(any(s.get('project56') or s['cited'] for s in self.history()['sources']))

    def mismatch(self, prompts, names):
        with patch('workspace40.digest', side_effect=AssertionError('premature digest')) as digest:
            for prompt in prompts:
                with self.subTest(prompt=prompt), self.assertRaises(ValueError):
                    self.ask(prompt, names)
            digest.assert_not_called()
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertFalse(self.archive.index()['items'])

    def test_singular_reference_cannot_expand_to_multiple_sources(self):
        self.mismatch([self.question, '这份文件中，分别列出每个站点的灯号。',
                       'In the document, who is the keeper for each port?'], [self.one.name, self.two.name])

    def test_plural_reference_cannot_shrink_to_one_source(self):
        self.mismatch(['这两份文件的灯号分别是什么？', 'Who is the keeper in both files?',
                       'List the ID from these documents.'], [self.one.name])
