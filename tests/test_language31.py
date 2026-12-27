import tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import language31 as L

class LanguageTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.d=Path(td.name)
        self.p=self.d/'language.json'
    def test_windows_display_language(self):
        for code,value in ((0x804,'zh'),(0x404,'zh'),(0xc04,'zh'),(0x409,'en'),(0x411,'en')):
            fake=SimpleNamespace(kernel32=SimpleNamespace(GetUserDefaultUILanguage=lambda:code))
            with self.subTest(code=code),patch.object(L.ctypes,'windll',fake):
                self.assertEqual(L.windows_ui(),value)
    def test_no_default_write(self):
        self.assertEqual(L.preference(self.d)['choice'],'auto')
        self.assertFalse(self.p.exists())
    def test_roundtrip(self):
        for choice in ('en','zh','auto'):
            self.assertFalse(L.preference(self.d,choice)['error'])
            self.assertEqual(L.preference(self.d)['choice'],choice)
        self.assertEqual([self.p],list(self.d.iterdir()))
    def test_invalid(self):
        L.preference(self.d,'zh')
        self.assertTrue(L.preference(self.d,'../bad')['error'])
        self.assertEqual(json.loads(self.p.read_text()),{'choice':'zh'})
    def test_corrupt(self):
        for payload in ('{}','not json','[]','{"choice":"xx"}',' '*200):
            self.p.write_text(payload)
            self.assertTrue(L.preference(self.d)['error'])
            self.assertEqual(self.p.read_text(),payload)
