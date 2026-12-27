"""Small unrelated temporary directories model an offline upgrade and recovery."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import sync54 as sync


class TestSync(unittest.TestCase):
    def setUp(self):
        home=TemporaryDirectory()
        self.addCleanup(home.cleanup)
        root=Path(home.name)
        self.app=root/'app'
        self.app.mkdir()
        self.vault=root/'backup'
        self.change={'first_run32.py':(b'old',b'new'),'grid.py':(None,b'added')}
        self.change['sheet53.py']=self.change.pop('grid.py')
        self.old=self.app/'first_run32.py'
        self.old.write_bytes(b'old')
        self.extra=self.app/'sheet53.py'
        self.data=self.app/'LocalData'
        self.data.mkdir()
        (self.data/'history').write_bytes(b'untouched')

    def apply(self,**params):
        return sync.transaction(self.app,self.change,self.vault,**params)

    def check_old(self):
        self.assertFalse(self.extra.exists())
        self.assertEqual(self.old.read_bytes(),b'old')
        self.assertEqual((self.data/'history').read_bytes(),b'untouched')

    def test_apply_and_rollback(self):
        self.assertEqual(self.apply(),2)
        self.assertEqual(self.old.read_bytes(),b'new')
        self.assertEqual(self.extra.read_bytes(),b'added')
        self.assertEqual((self.vault/'original/first_run32.py').read_bytes(),b'old')
        self.assertEqual(self.apply(undo=True),2)
        self.check_old()

    def test_changed_local_file_kept(self):
        self.old.write_bytes(b'unrelated')
        self.assertRaises(ValueError,self.apply)
        self.assertFalse(self.extra.exists())
        self.assertEqual(self.old.read_bytes(),b'unrelated')

    def test_rollback_preserves_later_changes(self):
        self.apply()
        self.extra.write_bytes(b'user edit')
        self.assertRaises(ValueError,self.apply,undo=True)
        self.assertEqual(self.extra.read_bytes(),b'user edit')
        self.assertEqual(self.old.read_bytes(),b'new')

    def test_interrupted_upgrade(self):
        calls=[]
        def guard():
            calls.append(1)
            if len(calls)==3: raise RuntimeError('synthetic interruption')
        self.assertRaises(RuntimeError,self.apply,guard=guard)
        self.assertEqual(len(calls),3)
        self.check_old()

    def test_unreviewed_or_packaged_paths(self):
        for name in ('../test','LocalData/history','unknown.py'):
            self.assertRaises(ValueError,sync.transaction,self.app,{name:(None,b'x')},self.vault)
        (self.app/'fold.install').write_text('standalone')
        self.assertRaises(ValueError,self.apply)
        self.check_old()

    def test_damaged_backup(self):
        self.apply()
        (self.vault/'original/first_run32.py').write_bytes(b'damaged')
        self.assertRaises(ValueError,self.apply,undo=True)
        self.assertEqual(self.old.read_bytes(),b'new')
