"""Independent, offline checks. Never launch a visible window or a model."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,random,subprocess
import real_bench as bench
from real_cases import BrowserTask,recovery,choose
from server import RUN
from office_flow import office_plan,buckets
from office_tools import create_document,inspect_document
from skills_local import dispatch
from web_tools import browse

def row(key='task',status='pass',seconds=2,retry=0):
    return dict(group=key,id='item',status=status,seconds=seconds,evidence=dict(retries=retry),detail='test')
class Metrics(TestCase):
    def test_distinct_groups(self):
        s=bench.summarize([row(),row('guard'),row('recovery'),row(status='skip',seconds=85)])
        self.assertEqual((s['task']['tested'],s['task']['skips'],s['task']['median']),(1,1,2))
        self.assertEqual(s['guard']['passed'],1)
    def test_no_denominator(self):
        s=bench.summarize([row(status='skip')])['task']
        self.assertEqual(s['tested'],0)
        self.assertIsNone(s['p95'])
        self.assertIsNone(s['median'])
    def test_failures_in_latency(self):
        s=bench.summarize([row(seconds=1),row(status='fail',seconds=13)])['task']
        self.assertEqual((s['median'],s['p95'],s['passed'],s['tested']),(7,13,1,2))
    def test_recovered_is_not_first(self):
        s=bench.summarize([row(retry=1),row(),row(status='fail')])['task']
        self.assertEqual((s['first'],s['passed']),(1,2))
    def test_no_simulations_in_review(self):
        self.assertFalse(list(bench.review([row('recovery',retry=1),row('guard'),row(status='skip')])))
    def test_no_automatic_training(self):
        queue=list(bench.review([row(status='fail'),row(retry=1)]))
        self.assertEqual(len(queue),2)
        self.assertTrue(all(not x['train'] for x in queue))
    def test_unique_ids(self):
        self.assertEqual(len({x[0] for x in bench.SUITE}),len(bench.SUITE))
    def test_no_secondary_no_run(self):
        with patch('real_bench.secondary_screen.target',side_effect=RuntimeError):
            self.assertRaises(RuntimeError,bench.new_folder)
    def test_worker_timeout(self):
        with patch('real_bench.subprocess.run',side_effect=subprocess.TimeoutExpired('test',85)):
            with self.assertRaisesRegex(ValueError,'超时'):bench.isolated(RUN,'excel','1',{})
    def test_worker_skip_not_success(self):
        response=SimpleNamespace(returncode=0,stdout=b'{"status":"skip","detail":"busy","evidence":{}}')
        with patch('real_bench.subprocess.run',return_value=response):
            self.assertRaises(bench.cases.Skip,bench.isolated,RUN,'folder','1',{})
    def test_reject_other_worker_names(self):
        from real_worker import main
        self.assertEqual(main('custom'),2)
        self.assertEqual(main('excel'),2)
    def test_replay_requires_recent(self):
        with patch('real_bench.recent',return_value=[]):
            self.assertRaises(ValueError,bench.replay,'old','excel')
    def test_replay_requires_known_case_and_integer_seed(self):
        for seed,key in [(True,'edge'),(7,'wps'),(7,'../folder'),(2**32,'edge')]:
            with patch('real_bench.recent',return_value=[dict(id='run',seed=seed)]):
                self.assertRaises(ValueError,bench.replay,'run',key)
    def test_replay_regenerates_only_from_seed(self):
        with patch('real_bench.recent',return_value=[dict(id='run',seed=45,rows=['ignore'])]),patch('real_bench.new_folder',return_value=RUN),patch('real_bench.run') as execute:
            bench.replay('run','edge')
            args=execute.call_args.kwargs
            self.assertEqual((args['parent'],args['seed'],args['suite']),('run',45,[bench.SUITE[0]]))
    def test_miss_recorded_only_after_check(self):
        from grounding import checked_point
        with patch('grounding.propose',side_effect=[(85,85),(41,42)]):
            res=checked_point(SimpleNamespace(size=(120,120)),'标签',(10,10,60,60))
            self.assertEqual(res['rejected'],[[85,85]])
            self.assertEqual(res['point'],[41,42])
            self.assertEqual(res['bounds'],[10,10,60,60])
    def test_cancel_preserves_partial(self):
        with TemporaryDirectory(dir=RUN) as d,patch('real_bench.secondary_screen.target',return_value={'Work':(0,0,2000,1600),'Device':'fake','Flags':0}),patch('real_bench.qwen.api',return_value={'default_generation_settings':{'n_ctx':65536}}):
            report=bench.run(Path(d),cancel=lambda:True)
            self.assertFalse(report['complete'])
            self.assertEqual(report['rows'],[])
            self.assertTrue((Path(d)/'suite'/'report.json').is_file())
    def test_empty_report_not_saved_as_success(self):
        with TemporaryDirectory(dir=RUN) as d,patch.object(bench,'RUN',Path(d)):
            folder=Path(d)/'stage13-20261220-151501'/'suite'
            folder.mkdir(parents=True)
            (folder/'report.json').write_text('{"schema":1,"complete":false}')
            self.assertEqual(bench.recent(),[])
            (folder/'report.json').write_text('{')
            self.assertEqual(bench.recent(),[])

class Bounds(TestCase):
    def setUp(self):
        temp=TemporaryDirectory(dir=RUN)
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
    def test_route_failures(self):
        for cause in ['timeout','mismatch']:
            root=self.d/cause
            events={}
            recovery(root,random.Random(7),events,cause)
            self.assertEqual(events['retries'],1)
            self.assertIn('reuse_library_ok',events['actions'])
    def test_tool_scope(self):
        bot=BrowserTask(self.d,dual=True)
        bot.task='只读浏览器'
        for name,args in [('explorer',{}),('browser_read',{'source':'https://example.com'}),('doc_create',{'path':'记录.docx'})]:
            self.assertRaises(ValueError,bot.execute,name,args)
        self.assertFalse(list(self.d.iterdir()))
    def test_invalid_browser(self):
        self.assertRaises(ValueError,browse,self.d,'a.html','','',channel='custom')
    def test_explicit_browser_only(self):
        for task,wanted in [('用 Chrome 浏览器打开入口.html','chrome'),('请使用 Google Chrome 浏览器读取入口.html','chrome'),('用浏览器读取 Chrome.html','msedge')]:
            with patch('web_tools.browse') as tool:
                dispatch(SimpleNamespace(task=task,root=self.d,dual=True),'browser_read',dict(source='入口.html',link=''))
                self.assertEqual(tool.call_args.kwargs.get('channel','msedge'),wanted)
    def test_invalid_file_selection(self):
        with patch('real_cases.completion',return_value={'file':'other.txt'}):
            self.assertRaises(ValueError,choose,['input.txt'],'a',{})
    def pair(self,second):
        for filename,rows in [('一',[['部门','货号','件数'],['甲',935,3]]),('二',second)]:
            create_document(self.d/(filename+'.xlsx'),json.dumps(rows))
        return '读取“一.xlsx”和“二.xlsx”，按部门分组，合计件数，新建“核算.xlsx”。'
    def test_per_sheet_column_matching(self):
        goal=self.pair([['件数','部门','货号'],[9,'甲',331],[2,'乙',334]])
        with patch('office_flow.completion',return_value=dict(group='部门',measure='件数')) as model:
            plan,_=office_plan(self.d,goal)
            self.assertEqual(model.call_args.args[1]['表头'],['部门','货号','件数'])
        groups=buckets(plan[2],[inspect_document(self.d/n) for n in ['一.xlsx','二.xlsx']])
        self.assertEqual({k:sum(v) for k,v in groups.items()},{'甲':12,'乙':2})
        self.assertFalse((self.d/'核算.xlsx').exists())
    def test_missing_column(self):
        with patch('office_flow.completion') as model:
            self.assertRaises(ValueError,office_plan,self.d,self.pair([['件数','部门'],[2,'北']]))
            model.assert_not_called()
    def test_duplicate_column(self):
        with patch('office_flow.completion') as model:
            self.assertRaises(ValueError,office_plan,self.d,self.pair([['部门','件数','货号','件数'],['西',3,7,8]]))
            model.assert_not_called()
    def test_renamed_column(self):
        with patch('office_flow.completion') as model:
            self.assertRaises(ValueError,office_plan,self.d,self.pair([['部门','件数','流水号'],['南',3,7]]))
            model.assert_not_called()
