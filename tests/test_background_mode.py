"""No actual desktop input or model calls. Verify foreground and output boundaries."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from server import RUN
from center_core import Controller,details
from relay_native import Native
import background_mode as mode
import wincontrols

class BackgroundTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(mode.configure,mode.enabled())
        mode.configure(True)
    def test_guard_with_no_foreground(self):
        with patch('win32gui.GetForegroundWindow',return_value=0):
            self.assertRaises(ValueError,mode.protect_target,111)
    def test_guard_active_window_or_its_dialog(self):
        with patch('win32gui.GetForegroundWindow',return_value=123),patch('win32gui.GetAncestor',return_value=456):
            for h in (123,456):
                self.assertRaises(ValueError,mode.protect_target,h)
            mode.protect_target(789)
    def test_no_action_when_target_is_active(self):
        with patch('win32gui.GetForegroundWindow',return_value=123),patch('subprocess.run') as invoke:
            self.assertRaises(ValueError,wincontrols.exchange,{'root':123},operation='tab')
            relay=Native()
            with patch.object(relay,'verify',side_effect=lambda x:x):
                self.assertRaises(ValueError,relay.exchange,{'root':123},op='list')
            invoke.assert_not_called()
    def test_no_menu_popup(self):
        with patch('background_mode.protect_target'),patch('subprocess.run') as invoke:
            self.assertRaises(ValueError,wincontrols.exchange,{'root':1},operation='open_find')
            invoke.assert_not_called()
    def test_manual_switch(self):
        for value in (0,1,'off',None):self.assertRaises(ValueError,mode.configure,value)
        self.assertRaises(ValueError,mode.interactive_only,'打开记事本')
        mode.configure(False)
        mode.interactive_only('打开记事本')
    def task(self,goal):
        temp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(temp.cleanup)
        folder=Path(temp.name)
        control=Controller(folder/'Workspace',folder/'LocalData',True)
        self.addCleanup(control.close)
        proposed={'steps':[dict(op='create',path='样本.txt',purpose='按要求生成内容')]}
        with patch('planning.completion',return_value=proposed):
            control.perform(dict(action='ask',mode='plan',text=goal),lambda n:None)
        ticket=details(control.w,1)['ticket']
        self.assertEqual(details(control.w,1)['review'],'pending')
        path=folder/'Workspace'/'样本.txt'
        self.assertFalse(path.exists())
        return control,ticket,path
    def test_text_does_not_open_editor(self):
        c,ticket,path=self.task('新建“样本.txt”，写入“青梅”。')
        with patch('workflow.Agent') as agent,patch('workflow.render',return_value='青梅'):
            c.perform(dict(action='approve',id=1,ticket=ticket),lambda n:None)
            agent.assert_not_called()
        self.assertEqual(path.read_text(encoding='utf8'),'青梅')
    def test_requested_notepad_is_held(self):
        c,ticket,path=self.task('用记事本新建“样本.txt”，写入“青梅”。')
        with patch('workflow.Agent') as agent,patch('workflow.render',return_value='青梅'):
            c.perform(dict(action='approve',id=1,ticket=ticket),lambda n:None)
            self.assertEqual(c.w.job(1)['status'],'paused')
            self.assertIn('纯后台',c.w.job(1)['error'])
            agent.assert_not_called()
        self.assertFalse(path.exists())
    def test_cannot_overwrite(self):
        c,ticket,path=self.task('新建“样本.txt”，写入“青梅”。')
        path.write_text('保留',encoding='utf8')
        with self.assertRaises(ValueError):
            c.perform(dict(action='approve',id=1,ticket=ticket),lambda n:None)
        self.assertEqual(path.read_text(encoding='utf8'),'保留')
