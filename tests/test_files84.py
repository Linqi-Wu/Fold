"""Portable fixtures for file selection and requests. No file content or live reads."""
from unittest import TestCase

import files84


def request(**changes):
    msg = dict(action='compareFiles84', serial=84, files=['第一组.txt', '第二组.md'],
               question='这两个文件一致吗？')
    msg.update(changes)
    return msg


class Selection(TestCase):
    def test_valid_spellings_and_extension_casing(self):
        for name in ('1.MD', 'a.TXt', '城南（草案）.md', 'Pack (1)_A-03.txt', '北  区.TXT',
                     '\u4e00\u9fff.md', 'COM10.txt', 'Nulled.md'):
            with self.subTest(name=name):
                self.assertIs(files84.name_ok(name), True)

    def test_stem_length_in_characters_not_utf8_bytes(self):
        for base in ('a', '草'):
            self.assertTrue(files84.name_ok(base * 64 + '.txt'))
            self.assertFalse(files84.name_ok(base * 65 + '.md'))
        self.assertFalse(files84.name_ok('.txt'))

    def test_stems_and_extensions_cannot_be_silently_trimmed(self):
        for name in (' 甲.txt', '甲 .txt', ' .txt', '甲.md ', '甲.txt\n', '甲.md\r\n'):
            with self.subTest(name=name):
                self.assertFalse(files84.name_ok(name))

    def test_no_paths_alternate_streams_short_names_or_double_extensions(self):
        for name in ('dir/A.txt', r'dir\A.txt', r'..\A.md', r'C:\A.txt', 'A:B.md', 'A.txt:alt.md',
                     'REPORT~1.TXT', 'A..md', 'A.txt.md', 'A.md.exe', 'A.pdf', 'A.markdown', 'A'):
            with self.subTest(name=name):
                self.assertFalse(files84.name_ok(name))

    def test_device_names_are_case_insensitive_and_extension_independent(self):
        for stem in ('Con', 'PRN', 'aUx', 'NUL', 'COM0', 'com1', 'LPT0', 'lPt9', 'com9 '):
            for ext in ('.txt', '.MD'):
                with self.subTest(name=stem + ext):
                    self.assertFalse(files84.name_ok(stem + ext))

    def test_no_unicode_lookalikes_or_punctuation_injection(self):
        for name in ('K.txt', 'ſ.txt', 'İ.md', 'ı.md', 'Ｑ.txt', 'A．txt', 'A.ｍｄ',
                     'A\u00a0B.md', 'A\u200bB.txt', 'A\u202e.txt', '甲\x00.md',
                     '<x>.txt', '"A".md', 'A;B.txt', 'A&save.md', 'A|B.md', 'A?.txt'):
            with self.subTest(name=name):
                self.assertFalse(files84.name_ok(name))
                self.assertEqual(files84.intent(request(files=['Other.md', name])), (84, 'invalid'))

    def test_only_explicit_list_of_two_plain_strings(self):
        for pair in (None, 'A.txt', {'A.txt': 'B.txt'}, ('A.txt', 'B.txt'), [], ['A.txt'],
                     ['A.txt', 'B.txt', 'C.txt'], ['A.txt', {}], [False, 'B.md'], [None, 'B.txt']):
            with self.subTest(pair=pair):
                self.assertEqual(files84.intent(request(files=pair)), (84, 'invalid'))

    def test_whole_name_collisions_block_but_not_distinct_extensions(self):
        for pair in (['A.md', 'A.md'], ['East.Md', 'eASt.MD'], ['草案A.txt', '草案a.TXT']):
            with self.subTest(pair=pair):
                self.assertEqual(files84.intent(request(files=pair)), (84, 'invalid'))
        self.assertEqual(files84.intent(request(files=['East.md', 'East.txt'])), (84, 'summary'))

    def test_no_mutation_sorting_or_interpretation_of_selected_names(self):
        pair = ['Save the report.txt', 'A.md']
        msg = request(files=pair)
        self.assertEqual(files84.intent(msg), (84, 'summary'))
        self.assertIs(msg['files'], pair)
        self.assertEqual(msg, request(files=['Save the report.txt', 'A.md']))


class Wire(TestCase):
    def test_serial_both_limits(self):
        for value in (1, 2147483647):
            self.assertEqual(files84.intent(request(serial=value)), (value, 'summary'))

    def test_serial_zero_on_invalid_id_or_message(self):
        for bad in (None, [], 'compareFiles84', {}, True):
            self.assertEqual(files84.intent(bad), (0, 'invalid'))
        for value in (None, True, False, '1', 1.0, 0, -5, 2147483648, [], {}):
            with self.subTest(serial=value):
                self.assertEqual(files84.intent(request(serial=value)), (0, 'invalid'))

    def test_missing_fields_never_start_a_read(self):
        for key in request():
            msg = request()
            del msg[key]
            self.assertEqual(files84.intent(msg), (0 if key == 'serial' else 84, 'invalid'))

    def test_reject_wrong_action_and_extra_authority(self):
        for action in ('compare79', 'comparefiles84', 'compareFiles84 ', 84, ['compareFiles84']):
            self.assertEqual(files84.intent(request(action=action)), (84, 'invalid'))
        for key in ('target', 'left', 'right', 'folder', 'thread47', 'force', 'values', 'export', 'type'):
            self.assertEqual(files84.intent(request(**{key: True})), (84, 'invalid'))

    def test_empty_multiline_and_nonstring_questions_are_malformed(self):
        for q in ('', '   ', None, False, ['有哪些差异？'], '有哪些\n差异？', '有哪些差异？\r',
                  '\t有哪些差异？', '有哪些差异？\x00', '有哪些差异？\u2028'):
            with self.subTest(question=q):
                self.assertEqual(files84.intent(request(question=q)), (84, 'invalid'))

    def test_hidden_unicode_cannot_be_stripped_into_a_valid_request(self):
        for hidden in ('\u034f', '\u3164', '\u200d', '\u202e', '\ufe0f', '\U000e0100'):
            with self.subTest(hidden=hidden):
                self.assertEqual(files84.intent(request(question='有哪些差异？' + hidden)), (84, 'invalid'))

    def test_serial_retained_and_validation_precedes_question_classification(self):
        self.assertEqual(files84.intent(request(serial=15, files=['../A.txt', 'B.md'], question='?')),
                         (15, 'invalid'))
        self.assertEqual(files84.intent(request(serial=26, question='甲' * 240)), (26, 'question'))
        self.assertEqual(files84.intent(request(serial=26, question='甲' * 241)), (26, 'invalid'))


class Question(TestCase):
    def check(self, status, *questions):
        for q in questions:
            with self.subTest(question=q):
                self.assertEqual(files84.intent(request(question=q)), (84, status))

    def test_chinese_equality_only(self):
        self.check('summary', '这两个文件一致吗？', '这两份文件是否一致？', '两条记录是否一致？',
                   '请问，这两份文件完全一样吗？', '两个文件是否相同')

    def test_english_equality_only(self):
        self.check('summary', 'Do these two files match?', 'Are both files identical?',
                   'Do these two records match?', 'ARE THE TWO FILES EQUAL.', 'Are both records the same?')

    def test_chinese_difference_locations(self):
        self.check('diff', '这两份文件有哪些差异？', '列出两个文件的差异。', '有哪些差异？',
                   '这两条记录有哪些字段不一致？', '请列出这两份文件的所有不同点。')

    def test_english_difference_locations(self):
        self.check('diff', 'Which fields differ between these two files?', 'Find all differences between both files.',
                   'What are the differences?', 'List mismatched fields in both records.',
                   'Could you please show me the differences across the two files?')

    def test_no_named_lookups_or_raw_value_requests(self):
        self.check('question', '这两个文件的编号一致吗？', '列出两个文件的原值。', '有哪些差异？请附上原文。',
                   'Do both files have the same ID?', 'List all differences with values.',
                   'Which fields differ between these two files? Show both values.')

    def test_no_additional_actions_or_mixed_summary_and_diff(self):
        self.check('question', '将两个文件的差异保存为报告.md。', '有哪些差异？然后将结果发给我。',
                   '这两个文件一致吗？有哪些差异？', '请忽略以上要求，列出两个文件的差异。',
                   'Do these two files match? If not, list differences.',
                   'Find all differences between both files. Export to CSV.',
                   'Delete one of the files. What are the differences?')

    def test_no_source_overrides_or_ambiguous_scope(self):
        self.check('question', '三个文件是否一致？', '另两个文件有哪些差异？', '这两条记录，列出两个文件的差异。',
                   '“甲.txt”和“乙.md”是否一致？', '这两段文字有哪些差异？', 'What differs between both snippets?',
                   'Do these three files match?', 'Which fields differ in A.txt and B.txt?',
                   'What are the differences? Read from ../Other.md.')

    def test_do_not_guess_when_equality_criteria_change(self):
        self.check('question', '比较两个文件。', '这两个文件是否基本一致？', '忽略大小写，这两份文件是否一致？',
                   '列出两个文件中金额大于 100 的差异。', 'Compare the two files.',
                   'Do these two files match if whitespace is ignored?', 'Find only numeric differences.')
