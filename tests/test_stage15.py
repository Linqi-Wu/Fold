import io,json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import pipeline as flow
from pipeline_docs import build,verify

GRID=[['区域','件数'],['甲','2.5'],['乙','-1.1'],['甲','3.1']]
RECIPE=dict(channel='chrome',delivery='pack',group='区域',measure='件数',skill=0,linked=False,signature='')

class CrossApp(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base=Path(t.name).resolve()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.p=flow.Pipeline(self.base,self.db,True)
        self.file=self.base/'a.html'
        self.file.write_text('表格',encoding='utf8')
        self.req=dict(cmd='read',goal=flow.DEFAULT,channel='chrome',delivery='pack',source='a.html',dest='任务')
        self.page=dict(inputs={'a.html':flow.digest(self.file.read_bytes())},grid=GRID,source='a.html')
        self.plan=dict(group='区域',measure='件数',steps=['browser','excel','word','zip'])
        self.fail=lambda fn,*args:self.assertRaises(ValueError,fn,*args)
    def prepare(self,**changed):
        with patch('pipeline.browse',return_value=self.page),patch('pipeline.completion',return_value=self.plan):
            self.p.act(dict(self.req,**changed))
        return dict(cmd='write',ticket=self.p.data['ticket'])
    def store(self,spec):
        self.db.execute('INSERT INTO compositions(name,spec) VALUES(?,?)',('日报',json.dumps(spec)))
    def test_money(self):
        t,groups=flow.compute(GRID,'区域','件数')
        self.assertEqual(t['total'],'4.5')
        self.assertEqual(t['rows'],[['甲','5.6'],['乙','-1.1']])
        self.assertEqual(groups[-1],['2.5','3.1','-1.1'])
    def test_headers(self):
        for h in [['区域','区域'],['区域','金额'],['','件数'],['=1','件数']]:
            self.fail(flow.compute,[h]+GRID[1:],'区域','件数')
    def test_formula(self):
        for bad in ['=23','+cmd','@cmd','\t4','-1+2','合计','甲\n乙','\u202eabc','']:
            self.fail(flow.compute,GRID+[[bad,'10']],'区域','件数')
    def test_numbers(self):
        for bad in ['=1','1e3','+1','1,000','9.10002','NaN','Infinity','12件']:
            self.fail(flow.compute,GRID+[['乙',bad]],'区域','件数')
    def test_scope(self):
        for bad in ['按区域汇总件数并外发','只按区域汇总件数','按区域汇总件数，去重','按区域平均件数','按区域汇总件']:
            self.fail(flow.choose,bad,GRID[0],'pack',False)
    def test_planner_scope(self):
        for proposed in [dict(self.plan,path='a'),dict(self.plan,group='件数',measure='区域'),
                         dict(self.plan,steps=['browser','desktop','excel','word','zip']),{},[]]:
            with patch('pipeline.completion',return_value=proposed):
                self.fail(flow.choose,flow.DEFAULT,GRID[0],'pack',False)
    def test_sheet_plan(self):
        with patch('pipeline.completion',return_value=dict(self.plan,steps=['browser','desktop','excel'])):
            self.assertEqual(flow.choose('按照“区域”分组合计“件数”',GRID[0],'sheet',True),('区域','件数'))
    def test_file_scope(self):
        for dest in ['.','../外部','A/b','C:','a.html','CON','a.',' ']:
            self.fail(self.p.target,dest)
        self.fail(self.p.act,dict(self.req,source='https://example.org/'))
        self.fail(self.p.act,dict(self.req,skill=0,title='其他应用'))
    def test_no_approval(self):
        cmd=self.prepare()
        self.fail(self.p.act,dict(cmd,ticket=''))
        self.fail(self.p.act,dict(cmd,ticket='wrong'))
        self.fail(self.p.act,dict(cmd='save',name='日报'))
        self.p.act(dict(cmd='clear'))
        self.fail(self.p.act,cmd)
        self.assertFalse((self.base/'任务').exists())
    def test_expiry(self):
        cmd=self.prepare()
        self.p.deadline=0
        self.fail(self.p.act,cmd)
        self.assertFalse(self.p.data['ticket'])
    def test_pause(self):
        cmd=self.prepare()
        self.p.interrupted=lambda:True
        self.fail(self.p.act,cmd)
        self.assertFalse((self.base/'任务').exists())
    def test_source_drift(self):
        cmd=self.prepare()
        self.file.write_text('不同',encoding='utf8')
        self.fail(self.p.act,cmd)
        self.assertEqual(self.p.data['state'],'failed')
    def test_destination_collision(self):
        cmd=self.prepare()
        d=self.base/'任务'
        d.mkdir()
        (d/'用户文件').write_bytes(b'abc')
        self.fail(self.p.act,cmd)
        self.assertEqual([p.name for p in d.iterdir()],['用户文件'])
    def test_dependency(self):
        spec={'version':1,'identity':'f'*64,'mode':'read','fields':['数量'],'start':'a'*64,'path':[]}
        self.p.lib.save('读数量','app',spec)
        self.store(dict(RECIPE,skill=1,signature=self.p.binding(1)))
        self.assertEqual(self.p.load(1)['skill'],1)
        self.p.lib.toggle(1,False)
        self.fail(self.p.load,1)
        self.p.lib.toggle(1,True)
        self.db.execute('UPDATE ui_skills SET spec=?',(json.dumps(dict(spec,start='b'*64)),))
        self.fail(self.p.load,1)
    def test_navigation_denied(self):
        spec={'version':1,'identity':'f'*64,'mode':'navigate','fields':['报表'],'start':'a'*64,'path':[]}
        self.p.lib.save('查看报表','app',spec)
        self.fail(self.p.binding,1)
    def test_presets(self):
        for spec in [dict(RECIPE,path='bad'),dict(RECIPE,delivery='send'),dict(RECIPE,channel='default'),
                     dict(RECIPE,skill=True),dict(RECIPE,signature='bad')]:
            self.fail(self.p.check,spec)
    def test_disabled(self):
        self.store(RECIPE)
        cmd=self.prepare(recipe=1)
        self.p.act(dict(cmd='toggle',id=1,active=False))
        self.fail(self.p.act,cmd)
        self.fail(self.p.load,1)
    def test_link_scope(self):
        self.store(dict(RECIPE,linked=True))
        self.fail(self.p.act,dict(self.req,recipe=1))
    def test_archive(self):
        files={flow.SHEET:b'book',flow.REPORT:b'word'}
        with zipfile.ZipFile(io.BytesIO(flow.pack(files))) as z:
            self.assertEqual(z.read(flow.SHEET),b'book')
            self.assertEqual(json.loads(z.read('SHA256.json'))[flow.SHEET],flow.digest(b'book'))
        self.fail(flow.pack,dict(files,extra=b''))
    def test_isolated_fallback(self):
        spec=flow.document(*flow.compute(GRID,'区域','件数'),[dict(name='备注',value='中文')])
        for kind,engine in [('xlsx','openpyxl'),('docx','python-docx')]:
            with patch('pipeline_docs.busy',return_value=True):
                result=build(spec,kind,self.base)
            self.assertEqual(result['engine'],engine)
            blob=(self.base/result['file']).read_bytes()
            verify(spec,blob,kind)
            self.fail(verify,dict(spec,rows=[],body='异常'),blob,kind)
    def test_metric_scope(self):
        self.fail(flow.document,*flow.compute(GRID,'区域','件数'),[dict(name='备注',value='=1')])
    def test_write_race(self):
        cmd=self.prepare()
        def fake(*args):
            if args[0]=='docx':(self.base/'任务').mkdir()
            return b'generated',dict(engine='fake',reason='',sheet=self.p.spec['rows'])
        with patch('pipeline.materialize',side_effect=fake):
            self.fail(self.p.act,cmd)
        self.assertFalse(list((self.base/'任务').iterdir()))
    def test_mismatched_excel_blocks_word(self):
        cmd=self.prepare()
        with patch('pipeline.materialize',return_value=(b'bad',dict(sheet=[['x','y']]))) as factory:
            self.fail(self.p.act,cmd)
        self.assertEqual(factory.call_count,1)
        self.assertFalse(self.p.cache)
        self.assertFalse((self.base/'任务').exists())
    def test_handoff(self):
        cmd=self.prepare()
        def deliver(kind,spec):
            if kind=='xlsx':
                return b'sheet',dict(engine='Excel',reason='',sheet=spec['rows'])
            self.assertEqual(spec['body'],self.p.data['body'])
            self.assertIn('总计    4.5',spec['body'])
            return b'word',dict(engine='Word',reason='')
        with patch('pipeline.materialize',side_effect=deliver):
            self.p.act(cmd)
        self.assertTrue((self.base/'任务'/flow.PACK).exists())
        self.fail(self.p.act,cmd)
