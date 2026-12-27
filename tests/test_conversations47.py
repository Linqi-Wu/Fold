"""Offline, per-workspace conversation and recovery checks."""
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller
from conversations47 import Archive, LinkedPanels
from panels47 import Panels


class Conversations(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name).resolve()
        self.root=self.base/'Workspace'
        self.mem=self.base/'LocalData'
        self.c=Controller(self.root,self.mem)
        self.addCleanup(self.c.close)
        self.w=self.c.w
        self.a=Archive(self.root,self.mem)
        self.addCleanup(lambda:self.a.close())
        self.panel=LinkedPanels(self.root,None)
        self.saved=[]
        self.focus=[]

    def chat(self,text,sid='',reply='reply',**opts):
        request=dict(action='ask',mode='chat',text=text,thread47=sid,**opts)
        with patch('qwen.api',return_value={'choices':[{'message':{'content':reply}}]}) as call:
            r=self.a.ask(self.c,request,self.focus.append,self.panel,self.saved.append)
            return r,call.call_args.args[1]['messages'][1:]

    def job(self):
        steps=[dict(op='read',path='plan.md',ref='R1'),dict(op='web',path='info.html'),
               dict(op='read',path='pending.md'),dict(op='analyze',path=''),
               dict(op='create',path='out.txt')]
        data=[dict(text='alpha\nsaved'),dict(title='Test',text='local page'),dict(text='pending'),
              dict(refs=['R1-2']),dict(created=True)]
        with self.w.db as db:
            jid=db.execute("""INSERT INTO workflows(goal,root,steps,sources,status,modified)
                    VALUES(?,?,?,?,'done',?)""",('read plan',str(self.root),json.dumps(steps),'{}','today')).lastrowid
            for i,item in enumerate(data,1):
                db.execute('INSERT INTO milestones(job,seq,state,result,stamp) VALUES(?,?,?,?,?)',
                           (jid,i,'waiting' if i==3 else 'done',json.dumps(item),'today'))
        return jid

    def record(self,kind='status'):
        if kind=='status':
            return dict(kind=kind,root='project',branch='main',head='123',changes=[dict(path='file',part='work')],date='today')
        return dict(kind=kind,root='project',entry=dict(path='item'),text='+committed',date='today')

    def test_queued_followup_and_fresh_conversation(self):
        self.chat('first',reply='previous')
        sid=self.saved[-1]['id']
        seq=self.saved[-1]['turns'][-1]['seq']
        with patch.object(self.c,'perform',side_effect=AssertionError),patch('agent.listing',side_effect=AssertionError):
            _,dialog=self.chat('second',sid,queued97=True,after97=seq)
            self.assertEqual([m['content'] for m in dialog],['first','previous','second'])
            self.assertEqual(self.saved[-1]['id'],sid)
            _,dialog=self.chat('观察窗口',queued97=True,after97=0)
            self.assertEqual([m['content'] for m in dialog],['观察窗口'])
            self.assertNotEqual(self.saved[-1]['id'],sid)
            self.assertFalse(self.focus)

    def test_queued_stale_and_nontext_requests_are_refused(self):
        self.chat('first')
        sid=self.saved[-1]['id']
        seq=self.saved[-1]['turns'][-1]['seq']
        self.chat('second',sid)
        with patch.object(self.c,'chat',side_effect=AssertionError):
            for extra in [{},dict(attachments=['note.txt']),dict(origin47=1),dict(once48='old'),
                          dict(temporary47=True),dict(git47='context')]:
                with self.assertRaises(ValueError):self.chat('more',sid,queued97=True,after97=seq,**extra)
            for index in [True,-1,0,1.5,2**53]:
                with self.assertRaises(ValueError):self.chat('more',sid,queued97=True,after97=index)

    def test_queued_turn_never_dispatches_or_uses_pending_state(self):
        self.a.pending69=object()
        with patch.object(self.c,'perform',side_effect=AssertionError),self.assertRaises(ValueError):
            self.chat('create a file',queued97=True,after97=0)
        self.assertFalse(self.saved)

    def test_restart_and_continuation(self):
        self.chat('first',reply='answer')
        sid=self.saved[-1]['id']
        self.a.close()
        self.a=Archive(self.root,self.mem)
        self.assertEqual(self.a.index()['items'][0]['id'],sid)
        _,messages=self.chat('next',sid)
        self.assertEqual([m['content'] for m in messages],['first','answer','next'])
        self.assertEqual(len(self.saved[-1]['turns']),2)
        self.assertFalse(self.c.dialog)

    def test_new_chat_and_context_isolation(self):
        self.chat('blue')
        previous=self.saved[-1]['id']
        _,prompt=self.chat('gold')
        self.assertEqual(len(prompt),1)
        self.assertNotEqual(previous,self.saved[-1]['id'])
        _,prompt=self.chat('again',previous)
        self.assertNotIn('gold',str(prompt))

    def test_more_than_context_window(self):
        sid=''
        for n in range(64):sid=self.a.append(sid,str(n),'response')
        latest=self.a.view(self.w,sid)
        older=self.a.view(self.w,sid,latest['older'])
        self.assertEqual([int(m['ask']) for m in older['turns']+latest['turns']],list(range(64)))
        self.assertEqual(older['older'],0)
        self.assertEqual(len(self.a.context(sid)),12)
        self.assertEqual(self.a.context(sid)[0]['content'],'58')

    def test_search_body_title_paging_and_wildcards(self):
        for i in range(42):
            self.a.append('','原始标题'+str(i),'code_%%' if i==20 else 'other')
        self.assertTrue(self.a.index()['more'])
        self.assertEqual(len(self.a.index(offset=40)['items']),2)
        row,=self.a.index('CODE_%')['items']
        self.a.edit(row['id'],'rename',dict(title='周三事项'))
        self.assertEqual(self.a.index('周三')['items'][0]['title'],'周三事项')
        self.assertEqual(self.a.index('原始标题20')['items'][0]['id'],row['id'])
        self.assertFalse(self.a.index("' OR 1=1")['items'])
        self.a.edit(row['id'],'pin',{})
        self.assertEqual(self.a.index()['items'][0]['id'],row['id'])

    def test_private_not_in_sql_or_next_thread(self):
        for text in ('PRIVATE-ALPHA','PRIVATE-BETA'):
            r,context=self.chat(text,reply='TEMP-ANSWER',temporary47=True)
            self.assertEqual(r,'TEMP-ANSWER')
        self.assertIn('PRIVATE-ALPHA',str(context))
        self.assertEqual(self.saved,[])
        self.assertFalse(self.a.index()['items'])
        self.a.command(self.w,self.panel,dict(cmd='fresh'))
        self.assertFalse(self.a.private)
        _,prompt=self.chat('regular')
        self.assertNotIn('PRIVATE',str(prompt))
        for p in self.mem.glob('*.sqlite3*'):
            self.assertNotIn(b'PRIVATE-ALPHA',p.read_bytes())
            self.assertNotIn(b'TEMP-ANSWER',p.read_bytes())

    def test_private_rejects_tasks(self):
        with self.assertRaises(ValueError):
            self.a.ask(self.c,dict(action='ask',mode='plan',text='read',temporary47=True),
                       self.focus.append,self.panel,self.saved.append)
        self.assertFalse(self.focus)

    def test_no_cross_workspace_access(self):
        sid=self.a.append('','my data','answer')
        other=Archive(self.base/'Elsewhere',self.mem)
        self.addCleanup(other.close)
        self.assertFalse(other.index()['items'])
        for op in (lambda:other.context(sid),lambda:other.edit(sid,'confirm',{}),
                   lambda:other.append(sid,'x','y'),lambda:other.capture(sid,self.record())):
            with self.assertRaises(ValueError):op()

    def test_file_reference_is_not_a_source(self):
        (self.root/'spec.md').write_bytes(b'document')
        (self.root/'private.md').write_bytes(b'other')
        self.chat('请记录“spec.md”')
        self.assertEqual(self.saved[-1]['files'],[dict(path='spec.md',kind='linked')])
        self.assertEqual(self.saved[-1]['sources'],[])

    def test_task_sources_are_from_milestones(self):
        jid=self.job()
        (self.root/'plan.md').write_bytes(b'changed')
        self.chat('continue',origin47=jid)
        sid=self.saved[-1]['id']
        self.assertEqual(self.a.linked(jid),sid)
        item=self.a.command(self.w,self.panel,dict(cmd='lookup',job=jid))['data']
        self.assertEqual([e['path'] for e in item['files']],['plan.md','info.html','out.txt'])
        self.assertEqual([e['excerpt'] for e in item['sources']],['R1-2  saved','local page'])
        self.assertEqual(item['sources'][0]['job'],jid)
        self.assertTrue(item['sources'][0]['cited'])
        self.assertEqual(len(self.a.context(sid)),2)

    def test_task_link_remains_on_failure(self):
        jid=self.job()
        def fail(m,focus):
            focus(jid)
            raise ValueError('stopped')
        with patch.object(self.c,'perform',side_effect=fail),self.assertRaisesRegex(ValueError,'stopped'):
            self.a.ask(self.c,dict(action='ask',text='plan'),self.focus.append,self.panel,self.saved.append)
        self.assertEqual(self.saved[-1]['jobs'],[jid])
        self.assertEqual(self.focus,[jid])
        self.assertFalse(self.a.context(self.saved[-1]['id']))

    def test_failed_chat_is_not_a_completed_pair(self):
        with patch.object(self.c,'perform',side_effect=ValueError('bad')),self.assertRaises(ValueError):
            self.a.ask(self.c,dict(action='ask',text='try'),None,self.panel,self.saved.append)
        self.assertFalse(self.a.index()['items'])
        self.assertEqual(self.c.dialog,[])

    def test_git_handles_only_store_displayed_data(self):
        self.panel.repo=SimpleNamespace(root=self.root,changes=[dict(path='a.md',part='work')])
        state=dict(branch='main',history=[],changes=self.panel.repo.changes,limited=False)
        with patch.object(Panels,'handle',return_value=state):
            self.panel.handle(dict(cmd='status',request=1))
        with patch.object(Panels,'handle',return_value=dict(text='+shown',clipped=False)):
            for serial in range(2,10):
                self.panel.handle(dict(cmd='diff',request=serial,index=0))
        self.chat('question',git47=1)
        sid=self.saved[-1]['id']
        self.assertEqual(len(self.saved[-1]['codes']),1)
        self.assertNotIn(b'+shown',self.a.path.read_bytes())
        with self.assertRaises(ValueError):self.panel.saved(2,True)
        with self.assertRaises(ValueError):self.panel.saved(1,True)
        m=dict(cmd='saveDiff',id=sid,request=9,text='forged')
        row=self.a.command(self.w,self.panel,m)['data']['codes'][0]
        self.assertEqual(self.a.code(sid,row['seq'])['text'],'+shown')
        other=self.a.append('','other','reply')
        with self.assertRaises(ValueError):self.a.code(other,row['seq'])
        self.assertNotIn('shown',str(self.a.context(sid)))

    def test_deduplicate_git_and_limit_loading(self):
        sid=self.a.append('','chat','answer')
        for _ in range(2):self.a.capture(sid,self.record())
        self.a.capture(sid,self.record('diff'))
        view=self.a.view(self.w,sid)
        self.assertEqual(len(view['codes']),2)
        self.assertNotIn('+committed',str(view))
        self.assertEqual(self.a.code(sid,view['codes'][0]['seq'])['text'],'+committed')

    def test_delete_requires_fresh_confirmation_and_preserves_tasks(self):
        jid=self.job()
        sid=self.a.append('','test',job=jid)
        self.a.capture(sid,self.record())
        with self.assertRaises(ValueError):self.a.edit(sid,'remove',{})
        ticket=self.a.edit(sid,'confirm',{})
        self.a.append(sid,'new turn','reply')
        with self.assertRaises(ValueError):self.a.edit(sid,'remove',ticket)
        self.a.edit(sid,'remove',self.a.edit(sid,'confirm',{}))
        self.assertFalse(self.a.index()['items'])
        self.assertFalse(self.a.db.execute('SELECT * FROM captures').fetchone())
        self.assertFalse(self.a.db.execute('SELECT * FROM turns').fetchone())
        self.assertEqual(self.w.job(jid)['id'],jid)
        with self.assertRaises(ValueError):self.a.edit(sid,'remove',ticket)

    def test_invalid_requests(self):
        sid=self.a.append('','test','reply')
        for value in ('  ','line\nbreak','x'*81):
            with self.assertRaises(ValueError):self.a.edit(sid,'rename',dict(title=value))
        with self.assertRaises(ValueError):self.a.command(self.w,self.panel,dict(cmd='arbitrary',id=sid))
        with self.assertRaises(ValueError):self.a.index(offset=-1)
        with self.assertRaises(ValueError):self.a.view(self.w,'/../')
        with self.assertRaises(sqlite3.IntegrityError):
            with self.a.transaction() as db:
                db.execute('INSERT INTO turns(chat,ask,reply,files,stamp) VALUES(?,?,?,?,?)',('missing','q','a','[]',''))
