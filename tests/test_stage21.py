"""Offline, isolated checks for the parameter templates, review flow and window handoffs."""
from datetime import date
from pathlib import Path
from copy import deepcopy
import io,json,sqlite3,tempfile,unittest
from unittest.mock import patch
from office_tools import sheet_bytes
from sequence21 import Sequence
from route_skills import signature
import params21 as P

TABLE=dict(pattern='销售-{日期}.xlsx',datecol='日期',filtercol='门店',group='渠道',measure='金额')
VALUES=dict(date='2026-12-19',word='南店',source='',dest='')
OUT='日报-{日期}-{关键词}'
ROWS=[['日期','门店','渠道','金额'],['2026-12-19','南店','零售',12.25],['2026-12-19','南店','批发',25],
      ['2026-12-18','南店','批发',945],['2026-12-19','南店二','零售',62]]
def excel(rows=ROWS):return sheet_bytes(json.dumps(rows,ensure_ascii=False))[0]
def control(name,op='list',active=False):return dict(name=name,op=op,active=active,enabled=True)
def items(end=False):
    return [control('概况',active=not end),control('读数',active=end)]+([control('合计','metric')] if end else [])
def role(i=0,k=0):
    return dict(app=['Atlas','Stock'][i],skill=k,spec=dict(version=1,identity='ab'[i]*64,start=signature(items()),
              fields=['合计'],mode='read',path=[dict(op='list',name='读数',after=signature(items(True)))]))
def plan():return dict(version=1,roles=[role(),role(1)],table=TABLE.copy(),output=OUT)

class Rules(unittest.TestCase):
    def test_relative(self):
        ref=date(2024,3,1)
        self.assertEqual(P.day('昨天',ref),'2024-02-29')
        self.assertEqual(P.day('今日',ref),'2024-03-01')
    def test_bad_day(self):
        for s in ['2023-02-29','20260201','明天','2026-9-8',None]:
            with self.assertRaises(ValueError):P.day(s)
    def test_paths(self):
        for s in ['../表.xlsx','C:/表.xlsx','子/../表.xlsx','\\\\server\\表.xlsx','./表.xlsx','CON.xlsx','tmp.txt','@表.xlsx','a//b.xlsx','/表.xlsx']:
            with self.assertRaises(ValueError,msg=s):P.source_name(s)
    def test_dest(self):
        for s in ['../out','C:/temp','CON','NUL','子/新目录','资料.',' 新目录','x'*49]:
            with self.assertRaises(ValueError):P.folder(s)
    def test_unknown_variable(self):
        for value in ['{明天}','日报{date}','{日期.__class__}','日报-{关键词}']:
            with self.assertRaises(ValueError):P.schema({},value)
    def test_schema(self):
        for table in [dict(TABLE,group='金额'),dict(TABLE,datecol='门店'),dict(TABLE,filtercol='密码'),dict(TABLE,other='x'),dict(TABLE,pattern='../{日期}.xlsx')]:
            with self.assertRaises(ValueError):P.schema(table,OUT)
    def test_exact(self):
        result=P.selection(excel(),TABLE,VALUES)
        self.assertEqual(result['total'],'37.25')
        self.assertEqual(result['count'],2)
    def test_empty(self):
        for p in [dict(VALUES,word='南'),dict(VALUES,date='2022-03-18')]:
            with self.assertRaises(ValueError):P.selection(excel(),TABLE,p)
    def test_excel_date(self):
        rows=deepcopy(ROWS);rows[1][0]+=' 00:00:00'
        self.assertEqual(P.selection(excel(rows),TABLE,VALUES)['count'],2)
    def test_date_all(self):
        self.assertEqual(P.selection(excel(),dict(TABLE,datecol=''),VALUES)['count'],3)
    def test_filter_none(self):
        self.assertEqual(P.selection(excel(),dict(TABLE,filtercol=''),dict(VALUES,word=''))['count'],3)
    def test_missing_column(self):
        for key in TABLE.keys()-{'pattern'}:
            with self.assertRaises(ValueError):P.selection(excel(),dict(TABLE,**{key:'错误列'}),VALUES)
    def test_bad_rows(self):
        for j,v in [(0,'昨日'),(0,'2026-02-30'),(2,'总计'),(3,'不详')]:
            rows=deepcopy(ROWS)
            rows[1][j]=v
            with self.assertRaises(ValueError):P.selection(excel(rows),TABLE,VALUES)
    def test_formula(self):
        from openpyxl import Workbook
        rows=deepcopy(ROWS);rows[-1][3]='=SUM(A1:A3)'
        book=Workbook();stream=io.BytesIO()
        for row in rows:book.active.append(row)
        book.save(stream)
        with self.assertRaisesRegex(ValueError,'公式'):P.selection(stream.getvalue(),TABLE,VALUES)
    def test_duplicate_header(self):
        rows=deepcopy(ROWS);rows[0][1]='日期'
        with self.assertRaises(ValueError):P.selection(excel(rows),TABLE,VALUES)
    def test_no_table(self):
        docs=P.report(dict(table={}),VALUES,None,[dict(role='A',app='Atlas',values=[dict(name='统计',value='已选中')])])
        self.assertEqual(list(docs),P.OUTPUT)
    def test_report_formula(self):
        obs=[dict(role='A',app='Atlas',values=[dict(name='合计',value='=1+1')])]
        with self.assertRaises(ValueError):P.report(plan(),VALUES,None,obs)

class Fake:
    def __init__(self):
        self.calls=[];self.pages=[False,False];self.values=['33','51']
    def connect(self,title):
        i=['窗口甲','窗口乙'].index(title)
        r=role(i)
        return dict(title=title,root=i+1,app=r['app'],identity=r['spec']['identity'])
    def verify(self,target):pass
    def exchange(self,target,**kw):
        i=target['root']-1
        if 'op' in kw:
            self.calls.append(i);self.pages[i]=True
            return dict(applied=True)
        rows=items(self.pages[i])
        if not kw.get('observeOnly'):
            for index,row in enumerate(rows):
                row.update(id=str(index),token=str(index),value=self.values[i] if index==2 else '')
        return dict(items=rows)
class Frame:
    def __init__(self,*a):pass
    def same(self):return True
    def localize(self,c):return dict(checked=True,attempts=1,model='Holo3.1-4B'),''
    def read(self,label,item):return item['value'],'',dict(checked=True,model='Qwen4 + UIA')

class Session(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.now=0;self.n=Fake()
        self.s=Sequence(self.root,self.db,native=self.n,clock=lambda:self.now)
        self.book=self.s.book
        self.source=self.root/'销售-2026-12-19.xlsx'
        self.source.write_bytes(excel())
        self.titles=['窗口甲','窗口乙']
        from exploration import Explorer
        for p in [patch('exploration.time.sleep'),patch('sequence21.Explorer',side_effect=lambda *a,**kw:Explorer(*a,frame=Frame,**kw))]:
            p.start();self.addCleanup(p.stop)
    def cmd(self,cmd,**kwargs):self.s.act(dict(cmd=cmd,ticket=self.s.data['ticket'],**kwargs))
    def draft(self):
        self.s.plan=plan()
        self.s.challenge('draft','')
    def bind(self):
        self.draft()
        self.cmd('bind',titles=self.titles,params=VALUES)
    def verified(self):
        self.bind();self.cmd('run')
        self.assertEqual(self.s.state,'verified')
    def test_titles(self):
        self.draft()
        for titles in [[],self.titles[:1],[self.titles[0]]*2,self.titles[::-1]]:
            with self.assertRaises(ValueError):self.cmd('bind',titles=titles,params=VALUES)
        self.assertFalse(self.n.calls)
    def test_concrete(self):
        self.bind()
        self.assertEqual(self.s.data['params']['dest'],'日报-2026-12-19-南店')
        self.assertFalse(self.n.calls)
        self.assertIsNone(self.s.data['tableResult'])
    def test_keyword(self):
        for word in ['','*','../','{日期}','密码','+12','a'*35]:
            with self.assertRaises(ValueError):P.parameters(self.root,plan(),dict(VALUES,word=word))
    def test_overrides(self):
        self.source=self.root/'其他.xlsx'
        self.source.write_bytes(excel())
        p=P.parameters(self.root,plan(),dict(VALUES,source='其他.xlsx',dest='新目录'))
        self.assertEqual((p['source'],p['dest']),('其他.xlsx','新目录'))
    def test_unsupported_fields(self):
        for field in ['delete','command','action','ticket']:
            with self.assertRaises(ValueError):P.parameters(self.root,plan(),dict(VALUES,**{field:'x'}))
    def test_before_save(self):
        self.bind()
        for cmd in ['save','publish']:
            with self.assertRaises(ValueError):self.cmd(cmd)
    def test_second_drift(self):
        self.bind();self.n.pages[1]=True
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertEqual(self.s.state,'draft')
        self.assertFalse(self.n.calls)
        self.n.pages[1]=False
        self.cmd('bind',titles=self.titles,params=VALUES)
        self.cmd('run')
        self.assertEqual(self.n.calls,[0,1])
    def test_stale_ticket(self):
        self.bind();ticket=self.s.data['ticket'];self.cmd('step')
        with self.assertRaises(ValueError):self.s.act(dict(cmd='run',ticket=ticket))
        self.assertEqual(self.n.calls,[0])
    def test_first_value_changed(self):
        self.bind();self.cmd('step');self.cmd('step')
        self.n.values[0]='34'
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertEqual(self.n.calls,[0])
    def test_interrupted(self):
        self.bind();self.s.interrupted=lambda:True
        self.cmd('run')
        self.assertEqual(self.s.state,'step')
        self.assertFalse(self.n.calls)
        self.s.interrupted=lambda:False
        self.cmd('run')
        self.assertEqual(self.n.calls,[0,1])
    def test_file_changed(self):
        self.bind();self.cmd('step')
        self.source.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertEqual(self.n.calls,[0])
    def test_changed_after_preview(self):
        self.verified()
        self.source.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.cmd('publish')
        self.assertFalse((self.root/self.s.data['params']['dest']).exists())
    def test_tampered(self):
        self.verified();self.s.data['results'][0]['values'][0]['value']='700'
        with self.assertRaises(ValueError):self.cmd('publish')
        with self.assertRaises(ValueError):self.cmd('save',name='读取销售')
    def test_expired(self):
        self.bind();self.now+=301
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.n.calls)
    def test_save_and_publish(self):
        self.verified();self.cmd('save',name='销售日报')
        self.assertEqual(len(list(self.root.iterdir())),1)
        self.cmd('publish')
        self.assertTrue(self.s.data['delivered'])
        with self.assertRaises(ValueError):self.cmd('publish')
        with self.assertRaises(ValueError):self.cmd('save',name='另一份')
    def test_no_replace(self):
        self.verified()
        dest=self.root/self.s.data['params']['dest'];dest.mkdir()
        file=dest/P.REPORT;file.write_bytes(b'old')
        with self.assertRaises(ValueError):self.cmd('publish')
        self.assertEqual(file.read_bytes(),b'old')
    def test_no_values(self):
        self.verified();self.cmd('save',name='销售日报')
        stored=self.db.execute('select body from sequences21').fetchone()[0]
        for x in ['2026-12-19','南店','窗口甲','窗口乙','"value"','"ticket"','"token"','"title"']:
            self.assertNotIn(x,stored)
    def test_empty_or_untrusted(self):
        for kwargs in [dict(roles=[]),dict(roles=[role()]*3),dict(version=2),dict(action='run')]:
            with self.assertRaises(ValueError):self.book.save('摘要',dict(plan(),**kwargs))
    def test_duplicate_name(self):
        self.book.save('汇总',plan())
        with self.assertRaises(ValueError):self.book.save('汇总',plan())
    def test_disable_reenable(self):
        k=self.book.save('汇总',plan())
        self.cmd('use',titles=self.titles,id=k,params=VALUES)
        self.book.toggle(k,False);self.book.toggle(k,True)
        with self.assertRaises(ValueError):self.cmd('run')
        self.assertFalse(self.n.calls)
    def test_existing_skill(self):
        k=self.book.lib.save('已教读数','Atlas',role()['spec'])
        self.cmd('prepare',roles=[dict(skill=k,title='',goal='')],output='复核-{日期}')
        self.assertEqual(self.s.state,'draft')
        self.cmd('bind',titles=self.titles[:1],params=dict(VALUES,word=''))
        self.cmd('run');self.cmd('save',name='窗口日报')
        self.assertEqual(self.n.calls,[0])
        self.book.lib.toggle(k,False)
        self.assertFalse(self.book.view()[0]['available'])
        with self.assertRaises(ValueError):self.book.load(1)
    def test_suggest(self):
        self.book.save('复核',plan())
        with patch('sequence21.completion',return_value=dict(id=1,date='今天',word='南店',source='',dest='')):
            self.cmd('suggest',text='按上次教你的方法复核今天南店')
        self.assertEqual(self.s.data['suggestion']['id'],1)
        self.assertFalse(self.n.calls)
    def test_suggest_wrong(self):
        self.book.save('复核',plan())
        for args in [dict(id=9),dict(word='北店'),dict(source='未提到.xlsx'),dict(date='昨天'),dict(upload=True)]:
            with patch('sequence21.completion',return_value=dict(dict(id=1,date='今天',word='南店',source='',dest=''),**args)):
                with self.assertRaises(ValueError):self.cmd('suggest',text='按上次教你的方法复核今天南店')
    def test_no_silent_choice(self):
        self.book.save('销售复核',plan());self.book.save('订单复核',plan())
        with patch('sequence21.completion',return_value=dict(id=1,date='今天',word='',source='',dest='')):
            with self.assertRaises(ValueError):self.cmd('suggest',text='按上次教你的方法复核今天南店')

if __name__=='__main__':unittest.main()
