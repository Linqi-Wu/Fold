"""Offline checks for comparison intent before any workspace discovery."""
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import agreement
import binding61
import project56
import qwen
import workspace40


SOURCES = '原件：「封面.md」、「内页.txt」和「印单.md」。'
FIELD = '核对字段为「印次号」。'
QUESTION = '核对这组文件里的「印次号」是否一致？'
CHECK = '请核对上述文档中的「印次号」的值。'
ACTION = '新建「结果.txt」。'
GATE = '三份原值完全一致才'
BODY = '原值只写一次。'


class ComparisonIntent(TestCase):
    def setUp(self):
        self.enterContext(patch.object(qwen, 'profile', dict(mode='builtin')))
        self.enterContext(patch.object(workspace40, 'validate', side_effect=AssertionError('workspace access')))
        for method in ('open', 'iterdir'):
            self.enterContext(patch.object(Path, method, side_effect=AssertionError(method)))

    def stopped(self, text):
        self.assertIsNone(project56.agreement(text))
        self.assertTrue(agreement.possible(text))
        self.assertTrue(project56.conditional_copy(text))
        for preview in (False, True):
            request = dict(action='ask', mode='smart', preview=preview)
            self.assertEqual(binding61.smart_plan(text, request), text)
        with self.assertRaises(binding61.EditAgreement):
            workspace40.select(None, text, natural=True)

    def test_neither_inspection_nor_question_supplies_the_condition(self):
        for check, copy, first in product((QUESTION, CHECK), (BODY, '只把原值写一次。', '只将原值抄一遍。'),
                                          (True, False)):
            text = SOURCES + check + (copy + ACTION if first else ACTION + copy)
            with self.subTest(text=text):
                self.stopped(text)

    def test_unresolved_operand_still_prevents_a_plain_write(self):
        # The scope cannot be bound. Detection must not depend on the
        # executable grammar consuming every part of the request.
        clauses = ('本批单据内的「印次号」是不是逐字相同？', '核对待复查单据所列的「印次号」。')
        for clause, body in product(clauses, ('只把原值写一次。', '只把原值写两次。', '只将该值原样抄一遍。')):
            with self.subTest(clause=clause, body=body):
                self.stopped(SOURCES + clause + ACTION + body)

    def test_other_exports_and_quoted_words_do_not_imply_comparison(self):
        for text in (SOURCES + ACTION + BODY,
                     '根据「核对表.md」和「是否一致.txt」。' + ACTION + '只把原值写一次。',
                     SOURCES + '请检查段落格式。' + ACTION + '整理成摘要。',
                     SOURCES + '请检查段落格式。' + ACTION + '介绍原值写法。',
                     SOURCES + '按提及顺序，每份文件一行。' + ACTION + '只写原值。'):
            with self.subTest(text=text):
                self.assertFalse(project56.conditional_copy(text))

    def test_a_quoted_field_value_still_needs_a_rule(self):
        for clause, body in product((QUESTION,CHECK),('只把「印次号」的值写两次。',
                                   '只将“印次号”的取值照原样抄一遍。','「印次号」的值只写一次。',
                                   '只写一次「印次号」的值。')):
            with self.subTest(clause=clause,body=body):
                self.stopped(SOURCES+clause+ACTION+body)

    def test_difference_questions_do_not_authorize_either_copy_order(self):
        for ask, noun, body in product(('有无','有没有'),('差别','出入','差异'),
                                      ('只写原值。','只把原值写一次。',BODY)):
            with self.subTest(ask=ask,noun=noun,body=body):
                self.stopped(SOURCES+'本批清单里的「印次号」'+ask+noun+'？'+ACTION+body)

    def test_singular_classifier_outside_a_quoted_title(self):
        for article, title in product(('一个', '一份'), ('结果.txt', '一份结果.txt', '一个样本.md')):
            with self.subTest(article=article, title=title):
                text = SOURCES + FIELD + GATE + f'新建{article}「{title}」。' + BODY
                self.assertEqual(agreement.parse(text), dict(
                    sources=['封面.md', '内页.txt', '印单.md'], fields=['印次号'],
                    target=title, separator='|', agreement=True))
        plain = SOURCES + FIELD + GATE + '新建一月存档.md。' + BODY
        self.assertEqual(agreement.parse(plain)['target'], '一月存档.md')

    def test_ambiguous_or_multiple_targets_are_not_shortened(self):
        for name in ('一个结果.txt', '一份结果.txt', '两份结果.txt', '两个「结果.txt」', '一份「内页.TXT」',
                     '一个「结果.txt」和「副本.txt」', '一份「结果.txt」，另建「副本.txt」'):
            with self.subTest(name=name):
                self.stopped(SOURCES + FIELD + GATE + '新建' + name + '。' + BODY)
