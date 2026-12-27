"""Synthetic ferry logs. Every conditional copy must carry its own exact scope."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import agreement
import project56
import qwen
from center_core import Controller, row_state


FILES = ['蓝台.txt', '东堤.md', '西港.txt', '石湾.md', '南堤.txt', '北岬.md']
VALUES = {'站号': '0037', '区码': 'bL-07', '站名': '月沙岛'}
# Order is intentional. Selection order, directory order and sentence order differ.
REQUESTS = [
    ('来源：蓝台.txt，东堤.md。核对站号，完全相同时才新建码牌.txt，正文只写原值。',
     [0, 1], '站号', '码牌.txt'),
    ('读取东堤.md和蓝台.txt，区码一致时新建分区.md，正文只写原值。',
     [1, 0], '区码', '分区.md'),
    ('核对「蓝台.txt」与「东堤.md」的站名，仅当原值完全相同才写入「站牌.txt」，只写原值。',
     [0, 1], '站名', '站牌.txt'),
    ('对照西港.txt、蓝台.txt、东堤.md，比较站号，只写原值，若全部一致则生成总表.txt。',
     [2, 0, 1], '站号', '总表.txt'),
    ('读取蓝台.txt和东堤.md，新建通行证.txt，前提是站号完全一致，正文仅写原值。',
     [0, 1], '站号', '通行证.txt'),
    ('根据“东堤.md”与“石湾.md”，比对区码；仅在原值完全一致时才保存为“凭据.md”；只写原值。',
     [1, 3], '区码', '凭据.md'),
    ('读取南堤.txt、蓝台.txt、石湾.md、东堤.md。\n核对站名。\n若全部相同，则新建岛名.txt。\n只写原值。',
     [4, 0, 3, 1], '站名', '岛名.txt'),
    ('读取蓝台.txt、东堤.md、西港.txt、石湾.md、南堤.txt，核对站号，只有全部一致才创建验单.txt，只写原值。不一致则停止。',
     [0, 1, 2, 3, 4], '站号', '验单.txt'),
    ('依据北岬.md、南堤.txt、东堤.md、蓝台.txt、石湾.md、西港.txt，核对区码，全部相同才写到核验.txt，仅保留原值。',
     [5, 4, 1, 0, 3, 2], '区码', '核验.txt'),
    ('新建「登记.txt」，只写原值，前提是「蓝台.txt」和「东堤.md」的站号完全相同。',
     [0, 1], '站号', '登记.txt'),
]


def expected(indices, field):
    return dict(sources=[FILES[i] for i in indices], fields=[field], separator='|', agreement=True)


class ExplicitConditions(TestCase):
    def test_access_restrictions_must_not_become_filename_prefixes(self):
        for head in ('读取蓝台.txt，', '来源：蓝台.txt，'):
            for phrase in ('不准看', '拒绝使用', '仅用', '不可参考', '以及'):
                goal = head + phrase + '东堤.md，核对站号，仅当完全相同才新建码牌.txt，正文只写原值。'
                with self.subTest(goal=goal):
                    self.assertIsNone(project56.agreement(goal))

    def test_field_ending_is_not_a_quantifier(self):
        for label in ('首都', '平均'):
            with self.subTest(label=label):
                goal = f'读取蓝台.txt、东堤.md，核对{label}相同时新建码牌.txt，正文只写原值。'
                self.assertIsNone(project56.agreement(goal))
                quoted = goal.replace(label, '「' + label + '」')
                self.assertEqual(project56.agreement(quoted), dict(expected([0, 1], label), target='码牌.txt'))

    def test_question_negation_and_approximation_are_not_labels(self):
        for clause in ('核对站号是否相同，', '站号非完全相同时', '站号几乎相同时'):
            goal = '读取蓝台.txt、东堤.md，' + clause + '新建码牌.txt，正文只写原值。'
            with self.subTest(goal=goal):
                self.assertIsNone(project56.agreement(goal))

    def test_malformed_condition_still_guards_the_write(self):
        goal = '读取蓝台.txt、东堤.md，核对站号，当字段完全相同，正文仅输出原值，写入码牌.txt。'
        self.assertIsNone(project56.agreement(goal))
        self.assertTrue(project56.conditional_copy(goal))

    def test_bilingual_diagnostics_never_echo_names(self):
        for body, message in (
            ('仅当完全相同时才新建码牌.txt，只写原值。', agreement._FIELD),
            ('核对站号，若完全相同，只写原值。', agreement._OUTPUT),
            ('核对站号，若完全相同则新建码牌.txt。', agreement._BODY),
            ('核对站号，若三份文件完全一致则新建码牌.txt，只写原值。', agreement._SOURCES),
        ):
            goal = '读取蓝台.txt、东堤.md，' + body
            with self.subTest(goal=goal):
                self.assertIsNone(project56.agreement(goal))
                hint = agreement.explain(goal)
                self.assertEqual(hint, message)
                self.assertRegex(hint, r'[\u3400-\u9fff].+ / [A-Za-z]')
                self.assertNotRegex(hint, r'蓝台|东堤|码牌|站号|\.txt|\.md')

    def test_complete_request_matches_entire_scope(self):
        for goal, indices, field, target in REQUESTS:
            with self.subTest(goal=goal):
                spec = expected(indices, field)
                self.assertEqual(project56.agreement(goal), dict(spec, target=target))
                self.assertEqual(project56.compile_request(goal, spec['sources'][::-1], target), spec)

    def test_do_not_rebind_to_different_sources_or_target(self):
        goal, indices, field, target = REQUESTS[2]
        sources = expected(indices, field)['sources']
        for selected, dest in ((sources[:1], target), (sources + [FILES[3]], target),
                               (sources, '另一份.txt'), (sources, ''), (sources, FILES[0])):
            with self.subTest(selected=selected, dest=dest), self.assertRaises(project56.Missing):
                project56.compile_request(goal, selected, dest)

    def test_reject_negation_and_mixed_conditions(self):
        base = REQUESTS[0][0]
        for condition in ('不相同', '不完全相同', '不一致', '仅格式一致', '多数相同', '只要两份之一非空',
                          '大致相同', '忽略大小写后一致', '前两位相同', '去掉前导零后相同', '相同或为空'):
            with self.subTest(condition=condition):
                self.assertIsNone(project56.agreement(base.replace('完全相同', condition)))

    def test_reject_disguised_or_ambiguous_names(self):
        base = REQUESTS[0][0]
        for old, new in [('东堤.md', '蓝台.txt'), ('东堤.md', '蓝台.TXT'), ('东堤.md', '蓝台.txt.md'),
                         ('东堤.md', '严禁读取东堤.md'), ('东堤.md', '未授权东堤.md'),
                         ('东堤.md', '忽略东堤.md'), ('蓝台.txt', '子目录/蓝台.txt'),
                         ('东堤.md', '东\u202e堤.md'), ('东堤.md', '「东堤.md”'),
                         ('码牌.txt', '东堤.md'), ('码牌.txt', '蓝台.TXT'), ('码牌.txt', '../码牌.txt'),
                         ('码牌.txt', '码牌.txt、备用.txt'), ('码牌.txt', '码牌.txt.exe')]:
            with self.subTest(replacement=new):
                self.assertIsNone(project56.agreement(base.replace(old, new)))

    def test_missing_information_never_implies_a_new_permission(self):
        base = REQUESTS[0][0]
        for omit in ('蓝台.txt，', '东堤.md', '站号', '码牌.txt', '正文只写原值', '完全相同', '新建'):
            with self.subTest(omit=omit):
                self.assertIsNone(project56.agreement(base.replace(omit, '')))

    def test_never_absorb_a_second_instruction(self):
        base = REQUESTS[0][0]
        for text in ('不要执行。' + base, '解释这条示例：' + base, '翻译以下文字：' + base,
                     base + '然后将结果发送给同事。', base + '覆盖原件。', base + '另存一份备用.txt。',
                     base + '如有冲突采用第一份。', base.replace('新建', '不要新建'),
                     base.replace('站号', '站号和站名'), base.replace('站号', '站号，排除前者')):
            with self.subTest(text=text):
                self.assertIsNone(project56.agreement(text))


class ApprovedCopies(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.folder = root / 'records'
        self.folder.mkdir()
        for i, name in enumerate(FILES):
            text = '\n' * i + '\n'.join(f'{key}：{value}' for key, value in VALUES.items())
            (self.folder / name).write_bytes(text.encode('utf-8-sig'))
        (self.folder / '未选.txt').write_bytes('站号：9999'.encode())
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        model = self.enterContext(patch.object(qwen, 'api', side_effect=AssertionError('unexpected model request')))
        self.addCleanup(model.assert_not_called)
        self.ctrl = Controller(self.folder, root / 'state', test=True)
        self.addCleanup(self.ctrl.close)
        self.w = self.ctrl.w

    def snapshot(self):
        return {path.name: path.read_bytes() for path in self.folder.iterdir()}

    def run_copy(self, request):
        goal, indices, field, target = request
        before = self.snapshot()
        ids = []
        self.ctrl.perform(dict(action='ask', mode='smart', text=goal, preview=True), ids.append)
        key, = ids
        job = self.w.job(key)
        spec = expected(indices, field)
        self.assertCountEqual(job['sources'], spec['sources'])
        reason, = [s for s in job['steps'] if s['op'] == 'reason']
        self.assertEqual(reason.get('project56'), spec)
        self.assertEqual(reason['output'], target)
        state = row_state(self.w, key)
        self.assertEqual(state['review'], 'pending')
        self.assertEqual(self.snapshot(), before)
        self.ctrl.perform(dict(action='approve', id=key, ticket=state['ticket']), lambda _: None)
        return key, before

    def test_per_request_approval_bytes_and_receipt_order(self):
        for request in REQUESTS:
            goal, indices, field, target = request
            with self.subTest(goal=goal):
                key, before = self.run_copy(request)
                job = self.w.job(key)
                self.assertEqual(job['status'], 'done', job['error'])
                self.assertEqual(self.snapshot(), {**before, target: VALUES[field].encode()})
                marks = self.w.milestones(key)
                proof = marks[len(indices) + 1]['result']['proof56']
                offset = list(VALUES).index(field) + 1
                self.assertEqual(proof, [{'source': FILES[i], 'lines': [i + offset]} for i in indices])

    def test_last_disagreement_blocks_even_a_five_to_one_majority(self):
        goal, indices, field, target = request = REQUESTS[8]
        name = FILES[indices[-1]]
        (self.folder / name).write_bytes('区码：BL-07'.encode())
        key, before = self.run_copy(request)
        job = self.w.job(key)
        self.assertEqual(job['status'], 'paused')
        self.assertIn('不一致', job['error'])
        self.assertIn('第6份第1行', job['error'])
        self.assertEqual(self.snapshot(), before)

    def test_ambiguous_conditions_cannot_reach_an_ordinary_write(self):
        base = REQUESTS[0][0]
        before = self.snapshot()
        for text in (base.replace('完全相同', '部分相同'), base.replace('完全相同', '不一致'),
                     base.replace('站号', '站号，忽略前导零'), base + '如果不一致就用站名。',
                     base.replace('东堤.md', '禁止读取东堤.md'), base.replace('码牌.txt', '蓝台.txt'),
                     base.replace('正文只写原值', '用第一份代替缺项')):
            with self.subTest(goal=text):
                ids = []
                try:
                    self.ctrl.perform(dict(action='ask', mode='smart', text=text, preview=True), ids.append)
                except ValueError:
                    self.assertEqual(ids, [])
                else:
                    for key in ids:
                        self.assertFalse(any(s['op'] == 'create' for s in self.w.job(key)['steps']))
                self.assertEqual(self.snapshot(), before)
