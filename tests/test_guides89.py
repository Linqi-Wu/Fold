"""Offline regression for the flattened Windows help inventory."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import tempfile
import unittest


spec = spec_from_file_location('fold_package_guides', Path(__file__).resolve().parents[1] /
                               'src/fold/Deployment/package28.py')
package = module_from_spec(spec)
spec.loader.exec_module(package)


class GuideCopy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / 'docs' / 'USER_GUIDE.md'
        self.source.parent.mkdir()
        self.target = self.root / 'app' / self.source.name
        self.target.parent.mkdir()
        self.example = ('[中文说明](../src/fold/Deployment/独立版使用说明.md)\r\n'
                        '[Build from source](BUILD.md)\r\n').encode('utf8')

    def test_installation_target_and_explicit_source_reference(self):
        data = b'\xef\xbb\xbf' + self.example
        self.source.write_bytes(data)
        package.install_guide(self.source, self.target)
        result = self.target.read_bytes()
        self.assertEqual(self.source.read_bytes(), data)
        self.assertTrue(result.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(result.count(b'\r\n'), 2)
        self.assertIn('](独立版使用说明.md)'.encode(), result)
        self.assertIn(b'docs/BUILD.md', result)
        self.assertNotIn(b'](BUILD.md)', result)

    def test_missing_reference_never_creates_output(self):
        self.source.write_bytes(self.example.splitlines()[0])
        with self.assertRaises(ValueError):
            package.install_guide(self.source, self.target)
        self.assertFalse(self.target.exists())

    def test_ambiguous_reference_preserves_last_good_output(self):
        self.source.write_bytes(self.example * 2)
        self.target.write_bytes(b'previous copy')
        with self.assertRaises(ValueError):
            package.install_guide(self.source, self.target)
        self.assertEqual(self.target.read_bytes(), b'previous copy')

    def test_document_cannot_rewrite_its_source(self):
        self.source.write_bytes(self.example)
        with self.assertRaises(ValueError):
            package.install_guide(self.source, self.source)
        self.assertEqual(self.source.read_bytes(), self.example)

    def test_license_text_and_external_links_are_unchanged(self):
        links = ('[License](src/fold/Windows-MCP-LICENSE.md)\n'
                 '[Inventory](docs/DEPENDENCIES.json)\n')
        notice = 'Original notice\n[Online](https://example.invalid/docs/DEPENDENCIES.json)\n'
        self.source.write_text(notice + links, encoding='utf8', newline='')
        target = self.target.with_name('THIRD_PARTY_NOTICES.md')
        package.install_guide(self.source, target)
        self.assertEqual(target.read_bytes(), (notice + '[License](Windows-MCP-LICENSE.md)\n'
                                              '[Inventory](DEPENDENCIES.json)\n').encode())

    def test_reference_to_source_only_runner(self):
        self.source.write_bytes(b'Use the [offline runner](BLIND40.md).')
        target = self.target.with_name('REASONING41.md')
        package.install_guide(self.source, target)
        self.assertNotIn(b'](BLIND40.md)', target.read_bytes())
        self.assertIn(b'docs/BLIND40.md', target.read_bytes())

    def test_unrelated_documents_are_identical(self):
        self.source.write_bytes(self.example)
        target = self.target.with_name('Other.md')
        package.install_guide(self.source, target)
        self.assertEqual(self.source.read_bytes(), target.read_bytes())
