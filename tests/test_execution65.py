"""Public Windows Smart regression. All content and databases are temporary."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels


class CompareColumns(TestCase):
    names = ('Lime.md', 'Apple.txt')
    labels = ('座次', '区号', '馆名')
    prompt = '请逐项核对这两份材料中的座次、区号和馆名是否一致。'
    mixed = ('座次：不一致｜区号：一致｜馆名：不一致\n'
             'Lime.md｜0042｜H-5｜星  云\nApple.txt｜42｜H-5｜星 云')
    lines = [[4, 1, 3], [1, 3, 2]]

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.raw = {}
        self.put('Lime.md', '区号：H-5\r\n\r\n馆名：星  云\r\n座次：0042')
        self.put('Apple.txt', '座次：42\n馆名：星 云\n区号：H-5')
        self.put('Unused.txt', '座次：9999\n区号：X-1\n馆名：旁证\nBadge: Decoy')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for name in ('qwen.api', 'reason41.infer', 'holo.vision.request', 'autonomy.plan',
                     'server.PrivateServer.spawn', 'socket.create_connection'):
            trap = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(trap.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.connect()
        self.addCleanup(self.close)

    def put(self, name, text):
        self.raw[name] = text.encode('utf-8-sig')
        (self.root / name).write_bytes(self.raw[name])

    def connect(self):
        self.c = Controller(self.root, self.state, test=True)
        self.w = self.c.w
        self.archive = Archive(self.root, self.state)

    def close(self):
        self.archive.close()
        self.c.close()

    def submit(self, text, names):
        ids, views = [], []
        msg = dict(action='ask', mode='smart', text=text, thread47='', preview=True)
        if names is not None:
            msg['attachments'] = list(names)
        self.archive.ask(self.c, msg, ids.append, self.panels, views.append)
        self.job, = ids
        view, = views
        self.sid = view['id']
        self.assertEqual(view['turns'][0]['ask'], text)
        self.assertFalse(view['sources'])

    def plan(self, text=prompt, labels=labels, *, direct=False, names=names, lang='zh'):
        self.inputs, self.fields, self.question = list(names), list(labels), text
        self.submit(text, None if direct else names)
        job = self.w.job(self.job)
        self.assertEqual(set(job['sources']), set(names))
        self.assertEqual([step['op'] for step in job['steps']], ['read']*len(names)+['reason', 'answer'])
        stage = job['steps'][-2]
        self.assertFalse(stage['output'])
        self.assertEqual(stage['project56'], dict(sources=self.inputs, fields=self.fields,
                         separator='｜', lookup58=True, compare65=lang))
        before = details(self.w, self.job)
        self.assertEqual((before['state'], before['review'], before['answer']), ('planned', '', ''))
        lookup = before['validation55']['lookup58']
        self.assertFalse(lookup['verified'])
        self.assertIs(lookup['compare65'], True)
        self.assertNotIn('compare64', lookup)

    def act(self, action='resume', **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def history(self):
        return self.archive.view(self.w, self.sid)

    def done(self, answer=mixed, lines=lines):
        result = self.act()
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], answer)
        info = result['validation55']['lookup58']
        self.assertTrue(info['verified'] and info['filename'] and info['compare65'])
        self.assertNotIn('compare64', info)
        self.assertEqual((info['columns'], info['files']), (self.fields, len(self.inputs)))
        proof = self.w.milestones(self.job)[len(self.inputs)+1]['result']['proof56']
        self.assertEqual([(p['source'], p['lines']) for p in proof], list(zip(self.inputs, lines)))
        view = self.history()
        self.assertEqual(view['jobs'], [self.job])
        self.assertEqual(view['turns'][0]['ask'], self.question)
        self.assertEqual({f['path'] for f in view['files']}, set(self.inputs))
        self.assertEqual([s['path'] for s in view['sources']], self.inputs)
        for row, source in enumerate(view['sources'], 1):
            self.assertTrue(source['cited'])
            citation = source['project56']
            self.assertEqual((citation['row'], citation['outputRow']), (row, row+1))
            positions = lines[row-1]
            self.assertEqual(citation['fields'], [dict(name=f, line=n) for f, n in zip(self.fields, positions)])
            raw = self.raw[source['path']].decode('utf-8-sig').splitlines()
            self.assertEqual(source['excerpt'], '\n'.join(raw[n-1] for n in positions).strip())
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, self.raw)
        return view['sources']

    def test_picker_preserves_zeros_spaces_and_column_order(self):
        self.plan()
        self.done()

    def test_named_chinese_in_reverse_sort_order(self):
        self.plan('逐项比较「Lime.md」和「Apple.txt」的区号和座次是否一致。', ['区号', '座次'], direct=True)
        self.done('区号：一致｜座次：不一致\nLime.md｜H-5｜0042\nApple.txt｜H-5｜42', [[1, 4], [3, 1]])

    def english(self):
        self.put('Lime.md', 'ROOM ID:   north 7\nBadge: Xb4')
        self.put('Apple.txt', 'badge: xb4\n\nRoom ID: north 7')

    def test_english_field_case_and_value_case_are_separate(self):
        self.english()
        self.plan('Compare each of Room ID and Badge across both documents.', ['Room ID', 'Badge'], lang='en')
        self.done('Room ID: Match｜Badge: Mismatch\nLime.md｜north 7｜Xb4\nApple.txt｜north 7｜xb4',
                  [[1, 2], [3, 1]])

    def test_english_bare_file_names_keep_prompt_and_read_scope(self):
        self.english()
        opened, original = [], Path.open

        def record(path, *args, **kwargs):
            if path.parent == self.root:
                opened.append(path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', record):
            self.plan('Are Badge and Room ID each the same in Lime.md and Apple.txt?',
                      ['Badge', 'Room ID'], direct=True, lang='en')
            result = self.act()
        self.assertEqual(result['answer'],
                         'Badge: Mismatch｜Room ID: Match\nLime.md｜Xb4｜north 7\nApple.txt｜xb4｜north 7')
        self.assertEqual(set(opened), set(self.names))
        self.assertEqual(self.history()['turns'][0]['ask'], self.question)

    def test_three_inputs_check_all_values_not_first_pair(self):
        self.put('Pear.txt', '区号：H-9\n座次：0042')
        self.plan('分别核对三份文件的区号和座次是否相同。', ['区号', '座次'], names=(*self.names, 'Pear.txt'))
        self.done('区号：不一致｜座次：不一致\nLime.md｜H-5｜0042\nApple.txt｜H-5｜42\nPear.txt｜H-9｜0042',
                  [[1, 4], [3, 1], [1, 2]])

    def test_identical_values_still_have_distinct_lines(self):
        self.put('Apple.txt', '座次：0042\n馆名：星  云\n区号：H-5')
        self.plan()
        self.done('座次：一致｜区号：一致｜馆名：一致\nLime.md｜0042｜H-5｜星  云\nApple.txt｜0042｜H-5｜星  云')

    def test_ambiguity_is_bound_to_document_column_and_physical_line(self):
        self.put('Apple.txt', '座次：42\n馆名：星 云\n区号：H-9\n\n区号：H-5')
        self.plan()
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertFalse(paused['validation55']['lookup58']['verified'])
        token = paused['clarify']
        self.close()
        self.connect()
        for wrong in ('第2份第1列取第5行', '第2份第2列取第1行', '第1份第2列取第5行', '区号改成H-5'):
            with self.subTest(reply=wrong), self.assertRaises(ValueError):
                self.act('clarify', text=wrong, ticket=token)
            self.assertEqual(details(self.w, self.job)['clarify'], token)
        self.assertEqual(self.act('clarify', text='第2份第2列取第5行', ticket=token)['state'], 'planned')
        sources = self.done(lines=[[4, 1, 3], [1, 5, 2]])
        self.assertNotIn('H-9', sources[1]['excerpt'])

    def test_unused_duplicate_requires_confirmation_of_one_record(self):
        self.put('Apple.txt', '座次：42\n馆名：星 云\n区号：H-5\n柜号：F\n柜号：G')
        self.plan()
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertEqual(paused['record60']['lines'], [4, 5])
        self.act('clarify', text='第2份确认单条记录', ticket=paused['clarify'])
        sources = self.done()
        self.assertEqual(sources[1]['project56']['record60'], dict(field='柜号', lines=[4, 5]))

    def test_missing_label_cannot_be_completed_from_neighbor(self):
        self.put('Apple.txt', '座次：42\n旧馆名：星 云\n区号：H-5')
        self.plan()
        paused = self.act()
        self.assertEqual(paused['state'], 'paused')
        self.assertIn('Apple.txt', paused['error'])
        self.assertIn('馆名', paused['error'])
        self.assertFalse(paused['validation55']['lookup58']['verified'])
        self.assertFalse(any(x['cited'] for x in self.history()['sources']))

    def test_archive_replay_uses_only_the_verified_snapshot(self):
        self.plan()
        expected = self.done()
        self.close()
        self.put('Lime.md', '座次：5555')
        self.connect()
        with patch.object(Path, 'open', side_effect=AssertionError('history reopened a source')):
            self.assertEqual(self.history()['sources'], expected)
            self.assertEqual(details(self.w, self.job)['answer'], self.mixed)

    def reject(self):
        result = self.act()
        self.assertIn(result['state'], ('paused', 'failed'))
        self.assertTrue(result['error'])
        self.assertFalse(result['validation55']['lookup58']['verified'])
        self.assertFalse(any(x['cited'] for x in self.history()['sources']))
        self.assertNotIn(4, self.w.milestones(self.job))

    def stage(self):
        self.plan()
        for _ in range(3):
            self.act('step')
        result = self.w.milestones(self.job)[3]['result']
        self.assertEqual(result['content'], self.mixed)
        return result

    def update_review(self, result):
        with self.w.db:
            changed = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                                        (json.dumps(result, ensure_ascii=False), self.job))
            self.assertEqual(changed.rowcount, 1)

    def test_changed_file_after_preview(self):
        self.plan()
        self.put('Lime.md', '座次：5555')
        self.reject()

    def test_swapped_columns_in_plan_stop_execution(self):
        self.plan()
        steps = self.w.job(self.job)['steps']
        steps[-2]['project56']['fields'].reverse()
        with self.w.db:
            row = self.w.db.execute('UPDATE workflows SET steps=? WHERE id=?',
                                    (json.dumps(steps, ensure_ascii=False), self.job))
            self.assertEqual(row.rowcount, 1)
        self.reject()

    def test_reordered_proof_with_unchanged_answer_is_rejected(self):
        result = self.stage()
        result['proof56'][0]['lines'] = [1, 4, 3]
        self.update_review(result)
        self.reject()

    def test_single_flipped_column_verdict_is_rejected(self):
        result = self.stage()
        result['content'] = self.mixed.replace('区号：一致', '区号：不一致')
        self.update_review(result)
        self.reject()

    def test_damaged_history_loses_citations(self):
        self.plan()
        self.done()
        result = self.w.milestones(self.job)[3]['result']
        result['proof56'][1]['lines'] = [1, 3, 3]
        self.update_review(result)
        self.assertFalse(details(self.w, self.job)['validation55']['lookup58']['verified'])
        self.assertFalse(any(s.get('project56') or s['cited'] for s in self.history()['sources']))

    def blocked(self, *texts, selected=names):
        with patch('workspace40.digest', side_effect=AssertionError('read before clarification')) as digest:
            for text in texts:
                with self.subTest(text=text), self.assertRaises(ValueError):
                    self.submit(text, selected)
            digest.assert_not_called()
        self.assertFalse(self.w.db.execute('SELECT id FROM workflows').fetchall())
        self.assertFalse(self.archive.index()['items'])

    def test_count_and_permission_conflicts(self):
        self.blocked('逐项核对三份材料中的座次和馆名是否一致。', '先问我再读取，逐项比较区号和馆名是否一致。')
        self.blocked(self.prompt, selected=None)

    def test_unsupported_transform_or_extra_action_cannot_be_ignored(self):
        self.blocked('忽略大小写后逐项比较区号和座次是否一致。',
                     '逐项核对区号和座次是否一致，然后发给同事。',
                     'Are Badge and Room ID each the same after stripping leading zeros?')

    def test_legacy_single_comparison_keeps_its_original_verdict(self):
        self.submit('区号一致吗？', self.names)
        spec = self.w.job(self.job)['steps'][-2]['project56']
        self.assertEqual(spec['compare64'], 'zh')
        self.assertNotIn('compare65', spec)
        result = self.act()
        self.assertEqual(result['answer'], '一致\nLime.md｜H-5\nApple.txt｜H-5')
        self.assertNotIn('compare65', result['validation55']['lookup58'])
