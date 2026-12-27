"""Portable request contract shared by the two entry points. In-memory examples only."""
from unittest import TestCase

import files84


class ReadRequest(TestCase):
    def setUp(self):
        self.names = ['East.md', 'West.txt']
        self.question = '这两份文件有没有差别？'
        self.payload = ('编号：007\n车次：A'.encode(), '车次：A\n编号：7'.encode())
        self.calls = []

    def reader(self, ordered_names):
        self.calls.append(ordered_names)
        return self.payload

    def reply(self, available=True, **edits):
        message = dict(action='compareFiles84', serial=96, files=self.names, question=self.question)
        message.update(edits)
        return files84.result(message, available=available, read_pair=self.reader)

    def test_counts_exclude_all_field_names_and_values(self):
        self.assertEqual(self.reply(), dict(serial=96, status='summary', checked=2, different=1))
        self.assertEqual(self.calls, [('East.md', 'West.txt')])

    def test_call_order_and_non_ascii_locations(self):
        self.assertEqual(self.reply(question='How do the files differ?'),
                         dict(serial=96, status='diff', checked=2, rows=[
                             dict(field='编号', leftLine=1, rightLine=2, kind='changed')]))
        self.assertEqual(self.calls, [tuple(self.names)])

    def test_call_cannot_substitute_another_selection(self):
        def reader(names):
            self.names.reverse()
            self.calls.append(names)
            return self.payload
        self.reader = reader
        self.reply()
        self.assertEqual(self.calls, [('East.md','West.txt')])

    def test_reordered_bom_and_line_breaks(self):
        self.payload = (b'\xef\xbb\xbfA: 1\r\nB: 2', b'B: 2\rA: 1')
        self.assertEqual(self.reply(question='Are these files different?'),
                         dict(serial=96, status='summary', checked=2, different=0))

    def test_empty_lines_count_toward_positions(self):
        self.payload = (b'\nGate: 08', b'\r\n\r\nGate: 08\rTag: START')
        self.assertEqual(self.reply(question='这两个文件差在哪儿？'),
                         dict(serial=96, status='diff', checked=2, rows=[
                             dict(field='Tag', leftLine=None, rightLine=4, kind='onlyRight')]))

    def test_unavailable_even_if_truthy(self):
        for state in (False, None, 1, 'available'):
            self.assertEqual(self.reply(available=state), dict(serial=96, status='busy'))
        self.assertEqual(self.calls, [])

    def test_duplicate_names_and_unsupported_sources_do_not_read(self):
        for candidate in ('east.MD', 'Doc.pdf', 'Other/Record.txt', '../Record.txt', 'NUL.txt', '双\u200b方.txt'):
            self.assertEqual(self.reply(files=['East.md',candidate]), dict(serial=96, status='invalid'))
        self.assertEqual(self.calls, [])

    def test_third_file_and_single_source_do_not_read(self):
        for sources in ([], ['East.md'], [*self.names, 'Third.txt']):
            self.assertEqual(self.reply(files=sources), dict(serial=96, status='invalid'))
        self.assertEqual(self.calls, [])

    def test_mixed_actions_do_not_read(self):
        for q in ('这两个文件差在哪儿？保存为报告。','Do the files differ? Send a copy.',
                  'Are these files different? Include both values.', 'What changed last week?'):
            self.assertEqual(self.reply(question=q), dict(serial=96, status='question'))
        self.assertEqual(self.calls, [])

    def test_specific_field_never_enters_whole_record_read(self):
        for q in ('这两个文件的编号一致吗？','Do both files have the same ID?'):
            self.assertEqual(self.reply(question=q), dict(serial=96, status='question'))
        self.assertEqual(self.calls, [])

    def test_no_chat_metadata_or_authority_in_request(self):
        for field in ('thread47','root','ticket','approved','mode','target','history','reuse'):
            self.assertEqual(self.reply(**{field:True}), dict(serial=96, status='invalid'))
        self.assertEqual(self.calls, [])

    def test_malformed_input_does_not_authorize(self):
        for q in ('\n' + self.question, self.question + '\r', self.question + '\0', ' '*241, None):
            self.assertEqual(self.reply(question=q), dict(serial=96,status='invalid'))
        self.assertEqual(self.calls, [])

    def test_read_error_omits_failure_details(self):
        def unavailable(names):
            self.calls.append(names)
            raise OSError('Do not expose confidential details')
        self.reader = unavailable
        self.assertEqual(self.reply(), dict(serial=96, status='unavailable'))
        self.assertEqual(self.calls, [tuple(self.names)])

    def test_reject_non_pair_and_partial_data(self):
        for result in (None, (b'A: 1',), (b'A: 1', b'A: 1', b'A: 1'), ('A: 1','A: 1')):
            self.payload = result
            self.assertEqual(self.reply(), dict(serial=96, status='unavailable'))

    def test_invalid_record_returns_no_partial_fields(self):
        for item in (b'', b'\xff', b'ID: 12\nID: 12', b'Other: 12', b'ID: 4\0', b'ID: 4\nplain'):
            self.payload = (b'ID: 3',item)
            self.assertEqual(self.reply(question='这两个文件差在哪儿？'),dict(serial=96,status='records'))

    def test_normalized_line_endings_before_size_check(self):
        left=b'A: 0\r\nB: '+b'x'*992
        self.assertEqual(len(left),1001)
        self.payload = (left,left)
        self.assertEqual(self.reply(),dict(serial=96,status='summary',checked=2,different=0))
        self.payload = (left,left+b'x')
        self.assertEqual(self.reply(),dict(serial=96,status='records'))

    def test_serial_and_reply_are_bound_to_each_call(self):
        self.assertEqual(self.reply(serial=17)['serial'],17)
        self.payload=(b'A: 5',b'A: 5')
        self.assertEqual(self.reply(serial=18),dict(serial=18,status='summary',checked=1,different=0))
        self.assertEqual(self.calls, [tuple(self.names),tuple(self.names)])
