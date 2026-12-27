"""Unit tests use no applications or model services."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import io,sqlite3,tempfile,unittest,json
import practice23 as lab
import headers23 as adapt
import qwen
from pipeline import Pipeline,digest
from practice_cases23 import setup,fixture,amount,G,M,CASES,Blocked,old

SPEC=dict(channel='chrome',group=G,measure=M,skill=0,signature='',delivery='sheet',linked=False)
GRID=[['销售 区域','序号','净额 (元)'],['甲','7','13.45'],['乙','8','-1.04']]
MATCH=dict(group=1,measure=3)

class Headers(unittest.TestCase):
    def test_format(self):
        self.assertEqual(adapt.key('销 售 区域 ( 元 )'),'销售区域(元)')
    def test_sensitive_chars(self):
        for k in ['ab cd','1 23','a b','A B','件 1','件-2','A a','a b（吨）']:
            self.assertNotEqual(adapt.key(k),adapt.key(k.replace(' ','').lower().replace('-','')))
    def test_exact_no_call(self):
        with patch('headers23.completion') as call:
            grid=[[M,G],['2','甲']]
            self.assertEqual(adapt.align(grid,SPEC),(grid,[]))
            call.assert_not_called()
    def test_match_returns_new_header_only(self):
        before=deepcopy(GRID)
        with patch('headers23.completion',return_value=MATCH) as call:
            grid,changes=adapt.align(GRID,SPEC)
            self.assertEqual(grid,[[G,'序号',M],*GRID[1:]])
            self.assertEqual(GRID,before)
            self.assertEqual([x['saved'] for x in changes],[G,M])
            self.assertEqual(call.call_args.args[1],adapt.request(GRID[0],G,M))
            self.assertNotIn('13.45',str(call.call_args))
    def test_changed_unit(self):
        for m in ['净额（万元）','净额','净额（美元）','税额（元）','净额(元)1','净额（元）-']:
            self.assertRaises(adapt.HeaderConflict,adapt.proposal,[G,m],G,M)
    def test_close_names(self):
        self.assertRaises(adapt.HeaderConflict,adapt.proposal,[G,M,'销售 区域'],G,M)
        self.assertRaises(adapt.HeaderConflict,adapt.proposal,[G,M,'净额 ( 元 )'],G,M)
        self.assertRaises(adapt.HeaderConflict,adapt.proposal,[G,M],G,'销售 区域')
    def test_same_named_columns(self):
        self.assertRaises(ValueError,adapt.align,[[G,G,M]],SPEC)
    def test_malformed_header(self):
        for n in ['=金额','净额\t(元)','净额/元','汇总\n','净额\u202e(元)']:
            self.assertRaises(ValueError,adapt.align,[[G,n]],SPEC)
    def test_model_must_copy(self):
        for bad in [None,[],{},dict(MATCH,file='test'),dict(MATCH,measure='序号'),dict(group=G,measure=M),
                    dict(group=True,measure=3),dict(group=1,measure=3.0),dict(group=3,measure=1)]:
            with patch('headers23.completion',return_value=bad):
                self.assertRaises(adapt.HeaderReview,adapt.align,GRID,SPEC)
    def test_approval_never_implied(self):
        with tempfile.TemporaryDirectory() as td,patch('headers23.completion',return_value=MATCH):
            db=sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            root=Path(td).resolve()
            p=Pipeline(root,db)
            db.execute('INSERT INTO compositions(name,spec) VALUES(?,?)',('组合',json.dumps(SPEC)))
            html=root/'a.html';html.write_bytes(b'page')
            m=dict(cmd='read',recipe=1,source=html.name,dest='核对',adaptHeaders=True)
            page=dict(inputs={'a.html':digest(b'page')},grid=GRID,source=html.name)
            with patch('pipeline.browse',return_value=page):
                self.assertRaises(ValueError,p.act,dict(m,adaptHeaders=False))
                self.assertRaises(ValueError,p.act,dict(m,adaptHeaders=1))
                self.assertRaises(ValueError,p.act,dict(m,recipe=0))
                p.act(m)
                self.assertEqual(p.data['state'],'preview')
                self.assertEqual(p.load(1),SPEC)
                self.assertEqual(p.data['table']['total'],'12.41')
                self.assertRaises(ValueError,p.act,dict(cmd='write',ticket='bad'))
                html.write_bytes(b'changed')
                self.assertRaises(ValueError,p.act,dict(cmd='write',ticket=p.data['ticket']))
                self.assertFalse((root/m['dest']).exists())

def sample(seed=11,policy='adapt'):
    rows=[dict(id=k,level=l,app=a,label=title,status='pass',detail='ok',seconds=2,qwen=1,holo=0,
          interventions=0,approvals=0,cause='',advice='',evidence={}) for k,l,a,title in CASES]
    return dict(schema=1,release='23.1',build='1234567890',started='2026-12-19T11:11:11',id='stage23-20261219-'+str(seed).zfill(6),
        policy=policy,seed=seed,qwen=qwen.MODEL,holo=lab.HOLO,context=65536,rows=rows,complete=True,
        focus=dict(samples=12,outside=0,takeovers=0,missed=0),summary=lab.summary(rows))

def fail(data,key='spacing',cause='review'):
    row=next(r for r in data['rows'] if r['id']==key)
    row.update(status='fail',cause=cause,evidence=dict(headers=fixture(data['seed'],key)[0],raw='private_test'))
    return data

class Metrics(unittest.TestCase):
    def test_levels(self):
        s=sample()['summary']
        self.assertEqual([r['tested'] for r in s['levels']],[3,3,2])
        self.assertEqual(s['guards']['passed'],3)
    def test_denominator(self):
        data=fail(sample())
        data['rows'][0].update(status='skip',seconds=120,qwen=120)
        s=lab.summary(data['rows'])['tasks']
        self.assertEqual((s['tested'],s['passed'],s['mean'],s['qwen'],s['rate']),(7,6,2,7,85.7))
    def test_no_cases(self):
        self.assertIsNone(lab.summary([])['tasks']['mean'])
        self.assertIsNone(lab.summary([])['tasks']['rate'])
    def test_request_scope_and_failure(self):
        with patch.object(qwen.opener,'open',side_effect=TimeoutError):
            with qwen.measure_requests() as outer:
                for path in ['/health','/props','/v1/models','/v1/chat/completions']:
                    self.assertRaises(TimeoutError,qwen.api,path)
                with qwen.measure_requests() as inner:
                    self.assertRaises(TimeoutError,qwen.api,'/v1/chat/completions')
                self.assertRaises(TimeoutError,qwen.api,'/v1/chat/completions')
            self.assertEqual((outer['qwen'],inner['qwen']),(2,1))
            self.assertIsNone(qwen._meter.get())
    def test_change(self):
        a=fail(sample(),'edge')
        b=fail(sample(),'spacing')
        b['build']='beef000000'
        a['rows'][-1]['status']='fail'
        a['rows'][1]['status']='skip'
        c=lab.compare(a,b)
        self.assertEqual((c['prior'],c['now'],c['matched']),(6,6,7))
        self.assertEqual(c['improved'],['spacing'])
        self.assertEqual(c['regressed'],['edge'])
        self.assertEqual(c['excluded'],['chrome'])
        self.assertEqual(c['guards'],['changed'])
    def test_different_questions(self):
        a=sample()
        for key,value in [('complete',False),('schema',2),('seed',129),('context',32),('qwen','other'),('holo','other')]:
            self.assertIsNone(lab.compare(a,dict(a,**{key:value})))
    def test_changed_source_excluded(self):
        old=sample()
        old['rows'][5]['evidence']['inputHash']='other'
        result=lab.compare(sample(),old)
        self.assertEqual(result['excluded'],['spacing'])
        self.assertEqual(result['matched'],7)
    def test_policy_and_build_separate(self):
        strict=fail(sample(policy='strict'),cause='strict')
        old=fail(sample())
        old.update(build='8888888888',release='23.0')
        result=lab.decorate(sample(),[strict,old])
        self.assertEqual(result['comparison']['policy'],'strict')
        self.assertEqual(result['previousBuild']['policy'],'adapt')
        self.assertEqual(result['previousBuild']['release'],'23.0')
        self.assertEqual(result['previousBuild']['improved'],['spacing'])
    def test_no_cross_build_training(self):
        self.assertFalse(lab.candidates(fail(sample()),[dict(fail(sample(24)),build='eeeeeeeeee')]))
    def test_review_demands_user(self):
        with patch('practice23.exercise',side_effect=adapt.HeaderReview):
            row=lab.inspect_row('spacing',None,11,True)
            self.assertEqual(row['interventions'],1)
            self.assertEqual(row['approvals'],0)
    def test_generated_answers(self):
        for key in lab.DRIFT:
            for seed in range(80):
                ns,rows,_,g,m=fixture(seed,key)
                with patch('headers23.completion',return_value=adapt.answer_for(ns,g,m)):
                    aligned,changes=adapt.align([ns,*rows],SPEC)
                self.assertEqual(len(changes),1)
                self.assertEqual(aligned[0][ns.index(g)],G)
                self.assertEqual(aligned[0][ns.index(m)],M)
                self.assertEqual(aligned[1:],rows)
    def test_diagnose(self):
        for exc,code in [(TimeoutError(),'runtime'),(Blocked('strict'),'strict'),(adapt.HeaderReview(),'review'),
                         (adapt.HeaderConflict(),'headers'),(old.Skip(),'environment')]:
            with patch('practice23.exercise',side_effect=exc):
                r=lab.inspect_row('width',None,5,True)
                self.assertEqual(r['cause'],code)
                self.assertTrue(r['advice'])
    def test_repeat_only(self):
        a=fail(sample())
        b=fail(sample(24))
        self.assertFalse(lab.candidates(a,[]))
        self.assertFalse(lab.candidates(a,[a]))
        self.assertFalse(lab.candidates(a,[dict(b,policy='strict')]))
        self.assertFalse(lab.candidates(a,[dict(b,complete=False)]))
        self.assertFalse(lab.candidates(a,[dict(b,context=512)]))
        self.assertFalse(lab.candidates(a,[fail(sample(24),cause='headers')]))
    def test_independent_label(self):
        a=fail(sample())
        b=fail(sample(24))
        [v]=lab.candidates(a,[b,b])
        self.assertFalse(v['train'])
        self.assertNotIn('private_test',json.dumps(v))
        self.assertEqual(json.loads(v['messages'][-1]['content']),adapt.answer_for(fixture(11,'spacing')[0],'销售 区域',M))
        a['rows'][5]['evidence']['headers']=['other']
        self.assertFalse(lab.candidates(a,[b]))
    def test_no_guard_training(self):
        for key in ('changed','unit','collision','read'):
            self.assertFalse(lab.candidates(fail(sample(),key),[fail(sample(24),key)]))
    def test_stable_cents(self):
        self.assertEqual([amount(x) for x in (98,0,-3,510,1000)],['0.98','0','-0.03','5.1','10'])
    def test_new_material(self):
        for k,_,_,_ in CASES[3:]:
            self.assertEqual(fixture(1,k),fixture(1,k))
            self.assertNotEqual(fixture(2,k),fixture(1,k))
    def test_create_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            setup(root,1,'pack')
            self.assertRaises(FileExistsError,setup,root,2,'pack')

class Boundaries(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name).resolve()
        for name,value in [('practice23.RUN',self.root),('practice23.preflight',dict(Device='aux')),
                           ('practice23.qwen.api',{'default_generation_settings':{'n_ctx':65536}})]:
            p=patch(name,value) if name.endswith('.RUN') else patch(name,return_value=value)
            p.start();self.addCleanup(p.stop)
    def test_name_validation(self):
        self.assertRaises(ValueError,lab.run,'other')
        self.assertRaises(ValueError,lab.run,repeat='../report.json')
        self.assertRaises(ValueError,lab.run,folder=self.root/'test')
        self.assertRaises(ValueError,lab.run,folder=self.root.parent/sample()['id'])
    def test_historical(self):
        a=sample()
        folder=self.root/a['id']/'practice'
        folder.mkdir(parents=True)
        path=folder/'report.json'
        for bad in [dict(a,id='other'),dict(a,complete=False),dict(a,seed=True),
                    dict(a,schema=0),dict(a,policy='other'),dict(a,rows=a['rows'][:-1])]:
            path.write_text(json.dumps(bad))
            self.assertEqual(lab.history(),[])
        path.write_text(json.dumps(dict(a,summary='ignored',comparison='ignored',samples=['ignored'])))
        self.assertEqual(lab.latest()['summary'],a['summary'])
        self.assertIsNone(lab.latest()['comparison'])
        self.assertEqual(lab.latest()['samples'],[])
    def test_numbers(self):
        for k,v in [('qwen',-2),('seconds',float('nan')),('seconds',float('inf')),('status','yes'),('approvals',True)]:
            d=sample()
            d['rows'][0][k]=v
            self.assertFalse(lab.checked(d,d['id']))
    def test_stop(self):
        d=self.root/sample()['id'];d.mkdir()
        with patch('practice23.inspect_row') as call:
            r=lab.run(folder=d,cancel=lambda:True)
            self.assertFalse(r['complete'])
            self.assertEqual(lab.history(),[])
            self.assertEqual(r['stopped'],'已停止')
            self.assertRaises(FileExistsError,lab.run,folder=d,cancel=lambda:True)
            call.assert_not_called()
    def test_secondary_lost(self):
        d=self.root/sample()['id'];d.mkdir()
        with patch('practice23.screens.target',side_effect=RuntimeError),patch('practice23.exercise') as call:
            r=lab.run(folder=d)
            self.assertFalse(r['complete'])
            self.assertEqual(r['stopped'],'副屏状态改变')
            call.assert_not_called()
