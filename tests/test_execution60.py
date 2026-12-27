"""One-record clarifications on synthetic, local Archive/Controller workflows."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details, row_state
from conversations47 import Archive, LinkedPanels
import qwen


class RecordConfirmation(TestCase):
    names = ['Z.md', 'A.txt']
    question = '每个站点的负责人是谁？'
    confirm = '第2份确认单条记录'
    template = '直接回复。按文件提及顺序，每个文件一行，每行格式为「站点｜负责人」，只写原值，不加标题。'
    proof = dict(field='编号', lines=[1, 5])

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base / 'Workspace'
        self.root.mkdir()
        self.z, self.a = [self.root / n for n in self.names]
        self.z.write_text('站点：高岸\n编号：0041\n负责人：秋雨', encoding='utf8')
        self.a.write_bytes('编号：0061\r\n站点：春河\r\n\r\n负责人：林辰\r\n编号：0095'.encode('utf-8-sig'))
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'holo.vision.request', 'server.PrivateServer.spawn', 'socket.create_connection'):
            mock = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(mock.assert_not_called)
        self.c = Controller(self.root, base / 'State', test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.archive = Archive(self.root, base / 'State')
        self.addCleanup(self.archive.close)
        self.panels = LinkedPanels(self.root, None)

    def ask(self, text, **options):
        jobs, views = [], []
        self.archive.ask(self.c, dict(action='ask', mode='smart', preview=True, text=text,
                         attachments=self.names.copy(), **options), jobs.append, self.panels, views.append)
        self.job, = jobs
        self.sid = views[0]['id']
        ticket = row_state(self.w, self.job)['ticket']
        return self.act('approve', ticket=ticket) if ticket else self.act('resume')

    def act(self, action, **opts):
        self.c.perform(dict(action=action, id=self.job, **opts), self.assertIsNotNone)
        return details(self.w, self.job)

    def view(self):
        return self.archive.view(self.w, self.sid)

    def pending(self):
        paused = self.ask(self.question)
        self.assertEqual(paused['state'], 'paused')
        self.assertEqual(paused['record60'], dict(row=2, source=self.a.name, **self.proof))
        self.assertFalse(self.view().get('reuse59'))
        self.assertTrue(paused['clarify'])
        return paused['clarify']

    def complete(self):
        self.act('clarify', text=self.confirm, ticket=self.pending())
        done = self.act('resume')
        self.assertEqual(done['state'], 'done', done['error'])
        self.assertEqual(done['answer'], '高岸｜秋雨\n春河｜林辰')
        self.assertNotIn('record60', done)

    def test_confirmation_proof_and_offline_history(self):
        self.complete()
        proof = self.w.milestones(self.job)[3]['result']['proof56']
        self.assertEqual(proof, [dict(source='Z.md', lines=[1, 3]),
                                 dict(source='A.txt', lines=[2, 4], record60=self.proof)])
        self.a.write_bytes(b'changed after completion')
        with patch.object(Path, 'open', side_effect=AssertionError('history read a file')):
            view = self.view()
        self.assertEqual(view['sources'][1]['project56']['record60'], self.proof)
        self.assertEqual(view['sources'][1]['excerpt'], '站点：春河\n负责人：林辰')
        self.assertNotIn('record60', view['sources'][0]['project56'])

    def test_bad_amendments_preserve_challenge(self):
        token = self.pending()
        for reply in ('好', '第1份确认单条记录', self.confirm + '并新建结果.txt', self.confirm + '改成张三',
                      '第2份第2列取第5行'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.act('clarify', text=reply, ticket=token)
            self.assertEqual(details(self.w, self.job)['clarify'], token)
        self.act('clarify', text='File 2 confirm one record', ticket=token)
        with self.assertRaises(ValueError):
            self.act('clarify', text=self.confirm, ticket=token)
        self.assertEqual(self.act('resume')['state'], 'done')
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), sorted(self.names))

    def test_changed_original_blocks_confirmation(self):
        token = self.pending()
        self.a.write_bytes(self.a.read_bytes().replace(b'0061', b'0033'))
        with self.assertRaises(ValueError):
            self.act('clarify', text=self.confirm, ticket=token)
        self.assertFalse(self.view().get('reuse59'))

    def test_reused_field_needs_a_new_line_choice(self):
        self.complete()
        token = self.view()['reuse59']['token']
        paused = self.ask('刚才那几份里的编号呢？', thread47=self.sid, reuse59=token)
        self.assertEqual(paused['state'], 'paused')
        self.assertNotIn('record60', paused)
        with self.assertRaises(ValueError):
            self.act('clarify', text=self.confirm, ticket=paused['clarify'])
        self.act('clarify', text='第2份第1列取第5行', ticket=paused['clarify'])
        self.assertEqual(self.act('resume')['answer'], 'Z.md｜0041\nA.txt｜0095')
        self.assertEqual(self.w.milestones(self.job)[3]['result']['proof56'][1],
                         dict(source='A.txt', lines=[5]))

    def test_forged_record_proof_revokes_offer(self):
        self.complete()
        token = self.view()['reuse59']['token']
        result = self.w.milestones(self.job)[3]['result']
        result['proof56'][1]['record60']['lines'] = [1, 4]
        with self.w.db:
            self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                              (json.dumps(result, ensure_ascii=False), self.job))
        self.assertFalse(self.view().get('reuse59'))
        self.assertFalse(any(s['cited'] for s in self.view()['sources']))
        with self.assertRaises(ValueError):
            self.ask('编号呢？', thread47=self.sid, reuse59=token)

    def blocked(self, text):
        paused = self.ask(text)
        self.assertEqual(paused['state'], 'paused', paused['error'])
        self.assertFalse(paused.get('clarify') or paused.get('record60') or self.view().get('reuse59'))
        with self.assertRaises(ValueError):
            self.act('clarify', ticket='', text=self.confirm)

    def test_repeated_unused_labels_in_two_files(self):
        self.z.write_bytes(self.z.read_bytes() + '\n编号：0049'.encode())
        self.blocked(self.question)

    def test_requested_and_unused_collisions_in_different_files(self):
        self.z.write_bytes(self.z.read_bytes() + '\n负责人：蓝月'.encode())
        self.blocked(self.question)

    def test_explicit_template_never_accepts_record_confirmation(self):
        self.blocked(self.template)

    def test_even_approved_write_cannot_skip_a_duplicate(self):
        self.blocked(self.template.replace('直接回复', '新建“结果.txt”'))
        self.assertEqual(row_state(self.w, self.job)['review'], 'approved')
        self.assertFalse((self.root / '结果.txt').exists())
