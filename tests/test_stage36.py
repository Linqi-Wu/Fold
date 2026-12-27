"""Portable checks only. Real macOS integration is a separate acceptance gate."""
import base64
from pathlib import Path
import json
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import mac_adapter as native
from mac_session import Session
from mac_window import document
import modelhub30 as hub
from model_config import ConfigError
from pair_core import recommend
import portable_agent as pair


class Stage36(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.events=[]
        self.models=Mock()
        self.session=Session(self.events.append,self.root,self.models)
        self.draft=dict(title='测试 Note',text='第一行\nLine 2')
        self.models.draft.return_value=self.draft
        self.models.locate.return_value=True

    def test_intel(self):
        self.assertTrue(native.supported('x86_64',(10,15),True))
        self.assertFalse(native.supported('x86_64',(10,14),True))
        self.assertFalse(native.supported('x86_64',(11,0),False))

    def test_arm(self):
        self.assertTrue(native.supported('arm64',(11,0),False))
        self.assertFalse(native.supported('arm64',(10,15),False))
        self.assertFalse(native.supported('i386',(13,0),True))

    def test_vm_stat(self):
        for size in (4096,16384):
            s=f'Mach Virtual Memory Statistics: (page size of {size} bytes)\nPages free:  65536.\nPages inactive: 196608.\nPages speculative: 65536.'
            self.assertEqual(native.free_memory(s),size/4096)
        self.assertEqual(native.free_memory('invalid'),0)

    @patch('mac_adapter.read')
    @patch('mac_adapter.sys.platform','darwin')
    @patch('mac_adapter.platform.machine',return_value='x86_64')
    @patch('mac_adapter.platform.mac_ver',return_value=('10.15.7','',''))
    def test_no_avx2(self,m1,m2,read):
        read.side_effect=['SSE4',str(16*2**30),'','4']
        self.assertEqual(native.hardware()['backend'],'missing')

    @patch('pair_core.shutil.disk_usage')
    def test_sizing(self,usage):
        usage.return_value.free=8*2**30
        probe=dict(total=16,free=13,backend='cpu')
        store=self.session.store
        offer=recommend(store,probe)
        self.assertEqual((offer['index'],offer['remaining']),(1,5301776256))
        self.assertEqual(recommend(store,dict(probe,free=12))['problem'],'ram')
        usage.return_value.free=5*2**30
        self.assertEqual(recommend(store,probe)['problem'],'disk')

    def test_changed_offer(self):
        with self.assertRaises(ConfigError):
            pair.prepare(self.session.store,lambda:dict(total=8,free=5,backend='cpu'),1,threading.Event(),None)
        self.assertFalse(self.session.store.cache.exists())

    def test_server_scope(self):
        args=pair.command('llama-server',['a','proj'],'vision',18980,4)
        self.assertEqual(args[args.index('--host')+1],'127.0.0.1')
        self.assertEqual(args[args.index('-c')+1],'4096')
        self.assertTrue({'--offline','--no-agent','--no-webui','--mmproj','--image-min-tokens'}<=set(args))
        self.assertNotIn('--mmproj',pair.command('engine',['x'],'planner',18981,4))

    def test_bilingual(self):
        for lang in ('zh','en'):
            html=document(lang=='zh')
            self.assertIn('lang="'+lang+'"',html)
            self.assertIn("default-src 'none'",html)
            self.assertNotIn('/*FOLD_',html)
            self.assertNotIn('innerHTML',html)
            self.assertNotIn('script src=',html)

    def test_no_paths(self):
        for title in ('','x.txt','../a','a/b','~','file:evil','name\n','COM1','a\\b','x'*65,'a\0'):
            with self.assertRaises(ConfigError):pair.create_note(self.root,dict(title=title,text='ok'))
        self.assertFalse((self.root/'Notes').exists())

    def test_no_overwrite(self):
        p=pair.create_note(self.root,self.draft)
        with self.assertRaises(FileExistsError):pair.create_note(self.root,dict(self.draft,text='replace'))
        self.assertEqual(p.read_bytes(),self.draft['text'].encode())

    def test_tool_contract(self):
        fn=dict(name='draft_note',arguments=json.dumps(self.draft))
        valid=dict(function=fn)
        self.assertEqual(pair.parse_draft(dict(tool_calls=[valid])),self.draft)
        for calls in [[],[valid,valid],[dict(function=dict(fn,name='delete'))],
                      [dict(function=dict(fn,arguments='{"path":"other"}'))]]:
            with self.assertRaises(ConfigError):pair.parse_draft(dict(tool_calls=calls))

    def test_button_normalized(self):
        target=pair.LocalPair('engine')
        payload=base64.b64encode(b'\x89PNG\r\n\x1a\n'+bytes(8)+b'\0\0\2\x80\0\0\1\x80').decode()
        for text,ok in [('[740,750]',True),('[55,70]',False),('740,750',False),('["740",750]',False)]:
            with patch.object(target,'ask',return_value=dict(content=text)):
                self.assertEqual(target.locate(payload),ok)

    def test_preview_and_one_use(self):
        s=self.session
        s.ready=True
        s.execute('draft',dict(goal='test'))
        with self.assertRaises(ConfigError):s.execute('save',{})
        s.execute('locate',dict(image='sample'))
        token=s.confirm
        with self.assertRaises(ConfigError):s.execute('save',dict(ticket='wrong'))
        self.assertFalse((self.root/'Notes').exists())
        s.execute('save',dict(ticket=token))
        self.assertEqual(s.path.read_bytes(),s.original)
        with self.assertRaises(ConfigError):s.execute('save',dict(ticket=token))

    def test_visual_miss_blocks_save(self):
        s=self.session
        s.ready=True
        self.models.locate.return_value=False
        s.execute('draft',dict(goal='test'))
        s.execute('locate',dict(image='sample'))
        self.assertIsNone(s.confirm)
        self.assertEqual(self.events[-1]['code'],'miss')
        with self.assertRaises(ConfigError):s.execute('save',{})

    def test_stale_confirmation(self):
        s=self.session
        s.ready=True
        s.execute('draft',dict(goal='test'))
        s.execute('locate',dict(image='sample'))
        ticket=s.confirm
        s.execute('draft',dict(goal='new'))
        with self.assertRaises(ConfigError):s.execute('save',dict(ticket=ticket))

    @patch('mac_adapter.subprocess.run')
    def test_handoff(self,run):
        f=pair.create_note(self.root,self.draft)
        data=f.read_bytes()
        for app,opts in [('edit',['-g','-b','com.apple.TextEdit']),('finder',['-R'])]:
            native.handoff(self.root,f,data,app)
            self.assertEqual(run.call_args.args[0],['/usr/bin/open',*opts,str(f)])
        with self.assertRaises(ConfigError):native.handoff(self.root,f,data,'other')
        with self.assertRaises(ConfigError):native.handoff(self.root,f,b'changed','edit')
        with self.assertRaises(ConfigError):native.handoff(self.root,self.root/'file.txt',data,'edit')
        self.assertEqual(run.call_count,2)

    def test_busy_cancel(self):
        self.session.active=True
        self.session.dispatch(dict(action='stop'))
        self.assertTrue(self.session.stop.is_set())
        self.models.interrupt.assert_called_once()

    def test_unknown_action(self):
        for val in [None,{},dict(action='execute'),dict(action=['delete'])]:
            self.session.dispatch(val)
        self.assertFalse(self.session.active)
        self.assertFalse(self.events)

    def test_shutdown(self):
        self.session.shutdown()
        self.session.dispatch(dict(action='start'))
        self.assertFalse(self.events)
        self.models.close.assert_called_once()

    def test_access_denied(self):
        with patch('mac_adapter.textedit_matches',side_effect=ConfigError('ax')):
            self.session.run('verify',{})
        self.assertEqual(self.events[0],dict(event='error',code='ax'))
