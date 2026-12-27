"""Public, model-free cases for completing an explicit save request."""
import unittest

from naming78 import prompt, complete
from project56 import compile_request


class Naming(unittest.TestCase):
    names = ['Western.md', 'Eastern.txt']
    zh = '两份附件的站号是否一致？请保存核对结果。'
    en = 'Does Gate match in both files? Save the result.'
    multi = 'Compare Gate and Badge field by field in both files. Save the result as a Markdown table.'
    answer = 'New filename: "Review 2.md".'

    def request(self, question, answer, expected):
        goal, name = complete(question, self.names, answer)
        self.assertEqual(name, expected)
        spec = compile_request(goal, sorted(self.names), name)
        self.assertIs(spec['report66'], True)
        self.assertEqual(spec['sources'], self.names)
        return spec

    def deny(self, *requests):
        for question in requests:
            self.assertIsNone(prompt(question, self.names))
            self.assertRaises(ValueError, complete, question, self.names, self.answer)

    def test_new_txt(self):
        self.assertFalse(self.request(self.zh, '新文件名是“北岸.txt”。', '北岸.txt').get('table77'))

    def test_plain_markdown(self):
        self.assertFalse(self.request(self.en, self.answer, 'Review 2.md').get('table77'))

    def test_table(self):
        self.assertTrue(self.request(self.multi, self.answer, 'Review 2.md')['table77'])

    def test_cross_language_filename(self):
        self.assertTrue(self.request(self.multi, '新文件名是“核对报告.md”。', '核对报告.md')['table77'])

    def test_prompts(self):
        self.assertIn('五分钟', prompt(self.zh, self.names)[0])
        self.assertIn('approval', prompt(self.en, self.names)[0])
        self.assertIs(prompt(self.multi, self.names)[1], True)
        self.assertIs(prompt(self.zh, self.names)[1], False)

    def test_cancel(self):
        self.assertRaises(ValueError, complete, self.zh, self.names, '取消保存。')

    def test_changed_table_type(self):
        self.assertRaises(ValueError, complete, self.multi, self.names, 'New filename: "Result.txt".')

    def test_unlabelled_reply(self):
        self.assertRaises(ValueError, complete, self.en, self.names, 'Review.md')

    def test_filename_with_extra_action(self):
        self.assertRaises(ValueError, complete, self.en, self.names, self.answer+' Then submit it.')

    def test_original_name(self):
        self.assertRaises(ValueError, complete, self.zh, self.names, '新文件名是“Western.md”。')

    def test_subfolder(self):
        self.assertRaises(ValueError, complete, self.en, self.names, 'New filename: "Group/Form.md".')

    def test_no_attachment(self):
        self.assertIsNone(prompt(self.en, []))

    def test_count_conflict(self):
        self.assertIsNone(prompt(self.zh, self.names+['Bay.txt']))

    def test_duplicate(self):
        self.assertIsNone(prompt(self.zh, self.names[:1]*2))

    def test_deny_write(self):
        self.deny('两份附件的站号是否一致？不要保存核对结果。', 'Does Gate match in both files? Do not save the result.')

    def test_condition(self):
        self.deny(self.en[:-1]+' if they match.', '如果两份附件的站号一致，请保存核对结果。')

    def test_request_permission(self):
        self.deny(self.en[:-1]+'?', '两份附件的站号是否一致？可以保存核对结果吗？')

    def test_only_read(self):
        self.deny('两份附件的站号是否一致？', 'Does Gate match in both files?')

    def test_no_field(self):
        self.deny('请保存核对结果。', 'Save the result.', 'Compare both files. Save the result.')

    def test_extra_action(self):
        self.deny(self.en+' Then email it.', self.zh+'再提交。')

    def test_already_named(self):
        self.deny(self.en[:-1]+' as "Review.md".', self.zh[:-1]+'为“核对.txt”。')

    def test_unsupported_format(self):
        self.deny(self.en[:-1]+' as CSV.', self.zh[:-1]+'为电子表格。')

    def test_hidden_line(self):
        self.deny(self.en+'\nSave the result.', self.zh+'\u200b')

    def test_unapproved_layout(self):
        self.deny('两份附件的站号是否一致？请保存为表格。', self.en[:-1]+' as a table.')
