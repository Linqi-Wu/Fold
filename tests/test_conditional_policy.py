"""Offline language policy checks. No model, UI, files or controller."""
import re
import unittest

import conditional_policy as policy


# S, F and T stand for operands that the caller has already grounded.
MATCH = re.compile(r'一致|相同|相符|一样|相等|对得上|吻合')
RULE = '核对S与S的F。两边原值完全一致才新建T，正文只写一次原值。'


def denial(text):
    scope = policy.project(text)
    return scope.stop or policy.unsupported(scope.view)


class ConditionalPolicy(unittest.TestCase):
    def test_read_denials_without_file_names(self):
        for words in ('请勿触碰原件','只允许查看文件名','第二份的内容不开放','请别去翻这些原件',
                      '原件严禁阅读','绝不可以查原件','勿翻开第二份','还没有允许你查阅'):
            with self.subTest(words=words):
                self.assertTrue(policy.limited(words))

    def test_report_scope_is_not_permission_scope(self):
        self.assertFalse(policy.limited('若有差异，只告诉我文件名和行号。'))
        self.assertTrue(policy.limited('只告诉我文件名和行号，禁止查看原文件。'))
        self.assertTrue(policy.limited('只让你看这些文件名。'))

    def test_source_protection_is_narrow(self):
        for end in ('原件只读。','原件本身保持只读。','不得往原件里回填。',
                    '原件不必备份。','来源文件只看不改。','请勿更改原文件。'):
            with self.subTest(end=end):
                self.assertEqual(denial(RULE + end),'')

    def test_whole_task_read_only(self):
        for end in ('本轮只读。','只做核对。','整个工作区只让你读。','整个任务只看不改。',
                    '全程只看不改。','本次不落地文件。','只能告知结果。','稍后由我决定是否生成。'):
            with self.subTest(end=end):
                self.assertTrue(denial(RULE + end))

    def test_mismatch_may_stop_and_locate(self):
        for end in ('核对后如有出入，只在对话中提示。','不同就告诉我文件名第几行。',
                    '若冲突，请停止创建并在对话中说明冲突位置。',
                    '有出入的话，就在这里告诉我哪份文件第几行，别写文件。',
                    '差一个字也算冲突，就停写。','任意两份有差异，就不建。'):
            with self.subTest(end=end):
                self.assertEqual(denial(RULE + end),'')

    def test_conflict_cannot_absorb_unrelated_action(self):
        for end in ('有分歧就按最后那份抄。','若冲突，按第一份为准。','若冲突请按惯例办理。',
                    '不一致就告诉我每份的原值。','有分歧，指出来源，再另做一份报告。',
                    '若不同，指出文件名，整个任务禁止新建。','不符时说明原因并发送。'):
            with self.subTest(end=end):
                self.assertTrue(denial(RULE + end))

    def test_unsupported_payload(self):
        for end in ('以两个空格结束。','结尾必须有一个句号。','值按相同内容连续抄三遍。',
                    '只生成两份副本。','需要一式两份。','换行收尾。','原值前面要带F三个字。',
                    '连字符得拿掉。','完事再数一下原件各有几行。'):
            with self.subTest(end=end):
                self.assertTrue(denial(RULE + end))

    def test_nothing_extra(self):
        self.assertFalse(denial(RULE + '不要加标题、空格或换行。'))

    def test_positive_condition_requires_an_action(self):
        for words in ('若原值相同，请新建T。','确定的F逐字相同时才另建T。',
                      '核对F是否一致。如果一致就新建T。','只有原值严格相等时，再创建T。'):
            with self.subTest(words=words):
                self.assertTrue(policy.grounded_condition(words,MATCH))

    def test_question_or_reference_is_not_a_precondition(self):
        for words in ('检查F是否一致？若已通过质检，就新建T。','若通过质检就新建T，只抄相同的原值。',
                      '核对F是不是完全一致。新建T。','如果两份原值不一致则新建T。'):
            with self.subTest(words=words):
                self.assertFalse(policy.grounded_condition(words,MATCH))

    def test_other_requirements_do_not_bind(self):
        for words in ('原值完全一致并且颜色为蓝才新建T。','原值相同还必须有主管签名才新建T。',
                      '原值相同且到月底才新建T。','若获准，则原值相同才新建T。',
                      '原值一致才新建T。如果样品合格。','F的行号一致才新建T。'):
            with self.subTest(words=words):
                self.assertFalse(policy.grounded_condition(words,MATCH))

    def test_entire_record_and_field_differ(self):
        for subject in ('文件','材料','记录','原件','整份原件','标题','全文','字段名'):
            with self.subTest(subject=subject):
                self.assertTrue(policy.other_basis(subject+'完全一致才新建T。'))
        self.assertFalse(policy.other_basis('两份材料中的F完全一致才新建T。'))
