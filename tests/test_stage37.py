"""Shared contract for low memory, serial inference, Mac handoff and local APIs."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch,Mock

import modelhub30 as hub
import mac_adapter as native
from mac_session import Session
from model_config import ConfigError
from pair_core import COMPACT,COMPACT_VISION,desktop_offer,GIB,recommend,targets
from portable_agent import ExistingPair,LocalPair,command,box_center,prepare


def device(**overrides):
    return dict(dict(total=16,free=4.76,cores=4,backend='cpu',arch='x86_64',version='10.15'),**overrides)


def apis():
    return {r:dict(id=r,url='http://localhost:8123/v1') for r in ('planner','vision')}


class MacTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.store=hub.Store(self.root)
        disk=patch('pair_core.shutil.disk_usage')
        self.disk=disk.start()
        self.addCleanup(disk.stop)
        self.disk.return_value.free=50*GIB
        self.stop=threading.Event()

    def test_reproduce_observed_device(self):
        self.assertEqual(recommend(self.store,device())['problem'],'ram')
        offer=desktop_offer(self.store,device())
        self.assertEqual((offer['index'],offer['remaining'],offer['profile'],offer['context']),
                         (COMPACT,2669783904,'serial',2048))
        self.assertEqual(offer['vision'],COMPACT_VISION['repo'])

    def test_no_compact_in_concurrent_loader(self):
        self.assertEqual(recommend(self.store,device())['problem'],'ram')
        self.assertEqual(recommend(self.store,device(free=13))['index'],1)

    def test_low_resource(self):
        for hw in [device(free=4.49),device(total=7),device(commit=4)]:
            self.assertEqual(desktop_offer(self.store,hw)['problem'],'ram')
        self.assertEqual(desktop_offer(self.store,device(free=4.50))['index'],COMPACT)

    def test_compact_disk(self):
        self.disk.return_value.free=3*GIB
        self.assertEqual(desktop_offer(self.store,device())['problem'],'disk')
        self.disk.return_value.free=4*GIB
        self.assertEqual(desktop_offer(self.store,device(free=14))['index'],COMPACT)

    def test_engine_missing(self):
        self.assertEqual(desktop_offer(self.store,device(backend='missing'))['problem'],'engine')

    def test_cannot_switch_silently(self):
        with self.assertRaises(ConfigError):
            prepare(self.store,device,1,self.stop,lambda **data:None)
        self.assertFalse(self.store.cache.exists())

    def test_memory_rise_preserves_download(self):
        self.assertEqual(desktop_offer(self.store,device(free=15),COMPACT)['index'],COMPACT)
        self.store.save(COMPACT_VISION)
        self.assertEqual(desktop_offer(self.store,device(free=15))['index'],COMPACT)

    def test_catalog(self):
        for row in targets(COMPACT):self.assertEqual(hub.validate(row),row)
        self.assertEqual(hub.total(COMPACT_VISION),1552463168)
        with self.assertRaises(ConfigError):targets(-1)

    def test_bad_boxes(self):
        self.assertEqual(json.loads(box_center(dict(content='[570,640,950,880]'))['content']),[760,760])
        for text in ['[0,0,2000,28]','[900,300,30,10]','[1,2,3]','{}','[false,5,200,400]','1,2,3,4']:
            with self.assertRaises(ConfigError):box_center(dict(content=text))

    def test_cpu_options(self):
        args=command('test',['model','projector'],'vision',15078,4,True)
        for k,v in [('-c','2048'),('-b','256'),('--image-min-tokens','512'),('--image-max-tokens','512')]:
            self.assertEqual(args[args.index(k)+1],v)
        self.assertIn('--no-agent',args)
        self.assertIn('--offline',args)
        self.assertEqual(args[args.index('--host')+1],'127.0.0.1')

    def test_low_memory_during_task(self):
        model=LocalPair('test')
        model.serial=({},4,self.stop,lambda:3.8,{})
        with patch.object(model,'_launch') as launch:
            with self.assertRaisesRegex(ConfigError,'ram'):model.ask('planner','x')
            launch.assert_not_called()

    def test_rotating_files_unchanged(self):
        p=self.root/'demo'
        p.write_text('first')
        pair=LocalPair('unused')
        pair.serial=({'planner':[p]},4,self.stop,lambda:4.76,{'planner':pair._snapshot([p])})
        p.write_text('second')
        with self.assertRaisesRegex(ConfigError,'changed'):pair.ask('planner','x')

    def test_unloads_after_error(self):
        pair=LocalPair('test')
        pair.serial=({'planner':[]},4,self.stop,lambda:4.76,{'planner':[]})
        with patch.object(pair,'_launch'),patch.object(pair,'_request',side_effect=ConfigError('fail')),patch.object(pair,'_unload') as cleanup:
            with self.assertRaises(ConfigError):pair.ask('planner','x')
            cleanup.assert_called_once()

    def test_serial_stop(self):
        pair=LocalPair('test')
        pair.serial=({},4,self.stop,lambda:4.76,{})
        self.stop.set()
        with self.assertRaises(hub.Paused):pair.ask('vision',[])
        pair.close()
        self.assertIsNone(pair.serial)

    def test_user_visible_offer(self):
        events=[]
        session=Session(events.append,self.root)
        with patch('mac_adapter.hardware',return_value=device()),patch('mac_adapter.trusted',return_value=False):
            session.run('inspect',{})
        self.assertEqual(events[0]['offer']['index'],COMPACT)
        self.assertFalse(events[0]['ax'])
        self.assertFalse(session.ready)

    def test_reject_untrusted_urls(self):
        pair=ExistingPair()
        for url in ['https://remote.invalid/v1','http://127.0.0.1:80','http://127.0.0.1:5000/v1?arg=1','http://0.0.0.0:8080']:
            roles=apis()
            roles['vision']['url']=url
            with patch('model_api.request') as call:
                with self.assertRaises(ConfigError):pair.connect(roles,self.stop,lambda r:None)
                call.assert_not_called()

    def test_roles_and_keys(self):
        pair=ExistingPair()
        for setting in [dict(id='planner'),dict(key='not-sent'),dict(auth=True)]:
            roles=apis()
            roles['vision'].update(setting)
            with self.assertRaises(ConfigError):pair.connect(roles,self.stop,lambda r:None)

    def test_attached_services_not_owned(self):
        roles=apis()
        events=[]
        session=Session(events.append,self.root)
        with patch('model_api.request') as ask,patch('model_api.check_calls') as check,patch('subprocess.Popen') as proc:
            session.run('connect',dict(roles=roles))
            self.assertTrue(session.ready)
            self.assertTrue(events[-1]['connected'])
            self.assertEqual(ask.call_count,2)
            self.assertEqual(check.call_count,2)
            self.assertTrue(all(c.args[1] is None for c in ask.call_args_list))
            session.stop.set()
            session.run('stop',{})
            self.assertIs(session.pair,session.local)
            proc.assert_not_called()

    def test_partial_failure_disconnects(self):
        roles=apis()
        session=Session(lambda e:None,self.root)
        with patch('model_api.request'),patch('model_api.check_calls',side_effect=[None,ConfigError('probe')]):
            session.run('connect',dict(roles=roles))
        self.assertFalse(session.ready)
        self.assertIs(session.pair,session.local)

    def test_placement(self):
        from pathlib import PurePosixPath
        with patch('mac_adapter.Path',PurePosixPath):
            self.assertEqual(native.install_state('/Volumes/Fold/Fold.app'),'image')
            self.assertEqual(native.install_state('/private/var/folders/AppTranslocation/Fold.app'),'image')
            self.assertEqual(native.install_state('/Applications/Fold.app'),'copied')
