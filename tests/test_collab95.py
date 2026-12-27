"""Synthetic clients only. No external calls, installations or account lookups."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import patch
import json
import collab95 as c
from agents91 import AgentCenter
from permissions92 import Gate,scope_for


class CollaborationTests(TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home=Path(folder.name).resolve()
        self.agent=AgentCenter(self.home,None)
        self.gate=Gate(self.agent,self.home)
        self.registry('add','codex',0)
        self.registry('add','cursor',1)
        self.calls=[]
        self.t=0
        self.clients={k:(k,) for k in c.CLIENTS}
        def stub(k,exe,prompt,cancel):
            self.calls.append((k,prompt))
            return 'example answer' if k=='codex' else 'REVISE\nCheck edge cases.'
        self.co=c.Collaboration(self.gate,find=self.clients.get,call=stub,clock=lambda:self.t)
        self.addCleanup(self.co.close)

    def registry(self,cmd,k,rev,method='cli'):
        result=self.agent.handle(dict(action='agents91',serial=1,cmd=cmd,id=k,revision=rev,
                                     **({'confirm':True} if cmd=='remove' else {'method':method})),available=True)
        self.assertEqual(result['status'],'ok')
        return result

    def act(self,cmd,**kw):
        return self.co.handle(dict(action='collab95',cmd=cmd,serial=1,**kw))

    def p(self,cmd,**kw):
        return self.gate.handle(dict(action='permissions92',cmd=cmd,serial=1,**kw))

    def grant(self,op='review',duration='once'):
        s=self.p('view')
        scope=dict(revision=s['revision'],registry=s['registry'])
        r=self.p('prepare',id='codex',op=op,scope='cursor',duration=duration,**scope)
        return self.p('grant',ticket=r['ticket'],**scope)['rules'][-1]['rule']

    def draft(self):
        return self.act('draft',text='Make a minimal example')['preview']

    def send(self,v):
        r=self.act('send',ticket=v['ticket'],confirm=True,trustScratch=v['to']=='cursor')
        if r['status']=='ok':
            self.co.worker.join(2)
            self.assertFalse(self.co.running())
            return self.act('view')
        return r

    def review(self):
        return self.act('review',run=self.co.run)

    def test_approved_exact_content_and_one_use(self):
        v=self.draft()
        self.assertFalse(self.calls)
        self.assertEqual(self.send(v)['phase'],'ready')
        self.assertEqual(self.send(v)['status'],'changed')
        self.grant()
        q=self.review()['preview']
        self.assertIn('example answer',q['text'])
        self.assertEqual(len(self.calls),1)
        end=self.send(q)
        self.assertEqual(self.calls,[('codex',v['text']),('cursor',q['text'])])
        self.assertEqual(end['verdict'],'REVISE')
        self.assertFalse(end['allowed'])
        self.assertEqual(self.review()['status'],'changed')
        self.assertNotIn('example answer',str(self.p('view')))
        self.assertEqual(self.act('clear',run=end['run'],confirm=True)['task'],'')
        self.assertFalse(self.co.draft)

    def test_existing_summary_rule_does_not_allow_code(self):
        self.grant('share','always')
        self.send(self.draft())
        self.assertEqual(self.review()['status'],'rule')

    def test_registration_required(self):
        self.registry('change','codex',2,'desktop')
        self.assertEqual(self.act('draft',text='hi')['status'],'register')

    def test_direction(self):
        for pair in [('dot','cursor'),('cursor','codex'),('codex','dot')]:
            with self.assertRaises(ValueError):scope_for(pair[0],'review',pair[1])

    def test_no_hidden_parameters(self):
        for kw in [{'argv':[]},{'memory':'secret'},{'path':'x'},{'shell':True},{'to':'dot'},{'cwd':'/'}]:
            self.assertEqual(self.act('draft',text='example',**kw)['status'],'invalid')
        self.assertFalse(self.calls)

    def test_approval_not_truthy(self):
        v=self.draft()
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=1,trustScratch=False)['status'],'invalid')
        self.assertEqual(self.send(v)['status'],'changed')

    def test_expiry(self):
        v=self.draft()
        self.t=90
        self.assertEqual(self.send(v)['status'],'changed')
        self.assertFalse(self.calls)

    def test_conflicting_approval(self):
        v=self.draft()
        self.draft()
        self.assertEqual(self.send(v)['status'],'changed')

    def test_stale_registration(self):
        v=self.draft()
        self.registry('remove','codex',2)
        self.registry('add','codex',3)
        self.assertEqual(self.send(v)['status'],'changed')

    def test_stop_prevents_dispatch(self):
        v=self.draft()
        self.p('stop')
        self.assertEqual(self.send(v)['status'],'stopped')
        self.assertFalse(self.calls)

    def test_revocation_and_regrant(self):
        rule=self.grant()
        self.send(self.draft())
        v=self.review()['preview']
        self.p('revoke',rule=rule,revision=self.p('view')['revision'])
        self.grant()
        self.assertEqual(self.send(v)['status'],'changed')
        self.assertEqual(len(self.calls),1)

    def test_registry_detaches_review(self):
        self.grant(duration='always')
        self.registry('remove','cursor',2)
        self.assertFalse(self.p('view')['rules'])

    def test_client_changed(self):
        v=self.draft()
        self.clients['codex']=('other',)
        self.assertEqual(self.send(v)['status'],'changed')

    def test_incomplete_install(self):
        self.clients.clear()
        self.assertEqual(self.act('draft',text='test')['status'],'client')

    def test_masked_request(self):
        v=self.act('draft',text='Call 202-555-0181 today')['preview']
        self.assertNotIn('555',v['text'])
        self.assertEqual(self.act('draft',text='Send the password')['status'],'unsafe')

    def test_reply_filter(self):
        for unsafe in ('','api_key = sample','X:\\fixture\\demo','token: hidden','a@b.test','x\u202e','a'*4000):
            with self.assertRaises(c.Denied):c.safe_reply(unsafe)

    def test_unknown_verdict(self):
        self.assertEqual(c.verdict('PASS'),'UNKNOWN')
        self.assertEqual(c.verdict('PASS everywhere\nwhy'),'UNKNOWN')
        self.assertEqual(c.verdict('PASS\nclear'),'PASS')

    def test_runtime_diagnostic_not_copied(self):
        def error(*args):
            raise OSError('internal path')
        self.co.call=error
        r=self.send(self.draft())
        self.assertEqual(r['problem'],'failed')
        self.assertNotIn('internal path',str(r))

    def test_running_cancel_discards_late_output(self):
        waiting=Event()
        self.addCleanup(waiting.set)
        def slow(*args):
            waiting.wait(2)
            return 'late response'
        self.co.call=slow
        v=self.draft()
        r=self.act('send',ticket=v['ticket'],confirm=True,trustScratch=v['to']=='cursor')
        self.assertEqual(self.act('draft',text='again')['status'],'busy')
        self.assertEqual(self.act('cancel',run=c.key())['status'],'changed')
        self.act('cancel',run=r['run'])
        waiting.set()
        self.co.worker.join(2)
        self.assertEqual(self.co.error,'cancelled')
        self.assertFalse(self.co.draft)

    def test_task_is_transient(self):
        self.send(self.draft())
        fresh=c.Collaboration(self.gate,find=lambda k:())
        self.assertFalse(fresh.task)
        for p in self.home.glob('*.json'):
            self.assertNotIn('minimal example',p.read_text('utf8'))

    def test_protocol(self):
        item=dict(type='item.completed',item={'type':'agent_message','text':'final'})
        raw=lambda x:(json.dumps(x)+'\n{"type":"turn.completed"}').encode()
        self.assertEqual(c.parse('codex',raw(item)),'final')
        item['item']['type']='command_execution'
        with self.assertRaises(c.Denied):c.parse('codex',raw(item))
        row=dict(type='result',subtype='success',is_error=False,result='PASS\nvalid')
        self.assertEqual(c.parse('cursor',json.dumps(row).encode()),'PASS\nvalid')
        row['is_error']=True
        with self.assertRaises(c.Denied):c.parse('cursor',json.dumps(row).encode())

    def test_unparseable_output(self):
        for who in c.CLIENTS:
            for raw in (b'',b'null',b'{}',b'bad',b'\xff',b'[]'):
                with self.assertRaises(c.Denied):c.parse(who,raw)

    def test_cursor_policy_shape_and_ask_mode(self):
        client=('node.exe','index.js')
        def local(args,folder,text,cancel,*unused):
            if 'status' in args:
                return b'{"isAuthenticated":true}'
            policy=json.loads((Path(folder)/'.cursor/cli.json').read_bytes())['permissions']
            self.assertEqual(policy['allow'],[])
            self.assertTrue({'Read(*)','Write(*)','Shell(*)'}<=set(policy['deny']))
            self.assertIn('--mode=ask',args)
            self.assertIn('--trust',args)
            c.check_scratch(folder)
            self.assertFalse(set(args)&{'--force','--yolo','--approve-mcps'})
            self.assertNotIn(text,args)
            return b'{"type":"result","subtype":"success","is_error":false,"result":"Synthetic"}'
        with patch.object(c,'locate',return_value=client), patch.object(c,'verify_cursor'), patch.object(c,'execute',local):
            self.assertEqual(c.invoke('cursor',client,'Example',lambda:False),'Synthetic')

    def test_no_review_if_cli_signed_out(self):
        client=('node.exe','index.js')
        with patch.object(c,'locate',return_value=client), patch.object(c,'verify_cursor'), patch.object(c,'execute',return_value=b'{"isAuthenticated":false}') as mock:
            with self.assertRaisesRegex(c.Denied,'login'):
                c.invoke('cursor',client,'Example',lambda:False)
            self.assertEqual(mock.call_count,1)

    def test_workspace_consent_cannot_be_inferred(self):
        self.grant()
        self.send(self.draft())
        ticket=self.review()['preview']['ticket']
        response=self.act('send',ticket=ticket,confirm=True,trustScratch=False)
        self.assertEqual(response['status'],'workspace')
        self.assertEqual(len(self.calls),1)
        self.assertTrue(self.p('view')['rules'])
        self.assertEqual(self.act('send',ticket=ticket,confirm=True,trustScratch=True)['status'],'changed')

    def test_scratch_rejects_attachments_or_policy_change(self):
        with TemporaryDirectory(prefix='fold-review-') as folder:
            root=Path(folder)
            conf=root/'.cursor'
            conf.mkdir()
            path=conf/'cli.json'
            path.write_text('{}',encoding='utf8')
            with self.assertRaises(c.Denied):c.check_scratch(root)
            path.write_text(json.dumps(c.CURSOR_POLICY),encoding='ascii')
            c.check_scratch(root)
            (root/'extra.txt').write_text('should never go to a provider')
            with self.assertRaises(c.Denied):c.check_scratch(root)

    def test_external_path_is_not_a_scratch_folder(self):
        with self.assertRaises(c.Denied):c.check_scratch(self.home)


    def test_codex_registration_without_other_client_checks(self):
        self.registry('remove','codex',2)
        self.registry('remove','cursor',3)
        log=[]
        self.co.find=lambda k:log.append(k) or self.clients[k]
        self.assertEqual(self.act('register',registry=3,confirm=True)['status'],'changed')
        view=self.act('register',registry=4,confirm=True)
        self.assertTrue(view['registered']['codex'])
        self.assertFalse(view['registered']['cursor'])
        self.assertEqual(self.send(self.draft())['draft'],'example answer')
        self.assertEqual(set(log),{'codex'})
        self.assertFalse(self.p('view')['rules'])

    def test_no_automatic_method_change(self):
        self.registry('change','codex',2,'desktop')
        self.assertEqual(self.act('register',registry=3,confirm=True)['status'],'changed')
        self.assertEqual(self.act('view')['method'],'desktop')

    def test_revision_contains_only_current_draft_and_request(self):
        d=self.send(self.draft())
        v=self.act('revise',run=d['run'],text='Use shorter sentences')['preview']
        data=json.loads(v['text'].split('\n',1)[1])
        self.assertEqual(data,{'change':'Use shorter sentences','draft':d['draft']})
        self.assertEqual(len(self.calls),1)
        self.co.call=lambda *a:'Shorter answer'
        end=self.send(v)
        self.assertEqual((end['draft'],end['round']),('Shorter answer',2))
        self.assertNotEqual(end['run'],d['run'])
        self.assertEqual(self.act('clear',run=d['run'],confirm=True)['status'],'changed')

    def test_failed_revision_preserves_draft(self):
        d=self.send(self.draft())
        self.co.call=lambda *a:''
        r=self.send(self.act('revise',run=d['run'],text='Use another example')['preview'])
        self.assertEqual((r['draft'],r['run'],r['round'],r['problem']),(d['draft'],d['run'],1,'format'))

    def file_preview(self,name='结果.txt'):
        return self.act('prepareFile',run=self.co.run,name=name)

    def save(self,v):
        return self.act('createFile',run=self.co.run,ticket=v['ticket'],confirm=True)

    def test_save_and_verify_exact_bytes(self):
        self.co.call=lambda *a:'示例\n"test" & <b>'
        d=self.send(self.draft())
        v=self.file_preview()['filePreview']
        dest=self.home/v['name']
        self.assertEqual(v['text'],d['draft'])
        self.assertFalse(dest.exists())
        r=self.save(v)
        self.assertTrue(r['created'])
        self.assertEqual(dest.read_bytes(),d['draft'].encode())
        self.assertEqual(r['receipt']['sha256'],c.hashlib.sha256(dest.read_bytes()).hexdigest())
        self.assertEqual(self.save(v)['status'],'changed')
        self.assertFalse(self.p('view')['rules'])
        self.act('clear',run=d['run'],confirm=True)
        self.assertTrue(dest.is_file())
        self.assertIsNone(self.act('view')['receipt'])

    def test_expired_file_confirmation(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        self.t+=91
        self.assertEqual(self.save(v)['status'],'changed')
        self.assertFalse((self.home/v['name']).exists())
        self.assertFalse(self.p('view')['rules'])

    def test_reject_replacement_at_both_checks(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        p=self.home/v['name']
        p.write_bytes(b'keep')
        self.assertEqual(self.save(v)['status'],'exists')
        self.assertEqual(self.file_preview()['status'],'exists')
        self.assertEqual(p.read_bytes(),b'keep')

    def test_reject_unsafe_names(self):
        self.send(self.draft())
        for name in ('../out.txt','x\\out.txt','out.cmd','a.txt:stream.txt','NUL.txt','.secret.txt','x'*77+'.txt',None):
            self.assertEqual(self.file_preview(name)['status'],'filename',name)
        self.assertFalse(self.p('view')['rules'])

    def test_no_file_without_current_draft(self):
        self.assertEqual(self.file_preview()['status'],'changed')
        d=self.send(self.draft())
        v=self.file_preview()['filePreview']
        self.act('clear',run=d['run'],confirm=True)
        self.assertEqual(self.save(v)['status'],'changed')
        self.assertFalse((self.home/v['name']).exists())

    def test_save_needs_host_content_and_confirmation(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        for fields in ({'confirm':1},{'confirm':True,'text':'forged'},{'confirm':True,'name':'different.txt'}):
            self.assertEqual(self.act('createFile',run=self.co.run,ticket=v['ticket'],**fields)['status'],'invalid')
        self.assertFalse((self.home/v['name']).exists())

    def test_readback_mismatch_does_not_claim_success(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        with patch.object(self.gate,'_file',return_value=b'wrong'):
            self.assertEqual(self.save(v)['status'],'verify')
        self.assertIsNone(self.act('view')['receipt'])

    def test_file_access_requires_current_registration(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        self.registry('remove','codex',2)
        self.assertEqual(self.save(v)['status'],'register')
        self.assertFalse((self.home/v['name']).exists())

    def test_save_blocked_by_stop(self):
        self.send(self.draft())
        v=self.file_preview()['filePreview']
        self.p('stop')
        self.assertEqual(self.save(v)['status'],'stopped')
        self.assertFalse((self.home/v['name']).exists())
