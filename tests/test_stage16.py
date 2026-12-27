from pathlib import Path
from unittest.mock import patch,Mock
import io,json,sqlite3,tempfile,unittest
import orchestration as o
from grid16 import extract
from office_tools import sheet_bytes
from pipeline import digest,encoded,SHEET
from sight import capture

BASIC=[['区域','件数'],['东区','5'],['北区','8']]
MULTI=[['区域','金额','件数'],['北区','12.50','6'],['南区','3.25','7']]
Q=dict(source=1,recipe=0,skill=0,browser='chrome',delivery='pack',desktop=False,link='',title='',folder='')
A=dict(group='区域',measure='件数')
REPORT='帮我整理今天的到货数据，生成日报并归档。'

class CompilerTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.p=o.Conductor(self.root,self.db,True)
        self.source='今日到货.html'
        self.path=self.root/self.source
        self.path.write_bytes(b'<html>')
        self.a=self.p.act
    def route(self,mode='read',name='读取设备状态'):
        return self.p.lib.save(name,'Atlas',dict(version=1,identity='f'*64,mode=mode,fields=['在线设备'],start='a'*64,path=[]))
    def recipe(self,k=0,active=True,linked=False):
        data=dict(channel='msedge',delivery='pack',skill=k,signature=self.p.binding(k) if k else '',linked=linked,**A)
        self.db.execute('INSERT INTO compositions(name,spec,active) VALUES(?,?,?)',('设备日报',encoded(data).decode(),active))
    def plan(self,goal=REPORT,**kwargs):
        with patch('orchestration.completion',return_value=dict(Q,**kwargs)):
            self.a(dict(cmd='plan16',goal=goal))
        return self.p.data
    def read(self,grid=BASIC,answer=A,**kwargs):
        result=dict(inputs={self.source:digest(self.path.read_bytes())},source=self.source,grid=grid)
        with patch('orchestration.browse',return_value=result),patch('orchestration.completion',return_value=answer):
            self.a(dict(cmd='authorize16',ticket=self.p.data['ticket'],**kwargs))
        return self.p.data
    def blocked(self,fn,*args,**kwargs):
        with self.assertRaises(ValueError):fn(*args,**kwargs)
    def test_routing(self):
        self.assertTrue(o.routes_here(dict(action='ask',text=REPORT)))
        self.assertFalse(o.routes_here(dict(action='ask',mode='chat',text=REPORT)))
        self.assertFalse(o.routes_here(dict(action='ask',mode='smart',text='如何归档')))
        self.assertFalse(o.routes_here(dict(action='ask',text='读取“摘要.txt”，总结内容')))
        self.assertTrue(o.routes_here(dict(action='ask',mode='compose',text='看销售明细')))
    def test_unsafe_before_model(self):
        with patch('orchestration.completion') as model:
            for bad in ['归档后发送邮件','合计后付款','删除明细','下载网页','生成报告到 C:\\out','统计 https://example.org','筛选后汇总','按区域求平均','打开../文件','启动脚本']:
                self.blocked(self.a,dict(cmd='plan16',goal=bad))
            model.assert_not_called()
    def test_proposal_scope(self):
        for change in [dict(source=9),dict(source=True),dict(recipe=-1),dict(skill=3),dict(browser='custom'),dict(link='支付'),
                       dict(steps=['upload']),dict(delivery='delete'),dict(title='个人窗口'),dict(folder='../test')]:
            with self.subTest(change=change):self.blocked(self.plan,**change)
    def test_no_input_during_plan(self):
        with patch('orchestration.browse') as web,patch('orchestration.read_bytes') as office,patch('pipeline.DesktopFlow') as bot:
            d=self.plan()
            self.assertEqual(d['state'],'plan16');self.assertTrue(d['ticket'])
            for call in [web,office,bot]:call.assert_not_called()
            self.assertEqual(list(self.root.iterdir()),[self.path])
    def test_no_scope_expansion(self):
        k=self.route();self.recipe(k)
        d=self.plan('读取“今日到货.html”，按区域汇总件数，只回答。',recipe=1,skill=k,desktop=True)
        self.assertTrue(d['readonly'])
        self.assertEqual((d['skill'],d['route'],d['files']),(0,0,[]))
        self.assertFalse(d['desktop'])
    def test_read_no_write(self):
        self.plan('按区域汇总件数，只回答')
        d=self.read()
        self.assertEqual((d['state'],d['table']['total'],d['ticket']),('answer16','13',''))
        self.blocked(self.a,dict(cmd='write',ticket=''))
        self.blocked(self.a,dict(cmd='save',name='新技能'))
        self.assertFalse(d['routes'])
    def test_plan_token_not_write(self):
        d=self.plan()
        t=d['ticket']
        self.blocked(self.a,dict(cmd='write',ticket=t))
        self.blocked(self.a,dict(cmd='authorize16',ticket='bad'))
        self.assertEqual(d['ticket'],t)
        d=self.read()
        self.assertEqual(d['state'],'preview')
        self.assertNotEqual(d['ticket'],t)
        self.blocked(self.a,dict(cmd='write',ticket=t))
    def test_expiry(self):
        self.plan();self.p.deadline=0
        self.blocked(self.read)
        self.assertEqual(self.p.data['state'],'failed')
    def test_cancel(self):
        t=self.plan()['ticket']
        self.a(dict(cmd='clear'))
        self.blocked(self.a,dict(cmd='authorize16',ticket=t))
        self.assertFalse(self.p.data.get('ticket'))
    def test_wrong_target(self):
        for key,bad in [('source','其他.html'),('title','陌生窗口'),('skill',4),('dest','私自新建')]:
            self.plan()
            self.blocked(self.read,**{key:bad})
    def test_changed_html(self):
        self.plan();d=self.read()
        self.path.write_bytes(b'other')
        self.blocked(self.a,dict(cmd='write',ticket=d['ticket']))
        self.assertFalse((self.root/d['dest']).exists())
    def test_missing_named_input(self):
        self.blocked(self.plan,'读取“历史到货.html”，生成日报')
    def test_duplicate(self):
        sub=self.root/'乙';sub.mkdir()
        (sub/self.source).write_bytes(b'<html>')
        self.assertFalse(self.plan('读取“今日到货.html”，生成报告')['source'])
        self.blocked(self.read,source='越界.html')
    def test_source_selection(self):
        (self.root/'采购.xlsx').write_bytes(b'x')
        self.assertEqual(self.plan()['source'],self.source)
        self.a(dict(cmd='clear'))
        self.assertEqual(self.plan('整理明细生成报告')['source'],'')
    def test_unrelated_browser_input(self):
        self.plan('用 Edge 读取“今日到货.html”，点击“明细”，生成日报',link=self.source)
        self.assertEqual(self.p.data['channel'],'msedge')
        self.assertEqual(self.p.data['link'],'明细')
        self.blocked(self.read,link=self.source)
    def test_desktop_skill(self):
        k=self.route()
        d=self.plan('请查看监控软件里的设备状态，只回答',skill=k)
        self.assertTrue(d['only']);self.assertEqual(d['skill'],1)
        self.assertFalse(d['source']);self.assertFalse(d['title'])
        self.blocked(self.read)
    def test_missing_skill(self):
        self.route(mode='navigate')
        self.blocked(self.plan,'查看监控软件里的设备状态，只回答')
    def test_skill_changed(self):
        k=self.route()
        self.plan('请查看监控软件里的设备状态，只回答',skill=k)
        self.p.lib.toggle(k,False)
        with patch('pipeline.DesktopFlow') as bot:
            self.blocked(self.read,title='观测台')
            bot.assert_not_called()
    def test_ambiguous_skill(self):
        self.route();self.route(name='第二组设备读数')
        self.assertEqual(self.plan('查看监控软件里的设备状态',skill=1)['skill'],0)
    def test_no_guess_on_recipe(self):
        self.recipe(active=False)
        self.blocked(self.plan,'复用组合“设备日报”')
    def test_recipe_disabled_after_review(self):
        self.recipe()
        self.plan('复用组合“设备日报”，生成日报并归档',recipe=1)
        self.db.execute('UPDATE compositions SET active=0')
        self.blocked(self.read)
    def test_automatic_recipe(self):
        self.recipe()
        d=self.plan('读取“今日到货.html”，按区域汇总件数并归档',recipe=1)
        self.assertEqual(d['route'],1)
        self.assertEqual(self.read()['origin'],1)
    def test_recipe_conflict(self):
        self.recipe()
        self.blocked(self.plan,'用Chrome复用组合“设备日报”')
    def test_named_recipe_directory_not_report(self):
        self.recipe()
        d=self.plan('读取“今日到货.html”，复用组合“设备日报”，新建目录“第二批”。',recipe=1)
        self.assertEqual((d['delivery'],d['dest'],d['route']),('pack','第二批',1))
    def test_filename_not_permissions(self):
        (self.root/'监控软件归档.html').write_bytes(b'x')
        d=self.plan('按区域合计件数，读取“监控软件归档.html”。')
        self.assertFalse(d['desktop'])
        self.assertEqual(d['delivery'],'read')
    def test_ask_columns(self):
        self.plan('读取“今日到货.html”，按区域汇总，只回答。')
        d=self.read(MULTI)
        self.assertEqual((d['state'],d['measure']),('columns16',''))
        self.a(dict(cmd='columns16',ticket=d['ticket'],group='区域',measure='金额'))
        self.assertEqual(self.p.data['table']['total'],'15.75')
    def test_column_invented(self):
        self.plan()
        self.blocked(self.read,answer=dict(A,measure='不存在'))
    def test_columns_bound(self):
        self.plan()
        d=self.read(MULTI)
        self.blocked(self.a,dict(cmd='columns16',ticket=d['ticket'],group='其他',measure='金额'))
    def test_drift_before_columns(self):
        self.plan()
        d=self.read(MULTI);self.path.write_bytes(b'other')
        self.blocked(self.a,dict(cmd='columns16',ticket=d['ticket'],group='区域',measure='金额'))
    def test_output_limits(self):
        for goal,out in [('按渠道求和，只回答','read'),('按渠道计算，仅生成Excel','sheet'),('整理日报','word'),
                         ('生成报告并归档','pack'),('看看明细，不要生成报告','read')]:
            self.assertEqual(o.delivery(goal),out)
    def test_stop(self):
        self.p.interrupted=lambda:True
        with patch('orchestration.completion') as model:
            self.blocked(self.a,dict(cmd='plan16',goal=REPORT))
            model.assert_not_called()
    def test_workbook(self):
        self.assertEqual(extract(sheet_bytes(json.dumps(BASIC))[0]),BASIC)
    def test_bad_workbooks(self):
        from openpyxl import Workbook
        for kind in ('formula','hidden','merge','extra','rows'):
            book=Workbook();s=book.active
            for r in BASIC:s.append(r)
            if kind=='formula':s['B2']='=4+4'
            if kind=='hidden':s.row_dimensions[3].hidden=True
            if kind=='merge':s.merge_cells('A2:B2')
            if kind=='extra':book.create_sheet()
            if kind=='rows':s['A300']='额外行'
            buf=io.BytesIO();book.save(buf);book.close()
            self.blocked(extract,buf.getvalue())
    def test_retry_observation(self):
        with patch('sight.monitor.pixels'),patch('sight.win32gui.IsWindowEnabled',return_value=True),patch('sight.win32gui.ClientToScreen',return_value=(0,0)),patch('sight.time.sleep'),patch('saveview.client_image',side_effect=[ValueError('窗口图像为空'),'image']) as grab:
            native=Mock()
            self.assertEqual(capture(native,dict(root=4)),((0,0),'image'))
            self.assertEqual(grab.call_count,2)
            self.assertEqual(native.verify.call_count,3)
