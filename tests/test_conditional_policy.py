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
    def test_field_limit_requires_a_subsequent_explicit_request(self):
        for begin in ('请只核对S与S中的F。','只看F这一栏。','S和S只比较F。','仅核对F。'):
            with self.subTest(begin=begin):
                scoped=policy.project(begin+RULE)
                self.assertEqual(denial(begin+RULE),'')
                self.assertTrue(policy.grounded_condition(scoped.view,MATCH))
                self.assertTrue(denial(RULE+begin))
                self.assertTrue(denial(begin+RULE+'全程禁写。'))
                self.assertTrue(denial('整个任务'+begin+RULE))
        for limit in ('仅核对。','只核对F就好。','只做比较。','只允许核对F。','全程只看F。'):
            self.assertTrue(denial(limit+RULE),limit)

    def test_report_tail_requires_a_location_or_an_agreement_branch(self):
        for end in ('不同就停下来，告诉我差在哪儿，各是哪个文件的第几行。',
                    '否则停在这一步，说明两边具体有什么不同，标明哪一行。',
                    '不一致则停止，把各自的文件名和行号列出来，说明差别。',
                    '不一致就停，指出具体不同之处以及两边对应的文件名和行号。'):
            with self.subTest(end=end):
                self.assertEqual(denial(RULE+end),'')
        for tail in ('编辑原件','更新原件','按惯例办理','请补记核对结果','按原计划办',
                     '记录到原件','把结果写进原件','把值写回原件'):
            self.assertTrue(denial(RULE+'否则说明差异并'+tail+'。'),tail)

    def test_reporting_does_not_expand_source_scope(self):
        text='否则只说明差异并指出文件名和行号。'
        self.assertFalse(policy.limited(text))
        self.assertEqual(denial(RULE+text),'')
        for ban in ('只允许查看文件名。','禁读。','不要打开。','原件不供阅读。'):
            for words in (text+ban,ban+text,text[:-1]+ban):
                self.assertTrue(policy.limited(words),words)

    def test_read_denial_survives_a_compound_stop(self):
        for deny in ('不要','禁止','不必','不用','无需'):
            for tail in ('再去读取原件','再去创建或打开原件','再另建和读取文件'):
                self.assertTrue(policy.limited(deny+tail),(deny,tail))

    def test_read_denials_without_file_names(self):
        for words in ('请勿触碰原件','只允许查看文件名','第二份的内容不开放','请别去翻这些原件',
                      '原件严禁阅读','绝不可以查原件','勿翻开第二份','还没有允许你查阅'):
            with self.subTest(words=words):
                self.assertTrue(policy.limited(words))

    def test_report_scope_is_not_permission_scope(self):
        self.assertFalse(policy.limited('若有差异，只告诉我文件名和行号。'))
        self.assertTrue(policy.limited('只告诉我文件名和行号，禁止查看原文件。'))
        self.assertTrue(policy.limited('只让你看这些文件名。'))

    def test_location_reports_in_chat(self):
        for report in ('只在这里告诉我文件名和行号', '仅在这儿报出文件名及所在行',
                       '只在此处指出有出入的文件名和行号', '仅在聊天里汇报文件名及行号',
                       '只在这里指出存在差异的文件名和行号',
                       '只在对话中提示有差异的文件名和行号', '只指出文件名即可',
                       '仅报文件名就好', '指出文件名即可'):
            text='如有出入，'+report+'。'
            with self.subTest(report=report):
                self.assertFalse(policy.limited(text))
                view=policy.read_view(text)
                self.assertIn('文件名',view)
                self.assertNotRegex(view, r'文件名(?:即可|就好)')
                self.assertEqual(denial(RULE+text),'')

    def test_location_report_never_hides_an_input_restriction(self):
        report='有出入，只在这里告诉我文件名即可。'
        for ban in ('只允许查看文件名', '只在这里查看文件名', '只看名称',
                    '第二份仅供查看文件名', '只让你看报告文件名即可', '禁止查看原件',
                    '只准读第一份', '不要对原件进行读取', '第二份的内容未对你开放'):
            for text in (ban+'。'+report, report+ban+'。', report[:-1]+'，'+ban+'。',
                         report[:-1]+ban+'。'):
                with self.subTest(text=text):
                    self.assertTrue(policy.limited(text))
        for text in ('文件名即可。', '查看文件名就好。', '查看报告文件名即可。'):
            with self.subTest(text=text):
                self.assertEqual(policy.read_view(text),text)

    def test_only_a_complete_location_can_be_projected(self):
        for words in ('只在这里告诉我文件名是否存在', '只在这里指出文件名能否查到',
                      '仅在这里汇报文件名的访问权限', '只告诉我哪些文件名可查阅'):
            with self.subTest(words=words):
                self.assertTrue(policy.limited(words))
                self.assertIsNone(policy.read_view(words))

    def test_reporting_does_not_waive_a_global_veto(self):
        for end in ('只在这里告诉我文件名和行号。', '仅在此处提示。', '只在这儿指出差异。',
                    '指出文件名即可。', '请在这里告诉我文件名就好。',
                    '仅报位置。', '只指出文件名即可。', '若有出入，仅报文件名。全程只读。',
                    '若不同，只指出文件名即可，但相同也不要创建。'):
            with self.subTest(end=end):
                self.assertTrue(denial(RULE+end))

    def test_location_request_can_follow_a_conditional_without_a_comma(self):
        for text in ('若不同就指出文件名即可。', '若不同请在这里告诉我文件名就好。'):
            with self.subTest(text=text):
                self.assertNotRegex(policy.read_view(text),r'文件名(?:即可|就好)')
                self.assertEqual(denial(RULE+text),'')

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

    def test_again_inside_a_negative_write_action(self):
        for negative in ('不用','不必','不得','无需','禁止','切勿','不要','别'):
            for suffix in ('指出差异位置，'+negative+'再写文件',
                           '只在这里告诉我文件名和行号并'+negative+'再新建',
                           negative+'再创建并在这里告诉我文件名和行号'):
                with self.subTest(suffix=suffix):
                    self.assertEqual(denial(RULE+'若不一致，'+suffix+'。'),'')

    def test_again_cannot_hide_another_instruction(self):
        for suffix in ('指出差异位置，再写文件', '指出差异位置再写文件',
                       '指出位置并不代表可以再写文件', '指出位置并非不准再创建',
                       '告诉我文件名并不得再写文件，但相同也别建',
                       '告诉我文件名并不用再写文件，另建副本',
                       '不用再写文件，再新建一份', '不用再写文件并把第二份原值写入',
                       '不用再写文件。全程只读', '不用再写文件，但整个任务禁止新建',
                       '不用再写文件。相同也别写', '不用再写文件。请再加一行标题'):
            with self.subTest(suffix=suffix):
                self.assertTrue(denial(RULE+'若不一致，'+suffix+'。'))
        self.assertTrue(policy.limited('若不一致，不要再读取第二份。'))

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
