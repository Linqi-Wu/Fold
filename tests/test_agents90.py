"""Public synthetic metadata only. No real installed products required."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import agents90 as agents


def absent(*args):
    return None


def fixture(packages=None, files=None):
    return agents.scan(lambda k: (packages or {}).get(k), lambda k, root, rel: (files or {}).get((k, root)))


class LocalRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = agents.Registry()
        self.req = dict(action='agents90', serial=1)

    def call(self, rows):
        return self.registry.handle(self.req, available=True, discover=lambda: rows)

    def test_empty_host_does_not_grant_cloud_access(self):
        result = self.call(fixture())
        self.assertEqual([r['status'] for r in result['items']], ['missing']*3+['cloud', 'missing'])
        self.assertFalse(self.registry.registered)
        for row in result['items']:
            self.assertIs(row['connected'], False)
            self.assertEqual(row['permissions'], [])

    def test_one_package_two_roles_one_version(self):
        result = self.call(fixture({agents._SHARED: '26.100.5.0'}))
        self.assertEqual(set(self.registry.registered), {'chatgpt', 'codex'})
        self.assertEqual([(r['status'],r['version']) for r in result['items'][:2]], [('shared','26.100.5.0')]*2)
        with self.assertRaises(TypeError):
            self.registry.registered['cursor'] = None

    def test_older_chat_client_alone_is_not_codex(self):
        self.call(fixture({agents._CHAT:'1.2.0'}))
        self.assertEqual(list(self.registry.registered), ['chatgpt'])

    def test_different_openai_packages_keep_independent_versions(self):
        r = self.call(fixture({agents._CHAT:'1.2.0', agents._SHARED:'3.4.0'}))
        self.assertEqual([i['version'] for i in r['items'][:2]], ['1.2.0','3.4.0'])

    def test_duplicate_program_versions_are_numeric(self):
        self.call(fixture(files={('cursor','ProgramFiles'):'3.10.2',('cursor','LOCALAPPDATA'):'3.9.2'}))
        self.assertEqual(self.registry.registered['cursor'].version, '3.10.2')
        self.assertEqual(len(self.registry.registered), 1)

    def test_grok_is_separate_from_cursor(self):
        self.call(fixture(files={('grok','USERPROFILE'):'2.15.1'}))
        self.assertEqual(list(self.registry.registered), ['grok'])

    def test_refresh_evicts_removed_clients(self):
        self.call(fixture({agents._SHARED:'3.10.1'}))
        self.call(fixture())
        self.assertFalse(self.registry.registered)

    def test_incomplete_probe_is_not_absence(self):
        def no(*a):
            raise PermissionError('synthetic_path')
        reply = self.call(agents.scan(no, no))
        self.assertEqual([r['status'] for r in reply['items']], ['unknown']*3+['cloud','unknown'])
        self.assertNotIn('synthetic_path', json.dumps(reply))

    def test_malformed_evidence_is_never_reflected(self):
        for raw in ['<img onerror=bad>', 'file:/work/private', '1.2\n', '1.2.3.4.5', 1, {}, True]:
            reply = self.call(agents.scan(absent, lambda *a: raw))
            self.assertEqual(reply['items'][2]['status'], 'unknown')
            self.assertFalse(self.registry.registered)
            self.assertEqual(reply['items'][2]['version'], '')

    def test_bad_command_cannot_provide_paths_or_invoke(self):
        probe = Mock()
        for cmd in [None, {}, [], dict(self.req, action='start'), dict(self.req, path='extra'),
                    dict(self.req, launch=True),dict(self.req, approve=True),
                    *(dict(self.req,serial=s) for s in [True, 0, -3, 1.0, 2**31, '42', None])]:
            self.assertEqual(self.registry.handle(cmd, available=True, discover=probe),
                             dict(serial=0, status='invalid'))
        probe.assert_not_called()

    def test_busy_returns_without_probing(self):
        probe = Mock()
        self.assertEqual(self.registry.handle(self.req, available=False, discover=probe),
                         dict(serial=1,status='busy'))
        probe.assert_not_called()

    def test_failed_refresh_discards_obsolete_state(self):
        self.call(fixture({agents._SHARED:'3.10.1'}))
        reply = self.registry.handle(self.req, available=True, discover=Mock(side_effect=RuntimeError('private')))
        self.assertEqual(reply, dict(serial=1,status='unavailable'))
        self.assertFalse(self.registry.registered)

    def test_no_process_or_network_is_used(self):
        with patch('subprocess.Popen',side_effect=AssertionError), patch('socket.socket',side_effect=AssertionError):
            reply = self.call(agents.scan(absent, absent))
        self.assertEqual(reply['status'], 'ok')

    def test_remote_root_rejected_before_file_access(self):
        with patch.dict('os.environ', {'LOCALAPPDATA':r'\\invalid-host\share'}), patch.object(Path,'lstat',side_effect=AssertionError):
            with self.assertRaises(OSError):
                agents._file_version(*agents._TARGETS[0])

    def test_only_reviewed_locations(self):
        paths = []
        agents.scan(absent, lambda *args: paths.append(args))
        self.assertEqual(tuple(paths), agents._TARGETS)
        for key, variable, rel in paths:
            self.assertIn(key, ('cursor','grok'))
            self.assertIn(variable, ('LOCALAPPDATA','ProgramFiles','USERPROFILE'))
            self.assertTrue(rel.endswith('.exe'))
            self.assertFalse(Path(rel).is_absolute())
            self.assertNotIn('..',Path(rel).parts)

    def test_codex_discovery_does_not_return_path_or_persist(self):
        center=Mock()
        for method,state in [(None,'found'),('desktop','desktop'),('cli','registered')]:
            center.handle.return_value=dict(status='ok',items=[dict(id='codex',method=method)])
            find=Mock(return_value=('private/path',))
            self.assertEqual(agents.codex_status(find,center),state)
            find.assert_called_once_with('codex')
            center.handle.assert_called_with(dict(action='agents91',cmd='view',serial=1),available=True)

    def test_codex_probe_uncertainty(self):
        center=Mock()
        self.assertEqual(agents.codex_status(lambda k:(),center),'missing')
        center.handle.assert_not_called()
        self.assertEqual(agents.codex_status(Mock(side_effect=OSError('private')),center),'unknown')
        center.handle.return_value=dict(status='storage')
        self.assertEqual(agents.codex_status(lambda k:('example',),center),'unknown')
