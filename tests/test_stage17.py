import json,sqlite3,subprocess,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import recovery as r
from recovery_memory import Ledger,diagnose
from pipeline import digest,SHEET,REPORT,PACK,OfficeUnavailable,pack
from web_tools import BrowserUnavailable
from test_stage16 import Q,A,BASIC

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.p=r.RecoveryConductor(self.root,self.db,True)
        self.a=self.p.act
        self.src=self.root/'到货.html'
        self.src.write_bytes(b'<html>')
        self.page=dict(inputs={self.src.name:digest(self.src.read_bytes())},grid=BASIC,source=self.src.name)
        self.req=dict(cmd='read',source=self.src.name,goal='按区域汇总件数',channel='chrome',delivery='pack',dest='日报')
        self.choose=dict(A,steps=['browser','excel','word','zip'])
        self.goal='读取“到货.html”，按区域汇总件数，生成日报并归档。'
        self.ledger=self.p.ledger
        self.counts=dict(xlsx=0,docx=0)
        self.p.native_document=self.native
        self.p.local_document=self.local
    def native(self,kind):
        self.counts[kind]+=1
        return b'generated-'+kind.encode(),dict(engine=r.APPS[kind][0],reason='',sheet=self.p.spec['rows'])
    def local(self,kind):
        return b'local-'+kind.encode(),dict(engine=r.APPS[kind][1],reason='',sheet=self.p.spec['rows'])
    def error(self,fn,*args,**kwargs):
        with self.assertRaises(ValueError):fn(*args,**kwargs)
    def preview(self):
        with patch('pipeline.browse',return_value=self.page),patch('pipeline.completion',return_value=self.choose):
            self.a(self.req)
        return self.p.data['ticket']
    def plan(self,goal=None):
        with patch('orchestration.completion',return_value=Q):
            self.a(dict(cmd='plan16',goal=goal or self.goal))
        return self.p.data['ticket']
    def authorize(self,allow):
        with patch('orchestration.completion',return_value=A):
            self.a(dict(cmd='authorize16',ticket=self.p.data['ticket'],allowSwitch=allow))
    def write(self,t=None):self.a(dict(cmd='write',ticket=t or self.p.data['ticket']))
    def rename(self,**kw):
        self.a(dict(cmd='rename17',ticket=self.p.data['ticket'],dest=kw.get('dest',self.p.data['alternative'])))
    def collision(self):
        dest=self.root/'日报'
        dest.mkdir()
        (dest/'keep').write_bytes(b'owned')
    def test_normal(self):
        self.preview();self.write()
        self.assertEqual(self.p.data['state'],'done')
        self.assertFalse(self.ledger.view()['history'])
        self.assertEqual(self.counts,dict(xlsx=1,docx=1))
    def test_source_change(self):
        self.preview();self.src.write_bytes(b'changed')
        self.error(self.write)
        self.assertEqual(self.counts['xlsx'],0)
        self.assertEqual(self.ledger.view()['history'][0]['cause'],'来源已变化或缺失')
    def test_no_explicit_switch(self):
        self.plan('用 Chrome '+self.goal)
        self.assertFalse(self.p.data['switchable'])
        with patch.object(self.p,'start_browser') as start:
            self.error(self.authorize,True);start.assert_not_called()
    def test_no_switch_by_default(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=BrowserUnavailable()) as start:
            self.error(self.authorize,False);self.assertEqual(start.call_count,1)
        self.assertFalse(self.p.data['ticket'])
    def test_manual_switch_denied(self):
        with patch('pipeline.browse',side_effect=BrowserUnavailable()) as start:
            self.error(self.a,dict(self.req,allowSwitch=True));self.assertEqual(start.call_count,1)
    def test_switch_at_most_once(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=BrowserUnavailable()) as start,patch('recovery.completion',return_value=dict(action='switch')):
            self.error(self.authorize,True)
            self.assertEqual([c.args[-1] for c in start.call_args_list],['chrome','msedge'])
        self.assertTrue(all(x['status']!='已验证' for x in self.ledger.view()['history']))
    def test_click_not_retried(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=TimeoutError()) as start:
            self.error(self.authorize,True)
            self.assertEqual(start.call_count,1)
    def test_approval_source_drift_during_diagnosis(self):
        self.plan()
        def mutate(*args):
            self.src.write_bytes(b'other')
            return dict(action='switch')
        with patch.object(self.p,'start_browser',side_effect=BrowserUnavailable()) as start,patch('recovery.completion',side_effect=mutate):
            self.error(self.authorize,True)
            self.assertEqual(start.call_count,1)
    def test_model_untrusted(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=BrowserUnavailable()) as start,patch('recovery.completion',return_value=dict(action='switch',path='new')):
            self.error(self.authorize,True)
            self.assertEqual(start.call_count,1)
    def test_no_model(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=BrowserUnavailable()) as start,patch('recovery.completion',side_effect=TimeoutError()):
            self.error(self.authorize,True)
            self.assertEqual(start.call_count,1)
    def test_spec_after_switch(self):
        self.plan()
        with patch.object(self.p,'start_browser',side_effect=[BrowserUnavailable(),self.page]),patch('recovery.completion',return_value=dict(action='switch')):
            self.authorize(True)
        self.assertEqual(self.p.recipe['channel'],'msedge')
        self.assertFalse(self.ledger.view()['history'])
        self.write()
        self.assertEqual(self.ledger.view()['history'][0]['status'],'已验证')
    def test_busy_not_learned(self):
        self.preview()
        self.p.native_document=lambda kind:(_ for _ in ()).throw(OfficeUnavailable('busy'))
        self.write()
        self.assertEqual([p['count'] for p in self.ledger.view()['policies']],[0,0])
        self.assertEqual(self.p.data['routes'][0]['engine'],'openpyxl')
    def test_timeout_tool(self):
        self.preview()
        def fail(kind):
            if kind=='docx':raise subprocess.TimeoutExpired('private',5)
            return self.native(kind)
        self.p.native_document=fail
        with patch('recovery.completion',return_value=dict(action='local')) as choose:
            self.write()
            text=str(choose.call_args)
            for x in ('到货.html','日报','东区','13.0','private'):self.assertNotIn(x,text)
        self.assertEqual(self.ledger.policy('docx')['count'],1)
        self.assertEqual(self.ledger.policy('xlsx')['count'],0)
    def test_wrong_sheet_no_recovery(self):
        self.preview()
        self.p.native_document=lambda k:(b'bad',dict(engine='Excel',sheet=[['fake']]))
        with patch.object(self.p,'local_document') as alt:
            self.error(self.write);alt.assert_not_called()
        self.assertFalse(self.p.cache)
        self.assertEqual(self.ledger.view()['history'][0]['cause'],'结果核验失败')
    def test_cache_guard(self):
        self.preview()
        def alter(*a):
            self.p.cache[SHEET]=b'other'
            return dict(action='repeat')
        with patch.object(self.p,'compress',side_effect=TimeoutError()) as z,patch('recovery.completion',side_effect=alter):
            self.error(self.write)
            self.assertEqual(z.call_count,1)
        self.assertFalse((self.root/'日报').exists())
    def test_zip_retry(self):
        self.preview()
        def slow():
            if not hasattr(self,'once'):
                self.once=True
                raise BlockingIOError()
            return pack(self.p.cache)
        with patch.object(self.p,'compress',side_effect=slow) as z,patch('recovery.completion',return_value=dict(action='repeat')):
            self.write()
            self.assertEqual(z.call_count,2)
        self.assertEqual(self.counts,dict(xlsx=1,docx=1))
    def test_zip_budget(self):
        first=self.preview()
        limit=self.p.deadline
        with patch.object(self.p,'compress',side_effect=TimeoutError()) as z,patch('recovery.completion',return_value=dict(action='repeat')):
            self.write()
            self.assertEqual(z.call_count,2)
        self.assertEqual(self.p.deadline,limit)
        self.assertEqual(self.p.data['state'],'preview')
        self.error(self.write,first)
        self.write()
        self.assertEqual(self.counts,dict(xlsx=1,docx=1))
    def test_denied_no_retry(self):
        self.preview()
        with patch.object(self.p,'compress',side_effect=PermissionError()) as z:
            self.error(self.write);self.assertEqual(z.call_count,1)
        self.assertFalse(self.p.data['ticket'])
    def test_bad_archive(self):
        self.preview()
        self.p.compress=lambda:b'invalid-archive'
        self.error(self.write)
        self.assertFalse((self.root/'日报').exists())
    def test_expired(self):
        self.preview();self.p.deadline=time.monotonic()-1
        self.error(self.write)
        self.assertFalse(self.p.cache)
        self.assertFalse(self.p.data['ticket'])
    def test_stop_during_model(self):
        self.preview()
        def stop(*a):
            self.p.interrupted=lambda:True
            return dict(action='repeat')
        with patch.object(self.p,'compress',side_effect=TimeoutError()) as z,patch('recovery.completion',side_effect=stop):
            self.error(self.write);self.assertEqual(z.call_count,1)
        self.assertFalse(self.p.data['ticket'])
    def test_rename_scope(self):
        old=self.preview()
        original=self.p.deadline
        self.collision();self.write()
        self.assertEqual(self.p.data['state'],'rename17')
        self.assertEqual(self.counts['xlsx'],0)
        self.error(self.write,old)
        self.rename()
        self.assertEqual(self.p.deadline,original)
        self.assertEqual(self.p.data['state'],'preview')
        self.assertFalse((self.root/'日报-2').exists())
        self.error(self.write,old);self.write()
        self.assertEqual((self.root/'日报'/'keep').read_bytes(),b'owned')
        self.assertTrue((self.root/'日报-2'/PACK).is_file())
    def test_rename_reject_changes(self):
        self.preview();self.collision();self.write()
        self.error(self.rename,dest='../new')
        self.assertFalse(self.p.data['ticket'])
    def test_rename_source_changed(self):
        self.preview();self.collision();self.write()
        self.src.write_bytes(b'changed')
        self.error(self.rename)
        self.assertFalse(self.p.data['ticket'])
    def test_no_learning_before_commit(self):
        self.preview()
        def fail(k):raise OfficeUnavailable('unavailable')
        self.p.native_document=fail
        with patch.object(self.p,'publish',side_effect=r.Occupied()),patch('recovery.completion',return_value=dict(action='local')):
            self.write()
        self.assertEqual(self.ledger.policy('xlsx')['verified'],0)
        self.a(dict(cmd='clear'))
        self.assertEqual(self.ledger.policy('xlsx')['verified'],0)
        self.assertFalse(self.p.cache)
    def test_learning_cycle(self):
        for route,mode in [('fallback','normal'),('fallback','learned'),('reuse','learned'),('reuse','probe'),('native','normal')]:
            self.ledger.commit({'xlsx':(0,route)})
            self.assertEqual(Ledger(self.db).policy('xlsx')['mode'],mode)
        self.assertEqual(self.ledger.policy('xlsx')['total'],2)
        self.assertEqual(self.ledger.policy('xlsx')['probes'],1)
    def test_success_breaks_streak(self):
        for route in ('fallback','native','fallback'):self.ledger.commit({'xlsx':(0,route)})
        self.assertEqual(self.ledger.policy('xlsx')['count'],1)
    def test_pause_and_old_generation(self):
        self.ledger.setting('docx',False)
        self.ledger.commit({'docx':(1,'fallback')})
        self.assertEqual(self.ledger.policy('docx')['mode'],'paused')
        self.ledger.setting('docx',True)
        self.ledger.commit({'docx':(0,'fallback')})
        self.assertEqual(self.ledger.policy('docx')['count'],0)
        self.error(self.ledger.setting,'docx',1)
        self.error(self.ledger.setting,'foo',True)
    def test_events_closed_set(self):
        self.error(self.ledger.event,'xlsx','timeout','send','ok','Qwen4')
        self.error(self.ledger.event,'source','raw data','halt','failed','规则')
        self.assertFalse(self.ledger.view()['history'])
    def test_vision_diagnosis(self):
        self.assertEqual(diagnose('window',ValueError('窗口图像为空')),('visual','window'))
    def test_injection_fixture_denies_daily_root(self):
        from phase17_injections import TestHost
        self.error(TestHost,self.root,self.db,True)
    def test_zip_prompt_has_preconditions_only(self):
        self.preview()
        original=self.p.compress
        attempts=[]
        def once():
            attempts.append(1)
            if len(attempts)==1:raise TimeoutError()
            return original()
        self.p.compress=once
        with patch('recovery.completion',return_value=dict(action='repeat')) as model:self.write()
        facts=model.call_args.args[1]
        self.assertIn('独立回读',facts['已核验条件'])
        self.assertNotIn('到货.html',str(facts))
        self.assertNotIn('东区',str(facts))
    def test_unchosen_action_stops(self):
        self.preview()
        with patch.object(self.p,'compress',side_effect=TimeoutError()) as make,patch('recovery.completion',return_value=dict(action='halt')):
            self.error(self.write)
            self.assertEqual(make.call_count,1)
        self.assertFalse(self.p.data['ticket'])
    def test_bad_archive_reports_specific_cause(self):
        self.preview()
        self.p.compress=lambda:b'corrupt'
        self.error(self.write)
        self.assertEqual(self.p.data['diagnostics'][-1]['cause'],'结果核验失败')
    def test_recovery_history_not_double_counted(self):
        self.preview()
        with patch.object(self.p,'compress',side_effect=TimeoutError()),patch('recovery.completion',return_value=dict(action='repeat')):
            self.write()
        self.write()
        self.assertEqual([h['status'] for h in self.ledger.view()['history']],['已确认','未恢复'])
    def test_expiration_during_rename(self):
        self.preview();self.collision();self.write()
        self.p.deadline=0
        self.error(self.rename)
        self.assertFalse((self.root/'日报-2').exists())
        self.assertFalse(self.p.data['ticket'])
    def test_directory_race_after_confirm(self):
        self.preview();self.collision();self.write()
        (self.root/'日报-2').mkdir()
        self.error(self.rename)
        self.assertFalse(any((self.root/'日报-2').iterdir()))
    def test_office_busy_does_not_consume_probe(self):
        for action in ['fallback','fallback','reuse','reuse','busy']:self.ledger.commit({'xlsx':(0,action)})
        self.assertEqual(self.ledger.policy('xlsx')['mode'],'probe')
        self.assertEqual(self.ledger.policy('xlsx')['probes'],0)
