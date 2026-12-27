"""Release metadata checks only. No archive, compiler or application launch."""
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'src/fold')]
try:
    import core54
    import release
    from Deployment import package28
finally:
    del sys.path[:2]


MANIFEST = 'src/fold/Deployment/setup.manifest'


def sources(version, numeric):
    host = f'[assembly: AssemblyFileVersion("{numeric}")]\nstring label="Fold {version}";\n'.encode()
    return {
        'src/fold/first_run32.py': f'VERSION = "{version}"\nraise AssertionError\n'.encode(),
        'src/fold/CenterHost.cs': host,
        'src/fold/Deployment/FoldSetup.cs': host,
        MANIFEST: (f'<assembly xmlns="urn:schemas-microsoft-com:asm.v1">'
                   f'<assemblyIdentity name="Fold.Setup" version="{numeric}"/></assembly>').encode(),
    }


class ReleaseVersions(unittest.TestCase):
    def test_checkout_and_reviewed_bytes_agree(self):
        files = {name: (ROOT / name).read_bytes() for name in sources('', '')}
        self.assertEqual(core54.release_version(), core54.release_version(files))
        self.assertEqual(release.source_name(files), f'Fold-{package28.release_version()}-source.zip')

    def test_derived_names_and_four_part_versions(self):
        for version, numeric in [('v2.3', '2.3.0.0'), ('v2.3.4', '2.3.4.0'),
                                 ('v2.3.4-alpha.17', '2.3.4.17')]:
            with self.subTest(version=version):
                files = sources(version, numeric)
                self.assertEqual(release.source_name(files), f'Fold-{version}-source.zip')
                self.assertEqual(package28.install_marker(version), f'Fold Standalone {version}\n')
                for arch, cpu, suffix in [('', False, ''), ('', True, '-CPU'),
                                          ('ARM64', False, '-ARM64'), ('x64', False, '-x64')]:
                    self.assertEqual(package28.installer_name(version, arch, cpu),
                                     f'Fold-Setup-{version}{suffix}.exe')

    def test_stale_or_ambiguous_setup_identity_is_rejected(self):
        files = sources('v2.3.4', '2.3.4.0')
        original = files[MANIFEST]
        for invalid in [original.replace(b'2.3.4.0', b'2.3.3.0'),
                        original.replace(b'Fold.Setup', b'Another.Setup'),
                        original.replace(b'assemblyIdentity', b'other'),
                        original.replace(b'</assembly>', b'<assemblyIdentity/></assembly>'),
                        b'<assembly>']:
            with self.subTest(xml=invalid), self.assertRaisesRegex(ValueError, 'setup.manifest'):
                release.source_name({**files, MANIFEST: invalid})

    def test_setup_rejects_reused_payload(self):
        for ending in (b'\n', b'\r\n'):
            package28.check_install_marker(b'Fold Standalone v2.3' + ending, 'v2.3')
        with self.assertRaisesRegex(ValueError, 'fold.install'):
            package28.check_install_marker(b'Fold Standalone v2.2\n', 'v2.3')
