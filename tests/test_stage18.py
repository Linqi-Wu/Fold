import json,sqlite3,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
import scheduler as sch
from scheduled_flow import execute,TimedFlow
from phase18_test import rule
from pipeline import SHEET,digest
from test_stage16 import Q,BASIC

IDLE=(set(),12,55)
class ScheduleTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        (self.root/'销售.xlsx').write_bytes(b'book')
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.t=datetime(2026,12,18,16,30)
        self.q=sch.Queue(self.db,self.root,lambda:self.t)
        self.goal='读取“销售.xlsx”，按渠道合计金额，生成日报。'
    def offer(self,**kw):return self.q.preview(rule(**kw))['ticket']
    def add(self,**kw):
        k=self.q.accept(self.offer(**kw));self.q.due();return k
    def tick(self):return self.q.view()['runs'][0]
    def pick(self):return self.q.candidate(IDLE,True)
    def start(self):
        self.add()
        return self.q.claim(self.pick(),IDLE)
    def step(self,cmd,id=1):self.q.command(dict(cmd=cmd,id=id))
    def test_preview_only(self):
        self.offer()
        self.assertEqual(self.q.view(),dict(runs=[],rules=[],unread=0))
    def test_ticket_single(self):
        ticket=self.offer()
        self.q.accept(ticket)
        self.assertRaises(ValueError,self.q.accept,ticket)
    def test_expired(self):
        ticket=self.offer()
        with patch('scheduler.time.monotonic',return_value=1e15):self.assertRaises(ValueError,self.q.accept,ticket)
    def test_replacement(self):
        ticket=self.offer()
        self.offer(prefix='另一份')
        self.assertRaises(ValueError,self.q.accept,ticket)
    def test_invalid_requests(self):
        for kw in [dict(cpu=True),dict(ram=100),dict(cpu=3),dict(out='send'),dict(source='../销售.xlsx'),dict(source='C:/销售.xlsx'),
                   dict(source='失踪.xlsx'),dict(source='http://example.net'),dict(group='金额'),dict(prefix='a/b'),dict(name='password'),
                   dict(link='链接'),dict(follow='销售.xlsx'),dict(when='hour'),dict(when='daily',clock='24:60'),dict(game='C:/x.exe'),
                   dict(when='once',clock='14:00',date='2026-12-18'),dict(mode='plan',goal='删除销售.xlsx'),dict(mode='xxx')]:
            with self.subTest(kw=kw):self.assertRaises(ValueError,self.offer,**kw)
    def test_hidden_auto_fields_not_retained(self):
        self.add(mode='plan',goal=self.goal,source='other.xlsx')
        raw=self.db.execute('select spec from clocks').fetchone()[0]
        self.assertNotIn('other.xlsx',raw)
        self.assertNotIn('ticket',raw)
    def test_clock_exact(self):
        self.add(when='daily',clock='17:00')
        self.assertFalse(self.pick())
        self.t+=timedelta(minutes=30)
        self.q.due();self.q.due()
        self.assertEqual(len(self.q.view()['runs']),1)
        self.assertEqual(self.q.view()['rules'][0]['due'],'2026-12-19 17:00:00')
    def test_weekend(self):
        self.add(when='weekday',clock='12:00')
        self.assertEqual(self.q.view()['rules'][0]['due'],'2026-12-21 12:00:00')
    def test_coalesce(self):
        self.add(when='weekday',clock='17:00')
        self.t=datetime(2026,12,27,12)
        self.q.due()
        self.assertEqual(self.tick()['slot'],'2026-12-25 17:00:00')
        self.assertEqual(len(self.q.view()['runs']),1)
    def test_already_waiting(self):
        self.add(when='daily',clock='17:00')
        for i in range(2):self.t+=timedelta(days=1);self.q.due()
        self.assertEqual([r['state'] for r in self.q.view()['runs']],['queued','skipped'])
    def test_clock_rollback(self):
        self.add(when='daily',clock='17:00')
        self.t+=timedelta(hours=1)
        self.q.due()
        self.t-=timedelta(hours=1)
        self.q.due()
        self.t+=timedelta(hours=1)
        self.q.due()
        self.assertEqual(len(self.q.view()['runs']),1)
    def test_pause_skip(self):
        self.add(when='daily',clock='17:00')
        self.step('pause')
        self.t+=timedelta(days=5,hours=1)
        self.q.due();self.step('resume');self.q.due()
        self.assertFalse(self.pick())
        self.assertEqual(self.q.view()['rules'][0]['due'],'2026-12-24 17:00:00')
    def test_pause_running(self):
        self.add(when='daily',clock='17:00')
        self.t+=timedelta(hours=1);self.q.due()
        self.q.claim(1,IDLE);self.step('pause')
        self.assertFalse(self.q.active(1))
        self.assertRaises(ValueError,self.q.seal,1,{})
    def test_retire(self):
        self.add(when='daily',clock='17:00')
        self.step('retire');self.t+=timedelta(days=1);self.q.due()
        self.assertFalse(self.q.view()['rules'])
        self.assertRaises(ValueError,self.step,'resume')
        self.assertFalse(self.pick())
    def test_once(self):
        self.add(when='once',clock='17:00',date='2026-12-18')
        self.t+=timedelta(days=2)
        self.q.due();self.q.due()
        self.assertEqual(self.pick(),1)
        self.assertFalse(self.q.view()['rules'])
    def test_game_custom(self):
        self.add(game='Other.Exe');self.add()
        self.assertEqual(self.q.candidate(({'other.exe'},1,1),True),2)
        self.assertEqual(self.pick(),1)
    def test_limit_equality(self):
        for load in [None,(set(),85,52),(set(),2,90),({'palworld.exe'},0,0)]:
            self.assertTrue(sch.gate(rule(),load))
    def test_cold_start(self):
        self.assertFalse(self.q.startup_delay(None))
        self.add(game='Foobar.exe',when='weekday',clock='17:00')
        self.assertIn('游戏',self.q.startup_delay(({'foobar.exe'},10,50)))
        self.assertIn('内存',self.q.startup_delay((set(),12,95)))
        self.assertFalse(self.q.startup_delay(IDLE))
        self.step('pause')
        self.assertFalse(self.q.startup_delay(None))
    def test_cold_start_queued(self):
        self.add()
        self.assertIn('游戏',self.q.startup_delay(({'pal.exe'},10,50)))
        self.step('skip')
        self.assertFalse(self.q.startup_delay(({'pal.exe'},10,50)))
    def test_progress_after_cancel(self):
        self.start()
        self.q.progress(1,'正在核对')
        self.assertEqual(self.tick()['note'],'正在核对')
        self.step('skip')
        self.q.progress(1,'新状态')
        self.assertEqual(self.tick()['note'],'已取消本轮')
    def test_recheck(self):
        self.add()
        i=self.pick()
        self.assertIsNone(self.q.claim(i,({'pal.exe'},0,0)))
        self.assertTrue(self.q.claim(i,IDLE))
        self.assertIsNone(self.q.claim(i,IDLE))
    def test_cancel_between_select_and_claim(self):
        self.add();i=self.pick()
        self.step('skip')
        self.assertFalse(self.q.claim(i,IDLE))
    def test_skip_stays_skipped(self):
        self.start();self.step('skip')
        with self.db:self.q.finish(1,'failed','late')
        self.assertEqual(self.tick()['state'],'skipped')
    def test_seal_race(self):
        self.start();self.q.seal(1,{SHEET:'abc'})
        self.assertRaises(ValueError,self.step,'skip')
        self.assertRaises(ValueError,self.step,'retire')
    def test_bounded_restart(self):
        self.start();self.q.reconcile()
        self.assertEqual(self.pick(),1)
        self.q.claim(1,IDLE);self.q.reconcile()
        self.assertFalse(self.pick());self.assertEqual(self.tick()['state'],'failed')
    def test_missing_after_seal(self):
        self.start();self.q.seal(1,{SHEET:'abc'});self.q.reconcile()
        self.assertFalse(self.pick());self.assertEqual(self.tick()['state'],'failed')
    def test_wrong_after_seal(self):
        _,dest=self.start();target=self.root/dest;target.mkdir()
        (target/SHEET).write_bytes(b'other')
        self.q.seal(1,{SHEET:digest(b'ok')});self.q.reconcile()
        self.assertEqual(self.tick()['state'],'failed')
        self.assertEqual((target/SHEET).read_bytes(),b'other')
    def test_extra_after_seal(self):
        _,dest=self.start();target=self.root/dest;target.mkdir()
        (target/SHEET).write_bytes(b'ok');(target/'额外.txt').touch()
        self.q.seal(1,{SHEET:digest(b'ok')});self.q.reconcile()
        self.assertEqual(self.tick()['state'],'failed')
    def test_matching_after_seal(self):
        _,dest=self.start();target=self.root/dest;target.mkdir()
        (target/SHEET).write_bytes(b'ok')
        self.q.seal(1,{SHEET:digest(b'ok')});self.q.reconcile();self.q.reconcile()
        self.assertEqual(self.tick()['state'],'done')
        self.assertEqual(self.q.view()['unread'],1)
        self.step('read');self.assertEqual(self.q.view()['unread'],0)
    def test_reopen_only_plan(self):
        self.add()
        self.assertRaises(ValueError,self.q.reopen,1)
    def test_stop_before_execution(self):
        self.add()
        execute(self.q,1,lambda:IDLE,lambda:True)
        self.assertEqual(self.tick()['state'],'waiting')
    def test_transient_gate_reason_persists(self):
        self.add()
        loads=iter([IDLE,(set(),99,50),IDLE])
        execute(self.q,1,lambda:next(loads),lambda:False)
        self.assertEqual(self.tick()['state'],'waiting')
        self.assertIn('CPU',self.tick()['note'])
        self.assertEqual(self.pick(),1)
    def test_sampler_interval(self):
        sample=sch.Sampler()
        with patch('scheduler._read_load',return_value=IDLE) as read,patch('scheduler.time.monotonic',return_value=1) as clock:
            for i in range(50):self.assertEqual(sample(),IDLE)
            self.assertEqual(read.call_count,1)
            clock.return_value=4
            sample()
            self.assertEqual(read.call_count,2)
    def test_no_plan_auto_read(self):
        self.add(mode='plan',goal=self.goal)
        with patch('orchestration.propose',return_value=dict(Q,source=1)),patch.object(TimedFlow,'authorize') as auth:
            execute(self.q,1,lambda:IDLE,lambda:False)
        auth.assert_not_called()
        self.assertEqual(self.tick()['state'],'review')
        self.assertEqual(self.q.reopen(1),self.goal)
    def test_changed_plan(self):
        self.add()
        orig=TimedFlow.plan
        def changed(flow,goal):
            orig(flow,goal)
            flow.data['source']='other.xlsx'
        with patch('orchestration.propose',return_value=dict(Q,source=1)),patch.object(TimedFlow,'plan',changed),patch.object(TimedFlow,'authorize') as auth:
            execute(self.q,1,lambda:IDLE,lambda:False)
        auth.assert_not_called()
        self.assertIn('授权范围',self.tick()['note'])
    def test_changed_column(self):
        self.add()
        with patch('orchestration.propose',return_value=dict(Q,source=1)),patch('orchestration.workbook',return_value=BASIC),patch('orchestration.columns',return_value=([],[],'区域','件数')),patch.object(TimedFlow,'publish') as publish:
            execute(self.q,1,lambda:IDLE,lambda:False)
        publish.assert_not_called()
        self.assertEqual(self.tick()['state'],'failed')
    def test_halt_during_claim(self):
        self.add()
        def interrupt(flow,goal):self.step('skip')
        with patch.object(TimedFlow,'plan',interrupt):
            execute(self.q,1,lambda:IDLE,lambda:False)
        self.assertEqual(self.tick()['state'],'skipped')
