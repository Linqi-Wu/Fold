"""Small synthetic GGUF headers, model-list mocks and resource profiles. No weights loaded."""
import io,struct,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from model_config import defaults,ConfigError,builtin
import discovery29 as d

def text(v):
    b=v.encode()
    return struct.pack('<Q',len(b))+b
def gguf(path,name='Local',projection=False,arch='example',limit=16384,extra=b''):
    meta={'general.name':name,'general.architecture':'clip' if projection else arch,
          'general.type':'mmproj' if projection else 'model',arch+'.context_length':limit,arch+'.block_count':24}
    payload=b''.join(text(k)+(struct.pack('<I',8)+text(v) if type(v) is str else struct.pack('<II',4,v)) for k,v in meta.items())
    path.write_bytes(struct.pack('<4sIQQ',b'GGUF',3,1,len(meta))+payload+extra)
    return path
def item(role,size=4,mode='gguf'):
    spec=builtin(role)
    if mode=='api':spec=dict(mode='api',id=role+'-api',url='http://127.0.0.1:8888/v1',images=False,context=8192,auth=False)
    return dict(spec=spec,bytes=0 if mode=='api' else size*d.GIB,label=role,known=role,occupied=False,limit=65536,blocks=32,kv=65536)
def host(total=64,free=56,gpu=None):return dict(total=total,free=free,gpu=gpu)
class Discovery(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root=Path(td.name)
        self.warnings=[]
    def scan(self,paths=()):return d.file_items([self.root],set(paths),self.warnings)
    def test_empty(self):
        self.assertIsNone(d.recommend(host(),self.scan()))
    def test_header_split(self):
        a=gguf(self.root/'model-00001-of-00002.gguf')
        b=gguf(self.root/'model-00002-of-00002.gguf')
        p=gguf(self.root/'model.mmproj.gguf',projection=True)
        all_=self.scan([b])
        self.assertEqual(len(all_),1)
        self.assertEqual(all_[0]['bytes'],sum(x.stat().st_size for x in (a,b,p)))
        self.assertEqual(all_[0]['shards'],2)
        self.assertTrue(all_[0]['occupied'])
        self.assertEqual(all_[0]['spec']['projector'],str(p))
        self.assertEqual(all_[0]['limit'],16384)
    def test_missing_split(self):
        gguf(self.root/'model-00001-of-00003.gguf')
        gguf(self.root/'other-00003-of-00003.gguf')
        self.assertFalse(self.scan())
        self.assertEqual(len(self.warnings),2)
    def test_bad_header(self):
        (self.root/'wrong.gguf').write_bytes(b'GGUF'+b'X'*80)
        (self.root/'broken.gguf').write_bytes(b'GGUF')
        self.assertEqual(self.scan(),[])
        self.assertTrue(self.warnings)
    def test_projection_mismatch(self):
        gguf(self.root/'main.gguf',name='Alpha')
        gguf(self.root/'main.mmproj.gguf',name='Beta',projection=True)
        self.assertFalse(self.scan()[0]['spec']['projector'])
    def test_ambiguous_projection(self):
        gguf(self.root/'main.gguf')
        for name in ('a','b'):gguf(self.root/(name+'.mmproj.gguf'),projection=True)
        self.assertFalse(self.scan()[0]['spec']['projector'])
    def test_no_broad_paths(self):
        for value in [r'\\host\share',r'C:\Temp\..\Folder','C:/','relative','https://example.invalid']:
            with self.subTest(value=value),self.assertRaises(ConfigError):d.locations(defaults(),value)
    def test_depth_bounded(self):
        deep=self.root/'a'/'b'/'c'/'d';deep.mkdir(parents=True)
        gguf(deep/'nested.gguf')
        self.assertFalse(self.scan())
    def test_duplicate_external(self):
        pair=dict(version=1,planner=builtin('planner'),vision=builtin('vision'))
        with self.assertRaises(ConfigError):d.duplicate(pair,{Path(pair['planner']['file'])})
        d.duplicate(pair,set())
    def test_guard_api(self):
        with patch.object(d,'active',side_effect=AssertionError('unused')):d.duplicate(defaults())
    def test_low_ram(self):
        small=[item('planner',2),item('vision',1)]
        self.assertEqual(d.recommend(host(32,4),small)['status'],'low')
        self.assertEqual(d.recommend(host(8,6),small)['status'],'oversize')
    def test_cpu_budget(self):
        a=[item('planner'),item('vision')]
        a[0]['limit']=4096
        r=d.recommend(host(),a)
        self.assertEqual(r['config']['planner']['context'],4096)
        self.assertEqual(r['config']['vision']['layers'],0)
        self.assertEqual(r['status'],'ok')
    def test_context_steps(self):
        a=[item('planner',5),item('vision',2)]
        result=d.recommend(host(32,14),a)
        self.assertLess(result['config']['planner']['context'],32768)
        self.assertEqual(result['status'],'ok')
    def test_separate_vram(self):
        r=d.recommend(host(gpu=dict(unified=False,free=12)),[item('planner',12),item('vision',2)])
        self.assertEqual(r['config']['vision']['layers'],99)
        self.assertTrue(0<r['config']['planner']['layers']<32)
    def test_shared_ram(self):
        a=[item('planner',46),item('vision',4)]
        r=d.recommend(host(118,90,dict(unified=True,free=4)),a)
        self.assertEqual(r['config']['planner']['layers'],99)
        self.assertEqual(r['config']['planner']['context'],65536)
        self.assertEqual(r['config']['vision']['context'],8192)
        a[1]['occupied']=True
        self.assertEqual(d.recommend(host(118,30),a)['status'],'occupied')
    def test_pick_fitting_pair(self):
        a=[item('planner',90),item('vision'),item('planner',3)]
        self.assertEqual(d.recommend(host(32,24),a)['planner'],2)
    def test_manual_roles(self):
        a=[item('planner'),item('vision')]
        a[1]['spec']['projector']=''
        for p,v in [(0,0),(0,1),(True,0),(-1,0),(2,0)]:
            with self.assertRaises(ConfigError):d.estimate(host(),a,p,v)
    def test_api_pair(self):
        r=d.recommend(host(8,1),[item('planner',mode='api'),item('vision',mode='api')])
        self.assertEqual(r['required'],0)
        self.assertEqual(r['status'],'ok')
        self.assertTrue(r['config']['vision']['images'])
        self.assertFalse(r['config']['planner']['images'])
    def test_mixed_budget(self):
        a=[item('planner',mode='api'),item('vision')]
        r=d.recommend(host(),a)
        self.assertLess(r['required'],8)
        self.assertEqual(r['config']['vision']['mode'],'gguf')
    def test_catalog(self):
        obj=dict(data=[dict(id='local-planner'),dict(id='local-planner'),dict(id='local-vision',max_model_len=4096),
                       dict(id='<script>'),dict(id='bad\n'),dict(id=None)])
        with patch.object(d.opener,'open',return_value=io.BytesIO(json.dumps(obj).encode())) as call:
            items,_=d.catalog('http://localhost:9032/v1')
            call.assert_called_once_with('http://127.0.0.1:9032/v1/models',timeout=1.5)
        self.assertEqual(len(items),2)
        self.assertEqual(d.recommend(host(),items)['config']['vision']['context'],4096)
    def test_no_remote(self):
        with patch.object(d.opener,'open') as get:
            for addr in ['http://example.invalid:8080','http://127.0.0.1:8888/v1?key=x','https://localhost:8090']:
                with self.assertRaises(ConfigError):d.discovery(defaults(),url=addr)
            get.assert_not_called()
    def test_bounded_catalog(self):
        for malformed in [b'{}',b'[]',b'x'*262145,b'null',b'not json']:
            with patch.object(d.opener,'open',return_value=io.BytesIO(malformed)):
                self.assertEqual(d.catalog('http://localhost:8033')[0],[])
    def test_pure_detection(self):
        with patch.object(d,'hardware',return_value=host()),patch.object(d,'active',return_value=(set(),set())),patch.object(d,'locations',return_value=[self.root]):
            self.assertEqual(d.discovery(defaults())['items'],[])
        self.assertEqual(list(self.root.iterdir()),[])
if __name__=='__main__':unittest.main()
