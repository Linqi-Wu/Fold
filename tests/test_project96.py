"""Disposable fixtures for the Codex code changes workflow. No provider invocation."""
from pathlib import Path
import codecs
import os
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from threading import Event
import json
from agents91 import AgentCenter
from permissions92 import Gate
import checks96
import project96 as p

GOOD='def subtotal(price, count):\n    return price * count'


class ProjectTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name).resolve()
        self.work=self.home/'workspace'
        self.work.mkdir()
        self.center=AgentCenter(self.home,None)
        self.gate=Gate(self.center,self.work)
        self.register(0)
        self.now=0
        self.calls=[]
        def call(who,client,body,stop):
            self.assertEqual(who,'codex')
            self.calls.append(body)
            return GOOD
        def runner(a,b,tests,cancel):
            return [checks96.run(a,tests),checks96.run(b,tests)]
        self.p=p.Project(self.gate,find=lambda k:(k,),call=call,runner=runner,clock=lambda:self.now)
        self.addCleanup(self.p.close)
        self.file=self.home/'report.py'
        self.file.write_bytes(p.SAMPLE.encode())

    def register(self,rev):
        r=self.center.handle(dict(action='agents91',serial=1,cmd='add',id='codex',method='cli',revision=rev),available=True)
        self.assertEqual(r['status'],'ok')

    def pick(self,path=None,native=True):
        return self.p.handle(dict(action='nativePick96',serial=2,file=str(path or self.file)),native=native)

    def act(self,cmd,**kw):
        if 'run' in p.FIELDS[cmd]:
            kw.setdefault('run',self.p.run)
        return self.p.handle(dict(action='project96',cmd=cmd,serial=3,**kw))

    def until(self,phase):
        self.p.worker.join(10)
        result=self.act('view')
        self.assertEqual(result['phase'],phase,result['problem'])
        return result

    def prepare(self):
        self.assertEqual(self.pick()['status'],'ok')
        return self.act('prepare',text='Fix product',cases=p.EXAMPLES)['preview']

    def propose(self):
        v=self.prepare()
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'ok')
        return self.until('proposed')

    def _ready(self):
        self.propose()
        self.act('test',confirm=True)
        return self.until('tested')

    def commit(self,cmd):
        ticket=self.act(cmd+'Preview')['preview']['ticket']
        return self.act(cmd,ticket=ticket,confirm=True)

    def test_native_boundary(self):
        self.assertEqual(self.pick(native=False)['status'],'invalid')
        self.assertEqual(self.act('example',confirm=1)['status'],'invalid')
        self.assertFalse(list(self.work.iterdir()))

    def test_example_unique(self):
        d=self.act('example',confirm=True)
        self.assertEqual(Path(d['path']).read_bytes(),p.SAMPLE.encode())
        self.act('close',confirm=True)
        self.assertNotEqual(self.act('example',confirm=True)['path'],d['path'])
        self.assertFalse(self.calls)

    def test_no_original_file_sent(self):
        v=self.prepare()
        self.assertFalse(self.calls)
        for item in ['report.py','Local example','label','subtotal(7',str(self.home)]:
            self.assertNotIn(item,v['prompt'])
        self.assertEqual(set(json.loads(v['prompt'].split('\n',1)[1])),{'request','function'})
        self.act('send',ticket=v['ticket'],confirm=True)
        proposed=self.until('proposed')
        self.assertEqual(self.calls,[v['prompt']])
        self.assertNotIn('label',str(proposed['diff']))
        self.assertEqual(self.file.read_bytes(),p.SAMPLE.encode())

    def test_reject_out_of_scope(self):
        for name in ('entry.txt','.key.py','wrong.py'):
            f=self.home/name
            f.write_bytes(b'\xff')
            self.assertNotEqual(self.pick(f)['status'],'ok')

    def test_link_not_followed(self):
        link=self.home/'alias.py'
        os.link(self.file,link)
        self.assertNotEqual(self.pick(link)['status'],'ok')

    def test_full_readback_restore(self):
        original=codecs.BOM_UTF8+('# 示例\n'+p.SAMPLE).replace('\n','\r\n').encode()
        self.file.write_bytes(original)
        d=self._ready()
        self.assertTrue(d['passed'])
        self.assertFalse(any(x['passed'] for x in d['rows'][0]))
        self.assertEqual(self.file.read_bytes(),original)
        self.assertEqual(self.commit('apply')['phase'],'applied')
        self.assertEqual(self.file.read_bytes(),original.replace(b' + ',b' * '))
        self.assertEqual(self.commit('undo')['phase'],'restored')
        self.assertEqual(self.file.read_bytes(),original)
        self.assertFalse(list(self.home.glob('.fold-*')))

    def test_insufficient_approval(self):
        v=self.prepare()
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=1)['status'],'invalid')
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertFalse(self.calls)

    def test_expiry(self):
        v=self.prepare()
        self.now=91
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertFalse(self.calls)

    def test_edit_before_send(self):
        v=self.prepare()
        self.file.write_text('updated')
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertFalse(self.calls)

    def test_external_changes_not_overwritten(self):
        self._ready()
        v=self.act('applyPreview')['preview']
        self.file.write_text('keep')
        self.assertEqual(self.act('apply',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertEqual(self.file.read_text(),'keep')

    def test_external_changes_not_undone(self):
        self._ready()
        self.commit('apply')
        v=self.act('undoPreview')['preview']
        self.file.write_text('new user edits')
        self.assertEqual(self.act('undo',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertEqual(self.file.read_text(),'new user edits')

    def test_approval_binding(self):
        self._ready()
        v=self.act('applyPreview')['preview']
        self.assertEqual(self.act('apply',ticket=v['ticket'],confirm=True,content='other')['status'],'invalid')
        self.assertEqual(self.act('apply',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertEqual(self.file.read_bytes(),p.SAMPLE.encode())

    def test_stop_invalidates_application(self):
        self._ready()
        v=self.act('applyPreview')['preview']
        self.gate.handle(dict(action='permissions92',serial=2,cmd='stop'))
        self.assertEqual(self.act('apply',ticket=v['ticket'],confirm=True)['status'],'stopped')
        self.assertEqual(self.file.read_bytes(),p.SAMPLE.encode())

    def test_changed_registration_rejected(self):
        v=self.prepare()
        self.center.handle(dict(action='agents91',serial=1,cmd='remove',id='codex',confirm=True,revision=1),available=True)
        self.register(2)
        self.assertEqual(self.act('send',ticket=v['ticket'],confirm=True)['status'],'changed')
        self.assertFalse(self.calls)

    def test_reject_failed_tests(self):
        self.p.call=lambda *args:GOOD.replace(' * ',' - ')
        d=self._ready()
        self.assertFalse(d['passed'])
        self.assertEqual(self.act('applyPreview')['status'],'tests')
        self.assertEqual(self.file.read_bytes(),p.SAMPLE.encode())

    def test_no_untested_apply(self):
        self.propose()
        self.assertEqual(self.act('applyPreview')['status'],'tests')
        self.assertEqual(self.act('test',confirm=False)['status'],'invalid')

    def test_cancel_discards_delayed_approval(self):
        ready=Event()
        self.addCleanup(ready.set)
        def wait(*a):
            ready.wait(3)
            return GOOD
        self.p.call=wait
        v=self.prepare()
        self.act('send',ticket=v['ticket'],confirm=True)
        self.assertEqual(self.act('close',confirm=True)['status'],'busy')
        self.act('cancel')
        ready.set()
        self.assertEqual(self.until('selected')['problem'],'cancelled')
        self.assertFalse(self.p.updated)

    def test_sensitive_input_rejected(self):
        self.file.write_text("def subtotal(price, count):\n    return 'password'\n")
        self.pick()
        self.assertEqual(self.act('prepare',text='Fix it',cases=p.EXAMPLES)['status'],'unsafe')

    def test_no_mutation_on_io_error(self):
        self._ready()
        with patch.object(p.os,'replace',side_effect=PermissionError):
            self.assertEqual(self.commit('apply')['status'],'file')
        self.assertEqual(self.file.read_bytes(),p.SAMPLE.encode())
        self.assertFalse(list(self.home.glob('.fold-*')))

    def test_reject_signature_or_additional_code(self):
        for code in [GOOD.replace('count','amount'),GOOD+'\nprint(1)',GOOD+'\nimport os',GOOD+'\n# unrelated',
                     GOOD.replace('subtotal','total'),'@decorator\n'+GOOD]:
            with self.assertRaises(ValueError):p.replace_function(p.SAMPLE.encode(),'subtotal',code)

    def test_no_file_or_tool_calls(self):
        for expr in ['open("local")','price.value','eval("1")','globals()','price.__class__','(lambda: 1)()']:
            with self.assertRaises(ValueError):checks96.function('def f(price):\n    return '+expr,'f')

    def test_examples_are_not_programs(self):
        for v in ['','f(1) == g(2)','f(g(3)) == 1','f(1) == 1\ng(1) == 2','f() == 1; g()', 'f(1) == 1\n'*13]:
            with self.assertRaises((SyntaxError,ValueError)):checks96.examples(v)

    def test_result_type_and_failures(self):
        self.assertFalse(checks96.run('def f(): return True','f() == 1')[0]['passed'])
        self.assertFalse(checks96.run('def f(): return [True]','f() == [1]')[0]['passed'])
        self.assertEqual(checks96.run('def f(x): return 1/x','f(0) == 0')[0]['actual'],'ZeroDivisionError')

    def test_ambiguous_function_rejected(self):
        for data in [p.SAMPLE*2,'@staticmethod\n'+p.SAMPLE]:
            with self.assertRaises(ValueError):p.selected(data.encode(),'subtotal')

    def test_real_limited_worker(self):
        old=p.SAMPLE.split('\n\n')[0]
        rows=p.run_examples(old,GOOD,p.EXAMPLES,lambda:False)
        self.assertEqual([sum(i['passed'] for i in side) for side in rows],[0,3])
