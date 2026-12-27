"""Synthetic independent declarations and unresolved wording in a fresh request."""
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import agreement
import agreement_parts
import assist
import binding61
import project56
from center_core import Controller, details
from conversations47 import Archive


PARTS = ('原件：「南岸.md」和「仓库.txt」', '核对项：「车牌」', '目标文件：「通行单.txt」',
         '新建条件：两份原值完全相同', '正文：只写一次原值', '不一致时：不要新建')
GOAL = '\n'.join(PARTS)
SPEC = dict(sources=['南岸.md','仓库.txt'],fields=['车牌'],target='通行单.txt',separator='|',agreement=True)
MSG = dict(action='ask', mode='smart', thread47='', request61=9, preview=False)


class Roles(TestCase):
    def test_draft_must_not_drop_an_extra_action(self):
        text=('来源是「南岸.md」和「仓库.txt」。字段是「车牌」。再建个文件。'
              '原值一致才新建「通行单.txt」。正文只写原值。')
        self.assertTrue(agreement_parts.frame(text).unresolved)
        self.assertIsNone(assist.candidate(text))
        self.assertIsNone(project56.agreement(text))

    def test_independent_declarations_keep_exact_spans(self):
        for order in permutations(PARTS[:4]):
            text='\n'.join((*order,*PARTS[4:]))
            with self.subTest(order=order):
                info=agreement_parts.frame(text)
                self.assertFalse(info.unresolved)
                self.assertEqual([text[i:j] for _,i,j in info.spans],[*order,*PARTS[4:]])
                self.assertEqual(agreement.parse(text),SPEC)

    def test_gate_and_consequence_must_stay_together(self):
        for sep in ('，\n','\n','，'):
            text=GOAL.replace(PARTS[3],'只有两份原值完全相同'+sep+'才创建这个文件')
            self.assertEqual(agreement.parse(text),SPEC)
            self.assertIsNone(project56.agreement(text.replace(sep+'才创建',sep+'等签字，才创建')))

    def test_conflicting_roles_or_extra_requirements_never_bind(self):
        for change in ('正文：写原值两遍','收到同意再读取','核对项：「车型」','字段名：「车牌号」',
                       '目标文件：「副本.md」','另建「备查.txt」','审批后再打开原件','比对之前先去掉空格',
                       '也要看上一份','这次禁止执行','差不多也行','「车牌」换成「车型」'):
            with self.subTest(change=change):
                self.assertIsNone(project56.agreement(GOAL+'\n'+change))
        for old,new in (('两份','三份'),('仓库.txt','南岸.MD'),('通行单.txt','仓库.txt'),
                        ('不要新建','只写第一份'),('新建条件','条件'),('完全相同','大致相同'),
                        ('一次原值','一次原值一遍'),('原值完全','原值去空格后完全')):
            self.assertIsNone(project56.agreement(GOAL.replace(old,new)),new)

    def test_only_unknown_fragment_is_highlighted_without_file_access(self):
        note='🟡 下午换岗时用'
        text=GOAL.replace(PARTS[2],note+'\n'+PARTS[2])
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                patch.object(Path,'open',side_effect=AssertionError('read')):
            with self.assertRaises(binding61.EditAgreement) as cm:
                binding61.initial(text,clarify=True)
        self.assertIn('已找到原件',str(cm.exception))
        event=binding61.picker_event(cm.exception,dict(MSG,text=text))
        start,end=event['clarifySpan']
        self.assertEqual(text.encode('utf-16-le')[start*2:end*2].decode('utf-16-le'),note)
        self.assertNotIn('南岸',str(event))
        self.assertNotIn('clarifySpan',binding61.picker_event(cm.exception,dict(MSG,text=GOAL)))
        self.assertIsNone(project56.agreement(text))

    def check_delivery(self,value):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=base/'Docs'
        docs.mkdir()
        originals={}
        for name,data in zip(SPEC['sources'],('009a',value)):
            path=docs/name
            originals[path]=('旧车牌：009a\n车牌：'+data+'\n').encode()
            path.write_bytes(originals[path])
        controller=Controller(docs,base/'State',test=True)
        self.addCleanup(controller.close)
        archive=Archive(docs,base/'State')
        self.addCleanup(archive.close)
        jobs=[]
        with patch('qwen.api',side_effect=AssertionError('unexpected model')):
            archive.ask(controller,dict(MSG,text=GOAL),jobs.append,None,lambda _:None)
            job,=jobs
            before=details(controller.w,job)
            self.assertEqual(before['goal'],GOAL)
            self.assertEqual(before['review'],'pending')
            self.assertEqual({p:p.read_bytes() for p in docs.iterdir()},originals)
            controller.perform(dict(action='approve',id=job,ticket=before['ticket']),lambda _:None)
        after=details(controller.w,job)
        if value=='009a':
            self.assertTrue(after['agreement18']['verified'])
            self.assertEqual(len(after['sources']),2)
            originals[docs/SPEC['target']]=b'009a'
        else:
            self.assertIn('不一致',after['error'])
        self.assertEqual({p:p.read_bytes() for p in docs.iterdir()},originals)

    def test_approved_delivery_and_receipt(self):
        self.check_delivery('009a')

    def test_difference_in_case_stops_the_copy(self):
        self.check_delivery('009A')
