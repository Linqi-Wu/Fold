"""Public synthetic Smart lookups through the real archive and controller."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details, row_state
from conversations47 import Archive, LinkedPanels
import qwen


class AttachmentLookup(TestCase):
    names = ['West.txt', 'East.md']  # Opposite the default name sort.
    places = '分别列出每份文件的地点和编号。'
    leads = 'Who is the lead for each station?'
    answer = '溪谷｜0047\n河堤｜0013'

    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        base = Path(tmp).resolve()
        self.root, self.mem = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.first, self.second = [self.root / name for name in self.names]
        self.extra = self.root / '未选.txt'
        self.extra.write_text('地点：东坡\n编号：9999\nLead: NotSelected', encoding='utf8')
        self.first.write_bytes('编号：0047\r\n\r\n地点：溪谷\r\n仓库编号：7777'.encode('utf-8-sig'))
        self.second.write_text('地点：河堤\n编号：0013', encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for name in ('qwen.api', 'holo.vision.request', 'server.PrivateServer.spawn'):
            mock = self.enterContext(patch(name, side_effect=AssertionError('No inference allowed')))
            self.addCleanup(mock.assert_not_called)
        self.c = Controller(self.root, self.mem, test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.a = Archive(self.root, self.mem)
        self.addCleanup(self.a.close)
        self.panel = LinkedPanels(self.root, None)

    def english(self):
        self.first.write_text('Assistant Lead: Jules\nLEAD: Sky\nstation: Alder', encoding='utf8')
        self.second.write_text('STATION: Pine\nLead: Robin\nLead ID: 123', encoding='utf8')

    def files(self):
        return {path.name: path.read_bytes() for path in self.root.iterdir()}

    def start(self, question, fields):
        self.before = self.files()
        ids, saved = [], []
        req = dict(action='ask', mode='smart', preview=True, thread47='',
                   text=question, attachments=self.names.copy())
        self.a.ask(self.c, req, ids.append, self.panel, saved.append)
        self.job, = ids
        view, = saved
        self.sid = view['id']
        self.assertEqual(view['turns'][0]['ask'], question)
        self.assertEqual([f['path'] for f in view['files']], self.names)
        self.assertFalse(view['sources'])
        state = row_state(self.w, self.job)
        self.assertEqual((state['state'], state['review'], state['ticket']), ('planned', '', ''))
        job = self.w.job(self.job)
        self.assertEqual(set(job['sources']), set(self.names))
        self.assertEqual(approvals.scope(job)['outputs'], [])
        stage, = [s for s in job['steps'] if s['op'] == 'reason']
        spec = stage['project56']
        self.assertIs(spec['lookup58'], True)
        self.assertEqual(spec['sources'], self.names)
        self.assertEqual(spec['separator'], '｜')
        self.assertEqual([k.lower() for k in spec['fields']], fields)
        self.assertEqual(self.files(), self.before)

    def action(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), lambda _: None)
        return details(self.w, self.job)

    def completed(self, answer, lines):
        result = self.action()
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], answer)
        self.assertEqual(result['review'], '')
        self.assertEqual(self.files(), self.before)
        proof = self.w.milestones(self.job)[3]['result']['proof56']
        self.assertEqual(proof, [dict(source=n, lines=ls) for n, ls in zip(self.names, lines)])
        history = self.a.view(self.w, self.sid)
        self.assertEqual(history['jobs'], [self.job])
        self.assertEqual(history['files'], [dict(path=name, kind='read') for name in self.names])
        self.assertEqual([s['path'] for s in history['sources']], self.names)
        for i, source in enumerate(history['sources']):
            self.assertTrue(source['cited'])
            self.assertEqual(source['project56']['row'], i+1)
            self.assertEqual([f['line'] for f in source['project56']['fields']], lines[i])
            physical = self.before[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'].splitlines(), [physical[n-1] for n in lines[i]])
        return history['sources']

    def paused(self):
        detail = self.action()
        self.assertEqual(detail['state'], 'paused', detail['error'])
        self.assertTrue(detail['error'])
        self.assertFalse(any(x.get('project56') or x['cited'] for x in detail['sources']))
        self.assertEqual(self.files(), self.before)
        return detail

    def test_places_preserve_zeroes_and_physical_lines(self):
        self.start(self.places, ['地点', '编号'])
        citations = self.completed(self.answer, [[3, 1], [1, 2]])
        # A completed answer must still refer to the original snapshot after a later edit.
        self.first.write_bytes(b'changed after completion')
        self.assertEqual(self.a.view(self.w, self.sid)['sources'], citations)

    def test_chinese_owner_question(self):
        self.first.write_text('负责人：季禾\n站点：西湾', encoding='utf8')
        self.second.write_text('站点：东桥\n负责人：闻夏', encoding='utf8')
        self.start('这两份材料里，每个站点的负责人是谁？', ['站点', '负责人'])
        self.completed('西湾｜季禾\n东桥｜闻夏', [[2, 1], [1, 2]])

    def test_english_lead_case_and_related_labels(self):
        self.english()
        self.start(self.leads, ['station', 'lead'])
        self.completed('Alder｜Sky\nPine｜Robin', [[3, 2], [1, 2]])

    def test_identical_records_do_not_merge(self):
        for file in (self.first, self.second):
            file.write_bytes(b'Id: 0009\nPLACE: Rowan')
        self.start('List the place and ID for each file.', ['place', 'id'])
        self.completed('Rowan｜0009\nRowan｜0009', [[2, 1], [2, 1]])

    def test_missing_label_cannot_borrow_from_neighbor_or_similar_key(self):
        self.english()
        self.second.write_bytes(b'Station: Pine\nAssistant Lead: Morgan\nLead ID: 404')
        self.start(self.leads, ['station', 'lead'])
        result = self.paused()
        self.assertIn(self.second.name, result['error'])
        self.assertFalse(result.get('clarify'))

    def test_conflict_only_accepts_a_matching_physical_line(self):
        self.second.write_text('地点：河堤\n编号：0013\n\n编号：0085', encoding='utf8')
        self.start(self.places, ['地点', '编号'])
        token = self.paused()['clarify']
        for bad in ('第2份第2列取第1行', '第1份第2列取第4行', '编号是0067'):
            with self.assertRaises(ValueError):
                self.action('clarify', ticket=token, text=bad)
            self.assertEqual(details(self.w, self.job)['clarify'], token)
        revised = self.action('clarify', ticket=token, text='第2份第2列取第4行')
        self.assertEqual((revised['state'], revised['review']), ('planned', ''))
        sources = self.completed('溪谷｜0047\n河堤｜0085', [[3, 1], [1, 4]])
        self.assertNotIn('0013', sources[1]['excerpt'])

    def test_english_choice_resolves_one_cell(self):
        self.english()
        self.second.write_bytes(b'Station: Pine\nLead: Robin\nLead: Casey')
        self.start(self.leads, ['station', 'lead'])
        token = self.paused()['clarify']
        self.action('clarify', ticket=token, text='File 2 column 2 line 3')
        self.completed('Alder｜Sky\nPine｜Casey', [[3, 2], [1, 3]])

    def assert_blocked_before_read(self, *prompts):
        original, opened = Path.open, []

        def observe(path, *args, **kwargs):
            if path.parent == self.root:
                opened.append(path.name)
            return original(path, *args, **kwargs)

        for prompt in prompts:
            with self.subTest(prompt=prompt), patch.object(Path, 'open', observe), \
                    self.assertRaises(ValueError):
                self.a.ask(self.c, dict(action='ask', mode='smart', thread47='', text=prompt,
                           attachments=self.names.copy()), self.fail, self.panel, self.fail)
        self.assertFalse(opened)
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertFalse(self.a.index()['items'])

    def test_no_read_permission(self):
        self.assert_blocked_before_read('不要读取任何附件。', 'Do not read the attachments.')

    def test_mismatched_file_count_before_digest(self):
        with patch('workspace40.digest', side_effect=AssertionError('Unexpected read')) as digest:
            self.assert_blocked_before_read('这三份材料里，每个站点的负责人是谁？')
        digest.assert_not_called()

    def reasoned(self):
        self.start(self.places, ['地点', '编号'])
        for _ in range(3):  # Two read milestones, then reason. Stop before returning the answer.
            self.action('step')
        self.assertEqual(self.w.milestones(self.job)[3]['result']['content'], self.answer)

    def must_not_finish(self):
        before = self.files()
        result = self.action()
        self.assertIn(result['state'], ('failed', 'paused'))
        self.assertTrue(result['error'])
        self.assertNotEqual(result['answer'], self.answer)
        self.assertFalse(any(s.get('cited') for s in self.a.view(self.w, self.sid)['sources']))
        self.assertEqual(self.files(), before)

    def test_changed_original_before_answer(self):
        self.reasoned()
        self.first.write_bytes(b'different original')
        self.must_not_finish()

    def replace_snapshot(self, step, result):
        with self.w.db:
            updated = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=?',
                                        (json.dumps(result, ensure_ascii=False), self.job, step))
            self.assertEqual(updated.rowcount, 1)

    def test_changed_cached_read_before_answer(self):
        self.reasoned()
        cached = self.w.milestones(self.job)[1]['result']
        cached['text'] += '\n编号：1111'
        self.replace_snapshot(1, cached)
        self.must_not_finish()

    def test_changed_line_reference_before_answer(self):
        self.reasoned()
        result = self.w.milestones(self.job)[3]['result']
        result['proof56'][0]['lines'][1] = 4  # A different label, while the answer bytes still match.
        self.replace_snapshot(3, result)
        self.must_not_finish()
