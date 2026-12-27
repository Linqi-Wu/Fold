"""Offline synthetic requests. A question supplies operands, never a write gate."""
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
import binding61
import project56
import qwen
import request61
from center_core import Controller, details
from conversations47 import Archive


FILES='「青码头.txt」和“白帆.md”'
FIELD='「船舱号」'
SOURCES='来源是'+FILES
QUESTION=f'能帮我核对一下{FIELD}吗？'
ACTION='新建「登船.txt」'
GATE='只有两份原值完全一致才'+ACTION
BODY='正文只原样抄这个值一遍'
GOAL=QUESTION+'。'.join((SOURCES,GATE,BODY))
SPEC=dict(sources=['青码头.txt','白帆.md'],fields=['船舱号'],target='登船.txt',separator='|',agreement=True)
MSG=dict(action='ask',mode='smart',request61=7,thread47='',preview=False)


class QuestionRoles(TestCase):
    def accepted(self,goal):
        self.assertEqual(project56.agreement(goal),SPEC,goal)
        self.assertEqual(request61.classify(goal),'auto',goal)

    def test_independent_clauses(self):
        for order in permutations((SOURCES,QUESTION,GATE,BODY)):
            self.accepted('\n'.join(order))
        for subject in (f'能帮我看一下{FILES}吗？只核对{FIELD}',
                        f'能帮我把{FILES}里的{FIELD}对一下吗？',
                        f'能帮我把{FIELD}在{FILES}里的原值比一比吗？',
                        f'看看{FIELD}在{FILES}里是否一样？',
                        f'{FIELD}在这两份文件里是不是完全一样？{SOURCES}',
                        f'{SOURCES}。看看{FIELD}这一栏的原值都相同吗？'):
            for body in (BODY,f'正文把{FIELD}的值原样写一次',f'正文只原样写一次{FIELD}的原值',
                         '正文里原值照原样只写一次'):
                self.accepted(f'{subject}。{GATE}并{body}。')
                ungated=f'{subject}。{ACTION}。{body}。'
                self.assertIsNone(project56.agreement(ungated),ungated)
                self.assertTrue(project56.conditional_copy(ungated),ungated)

    def test_every_named_operand_must_agree(self):
        question=f'{FIELD}在这两份文件里是不是完全一样？'
        goal=GOAL.replace(QUESTION,question)
        for old,new in ((question,question.replace('两份','三份')), ('白帆.md','青码头.TXT'),
                        ('登船.txt','白帆.MD'),('白帆.md','../白帆.md'),
                        (FIELD,FIELD+'和「座号」'),(FIELD,'这两项'),
                        ('这个值','「座号」的值'),('一遍','两遍'),('抄','抄一次'),
                        ('完全一致','大致一致'),('完全一致','去掉前导零后一致'),
                        ('完全一致','是否完全一致'),('完全一致','不一致'),
                        ('完全一致','完全一致且主任签字'),(ACTION,'覆盖「登船.txt」')):
            text=goal.replace(old,new)
            self.assertIsNone(project56.agreement(text),text)
            self.assertTrue(project56.conditional_copy(text),text)

    def test_unconsumed_scope_never_disappears(self):
        for extra in ('明天再操作','等我允许再读','先问我','不得读取「白帆.md」','只读其中一份',
                      '改成小写','不一致就用第一份','交给同事','也写日期','仅作示例','读取完先不要写'):
            for text in (QUESTION+extra+'。'+GOAL[len(QUESTION):],GOAL+'。'+extra,GOAL+extra):
                self.assertIsNone(project56.agreement(text),text)
                self.assertEqual(binding61.smart_plan(text,MSG),text)


class OfflineApproval(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root=base/'Workspace'
        self.root.mkdir()
        self.target=self.root/SPEC['target']
        for name in SPEC['sources']:
            (self.root/name).write_bytes('旧船舱号：355\n船舱号：00A-6\n'.encode())
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        model=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('offline')))
        self.addCleanup(model.assert_not_called)
        self.controller=Controller(self.root,base/'State',test=True)
        self.addCleanup(self.controller.close)
        self.archive=Archive(self.root,base/'State')
        self.addCleanup(self.archive.close)

    def submit(self,action='approve'):
        ids=[]
        self.archive.ask(self.controller,dict(MSG,text=GOAL),ids.append,None,lambda _:None)
        job,=ids
        w=self.controller.w
        before=details(w,job)
        self.assertEqual(before['review'],'pending')
        self.assertEqual(before['agreement18'],dict(count=2,field='船舱号',defaultBody=False,verified=False))
        self.assertEqual(before['ticket'],approvals.ticket(w.job(job)))
        self.assertFalse(w.milestones(job))
        self.assertFalse(self.target.exists())
        self.controller.perform(dict(action=action,id=job,ticket=before['ticket']),lambda _:None)
        return details(w,job)

    def test_exact_bytes_and_source_lines(self):
        originals={p:p.read_bytes() for p in self.root.iterdir()}
        after=self.submit()
        self.assertTrue(after['agreement18']['verified'])
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()},{**originals,self.target:b'00A-6'})
        self.assertCountEqual([s['path'] for s in after['sources']],SPEC['sources'])
        for source in after['sources']:
            self.assertEqual(source['project56']['fields'],[dict(name='船舱号',line=2)])

    def test_conflict_stops_after_approval(self):
        (self.root/'白帆.md').write_bytes('船舱号：0A-6\n'.encode())
        result=self.submit()
        self.assertIn('不一致',result['error'])
        self.assertFalse(result['agreement18']['verified'])
        self.assertFalse(self.target.exists())

    def test_rejection_creates_nothing(self):
        self.submit('reject')
        self.assertFalse(self.target.exists())
