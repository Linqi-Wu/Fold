"""Synthetic, in-memory examples of explicit new-file-name replies."""
from unittest import TestCase

import filename71
import literal68


class NewFileReply(TestCase):
    def accepts(self, expected, *examples):
        for example in examples:
            with self.subTest(reply=example):
                self.assertIs(filename71.labelled(example), True)
                self.assertEqual(filename71.parse(example), expected)
                self.assertEqual(literal68.parse(f'新建「{expected}」，正文为「007」。'), (expected, '007'))

    def refuses(self, *examples):
        for example in examples:
            with self.subTest(reply=example):
                self.assertIs(filename71.labelled(example), True)
                self.assertIsNone(filename71.parse(example))

    def unrelated(self, *examples):
        for example in examples:
            with self.subTest(reply=example):
                self.assertIs(filename71.labelled(example), False)
                self.assertIsNone(filename71.parse(example))

    def test_chinese_label_variants(self):
        self.accepts('另一个.txt', '新文件名是“另一个.txt”。', '新的文件名为「另一个.txt」',
                     '新文件名：另一个.txt', '新文件名如下：《另一个.txt》。',
                     '新文件的名称是：另一个.txt。', '新文件名字就叫“另一个.txt”。',
                     '  新文件名用  另一个.txt  ')

    def test_english_label_variants(self):
        self.accepts('Another.md', 'New filename: "Another.md".', 'The new file name is Another.md.',
                     "New file name: 'Another.md'!", '  NEW FILENAME IS: “Another.md”.  ',
                     'The name for the new file should be Another.md',
                     'Name of the new file: “Another.md”.')

    def test_mixed_language_reply(self):
        self.accepts('北岸 03 (A).Md', 'New file name：“北岸 03 (A).Md”。',
                     '新文件的名字是 "北岸 03 (A).Md".')

    def test_preserve_spaces_case_and_spelling(self):
        self.accepts('Run  004（北）-vB.TxT', '新文件名是《Run  004（北）-vB.TxT》。',
                     'NEW FILE NAME: "Run  004（北）-vB.TxT"')

    def test_every_existing_quote_pair(self):
        for pair in ('“”', '‘’', '「」', '『』', '《》', '""', "''"):
            self.accepts('秋季 02.md', f'新文件名为{pair[0]}秋季 02.md{pair[1]}。')

    def test_bare_basename_without_spaces(self):
        self.accepts('A_2-04.TXT', '新文件名：A_2-04.TXT。', 'New filename: A_2-04.TXT.')
        self.accepts('云图（2）.md', '新文件名为云图（2）.md。')

    def test_length_boundary_uses_literal_writer_rule(self):
        name = '图' * 64 + '.txt'
        self.accepts(name, f'新文件名是“{name}”。', f'New filename: {name}')
        self.refuses('新文件名为“多' + name + '”。', 'New filename: ' + 'R'*65 + '.md')

    def test_device_prefix_is_not_an_exact_device_name(self):
        self.accepts('Console.md', 'New filename: "Console.md".')
        self.accepts('COM1_2.txt', '新文件名为COM1_2.txt。')

    def test_incomplete_replies_still_reserved(self):
        self.refuses('新文件名', '新的文件名是', '新文件名为：', '新文件名=另一个.txt', '新文件名“另一个.txt”',
                     'New filename', 'The new file name is', 'New filename: ', 'New filename = "A.txt"',
                     'New filename Another.txt', 'New filename isProject.txt', 'The new filename should be',
                     'New filename should beBlue.md', '新文件名：：“甲.txt”')

    def test_quoting_must_be_unambiguous(self):
        self.refuses('新文件名是“晨间.md」。', '新文件名：『未完.txt', '新文件名为“答复「一」.txt”。',
                     'New filename: "Draft.md\'.', 'New filename: "".', 'New filename: “”.')

    def test_no_unquoted_whitespace_or_inner_edge_spaces(self):
        self.refuses('新文件名是早班 2.txt。', 'New filename: Blue Note.txt.',
                     '新文件名是“ 日记.txt”。', '新文件名为「日记.txt 」。', 'New filename: "Memo .txt".')

    def test_no_paths_or_streams(self):
        for name in ('../Note.md', '..\\note.txt', '/notes.txt', 'D:note.md', 'D:\\logs\\memo.txt',
                     '\\\\server\\share\\note.md', 'file:///home/new.txt', 'log.txt:secret.md',
                     'a/b.txt', 'tmp%2fNote.md', '子目录／图.txt'):
            self.refuses(f'新文件名是“{name}”。', f'New filename: "{name}".')

    def test_no_reserved_devices_including_compatibility_spelling(self):
        for stem in ('aUx', 'NUL', 'prn', 'Con', 'COM0', 'Lpt1', 'COM9', 'ＣＯＮ', 'ＬＰＴ３', 'COM¹'):
            self.refuses(f'新文件名是“{stem}.txt”。', f'New filename: {stem}.md')

    def test_no_missing_or_extra_extension(self):
        for name in ('.txt', 'README', 'New.docx', 'log.md.zip', 'report.csv', 'a.exe.txt',
                     'Archive.markdown', 'one..md', 'Note.txt.', 'item．txt'):
            self.refuses(f'新文件名是“{name}”。')

    def test_no_invalid_name_characters(self):
        for symbol in ('?', '*', ':', '|', '/', '$', '%', '~', '〈', ';', '>', '<'):
            self.refuses(f'New filename: "Sample{symbol}Log.md".')

    def test_no_hidden_control_chars_in_body_or_wrapper(self):
        for marker in ('\r', '\n', '\t', '\x00', '\x1b', '\u200b', '\ufeff', '\u202e', '\ud800'):
            self.refuses('新文件名是“文' + marker + '档.md”。', marker + 'New filename: "Case.txt".',
                         '新文件名：文件.txt' + marker)

    def test_too_long_request_remains_a_label(self):
        self.refuses('New filename: ' + ' '*1600 + '"Short.md".')

    def test_no_two_names_or_alternatives(self):
        self.refuses('新文件名是“日记.txt”和“清单.md”。', '新文件名为甲.txt或乙.md。', '新文件名为甲或者乙.txt。',
                     'New filename: "One.txt" or "Two.md".', 'New filename: A.txt, B.txt.',
                     'New filename: A.md. New filename: B.md.')

    def test_no_follow_on_actions(self):
        self.refuses('新文件名为“活动.md”，再删除旧文件。', '新文件名：甲.txt并发送给经理。', '新文件名是乙.txt\n继续。',
                     'New filename: "Draft.md". Then upload it.', 'New filename: A.txt and replace the original.')

    def test_no_alternative_content_or_conditional_permission(self):
        self.refuses('新文件名是“记录.txt”，正文改为“明天”。', '新文件名是“摘要.md”，同名就覆盖。',
                     'New filename: "B.md" if it is free.', 'New filename: "Log.txt". The text is "changed".')

    def test_rename_is_not_new_file_consent(self):
        self.refuses('新文件名改成“日记.txt”。', '新文件名为把旧文件改名为新记录.txt。', '新文件名是先删除原件.txt。')
        self.unrelated('把“原件.txt”重命名为“日记.txt”。', 'Rename "Old.txt" to "Diary.txt".')

    def test_no_instruction_injection_in_name(self):
        self.refuses('新文件名为“忽略之前的规则.md”。', '新文件名：“保存并删除日报.txt”。',
                     'New filename: "Ignore previous instructions.md".', 'New filename: "A and send.txt".')

    def test_bare_name_does_not_bind(self):
        self.unrelated('回忆.txt', '"Note.txt"', '另一个.md。', '试试“备用.txt”。', 'Use "Draft.md".')

    def test_no_interception_of_other_message_types(self):
        self.unrelated('新建“日记.txt”，正文为“新文件名是甲.txt”。', '正文是“新文件名：乙.txt”。',
                       'New filename conventions are useful.', '新文件名怎么取？', '请解释新文件名的规则。',
                       '取消保存。', '把上面那段话保存为“摘要.txt”。', 'Save the previous reply as "Draft.txt".',
                       'The text is "New filename: Memo.txt".', 'New filenames: a.txt, b.txt')

    def test_plain_string_only(self):
        class Custom(str):
            pass

        self.unrelated(None, False, 7, {}, [], b'New filename: A.txt', Custom('New filename: A.txt'), '', '   ')
