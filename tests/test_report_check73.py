"""Isolated on-disk journal and archive. No model, UI, or personal workspace."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
import verify72


class ReportRecheck(TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.folder = tmp / 'Workspace'
        self.folder.mkdir()
        self.names = ['Raven.md', 'Acorn.txt']
        self.path = self.folder / 'Receipt.txt'
        for n, value in zip(self.names, ['018','18']):
            (self.folder/n).write_bytes(('Dock: '+value+'\r\nBatch: 001\r\n').encode('utf-8-sig'))
        for fn in ('qwen.api','holo.vision.request','socket.create_connection'):
            mock = self.enterContext(patch(fn, side_effect=AssertionError(fn)))
            self.addCleanup(mock.assert_not_called)
        self.c = Controller(self.folder, tmp/'State', test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.a = Archive(self.folder, tmp/'State')
        self.addCleanup(self.a.close)
        self.chat = ''

    def ask(self, text, **kwargs):
        ids, views = [], []
        self.a.ask(self.c,dict(action='ask',mode='smart',text=text,thread47=self.chat,**kwargs),
                   ids.append,LinkedPanels(self.folder,None),views.append)
        self.chat = views[-1]['id']
        only, = ids
        return only

    def create(self, followup=True):
        if followup:
            self.parent = self.ask('Do Dock and Batch each match in both files?',
                                   attachments=self.names[:],preview=False)
            self.assertEqual(self.w.job(self.parent)['status'],'done')
            self.job = self.ask('Save the last comparison as "Receipt.txt".',preview=True)
        else:
            self.job = self.ask('Is the Dock the same in both files? Save as "Receipt.txt".',
                                attachments=self.names[:],preview=True)
        review = details(self.w,self.job)
        self.assertEqual(review['review'],'pending')
        self.assertFalse(self.path.exists())
        self.c.perform(dict(action='approve',id=self.job,ticket=review['ticket'],hold=False),lambda _: None)
        self.assertEqual(self.w.job(self.job)['status'],'done')
        self.original = self.path.read_bytes()
        self.assertTrue(self.original)
        self.req = dict(action='verify72',id=self.job,thread47=self.chat,serial=5)

    def status(self, expected):
        reply = verify72.result(self.w,self.a,self.req,selected=self.job,chat=self.chat,available=True)
        self.assertEqual(set(reply),{'id','thread47','serial','status','checkedAt'})
        self.assertEqual(reply['status'],expected)

    def no_probe(self):
        with patch.object(verify72,'_inspect') as inspect:
            self.status('unavailable')
            inspect.assert_not_called()

    def test_same_selection_even_when_read_order_differs(self):
        self.create(False)
        self.assertNotEqual(self.names,sorted(self.names))
        self.status('match')
        self.path.write_bytes(self.original.replace(b'018',b'019'))
        self.status('changed')

    def test_current_sources_are_never_opened(self):
        self.create()
        (self.folder/self.names[0]).rename(self.folder/'Moved.md')
        (self.folder/self.names[1]).write_bytes(b'Changed source')
        with patch('workflow.read') as reader, patch.object(self.w,'check') as live, \
             patch.object(Path,'iterdir') as scan, patch.object(Path,'open') as files:
            self.status('match')
            for op in (reader,live,scan,files):
                op.assert_not_called()

    def test_later_turns_do_not_hide_prior_delivery(self):
        self.create()
        self.a.append(self.chat,'Later question','Later answer')
        self.status('match')

    def test_fresh_approval_for_line_selection(self):
        (self.folder/self.names[0]).write_bytes(b'Dock: 01\nDock: 18\nBatch: 001\n')
        self.job = self.ask('Is the Dock the same in both files? Save as "Receipt.txt".',
                            attachments=self.names[:],preview=True)
        def act(action,token,**more):
            self.c.perform(dict(action=action,id=self.job,ticket=token,**more),lambda _: None)
            return details(self.w,self.job)
        ticket = details(self.w,self.job)['ticket']
        paused = act('approve',ticket)
        self.assertEqual(paused['state'],'paused')
        amended = act('clarify',paused['clarify'],text='File 1, column 1, use line 2')
        self.assertNotEqual(amended['ticket'],ticket)
        self.assertFalse(self.path.exists())
        self.assertEqual(act('approve',amended['ticket'])['state'],'done')
        self.req = dict(action='verify72',id=self.job,thread47=self.chat,serial=9)
        self.status('match')

    def test_only_original_adjacent_parent(self):
        self.create()
        self.a.db.execute('UPDATE turns SET chat=? WHERE job=?',
                          (self.a.append('','Other chat','Other reply'),self.parent))
        self.no_probe()

    def test_invalid_parent_approval_link(self):
        self.create()
        self.a.db.execute("UPDATE turns SET stamp='new' WHERE job=?", (self.parent,))
        self.no_probe()

    def test_reordered_source_selection(self):
        self.create(False)
        self.a.db.execute('UPDATE turns SET files=? WHERE job=?',(json.dumps(sorted(self.names)),self.job))
        self.no_probe()

    def test_other_request_at_same_job(self):
        self.create(False)
        self.a.db.execute("UPDATE turns SET ask='Save a different file' WHERE job=?", (self.job,))
        self.no_probe()

    def test_lost_review(self):
        self.create()
        self.w.db.execute('DELETE FROM center_reviews WHERE job=?',(self.job,))
        self.no_probe()

    def test_duplicate_link(self):
        self.create()
        self.a.append(self.chat,'Second link',job=self.job,files=self.names)
        self.no_probe()

    def test_changed_evidence_during_read(self):
        self.create()
        original = verify72._read
        def change(*args):
            result = original(*args)
            self.a.db.execute("UPDATE turns SET ask='Other request' WHERE job=?", (self.parent,))
            return result
        with patch.object(verify72,'_read',side_effect=change) as read:
            self.status('unavailable')
            read.assert_called_once()
        self.assertEqual(self.path.read_bytes(),self.original)
