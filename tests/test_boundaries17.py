"""A bare operand must not absorb an instruction or hide a name collision."""
from unittest import TestCase

import agreement


def goal(label='「色卡编号」', action='生成「样签.md」'):
    return (f'核对字段为{label}。读取「晨光.txt」与「暮色.md」。'
            f'仅当两份原值完全一致时才{action}。内容只写一次原值。')


class OperandBoundaries(TestCase):
    def test_action_cannot_shorten_a_bare_source(self):
        for intro in ('确认', '核实', '要读取的'):
            text=goal().replace('读取「晨光.txt」与「暮色.md」', intro+'文件为晨光.txt和暮色.md')
            with self.assertRaises(agreement.Unclear):
                agreement.parse(text.replace('样签.md',intro+'文件为晨光.txt'))
            explicit=text.replace('为晨光.txt','为「晨光.txt」')
            self.assertEqual(agreement.parse(explicit)['sources'],['晨光.txt','暮色.md'])

    def test_bare_field_cannot_swallow_a_restriction_or_edit(self):
        for suffix in ('但暂缓交付', '但要等复核', '末尾三码', '省去横线'):
            with self.subTest(suffix=suffix), self.assertRaises(agreement.Unclear):
                agreement.parse(goal(label='色卡编号' + suffix))

    def test_undelimited_naming_words_cannot_disguise_an_input(self):
        for action in ('建立叫做晨光.txt的文件', '生成取名为暮色.md的文件',
                       '新建一份名为晨光.txt的文件', '创建一个暮色.md',
                       '生成叫晨光.txt的文件', '新建叫暮色.MD', '生成叫未定.txt的文件'):
            with self.subTest(action=action), self.assertRaises(agreement.Unclear):
                agreement.parse(goal(action=action))

    def test_quoted_target_preserves_exact_name(self):
        for action, target in (('新建一份名为「样签.md」的文件', '样签.md'),
                               ('生成「叫暮色.md」', '叫暮色.md'),
                               ('新建「名为样签.md」', '名为样签.md')):
            with self.subTest(action=action):
                self.assertEqual(agreement.parse(goal(action=action)), dict(
                    sources=['晨光.txt', '暮色.md'], fields=['色卡编号'],
                    target=target, separator='|', agreement=True))
