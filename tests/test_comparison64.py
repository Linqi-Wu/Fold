"""Public synthetic questions. No documents, network, GUI or model needed."""
from unittest import TestCase

from comparison64 import parse
from lookup58 import Unclear


class ComparisonQuestions(TestCase):
    def accepted(self, field, language, *texts, count=2):
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(parse(text, count), (field, language))

    def unsupported(self, *texts):
        for text in texts:
            with self.subTest(text=text):
                self.assertIsNone(parse(text, 2))

    def test_plain_chinese(self):
        self.accepted('工位', 'zh', '工位一致吗？', '工位是否一样？', '请问工位是不是相同的？',
                      '工位相不相同？', '核对一下工位是否相符。', '工位一不一样？')

    def test_explicit_chinese_source_nouns(self):
        self.accepted('组号', 'zh', '这两份资料的组号一致吗？', '核对这些文件里的组号是否都一样。',
                      '两张单据上记录的组号相同吗？', '这两个附件中，组号是否相同？',
                      '两份的组号是否一致？')

    def test_all_records(self):
        self.accepted('保管人', 'zh', '判断三份材料的保管人是否全部一样。', '请检查这3份文档中的保管人是否都相同。',
                      '这些文件的保管人全都一样吗？', '只读。保管人都一致吗？', count=3)

    def test_label_case_and_quotes(self):
        self.accepted('Batch_ID', 'zh', '「Batch_ID」一致吗？', '这些文件里的“Batch_ID”相同吗？',
                      '请帮我检查两个文件中的Batch_ID是否相同。')
        self.accepted('Desk No', 'en', 'Is “Desk No” the same?', 'Do these files have the same "Desk No"?')

    def test_document_like_label(self):
        self.accepted('合同号', 'zh', '合同号一样吗？', '这些文件的合同号是否一致？')
        self.accepted('识别码', 'zh', '这些文件里的识别码是否全部一致？')

    def test_english_simple_questions(self):
        self.accepted('Booth ID', 'en', 'Is the Booth ID the same?', 'Does the Booth ID match?',
                      'Is Booth ID identical across the documents?', 'Is the Booth ID consistent in both files?',
                      'Does the Booth ID in these files match?')

    def test_scope_before_question(self):
        self.accepted('UnitCode', 'en', 'In these files, is the UnitCode the same?',
                      'Across all four documents, is UnitCode identical?', count=4)

    def test_shared_label(self):
        self.accepted('Slot', 'en', 'Do these files have the same Slot?', 'Do the two documents share the same Slot?',
                      'Do both files use the same Slot?', 'Do the attachments show the same value for Slot?')

    def test_english_instruction(self):
        self.accepted('Pass ID', 'en', 'Check whether the Pass ID is identical across these files.',
                      'Please verify that both records have the same Pass ID.',
                      'Could you check if the Pass ID matches in both documents?',
                      'Read only. Confirm whether the Pass ID is the same in these files.')

    def test_no_singularization(self):
        self.accepted('Gate IDs', 'en', 'Do the Gate IDs match?', 'Are Gate IDs all the same?')

    def test_no_claims_or_unrelated_questions(self):
        for prompt in ('两份材料的状态是什么？', '请列出这些文件的状态。', '两份材料的状态一致。',
                       'Who is listed in the reports?', 'Are these two files identical?',
                       '这两份文件一样吗？', 'A project has two files.', '什么是数据一致性？'):
            with self.subTest(prompt=prompt):
                self.assertIsNone(parse(prompt, 1))

    def test_need_selection_for_real_comparison(self):
        for prompt in ('批次一致吗？', '这两个文件的批次是否相同？', 'Does the Batch ID match?',
                       'Do these files have the same Batch ID?'):
            with self.subTest(prompt=prompt), self.assertRaises(Unclear):
                parse(prompt, 1)

    def test_wrong_explicit_count(self):
        for prompt in ('这六份文档的展馆是否相同？', '请核对3个附件的编号是否都一致。',
                       'Is Room identical across three reports?', 'Do the 4 files show the same Room?'):
            with self.subTest(prompt=prompt), self.assertRaises(Unclear):
                parse(prompt, 2)

    def test_both_means_exactly_two(self):
        for prompt in ('两份文件的展馆一样吗？', '这两份的展馆是否一致？',
                       'Do both of the documents use the same ID?', 'Is the ID the same in both?'):
            with self.subTest(prompt=prompt), self.assertRaises(Unclear):
                parse(prompt, 3)

    def test_reject_negation(self):
        self.unsupported('货号不一致吗？', '别比较货号。', '货号是否不相同？', '货号不同吗？',
                         'Do the IDs not match?', 'Is the ID different?', 'Are the IDs never the same?')

    def test_reject_other_operations(self):
        self.unsupported('只有一致才保存新文件。', '核对货号是否一致并发送结果。', '比较后打开合同。',
                         '若已签收，编号一致吗？', '请把收件人名单发出去，再核对货号是否一致。',
                         'If paid, is ID the same?', 'Does ID match and can you email it?',
                         'Save a report if both files have the same number.')

    def test_reject_filtering_and_ordering(self):
        self.unsupported('前两份文件的货号一致吗？', '排除第三份后货号相同吗？', '今天的签收人是否一致？',
                         '那些文件里最新的编号相同吗？', 'Is only the first ID identical?',
                         'Are the IDs the same except in the last document?', 'Do the latest IDs match?')

    def test_reject_format_and_privacy_requests(self):
        self.unsupported('按JSON格式回答，编号相同吗？', '只回复是或否，货号一致吗？', '先隐藏姓名再看货号相同吗？',
                         'Are IDs identical? Use JSON.', 'Do the masked IDs match?',
                         'Tell me if IDs match in a table.')

    def test_reject_normalization_requests(self):
        self.unsupported('忽略大小写后货号相同吗？', '货号是否一样，不看前导零？', '去除空格后编号是否一致？',
                         '统一单位后长度相同吗？', '换算成米后长度相同吗？', '金额四舍五入后一致吗？',
                         'Is the case-insensitive ID the same?', 'Are the IDs identical if we ignore case?',
                         'Do IDs match after trimming spaces?', 'Are the converted weights identical?')

    def test_reject_computation_or_semantic_equivalence(self):
        self.unsupported('件数合计是否一致？', '总和相同吗？', '各单位的平均成本一样吗？', '两份说明意思相同吗？',
                         'Are the totals identical?', 'Is the average weight the same?', 'Are the IDs equivalent?')

    def test_reject_multiple_labels(self):
        self.unsupported('编号和姓名一样吗？', '这些文件的货号、品名相同吗？', '编号或标签相符吗？',
                         'Are ID and Group identical?', 'Do ID or zone match?', 'Are ID, Group the same?')

    def test_no_file_name_inference(self):
        self.unsupported('「白杨.md」和「长坡.txt」的货号一致吗？', 'Do April.md and May.md have the same ID?',
                         'Is ID the same across /tmp and local.txt?')

    def test_invalid_input(self):
        for body in (None, 7, '', '\t', '编号\n相同吗？', '编号\x00相同吗？', '甲'*480 + '一致吗？'):
            with self.subTest(body=body):
                self.assertIsNone(parse(body, 2))
        for count in (True, False, None, '2', -1, 0, 7):
            with self.subTest(count=count):
                self.assertIsNone(parse('编号一致吗？', count))
