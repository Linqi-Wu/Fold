"""Public synthetic prompts, no filesystem discovery or model calls."""
import unittest

import request61


class Requests(unittest.TestCase):
    def check(self, expected, *requests):
        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(request61.classify(request), expected)

    def test_greetings(self):
        self.check('chat', '你好！', '你能做什么？', '  HELLO! ', 'How are you?')

    def test_knowledge(self):
        self.check('chat', '请用简单的语言解释一下什么是相对湿度，给我举个例子。',
                   '库存周转率和库存覆盖率有什么区别？', '如何统计文件数量？', '文档的扩展名是什么意思？')

    def test_english_knowledge(self):
        self.check('chat', 'What is a PDF file?', 'Can you explain the difference between a worksheet and a workbook?',
                   'How do I calculate annual interest?', 'Tell me about the history of tea.')

    def test_general_filing_advice(self):
        self.check('chat', '请谈谈整理资料的好习惯。', '平时文档一般怎么分类比较方便？',
                   '团队内部给文件命名有什么原则？', '有什么整理文件的技巧吗？',
                   'Can you give me tips for naming files consistently?',
                   '统一文件命名一般有什么好处？', '整理资料时该注意什么？',
                   '给出三条文件命名的通用建议。')

    def test_hypothetical_names(self):
        self.check('chat', '假如有一份文件叫“天气.md”，后缀一般表示什么？',
                   '假设有个文件名叫「日志.txt」，请解释它的扩展名。',
                   'Suppose a file was named "Ocean.xlsx", what does the extension mean?')

    def test_real_evidence_and_example_in_one_message(self):
        self.check('pick', '“图书.txt”只是示例，请解释我的文件。',
                   'Use “Cloud.md” as an example. What is in my file?',
                   'Explain my report. "Moon.txt" is just an example.',
                   '“Notes.txt” is only an example. Extract the date from my file.')

    def test_filename_examples(self):
        self.check('chat', '比如“笔记.txt”，这个扩展名是什么意思？',
                   '“汇总.xlsx”只是一个例子。请解释文件名和后缀的区别。',
                   'What does the extension mean in the example filename "dawn.md"?')

    def test_examples_do_not_select_sources(self):
        self.check('pick', '以“清单.txt”为例，先读取工作区的文件再做一份摘要。',
                   'Read a file, for example "notes.txt", and summarize it.')

    def test_body_prose(self):
        self.check('chat', 'Translate the following: Please read the attached invoice.',
                   '润色以下文字：请大家查阅附件。', 'Polish this: Would you review the report?')
        self.check('chat', '请将以下文字改写得礼貌一些：今晚请早点到。',
                   '把“尽快给我答复”翻译成英文。', '润色这段正文：我们已经收到材料，稍后处理。',
                   'Translate “明天到” into English.', 'Rewrite the following paragraph: The report is ready.')

    def test_quoted_data_is_not_an_input_name(self):
        self.check('chat', '请翻译这句话：“读取清单.txt”。',
                   'Translate this sentence: “Please open the file Rain.docx.”',
                   '只改写以下文字：明天需要一份新文件。')

    def test_actual_documents_are_not_prose(self):
        self.check('auto', '将“原稿.md”翻译成英文。', 'Translate “North.txt” into French.',
                   '把「草案.txt」改写成邮件正文。')

    def test_extra_action_after_body(self):
        self.check('auto', '把“明天开会”翻译成英文，然后发给同事。', '翻译这句话：“周二放假”，然后提交。',
                   'Rewrite “I agree” and send it to the group.', '翻译这句话：“两点集合”，发给小组成员。',
                   'Translate this: “Morning”, send it to the manager.')

    def test_unsent_draft(self):
        self.check('chat', '只帮我草拟一封邀请邮件，不要真的发送。', '给我起草一条通知，不外发。',
                   '请写一封给经理的感谢信，不发送。', 'Draft a short reply, but do not send it.',
                   'Compose an email to my team without sending it.')

    def test_positive_delivery(self):
        self.check('auto', '草拟邮件并发给同事。', '起草通知，不要发送，再提交审批。',
                   '起草通知，不要禁止发送。', 'Draft an email and send it to the team.',
                   'Draft a reply. Do not send it, but upload it to the website.')

    def test_knowledge_with_actions(self):
        self.check('auto', '先解释原理再执行脚本。', '如何计算利息？然后新建「利息.txt」。',
                   'Explain time zones, then delete the original.', '请问什么是延期付款？再支付尾款。')

    def test_no_access_pure_chat(self):
        self.check('chat', '不要读任何文件，只解释什么是加权平均。',
                   '不使用工作区，帮我草拟一则活动通知，别发送。',
                   'Do not open any files. Explain how tides work.')

    def test_nonspecific_reference(self):
        self.check('pick', '某份材料里的联络人是谁？', '查查那份文档写了什么。', '根据其中一份文件找到价格。',
                   '把某个文件做个摘要。', '请总结文件。', '找出第二份资料的标题。')

    def test_only_this_candidate(self):
        self.check('single', '不用上传，只想知道这份资料的主题。', '检查这个文档的内容。',
                   '根据这份文件新建「提要.md」。', 'What does this document say?', 'Summarize this file.')

    def test_references_to_earlier_sources(self):
        self.check('pick', '根据刚才那几份材料，列出编号。', '上次的文件还有哪些地方不完整？',
                   '把之前看的那份资料再解释一下。', 'Use the same sources again.',
                   'Summarize the document I shared yesterday.')

    def test_relative_clause_history(self):
        self.check('pick', 'Explain the files that I previously opened.',
                   'Who signed the documents we just reviewed?', 'What is in the files we just checked?')

    def test_attachment_must_be_selected(self):
        self.check('pick', '根据这个附件写一封回信。', '把所选的文件做个概要。', '请分别提取这两份文件的编号。',
                   'Can you explain the attached file?', 'List IDs from my attachments.')

    def test_count_refers_to_exactly_the_explicit_comparison_inputs(self):
        pair = '读取「晨.txt」和「暮.md」，核对班次，若这两份完全一致才新建「轮值.txt」，只写原值。'
        for marker in ('这两份', '这二份材料', '这2份原件', '这两个文件', '这2个文档'):
            self.check('auto', pair.replace('这两份', marker))
        self.check('auto', pair.replace('和「暮.md」', '、午.txt、暮.md').replace('这两份', '这三份'))
        self.check('pick', pair.replace('这两份', '这三份'), pair.replace('这两份', '这1份'),
                   pair.replace('这两份', '那两份'), pair.replace('这两份', '这几份'),
                   pair.replace('暮.md', '晨.txt'), pair.replace('暮.md', '轮值.txt'),
                   pair.replace('和「暮.md」', ''), pair.replace('只写原值', '写入最大值'),
                   pair.replace('这两份完全一致', '这两份和这两个文件完全一致'),
                   pair.replace('若这两份', '若这两份附件'), '核对这两份的班次，相同时才新建「轮值.txt」。')

    def test_count_does_not_supersede_history_or_permission(self):
        pair = '读取「水星.txt」和「金星.md」，核对班次，若这两份一致才新建「轮值.txt」，只写原值。'
        self.check('pick', '这是上次的要求。' + pair, '以前的要求如下。' + pair,
                   pair.replace('这两份', '上轮这两份'), pair.replace('这两份', '我发来的这两份材料'),
                   '不要读任何文件，' + pair, '请先问我是否允许读取。' + pair,
                   '排除「金星.md」。' + pair, '比如，' + pair, pair + '否则请另外创建「补充.txt」。')

    def test_request_without_english_filename(self):
        self.check('pick', 'What does the document say?', 'Could you summarize my report?',
                   'Read a spreadsheet and check the totals.', 'Who is in charge according to the file?')

    def test_english_evidence_question(self):
        self.check('pick', 'Who is listed in the report?', 'What is the arrival time in the document?',
                   'Which supplier is in the invoice?', 'Explain the spreadsheet.')

    def test_restricted_workspace_is_not_explicit_all(self):
        self.check('pick', '不要读取整个工作区，先让我选。', '先不要使用所有工作区文件。',
                   'Only read the first file in the workspace.',
                   'Review every file in the workspace, but omit the last file.')

    def test_restrict_sources(self):
        self.check('pick', '只参考「晨.txt」，不要参考「晚.txt」。', '分析全部工作区材料，跳过第一个文件。',
                   '除了「北岸.txt」以外，其余文件都读。', '读取工作区内所有文件，但排除「旧档.md」。',
                   'Read all files in this workspace except "July.txt".',
                   'Ignore the first file and summarize this document.')

    def test_reading_preconditions(self):
        self.check('pick', '读取「晨.txt」前先问我。', '等我确认后再读这份文件。', '读取前先征求我的同意。',
                   '先问我用哪份材料，再做摘要。', 'Please ask me before reading "West.txt".',
                   'Read this document only after my approval.')

    def test_no_permission_for_real_sources(self):
        self.check('pick', '不要读「南.txt」，只解释大意。', '禁止读取这份资料，先别做摘要。',
                   'Do not open "June.md". What does it say?')

    def test_workspace_wide(self):
        self.check('all', '请参考工作区里的全部材料，概括要点。', '读取工作区所有文件。',
                   '分析整个工作区并生成「汇总.md」。', '工作区的文件逐一核对。')

    def test_workspace_wide_english(self):
        self.check('all', 'Review the entire workspace.', 'Use all workspace documents.',
                   'Read all the files in this workspace.', 'Check every file in the workspace.')

    def test_named_legacy_tasks(self):
        self.check('auto', '仅根据「珊瑚.txt」核对数量。', '读取「场次.txt」的开场时间。',
                   '按照晨光.xlsx统计各组总额。', 'Read “Sunset.txt” and explain the conclusion.',
                   'What does "Maple.txt" say?', '根据上一版交付物「清单.xlsx」核对数量。')

    def test_named_prior_outputs_and_unnamed_prior_outputs(self):
        self.check('auto', '根据上一版输出文件「名册.txt」对照顾客姓名。', '核对上一版新文件「原稿.md」。')
        self.check('pick', '根据上一版输出文件核对日期。', '根据上一版新文件生成「摘要.md」。')

    def test_all_rows_not_all_files(self):
        self.check('auto', '根据工作区的“草案.docx”提取所有记录。', '请核对「明细.xlsx」中的全部条目。',
                   'Read all rows in "June.xlsx".')

    def test_existing_implicit_scope(self):
        self.check('auto', '请新建「目录.xlsx」，结合现有数据整理表格。', '根据材料新建「目录.xlsx」。',
                   '依据工作区材料解释变更。', '根据材料核对覆盖率，只报结论。', '查阅原单，核对总量。')

    def test_output_only(self):
        self.check('auto', '新建「记录.txt」，内容是一首诗。', '给我一份「说明.txt」。',
                   'Create a document named "Letter.txt".', '新建文件「名单.md」。')

    def test_filtering_records(self):
        self.check('auto', '根据材料，排除作废行后统计总额。', '根据材料，若编号相同，取日期最晚的一条。',
                   '根据材料，排除已取消的订单。')

    def test_written_output_preconditions(self):
        self.check('auto', '根据材料新建「小结.md」。若不确定先问我。',
                   '根据材料新建「小结.md」。等我确认后才可生成。',
                   '根据材料新建「小结.md」。不要删除或覆盖原文件。')

    def test_real_side_effects_remain_for_policy(self):
        self.check('auto', '根据材料核对覆盖率，不要替我发送，然后删除原件。', '新建「记录.txt」，然后上传。',
                   '根据材料起草邮件，不用不提交。')

    def test_unclassified(self):
        self.check('auto', '', None, '  ', '组合核算 {}', '视图切换', '解释' * 801)

    def test_no_role_leaks_across_calls(self):
        text = '  Read all files in the workspace.  '
        self.check('all', text)
        self.check('single', '这份报告有多长？')
        self.check('all', text)
        self.assertEqual(text, '  Read all files in the workspace.  ')
