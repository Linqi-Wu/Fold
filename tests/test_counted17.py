"""Synthetic, text-only routing for fully specified conditional copies."""
from unittest import TestCase

import project56
import request61


TARGET = '新建「结论.txt」'
BODY = '正文只写入原值'
SOURCES = '来源：「甲库.txt」和「乙库.md」'
FIELD = '字段：「批号」'
CONDITION = '条件：这两份原值完全一致'
COUNTED = '这两个文件：「甲库.txt」和「乙库.md」'
VETO = '任一份不一致都不新建'


class CountedRouting(TestCase):
    def accept(self, text, sources=('甲库.txt', '乙库.md')):
        self.assertEqual(project56.agreement(text), dict(
            sources=list(sources), fields=['批号'], target='结论.txt', separator='|', agreement=True), text)
        self.assertEqual(request61.classify(text), 'auto', text)

    def test_write_in_body_does_not_claim_the_next_source(self):
        for sep in ('。', '，', '\n', '\r\n'):
            with self.subTest(separator=sep):
                self.accept(sep.join((TARGET, BODY, SOURCES, FIELD, CONDITION)))
                self.accept(sep.join((BODY, SOURCES, FIELD, CONDITION + '才' + TARGET)))
        self.accept('\n'.join((TARGET, BODY, '来源：', '- 「甲库.txt」', '- 「乙库.md」',
                               FIELD, CONDITION.replace('这两份', '两份'), VETO)))

    def test_each_count_and_one_veto_refer_to_the_same_named_set(self):
        for head in (COUNTED, COUNTED.replace('这两个文件', '这两份文件')):
            for end in ('', '。' + VETO, '。' + VETO.replace('任一份', '任意一份')):
                self.accept('。'.join((head, FIELD, CONDITION + '才' + TARGET, BODY)) + end)
        self.accept('\n'.join((TARGET, BODY, COUNTED.replace('.md', '.MD'), FIELD, CONDITION, VETO)),
                    ('甲库.txt', '乙库.MD'))

    def test_counts_match_every_named_source_and_exclude_the_target(self):
        for size, numeral in enumerate('二三四五六', 2):
            names = [f'库位{i}.TXT' for i in range(size)]
            head = f'这{numeral}份原件：' + '、'.join(f'「{name}」' for name in names)
            rule = CONDITION.replace('这两份', f'这{size}份')
            text = '。'.join((head, FIELD, rule + '才' + TARGET, BODY, VETO))
            self.accept(text, names)
            wrong = text.replace(f'这{size}份', f'这{size+1}份')
            self.assertEqual(request61.classify(wrong), 'pick', wrong)

    def test_literals_and_conflicting_or_unknown_scopes_never_supply_permission(self):
        text = '。'.join((COUNTED, FIELD, CONDITION + '才' + TARGET, BODY))
        for wrong in ('这三个文件', '那两个文件', '这几个文件', '上轮这两个文件', '这两个附件'):
            self.assertEqual(request61.classify(text.replace('这两个文件', wrong)), 'pick', wrong)
        for wrong in ('这三份', '这两份中的一份', '这两份和这两个文件', '其中一份', '这几份'):
            self.assertEqual(request61.classify(text.replace('这两份', wrong)), 'pick', wrong)
        for label in ('这两份', '这两个文件', '这2份代号'):
            literal = text.replace('批号', label)
            self.assertEqual(request61.classify(literal), 'pick', literal)
        for bad in (text.replace('乙库.md', '甲库.TXT'), text.replace('乙库.md', '结论.txt'),
                    text.replace(CONDITION, '条件：这两份原值大致一致'), text.replace(BODY, '只写最大值'),
                    text.replace(TARGET, '覆盖「结论.txt」'), text.replace(CONDITION + '才', '')):
            self.assertEqual(request61.classify(bad), 'pick', bad)

    def test_repeat_does_not_override_access_limits_or_expand_a_veto(self):
        text = '\n'.join((TARGET, BODY, COUNTED, FIELD, CONDITION))
        for extra in ('不要读取「乙库.md」', '读取前先问我', '只读任一份', '任一份不一致也新建', '仅为示例',
                      VETO + '。' + VETO, VETO + '。也写入「副本.md」', '上次的' + VETO):
            self.assertEqual(request61.classify(text + '。' + extra), 'pick', extra)
