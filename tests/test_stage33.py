"""Stage 33. Synthetic device budgets, CPU-only switches and checked local headers."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import compat33 as c
from discovery29 import estimate, recommend
from first_run32 import recommendations
from model_config import builtin, ConfigError
from server import model_args
from test_stage29 import gguf, host, item


def graphics(free=8,unified=False):
    return dict(total=16,free=free,unified=unified)


class Compatibility(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.hw=dict(host(64,50,graphics()),backend='cuda',commit=46)
        self.items=[item('planner',7),item('vision',3)]
        self.pair=dict(version=1,planner=builtin('planner'),vision=builtin('vision'))
        for r in ('planner','vision'):
            self.pair[r].update(file=str(gguf(self.dir/(r+'.gguf'))),
                                projector=str(gguf(self.dir/(r+'.mmproj.gguf'),projection=True)),
                                context=4096,layers=0)

    def test_cpu_package_ignores_physical_gpu(self):
        hw=dict(self.hw,backend='cpu')
        plan=recommend(hw,self.items)
        self.assertEqual([plan['config'][r]['layers'] for r in c.ROLES],[0,0])
        self.assertEqual(plan['vram'],0)

    def test_cpu_preset(self):
        p=estimate(self.hw,self.items,0,1,'cpu')
        for r in c.ROLES:
            s=p['config'][r]
            self.assertEqual((s['layers'],s['context']),(0,4096))
            args=model_args(r,s,24081)
            self.assertEqual(args[args.index('--device')+1],'none')
            self.assertIn('--no-mmproj-offload',args)
            self.assertIn('--no-kv-offload',args)
        self.assertEqual(self.items[0]['spec']['layers'],99)

    def test_eco(self):
        e=estimate(self.hw,self.items,0,1,'eco')
        a=estimate(self.hw,self.items,0,1)
        self.assertLess(e['required'],a['required'])
        self.assertEqual((e['config']['planner']['context'],e['config']['vision']['context']),(8192,4096))

    def test_hardware_budget(self):
        self.assertLessEqual(c.budgets(self.hw)[1],44)
        self.assertEqual(c.budgets(dict(self.hw,commit=1))[1],0)
        self.assertGreater(c.budgets(dict(self.hw,commit=None))[1],44)

    def test_commit_blocks(self):
        hw=dict(self.hw,commit=4)
        self.assertEqual(recommend(hw,self.items)['status'],'low')
        self.assertTrue(all(x['status']=='ram' for x in recommendations(hw,40)))
        with self.assertRaisesRegex(ConfigError,c.LOW_RAM):c.preflight(self.pair,hw)
        self.assertGreater(c.preflight(self.pair,hw,live=True)['ram'],0)

    def test_profiles_reject_unrecognized(self):
        with self.assertRaises(ConfigError):estimate(self.hw,self.items,0,1,'fastest')

    def test_16gb_cap(self):
        result=recommend(host(16,14),[item('planner',1),item('vision',3)])
        self.assertEqual(result['status'],'ok')
        self.assertLessEqual(result['config']['planner']['context'],8192)
        self.assertLessEqual(result['config']['vision']['context'],4096)

    def test_unified(self):
        hw=host(118,94,graphics(1,True))
        r=recommend(hw,self.items)
        self.assertEqual(r['vram'],0)
        self.assertEqual(r['config']['planner']['layers'],99)
        self.assertLessEqual(r['required'],r['budget'])

    def test_shared_vram(self):
        for free in (0,1,2,3,4,6,8,12,16):
            p=recommend(dict(self.hw,gpu=graphics(free)),self.items)
            self.assertLessEqual(p['vram'],p['vramBudget'])
            if free<=1:self.assertEqual(p['vram'],0)

    def test_large_projector(self):
        v=dict(self.items[1],projection=2*c.GIB)
        self.assertEqual(c.allocate(v,4096,2),0)
        self.assertGreater(c.allocate(self.items[1],4096,2),0)

    def test_api_unchanged(self):
        pair=[item('planner',mode='api'),item('vision',mode='api')]
        hw=dict(host(8,1),backend='error',commit=.5)
        r=estimate(hw,pair,0,1,'cpu')
        self.assertEqual(r['status'],'ok')
        self.assertEqual(r['config']['planner']['context'],8192)
        with patch.object(c,'enrich',side_effect=AssertionError('unexpected probe')):
            self.assertIsNone(c.preflight(r['config']))

    def test_mixed(self):
        p=estimate(self.hw,[item('planner',mode='api'),self.items[1]],0,1,'cpu')
        self.assertEqual(p['config']['planner']['context'],8192)
        self.assertEqual(p['config']['vision']['context'],4096)

    def test_engine_failure(self):
        for status in ('missing','error'):
            hw=dict(self.hw,backend=status)
            self.assertEqual(recommend(hw,self.items)['status'],'engine')
            with self.assertRaisesRegex(ConfigError,c.NO_ENGINE):c.preflight(self.pair,hw)

    def test_engine_probe(self):
        def probe(result):
            with patch.object(subprocess,'run',return_value=SimpleNamespace(stdout=result,stderr=b'',returncode=0)):
                return c.probe_backend(self.dir)
        self.assertEqual(probe(b''),'missing')
        for name in ['llama-server.exe','llama.dll','ggml.dll','ggml-cpu.dll']:(self.dir/name).touch()
        self.assertEqual(probe(b' CUDA0: demo'),'cpu')
        (self.dir/'ggml-cuda.dll').touch()
        self.assertEqual(probe(b' CUDA0: demo'),'cuda')
        self.assertEqual(probe(b' (none)'),'cpu')
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('engine',10)):
            self.assertEqual(c.probe_backend(self.dir),'error')

    def test_unmetered_device(self):
        with patch.object(c,'probe_backend',return_value='cuda'),patch.object(c,'commit_available',return_value=11):
            hw=c.enrich(host(16,12),self.dir)
            self.assertEqual(hw['backend'],'unmetered')
            self.assertEqual(recommend(hw,self.items)['config']['vision']['layers'],0)

    def test_explicit_gpu_blocked(self):
        self.pair['vision']['layers']=99
        for mode in ('cpu','unmetered'):
            with self.assertRaisesRegex(ConfigError,c.NO_GPU):
                c.preflight(self.pair,dict(self.hw,backend=mode))

    def test_vram_blocked(self):
        self.pair['vision']['layers']=99
        with self.assertRaisesRegex(ConfigError,c.LOW_VRAM):c.preflight(self.pair,host(64,56,graphics(1)))

    def test_context_limit(self):
        self.pair['planner']['context']=65536
        with self.assertRaisesRegex(ConfigError,c.BAD_CONTEXT):c.preflight(self.pair,self.hw)

    def test_missing_shards(self):
        spec=self.pair['planner']
        spec['file']=str(gguf(self.dir/'m-00001-of-00002.gguf'))
        with self.assertRaisesRegex(ConfigError,c.BAD_SHARD):c.preflight(self.pair,self.hw)
        tail=gguf(self.dir/'m-00002-of-00002.gguf')
        self.assertGreater(c.inspect_spec(spec)['bytes'],tail.stat().st_size*2)
        spec['file']=str(tail)
        with self.assertRaisesRegex(ConfigError,c.BAD_SHARD):c.preflight(self.pair,self.hw)

    def test_bad_header(self):
        Path(self.pair['planner']['file']).write_bytes(b'GGUF'+b'x'*25)
        with self.assertRaisesRegex(ConfigError,c.BAD_HEADER):c.preflight(self.pair,self.hw)

    def test_matrix(self):
        for total in (8,16,24,32,64,128):
            for gpu in (None,graphics(2),graphics(12),graphics(6,True)):
                for profile in c.PROFILES:
                    hw=host(total,total-2,gpu)
                    p=estimate(hw,self.items,0,1,profile)
                    if p['status']=='ok':
                        self.assertLessEqual(p['required'],p['budget'])
                        self.assertLessEqual(p['vram'],p['vramBudget'])
                    for role in c.ROLES:
                        self.assertGreaterEqual(p['config'][role]['context'],2048)
                        if not gpu or profile=='cpu':self.assertEqual(p['config'][role]['layers'],0)
