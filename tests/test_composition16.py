"""Offline, synthetic examples of explicit operand and clause composition."""
from itertools import permutations
from unittest import TestCase

import agreement
import project56
import request61


FILES = '《东楼甲.md》与「西楼乙.txt」'
FIELD = '“楼层代号”'
ACTION = '新建「门签.txt」'
BODY = '新文件的正文只写一次原值'
GATE = '只有两份原值逐字相同时'
SPEC = dict(sources=['东楼甲.md','西楼乙.txt'], fields=['楼层代号'],
            target='门签.txt', separator='|', agreement=True)


class ComposedCopy(TestCase):
    def accept(self, goal, **changes):
        self.assertEqual(project56.agreement(goal), dict(SPEC, **changes), goal)
        self.assertEqual(request61.classify(goal), 'auto', goal)

    def refuse(self, goal):
        self.assertIsNone(project56.agreement(goal), goal)
        self.assertTrue(project56.conditional_copy(goal), goal)

    def test_predicate_takes_a_complete_located_field(self):
        for subject in (f'{FILES}这两份原件中的{FIELD}这一栏的原值',
                        f'{FIELD}在{FILES}中记录的值',
                        f'{FIELD}的原始值在{FILES}这两份文件里'):
            for predicate in ('都必须完全一致', '均逐字相同'):
                for join in ('时才', '，才', '时，才'):
                    self.accept(f'只有{subject}{predicate}{join}{ACTION}，只写原值。')

    def test_selection_across_a_clause_boundary(self):
        for join in ('', '，', ', '):
            for subject in (f'从{FILES}这两份文件中{join}分别提取{FIELD}的原值',
                            f'在{FILES}里{join}逐份核对{FIELD}这一项的值'):
                self.accept(f'请{subject}。{GATE}才{ACTION}，只写一次原值。')

    def test_independent_roles_can_precede_their_antecedents(self):
        for order in permutations((f'读取{FILES}', f'逐份核对{FIELD}的原值',
                                   '前提是两份原值完全相同', ACTION, BODY)):
            self.accept('。'.join(order))

    def test_joined_selection_and_output(self):
        for source in (f'读取{FILES}并核对{FIELD}的原值',
                       f'先查看{FILES}再比较{FIELD}这一栏',
                       f'把{FILES}中{FIELD}的原值逐一比对'):
            for body in (BODY, '内容是只写原值', f'正文要求：{FIELD}的原值只写一遍',
                         '新文件中只将原值原样写一次'):
                self.accept(f'{source}。{GATE}才{ACTION}并{body}。')
                self.accept(f'{ACTION}，{body}，但前提是两份原值完全一致。{source}。')

    def test_count_and_literal_preservation(self):
        for n, size in enumerate('二三四五六', 2):
            files = [f'在册 {i}.md' for i in range(n)]
            group = '、'.join(f'「{name}」' for name in files)
            goal = f'仅当「在册摘要」的原值在{group}{size}份文件中逐字相同才{ACTION}，{BODY}。'
            self.accept(goal, sources=files, fields=['在册摘要'])
            self.refuse(goal.replace(size+'份', '一份'))

    def test_incomplete_roles_are_diagnosed_without_authority(self):
        slots = dict(field=f'逐份核对{FIELD}的原值', body=BODY,
                     equality='两份文件里的原值必须完全一致', target='新文件名：「门签.txt」')
        for omitted in slots:
            goal = '。'.join([f'读取{FILES}', '新建文件'] +
                            [v for k,v in slots.items() if k!=omitted])
            self.refuse(goal)
            self.assertEqual(agreement.correction(goal)[1], omitted, goal)

    def test_each_operand_is_consumed_and_constrained(self):
        goal = f'从{FILES}这两份原件中，分别提取{FIELD}的原值。{GATE}才{ACTION}并{BODY}。'
        for original, changes in (
            ('从', ('仅举例从','禁止从','签字后从','可以从第一份或从')),
            ('西楼乙.txt', ('东楼甲.MD','门签.txt','../西楼乙.txt','西楼乙.txt」或「附页.md')),
            ('这两份', ('这三份','这两份中的一份','任意两份','上次的两份')),
            ('分别提取', ('只从第一份提取','不必提取','先签字再提取','提取最后两位')),
            ('的原值。', ('的原值并去重。','和“类别”的原值。','的前两位。')),
            (GATE, ('', '如果两份不相同', '只有两份近似相同时', '如果两份原值是否一致',
                    '只有两份原值经批准且相同时','只有两份原值相同且负责人同意时')),
            (ACTION, ('不要'+ACTION,'新文件名：「门签.txt」','覆盖「门签.txt」',ACTION+'并另建「报告.md」')),
            (BODY, (BODY+'。只抄一次原值','新文件的正文只写两次原值','新文件的正文只写一次“类别”的原值',
                    '新文件中只将原值原样写一次再发给我','正文要求：原值只写一遍并注明日期'))):
            for change in changes:
                with self.subTest(change=change):
                    self.refuse(goal.replace(original,change))

    def test_no_approximation_or_implicit_subject(self):
        for label in ('', '任意一项', '上次的结果', '字段名', '“楼层代号”或“区域”'):
            self.refuse(f'仅当{label}在{FILES}中记录的值完全一致时才{ACTION}，{BODY}。')
        for detail in ('基本', '近似', '去除空格后', '只需其中两份', '是否', '好像'):
            self.refuse(f'只有{FIELD}在{FILES}中记录的值{detail}一致才{ACTION}，{BODY}。')
        for clause in ('只是示例', '先问我', '不要新建', '待确认', '保留其他内容', '不一致也创建'):
            self.refuse(f'读取{FILES}并核对{FIELD}的原值。{clause}。{GATE}才{ACTION}并{BODY}。')
