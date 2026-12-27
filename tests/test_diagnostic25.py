"""A local clarification never supplies an operand or permission."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import project56
from center_core import Controller, details


FIELD = '字段：「苗木号」。'
TARGET = '目标文件：「展签.txt」。'
BODY = '正文只写一次原值。'
GOAL = '原件：「苔园.md」和「竹园.txt」。'+FIELD+TARGET+'新建条件：两份原值完全相同。'+BODY
SPEC = dict(sources=['苔园.md','竹园.txt'],fields=['苗木号'],target='展签.txt',separator='|',agreement=True)
MSG = dict(action='ask',mode='smart',thread47='',request61=25,preview=False)


class Diagnostics(TestCase):
    def diagnostic(self,text,**stage):
        self.assertIsNone(project56.agreement(text))
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                patch.object(Path,'open',side_effect=AssertionError('read')), \
                self.assertRaises(binding61.EditAgreement) as cm:
            binding61.initial(text,**stage)
        event=binding61.picker_event(cm.exception,dict(MSG,text=text))
        self.assertTrue(event['editAgreement'])
        self.assertNotIn('pick61',event)
        return cm.exception,event

    def test_only_the_missing_role_needs_editing(self):
        for gap,omit,addition in (('field',FIELD,'核对「苗木号」。'),
                                  ('target',TARGET,'输出文件名：「展签.txt」。'),
                                  ('body',BODY,'正文只写原值。')):
            with self.subTest(gap=gap):
                text=GOAL.replace(omit,'')
                _,event=self.diagnostic(text,clarify=True)
                self.assertEqual(event['agreementGap'],gap)
                self.assertNotIn('clarifySpan',event)
                self.assertEqual(project56.agreement(text+addition),SPEC)

    def test_counted_request_keeps_the_exact_clause_and_chat(self):
        note='🪴 暮春布展用'
        text=GOAL.replace('两份','这两份').replace(FIELD,FIELD+note+'。')
        for stage in ('dispatch','clarify'):
            with self.subTest(stage=stage):
                exc,event=self.diagnostic(text,**{stage:True})
                start,end=event['clarifySpan']
                self.assertEqual(text.encode('utf-16-le')[2*start:2*end].decode('utf-16-le'),note)
                self.assertNotIn('agreementGap',event)
                chat=dict(MSG,text=text,thread47='b'*32,request61=26)
                other=binding61.picker_event(exc,chat)
                self.assertEqual((other['thread47'],other['request61']),('b'*32,26))
                changed=binding61.picker_event(exc,dict(chat,text=text.replace('暮春','初夏')))
                self.assertNotIn('clarifySpan',changed)
                for private in (*SPEC['sources'],SPEC['target'],*SPEC['fields'],note):
                    self.assertNotIn(private,str((event,other,changed,exc)))
                with self.assertRaises(binding61.NeedSources):
                    binding61.initial(text.replace(note,'不要自动处理'),**{stage:True})

    def test_two_unresolved_clauses_never_reopen_the_gate(self):
        notes=('暮春布展用','供园艺组留存')
        text=GOAL+'。'.join(notes)+'。'
        _,event=self.diagnostic(text,clarify=True)
        self.assertNotIn('agreementGap',event)
        if 'clarifySpan' in event:
            start,end=event['clarifySpan']
            self.assertIn(text[start:end],notes)

    def test_repaired_request_still_needs_approval(self):
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=root/'Docs'
        docs.mkdir()
        for name in SPEC['sources']:
            (docs/name).write_text('苗木号：001P\n',encoding='utf8')
        ctrl=Controller(docs,root/'State',test=True)
        self.addCleanup(ctrl.close)
        jobs=[]
        text=GOAL.replace(FIELD,'')
        with patch('qwen.api',side_effect=AssertionError('model')):
            with self.assertRaises(binding61.EditAgreement):
                ctrl.perform(dict(MSG,text=text),jobs.append)
            self.assertFalse(jobs)
            self.assertFalse(ctrl.w.db.execute('SELECT 1 FROM workflows').fetchone())
            ctrl.perform(dict(MSG,text=text+'核对「苗木号」。',request61=26),jobs.append)
        job,=jobs
        self.assertEqual(details(ctrl.w,job)['review'],'pending')
        self.assertFalse((docs/SPEC['target']).exists())
