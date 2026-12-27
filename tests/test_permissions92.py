"""No account, network, app, real profile, or model access."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from agents91 import AgentCenter
from permissions92 import Gate, scope_for


class PermissionsTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.workspace = self.home/'Workspace'
        (self.workspace/'文档').mkdir(parents=True)
        self.local = self.workspace/'文档'/'记录.md'
        self.local.write_bytes(b'sensitive')
        self.now = 10000
        self.calls = []
        self.restart()
        self.register('codex', 'desktop')
        self.register('dot', 'cloud')

    def restart(self, adapters=None):
        self.agents = AgentCenter(self.home/'Data', None)
        self.gate = Gate(self.agents, self.workspace, clock=lambda:self.now,
                         ticks=lambda:self.now, adapters=adapters)

    def register(self, key, method, cmd='add'):
        extra = dict(method=method) if cmd!='remove' else dict(confirm=True)
        msg = dict(action='agents91', cmd=cmd, serial=1, id=key,
                   revision=self.agents._load()[0], **extra)
        self.assertEqual(self.agents.handle(msg, available=True)['status'], 'ok')

    def send(self, cmd='view', available=True, **kw):
        return self.gate.handle(dict(action='permissions92',cmd=cmd,serial=1,**kw),available=available)

    def request(self, op='read', scope='文档/记录.md', duration='once', key='codex', check=False):
        view = self.send()
        params = dict(id=key, op=op, scope=scope, revision=view['revision'],registry=view['registry'])
        if check:
            return self.send('check',**params)
        return self.send('prepare',duration=duration,**params)

    def confirm(self, preview, **kw):
        return self.send('grant',ticket=preview['ticket'],revision=preview['revision'],
                         registry=preview['registry'],**kw)

    def grant(self,*args,**kw):
        preview = self.request(*args,**kw)
        self.assertEqual(preview['status'],'ok')
        result = self.confirm(preview)
        self.assertEqual(result['status'],'ok')
        return result['revision']

    def run_op(self, op='read', name='文档/记录.md', **kw):
        return self.gate.dispatch('codex','desktop',op,name,**kw)

    def test_register_does_not_grant_and_webview_cannot_execute(self):
        self.assertFalse(self.request(check=True)['allowed'])
        self.assertRaises(PermissionError,self.run_op)
        for cmd in ('dispatch','run','send','grant','resume','delete','approve'):
            self.assertEqual(self.send(cmd,approved=True)['status'],'invalid')
        self.assertEqual(self.request(key='grok')['status'],'unregistered')
        self.assertEqual(self.request('share','cursor')['status'],'unregistered')
        self.assertEqual(self.request('share','codex')['status'],'scope')

    def test_malformed(self):
        for value in (None,{},[],1,True,'x'):
            self.assertEqual(self.gate.handle(value)['status'],'invalid')
            self.assertEqual(self.send('revoke',rule=value,revision=True)['status'],'invalid')
        self.assertEqual(self.send('stop',path='a')['status'],'invalid')
        self.assertFalse(self.gate.halted.is_set())

    def test_preview_bound_to_fields_and_revision(self):
        p = self.request()
        self.assertFalse(self.send()['rules'])
        self.assertEqual(self.confirm(p,scope='bad')['status'],'invalid')
        self.assertEqual(self.confirm(p,available=False)['status'],'busy')
        self.assertEqual(self.confirm(p)['status'],'ok')
        self.assertEqual(self.confirm(p)['status'],'conflict')
        self.assertEqual(self.run_op(),b'sensitive')
        self.assertRaises(PermissionError,self.run_op)

    def test_preview_expired_replaced_and_detached(self):
        p = self.request()
        self.now += 90
        self.assertEqual(self.confirm(p)['status'],'expired')
        p = self.request()
        self.request('create')
        self.assertEqual(self.confirm(p)['status'],'expired')
        p = self.request()
        self.register('codex','cli','change')
        self.assertEqual(self.confirm(p)['status'],'conflict')
        self.assertFalse(self.send()['rules'])

    def test_one_use_concurrent(self):
        self.grant()
        self.assertTrue(self.request(check=True)['allowed'])
        def read(_):
            try:
                return self.run_op()
            except PermissionError:
                return None
        with ThreadPoolExecutor(max_workers=5) as pool:
            self.assertEqual(list(pool.map(read,range(10))).count(b'sensitive'),1)

    def test_create_is_exclusive_and_failure_spends_grant(self):
        self.grant('create','文档/')
        self.assertRaises(FileExistsError,self.run_op,'create',content=b'bad')
        self.assertEqual(self.local.read_bytes(),b'sensitive')
        self.assertFalse(self.send()['rules'])
        self.assertEqual(self.send()['audit'][0]['event'],'fail')
        self.grant('create','文档/')
        new = '文档/第二份.txt'
        self.assertEqual(self.run_op('create',new,content=b'new'),b'new')
        self.assertEqual((self.workspace/new).read_bytes(),b'new')
        self.assertRaises(PermissionError,self.run_op,'read',new)

    def test_direct_children_and_overlap(self):
        self.grant(scope='文档\\',duration='always')
        self.assertEqual(self.request()['status'],'overlap')
        self.assertEqual(self.request(scope='文档/')['status'],'overlap')
        self.assertFalse(self.request(scope='文档/私有/a.txt',check=True)['allowed'])
        self.assertFalse(self.request(scope='文档2/a.txt',check=True)['allowed'])
        self.assertEqual(self.run_op(),b'sensitive')
        self.assertRaises(PermissionError,self.gate.dispatch,'codex','cli','read','文档/记录.md')
        self.assertRaises(PermissionError,self.gate.dispatch,'dot','cloud','read','文档/记录.md')

    def test_reject_bad_scopes(self):
        for op,names in {
            'read':['',None,'..','..\\a.txt','a/../b.md','//pc/a.txt','C:\\test.md',
                    '/a.md','*.txt','.git/x.json','a.txt:hidden.md','x//y.txt','NUL.txt',
                    'COM1.txt','a. /x.md','a/','a.exe','A~1.txt','\u202ex.json'],
            'https':['http://example.org','example.org:443','*.example.org','localhost',
                     '192.0.2.1','a.local','a@b.com','a.example.org/','a.lan','a..org'],
            'app':['cmd','notepad.exe','explorer /c'],'share':['other','codex']}.items():
            for name in names:
                with self.subTest(op=op,name=name):
                    self.assertRaises(ValueError,scope_for,'codex',op,name)

    def test_hard_link_never_read(self):
        other = self.home/'outside.txt'
        other.write_bytes(b'private')
        os.link(other,self.workspace/'alias.txt')
        self.grant(scope='alias.txt')
        self.assertRaises(ValueError,self.run_op,'read','alias.txt')
        self.assertFalse(self.send()['rules'])

    def test_limited_utf8(self):
        self.grant(duration='always')
        for content in (b'x'*1048577,b'\xff'):
            self.local.write_bytes(content)
            self.assertRaises((ValueError,OSError),self.run_op)
            self.grant('create','new.txt')
            self.assertRaises(ValueError,self.run_op,'create','new.txt',content=content)
            self.assertFalse((self.workspace/'new.txt').exists())

    def test_expiry_restart_and_revoke(self):
        self.grant(duration='15m')
        self.grant('create',duration='1h')
        self.now += 899
        self.assertEqual(self.send()['rules'][0]['seconds'],1)
        self.now += 1
        self.assertRaises(PermissionError,self.run_op)
        self.assertEqual(len(self.send()['rules']),1)
        self.now += 2700
        self.assertFalse(self.send()['rules'])
        self.grant(duration='once')
        self.grant('create',duration='15m')
        n = self.grant('share','dot','always')
        self.restart()
        self.assertEqual([r['rule'] for r in self.send()['rules']],[n])
        self.assertEqual(self.send('revoke',revision=n-1,rule=n)['status'],'conflict')
        self.assertFalse(self.send('revoke',available=False,revision=n,rule=n)['rules'])
        self.restart()
        self.assertFalse(self.send()['rules'])

    def test_revoke_both_directions_and_on_readd(self):
        self.grant('share','dot','always')
        self.grant('share','codex',key='dot')
        self.grant(duration='always')
        self.register('dot',None,'remove')
        self.register('dot','cloud')
        self.assertEqual([r['op'] for r in self.send()['rules']],['read'])
        self.register('codex','cli','change')
        self.register('codex','desktop','change')
        self.restart()
        self.assertFalse(self.send()['rules'])

    def test_no_adapter_without_explicit_installation(self):
        for op,name in [('share','dot'),('https','Example.org'),('app','explorer')]:
            self.grant(op,name)
            self.assertTrue(self.request(op,name,check=True)['allowed'])
            self.assertRaises(PermissionError,self.run_op,op,name,approved=True)
        self.assertEqual(len(self.send()['rules']),3)

    def test_directional_share_needs_fresh_approval(self):
        def stub(key,target,content,halted):
            self.assertFalse(halted())
            self.calls.append((key,target))
        self.restart({'share':stub,'app':stub,'https':stub})
        self.grant('share','dot','always')
        self.assertRaises(PermissionError,self.run_op,'share','dot')
        self.assertRaises(PermissionError,self.gate.dispatch,'dot','cloud','share','codex',approved=True)
        self.run_op('share','dot',approved=True)
        self.assertRaises(PermissionError,self.run_op,'share','dot',approved=1)
        self.grant('https','EXAMPLE.ORG')
        self.assertRaises(PermissionError,self.run_op,'https','docs.example.org')
        self.run_op('https','example.org')
        self.grant('app','explorer')
        self.assertRaises(PermissionError,self.run_op,'app','notepad')
        self.run_op('app','explorer')
        self.assertEqual(self.calls,[('codex','dot'),('codex','example.org'),('codex','explorer')])

    def test_stop_overrides_busy_and_persists(self):
        self.grant(duration='always')
        self.grant('create')
        offer = self.request('share','dot')
        stopped = self.send('stop',available=False)
        self.assertTrue(stopped['stopped'])
        self.assertFalse(stopped['rules'])
        self.assertEqual(self.confirm(offer)['status'],'conflict')
        self.restart()
        self.assertRaises(PermissionError,self.run_op)
        self.assertEqual(self.request()['status'],'stopped')
        rev = self.send()['revision']
        self.assertEqual(self.send('resume',confirm=1,revision=rev)['status'],'invalid')
        self.assertEqual(self.send('resume',confirm=True,revision=rev,available=False)['status'],'busy')
        self.assertFalse(self.send('resume',confirm=True,revision=rev)['stopped'])
        self.restart()
        self.assertFalse(self.send()['rules'])
        self.assertFalse(self.send()['stopped'])

    def test_invalid_storage_stays_closed(self):
        self.grant(duration='always')
        for invalid in (b'{}',b'{"schema":1,"schema":1}',b'bad',b'x'*131073):
            self.gate.path.write_bytes(invalid)
            self.restart()
            self.assertTrue(self.gate.halted.is_set())
            self.assertEqual(self.send()['status'],'storage')
            self.assertRaises(PermissionError,self.run_op)
            self.assertEqual(self.gate.path.read_bytes(),invalid)

    def test_failed_policy_write_prevents_side_effect(self):
        self.grant('create','new.txt')
        with patch('permissions92._write',side_effect=OSError('disk full')):
            self.assertRaises(PermissionError,self.run_op,'create','new.txt',content=b'value')
        self.assertFalse((self.workspace/'new.txt').exists())
        self.assertTrue(self.gate.halted.is_set())

    def test_storage_access_error_distinct_from_normal_denial(self):
        self.assertRaises(PermissionError,self.run_op)
        self.assertFalse(self.gate.halted.is_set())
        self.grant()
        with patch('permissions92._write',side_effect=PermissionError('access denied')):
            self.assertRaises(PermissionError,self.run_op)
        self.assertTrue(self.gate.halted.is_set())
        self.assertFalse(self.send()['rules'])

    def test_overlapping_stored_rules_are_rejected(self):
        self.grant(duration='always')
        self.grant(scope='other.md',duration='always')
        data = json.loads(self.gate.path.read_bytes())
        data['rules'][1]['scope'] = '文档/'
        self.gate.path.write_text(json.dumps(data),'utf8')
        self.restart()
        self.assertEqual(self.send()['status'],'storage')
        self.assertRaises(PermissionError,self.run_op)

    def test_audit_redaction_and_cap(self):
        self.grant()
        self.run_op()
        for i in range(101):
            self.assertFalse(self.request('https','private.example.org',check=True)['allowed'])
        events = self.send()['audit']
        self.assertEqual(len(events),100)
        self.assertTrue(all(set(e)=={'ts','id','op','event','rule'} for e in events))
        disk = self.gate.path.read_text('utf8')
        for value in ('private.example.org','sensitive','记录.md'):
            self.assertNotIn(value,disk)
        self.assertEqual(len(json.loads(disk)['audit']),100)
