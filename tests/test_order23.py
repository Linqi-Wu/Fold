"""Synthetic conditional copies. A later read cannot authorize an earlier one."""
from unittest import TestCase
from unittest.mock import patch

import agreement
import assist
import binding61
import project56
import qwen
import workspace40


FILES = '「北.txt」和「东.txt」'
CHECK = '核对「站点」'
RULE = '原值完全一致才新建「归档.txt」'
BODY = '，只写原值'
DELAYED = (
    f'如果原值一致，读取{FILES}。{CHECK}。新建「归档.txt」{BODY}。',
    f'如果原值一致，再{CHECK}。来源是{FILES}。新建「归档.txt」{BODY}。',
    f'{CHECK}。{RULE}{BODY}。麻烦你再读取{FILES}。',
    f'{CHECK}。{RULE}{BODY}。请 再查看{FILES}。',
    f'如果原值一致，再查看{FILES}。{CHECK}。新建「归档.txt」{BODY}。',
    f'{CHECK}。{RULE}{BODY}。再读取{FILES}。',
)
UNSUPPORTED = (
    f'签字后再核对{FILES}的「站点」，对得拢就新建「归档.txt」{BODY}。',
    f'核对{FILES}的「站点」，二者逐字吻合才另写「归档.txt」{BODY}。',
)


class OrderAndAuthority(TestCase):
    def test_gate_cannot_control_source_access(self):
        for goal in DELAYED:
            with self.subTest(goal=goal):
                with self.assertRaises(agreement.Unclear):
                    agreement.parse(goal)
                self.assertTrue(project56.conditional_copy(goal))

    def test_review_cannot_move_a_later_read_into_the_draft(self):
        for goal in DELAYED:
            with self.subTest(goal=goal):
                self.assertIsNone(assist.candidate(goal))

    def test_default_body_cannot_complete_a_delayed_read(self):
        with patch.object(qwen, 'profile', dict(mode='builtin')):
            for original in DELAYED:
                goal = original.replace(BODY, '')
                with self.subTest(goal=goal):
                    msg = dict(action='ask', mode='smart', text=goal, preview=False)
                    self.assertEqual(binding61.smart_plan(goal, msg), goal)

    def test_unrecognized_gate_or_destination_verb_blocks_plain_writing(self):
        for goal in UNSUPPORTED:
            with self.subTest(goal=goal):
                self.assertIsNone(project56.agreement(goal))
                self.assertTrue(project56.conditional_copy(goal))

    def test_stop_before_workspace_discovery(self):
        with patch.object(qwen, 'profile', dict(mode='builtin')), \
                patch.object(workspace40, 'validate', side_effect=AssertionError('workspace access')):
            for goal in DELAYED + UNSUPPORTED:
                with self.subTest(goal=goal):
                    with self.assertRaises((binding61.NeedSources, binding61.EditAgreement)):
                        workspace40.select(None, goal, natural=True)

    def test_ordinary_sequence_and_late_declaration_keep_their_roles(self):
        for goal in (f'先读取{FILES}，再{CHECK}。{RULE}{BODY}。',
                     f'{RULE}{BODY}。{CHECK}。来源是{FILES}。'):
            with self.subTest(goal=goal):
                self.assertEqual(agreement.parse(goal), dict(
                    sources=['北.txt', '东.txt'], fields=['站点'], target='归档.txt',
                    separator='|', agreement=True))
