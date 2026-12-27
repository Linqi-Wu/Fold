"""A backwards link cannot supply permission or replace an equality test."""
from unittest import TestCase
from unittest.mock import patch

import agreement
import assist
import binding61
import project56
import qwen

SOURCE='请核对「仓单.txt」和「装箱单.md」里的「箱号」。'
RULE='通过条件：两份原值必须完全一致。'
WRITE='核对通过后才新建「箱签.txt」。'
BODY='正文只写一遍原值。'
SPEC=dict(sources=['仓单.txt','装箱单.md'],fields=['箱号'],target='箱签.txt',
          separator='|',agreement=True)


class Consequence(TestCase):
    def bound(self,text):
        self.assertEqual(agreement.parse(text),SPEC)
        self.assertEqual(project56.agreement(text),SPEC)
        for stage in ({},{'dispatch':True},{'clarify':True}):
            self.assertEqual(binding61.initial(text,**stage),('auto',None))

    def test_documented_request_and_separated_definition(self):
        self.bound(SOURCE+RULE+WRITE+BODY)
        self.bound(SOURCE+'两边原值完全一致才算通过。'+BODY+'核对通过后，才创建「箱签.txt」。')
        self.bound(SOURCE+'条件：两份原值完全相同。目标文件：「箱签.txt」。'
                  +BODY+'只有满足此条件，才新建这个文件。否则不建。')

    def test_preserve_exact_operands_across_clauses(self):
        for subject in ('该字段的原值','「箱号」的原值','两者'):
            for action in ('生成','新建'):
                self.bound(SOURCE+subject+'相同，满足该条件后才'+action+'「箱签.txt」。'+BODY)

    def test_no_guessing_between_branches(self):
        for rule in ('','两份原值完全一致。','通过条件：两份原值是否完全一致？',
                     '通过条件：两份原值相近。','通过条件：三份原值完全一致。',
                     RULE+'核对「箱号」。',RULE+'两份原值一样。',RULE+'还要我同意。',
                     RULE+'再读取「仓单.txt」。',RULE+'且仅在下周。',RULE+'新建「纸条.md」。'):
            with self.subTest(rule=rule):
                self.assertIsNone(project56.agreement(SOURCE+rule+WRITE+BODY))
        for link in ('未通过时','上次通过后','如果主管通过','不满足条件时','通过后等我回复',
                     '核对通过后才新建备用文件。条件成立时'):
            text=SOURCE+RULE+WRITE.replace('核对通过后',link)+BODY
            self.assertIsNone(project56.agreement(text))
            self.assertIsNone(assist.candidate(text))
            self.assertIsNone(assist.inspection(text))
        for text in (SOURCE+WRITE+RULE+BODY,RULE+SOURCE+WRITE+BODY,
                     SOURCE+RULE+WRITE+BODY+'附带日期。',SOURCE+RULE+WRITE+BODY+WRITE):
            self.assertIsNone(project56.agreement(text))

    def test_smart_default_keeps_the_approval_boundary(self):
        msg=dict(action='ask',mode='smart')
        text=SOURCE+RULE+WRITE
        with patch.object(qwen,'profile',dict(mode='builtin')):
            self.assertEqual(binding61.smart_plan(text,msg),text+binding61.DEFAULT_BODY)
            self.assertEqual(binding61.smart_plan(text,dict(msg,preview=True)),text)
            for extra in ('正文写两遍。','还要加日期。','核对后等我回复。'):
                self.assertEqual(binding61.smart_plan(text+extra,msg),text+extra)
