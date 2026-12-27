"""Run the full controller on synthetic local text without model or desktop access."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import qwen
import reason41
from center_core import Controller, details, row_state
from planning import dumps
from scope41 import check_plan


class ProjectDelivery(TestCase):
    goal='根据「Z.txt」、「A.md」，新建「结果.txt」。按提及的顺序，每份文件一行，格式为「编号｜名称」，只写原值，不加标题。'

    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'docs'
        self.root.mkdir()
        self.c=Controller(self.root,self.root.parent/'state',test=True)
        self.addCleanup(self.c.close)
        self.w=self.c.w
        profile=patch.object(qwen,'profile',dict(mode='gguf',context=65536))
        profile.start()
        self.addCleanup(profile.stop)
        fake=patch.object(qwen,'api',side_effect=AssertionError('Unexpected model request'))
        self.model=fake.start()
        self.addCleanup(fake.stop)
        self.addCleanup(self.model.assert_not_called)
        (self.root/'Z.txt').write_bytes('名称：大米\r\n\r\n编号：003\r\n'.encode('utf-8-sig'))
        (self.root/'A.md').write_bytes('- 编号: 006\n- 名称: 玉米\n'.encode())
        (self.root/'unused.txt').write_bytes(b'not selected')
        self.target=self.root/'结果.txt'

    def run_action(self,action,**options):
        return self.c.perform(dict(action=action,id=self.n,**options),lambda _:None)

    def submit(self,goal=None):
        ids=[]
        self.c.perform(dict(action='ask',mode='smart',text=goal or self.goal,preview=True),ids.append)
        self.n,=ids
        self.assertEqual(set(self.w.job(self.n)['sources']),{'A.md','Z.txt'})
        self.assertFalse(self.target.exists())
        return row_state(self.w,self.n)['ticket']

    def approve(self):
        ticket=self.submit()
        self.run_action('approve',ticket=ticket)
        return self.w.job(self.n)

    def test_physical_lines_and_original_values(self):
        j=self.approve()
        self.assertEqual(j['status'],'done',j['error'])
        self.assertEqual(self.target.read_bytes(),'003｜大米\n006｜玉米'.encode())
        r=self.w.milestones(self.n)[3]['result']
        self.assertEqual(r['proof56'],[{'source':'Z.txt','lines':[3,1]},{'source':'A.md','lines':[1,2]}])
        self.assertNotIn('大米',dumps(r['proof56']))

    def test_direct_answer(self):
        self.submit(self.goal.replace('新建「结果.txt」','直接回复'))
        self.run_action('resume')
        self.assertEqual(details(self.w,self.n)['answer'],'003｜大米\n006｜玉米')
        self.assertFalse(self.target.exists())

    def test_english(self):
        text=('Using "Z.txt" and "A.md", create "结果.txt". In the order listed, '
              'one row per file, format "名称|编号", no header.')
        ticket=self.submit(text)
        self.run_action('approve',ticket=ticket)
        self.assertEqual(self.target.read_text('utf8'),'大米|003\n玉米|006')

    def test_pause_without_unsourced_fill(self):
        (self.root/'Z.txt').write_bytes('编号：003'.encode())
        j=self.approve()
        self.assertEqual(j['status'],'paused')
        self.assertIn('名称',j['error'])
        self.assertFalse(details(self.w,self.n).get('clarify'))
        self.assertFalse(self.target.exists())

    def test_english_line_choice(self):
        with (self.root/'Z.txt').open('a',encoding='utf8') as f:f.write('编号：099\n')
        ticket=self.submit('Using "Z.txt" and "A.md", create "结果.txt". In the order listed, '
                           'one row per file, format "名称|编号", no header.')
        self.run_action('approve',ticket=ticket)
        d=details(self.w,self.n)
        self.assertIn('File 1 column 2 line 3',d['answer'])
        self.run_action('clarify',ticket=d['clarify'],text='File 1 column 2 line 4')
        self.run_action('approve',ticket=row_state(self.w,self.n)['ticket'])
        self.assertEqual(self.target.read_text('utf8'),'大米|099\n玉米|006')

    def test_reapprove_ambiguous_line(self):
        with (self.root/'A.md').open('a',encoding='utf8') as f:f.write('编号：007\n')
        j=self.approve()
        self.assertEqual(j['status'],'paused')
        token=details(self.w,self.n)['clarify']
        with self.assertRaises(ValueError):
            self.run_action('clarify',ticket=token,text='第2份第1列取第2行')
        self.assertEqual(details(self.w,self.n)['clarify'],token)
        self.run_action('clarify',ticket=token,text='第2份第1列取第3行')
        state=row_state(self.w,self.n)
        self.assertEqual(state['review'],'pending')
        self.assertFalse(self.target.exists())
        self.run_action('approve',ticket=state['ticket'])
        self.assertEqual(self.target.read_bytes(),'003｜大米\n007｜玉米'.encode())

    def test_order_is_bound(self):
        self.submit()
        job=self.w.job(self.n)
        job['steps'][2]['project56']['sources'].reverse()
        with self.assertRaises(ValueError):check_plan(job)

    def test_receipt_replay(self):
        job=self.approve()
        marks=self.w.milestones(self.n)
        for key,bad in [('proof56',[]),('proof56',[{'lines':[3,True],'source':'Z.txt'},
                                                    {'lines':[1,2],'source':'A.md'}]),('kind','reviewed')]:
            changed=deepcopy(marks)
            changed[3]['result'][key]=bad
            with self.assertRaises(ValueError):reason41.verify_delivery(self.w,job,changed)

    def test_reject_cached_source_change(self):
        job=self.approve()
        marks=self.w.milestones(self.n)
        marks[1]['result']['text']='名称：大米\n编号：003'
        with self.assertRaises(ValueError):self.w.check(job,marks)

    def test_unknown_modifier_never_silently_ignored(self):
        with self.assertRaises(ValueError):self.submit(self.goal+'只取前三个。')
        self.assertFalse(self.target.exists())
