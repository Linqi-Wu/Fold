"""Windows on-demand sessions. No GPU, downloads, windows or real child processes."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import patch

import autopair35 as quick
import compat33
import modelhub30 as hub
import win_pair38 as win
from model_config import ConfigError, ModelStore, validate_config
from pair_core import COMPACT,targets


def hardware(**changes):
    return dict(dict(total=16,free=4.76,commit=6,backend='cpu',gpu=None,cores=4),**changes)


class WindowsPair(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.store=hub.Store(self.root)
        disk=patch('shutil.disk_usage',return_value=SimpleNamespace(free=10*win.GIB))
        self.disk=disk.start()
        self.addCleanup(disk.stop)
        self.pair=dict(version=1,serial=True)
        for role,plan in zip(win.ROLES,targets(COMPACT)):
            paths=[self.root/f['path'] for f in plan['files']]
            for f in paths:f.write_bytes(b'GGUF'+bytes(32))
            self.pair[role]=dict(mode='gguf',file=str(paths[0]),id='test-'+role,layers=0,context=2048,
                                 projector=str(paths[1]) if role=='vision' else '')

    def test_recommend_and_reserve(self):
        with patch.object(hub,'open_public',side_effect=AssertionError):
            q=quick.windows_offer(self.store,hardware())
            self.assertEqual((q['index'],q['total'],q['profile']),(2,2669783904,'serial'))
            self.disk.return_value.free=q['total']+win.GIB-1
            self.assertEqual(quick.windows_offer(self.store,hardware())['problem'],'disk')

    def test_budget_limits(self):
        self.assertEqual(quick.windows_offer(self.store,hardware(total=8,free=4.5,commit=4.5))['index'],2)
        for h in [hardware(total=7),hardware(free=4.49),hardware(commit=4.49)]:
            self.assertEqual(quick.windows_offer(self.store,h)['problem'],'ram')
            with self.assertRaises(ConfigError):win.check_budget(h)

    def test_workspace_and_engine(self):
        self.assertEqual(quick.windows_offer(self.store,hardware(),False)['problem'],'workspace')
        for b in ('error','missing'):
            self.assertEqual(quick.windows_offer(self.store,hardware(backend=b))['problem'],'engine')

    def test_resident_unchanged(self):
        self.assertEqual(quick.windows_offer(self.store,hardware(total=32,free=24,commit=24))['index'],1)
        self.assertEqual(quick.windows_offer(self.store,hardware(backend='cuda',gpu=dict(free=9,unified=False),
                         total=32,free=24,commit=24))['index'],0)

    def test_keep_accepted_small_pair(self):
        for b in ('cpu','cuda','unmetered'):
            h=hardware(backend=b,free=15,commit=15)
            self.assertEqual(quick.windows_offer(self.store,h,selected=COMPACT)['index'],2)

    def test_edit_constraints(self):
        for change in [dict(context=4096),dict(file=str(self.root/'wrong.gguf')),dict(layers=99),
                       dict(projector=str(self.root/'other.gguf'))]:
            spec=deepcopy(self.pair)
            spec['vision'].update(change)
            with self.assertRaises(ConfigError):validate_config(spec)
        for bad in (0,1,False,'yes'):
            with self.assertRaises(ConfigError):validate_config(dict(self.pair,serial=bad))

    def test_persistence(self):
        folder=self.root/'LocalData'
        ModelStore(folder).commit(self.pair)
        self.assertEqual(ModelStore(folder).saved,self.pair)

    def test_no_budget_shortcut(self):
        with patch.object(compat33,'inspect_spec',return_value=dict(bytes=win.GIB,kv=0,projection=0)):
            self.assertEqual(compat33.preflight(self.pair,hardware())['ram'],4.5)
            pair=deepcopy(self.pair)
            del pair['serial']
            with self.assertRaises(ConfigError):compat33.preflight(pair,hardware())

    def test_verify_before_loading(self):
        with self.assertRaises(hub.Damaged):win.Rotation(self.pair,threading.Event())

    def session(self):
        self.stop=threading.Event()
        with patch.object(hub,'verify_file') as verify:
            obj=win.Rotation(self.pair,self.stop)
            self.assertEqual(verify.call_count,3)
        self.addCleanup(obj.close)
        return obj

    def test_no_load_for_telemetry(self):
        r=self.session()
        with patch.object(win,'check_budget'),patch.object(r,'_infer',side_effect=AssertionError):
            self.assertEqual(r.request('planner','/health')['status'],'ok')
            self.assertEqual(r.request('vision','/props')['default_generation_settings']['n_ctx'],2048)

    def test_memory_drop(self):
        r=self.session()
        with patch.object(win,'check_budget',side_effect=ConfigError('ram')),patch.object(r,'_infer',side_effect=AssertionError):
            with self.assertRaises(ConfigError):r.request('planner','/v1/chat/completions',{})

    def test_changed_weight(self):
        r=self.session()
        Path(self.pair['vision']['projector']).write_bytes(b'changed')
        with patch.object(win,'check_budget'),patch.object(r,'_infer',side_effect=AssertionError):
            with self.assertRaises(ConfigError):r.request('vision','/v1/chat/completions',{})

    def test_stop_and_close(self):
        r=self.session()
        self.stop.set()
        with self.assertRaises(ConfigError):r.request('planner','/v1/chat/completions',{})
        self.stop.clear()
        r.close()
        with self.assertRaises(ConfigError):r.request('vision','/v1/chat/completions',{})

    def test_child_cleanup_after_failure(self):
        r=self.session()
        with patch.object(win,'check_budget'),patch('server.PrivateServer') as factory,patch('model_api.request',side_effect=[{},ConfigError('chat')]):
            with self.assertRaisesRegex(ConfigError,'chat'):r.request('planner','/v1/chat/completions',{})
            factory.return_value.close.assert_called_once()
            self.assertIsNone(r.active)

    def test_planner_requires_review_model_for_images(self):
        r=self.session()
        payload=dict(messages=[dict(role='user',content=[dict(type='image_url')])])
        with self.assertRaises(ConfigError):r.request('planner','/v1/chat/completions',payload)

    def test_swapped_save_buttons(self):
        import grounding
        im=SimpleNamespace(width=660,height=240,size=(660,240))
        for reply,bounds in [('[46,577,482,848]',[32,138,316,202]),('[518,575,952,852]',[344,138,628,202])]:
            with patch.object(grounding.vision,'rotation',object()),patch.object(grounding.vision,'ask',return_value=reply) as ask:
                result=grounding.checked_point(im,'保存 Save button',bounds)
                self.assertEqual(result['attempts'],1)
                self.assertIn('bounding box',ask.call_args.args[1])
                self.assertTrue(grounding.inside(result['point'],bounds))

    def test_box_is_not_permission(self):
        import grounding
        im=SimpleNamespace(width=660,height=240,size=(660,240))
        with patch.object(grounding.vision,'rotation',object()),patch('qwen.vision_point',return_value='[]'):
            for reply in ('[]','[43,23]','[0,50,1001,800]','[46,577,482,848]'):
                with patch.object(grounding.vision,'ask',return_value=reply),self.assertRaises(grounding.VisualStop):
                    grounding.checked_point(im,'保存 Save button',[344,138,628,202])
