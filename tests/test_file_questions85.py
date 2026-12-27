"""Whole-question authorization for two selected records. Synthetic inputs only."""
from unittest import TestCase

import files84


def message(question):
    return dict(action='compareFiles84', serial=85, files=['仓南.txt', 'North.md'], question=question)


class Questions85(TestCase):
    def check(self, status, *questions):
        for question in questions:
            with self.subTest(question=question):
                msg = message(question)
                self.assertEqual(files84.intent(msg), (85, status))
                self.assertEqual(msg, message(question))

    def test_existence_is_not_a_request_for_field_names(self):
        self.check('summary', '这两份文件有没有差别？', '这两个文件有差异吗？', '两份文件之间是否有不同？',
                   '请问，这两条记录有不一样的地方吗？', '这两个文件有没有不同点')

    def test_colloquial_equality_and_polite_prefix(self):
        self.check('summary', '帮我看看这两个文件是不是一样的', '请帮我确认一下两份文件是不是完全一致？',
                   '这两条记录一不一样？', '能不能帮我看一下这两个文件相不相同?', '核对一下两份文件是否一样。')

    def test_english_yes_no_differences(self):
        self.check('summary', 'Are these files different?', 'Do the files differ?',
                   'Do both files have any differences?', 'Are there any differences between these two files?',
                   'Is there a difference between the records?', 'ARE THE TWO RECORDS DIFFERENT?')

    def test_check_whether_is_a_summary(self):
        self.check('summary', 'Can you check whether these two files match?',
                   'Could you please check if the files differ?', 'Please verify whether these records are identical.',
                   'Confirm if both files are the same', 'Would you check whether these files are different?')

    def test_chinese_explicit_locations(self):
        self.check('diff', '这两个文件差在哪儿？', '两份文件差在哪里', '请帮忙看看这两条记录差在什么地方？',
                   '这两个文件哪些地方不一致？', '这两份文件哪儿有区别？')

    def test_chinese_requested_differences(self):
        self.check('diff', '这两份文件有什么不一样？', '请帮我看看这两个文件有什么区别',
                   '请问这两份文件之间有何差别？', '帮我看一下两条记录有什么不同的地方？')

    def test_english_how_and_where(self):
        self.check('diff', 'How do these files differ?', 'Where do the records differ?',
                   'Show me where these two files differ.', 'How are the two files different?',
                   'Could you please tell me how both records differ?')

    def test_contractions_and_registered_punctuation(self):
        self.check('diff', "What's different between these two files?", 'WHAT’S DIFFERENT BETWEEN THE FILES?',
                   ' What is the difference between both files? ', '请问，这两个文件差在哪儿！')

    def test_existing_complete_requests_still_supported(self):
        self.check('summary', '这两份文件是否一致？', 'Do these two records match?')
        self.check('diff', '有哪些差异？', '列出两个文件的差异。', 'What are the differences?',
                   'Which fields differ between these two files?', 'Find all differences between both files.')

    def test_ambiguous_short_questions_and_incomplete_commands(self):
        self.check('question', '有区别吗？', '差在哪儿？', '是不是一样的', '看看这两个文件',
                   'Do they differ?', 'How do files differ?', 'Different?', 'Check these files.',
                   'Can you check whether these files?', 'Tell me where they differ.')

    def test_explicit_source_override_and_wrong_count(self):
        self.check('question', '仓南.txt 和 North.md 有差异吗？', '这三个文件差在哪里？', '另两份文件有没有差别？',
                   '这两份附件有什么区别？', 'Do the three files differ?', 'Are these texts different?',
                   'How do the files in Inbox differ?', 'Are North.md and South.md different?')

    def test_single_fields_and_field_shaped_verbs(self):
        self.check('question', '这两个文件的价格有没有差别？', '检查一下两份文件的“是否一致”字段。',
                   'Are the files different in quantity?', 'Do the two files differ in Match?',
                   'Is Different the same in both files?', 'How do these files differ on Amount?')

    def test_time_direction_and_relative_change_are_out_of_scope(self):
        self.check('question', '这两份文件和昨天有什么不一样？', '两份文件从旧到新有何变化？', '最新的文件有什么区别？',
                   'What changed between the two files?', 'How do these files differ since last week?',
                   'Show me what was added to the newer file.')

    def test_no_implicit_relaxed_equality_or_filter(self):
        self.check('question', '这两个文件忽略大小写后是不是一样的？', '只看数值，这两个文件有差异吗？',
                   'Do the files differ if case is ignored?', 'Are these files almost identical?',
                   'Show me where these two files differ by more than 25%.')

    def test_values_and_extra_actions_never_authorized(self):
        self.check('question', '这两份文件差在哪儿？给我原值。', '这两个文件有差异吗？另存为报告.md。',
                   '发给同事，帮我看看这两份文件有什么区别。', 'Are these files different? Show their values.',
                   'Export results. How do the files differ?', 'Show me where these two files differ and delete one.')

    def test_repeated_or_composite_questions(self):
        self.check('question', '这两份文件有没有差别？这两份文件有没有差别？', '这两份文件有差异吗，差在哪儿？',
                   '这两个文件是不是一样的？？', 'How do the files differ? How do the files differ?',
                   'Do the files differ? If so, where?', 'Are these files different?!')

    def test_non_ascii_confusables_do_not_expand_authority(self):
        self.check('question', 'Are theſe files different?', 'Can you checK whether these two files match?',
                   'Do the fıles differ?', 'How do these fİles differ?', 'What＇s different between the files?')
        self.check('invalid', 'Do the files\u200b differ?', '有\u034f差异吗？', 'How do these files\ndiffer?')

    def test_new_questions_cannot_bypass_the_existing_wire_guards(self):
        q = 'How do these files differ?'
        self.check('diff', q.ljust(240))
        self.check('invalid', q.ljust(241))
        for changes in (dict(files=['A.txt', 'a.TXT']), dict(files=['A.md', '../A.txt']),
                        dict(files=['North.md']), dict(values=True), dict(action='compare79')):
            with self.subTest(changes=changes):
                self.assertEqual(files84.intent(dict(message(q), **changes)), (85, 'invalid'))
