"""Behavioral regression tests for protected, resumable Mission sessions."""
from unittest.mock import patch
import json
import test_stage24 as src
from resume25 import Resumable
from pipeline import digest

class Resume(src.Base):
    def setUp(self):
        super().setUp()
        self.m=self.session()
        for name,value in [('workbook',src.GRID),('columns',(src.GRID[0],['金额','预算'],'门店','金额'))]:
            p=patch('mission24.'+name,return_value=value)
            setattr(self,name,p.start())
            self.addCleanup(p.stop)
    def session(self,root=None):
        return Resumable(root or self.root,self.db,True,set(),clock=lambda:self.time,model=src.fake)
    def start(self,goal=src.BASE+'，生成报告'):
        self.act('start',goal=goal)
    def prepare(self):
        self.start()
        self.act('authorize',sources=[0],dest='新建')
    def open(self,k=1):
        item=next(t for t in self.m.view()['waiting'] if t['id']==k)
        self.act('open25',id=k,rev=item['rev'])
        self.assertEqual(self.m.state,'restore')
    def reboot(self):
        self.m=self.session()
        self.open()
    def test_plan(self):
        self.start()
        self.reboot()
        self.act('continue25')
        self.assertEqual(self.m.state,'review')
        self.workbook.assert_not_called()
    def test_missing(self):
        self.start('读取“新.xlsx”，按门店合计金额')
        self.assertEqual(self.m.state,'missing')
        self.reboot()
        (self.root/'新.xlsx').write_bytes(b'fixture')
        self.act('continue25')
        self.assertEqual(self.m.state,'review')
    def test_no_repeated_computation(self):
        self.prepare();spec=self.m.spec
        self.reboot()
        self.assertIsNone(self.m.data['table'])
        self.deny('write')
        self.act('continue25')
        self.assertEqual(self.m.spec,spec)
        self.workbook.assert_called_once()
        self.columns.assert_called_once()
        self.assertEqual(self.m.state,'preview')
        self.assertFalse((self.root/'新建').exists())
    def test_ticket_revoked(self):
        self.prepare();old=self.m.data['ticket']
        self.reboot()
        for cmd in ['continue25','clear','park','write']:
            self.assertRaises(ValueError,self.m.act,dict(cmd=cmd,ticket=old))
        self.act('continue25')
        self.assertNotEqual(self.m.data['ticket'],old)
        self.assertRaises(ValueError,self.m.act,dict(cmd='write',ticket=old))
    def test_expired(self):
        self.prepare();self.time+=900
        self.deny('write')
        self.act('park');self.open()
        self.time+=300
        self.deny('continue25')
        self.act('park');self.open();self.act('continue25')
        self.assertEqual(self.m.state,'preview')
        self.assertEqual(self.m.expires,self.time+300)
    def test_park_switch(self):
        self.prepare()
        self.deny('list25')
        self.deny('open25',id=1,rev=self.m.rev)
        self.act('park')
        self.start(src.BASE+'，只回答')
        self.act('park')
        self.assertEqual(len(self.m.view()['waiting']),2)
        self.open(2);self.act('continue25');self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'done')
        self.assertEqual(len(self.m.view()['waiting']),1)
        self.open(1);self.act('continue25')
        self.assertEqual(self.m.data['dest'],'新建')
    def test_park_fails_on_stale_ticket(self):
        self.prepare()
        self.assertRaises(ValueError,self.m.act,dict(cmd='park',ticket=''))
    def test_discard(self):
        self.prepare();rev=self.m.rev
        self.act('clear')
        self.assertFalse(self.m.view()['waiting'])
        self.deny('open25',id=1,rev=rev)
        self.assertEqual(self.db.execute('SELECT phase,card,body FROM missions25').fetchone(),('cancelled',None,None))
    def test_explicit_files_changed(self):
        self.prepare()
        self.file.write_bytes(b'changed')
        self.reboot()
        self.deny('continue25')
        self.assertEqual(self.m.state,'failed')
        self.assertIsNone(self.m.data['table'])
        self.assertFalse((self.root/'新建').exists())
        self.act('refresh')
        self.assertEqual(self.m.state,'review')
        self.assertEqual(self.m.key,1)
    def test_missing_selected(self):
        self.prepare();self.file.rename(self.root/'old.xlsx')
        self.reboot();self.deny('continue25')
        self.assertEqual(self.m.state,'failed')
    def test_paused_between_steps(self):
        self.m.interrupted=lambda:bool(self.m.inputs)
        self.prepare()
        self.assertEqual(self.m.state,'paused')
        self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'preview')
        self.workbook.assert_called_once()
    def test_columns(self):
        self.columns.return_value=(src.GRID[0],['金额','预算'],'门店','')
        self.prepare();self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'columns')
        self.act('select',group=0,measure=1)
        self.assertEqual(self.m.data['table']['total'],'1600')
        self.workbook.assert_called_once()
        self.columns.assert_called_once()
    def test_dir_conflict(self):
        self.prepare()
        occupied=self.root/'新建'
        occupied.mkdir()
        self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'rename')
        self.act('rename',dest='其他')
        self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'preview')
        self.assertEqual(self.m.data['dest'],'其他')
    def test_revoked_skill(self):
        self.m.book.save('计算',src.spec())
        self.act('reuse',id=1)
        self.act('authorize',sources=[0],dest='新建')
        self.reboot()
        self.m.book.toggle(1,False)
        self.m.book.toggle(1,True)
        self.deny('continue25')
        self.assertEqual(self.m.state,'failed')
    def test_reuse_version(self):
        self.m.book.save('计算',src.spec())
        self.act('reuse',id=1)
        self.act('authorize',sources=[0],dest='新建')
        self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'preview')
    def test_if_interrupted_at_negative_gate(self):
        self.start(src.BASE+'，合计超过 101 元才生成报告，否则只回答')
        def crash():
            if self.m.data.get('met') is False:raise SystemExit
        self.m.progress=crash
        self.assertRaises(SystemExit,self.act,'authorize',sources=[0],dest='新建')
        self.reboot();self.act('continue25')
        self.assertEqual(self.m.state,'done')
        self.assertFalse(self.m.data['met'])
        self.assertFalse(self.m.data['files'])
        self.assertFalse(self.m.view()['waiting'])
    def test_stale_snapshot(self):
        self.prepare();old=self.m.rev
        self.reboot();self.act('continue25')
        self.act('park');self.deny('open25',id=1,rev=old)
        for n in [True,'1',0,None,1.0,2**64]:
            self.deny('open25',id=n,rev=old)
    def test_simultaneous_review(self):
        self.prepare()
        a=self.m
        self.reboot()
        b=self.m
        self.reboot()
        self.act('continue25')
        self.assertRaises(ValueError,b.act,dict(cmd='continue25',ticket=b.data['ticket']))
        self.assertRaises(ValueError,a.act,dict(cmd='write',ticket=a.data['ticket']))
        self.assertFalse((self.root/'新建').exists())
    def test_workspace_isolation(self):
        self.prepare()
        self.assertFalse(self.session(self.root/'other').view()['waiting'])
    def desktop_preview(self):
        self.start(src.BASE+'，追加技能“观测巡检”的窗口读数，生成报告')
        with patch.object(self.m,'find_window'):
            self.act('authorize',sources=[0],skill=0,dest='新建')
        self.m.data.update(metrics=[dict(name='在线设备',value='7961')],windows=['旧窗口'])
        self.m.finish_node('读数已确认')
        self.m.advance()
        self.assertEqual(self.m.state,'preview')
    @patch('mission24.signatures',return_value=[src.DESK])
    def test_verified_window_must_reselect(self,_):
        self.desktop_preview()
        point=json.dumps(self.m.ledger.get(1,self.m.rev)[2],ensure_ascii=False)
        for x in ('7961','旧窗口','metrics','ticket','window'):self.assertNotIn(x,point)
        self.reboot()
        with patch.object(self.m,'find_window') as find:
            self.act('continue25')
            find.assert_called_once()
        self.assertEqual(self.m.pending,['desktop','delivery'])
        self.assertFalse(self.m.data['metrics'])
        self.deny('write')
    @patch('mission24.signatures',return_value=[src.DESK])
    def test_changed_window_skill(self,versions):
        self.desktop_preview()
        self.reboot()
        versions.return_value=[dict(src.DESK,rev=2)]
        with patch.object(self.m,'find_window') as find:
            self.deny('continue25')
            find.assert_not_called()
        self.assertEqual(self.m.state,'failed')
    def test_drift_after_resume(self):
        self.prepare()
        self.reboot()
        self.act('continue25')
        self.file.write_bytes(b'new')
        self.deny('write')
        self.assertFalse((self.root/'新建').exists())
    def test_drift_in_link_target(self):
        for x in ('入口.html','表格.html'):(self.root/x).write_bytes(b'fixture')
        self.start('用 Chrome 读取“入口.html”，点击链接“明细”，按门店汇总金额，生成报告')
        h=digest(b'fixture')
        with patch('mission24.read_table',return_value=(src.GRID,{'入口.html':h,'表格.html':h},'Chrome','Holo')):
            self.act('authorize',sources=[0],dest='新建',link='明细')
        self.reboot()
        (self.root/'表格.html').write_bytes(b'updated')
        self.deny('continue25')
        self.assertEqual(self.m.state,'failed')
        self.assertIsNone(self.m.data['table'])
    def test_encrypted(self):
        self.prepare()
        card,body=self.db.execute('SELECT card,body FROM missions25').fetchone()
        self.assertTrue(all('明细.xlsx'.encode() not in b for b in (card,body)))
        snap=self.m.ledger.get(1,self.m.rev)[2]
        raw=json.dumps(snap)
        self.assertFalse(any(k in raw for k in ['ticket','expires','handle','window','metrics','events','verified','slots','options']))
        self.assertIsNone(snap['grid'])
    def test_corrupt_row(self):
        self.prepare();self.act('park');self.start();self.act('park')
        with self.db:self.db.execute("UPDATE missions25 SET card=x'0001',body=x'01' WHERE id=1")
        self.assertEqual(self.m.view()['waiting'][-1]['phase'],'broken')
        self.deny('open25',id=1,rev=self.db.execute('SELECT rev FROM missions25 WHERE id=1').fetchone()[0])
        self.open(2)
    def test_foreign_row(self):
        self.start();self.act('park');self.start();self.act('park')
        with self.db:self.db.execute('UPDATE missions25 SET body=(SELECT body FROM missions25 WHERE id=1) WHERE id=2')
        self.deny('open25',id=2,rev=1)
    def test_save_failed(self):
        with patch('checkpoint25.protect',side_effect=ValueError('不可用')):
            self.deny('start',goal=src.BASE)
        self.assertEqual(self.m.state,'failed')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM missions25').fetchone()[0],0)
    def committed(self,files):
        self.prepare()
        self.m.on_commit({k:digest(b'body') for k in self.m.data['files']},['Excel','Word'])
        dest=self.root/'新建'
        if files is not None:
            dest.mkdir()
            for k,v in files.items():(dest/k).write_bytes(v)
        self.reboot()
        self.assertEqual(self.m.phase,'publishing')
    def blocked(self,files):
        self.committed(files)
        self.deny('continue25')
        self.assertEqual(self.m.state,'failed')
        for cmd in ['write','refresh','rename']:self.deny(cmd)
        self.act('park');self.open()
        self.assertEqual(self.m.phase,'publishing')
    def test_absent(self):self.blocked(None)
    def test_partial(self):self.blocked({'报告.docx':b'body'})
    def test_extra(self):self.blocked({'报告.docx':b'body','汇总.xlsx':b'body','多余.txt':b'x'})
    def test_changed(self):self.blocked({'报告.docx':b'body','汇总.xlsx':b'updated'})
    def test_exact(self):
        self.committed({'报告.docx':b'body','汇总.xlsx':b'body'})
        with patch('mission24.Delivery.deliver',side_effect=AssertionError):
            self.act('continue25')
        self.assertEqual(self.m.state,'done')
        self.assertFalse(self.m.view()['waiting'])
        self.assertFalse(self.m.data['canSave'])
        self.deny('write')
