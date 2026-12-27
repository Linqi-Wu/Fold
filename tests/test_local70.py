"""Offline preview lifecycle on a disposable controller and archive."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
from center_core import Controller, details
from conversations47 import Archive
from local70 import Local


class FirstUse(TestCase):
    def setUp(self):
        work = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = work/'Workspace'
        self.home.mkdir()
        self.output = self.home/'Note.txt'
        (self.home/'unused.txt').write_bytes(b'not a source')
        for function in ('qwen.api','holo.vision.request','socket.create_connection','autonomy.plan',
                         'workflow.Agent.execute','workflow.render','grounding.confirm_new_document',
                         'workspace40.digest','center_core.Controller.perform'):
            trap = self.enterContext(patch(function,side_effect=AssertionError(function)))
            self.addCleanup(trap.assert_not_called)
        self.c = Controller(self.home,work/'State',test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.a = Archive(self.home,work/'State')
        self.addCleanup(self.a.close)
        self.local = Local(self.c,self.a)
        self.focus,self.history=[],[]

    def ask(self, text, chat='', **kwargs):
        message = dict(action='ask',mode='smart',thread47=chat,preview=False,text=text,
                       origin47=0,git47=None,temporary47=False,request61=2)
        with patch.object(Path,'iterdir',side_effect=AssertionError('scanned workspace')):
            self.local.handle(dict(message,**kwargs),self.focus.append,self.history.append)

    def detail(self, job):
        item = details(self.w,job)
        self.local.decorate(item)
        return item

    def create(self):
        self.ask('Save "Blue 007" as "Note.txt".')
        job = self.focus[-1]
        review = self.detail(job)
        self.assertEqual(review['review'],'pending')
        self.assertTrue(review['local70'])
        self.assertEqual(review['literal68'],dict(target='Note.txt',text='Blue 007'))
        self.assertFalse(self.output.exists())
        self.assertEqual(self.history[-1]['jobs'],[job])
        self.assertFalse(self.w.milestones(job))
        return dict(id=job,ticket=review['ticket'],action='approve',hold=False)

    def act(self, message, **kwargs):
        self.local.handle(dict(message,**kwargs),self.focus.append,self.history.append)

    def test_exact_write_and_replay(self):
        msg=self.create()
        self.act(msg)
        self.assertEqual(self.output.read_bytes(),b'Blue 007')
        final=self.detail(msg['id'])
        self.assertEqual(final['state'],'done')
        self.assertFalse(final['local70'])
        self.assertEqual(final['ticket'],'')
        self.assertEqual(self.history[-1]['files'],[dict(kind='output',path='Note.txt')])
        with self.assertRaises(ValueError):self.act(msg)

    def test_rejection(self):
        msg=self.create()
        self.act(msg,action='reject')
        with self.assertRaises(ValueError):self.act(msg)
        self.assertEqual(self.detail(msg['id'])['review'],'rejected')
        self.assertFalse(self.output.exists())

    def test_stored_digest_is_not_a_client_approval(self):
        msg=self.create()
        scope=approvals.ticket(self.w.job(msg['id']))
        self.assertNotEqual(scope,msg['ticket'])
        with self.assertRaises(ValueError):self.act(msg,ticket=scope)
        self.assertFalse(self.output.exists())
        self.act(msg)
        self.assertEqual(self.output.read_bytes(),b'Blue 007')

    def test_repeated_request_has_independent_ticket(self):
        first=self.create()
        second=self.create()
        self.assertNotEqual(first['ticket'],second['ticket'])
        self.assertFalse(self.detail(first['id'])['local70'])
        with self.assertRaises(ValueError):self.act(first)
        with self.assertRaises(ValueError):self.act(second,ticket=first['ticket'])
        self.assertFalse(self.output.exists())

    def test_disconnected_preview(self):
        with self.assertRaises(RuntimeError):
            self.local.handle(dict(action='ask',mode='smart',text='Save "OK" as Note.txt.',thread47=''),
                              self.focus.append,lambda _: (_ for _ in ()).throw(RuntimeError('disconnected')))
        self.assertIsNone(self.local.preview)
        self.assertFalse(self.output.exists())

    def test_model_change_revokes_preview_and_pending_text(self):
        msg=self.create()
        self.local.clear()
        with self.assertRaises(ValueError):self.act(msg)
        self.ask('把上面那段话保存为Note.txt。')
        chat=self.history[-1]['id']
        self.local.clear()
        with self.assertRaises(ValueError):self.ask('正文是「蓝色」。',chat)
        self.assertFalse(self.output.exists())

    def test_new_process_cannot_reuse_ticket(self):
        msg=self.create()
        self.local=Local(self.c,self.a)
        with self.assertRaises(ValueError):self.act(msg)
        self.assertFalse(self.detail(msg['id'])['local70'])
        self.assertFalse(self.output.exists())

    def test_supplement_and_crlf(self):
        self.ask('把上面那段话保存为Note.txt。')
        self.assertFalse(self.focus)
        chat=self.history[-1]['id']
        self.ask('正文是「甲  \r\n03」。',chat)
        proof=self.detail(self.focus[-1])
        self.assertTrue(proof['local70'])
        self.assertFalse(self.output.exists())
        self.act(dict(action='approve',id=proof['id'],ticket=proof['ticket']))
        self.assertEqual(self.output.read_text('utf8'),'甲  \n03')
        self.assertEqual(self.history[-1]['id'],chat)

    def test_context_reference_cancel_and_invalid_reply(self):
        for text in ('Cancel this save.', 'Use the other one.'):
            self.ask('Save the previous message as Note.txt.')
            sid=self.history[-1]['id']
            if text.startswith('Cancel'):
                self.ask(text,sid)
            else:
                with self.assertRaises(ValueError):self.ask(text,sid)
            with self.assertRaises(ValueError):self.ask('The text is "ABC".',sid)
        self.assertFalse(self.focus)

    def test_foreign_chat_cannot_supply(self):
        other=self.a.append('','other',reply='ok')
        self.ask('Save the previous message as Note.txt.')
        with self.assertRaises(ValueError):self.ask('The text is "ABC".',other)
        self.assertFalse(self.focus)

    def test_no_general_route(self):
        for text,extra in (('Open a browser.',{}),('Read unused.txt.',{}),
                            ('保存这些内容。',{}),('Save "OK" as Note.txt.',{'mode':'chat'}),
                            ('Save "OK" as Note.txt.',{'attachments':['unused.txt']})):
            with self.subTest(text=text),self.assertRaises(ValueError):self.ask(text,**extra)
        self.assertEqual(self.focus,[])
        self.assertFalse(self.output.exists())

    def test_no_hold_without_models(self):
        with self.assertRaises(ValueError):self.act(self.create(),hold=True)
        self.assertFalse(self.output.exists())

    def test_job_changed(self):
        msg=self.create()
        with self.w.db:
            self.w.db.execute('update workflows set sources=? where id=?',('{"unused.txt":"1"}',msg['id']))
        with self.assertRaises(ValueError):self.act(msg)
        self.assertFalse(self.output.exists())

    def test_recheck_inside_resume_lock(self):
        msg=self.create()
        ticket=approvals.ticket(self.w.job(msg['id']))
        approvals.decide(self.w,msg['id'],ticket,True)
        with self.w.db:
            self.w.db.execute('update workflows set steps=? where id=?',('[{"op":"read","path":"unused.txt"}]',msg['id']))
        with self.assertRaises(ValueError):self.w.resume(msg['id'],literal_ticket=ticket)
        self.assertFalse(self.w.milestones(msg['id']))
        self.assertFalse(self.output.exists())

    def test_no_historical_job_or_file_replacement(self):
        old=self.w.submit('Save "Old" as old.txt.',literal=True)
        msg=self.create()
        self.assertFalse(self.detail(old)['local70'])
        with self.assertRaises(ValueError):self.act(msg,id=old)
        self.output.write_bytes(b'other')
        try:self.act(msg)
        except ValueError:pass
        self.assertEqual(self.output.read_bytes(),b'other')
        self.assertNotEqual(self.detail(msg['id'])['state'],'done')
        self.assertFalse((self.home/'old.txt').exists())
