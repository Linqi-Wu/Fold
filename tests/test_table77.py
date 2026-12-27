"""Public fixtures for explicit Markdown layout and literal source values."""
import unittest

from attachments57 import bind
from project56 import compile_request, render, Missing
import table77


class TableLayout(unittest.TestCase):
    names = ['W_1.md', 'East.txt']
    zh = '两份附件的车次是否一致？'
    en = 'Does Badge match in both files? '

    def plan(self, request):
        goal, target = bind(request, self.names)
        return compile_request(goal, sorted(self.names), target)

    def setUp(self):
        self.spec = self.plan(self.en + 'Save the result as a Markdown table in "Review.md".')

    def deny(self, *requests):
        for request in requests:
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.plan(request)

    def generate(self, a, b, spec=None):
        spec = self.spec if spec is None else spec
        docs = {n: spec['fields'][0] + ': ' + value for n, value in zip(self.names, (a, b))}
        return render(spec, docs, lambda _: False)[0]

    def test_front_layout(self):
        self.assertIs(self.spec['table77'], True)
        self.assertTrue(self.spec['report66'])
        self.assertEqual(self.spec['sources'], self.names)
        self.assertEqual(self.spec['fields'], ['Badge'])

    def test_layout_after_file(self):
        self.assertEqual(self.spec, self.plan(self.en + 'Save as "Review.md" using a Markdown table.'))

    def test_two_imperatives(self):
        self.assertEqual(self.spec, self.plan(self.en + 'Use a Markdown table and save as "Review.md".'))

    def test_chinese_alternatives(self):
        for tail in ('将结果以 Markdown 表格保存为“表.md”。', '把核对结果整理成 Markdown 表格，保存为“表.md”。',
                     '将结果保存为“表.md”，使用 Markdown 表格。'):
            spec = self.plan(self.zh + tail)
            self.assertIs(spec['table77'], True)
            self.assertEqual(self.generate('008', '08', spec).splitlines()[-1], '| 结论 | 不一致 |')

    def test_extension_alone_is_plain(self):
        spec = self.plan(self.en + 'Save as "Markdown table.md".')
        self.assertNotIn('table77', spec)
        self.assertEqual(self.generate('007', '007', spec), 'Match\nW_1.md｜007\nEast.txt｜007')

    def test_no_table_in_txt(self):
        self.deny(self.en + 'Save as "Review.txt" using a Markdown table.',
                  self.zh + '将结果以 Markdown 表格保存为“表.txt”。')

    def test_no_csv_or_second_destination(self):
        self.deny(self.en + 'Save the result as a Markdown table in "Review.csv".',
                  self.zh + '将结果以 Markdown 表格保存为“表.md”和“副本.md”。')

    def test_no_mixed_requests(self):
        self.deny(self.en + 'Save as "Review.md" using a Markdown table and send it.',
                  self.zh + '将结果以 Markdown 表格保存为“表.md”，然后删除原件。')

    def test_no_conditions_or_examples(self):
        self.deny(self.en + 'If so, save the result as a Markdown table in "Review.md".',
                  self.zh + '例如将结果以 Markdown 表格保存为“表.md”。')

    def test_no_unsigned_action(self):
        self.deny(self.en + 'Do not save the result as a Markdown table in "Review.md".',
                  self.zh + '请不要将结果以 Markdown 表格保存为“表.md”。')

    def test_incomplete_goal(self):
        self.deny(self.en + 'Save as a Markdown table.', self.zh + '将结果以 Markdown 表格保存。')

    def test_dimension(self):
        self.assertRaises(ValueError, table77.render, self.spec, [['1']])
        self.assertRaises(ValueError, table77.render, self.spec, [['x', 'y'], ['x']])

    def test_stored_format_is_boolean(self):
        for change in (0, 1, False, 'true', None):
            self.assertRaises(Missing, self.generate, 'A', 'B', dict(self.spec, table77=change))

    def test_not_a_read_only_layout(self):
        spec = self.spec.copy()
        del spec['report66']
        self.assertRaises(Missing, self.generate, 'x', 'y', spec)

    def test_not_a_default_for_inline_bars(self):
        plain = self.plan(self.en + 'Save as "Review.md".')
        self.assertRaises(Missing, self.generate, 'foo|bar', 'x', plain)

    def test_escaped_separator_is_data(self):
        actual = self.generate('a|b', 'a｜b')
        self.assertIn('a&#124;b', actual)
        self.assertIn('a｜b', actual)
        self.assertEqual([r.count('|') for r in actual.splitlines()], [3]*5)
        self.assertTrue(actual.endswith('| Result | Mismatch |'))
        table77.validate(self.spec, actual)

    def test_column_order_and_raw_values(self):
        actual = self.generate('007', '7')
        self.assertEqual(actual, '| File | Badge |\n| --- | --- |\n| W&#95;1.md | 007 |\n'
                                 '| East.txt | 7 |\n| Result | Mismatch |')
        table77.validate(self.spec, actual)

    def test_preserve_escaped_text(self):
        actual = self.generate('&#124;', '|')
        self.assertIn('&#38;&#35;124;', actual)
        self.assertIn('Mismatch', actual)
        table77.validate(self.spec, actual)

    def test_spaces(self):
        actual = self.generate('South  Pier', 'South Pier')
        self.assertIn('South &#160;Pier', actual)
        self.assertIn('Mismatch', actual)
        table77.validate(self.spec, actual)

    def test_prevent_links_and_images(self):
        actual = self.generate('![x](www.example.test)', 'Team@example.test')
        self.assertFalse(any(token in actual for token in ('![', '](', 'www.', '@')))
        table77.validate(self.spec, actual)

    def test_no_active_markup(self):
        actual = self.generate('<img src=x>', '*raw*~tag~')
        self.assertFalse(set('<>*~') & set(actual))
        table77.validate(self.spec, actual)

    def test_no_delimiter_or_hidden_character(self):
        for text in ('', 'a\nb', 'a\rb', 'with\ttab', '\u200bhidden', 'suffix ', ' prefix'):
            self.assertRaises(ValueError, table77.cell, text)

    def test_reject_oversized(self):
        self.assertRaises(ValueError, table77.render, self.spec, [['<'*1200], ['Ok']])

    def test_reject_rewritten_verdict(self):
        actual = self.generate('A', 'a')
        self.assertRaises(ValueError, table77.validate, self.spec, actual.replace('Mismatch', 'Match'))

    def test_reject_reordered_rows(self):
        lines = self.generate('A', 'B').splitlines()
        lines[2], lines[3] = lines[3], lines[2]
        self.assertRaises(ValueError, table77.validate, self.spec, '\n'.join(lines))

    def test_reject_modified_structure(self):
        actual = self.generate('A', 'B')
        for other in (actual + '\n', actual.replace('Badge', 'Gates'), actual.replace('---', ':--'),
                      actual.replace(' | B |', ' | A | B |'), actual.replace('&#95;', '_')):
            self.assertRaises(ValueError, table77.validate, self.spec, other)
