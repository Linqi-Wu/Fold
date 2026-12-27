"""Synthetic registry and protocol checks, independent of installed applications."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from agents90 import Registry, scan
from agents91 import AgentCenter, grants, METHODS


class CenterTests(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)/'LocalData'
        self.probe = Mock()
        self.center = AgentCenter(self.home, self.probe)
        self.file = self.home/'agents91.json'

    def call(self, cmd, **kw):
        return self.center.handle(dict(action='agents91', serial=8, cmd=cmd, **kw), available=True)

    def add(self, key='codex', method='desktop', revision=0):
        return self.call('add', id=key, method=method, revision=revision)

    def seed(self, data):
        self.home.mkdir()
        self.file.write_bytes(data)

    def test_view_before_setup_is_read_only(self):
        view = self.call('view')
        self.assertEqual(view['revision'], 0)
        self.assertEqual([r['status'] for r in view['items']], ['unchecked']*3+['cloud','unchecked'])
        self.assertFalse(self.home.exists())
        self.probe.handle.assert_not_called()

    def test_inventory_independent_of_model_runtime(self):
        module = Path(__file__).resolve().parents[1]/'src/fold/agents91.py'
        with patch.dict('sys.modules', {'model_config':None, 'deployment':None}), \
                patch('subprocess.Popen',side_effect=AssertionError):
            cls = runpy.run_path(str(module))['AgentCenter']
            self.center = cls(self.home, self.probe)
            self.assertEqual(self.call('view')['status'], 'ok')
            self.assertEqual(self.add()['status'], 'ok')

    def test_saved_without_authority(self):
        data = self.add()
        self.assertEqual(data['revision'], 1)
        self.assertEqual(json.loads(self.file.read_text()), dict(schema=1,revision=1,entries={'codex':'desktop'}))
        self.assertEqual(list(self.home.iterdir()), [self.file])
        self.probe.handle.assert_not_called()
        self.assertTrue(all(not row['permissions'] and not row['connected'] for row in data['items']))
        for key in (*METHODS, 'unknown', None):
            self.assertEqual(grants(key), ())

    def test_reopen_change_remove_reopen(self):
        self.add()
        self.center = AgentCenter(self.home, Registry())
        self.assertEqual(self.call('view')['items'][1]['method'], 'desktop')
        update = self.call('change', id='codex', method='cli', revision=1)
        self.assertEqual(update['items'][1]['method'], 'cli')
        self.assertEqual(update['revision'], 2)
        self.assertEqual(self.call('remove', id='codex', revision=2, confirm=True)['revision'], 3)
        self.center = AgentCenter(self.home, Registry())
        self.assertIsNone(self.call('view')['items'][1]['method'])

    def test_unsupported_method_and_local_roles_rejected(self):
        for key,method in [('planner','desktop'),('vision','desktop'),('dot','cli'),('cursor','api'),
                           ([], 'cloud'),('chatgpt','cloud'),('grok',{}), ('codex','../run')]:
            self.assertEqual(self.add(key,method)['status'], 'invalid')
        self.assertFalse(self.home.exists())

    def test_no_command_or_grant_passthrough(self):
        for extra in ['token','path','command','url','permissions','connected','grant','config','args']:
            self.assertEqual(self.call('add', id='codex', method='cli', revision=0,
                                       **{extra:True})['status'],'invalid')
        for cmd in ('run','exec','connect','approve','invoke','enable','',None,[],{}):
            self.assertEqual(self.call(cmd)['status'],'invalid')
        self.assertFalse(self.home.exists())

    def test_remove_needs_explicit_confirmation(self):
        self.add()
        before = self.file.read_bytes()
        for extra in ({},{'confirm':1},{'confirm':'true'},{'confirm':False}):
            self.assertEqual(self.call('remove',id='codex',revision=1,**extra)['status'],'invalid')
        self.assertEqual(before,self.file.read_bytes())

    def test_busy_cannot_modify_or_scan(self):
        for msg in [dict(cmd='scan'),dict(cmd='add',id='dot',method='cloud',revision=0)]:
            r = self.center.handle(dict(action='agents91',serial=5,**msg),available=False)
            self.assertEqual(r,dict(serial=5,status='busy'))
        self.assertFalse(self.file.exists())
        self.probe.handle.assert_not_called()

    def test_serial_and_revision_require_integers(self):
        for value in (False, True, 1.5, '4', -1, 2**31):
            msg = dict(action='agents91',serial=value,cmd='view')
            self.assertEqual(self.center.handle(msg,available=True)['status'],'invalid')
            self.assertEqual(self.add(revision=value)['status'],'invalid')

    def test_missing_or_duplicate_conflicts(self):
        self.assertEqual(self.call('change',id='codex',method='cli',revision=0)['status'],'conflict')
        self.assertEqual(self.call('remove',id='dot',revision=0,confirm=True)['status'],'conflict')
        self.add()
        self.assertEqual(self.add(method='cli', revision=1)['status'],'conflict')
        self.assertEqual(self.call('view')['items'][1]['method'],'desktop')

    def test_stale_edit_gets_current_list(self):
        self.add()
        r = self.add('cursor','cli',0)
        self.assertEqual((r['status'],r['revision']), ('conflict',1))
        self.assertEqual(r['items'][1]['method'],'desktop')
        self.assertIsNone(r['items'][2]['method'])

    def test_simultaneous_edits_single_host(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = sorted(pool.map(lambda k:self.add(k)['status'], ('cursor','codex')))
        self.assertEqual(statuses,['conflict','ok'])
        self.assertEqual(self.call('view')['revision'],1)

    def test_all_methods_are_roundtrippable(self):
        rev = 0
        for key,methods in METHODS.items():
            for i,method in enumerate(methods):
                view = self.call('change' if i else 'add', id=key,method=method,revision=rev)
                rev += 1
                self.assertEqual(view['revision'],rev)
                self.assertEqual(next(x for x in view['items'] if x['id']==key)['method'],method)
        self.assertEqual(len(json.loads(self.file.read_text())['entries']),5)

    def test_unavailable_scan_does_not_remove_preferences(self):
        self.add()
        before = self.file.read_bytes()
        self.probe.handle.return_value = {'status':'unavailable'}
        r = self.call('scan')
        self.assertEqual(r['status'],'unavailable')
        self.assertEqual(r['items'][1]['method'],'desktop')
        self.assertEqual(self.file.read_bytes(),before)

    def test_detected_metadata_not_saved_or_reused_after_restart(self):
        rows = scan(lambda k:'2.3.4', lambda *a:'1.3.2')
        self.probe.handle.return_value = dict(status='ok', items=[r.public() for r in rows])
        self.assertEqual(self.call('scan')['items'][0]['version'],'2.3.4')
        self.assertFalse(self.file.exists())
        self.add('dot','cloud')
        self.assertNotIn('2.3.4', self.file.read_text())
        self.center = AgentCenter(self.home, self.probe)
        self.assertEqual(self.call('view')['items'][0]['status'],'unchecked')
        self.assertEqual(self.call('view')['items'][3]['method'],'cloud')

    def test_preserve_unreadable_or_future_schema(self):
        self.home.mkdir()
        for raw in [b'not json',b'\xff', b' '*2049, b'{"schema":1,"revision":1,"entries":{"codex":"cmd"}}',
                    b'{"schema":1,"revision":1,"entries":{},"grant":true}',
                    b'{"schema":1,"schema":1,"revision":1,"entries":{}}',
                    b'{"schema":2,"revision":1,"entries":{}}']:
            self.file.write_bytes(raw)
            self.assertEqual(self.add()['status'],'storage')
            self.assertEqual(self.file.read_bytes(),raw)

    def test_atomic_failure_preserves_last_good_copy(self):
        self.add()
        before = self.file.read_bytes()
        with patch('agents91.os.replace',side_effect=OSError('private path')):
            reply = self.add('dot','cloud',1)
        self.assertEqual(reply,dict(serial=8,status='storage'))
        self.assertEqual(before,self.file.read_bytes())
        self.assertEqual(list(self.home.iterdir()),[self.file])

    def test_linked_registry_is_never_used(self):
        self.seed(b'{"schema":1,"revision":1,"entries":{"dot":"cloud"}}')
        backup=self.home/'external.json'
        os.link(self.file,backup)
        self.assertEqual(self.call('view')['status'],'storage')
        self.assertEqual(self.call('remove',id='dot',confirm=True,revision=1)['status'],'storage')
        self.assertEqual(backup.read_bytes(),self.file.read_bytes())

    def test_scope_preserves_other_files_and_cannot_run(self):
        self.home.mkdir()
        assets = {'models.json':b'unchanged', 'conversation.db':b'untouched'}
        for n,b in assets.items():
            (self.home/n).write_bytes(b)
        with patch('subprocess.Popen',side_effect=AssertionError), patch('socket.socket',side_effect=AssertionError):
            self.add()
            self.call('remove',id='codex',confirm=True,revision=1)
        self.assertEqual({n:(self.home/n).read_bytes() for n in assets},assets)
        self.assertEqual(set(p.name for p in self.home.iterdir()), set(assets)|{self.file.name})
