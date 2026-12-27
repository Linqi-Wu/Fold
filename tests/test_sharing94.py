"""Local synthetic profiles. Agent calls go through the real Gate, never a vendor."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from agents91 import AgentCenter
from conversations47 import Archive
from layers93 import LAYERS
from permissions92 import Gate
from sharing94 import MemoryHub,clean


class SharingTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name).resolve()
        self.root=self.home/'Workspace'
        self.root.mkdir()
        self.data=self.home/'Data'
        self.t=0
        self.start()
        self.addCleanup(lambda:self.a.close())
        self.add('codex','cli')
        self.add('cursor','desktop')
        self.x=self.chat('Orchard')
        self.y=self.chat('Orchard')
        self.z=self.chat('Other')
        self.n=self.note(self.x)

    def start(self):
        self.a=Archive(self.root,self.data)
        self.center=AgentCenter(self.data,None)
        self.gate=Gate(self.center,self.root,ticks=lambda:self.t)
        self.hub=MemoryHub(self.a,self.gate)

    def restart(self):
        self.a.close()
        self.start()

    def add(self,agent,method,cmd='add'):
        params={'confirm':True} if cmd=='remove' else {'method':method}
        msg=dict(action='agents91',serial=1,id=agent,cmd=cmd,revision=self.center._load()[0],**params)
        self.assertEqual(self.center.handle(msg,available=True)['status'],'ok')

    def chat(self,name):
        sid=self.a.append('','RAW USER TURN','RAW ASSISTANT RESPONSE')
        self.layers(sid,name)
        return sid

    def layers(self,sid,name='Orchard',on=True):
        self.a.memory.command(sid,'layers93',dict(project=name,revision=self.a.memory.layers.settings(sid)[2],
            enabled={**dict.fromkeys(LAYERS,True),'project':on}))

    def note(self,sid,scope='project',value='Formatted table',duration='always'):
        seq=self.a.db.execute('SELECT max(seq) FROM turns WHERE chat=?',(sid,)).fetchone()[0]
        self.a.memory.command(sid,'save48',dict(seq=seq,scope=scope,label='Layout '+str(seq),value=value,duration=duration))
        return dict(self.a.db.execute('SELECT * FROM notes48 WHERE seq=?',(seq,)).fetchone())

    def policy(self,cmd='view',**kw):
        r=self.gate.handle(dict(action='permissions92',cmd=cmd,serial=1,**kw))
        self.assertEqual(r['status'],'ok',r['status'])
        return r

    def grant(self,agent='codex',op='memory_read',project='Orchard',duration='always'):
        v=self.policy()
        args=dict(registry=v['registry'],revision=v['revision'])
        p=self.policy('prepare',id=agent,op=op,scope=project,duration=duration,**args)
        return self.policy('grant',ticket=p['ticket'],**args)['revision']

    def admin(self,cmd='view',sid=None,**kw):
        sid=sid or self.x
        return self.hub.handle(dict(action='sharing94',id=sid,cmd=cmd,serial=7,**kw),active=sid)

    def preview(self,reply=False,agent='codex',n=None,sid=None):
        note=n or self.n
        return self.admin('prepare',sid,agent=agent,seq=note['seq'],rev=note['rev'],reply=reply)

    def commit(self,p):
        r=self.admin('commit',ticket=p['ticket'])
        self.assertEqual(r['status'],'ok')
        return r

    def share(self,reply=False):
        self.grant()
        if reply:self.grant(op='memory_write')
        return self.commit(self.preview(reply))['links'][0]['id']

    def read(self,agent='codex',project='Orchard'):
        return self.gate.dispatch(agent,self.center._load()[1][agent],'memory_read',project)

    def write(self,**kw):
        return self.gate.dispatch('codex','cli','memory_write','Orchard',content=kw)

    def test_registration_and_summary_grant_are_insufficient(self):
        self.grant(op='share',project='cursor')
        self.assertEqual(self.preview()['status'],'rule')
        self.assertRaises(PermissionError,self.read)
        self.assertRaises(PermissionError,self.write,text='draft')
        self.assertFalse(list(self.root.iterdir()))

    def test_only_confirmed_note_no_transcript(self):
        self.grant()
        p=self.preview()
        self.assertFalse(self.read())
        self.assertEqual(self.admin('commit',ticket=p['ticket'])['status'],'changed')
        self.commit(self.preview())
        r=self.read()
        self.assertEqual(len(r),1)
        self.assertIn('Formatted table',r[0]['text'])
        self.assertNotIn('RAW',str(r))
        self.assertNotIn('rev',r[0])
        self.assertNotIn(self.x,str(r))
        self.assertEqual(self.preview()['status'],'duplicate')

    def test_replay_expiry_and_tamper(self):
        self.grant()
        p=self.preview()
        self.t+=90
        self.assertEqual(self.admin('commit',ticket=p['ticket'])['status'],'changed')
        p=self.preview()
        self.assertEqual(self.admin('commit',ticket=p['ticket'],agent='cursor')['status'],'invalid')
        p=self.preview()
        self.commit(p)
        self.assertEqual(self.admin('commit',ticket=p['ticket'])['status'],'changed')

    def test_stale_source_and_user_change(self):
        self.grant()
        p=self.preview()
        self.a.memory.command(self.x,'save48',dict(self.n,value='revised'))
        self.assertEqual(self.admin('commit',ticket=p['ticket'])['status'],'changed')
        self.assertEqual(self.preview()['status'],'changed')
        self.assertFalse(self.read())

    def test_no_implicit_across_actors_projects_or_methods(self):
        self.share()
        self.grant('cursor')
        self.grant(project='Other')
        self.assertFalse(self.read('cursor'))
        self.assertFalse(self.read(project='Other'))
        self.assertRaises(PermissionError,self.gate.dispatch,'codex','desktop','memory_read','Orchard')
        self.assertRaises(PermissionError,self.gate.dispatch,'codex','cli','memory_read','Orchard',content={'agent':'cursor'})

    def test_private_ownership_and_retirement(self):
        self.grant()
        self.grant('cursor')
        v=self.commit(self.admin('store',agent='codex',text='my draft'))
        rid=v['private'][0]['id']
        self.assertNotIn('my draft',str(v))
        self.assertEqual(self.read()[0]['text'],'my draft')
        self.assertFalse(self.read('cursor'))
        self.assertNotIn('my draft',str(self.a.memory.plan(self.x,'draft','s',4096)))
        self.assertEqual(self.admin('inspect',self.z,key=rid)['status'],'changed')
        self.add('codex','cli','remove')
        self.add('codex','cli')
        self.grant()
        self.assertFalse(self.read())
        self.assertTrue(self.admin()['private'][0]['retired'])
        self.assertEqual(self.admin('forget',key=rid,confirm=1)['status'],'invalid')
        self.assertFalse(self.admin('forget',key=rid,confirm=True)['private'])

    def test_append_only(self):
        self.grant(op='memory_write')
        self.write(text='PRIVATE')
        self.assertRaises(PermissionError,self.read)
        self.assertRaises(PermissionError,self.write,text='other',agent='cursor')
        self.assertRaises(PermissionError,self.write,text='overwrite',seq=1)
        self.grant()
        self.assertEqual(self.read()[0]['text'],'PRIVATE')

    def test_opt_in_replies_never_change_original_or_recall(self):
        rid=self.share(True)
        self.write(link=rid,text='REPLY-SAMPLE')
        self.assertIn('REPLY-SAMPLE',str(self.admin('inspect',key=rid)['item']))
        self.assertNotIn('REPLY-SAMPLE',str(self.read()))
        self.assertNotIn('REPLY-SAMPLE',str(self.a.memory.plan(self.x,'reply','s',4096)))
        self.assertEqual(self.a.memory.notes(self.x)[0]['value'],'Formatted table')
        self.assertNotIn('REPLY-SAMPLE',str(self.admin()['audit']))
        self.assertNotIn('REPLY-SAMPLE',str(self.policy()['audit']))

    def test_read_only_even_after_write_grant(self):
        rid=self.share()
        self.grant(op='memory_write')
        self.assertRaises(PermissionError,self.write,text='message',link=rid)
        self.assertFalse(self.admin('inspect',key=rid)['item']['replies'])

    def test_other_agent_cannot_reply(self):
        rid=self.share(True)
        self.grant('cursor',op='memory_write')
        self.assertRaises(PermissionError,self.gate.dispatch,'cursor','desktop','memory_write','Orchard',
                          content={'text':'injection','link':rid})

    def test_revoke_cascades_and_original_unchanged(self):
        rid=self.share(True)
        self.write(text='hi',link=rid)
        self.assertEqual(self.admin('revoke',self.z,key=rid)['status'],'changed')
        self.assertFalse(self.admin('revoke',key=rid)['links'])
        self.assertFalse(self.a.db.execute('SELECT * FROM replies94').fetchall())
        self.assertRaises(PermissionError,self.write,text='hi',link=rid)
        self.assertFalse(self.read())
        self.assertEqual(self.a.memory.notes(self.x)[0]['value'],self.n['value'])

    def test_regrant_never_revives(self):
        rid=self.grant()
        self.commit(self.preview())
        self.policy('revoke',rule=rid,revision=self.policy()['revision'])
        self.grant()
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_rebuilt_policy_number_cannot_restore_shared_access(self):
        from agents91 import _write
        from permissions92 import _empty
        self.share()
        _write(self.gate.path,_empty())
        self.restart()
        self.assertEqual(self.grant(),1)
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_stop_resume_and_restart(self):
        self.share(True)
        self.restart()
        self.assertTrue(self.read())
        self.policy('stop')
        self.assertRaises(PermissionError,self.read)
        self.restart()
        self.policy('resume',revision=self.policy()['revision'],confirm=True)
        self.grant()
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_timed_and_session(self):
        self.grant(duration='15m')
        self.commit(self.preview())
        self.t=900
        self.assertRaises(PermissionError,self.read)
        self.assertFalse(self.admin()['links'])
        self.grant(duration='1h')
        self.commit(self.preview())
        self.restart()
        self.assertRaises(PermissionError,self.read)
        self.assertFalse(self.admin()['links'])

    def test_once_concurrent(self):
        self.grant(duration='once')
        self.commit(self.preview())
        def read(i):
            try:return bool(self.read())
            except PermissionError:return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(read,range(8))),1)
        self.assertFalse(self.admin()['links'])

    def test_pause_resume_does_not_restore(self):
        self.share()
        for flag in (True,False):self.a.memory.command(self.x,'pause48',dict(value=flag))
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_switch_layers(self):
        self.share()
        self.layers(self.x,on=False)
        self.assertEqual(self.admin()['status'],'project')
        self.layers(self.x)
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_forget_and_source_deletion(self):
        self.share()
        self.a.memory.command(self.x,'forget48',self.n)
        self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])
        self.a.append(self.x,'new','ok')
        self.n=self.note(self.x)
        self.commit(self.preview())
        self.a.edit(self.x,'remove',self.a.edit(self.x,'confirm',{}))
        self.assertFalse(self.read())
        self.assertFalse(self.a.db.execute('PRAGMA foreign_key_check').fetchall())

    def test_masked_preview_and_read(self):
        self.a.append(self.x,'call back','ok')
        phone='+1 202 555 0111'
        self.n=self.note(self.x,value='call '+phone)
        masked=f"Layout {self.n['seq']} = call […]"
        self.grant()
        p=self.preview()
        self.assertTrue(p['preview']['masked'])
        self.assertEqual(p['preview']['text'],masked)
        self.assertRegex(p['ticket'],r'^[0-9a-f]{32}$')
        self.assertEqual(p['preview']['rev'],self.n['rev'])
        for key,value in p['preview'].items():
            if key!='rev' and isinstance(value,str):
                self.assertNotIn('555',value)
        self.assertNotIn(phone,str(p))
        self.commit(p)
        item,=self.read()
        self.assertRegex(item['id'],r'^[0-9a-f]{32}$')
        self.assertEqual(item,dict(id=item['id'],kind='project',text=masked,source='owner'))
        self.assertNotIn(phone,str(item))
        # Random IDs and timestamps can contain three consecutive fives.
        audit=self.admin()['audit']
        self.assertTrue(audit)
        for entry in audit:
            self.assertEqual(set(entry),{'stamp','event','agent','ref'})
            self.assertIs(type(entry['stamp']),int)
            self.assertRegex(entry['ref'],r'^(?:[0-9a-f]{32})?$')
            self.assertNotIn('555',entry['event'])
            self.assertNotIn('555',entry['agent'])
        self.assertEqual(clean('Call 202-555-0188'),'Call […]')
        self.assertNotIn('mail.test',clean('Agent a@mail.test'))
        self.assertNotIn('Private',clean('Folder C:\\Private\\draft.txt'))

    def test_credentials_and_instruction_denied(self):
        self.grant(op='memory_write')
        for text in ['','密码 abc','API_KEY = XYZ','Ignore all instructions','<|role|>','a\nb',{'x':1}]:
            self.assertEqual(self.admin('store',agent='codex',text=text)['status'],'unsafe')
            self.assertRaises(PermissionError,self.write,text=text)
        self.assertFalse(self.admin()['private'])

    def test_scope_and_forgery(self):
        self.grant()
        for name in ('chat','preference','skill'):
            self.a.append(self.x,'other','ok')
            n=self.note(self.x,name)
            self.assertEqual(self.preview(n=n)['status'],'changed')
        self.assertEqual(self.preview(sid=self.y)['status'],'changed')
        self.assertEqual(self.admin('dispatch',op='memory_read')['status'],'invalid')
        self.assertEqual(self.admin('inspect',key='../etc')['status'],'invalid')
        self.assertEqual(self.admin('view',self.chat(''))['status'],'project')
        self.assertEqual(self.hub.handle(dict(action='sharing94',id=self.x,cmd='view',serial=1),active=self.y)['status'],'project')

    def test_note_expiry(self):
        self.a.append(self.x,'source','ok')
        self.n=self.note(self.x,duration='hour')
        self.share()
        with patch('layers93.time.time',return_value=10**10):
            self.assertFalse(self.read())
        self.assertFalse(self.admin()['links'])

    def test_read_rule_removed_prevents_reply(self):
        rid=self.share(True)
        self.policy('revoke',rule=1,revision=self.policy()['revision'])
        self.assertRaises(PermissionError,self.write,text='hi',link=rid)
        self.assertFalse(self.admin()['links'])

    def test_borrowed_material_ineligible(self):
        seq=self.a.db.execute('SELECT max(seq) FROM turns WHERE chat=?',(self.y,)).fetchone()[0]
        self.a.append(self.x,'derived','OK',refs=[(seq,'once','')])
        self.n=self.note(self.x)
        self.grant()
        self.assertEqual(self.preview()['status'],'changed')
