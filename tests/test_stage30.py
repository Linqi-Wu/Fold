"""No network, no inference. Exercise Windows staging, resumable HTTP and the manager protocol."""
import copy,hashlib,io,json,os,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_stage29 import gguf,host
from model_config import defaults,ConfigError
import discovery29 as d
import modelhub30 as h

def rec(path,data):
    return dict(path=path,size=len(data),sha=hashlib.sha256(data).hexdigest())
def hub_record(f):
    return dict(rfilename=f['path'],size=f['size'],lfs=dict(size=f['size'],sha256=f['sha']))
def sink(**kwargs):pass

class HubTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.r=Path(td.name)
        self.payload=gguf(self.r/'sample.gguf','Desk',extra=b'a'*(h.BLOCK+99)).read_bytes()
        self.proj=gguf(self.r/'sample-mmproj.gguf','Desk',True).read_bytes()
        self.plan=dict(repo='example/Desk',rev='a'*40,files=[rec('quant/Desk-Instruct.gguf',self.payload)])
        self.stop=threading.Event()
        self.store=h.Store(self.r,self.response)
        self.requests=[];self.ignore=False;self.truncate=False
        self.key=h.jobkey(self.plan)
        self.hw=patch.object(h,'hardware',return_value=host())
        self.hw.start();self.addCleanup(self.hw.stop)

    def response(self,url,offset=0):
        self.requests.append(offset)
        data=self.proj if 'mmproj' in url else self.payload
        total=len(data)
        if self.ignore:offset=0
        res=io.BytesIO(data[offset:total//2 if self.truncate else None])
        res.headers={'Content-Length':str(total-offset)}
        res.status=206 if offset else 200
        if offset:res.headers['Content-Range']=f'bytes {offset}-{total-1}/{total}'
        return res

    def save(self):
        self.key=self.store.save(self.plan)
        self.dest=self.store.models/self.key
        self.temp=self.store.cache/self.key

    def install(self,**kwargs):return self.store.execute(self.key,self.stop,sink,**kwargs)
    def state(self):return self.store.listing()['jobs'][0]['status']

    def test_split_and_projection(self):
        self.plan['files']=[rec(f'q/Desk-{n:05d}-of-00002.gguf',self.payload) for n in (1,2)]+[rec('Desk-mmproj.gguf',self.proj)]
        self.save();self.install()
        self.assertEqual(self.state(),'ready')
        self.assertEqual(len(list(self.dest.iterdir())),3)
        with patch.object(h,'active',return_value=(set(),set())):
            self.assertTrue(self.store.draft(self.key,'vision',defaults())['vision']['projector'].endswith('Desk-mmproj.gguf'))

    def test_incomplete_and_ambiguous(self):
        single=hub_record(self.plan['files'][0])
        orphan=hub_record(rec('Desk-00001-of-00003.gguf',self.payload))
        self.assertFalse(h.groups([orphan])[0])
        self.assertFalse(h.groups([single,single])[0])
        self.assertFalse(h.groups([hub_record(rec('Desk-be.gguf',self.payload))])[0])

    def test_paths(self):
        for name in ['../m.gguf','a//x.gguf','x\\b.gguf','D:/x.gguf','con.gguf','xx:y.gguf','a/.git/x.gguf','m.gguf.exe','mmproj.gguf']:
            with self.subTest(name=name),self.assertRaises(ConfigError):
                h.validate(dict(self.plan,files=[rec(name,self.payload)]))
        for k in ['../../..','',123,None,'A'*24]:
            with self.assertRaises(ConfigError):self.store.read(k)

    def test_untrusted_url(self):
        for url in ['http://huggingface.co/path','https://huggingface.co.example.org','https://huggingface.co@localhost',
                    'https://localhost:8000','file:///dir/x','https://huggingface.co:9000']:
            with self.assertRaises(ConfigError):h.check_url(url)
        self.assertTrue(h.check_url('https://cas-bridge.xethub.hf.co/object'))

    def test_untrusted_record(self):
        self.save()
        (self.store.cache/(self.key+'.json')).write_text(json.dumps(dict(self.plan,rev='b'*40)))
        with self.assertRaises(ConfigError):self.install()
        self.assertEqual(self.store.listing()['invalid'],1)
        self.assertFalse(self.requests)

    def test_hash_metadata_required(self):
        raw=hub_record(self.plan['files'][0])
        for invalid in [None,'f'*63,'g'*64]:
            raw['lfs']['sha256']=invalid
            self.assertFalse(h.groups([raw])[0])
        raw=hub_record(self.plan['files'][0]);raw['size']+=3
        self.assertFalse(h.groups([raw])[0])

    def test_pause_reopen(self):
        self.save()
        def pause(**data):
            if data['done']>0:self.stop.set()
        with patch.object(h,'BLOCK',len(self.payload)//2+1),patch.object(h.time,'monotonic',side_effect=range(500)):
            with self.assertRaises(h.Paused):self.store.execute(self.key,self.stop,pause)
        self.assertFalse(self.dest.exists());self.assertEqual(self.state(),'paused')
        self.store=h.Store(self.r,self.response)
        self.stop.clear();self.install()
        self.assertEqual(self.requests,[0,len(self.payload)//2+1])
        self.assertEqual(self.state(),'ready')

    def test_interrupted_socket(self):
        self.save();self.truncate=True
        with self.assertRaises(ConfigError):self.install()
        self.assertFalse(self.dest.exists())
        self.truncate=False;self.install()
        self.assertEqual(self.requests,[0,len(self.payload)//2])

    def test_ignored_range(self):
        self.save();self.temp.mkdir()
        (self.temp/'Desk-Instruct.gguf.part').write_bytes(self.payload[:125])
        self.ignore=True;self.install()
        self.assertEqual(self.requests,[125])
        self.assertEqual((self.dest/'Desk-Instruct.gguf').read_bytes(),self.payload)

    def test_empty_fragment(self):
        self.save();self.temp.mkdir()
        (self.temp/'Desk-Instruct.gguf.part').touch()
        self.install()
        self.assertEqual(self.state(),'ready')

    def test_wrong_range(self):
        self.save();self.temp.mkdir()
        p=self.temp/'Desk-Instruct.gguf.part'
        p.write_bytes(self.payload[:32])
        def wrong(*args):
            r=self.response(*args);r.headers['Content-Range']='bytes 0-31/32';return r
        self.store.opener=wrong
        with self.assertRaises(ConfigError):self.install()
        self.assertEqual(p.stat().st_size,32)

    def test_no_space(self):
        self.save()
        with patch.object(h.shutil,'disk_usage',return_value=SimpleNamespace(free=1)):
            with self.assertRaises(ConfigError):self.install()
        self.assertFalse(self.dest.exists());self.assertFalse(self.requests)

    def test_integrity_and_explicit_retry(self):
        self.save()
        real=self.payload;self.payload=real[:-1]+b'x'
        with self.assertRaises(h.Damaged):self.install()
        self.assertEqual(self.state(),'damaged')
        self.assertFalse(self.dest.exists())
        with self.assertRaises(ConfigError):self.install()
        self.payload=real;self.install(retry=True)
        self.assertTrue(list(self.store.cache.glob(self.key+'.failed-*')))
        self.assertEqual(self.state(),'ready')

    def test_invalid_gguf(self):
        self.payload=b'GGUF\x03\x00\x00\x00'+b'\x00'*48
        self.plan['files']=[rec('bad.gguf',self.payload)]
        self.save()
        with self.assertRaises(h.Damaged):self.install()
        self.assertFalse(self.dest.exists())
        self.assertFalse(d.inventory([self.temp],[]))

    def test_bad_installed(self):
        self.save();self.install()
        f=self.dest/'Desk-Instruct.gguf'
        f.write_bytes(self.payload[:-1]+b'x')
        with self.assertRaises(h.Damaged):self.install(verify=True)
        self.assertEqual(self.state(),'invalid')
        self.assertFalse(d.inventory([self.store.models],[]))
        with self.assertRaises(ConfigError):self.install(retry=True)
        self.assertEqual(f.read_bytes()[-1:],b'x')

    def test_link(self):
        self.save();self.temp.mkdir()
        os.link(self.r/'sample.gguf',self.temp/'Desk-Instruct.gguf.part')
        with self.assertRaises(ConfigError):self.install()
        self.assertFalse(self.dest.exists())

    def test_nonmanifest(self):
        self.save();self.temp.mkdir();(self.temp/'extra.txt').touch()
        with self.assertRaises(ConfigError):self.install()
        self.assertFalse(self.dest.exists())

    def test_recheck_and_no_overwrite(self):
        self.save();self.install()
        with self.assertRaises(ConfigError):self.install()
        self.install(verify=True)
        self.assertEqual(self.requests,[0])

    def test_sizing(self):
        for size,expected in [(3,'fit'),(12,'low'),(33,'large')]:
            self.assertEqual(h.suitability(size*h.GIB,host(32,12))['status'],expected)

    def test_disallow_gated(self):
        with patch.object(h,'public_json',return_value=dict(id='a/b',sha='b'*40,gated='auto',siblings=[])):
            with self.assertRaises(ConfigError):h.repository('a/b')

    def test_no_confirmation_no_network(self):
        mgr=h.Manager(self.r,None,lambda *a,**k:None)
        mgr.store=self.store
        mgr.info=dict(repo=self.plan['repo'],rev=self.plan['rev'],weights=[self.plan['files']],projections=[],hardware=host())
        q=mgr.dispatch('quote',dict(repo=self.plan['repo'],rev=self.plan['rev'],index=0,projection=-1))['quote']
        with self.assertRaises(ConfigError):mgr.dispatch('start',dict(token='bogus'))
        self.assertFalse(self.store.cache.exists());self.assertFalse(self.requests)
        mgr.dispatch('start',q)
        with self.assertRaises(ConfigError):mgr.dispatch('start',q)
        self.assertEqual(self.requests,[0])

    def test_message_is_redacted(self):
        self.assertNotIn('signed-url',h.error_message(OSError('signed-url')))

    def test_no_visual_projector(self):
        self.save();self.install()
        with patch.object(h,'active',return_value=(set(),set())):
            with self.assertRaises(ConfigError):self.store.draft(self.key,'vision',defaults())

    def test_draft_preserves_other_role(self):
        self.save();self.install()
        saved=defaults()
        saved['vision']=dict(mode='api',url='http://127.0.0.1:8080/v1',images=True,auth=True,id='vision',context=4096)
        before=copy.deepcopy(saved)
        with patch.object(h,'active',return_value=(set(),set())):
            cfg=self.store.draft(self.key,'planner',saved)
        self.assertEqual(cfg['vision'],before['vision']);self.assertEqual(before,saved)
        self.assertEqual(cfg['planner']['mode'],'gguf')
