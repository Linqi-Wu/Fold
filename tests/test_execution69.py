"""Conversation-local requests for exact text. Offline, isolated and approval-gated."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import pending69


class SupplyTurn(TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = tmp/'Workspace'
        self.home.mkdir()
        self.state = tmp/'State'
        self.file = self.home/'A.txt'
        (self.home/'Records.txt').write_bytes(b'not authorized')
        for name in ('qwen.api', 'holo.vision.request', 'socket.create_connection', 'autonomy.plan',
                     'workflow.Agent.execute', 'workspace40.digest', 'workflow.render'):
            trap = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(trap.assert_not_called)
        self.c = Controller(self.home,self.state,test=True)
        self.addCleanup(self.c.close)
        self.a = Archive(self.home,self.state)
        self.addCleanup(self.a.close)
        self.panels = LinkedPanels(self.home,None)
        self.ids,self.updates=[],[]
        self.sid = ''

    def ask(self, question, **extras):
        cmd = dict(action='ask', text=question, thread47=self.sid, preview=False, mode='smart')
        cmd.update(extras)
        with patch.object(Path,'iterdir',side_effect=AssertionError('no workspace scan')):
            self.a.ask(self.c,cmd,self.ids.append,self.panels,self.updates.append)

    def begin(self, request='把上面的回复保存为“A.txt”。'):
        with self.assertRaises(pending69.NeedText):
            self.ask(request)
        self.sid = self.updates[-1]['id']
        self.assertFalse(self.ids)
        self.assertFalse(self.file.exists())
        self.assertIn('A.txt',self.updates[-1]['turns'][-1]['reply'])

    def stop(self, question='正文是“另一句”。', **extras):
        with self.assertRaises(ValueError):
            self.ask(question, **extras)
        self.assertFalse(self.ids)
        self.assertFalse(self.file.exists())

    def test_disabled_preview_is_not_an_approval(self):
        self.begin()
        self.ask('正文是“  001\r\ntwo\t ”。')
        job, = self.ids
        d=details(self.c.w,job)
        self.assertEqual(d['review'],'pending')
        self.assertEqual(d['literal68'],dict(target='A.txt',text='  001\ntwo\t '))
        self.assertFalse(self.file.exists())
        self.assertIsNone(self.a.pending69)
        self.c.perform(dict(action='approve',id=job,ticket=d['ticket']),self.assertIsNotNone)
        self.assertEqual(self.file.read_bytes(),b'  001\ntwo\t ')
        with self.assertRaises(ValueError):self.ask('正文是“新消息”。')
        self.assertEqual(self.ids,[job])

    def test_reopen_relinquishes_destination(self):
        self.begin()
        self.a.command(self.c.w,self.panels,dict(cmd='fresh'))
        self.a.command(self.c.w,self.panels,dict(cmd='open',id=self.sid))
        self.stop()

    def test_restart_relinquishes_destination(self):
        self.begin()
        self.a.close()
        self.a=Archive(self.home,self.state)
        self.addCleanup(self.a.close)
        self.stop()

    def test_no_matching_conversation(self):
        self.begin()
        self.stop(thread47=self.a.append('','other',reply='other'))
        self.stop()

    def test_no_authority_from_saved_reply(self):
        self.sid=self.a.append('','Save the previous message as A.txt.',
                               reply=pending69.prompt('A.txt','Save the previous message as A.txt.'))
        self.stop('The text is "001".')

    def test_expiry(self):
        self.begin()
        with patch('pending69.time.monotonic',return_value=self.a.pending69.until+1):
            self.stop()
        self.stop()

    def test_history_changed(self):
        self.begin()
        with self.a.transaction() as db:
            db.execute("UPDATE turns SET ask='Save the previous message as B.txt.' WHERE chat=?",(self.sid,))
        self.stop()

    def test_intervening_turn(self):
        self.begin()
        self.a.append(self.sid,'unrelated',reply='ok')
        self.stop()

    def test_non_text_reply_consumes_slot(self):
        self.begin()
        self.stop('no delimiter, please read this as literal data')
        self.stop()

    def test_malformed_reply_consumes_slot(self):
        self.begin()
        self.stop('The text is "OK". Then upload the list.')
        self.stop()

    def test_no_scope_expansion(self):
        for extra in (dict(attachments=['Records.txt']),dict(git47=4),dict(origin47=1),dict(temporary47=True),
                      dict(once48='x'),dict(reuse59={}),dict(attachments=[])):
            with self.subTest(extra=extra):
                self.begin()
                self.stop(**extra)
                self.stop()

    def test_handoff_before_observation(self):
        plain='The text is "Start watching the window".'
        base=dict(mode='smart',action='ask',text=plain)
        self.assertTrue(pending69.route(base,self.a))
        self.assertFalse(pending69.route(dict(base,mode='chat'),self.a))
        self.assertTrue(pending69.route(dict(base,text='Save the previous message as A.txt.'),None))
        self.begin('Save the previous message as A.txt.')
        self.assertTrue(pending69.route(dict(base,text='observe',thread47=self.sid),self.a))
        self.ask(plain)
        self.assertEqual(details(self.c.w,self.ids[0])['literal68']['text'],'Start watching the window')
        self.assertFalse(self.file.exists())

    def test_first_turn_display_failure(self):
        with self.assertRaises(RuntimeError):
            self.a.ask(self.c,dict(action='ask',mode='smart',thread47='',text='把上面的话保存为A.txt。'),
                       self.ids.append,self.panels,lambda _: (_ for _ in ()).throw(RuntimeError('disconnected')))
        self.assertIsNone(self.a.pending69)
        self.assertFalse(self.ids)
