"""Scope decisions run before any directory access."""
from unittest import TestCase
from output68 import records, unbound, unnamed_write


class OutputScope(TestCase):
    def test_only_output(self):
        self.assertTrue(unbound('把会议纪要导出到“简报.txt”。'))

    def test_prompt_reference(self):
        for text in ('将上一段整理成“介绍.md”。','Save the text above as "Report.md".',
                     '把这段话存到“说明.txt”。'):
            self.assertTrue(unbound(text))

    def test_unnamed(self):
        self.assertTrue(unnamed_write('帮我写一份文件'))
        self.assertFalse(unnamed_write('请根据工作区材料写一份文件'))

    def test_quoted_name_cannot_supply_source_scope(self):
        self.assertFalse(records('帮我写成“根据材料.md”'))
        self.assertTrue(unbound('保存为「工作区材料.txt」'))

    def test_only_stem_is_not_scope(self):
        self.assertFalse(records('帮我制成工作区材料.md','工作区材料.md'))

    def test_explicit_record_set(self):
        for goal in ('将工作区材料的主题另存为简报.txt。', '按原表顺序写到日报.xlsx','按手头材料查询，写成说明.md',
                     '根据材料生成工作簿', 'Use the workspace to write "Summary.md".'):
            self.assertTrue(records(goal))
            self.assertFalse(unbound(goal))

    def test_separate_names(self):
        self.assertFalse(unbound('根据“起点.txt”归纳并写到“终点.md”。'))

    def test_topic_is_not_evidence(self):
        self.assertFalse(records('帮我写一份关于材料科学的讲稿'))

    def test_prior_output_is_a_source(self):
        self.assertFalse(unbound('根据上一版交付物「清单.md」核对数量。'))

    def test_quoted_body_cannot_supply_scope(self):
        self.assertFalse(records('把“参考工作区材料”写成“提示.txt”。'))
