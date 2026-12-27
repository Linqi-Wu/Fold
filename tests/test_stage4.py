"""Phase 4 offline checks using synthetic images, isolated directories and no server."""
import tempfile,unittest,json,io,contextlib
from pathlib import Path
from unittest.mock import patch,Mock
from PIL import Image
import agent
from agent import Agent
from journal import Journal
from server import RUN,QWEN_CONTEXT
from grounding import VisualStop,parse,prompt,inside,checked_point,browser_click,save_prompt
from holo import Vision,CONTEXT,vision,image_url

class Safety(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.db=Journal(self.d/'journal')
        self.addCleanup(self.db.close)
        self.root=self.d/'Workspace'
        self.bot=Agent(self.root,dual=True,journal=self.db)
        self.im=Image.new('RGB',(1000,500),'white')
        self.box=(200,200,300,300)
    def test_context(self):
        self.assertEqual((QWEN_CONTEXT,CONTEXT),(65536,8192))
    def test_parse(self):
        self.assertEqual(parse(' [45, 1000] '),(45,1000))
        for raw in ('[0,1,2]','[1,-5]','[1001,1]','[true,12]','[20.2,2]','{"x":3,"y":5}','[55,45] click','[]','[NaN,1]','',None):
            self.assertRaises(VisualStop,parse,raw)
    def test_target(self):
        for text in ('   ','\nButton','a'*91):self.assertRaises(VisualStop,prompt,text)
    def test_dpi_restored_after_error(self):
        import ctypes
        from grounding import locate_only
        current=ctypes.windll.user32.GetThreadDpiAwarenessContext
        current.restype=ctypes.c_void_p
        before=current()
        with patch('grounding._locate_window',side_effect=VisualStop('changed')):
            self.assertRaises(VisualStop,locate_only,'title','item')
        self.assertEqual(current(),before)
    def test_bounds(self):
        self.assertTrue(inside((250,257),self.box))
        for p in [(200,233),(299,250),(100,20),(-2,220)]:self.assertFalse(inside(p,self.box))
    def test_hit(self):
        with patch.object(vision,'ask',return_value='[250,500]'),patch('qwen.vision_point') as fallback:
            hit=checked_point(self.im,'保存',self.box)
            self.assertEqual(hit['point'],[250,250])
            self.assertEqual(hit['attempts'],1)
            fallback.assert_not_called()
    def test_recovery(self):
        with patch.object(vision,'ask',return_value='[100,500]'),patch('qwen.vision_point',return_value='[245,502]') as fallback:
            self.assertEqual(checked_point(self.im,'保存',self.box)['model'],'Qwen4')
            fallback.assert_called_once()
    def test_miss(self):
        with patch.object(vision,'ask',return_value='[0,500]') as m,patch('qwen.vision_point',return_value='[1,2]') as f:
            self.assertRaises(VisualStop,checked_point,self.im,'保存',self.box)
            m.assert_called_once();f.assert_called_once()
    def test_malformed(self):
        with patch.object(vision,'ask',return_value='write something'),patch('qwen.vision_point') as f:
            self.assertRaises(VisualStop,checked_point,self.im,'保存',self.box)
            f.assert_not_called()
    def test_worker_error(self):
        with patch.object(vision,'ask',side_effect=TimeoutError('internal')) as m:
            self.assertRaises(VisualStop,checked_point,self.im,'保存',self.box)
            m.assert_called_once()
    def test_worker_stopped(self):
        v=Vision()
        self.assertRaises(RuntimeError,v.request,'/props')
        v.close()
    def test_cancel_window(self):
        ui=Mock();view=Mock()
        view.done.is_set.side_effect=[False,True]
        view.bounds=[self.box];view.save_index=0
        view.capture.return_value=image_url(self.im)
        ui.pending={'view':view,'p':self.root/'x.txt','value':'内容'}
        with patch.object(vision,'ask',return_value='[250,500]'):
            self.assertRaises(VisualStop,save_prompt,ui)
        self.assertIsNone(ui.pending)
        ui.write_editor.assert_not_called()
        view.select_point.assert_not_called()
    def test_page_change(self):
        page=Mock();link=Mock();link.count.return_value=1
        link.bounding_box.return_value={'x':200,'y':200,'width':100,'height':100}
        stream=io.BytesIO();self.im.save(stream,format='PNG')
        page.screenshot.side_effect=[stream.getvalue(),b'changed']
        with patch.object(vision,'ask',return_value='[250,500]'):
            self.assertRaises(VisualStop,browser_click,page,link,'立即查看')
        link.click.assert_not_called()
    def test_explicit_files(self):
        self.bot.task='读取通知.txt，新建工作小结.txt'
        with patch.object(vision,'start') as start:
            for path in ('小结.txt','别的.txt','../其他.txt'):
                self.assertRaises(ValueError,self.bot.execute,'note_new',dict(path=path,content='1'))
            self.assertRaises(ValueError,self.bot.execute,'inspect_file',dict(path='其他.txt'))
            start.assert_not_called()
    def test_tool_gate(self):
        self.bot.task='只读测试.txt'
        with patch.object(vision,'start') as start:
            for name in ('mock_send','mkdir','remember','note_new','visual_click','doc_create','shell','delete','submit'):
                self.assertRaises(ValueError,self.bot.execute,name,dict(path='测试.txt',content='1'))
            start.assert_not_called()
    def test_link_required(self):
        self.bot.task='点击页面.html 中的详情链接，新建清单.txt'
        with patch.object(vision,'start') as start:
            self.assertRaises(VisualStop,self.bot.execute,'note_new',dict(path='清单.txt',content='1'))
            start.assert_not_called()
    def test_no_teaching(self):
        self.bot.status='answered';self.bot.answer='完成'
        self.bot.events=[dict(name='note_new',result={'verified':True})]
        self.assertIsNone(self.db.record(self.bot,True))
        self.assertEqual(self.db.review(),[])
    def test_cli(self):
        with patch.object(agent,'HERE',self.d),patch.object(agent,'WORK',self.root),patch.object(agent,'api',return_value={'default_generation_settings':{'n_ctx':65536}}),patch('holo.verify'),patch('builtins.input',side_effect=['/模型','/定位 错误','/协作 只读查询','/释放视觉','exit']),patch('agent.call',return_value={'role':'assistant','content':'ok'}) as call:
            with contextlib.redirect_stdout(io.StringIO()) as output:agent.interactive()
        self.assertIn('65536',output.getvalue())
        self.assertIn('Holo3.1-4B',output.getvalue())
        self.assertIn('用法 /定位',output.getvalue())
        self.assertEqual(call.call_count,1)
        self.assertFalse(any(t['function']['name']=='mock_send' for t in call.call_args.args[1]))
if __name__=='__main__':unittest.main(verbosity=2)
