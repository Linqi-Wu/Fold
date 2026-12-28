"""Offline checks for the public entry points and the allowlisted release media."""
import importlib.util
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fold_release', ROOT / 'scripts/release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class PublicSourceTests(unittest.TestCase):
    def test_reviewed_screenshot_only(self):
        data = (ROOT / release.SCREENSHOT).read_bytes()
        release.name_check(release.SCREENSHOT)
        release.content_check(release.SCREENSHOT, data)
        self.assertTrue(data.startswith(b'\x89PNG\r\n\x1a\n'))
        for name in ['docs/assets/screen.png', 'approval.png', 'docs/approval.png']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                release.name_check(name)

    def test_changed_or_appended_image_refused(self):
        data = (ROOT / release.SCREENSHOT).read_bytes()
        for changed in [data[:-1], data + b'extra', b'new']:
            with self.assertRaisesRegex(ValueError, 'Unreviewed screenshot'):
                release.content_check(release.SCREENSHOT, changed)

    def test_no_unlisted_images_and_same_app_logo(self):
        files = (ROOT / release.LIST).read_text(encoding='utf8').splitlines()
        self.assertEqual([p for p in files if p.lower().endswith('.png')], [release.SCREENSHOT])
        self.assertEqual((ROOT / 'docs/assets/fold.svg').read_bytes(),
                         (ROOT / 'src/fold/FoldApp.svg').read_bytes())

    def test_matching_release_and_onboarding_links(self):
        version = re.search(r'^## (v[0-9.]+-alpha\.\d+)', (ROOT / 'CHANGELOG.md').read_text(encoding='utf8'), re.M)[1]
        for readme in ('README.md', 'README.zh-CN.md'):
            text = (ROOT / readme).read_text(encoding='utf8')
            self.assertIn(version, text)
            for item in ('docs/BUILD.md', 'docs/EVALUATION.md', 'docs/ROADMAP.md',
                         'docs/EXAMPLES.md', 'docs/assets/fold.svg', release.SCREENSHOT,
                         'SECURITY.md', 'CONTRIBUTING.md'):
                self.assertIn(item, text)
                self.assertTrue((ROOT / item).is_file())

    def test_workflow_matches_reviewed_source(self):
        self.assertEqual((ROOT / '.github/workflows/checks.yml').read_bytes(),
                         (ROOT / 'docs/checks.example.yml').read_bytes())

    def test_ci_sources_only(self):
        text = (ROOT / 'docs/checks.example.yml').read_text(encoding='utf8')
        self.assertIn('permissions:\n  contents: read\n', text)
        self.assertNotRegex(text, r'pull_request_target|secrets\.|: write|--engine|--sdk|self-hosted')
        self.assertEqual(text.count('persist-credentials: false'), 2)
        self.assertEqual(text.count('uses:'), 4)
        self.assertEqual(len(re.findall(r'uses: actions/(?:checkout|setup-python)@[a-f0-9]{40}\b', text)), 4)
        # A colon followed by a space cannot appear in a plain YAML scalar.
        self.assertNotRegex(text, r'(?m)^ +run: python [^\n]*: ')
        self.assertIn('scripts/build.py', text)
        self.assertIn('$env:TEMP = $env:TMP = $env:TMPDIR = $root', text)
        self.assertIn('resolve(strict=True)', text)
        self.assertIn("resolve().is_relative_to(p)", text)
        self.assertIn('scripts/cloud53.py', text)


if __name__ == '__main__':
    unittest.main()
