"""Exercise the Windows file boundary with real, disposable local deliveries."""
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details
from conversations47 import Archive
from local70 import Local
import verify72


class Recheck(TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = tmp / 'Workspace'
        self.root.mkdir()
        self.path = self.root / 'Note.md'
        self.body = '  项目 007  '
        self.c = Controller(self.root, tmp/'State', test=True)
        self.addCleanup(self.c.close)
        self.a = Archive(self.root, tmp/'State')
        self.addCleanup(self.a.close)
        self.local = Local(self.c, self.a)
        self.items, self.history = [], []
        self.local.handle(dict(action='ask', mode='smart', thread47='', preview=False,
                               text=f'Create "Note.md" containing exactly "{self.body}".'),
                          self.items.append, self.history.append)
        self.w = self.c.w
        self.job, = self.items
        self.sid = self.history[-1]['id']
        self.request = dict(action='verify72', id=self.job, thread47=self.sid, serial=11)

    def approve(self):
        item = details(self.w, self.job)
        self.local.decorate(item)
        self.local.handle(dict(action='approve', id=self.job, ticket=item['ticket']),
                          self.items.append, self.history.append)
        self.assertEqual(self.path.read_bytes(), self.body.encode())

    def check(self, status, **kw):
        args = dict(selected=self.job, chat=self.sid, available=True)
        reply = verify72.result(self.w, self.a, self.request, **dict(args, **kw))
        stamp = datetime.fromisoformat(reply.pop('checkedAt'))
        self.assertEqual(stamp.utcoffset(), timedelta())
        self.assertEqual(reply, dict(id=self.job, thread47=self.sid, serial=11, status=status))

    def test_repeated_check_does_not_log_or_rewrite(self):
        self.approve()
        snapshot = (self.path.stat().st_mtime_ns, self.a.db.total_changes, self.w.db.total_changes)
        with patch.object(Path, 'iterdir', side_effect=AssertionError('no listing')):
            self.check('match')
            self.check('match')
        self.assertEqual(snapshot,(self.path.stat().st_mtime_ns,self.a.db.total_changes,self.w.db.total_changes))

    def test_not_approved(self):
        with patch.object(verify72, '_inspect') as files:
            self.check('unavailable')
            files.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_wrong_context_does_not_probe(self):
        self.approve()
        with patch.object(verify72, '_inspect') as files:
            for kw in (dict(available=False), dict(selected=self.job+1),dict(chat=''),dict(selected=True)):
                self.check('unavailable', **kw)
            files.assert_not_called()

    def test_bad_ticket_does_not_probe(self):
        self.approve()
        self.w.db.execute("UPDATE center_reviews SET ticket='changed' WHERE job=?", (self.job,))
        with patch.object(verify72, '_inspect') as files:
            self.check('unavailable')
            files.assert_not_called()

    def test_approval_must_survive_the_read(self):
        self.approve()
        original = verify72._read
        def race(*args):
            result = original(*args)
            self.w.db.execute("UPDATE center_reviews SET ticket='changed' WHERE job=?", (self.job,))
            return result
        with patch.object(verify72,'_read',side_effect=race) as read:
            self.check('unavailable')
            read.assert_called_once()

    def test_unlinked_file_never_inspected(self):
        self.approve()
        self.a.db.execute('DELETE FROM turns WHERE job=?', (self.job,))
        with patch.object(verify72, '_inspect') as files:
            self.check('unavailable')
            files.assert_not_called()

    def test_unsupported_storage(self):
        self.approve()
        with patch.object(verify72.win, 'GetDriveType', return_value=4), patch.object(verify72,'_identity') as stat:
            self.check('unavailable')
            stat.assert_not_called()

    def test_too_large_or_directory(self):
        self.approve()
        with patch.object(verify72, '_read') as read:
            self.path.write_bytes(b'a'*16385)
            self.check('unavailable')
            self.path.rename(self.root/'Large.md')
            self.path.mkdir()
            self.check('unavailable')
            read.assert_not_called()

    def test_replacement_between_stat_and_open(self):
        self.approve()
        old = self.root/'Earlier.md'
        original = verify72._read
        def replace(path, identity):
            path.rename(old)
            path.write_bytes(self.body.encode())
            return original(path, identity)
        with patch.object(verify72, '_read', side_effect=replace):
            self.check('unavailable')
        self.assertEqual(old.read_bytes(),self.path.read_bytes())
        self.check('match')

    def test_same_length_change_and_restore(self):
        self.approve()
        self.path.write_bytes(self.body.replace('7','8').encode())
        self.check('changed')
        self.path.rename(self.root/'Moved.md')
        self.check('missing')
        self.path.write_bytes(self.body.encode())
        self.check('match')
        self.assertEqual((self.root/'Moved.md').read_bytes(),self.body.replace('7','8').encode())

    def test_never_accept_a_path(self):
        self.approve()
        self.request['path'] = self.path.name
        with self.assertRaises(ValueError):
            self.check('unavailable')
