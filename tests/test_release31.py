from pathlib import Path
import tempfile,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import release

class SourceArchive(unittest.TestCase):
    def test_paths(self):
        for value in ('../private.py','/absolute.md','workspace/notes.md','LocalData/key.txt','a/.env.txt',
                      'bin/model.gguf','stuff/creds.json','tools/program.exe','temp/log.jsonl','C:/a.md','docs/other.ico'):
            with self.subTest(value=value),self.assertRaises(ValueError):release.name_check(value)
    def test_synthetic_private_strings(self):
        for value in ['C:'+'/Users/'+'placeholder/file','hf_'+'Z'*33,'-----BEGIN '+'PRIVATE KEY-----',
                      'https://'+'user:placeholder@example.invalid','password='+'"'+('X'*20)+'"']:
            with self.assertRaises(ValueError):release.content_check('demo.md',value.encode())
    def test_preserves_unicode(self):
        release.content_check('中文.md','折页 / Fold'.encode())
    def test_repeatable(self):
        with tempfile.TemporaryDirectory() as d:
            files={'LICENSE':b'test','docs/test.md':'Fold'.encode()}
            a=release.bundle(files,Path(d)/'one')
            self.assertEqual(a,release.bundle(files,Path(d)/'two'))
            with self.assertRaises(ValueError):release.bundle(files,Path(d)/'one')
    def test_no_output_in_source(self):
        with self.assertRaises(ValueError):release.bundle({},release.ROOT/'out')
    def test_actual_tree(self):
        selected=dict(release.reviewed())
        self.assertIn('src/fold/Deployment/package28.py',selected)
        self.assertNotIn('work',selected)
        self.assertTrue(selected['LICENSE'].startswith(b'MIT License'))
