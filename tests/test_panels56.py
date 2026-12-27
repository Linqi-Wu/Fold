"""Synthetic headless controller and history checks for per-field source links."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
from center_core import Controller, details, row_state
from conversations47 import Archive
from panels47 import sources
from project56 import compile_request


class ProjectSources(TestCase):
    request='读取「B.txt」、「A.md」，按文件顺序，每个文件一行，每行格式为「地点｜编号」，'
    expected=[
        dict(row=1,fields=[dict(name='地点',line=3),dict(name='编号',line=1)]),
        dict(row=2,fields=[dict(name='地点',line=2),dict(name='编号',line=3)])]

    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'Workspace'
        self.mem=Path(tmp.name)/'LocalData'
        for mocked in (patch.object(qwen,'profile',{'mode':'gguf','context':4096}),
                       patch.object(qwen,'api',side_effect=AssertionError('unexpected model call')),
                       patch('reason41.infer',side_effect=AssertionError('unexpected inference'))):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.ctrl=Controller(self.root,self.mem,test=True)
        self.addCleanup(self.ctrl.close)
        self.w=self.ctrl.w
        (self.root/'B.txt').write_text('编号：乙二\n\n地点：西区\n备注：不相关',encoding='utf-8-sig')
        (self.root/'A.md').write_text('\n地点：东区\n编号：甲一',encoding='utf8')

    def submit(self,write=True):
        goal=self.request+('新建「展位.txt」。' if write else '直接回答。')
        self.assertIsNotNone(compile_request(goal,['A.md','B.txt'],'展位.txt' if write else ''))
        ids=[]
        self.ctrl.perform(dict(action='ask',mode='smart',text=goal,preview=True),ids.append)
        n,=ids
        self.assertIn('project56',self.w.job(n)['steps'][2])
        if write:
            self.assertEqual(row_state(self.w,n)['review'],'pending')
            self.approve(n)
        else:
            self.ctrl.perform(dict(action='resume',id=n),lambda _:None)
        return n

    def approve(self,n):
        self.ctrl.perform(dict(action='approve',id=n,ticket=row_state(self.w,n)['ticket']),lambda _:None)

    def completed(self,write=True):
        n=self.submit(write)
        job=self.w.job(n)
        self.assertEqual(job['status'],'done',job['error'])
        return job,self.w.milestones(n)

    def no_proof(self,job,marks):
        entries=sources(job['steps'],marks,job,self.w)
        self.assertFalse(any(e.get('project56') or e.get('cited') for e in entries))

    def test_controller_with_reverse_order_and_blank_lines(self):
        job,_=self.completed()
        self.assertEqual((self.root/'展位.txt').read_text(encoding='utf8'),'西区｜乙二\n东区｜甲一')
        entries=details(self.w,job['id'])['sources']
        self.assertEqual([entry['path'] for entry in entries],['B.txt','A.md'])
        self.assertEqual([entry['project56'] for entry in entries],self.expected)
        self.assertEqual([entry['excerpt'] for entry in entries],['地点：西区\n编号：乙二','地点：东区\n编号：甲一'])
        self.assertTrue(all(entry['cited'] for entry in entries))

    def test_history_uses_accepted_snapshot_without_reopening(self):
        job,_=self.completed()
        a=Archive(self.root,self.mem)
        self.addCleanup(a.close)
        sid=a.append('',job['goal'],job=job['id'])
        (self.root/'B.txt').write_text('替换后的来源',encoding='utf8')
        (self.root/'A.md').unlink()
        with patch.object(Path,'read_text',side_effect=AssertionError('no disk reads')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('no disk reads')):
            entries=a.view(self.w,sid)['sources']
        self.assertEqual([entry['project56'] for entry in entries],self.expected)
        self.assertEqual([entry['job'] for entry in entries],[job['id']]*2)
        self.assertNotIn('替换后的来源',str(entries))

    def test_answer_requires_matching_final_content(self):
        job,marks=self.completed(False)
        self.assertEqual([entry['project56'] for entry in details(self.w,job['id'])['sources']],self.expected)
        marks[4]['result']['answer']='已改动'
        self.no_proof(job,marks)

    def test_conflict_only_after_choice_and_new_approval(self):
        (self.root/'B.txt').write_text('编号：乙二\n\n地点：西区\n地点：北区',encoding='utf8')
        n=self.submit()
        paused=details(self.w,n)
        self.assertEqual(paused['state'],'paused')
        self.assertFalse(any(s.get('project56') for s in paused['sources']))
        self.ctrl.perform(dict(action='clarify',id=n,ticket=paused['clarify'],
                               text='第1份第1列取第4行'),lambda _:None)
        self.assertFalse(any(s.get('project56') for s in details(self.w,n)['sources']))
        self.approve(n)
        finished=details(self.w,n)
        self.assertEqual(finished['state'],'done')
        self.assertEqual(finished['sources'][0]['project56']['fields'][0]['line'],4)
        self.assertNotIn('西区',finished['sources'][0]['excerpt'])

    def test_incomplete_or_old_history(self):
        job,marks=self.completed()
        for state in ('failed','planned','running','paused','cancelled'):
            self.no_proof(dict(job,status=state),marks)
        for i in marks:
            self.no_proof(job,{k:v for k,v in marks.items() if k!=i})
            changed=deepcopy(marks)
            changed[i]['state']='intent'
            self.no_proof(job,changed)
        self.assertFalse(any(e.get('project56') for e in sources(job['steps'],marks)))
        job['steps'][2].pop('project56')
        self.no_proof(job,marks)

    def test_wrong_order_field_or_line_number_suppresses_whole_projection(self):
        job,marks=self.completed()
        original=marks[3]['result']['proof56']
        for lines in ([1,3],[False,1],[3,3],[3],[0,1],[900,1],['3',1]):
            changed=deepcopy(marks)
            changed[3]['result']['proof56'][0]['lines']=lines
            self.no_proof(job,changed)
        for proof in (list(reversed(original)),original[:1],[],[{}],None):
            changed=deepcopy(marks)
            changed[3]['result']['proof56']=proof
            self.no_proof(job,changed)
        job['steps'][2]['project56']['fields'][0]='<em>伪造</em>'
        self.no_proof(job,marks)

    def test_tampered_records(self):
        job,marks=self.completed()
        for item, key in ((1,'hash'),(2,'hash'),(4,'hash')):
            changed=deepcopy(marks)
            changed[item][key]='0'*64
            self.no_proof(job,changed)
        for key in ('plan','digest','evidence44','proof55','proof56','content','kind'):
            changed=deepcopy(marks)
            del changed[3]['result'][key]
            self.no_proof(job,changed)
        for i in (1,2,4):
            changed=deepcopy(marks)
            changed[i]['result']['text']='地点：中区\n编号：甲一'
            self.no_proof(job,changed)

    def test_approval_must_still_match(self):
        job,marks=self.completed()
        with self.w.db:
            self.w.db.execute('update center_reviews set ticket=? where job=?',('wrong',job['id']))
        self.no_proof(job,marks)

    def test_read_only_binding_required_without_creation_ticket(self):
        job,marks=self.completed(False)
        for key in ('plan','digest','evidence44'):
            changed=deepcopy(marks)
            changed[3]['result'][key]='0'*64
            self.no_proof(job,changed)
        job['sources']['A.md']='0'*64
        self.no_proof(job,marks)
