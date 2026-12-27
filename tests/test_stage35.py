"""Offline contracts for the universal first-use installer."""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import threading
import unittest

import autopair35 as quick
import deployment
import modelhub30 as hub
from model_config import ConfigError


def machine(total=32,free=25,backend='cuda',vram=8,shared=False):
    return dict(total=total,free=free,commit=free,cores=8,backend=backend,
                gpu=dict(unified=shared,free=vram,total=vram) if backend!='cpu' else None)


class Selection(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store=hub.Store(Path(folder.name))
        disk=patch.object(quick.shutil,'disk_usage',return_value=SimpleNamespace(free=22*quick.GIB))
        self.disk=disk.start()
        self.addCleanup(disk.stop)

    def test_catalog(self):
        self.assertEqual([hub.total(hub.validate(p)) for p in quick.CATALOG],[4683073632,1117320736,4184455520])
        self.assertEqual([len(p['files']) for p in quick.CATALOG],[2,1,2])
        self.assertTrue(hub.project(quick.CATALOG[2]['files'][-1]['path']))

    def test_low_memory(self):
        self.assertEqual(quick.recommend(self.store,machine(8,7))['problem'],'ram')

    def test_memory_pressure(self):
        self.assertEqual(quick.recommend(self.store,dict(machine(),commit=8))['problem'],'ram')

    def test_unavailable(self):
        for v in ('missing','error'):
            self.assertEqual(quick.recommend(self.store,machine(backend=v))['problem'],'engine')

    def test_no_access(self):
        self.assertEqual(quick.recommend(self.store,machine(),False)['problem'],'workspace')

    def test_no_space(self):
        self.disk.return_value.free=5*quick.GIB
        self.assertEqual(quick.recommend(self.store,machine())['problem'],'disk')

    def test_small_disk(self):
        self.disk.return_value.free=7*quick.GIB
        self.assertEqual(quick.recommend(self.store,machine())['index'],1)

    def test_cpu(self):
        for hw in [machine(backend='cpu'),machine(backend='unmetered'),machine(vram=3)]:
            r=quick.recommend(self.store,hw)
            self.assertEqual((r['index'],r['profile'],r['remaining']),(1,'cpu',5301776256))

    def test_regular(self):
        for hw in [machine(),machine(vram=1,shared=True)]:
            r=quick.recommend(self.store,hw)
            self.assertEqual((r['index'],r['profile'],r['remaining']),(0,'eco',8867529152))

    def test_sixteen(self):
        self.assertEqual(quick.recommend(self.store,machine(16,14))['index'],1)

    def test_resume(self):
        p=quick.CATALOG[1]
        key=self.store.save(p)
        folder=self.store.cache/key
        folder.mkdir()
        (folder/(p['files'][0]['path']+'.part')).write_bytes(b'GGUF')
        r=quick.recommend(self.store,machine())
        self.assertEqual((r['index'],r['remaining']),(1,5301776252))

    def test_damaged(self):
        key=self.store.save(quick.CATALOG[2])
        (self.store.cache/(key+'.bad')).touch()
        self.assertEqual(quick.recommend(self.store,machine())['problem'],'damaged')

    def test_no_network_during_scan(self):
        with patch.object(hub,'public_json',side_effect=AssertionError):
            quick.recommend(self.store,machine())
        self.assertFalse(self.store.cache.exists())


class PairFlow(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.replies=[]
        self.manager=hub.Manager(folder.name,None,lambda *a,**k:None)
        self.apply=[]
        self.inst=quick.PairInstall(self.manager,lambda kind,**m:self.replies.append(m),self.apply.append)
        self.fake=dict(index=0,total=900,remaining=900,profile='eco')
        for k,v in [('recommend',self.fake),('hardware',machine())]:
            mock=patch.object(quick,k,side_effect=lambda *args,value=v:value.copy())
            mock.start();self.addCleanup(mock.stop)
    def test_invalid_token(self):
        self.inst.quote(machine(),True)
        self.inst.start('other')
        self.assertEqual(self.replies[-1]['reason'],'expired')

    def test_old_token(self):
        token=self.inst.quote(machine(),True)['token']
        self.inst.quote(machine(),True)
        self.inst.start(token)
        self.assertEqual(self.replies[-1]['reason'],'expired')

    def test_expired_token(self):
        a=self.inst.quote(machine(),True)
        with patch.object(quick.time,'monotonic',return_value=1e20):self.inst.start(a['token'])
        self.assertEqual(self.replies[-1]['reason'],'expired')

    def test_contention(self):
        token=self.inst.quote(machine(),True)['token']
        self.manager.worker=threading.current_thread()
        self.inst.start(token)
        self.assertEqual(self.replies[-1]['event'],'busy')

    def test_change(self):
        with self.assertRaisesRegex(ConfigError,'changed'):
            self.inst.install(dict(self.fake,remaining=3))
        self.assertFalse(self.apply)

    def test_partial_failure(self):
        with patch.object(self.manager.store,'execute',side_effect=[None,hub.Damaged('test')]):
            self.inst.run(self.fake)
        self.assertEqual(self.replies[-1]['reason'],'damaged')
        self.assertFalse(self.apply)

    def test_pause(self):
        def pause(*args,**kw):self.manager.stop.set()
        with patch.object(self.manager.store,'execute',side_effect=pause) as download:
            self.inst.run(self.fake)
        self.assertEqual(self.replies[-1]['reason'],'paused')
        self.assertEqual(download.call_count,1)
        self.assertFalse(self.apply)

    def test_success(self):
        with patch.object(self.manager.store,'execute') as download,patch.object(quick,'configure',return_value='pair'):
            self.inst.run(self.fake)
        self.assertEqual(download.call_count,2)
        self.assertEqual(self.apply,['pair'])

    def test_cpu_directory(self):
        root=self.inst.store.root
        self.assertEqual(deployment.standalone_engine(root),root/'Engine')
        (root/'CpuEngine').mkdir()
        (root/'CpuEngine/llama-server.exe').touch()
        with patch.dict(os.environ,CUDA_VISIBLE_DEVICES='-1'):
            self.assertEqual(deployment.standalone_engine(root),root/'CpuEngine')
