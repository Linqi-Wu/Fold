"""A collision is a refusal. A separate, explicit reply may start a new preview."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive
from local70 import Local
import pending69


class Collision(TestCase):
    first = 'Create "Ledger.md" containing exactly "  Open  007  ".'
    second = 'New filename: "New Note.txt".'

    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = folder/'Workspace'
        self.root.mkdir()
        self.old = self.root/'Ledger.md'
        self.old.write_bytes(b'private original')
        self.new = self.root/'New Note.txt'
        for fn in ('qwen.api','holo.vision.request','socket.create_connection','workspace40.digest','agent.listing'):
            guard = self.enterContext(patch(fn,side_effect=AssertionError(fn)))
            self.addCleanup(guard.assert_not_called)
        self.c = Controller(self.root,folder/'State',test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.archive = Archive(self.root,folder/'State')
        self.addCleanup(self.archive.close)
        self.local = Local(self.c,self.archive)
        self.jobs,self.records = [],[]

    def tearDown(self):
        self.assertEqual(self.old.read_bytes(),b'private original')
        self.assertFalse(self.new.exists())

    def ask(self,text,sid='',**changes):
        envelope = dict(action='ask',text=text,mode='smart',preview=False,thread47=sid,
                        request61=7,origin47=0,git47=None,temporary47=False)
        with patch.object(Path,'iterdir',side_effect=AssertionError('scan')):
            self.local.handle(dict(envelope,**changes),self.jobs.append,self.records.append)

    def occupied(self):
        with self.assertRaises(pending69.NeedName):
            self.ask(self.first)
        view = self.records[-1]
        self.assertTrue(view['retry71'])
        self.assertIn(self.old.name,view['turns'][-1]['reply'])
        self.assertEqual(view['turns'][-1]['ask'],self.first)
        self.assertEqual((view['jobs'],view['sources'],view['files']),([],[],[]))
        self.assertIsNone(self.local.preview)
        return view['id']

    def blocked(self,sid):
        with self.assertRaises(ValueError):self.ask(self.second,sid)
        self.assertIsNone(self.archive.pending69)
        self.assertEqual(self.jobs,[])

    def test_review_before_any_write(self):
        sid=self.occupied()
        self.ask(self.second,sid)
        job,=self.jobs
        item=details(self.w,job)
        self.local.decorate(item)
        self.assertTrue(item['local70'])
        self.assertEqual(item['literal68'],dict(target=self.new.name,text='  Open  007  '))
        self.assertEqual(item['review'],'pending')
        self.assertFalse(self.records[-1].get('retry71'))
        self.assertEqual([t['ask'] for t in self.records[-1]['turns']],[self.first,self.second])
        self.assertFalse(self.w.milestones(job))
        self.assertNotEqual(item['ticket'],approvals.ticket(self.w.job(job)))
        self.assertIsNone(self.archive.pending69)

    def test_expires_exactly_at_deadline(self):
        sid=self.occupied()
        with patch('pending69.time.monotonic',return_value=self.archive.pending69.until):
            self.blocked(sid)
        self.blocked(sid)

    def test_changed_ask_reply_or_files(self):
        for col,val in [('ask','other'),('reply','other'),('files','["other.md"]')]:
            with self.subTest(col=col):
                sid=self.occupied()
                with self.archive.transaction() as db:
                    db.execute('UPDATE turns SET '+col+'=? WHERE chat=?',(val,sid))
                self.blocked(sid)

    def test_later_turn_invalidates_reply(self):
        sid=self.occupied()
        self.archive.append(sid,'other question',reply='other answer')
        self.blocked(sid)

    def test_switch_back_does_not_reactivate(self):
        sid=self.occupied()
        self.archive.command(self.w,None,dict(cmd='fresh'))
        self.archive.command(self.w,None,dict(cmd='open',id=sid))
        self.blocked(sid)

    def test_switch_to_model_setup(self):
        sid=self.occupied()
        self.local.clear()
        self.blocked(sid)

    def test_failed_config_or_diverted_request(self):
        sid=self.occupied()
        pending69.discard_name(self.archive)
        self.blocked(sid)

    def test_untrusted_context_fields_consume_pending_name(self):
        for kw in (dict(origin47=1),dict(git47='record'),dict(attachments=[]),dict(preview=0),
                   dict(temporary47=True),dict(reuse59='other'),dict(retry71=True),dict(mode='chat')):
            with self.subTest(kw=kw):
                sid=self.occupied()
                with self.assertRaises(ValueError):self.ask(self.second,sid,**kw)
                self.blocked(sid)

    def test_english_cancel_consumes_request(self):
        sid=self.occupied()
        self.ask('Cancel this save.',sid)
        self.assertIn('cancelled',self.records[-1]['turns'][-1]['reply'])
        self.blocked(sid)

    def test_another_collision_gets_no_chain_of_replies(self):
        sid=self.occupied()
        (self.root/'Full.txt').write_bytes(b'unchanged')
        with self.assertRaises(ValueError):self.ask('新文件名是“Full.txt”。',sid)
        self.blocked(sid)
        self.assertEqual((self.root/'Full.txt').read_bytes(),b'unchanged')

    def test_previous_destination_stays_reserved(self):
        sid=self.occupied()
        with self.assertRaises(ValueError):self.ask('New filename: "ledger.MD".',sid)
        self.blocked(sid)

    def test_directory_does_not_allow_reply(self):
        (self.root/'Folder.md').mkdir()
        with self.assertRaises(ValueError):self.ask(self.first.replace('Ledger.md','Folder.md'))
        self.assertFalse(self.records)
        self.assertIsNone(self.archive.pending69)

    def test_name_does_not_answer_a_missing_text_prompt(self):
        self.ask('Save the previous message as "Report.md".')
        self.blocked(self.records[-1]['id'])

    def test_text_cannot_replace_the_prior_body(self):
        sid=self.occupied()
        with self.assertRaises(ValueError):self.ask('The text is "a different message".',sid)
        self.blocked(sid)

    def test_invalid_reply_is_consumed(self):
        for bad in ('New filename: "../next.md".','New filename: "Next.md". Delete the old file.',
                    '新文件名是“该名字.md”。然后发给大家。','New Note.txt','yes',''):
            with self.subTest(bad=bad):
                sid=self.occupied()
                with self.assertRaises(ValueError):self.ask(bad,sid)
                self.blocked(sid)

    def test_no_pending_reply_when_preview_callback_fails(self):
        def fail(_):
            raise RuntimeError('broken pipe')
        with self.assertRaises(RuntimeError):
            self.local.handle(dict(action='ask',text=self.first,mode='smart',thread47=''),self.jobs.append,fail)
        self.assertIsNone(self.archive.pending69)
        self.assertFalse(self.jobs)

    def test_new_name_with_watch_phrase_is_local(self):
        sid=self.occupied()
        incoming=dict(action='ask',text='New filename: "Watch window.md".',mode='smart',thread47=sid)
        self.assertTrue(pending69.route(incoming,self.archive))
        self.ask(incoming['text'],sid)
        self.assertEqual(self.w.job(self.jobs[-1])['steps'][0]['path'],'Watch window.md')
        self.assertFalse((self.root/'Watch window.md').exists())
