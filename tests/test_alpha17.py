"""Explicit roles assembled across lines, and a separate editable follow-up."""
from itertools import permutations
from unittest import TestCase

import agreement
import binding61
import project56
import request61
import save67

INS = '这两份原件：\n1. 「北场.md」\n2. 「南场.txt」'
FIELD = '核对这两份原件的「车位号」。'
GATE = '新建条件：两份原值完全一致才新建。'
NAME = '目标文件：「场号.txt」。'
BODY = '正文只写一次原值。'
EXPECTED = dict(sources=['北场.md', '南场.txt'], fields=['车位号'],
                target='场号.txt', separator='|', agreement=True)


class RolesAcrossLines(TestCase):
    def test_order_does_not_create_authority(self):
        for parts in permutations((INS, FIELD, GATE, NAME, BODY)):
            text = '\n'.join(parts)
            self.assertEqual(project56.agreement(text), EXPECTED, text)
            self.assertEqual(request61.classify(text), 'auto', text)

    def test_disjoint_declarations_need_the_same_count_and_scope(self):
        first = '来源 1：「北场.md」。'
        second = '来源 2：「南场.txt」。'
        goal = first + FIELD + NAME + second + GATE + BODY
        self.assertEqual(project56.agreement(goal), EXPECTED)
        for old, new in ((first, ''), (second, ''), (' 2：', ' 3：'), (' 2：', ' 1：'),
                         (second, second+INS+'\n'), ('北场.md', '场号.TXT'),
                         ('南场.txt', '北场.MD'), ('两份原件', '三份原件'),
                         ('「南场.txt」', '「南场.txt」或者「临时.txt」'),
                         ('原值完全一致', '原值大致一致'), ('才新建', '吗'),
                         (FIELD, FIELD+'核对「区号」。'), (BODY, BODY+'还要日期。')):
            self.assertIsNone(project56.agreement(goal.replace(old,new)), new)

    def test_numbering_cannot_skip_a_source_or_hide_an_instruction(self):
        for original, replacement in (('1. ', '2. '), ('2. ', '2、 '), ('2. ', '- '),
                                      ('2. ', '3. '), ('1. ', '1. 删除 '), ('1. ', ''),
                                      ('2. ', '2. 不读'), ('2. ', '3. 「临时.md」\n2. ')):
            with self.assertRaises(agreement.Unclear):
                agreement.parse(INS.replace(original,replacement)+'\n'+FIELD+GATE+NAME+BODY)

    def test_separate_approval_and_restricted_sources(self):
        text = INS+'\n'+GATE+NAME+BODY
        with self.assertRaises(binding61.EditAgreement) as stopped:
            binding61.initial(text, clarify=True)
        self.assertEqual(stopped.exception.gap, 'field')
        self.assertIsNone(stopped.exception.review_text)
        self.assertEqual(binding61.picker_event(stopped.exception,
            dict(action='ask',mode='smart',text=text,thread47='',request61=21)),
            dict(editAgreement=True,request61=21,thread47='',agreementGap='field'))
        with self.assertRaises(binding61.NeedSources):
            binding61.initial(text)
        for extra in ('读取前先问我。','不要读取「南场.txt」。','上次的附件。'):
            with self.assertRaises(binding61.NeedSources):
                binding61.initial(text+extra, clarify=True)
        corrected = text + FIELD
        self.assertEqual(binding61.initial(corrected, clarify=True), ('auto',None))
        self.assertEqual(project56.agreement(corrected), EXPECTED)

    def test_disagreement_is_not_an_offer_to_pick_arbitrary_files(self):
        text = INS+'\n'+FIELD+GATE.replace('两份','三份')+NAME+BODY
        with self.assertRaises(binding61.EditAgreement) as stopped:
            binding61.initial(text, clarify=True)
        self.assertIn('份数', str(stopped.exception))
        self.assertIsNone(stopped.exception.gap)
        self.assertIsNone(stopped.exception.review_text)

    def test_desktop_preflight_keeps_the_same_edit_as_the_controller(self):
        # Desktop dispatch runs before a workflow exists. A generic picker
        # here would hide the controller's more precise missing-role prompt.
        text = '这两份文件：「北场.md」和「南场.txt」。核对「车位号」。这两份原值完全一致才新建「场号.txt」。'
        message = dict(action='ask', mode='smart', thread47='a'*32, text=text, request61=7)
        for flags in (dict(dispatch=True), dict(clarify=True)):
            with self.assertRaises(binding61.EditAgreement) as stopped:
                binding61.initial(text, **flags)
            self.assertEqual(binding61.picker_event(stopped.exception,message),
                dict(editAgreement=True, agreementGap='body', thread47='a'*32, request61=7))
            self.assertEqual(binding61.initial(text+BODY, **flags), ('auto',None))
            with self.assertRaises(binding61.NeedSources):
                binding61.initial(text+'请先等我同意再读取。', **flags)

    def test_output_noun_is_not_a_save_from_history(self):
        text = INS+'\n'+FIELD+GATE+NAME.replace('「场号.txt」','\x60核对结果.txt\x60')+'正文只写入一次原值。'
        self.assertEqual(project56.agreement(text),dict(EXPECTED,target='核对结果.txt'))
        self.assertIsNone(save67.parse(text))
        with self.assertRaises(ValueError):
            save67.parse('把上次的核对结果写入\x60核对结果.txt\x60，再覆盖原件。')
