"""Offline tests on disposable source and application trees only."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'core54', Path(__file__).resolve().parents[1]/'scripts'/'core54.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)


class PublishedWindowsModules(unittest.TestCase):
    def test_package_includes_each_reviewed_windows_module(self):
        # Source tests run on a full checkout. An omitted dependency may
        # otherwise be discovered only on the first installed launch.
        names = (core.SOURCE.parents[1]/'release-files.txt').read_text(encoding='utf8').splitlines()
        reviewed = {Path(n).name for n in names
                    if Path(n).parent == Path('src/fold') and n.endswith('.py')}
        mac_only = {'mac_adapter.py', 'mac_session.py', 'mac_window.py'}
        packaged = {n for n in core.make_manifest()['files'] if '/' not in n and n.endswith('.py')}
        self.assertEqual(packaged, reviewed - mac_only)


class CoreInventory(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.src = self.base/'src'
        self.app = self.base/'App'
        self.data = {
            'first_run32.py': b"VERSION = 'v0.54'\nraise AssertionError('no app imports')",
            'sample.py': b'pass', 'ui.js': b'no-op', '说明.md': b'docs',
            'MCPPlugins/lines/plugin.json': b'{}', 'MCPPlugins/lines/server.py': b'pass',
            'MCPPlugins/numbers/plugin.json': b'{}', 'MCPPlugins/numbers/server.py': b'pass',
        }
        for name, data in self.data.items():
            path = self.src/name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        shutil.copytree(self.src, self.app)
        (self.src/'Deployment').mkdir()
        self.package = self.src/'Deployment/package28.py'
        self.package.write_text(
            'modules="sample first_run32".split()\nscripts="ui".split()\n'
            'assets=["说明.md"]\nraise AssertionError("no builder imports")\n',
            encoding='utf8')
        for path in ('CenterHost.cs', 'Deployment/FoldSetup.cs'):
            (self.src/path).write_text('[assembly: AssemblyFileVersion("0.54.0.0")]\n'
                                       'string name="Fold v0.54";\n', encoding='utf8')
        source = patch.object(core,'SOURCE',self.src)
        source.start()
        self.addCleanup(source.stop)

    def test_patch_version_must_match_both_hosts(self):
        for name in ('first_run32.py','CenterHost.cs','Deployment/FoldSetup.cs'):
            p=self.src/name
            p.write_text(p.read_text('utf8').replace('v0.54','v0.54.1').replace('0.54.0.0','0.54.1.0'),encoding='utf8')
        self.assertEqual(core.make_manifest()['version'],'v0.54.1')
        p.write_text(p.read_text('utf8').replace('v0.54.1','v0.54.2'),encoding='utf8')
        with self.assertRaises(ValueError):core.make_manifest()

    def test_manifest_legacy_digest_and_scope(self):
        for root in (self.src, self.app):
            (root/'Other').mkdir()
            (root/'Other'/'distractor.txt').write_text('untouched')
        expected = {name: sha256(self.data[name]).hexdigest() for name in sorted(self.data)}
        digest = sha256()
        for name in sorted(self.data):
            digest.update(name.encode()+b'\0'+sha256(self.data[name]).digest())
        with patch.object(core, '_read', wraps=core._read) as reads:
            manifest = core.make_manifest()
            self.assertEqual(manifest,dict(version='v0.54',files=expected,sha256=digest.hexdigest()))
            self.assertEqual(core.compare(self.app,manifest),dict(missing=[],changed=[],matched=8))
        self.assertEqual({c.args[1] for c in reads.call_args_list if c.args[0]==self.app},set(self.data))

    def test_replaced_and_absent(self):
        m = core.make_manifest()
        (self.app/'ui.js').write_bytes(b'changed')
        (self.app/'sample.py').unlink()
        (self.app/'MCPPlugins/numbers').rename(self.app/'displaced')
        self.assertEqual(core.compare(self.app,m),dict(
            missing=['MCPPlugins/numbers/plugin.json','MCPPlugins/numbers/server.py','sample.py'],
            changed=['ui.js'], matched=4))

    def test_unknown_or_escaped_names_even_with_recomputed_digest(self):
        for name in ('../outside','C:/outside','sample.py:other','/absolute',r'..\outside',
                     'Other/not-part-of-the-core.md','MCPPlugins/other/plugin.json'):
            with self.subTest(name=name):
                m = core.make_manifest()
                m['files'][name] = '0'*64
                m['sha256'] = core._digest(m['files'])
                self.assertRaises(ValueError,core.compare,self.app,m)
        self.assertRaises(ValueError,core.compare,self.src/'..'/'App',core.make_manifest())

    def test_tampered_manifests(self):
        m = core.make_manifest()
        for changes in ({'version':'v0.53'}, {'files':{}}, {'sha256':'a'*64},
                        {'files':dict(m['files'], **{'ui.js':'xyz'})}):
            self.assertRaises(ValueError,core.compare,self.app,dict(m,**changes))

    def test_invalid_build_list(self):
        initial = self.package.read_text(encoding='utf8')
        for name in ('../escape','MCPPlugins/third','ui.js','NUL.md','doc:stream'):
            self.package.write_text(initial.replace('说明.md',name),encoding='utf8')
            self.assertRaises(ValueError,core.make_manifest)

    def test_version_consistency(self):
        for name in ('CenterHost.cs','Deployment/FoldSetup.cs','first_run32.py'):
            p = self.src/name
            text = p.read_text(encoding='utf8')
            p.write_text(text.replace('0.54','0.53',1),encoding='utf8')
            self.assertRaises(ValueError,core.make_manifest)
            p.write_text(text,encoding='utf8')
        p = self.src/'Deployment/FoldSetup.cs'
        p.write_text(p.read_text(encoding='utf8').replace('Fold v0.54','Fold v0.53'),encoding='utf8')
        self.assertRaises(ValueError,core.make_manifest)

    def test_linked_file(self):
        m = core.make_manifest()
        linked = self.app/'sample.py'
        linked.unlink()
        try:
            os.link(self.src/'sample.py',linked)
        except PermissionError:
            # Windows restricted processes can be denied hard-link creation.
            linked.write_bytes(self.data['sample.py'])
            original = Path.lstat
            def multiple_links(path):
                info = original(path)
                if path.name=='sample.py':
                    return SimpleNamespace(st_mode=info.st_mode,st_nlink=2)
                return info
            with patch.object(Path,'lstat',multiple_links):
                self.assertRaises(ValueError,core.compare,self.app,m)
                self.assertRaises(ValueError,core.make_manifest)
        else:
            self.assertRaises(ValueError,core.compare,self.app,m)
            self.assertRaises(ValueError,core.make_manifest)

    def test_linked_directory(self):
        m = core.make_manifest()
        plugins = self.app/'MCPPlugins'
        other = self.base/'elsewhere'
        plugins.rename(other)
        try:
            plugins.symlink_to(other,target_is_directory=True)
        except OSError:
            if os.name != 'nt':
                raise
            # Standard Windows accounts may lack the symbolic-link privilege.
            # Exercise the same reparse bit check without any elevated operation.
            other.rename(plugins)
            original = Path.lstat
            def reparse(path):
                info = original(path)
                if path == plugins:
                    return SimpleNamespace(st_mode=info.st_mode,
                                           st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return info
            with patch.object(Path,'lstat',reparse):
                self.assertRaises(ValueError,core.compare,self.app,m)
        else:
            self.assertRaises(ValueError,core.compare,self.app,m)

    def test_cli_exclusive_snapshot_and_nonzero_drift(self):
        snapshot = self.base/'snapshot.json'
        report = self.base/'report.json'
        (self.app/'ui.js').write_bytes(b'drift')
        arguments = ['--app',str(self.app),'--snapshot',str(snapshot),'--report',str(report)]
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(core.main(arguments),1)
        self.assertEqual(json.loads(snapshot.read_text(encoding='utf8')),core.make_manifest())
        self.assertFalse(snapshot.stat().st_mode & stat.S_IWUSR)
        result = json.loads(report.read_text(encoding='utf8'))
        self.assertEqual(result,json.loads(output.getvalue()))
        self.assertEqual(result['changed'],['ui.js'])
        self.assertEqual(result['matched'],7)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            core.main(arguments)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            core.main(['--app',str(self.app),'--report',str(self.app/'output.json')])
        self.assertFalse((self.app/'output.json').exists())


if __name__ == '__main__':
    unittest.main()
