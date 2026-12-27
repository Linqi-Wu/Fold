"""Project collaboration on disposable fixtures only. No remote service or real project."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import test_project96 as prior
import checks96
import context99
import project96
import git99

FIX={'subtotal':prior.GOOD,'payable':'def payable(price, count, coupon):\n    return max(0, subtotal(price, count) - coupon)'}


def index_for(files,version=2,flags=0):
    result=b'DIRC'+struct.pack('>II',version,len(files))
    for path,data in files.items():
        name=path.encode()
        oid=hashlib.sha1(b'blob %d\0'%len(data)+data).digest()
        entry=b'\0'*40+oid+struct.pack('>H',flags|len(name))+name
        result+=entry+b'\0'*(8-len(entry)%8)
    return result+hashlib.sha1(result).digest()


class ContextTests(unittest.TestCase):
    setUp=prior.ProjectTests.setUp
    register=prior.ProjectTests.register
    act=prior.ProjectTests.act
    commit=prior.ProjectTests.commit
    until=prior.ProjectTests.until

    def scan(self,path,native=True):
        return self.p.handle(dict(action='nativeFolder99',serial=1,folder=str(path)),native=native)

    def select(self):
        data=self.act('example99',confirm=True)
        self.assertEqual(data['phase'],'indexed')
        self.assertEqual(data['project']['files'][0]['dependencies'],[1])
        self.assertEqual(data['project']['files'][1]['affected'],[0,2])
        self.assertEqual(data['project']['git'],'none')
        self.root=Path(data['project']['folder'])
        r=self.act('plan99',ids=[1,0])
        self.assertEqual(r['status'],'ok',r)
        self.assertEqual(r['project']['impact'],['receipt.py'])
        self.paths=self.p.group.paths
        self.old=[p.read_bytes() for p in self.paths]
        self.p.call=lambda *args:json.dumps(FIX)
        return dict(text=r['text'],sets=[a['cases'] for a in r['batch']['files']],joint=r['batch']['joint'])

    def ready(self):
        q=self.select()
        v=self.act('prepare98',**q)['preview']
        self.assertEqual(self.act('send',confirm=True,ticket=v['ticket'])['status'],'ok')
        self.until('proposed')
        self.act('test',confirm=True)
        return self.until('tested')

    def test_native_only(self):
        self.assertEqual(self.scan(self.home,False)['status'],'invalid')
        self.assertEqual(self.scan(self.home.drive+'\\')['status'],'scope')
        self.assertEqual(self.scan(self.home)['phase'],'indexed')
        for ids in [[0,False],[0,0],[0,1],['report.py',0],[0,-1]]:
            self.assertEqual(self.act('plan99',ids=ids)['status'],'selection99')

    def test_directory_boundaries(self):
        for item in ('.git','.venv','venv','node_modules','__pycache__','.secret'):
            folder=self.home/item
            folder.mkdir()
            (folder/'hidden.py').write_text('def private(): return 1')
        (self.home/'bad.py').write_bytes(b'\xff')
        (self.home/'payment.py').write_text("raise Exception('never run')\nimport report\n")
        x=context99.Index(self.home)
        self.assertEqual(x.files,['payment.py','report.py'])
        self.assertEqual(x.deps['payment.py'],['report.py'])
        self.assertEqual(x.skipped,1)

    def test_file_count_limit(self):
        for i in range(65):
            (self.home/f'p{i}.py').touch()
        self.assertEqual(self.scan(self.home)['status'],'scope')

    def test_relative_import_chain(self):
        (self.work/'a.py').write_text('from .b import price')
        (self.work/'b.py').write_text('from . import c\ndef price(): return 1')
        (self.work/'c.py').write_text('def main(): return 2')
        x=context99.Index(self.home)
        self.assertEqual(context99.expand(x.reverse,['workspace/c.py']),['workspace/a.py','workspace/b.py'])

    def test_preview_minimization(self):
        q=self.select()
        v=self.act('prepare98',**q)['preview']
        body=json.loads(v['prompt'].splitlines()[1])
        self.assertEqual(body['required_calls'],{'payable':['subtotal']})
        for text in ('receipt','local-only','prices/base','checkout.py','==',str(self.root)):
            self.assertNotIn(text,v['prompt'])

    def test_no_new_calls_or_deleted_dependencies(self):
        self.select()
        for expr in ['price * count - coupon','unknown(price)','__import__("sys")','subtotal(price,count) + open(1)']:
            data=dict(FIX,payable='def payable(price, count, coupon):\n    return '+expr)
            with self.assertRaises(ValueError):
                self.p.group.parse(json.dumps(data))

    def test_cyclic_edges(self):
        with self.assertRaises(ValueError):
            checks96.joined_cases('f(1)==1',['f','g'],{'f':['g'],'g':['f']})

    def test_missing_actual_call_fails(self):
        a='def a(x): return x'
        b='def b(x): return x if x else a(x)'
        joint=checks96.run_group([a,b],['a(4)==4','b(4)==4'],'b(4)==4',{'b':['a']})[-1]
        self.assertFalse(joint[0]['passed'])
        nested=checks96.run_group([a,b],['a(4)==4','b(4)==4'],'b(a(4))==4',{'b':['a']})[-1]
        self.assertFalse(nested[0]['passed'])

    def test_restricted_worker_and_reopen(self):
        r=self.ready()
        self.assertTrue(r['passed'])
        self.assertEqual(len(r['batch']['rows'][1]),4)
        self.assertEqual(self.commit('apply')['phase'],'applied')
        self.assertIn(b'from prices.base import subtotal',self.paths[1].read_bytes())
        self.assertIn(b'local-only',self.paths[0].read_bytes())
        self.p.close()
        self.p=project96.Project(self.gate,find=lambda _:None)
        self.addCleanup(self.p.close)
        self.assertEqual(self.act('inspect98',confirm=True)['phase'],'recovery')
        self.assertEqual(self.commit('undo')['phase'],'restored')
        self.assertEqual([p.read_bytes() for p in self.paths],self.old)

    def test_export_confirmation(self):
        self.ready()
        v=self.act('exportPreview')['preview']
        target=Path(v['path'])
        self.assertFalse(target.exists())
        self.assertEqual(target.parent,self.work)
        r=self.act('export',confirm=True,ticket=v['ticket'])
        self.assertEqual(Path(r['exported']),target)
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),v['sha256'])
        self.assertIn(b'b/prices/base.py',target.read_bytes())
        self.assertNotIn(b'receipt.py',target.read_bytes())
        self.assertEqual([p.read_bytes() for p in self.paths],self.old)
        self.assertEqual(self.act('export',confirm=True,ticket=v['ticket'])['status'],'changed')

    def test_no_overwrite_export(self):
        self.ready()
        v=self.act('exportPreview')['preview']
        target=Path(v['path'])
        target.write_bytes(b'no overwrite')
        self.assertEqual(self.act('export',confirm=True,ticket=v['ticket'])['status'],'file')
        self.assertEqual(target.read_bytes(),b'no overwrite')

    def test_unselected_consumer_changed(self):
        self.ready()
        t=self.act('applyPreview')['preview']['ticket']
        (self.root/'receipt.py').write_bytes(b'# new consumer')
        self.assertEqual(self.act('apply',confirm=True,ticket=t)['status'],'changed')
        self.assertEqual([p.read_bytes() for p in self.paths],self.old)

    def test_git_snapshot(self):
        raw=self.file.read_bytes()
        git=self.home/'.git'
        git.mkdir()
        for version in (2,3):
            (git/'index').write_bytes(index_for({'report.py':raw},version))
            x=context99.Index(self.home)
            self.assertEqual(x.status['report.py'],'same')
            (git/'index').write_bytes(index_for({'report.py':b'changed'},version))
            with self.assertRaises(ValueError):
                x.current()
            self.assertEqual(context99.Index(self.home).status['report.py'],'different')

    def test_git_conflict(self):
        git=self.home/'.git'
        git.mkdir()
        (git/'index').write_bytes(index_for({'report.py':self.file.read_bytes()},flags=0x1000))
        (self.home/'b.py').write_text('def b(x): return x')
        self.scan(self.home)
        self.assertEqual(self.act('plan99',ids=[0,1])['status'],'gitConflict')

    def test_unsupported_index(self):
        git=self.home/'.git'
        git.mkdir()
        for raw in (b'bad',index_for({'a':b'x'},4),index_for({})[:-1]):
            (git/'index').write_bytes(raw)
            self.assertEqual(context99.Index(self.home).git,'unknown')
        (git/'index.lock').touch()
        self.assertEqual(context99.Index(self.home).git,'busy')

    def test_stop_blocks_selection(self):
        self.act('example99',confirm=True)
        self.gate.handle(dict(action='permissions92',serial=33,cmd='stop'))
        self.assertEqual(self.act('plan99',ids=[0,1])['status'],'stopped')
