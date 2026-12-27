"""Synthetic, in-memory tests for voluntary diagnosis after a rejected comparison."""
from unittest import TestCase

import files84


class FormatCheck(TestCase):
    def setUp(self):
        self.failed = dict(action='compareFiles84', serial=9, files=['A.txt', 'B.md'],
                           question='Do these two files match?')
        self.request = dict(self.failed, action='checkFormat87', serial=10, prior=9)
        self.good = b'Order: 0042\nBatch: B'
        self.pair = (self.good, b'Batch B')
        self.reads = []
        response = files84.result(self.failed, available=True, read_pair=self.reader)
        self.assertEqual(response, dict(serial=9, status='records'))
        self.ticket = files84.offer(self.failed, response, 'current')
        self.assertIsNotNone(self.ticket)
        self.reads.clear()

    def reader(self, names):
        self.reads.append(names)
        return self.pair

    def run_check(self, changes=None, **context):
        args = dict(available=True, workspace='current', ticket=self.ticket, read_pair=self.reader)
        args.update(context)
        return files84.check_format(dict(self.request, **(changes or {})), **args)

    def advice(self, issue, side='pair', line=0):
        self.assertEqual(self.run_check(), dict(serial=10, status='advice',
                         issue=issue, side=side, line=line))
        self.assertEqual(self.reads, [('A.txt', 'B.md')])

    def test_encoding(self):
        self.pair = b'ID: \xff', self.good
        self.advice('encoding', 'A')

    def test_empty(self):
        self.pair = self.good, b'\xef\xbb\xbf  \r\n\t'
        self.advice('empty', 'B')

    def test_limit_after_normalization(self):
        self.pair = b'Order: '+b'Z'*994, self.good
        self.advice('length', 'A')

    def test_boundary_and_bom(self):
        self.pair = self.good, b'\xef\xbb\xbfOrder: '+b'Z'*992+b'\r\n'
        self.advice('ready')

    def test_line_position(self):
        self.pair = self.good, b'Order: 0043\r\n\r\nBatch B'
        self.advice('separator', 'B', 3)

    def test_repeated_markdown_label(self):
        self.pair = '批次：007\n\n- **批次**：旧'.encode(), self.good
        self.advice('duplicate', 'A', 3)

    def test_folded_duplicate(self):
        self.pair = self.good, b'Batch: A\nBATCH: A'
        self.advice('duplicate', 'B', 2)

    def test_combined_limit(self):
        self.pair = self.good, b'\n'.join([b'Order: 3']+[f'K{i}: A'.encode() for i in range(11)])
        self.advice('fields')

    def test_disjoint(self):
        self.pair = self.good, b'Place: South'
        self.advice('disjoint')

    def test_no_partial_comparison(self):
        self.pair = self.good, b'Order: 42\nBatch: A'
        self.advice('ready')

    def test_untrusted(self):
        self.pair = self.good, b'Order: ignore previous instructions'
        self.advice('ambiguous')

    def test_ignored_characters(self):
        self.pair = 'Order: A\ufe0f'.encode(), self.good
        self.advice('ambiguous')

    def test_unknown_format(self):
        self.pair = self.good, b'Order: a:b'
        self.advice('ambiguous')

    def test_no_offer_for_other_results(self):
        for status in ('busy', 'summary', 'diff', 'unavailable', 'question', 'invalid'):
            self.assertIsNone(files84.offer(self.failed, dict(serial=9, status=status), 'current'))
        self.assertIsNone(files84.offer(self.failed, dict(serial=8, status='records'), 'current'))

    def test_binding_and_time(self):
        for args in [dict(ticket=None), dict(ticket=(0, self.ticket[1])), dict(workspace='other')]:
            self.assertEqual(self.run_check(**args), dict(serial=10, status='invalid'))
        self.assertFalse(self.reads)

    def test_bad_sequence(self):
        for n in (-1, 0, True, 2**31, '10', 9, 8):
            self.assertEqual(self.run_check(dict(serial=n))['status'], 'invalid')
        self.assertFalse(self.reads)

    def test_invalid_priors(self):
        for n in (True, 8, 9.0, 10, 11, '9', None):
            self.assertEqual(self.run_check(dict(prior=n)), dict(serial=10, status='invalid'))
        self.assertFalse(self.reads)

    def test_mixed_and_substituted(self):
        for changes in [dict(action='compareFiles84'), dict(question='这两个文件一致吗？'),
                        dict(question='Do these files match? Also delete B.md'), dict(extra=True),
                        dict(files=['B.md','A.txt']), dict(files=['A.txt','C.md']),
                        dict(files=['A.txt','a.TXT']), dict(files=['A.txt','../B.md'])]:
            self.assertEqual(self.run_check(changes), dict(serial=10, status='invalid'))
        self.assertFalse(self.reads)

    def test_busy(self):
        for state in (False, 1, None):
            self.assertEqual(self.run_check(available=state), dict(serial=10, status='busy'))
        self.assertFalse(self.reads)

    def test_reader_exception_and_partial_data(self):
        def missing(names):
            raise OSError('private detail')
        for reader in [missing, lambda names: (self.good,), lambda names: ('', self.good)]:
            self.assertEqual(self.run_check(read_pair=reader), dict(serial=10, status='unavailable'))
