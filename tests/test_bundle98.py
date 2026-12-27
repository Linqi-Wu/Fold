"""Only disposable Python files. Real restricted worker and Windows user encryption."""
from pathlib import Path
import json
from unittest import TestCase
from unittest.mock import patch
import test_project96 as prior
import project96
import bundle98
import checks96


class BundleTests(TestCase):
    setUp=prior.ProjectTests.setUp
    register=prior.ProjectTests.register
    act=prior.ProjectTests.act
    commit=prior.ProjectTests.commit
    until=prior.ProjectTests.until

    def select(self):
        d=self.act('example98',confirm=True)
        self.assertEqual(d['status'],'ok')
        self.paths=[Path(a['path']) for a in d['batch']['files']]
        self.orig=[p.read_bytes() for p in self.paths]
        self.proposed=json.dumps(dict(subtotal=prior.GOOD,payable='def payable(amount, coupon):\n    return max(0, amount - coupon)'))
        self.p.call=lambda *a:self.proposed
        return dict(sets=[a['cases'] for a in d['batch']['files']],text=d['text'],joint=d['batch']['joint'])

    def ready(self,bad=False):
        query=self.select()
        if bad:
            query['joint']=query['joint'].replace('16','17')
        v=self.act('prepare98',**query)['preview']
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'ok')
        self.until('proposed')
        self.assertEqual(self.act('test',confirm=True)['status'],'ok')
        return self.until('tested')

    def restart(self):
        self.p.close()
        self.p=project96.Project(self.gate,find=lambda _:None)
        self.addCleanup(self.p.close)
        self.assertTrue(self.act('view')['pending98'])
        return self.act('inspect98',confirm=True)

    def test_native_only(self):
        msg=dict(action='nativePick98',serial=1,files=[str(self.file)])
        self.assertEqual(self.p.handle(msg)['status'],'invalid')
        for items in [[self.file],[self.file,self.file],[self.file,self.work/'other.py'],[self.file]*5]:
            msg['files']=list(map(str,items))
            self.assertEqual(self.p.handle(msg,native=True)['status'],'selection')
        msg['files']=[]
        self.assertFalse(self.p.handle(msg,native=True)['run'])

    def test_four_way(self):
        files=[]
        for name in 'abcd':
            path=self.home/(name+'.py')
            path.write_text(f'def {name}(x): return x')
            files.append(str(path))
        r=self.p.handle(dict(action='nativePick98',serial=1,files=files),native=True)
        self.assertEqual(len(r['batch']['files']),4)
        g=self.p.group
        g.prepare('Increase by one',[n+'(3) == 4' for n in 'abcd'],'a(b(c(d(2)))) == 6')
        g.proposal=g.parse(json.dumps({n:f'def {n}(x): return x + 1' for n in 'abcd'}))
        rows=g.test(lambda:False)
        self.assertEqual([sum(r['passed'] for cases in side for r in cases) for side in rows],[0,5])

    def test_preview_excludes_local_data(self):
        q=self.select()
        v=self.act('prepare98',**q)['preview']
        for private in ['local-only','price.py','coupon.py',str(self.home),'==','(7, 3)']:
            self.assertNotIn(private,v['prompt'])
        self.assertEqual(self.act('prepare',text=q['text'],cases=q['sets'][0])['status'],'invalid')
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'changed')

    def test_duplicate_or_missing_rejected(self):
        self.select()
        for answer in ['{}',self.proposed[:-1]+',"other":"a"}',self.proposed[:-1]+',"subtotal":"x"}',
                       self.proposed.replace('max(0, amount - coupon)','open(1)'),self.proposed.replace('price * count','price + count')]:
            with self.assertRaises(ValueError):
                self.p.group.parse(answer)
        self.assertFalse(self.p.group.proposal)

    def test_no_expressions_or_unapproved_names(self):
        for text in ['a(1)==1','a(a(1))==2','a(b(1), c(1))==3','a(b(1))==b(2)','a(b(x)) == 3',
                     'a(b(1).x) == 3','a(b(k=1))==4','a(b(1))==1\n'*7,'a(b(a(b(a(1)))))==1']:
            with self.assertRaises(ValueError):
                checks96.joined_cases(text,['a','b'])

    def test_joint_required(self):
        result=self.ready(bad=True)
        self.assertFalse(result['passed'])
        self.assertTrue(all(x['passed'] for f in result['batch']['files'] for x in f['rows'][1]))
        self.assertEqual(self.act('applyPreview')['status'],'tests')

    def test_reopen_undo(self):
        self.assertTrue(self.ready()['passed'])
        self.assertEqual(self.commit('apply')['phase'],'applied')
        self.assertIn(b'local-only',self.paths[0].read_bytes())
        self.assertTrue(self.paths[1].read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertIn(b'\r\n',self.paths[1].read_bytes())
        self.assertNotIn(b'local-only',self.p.journal.path.read_bytes())
        self.assertEqual(self.restart()['phase'],'recovery')
        self.assertEqual(self.commit('undo')['phase'],'restored')
        self.assertEqual([p.read_bytes() for p in self.paths],self.orig)
        self.assertFalse(self.p.journal.pending())

    def test_partial_interruption(self):
        self.ready()
        self.commit('apply')
        self.paths[1].write_bytes(self.orig[1])
        r=self.restart()
        self.assertEqual([f['state'] for f in r['batch']['files']],['after','before'])
        self.assertEqual(self.commit('undo')['phase'],'restored')
        self.assertEqual([p.read_bytes() for p in self.paths],self.orig)

    def test_external_edit_preserved(self):
        self.ready()
        self.commit('apply')
        t=self.act('undoPreview')['preview']['ticket']
        self.paths[1].write_bytes(b'# changed')
        now=[p.read_bytes() for p in self.paths]
        self.assertEqual(self.act('undo',confirm=True,ticket=t)['status'],'changed')
        self.assertTrue(self.restart()['batch']['conflict'])
        self.assertEqual(self.act('undoPreview')['status'],'changed')
        self.assertFalse(self.commit('forget')['pending98'])
        self.assertEqual([p.read_bytes() for p in self.paths],now)

    def test_protected_record_rejected_if_damaged(self):
        self.ready()
        self.commit('apply')
        now=[p.read_bytes() for p in self.paths]
        self.p.journal.path.write_bytes(b'not a backup')
        self.assertEqual(self.restart()['status'],'storage')
        self.assertEqual(self.act('example98',confirm=True)['status'],'recovery')
        self.assertEqual([p.read_bytes() for p in self.paths],now)

    def test_failure_compensates_and_confirms_cleanup(self):
        self.ready()
        real=project96.os.replace
        def fail(src,dst):
            if dst==self.paths[1]:
                raise PermissionError
            real(src,dst)
        with patch.object(project96.os,'replace',side_effect=fail):
            self.assertEqual(self.commit('apply')['status'],'recovery')
        self.assertEqual([p.read_bytes() for p in self.paths],self.orig)
        self.assertFalse(self.restart()['batch']['modified'])
        self.assertFalse(self.commit('forget')['pending98'])

    def test_stop_midway(self):
        self.ready()
        real=project96.os.replace
        def stop(src,dst):
            real(src,dst)
            self.gate.halted.set()
        with patch.object(project96.os,'replace',side_effect=stop):
            self.assertEqual(self.commit('apply')['status'],'recovery')
        self.assertNotEqual(self.paths[0].read_bytes(),self.orig[0])
        self.assertEqual(self.paths[1].read_bytes(),self.orig[1])
        self.gate.halted.clear()
        self.restart()
        self.assertEqual(self.commit('undo')['phase'],'restored')

    def test_expiry_and_stale_apply(self):
        self.ready()
        t=self.act('applyPreview')['preview']['ticket']
        self.now+=91
        self.assertEqual(self.act('apply',confirm=True,ticket=t)['status'],'changed')
        t=self.act('applyPreview')['preview']['ticket']
        self.paths[1].write_bytes(b'# edited')
        self.assertEqual(self.act('apply',confirm=True,ticket=t)['status'],'changed')
        self.assertEqual(self.paths[0].read_bytes(),self.orig[0])
        self.assertFalse(self.p.journal.pending())
