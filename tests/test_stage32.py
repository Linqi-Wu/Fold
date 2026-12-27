"""First-run checks use temporary files and synthetic inference only."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from openpyxl import load_workbook
from first_run32 import FirstRun, GuideError, diagnose, recommendations, report, sample


class FirstRunTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)
        self.guide=FirstRun(self.path)
        self.hw=dict(total=64,free=40,gpu=None)

    def test_diagnostics(self):
        d=diagnose(self.path,self.hw,self.path)
        self.assertTrue(d['workspace'])
        self.assertFalse(d['engine'])
        self.assertEqual(list(self.path.iterdir()),[])

    def test_preview_bridge(self):
        import io
        from contextlib import redirect_stdout
        buf=io.StringIO()
        with redirect_stdout(buf):
            import center
        with patch.object(center,'pipe',buf):
            center.send('guide32',event='preview',**self.guide.preview('demo','zh'))
        msg=json.loads(buf.getvalue())
        self.assertEqual((msg['type'],msg['kind'],msg['event']),('guide32','demo','preview'))
        self.assertEqual(msg['rows'][-1],['合计',74])

    def test_not_a_folder(self):
        target=self.path/'unexpected'
        target.write_text('hold')
        self.assertFalse(diagnose(target,self.hw,self.path)['workspace'])
        with self.assertRaises(GuideError):FirstRun(target).preview('demo','en')
        self.assertEqual(target.read_text(),'hold')

    def test_disk(self):
        self.assertEqual([p['status'] for p in recommendations(self.hw,2)],['disk','disk'])

    def test_low_ram(self):
        self.assertEqual([p['status'] for p in recommendations(dict(self.hw,free=5),20)],['ram','ram'])

    def test_tier(self):
        self.assertEqual([p['status'] for p in recommendations(dict(total=16,free=14),20)],['ram','ok'])
        self.assertEqual(recommendations(self.hw,20)[0]['status'],'ok')

    def test_no_preview_writes(self):
        self.guide.preview('demo','zh')
        self.assertFalse(list(self.path.iterdir()))

    def test_six_rows(self):
        data,rows=sample('zh')
        self.assertEqual(len(data),6)
        self.assertEqual([r[-1] for r in rows[1:]],[27,14,33,74])
        self.assertEqual(sample('en')[1][-1],['Total',74])

    def test_local_sheet(self):
        for lang in ('en','zh'):
            p=self.guide.preview('demo',lang)
            created=self.guide.confirm(p['ticket'])
            self.assertTrue(created['verified'])
            wb=load_workbook(self.path/p['name'],read_only=True)
            try:self.assertEqual(list(wb.active.values),[tuple(r) for r in p['rows']])
            finally:wb.close()

    def test_replay(self):
        ticket=self.guide.preview('demo','en')['ticket']
        self.guide.confirm(ticket)
        with self.assertRaisesRegex(GuideError,'expired'):self.guide.confirm(ticket)

    def test_wrong_ticket(self):
        self.guide.preview('demo','en')
        with self.assertRaisesRegex(GuideError,'expired'):self.guide.confirm('../demo')
        self.assertFalse(list(self.path.iterdir()))

    def test_old_ticket(self):
        t=self.guide.preview('demo','en')['ticket']
        self.guide.preview('demo','zh')
        with self.assertRaisesRegex(GuideError,'expired'):self.guide.confirm(t)

    def test_expiry(self):
        with patch('first_run32.time.monotonic',return_value=10):t=self.guide.preview('demo','en')['ticket']
        with patch('first_run32.time.monotonic',return_value=311):
            with self.assertRaisesRegex(GuideError,'expired'):self.guide.confirm(t)
        self.assertFalse(list(self.path.iterdir()))

    def test_collision(self):
        p=self.guide.preview('demo','zh')
        existing=self.path/p['name']
        existing.write_bytes(b'untouched')
        with self.assertRaisesRegex(GuideError,'exists'):self.guide.confirm(p['ticket'])
        self.assertEqual(existing.read_bytes(),b'untouched')

    def test_verify(self):
        t=self.guide.preview('demo','en')['ticket']
        with patch('first_run32.inspect_document',return_value={'sheets':[{'rows':[]}]}):
            with self.assertRaisesRegex(GuideError,'verification'):self.guide.confirm(t)

    def test_allowlist(self):
        for kind,lang in [('demo','xx'),('../demo','zh'),('feedback','en')]:
            with self.assertRaises(GuideError):self.guide.preview(kind,lang)

    def test_feedback(self):
        fake='PRIVATE_CONTENT_32'
        d={'workspace':True,'engine':False,'disk':10,'something':fake}
        scan={'hardware':dict(self.hw,gpu={'name':fake}),'items':[{'name':fake}], 'roots':[fake]}
        summary=report(d,scan,fake,False,{'name':fake})
        self.assertNotIn(fake,json.dumps(summary))
        p=self.guide.preview('feedback','en',summary)
        self.assertFalse(list(self.path.iterdir()))
        self.guide.confirm(p['ticket'])
        self.assertEqual(json.loads((self.path/p['name']).read_text()),summary)

    def test_probe(self):
        seen=[]
        def call(path,payload,timeout):
            seen.append(payload['model'])
            if 'tools' in payload:
                body=dict(tool_calls=[dict(id='example',function=dict(name='fold_probe',arguments='{}'))])
            else:
                self.assertTrue(payload['messages'][0]['content'][0]['image_url']['url'].startswith('data:image/png'))
                body={'content':'[725,333]'}
            return {'choices':[{'message':body}]}
        ok=self.guide.probe(SimpleNamespace(api=call,MODEL='tool'),SimpleNamespace(request=call,model='eye'))
        self.assertEqual(ok,dict(planner=True,vision=True))
        self.assertEqual(seen,['tool','eye'])

    def test_probe_error(self):
        def call(*a,**kw):raise RuntimeError('private')
        bad=self.guide.probe(SimpleNamespace(api=call,MODEL='a'),SimpleNamespace(request=call,model='b'))
        self.assertEqual(bad,dict(planner=False,vision=False))
        self.assertNotIn('private',str(bad))
