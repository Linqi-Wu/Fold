"""Synthetic two-turn attachment workflows through the local Archive and Controller."""
from contextlib import ExitStack, closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import qwen


class Followups(TestCase):
    first = '每个站点的负责人是谁？'
    follow = '刚才那几份里的编号呢？'
    names = ['West.md', 'East.txt']

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base / 'Workspace', base / 'State'
        self.root.mkdir()
        self.west, self.east = [self.root / name for name in self.names]
        self.west.write_bytes('编号：0042\r\n站点：春台\r\n\r\n负责人：夏溪'.encode('utf-8-sig'))
        self.east.write_text('站点：月湖\n负责人：周吉\n原编号：9876\n编号：0016', encoding='utf8')
        self.extra = self.root / 'North.txt'
        self.extra.write_text('站点：青田\n编号：0145\n负责人：池原', encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for key in ('qwen.api', 'holo.vision.request', 'server.PrivateServer.spawn', 'socket.create_connection'):
            blocked = self.enterContext(patch(key, side_effect=AssertionError(key)))
            self.addCleanup(blocked.assert_not_called)
        self.session = self.enterContext(ExitStack())
        self.restart()

    def restart(self):
        self.session.close()
        self.c = self.session.enter_context(closing(Controller(self.root, self.state, test=True)))
        self.w = self.c.w
        self.a = self.session.enter_context(closing(Archive(self.root, self.state)))
        self.panel = LinkedPanels(self.root, None)

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def ask(self, question, names, sid='', **options):
        jobs, updates = [], []
        self.a.ask(self.c, dict(action='ask', mode='smart', text=question, thread47=sid,
                   attachments=names.copy(), preview=True, **options), jobs.append, self.panel, updates.append)
        job, = jobs
        view, = updates
        self.sid = view['id']
        self.assertEqual(view['turns'][-1]['ask'], question)
        self.assertEqual(view['turns'][-1]['job'], job)
        self.assertFalse(view.get('reuse59'))
        scope = approvals.scope(self.w.job(job))
        self.assertEqual(scope['outputs'], [])
        self.assertEqual(scope['input'], sorted(['read', name] for name in names))
        self.assertEqual(set(scope['sources']), set(names))
        return job

    def resume(self, job):
        self.c.perform(dict(action='resume', id=job), self.assertIsNotNone)
        return details(self.w, job)

    def view(self):
        return self.a.view(self.w, self.sid)

    def start(self, names=None):
        self.before = self.snapshot()
        self.prior = self.ask(self.first, names or self.names)
        done = self.resume(self.prior)
        self.assertEqual(done['state'], 'done', done['error'])
        self.assertEqual(self.snapshot(), self.before)
        view = self.view()
        self.offer = view['reuse59']
        self.assertEqual(self.offer['names'], names or self.names)
        self.assertEqual(self.offer['turn'], view['turns'][-1]['seq'])
        self.assertTrue(self.offer['token'])
        self.assertEqual([s['path'] for s in view['sources'] if s['cited']], names or self.names)

    def followup(self, names=None, text=None):
        return self.ask(text or self.follow, names or self.names, self.sid, reuse59=self.offer['token'])

    def reject(self, *, bare=False, **options):
        request = dict(action='ask', thread47=self.sid, text=self.follow, mode='smart')
        if not bare:
            request.update(reuse59=self.offer['token'], attachments=self.names.copy())
        request.update(options)
        turns = self.a.db.execute('SELECT COUNT(*) FROM turns').fetchone()[0]
        jobs = self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone()[0]
        with self.assertRaises(ValueError):
            self.a.ask(self.c, request, self.fail, self.panel, self.fail)
        self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone()[0], jobs)
        self.assertEqual(self.a.db.execute('SELECT COUNT(*) FROM turns').fetchone()[0], turns)

    def test_restart_then_read_original_lines(self):
        self.start()
        self.restart()
        self.offer = self.view()['reuse59']
        job = self.followup()
        self.restart()
        result = self.resume(job)
        self.assertEqual(result['state'], 'done', result['error'])
        self.assertEqual(result['answer'], 'West.md｜0042\nEast.txt｜0016')
        self.assertEqual(result['validation55']['reuse59'],dict(job=self.prior,filename=True))
        view = self.view()
        self.assertEqual(view['jobs'], [self.prior, job])
        sources = [s for s in view['sources'] if s['job'] == job]
        self.assertEqual([s['path'] for s in sources if s['cited']], self.names)
        self.assertEqual([s['excerpt'] for s in sources], ['编号：0042', '编号：0016'])
        self.assertEqual([s['project56']['fields'][0]['line'] for s in sources], [1, 4])
        self.assertNotEqual(self.offer['token'], view['reuse59']['token'])
        self.reject()  # A once-valid ticket cannot silently target the new turn.
        self.assertEqual(self.snapshot(), self.before)

    def test_removing_middle_does_not_reopen_it_or_offer_it_next_time(self):
        self.start([self.west.name, self.extra.name, self.east.name])
        original, accesses = Path.open, []

        def watch(path, *args, **kwargs):
            if path.parent == self.root:
                accesses.append(path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, 'open', watch):
            done = self.resume(self.followup())
            view = self.view()
        self.assertEqual(set(accesses), set(self.names))
        self.assertEqual(done['answer'], 'West.md｜0042\nEast.txt｜0016')
        self.assertEqual(view['reuse59']['names'], self.names)
        self.assertEqual(self.snapshot(), self.before)

    def test_english_id_excludes_old_and_related_labels(self):
        self.west.write_bytes(b'Station: Brook\nLead: Lou\nOld ID: 8877\nid: 0001')
        self.east.write_bytes(b'ID: 0002\nLead: Lee\nStation: Cove')
        self.first = 'Who is the lead for each station?'
        self.start()
        job = self.followup(text='What about the ID?')
        self.assertEqual(self.resume(job)['answer'], 'West.md｜0001\nEast.txt｜0002')
        self.assertEqual(self.snapshot(), self.before)

    def test_multi_column_request_after_single_field_followup(self):
        self.start()
        one = self.followup()
        self.assertEqual(self.resume(one)['state'], 'done')
        self.offer = self.view()['reuse59']
        two = self.followup(text='分别列出每份文件的编号和负责人。')
        detail = self.resume(two)
        self.assertEqual(detail['answer'], '0042｜夏溪\n0016｜周吉')
        self.assertEqual(detail['validation55']['reuse59'],dict(job=one,filename=False))
        self.assertEqual(self.snapshot(), self.before)

    def test_unsupported_or_contextual_writes_never_fall_back(self):
        self.start()
        with patch('workspace40.digest') as digest, patch('agent.listing') as listing:
            self.reject(text='把上轮那几份的编号另存为“导出.txt”。', bare=True)
            self.reject(text='Save the previous files as “Report.txt”.', bare=True)
            self.reject(text='按编号排序，选出前三个站点。')
            self.reject(text='What about their IDs? Then send them to the team.')
            self.reject(text='What about the ID for those three files?')
            digest.assert_not_called()
            listing.assert_not_called()
        self.assertEqual(self.snapshot(), self.before)

    def test_same_conflict_requires_fresh_line_choice(self):
        self.east.write_text('站点：月湖\n编号：0016\n\n编号：0090', encoding='utf8')
        before = self.snapshot()
        prior = self.ask('分别列出每份文件的站点和编号。', self.names)
        first = self.resume(prior)
        self.assertEqual(first['state'], 'paused')
        self.assertFalse(self.view().get('reuse59'))
        self.c.perform(dict(action='clarify', id=prior, ticket=first['clarify'],
                            text='第2份第2列取第4行'), self.assertIsNotNone)
        self.assertEqual(self.resume(prior)['answer'], '春台｜0042\n月湖｜0090')
        self.offer = self.view()['reuse59']
        job = self.followup()
        second = self.resume(job)
        self.assertEqual(second['state'], 'paused')
        self.assertNotEqual(first['clarify'], second['clarify'])
        self.assertFalse(self.view().get('reuse59'))
        with self.assertRaises(ValueError):
            self.c.perform(dict(action='clarify', id=job, ticket=first['clarify'],
                                text='第2份第1列取第2行'), self.fail)
        self.c.perform(dict(action='clarify', id=job, ticket=second['clarify'],
                            text='第2份第1列取第2行'), self.assertIsNotNone)
        self.assertEqual(self.resume(job)['answer'], 'West.md｜0042\nEast.txt｜0016')
        refs = [s for s in self.view()['sources'] if s['path'] == self.east.name and s['cited']]
        self.assertEqual([s['excerpt'] for s in refs], ['站点：月湖\n编号：0090', '编号：0016'])
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_unrequested_key_stops_before_offer(self):
        self.east.write_text('站点：月湖\n负责人：周吉\n编号：0016\n编号：0090', encoding='utf8')
        prior = self.ask(self.first, self.names)
        self.assertEqual(self.resume(prior)['state'], 'paused')
        self.assertFalse(self.view().get('reuse59'))

    def test_no_selection_stops_before_listing_or_chat(self):
        self.start()
        with patch('agent.listing', side_effect=AssertionError('listed')) as listing, \
                patch('workspace40.select', side_effect=AssertionError('searched')) as select, \
                patch.object(self.c, 'chat', side_effect=AssertionError('chat')) as chat:
            for text in (self.follow, 'What about the ID?'):
                with self.subTest(text=text):
                    self.reject(bare=True, text=text)
            listing.assert_not_called()
            select.assert_not_called()
            chat.assert_not_called()

    def test_changed_source_cannot_reuse_or_rewrite_history(self):
        self.start()
        saved = self.view()['sources']
        self.east.write_text('站点：不同\n负责人：新值\n编号：0023', encoding='utf8')
        before = self.snapshot()
        self.reject()
        self.assertEqual(self.view()['sources'], saved)
        self.assertEqual(self.snapshot(), before)

    def test_changed_after_preview_stops_delivery(self):
        self.start()
        job = self.followup()
        self.west.write_bytes(b'changed after preview')
        done = self.resume(job)
        self.assertIn(done['state'], ('paused', 'failed'))
        self.assertFalse(done['answer'])
        self.assertFalse(self.view().get('reuse59'))

    def test_wrong_ticket_and_direct_controller_entry(self):
        self.start()
        token = self.offer['token']
        bad = ('0' if token[0] != '0' else '1') + token[1:]
        with patch('workspace40.digest') as digest:
            self.reject(reuse59=bad)
            with self.assertRaises(ValueError):
                self.c.perform(dict(action='ask', mode='smart', attachments=self.names.copy(),
                                    text=self.follow, thread47=self.sid, reuse59=token), self.fail)
            digest.assert_not_called()

    def test_modified_line_proof_invalidates_old_offer(self):
        self.start()
        third = self.w.milestones(self.prior)[3]['result']
        third['proof56'][0]['lines'][0] = 1  # a valid line, but for a different field
        with self.w.db:
            update = self.w.db.execute('UPDATE milestones SET result=? WHERE job=? AND seq=3',
                                       (json.dumps(third, ensure_ascii=False), self.prior))
            self.assertEqual(update.rowcount, 1)
        with patch('workspace40.digest') as digest:
            self.assertFalse(self.view().get('reuse59'))
            self.reject()
            digest.assert_not_called()

    def test_cross_thread_same_inputs_and_paused_memory(self):
        self.start()
        previous = self.sid
        other = self.ask(self.first, self.names)
        self.assertEqual(self.resume(other)['state'], 'done')
        self.assertNotEqual(self.sid, previous)
        self.reject()
        self.sid = previous
        self.a.memory.command(previous, 'pause48', dict(value=True))
        self.assertFalse(self.view().get('reuse59'))
        self.reject()

    def test_only_removals_no_expansion_or_writes(self):
        self.start()
        with patch('workspace40.digest') as digest:
            for selected in (self.names[::-1], self.names[:1], self.names + [self.extra.name],
                             [self.names[0], self.extra.name]):
                with self.subTest(names=selected):
                    self.reject(attachments=selected)
            self.reject(text='新建“结果.txt”。每份文件一行，按附件顺序，每行格式为「站点｜编号」。')
            self.reject(text='不要读取第一份。编号呢？')
            digest.assert_not_called()
        self.assertEqual(self.snapshot(), self.before)
