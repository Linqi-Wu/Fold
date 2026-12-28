"""Fresh synthetic requests. A correct-looking model answer grants no authority."""
from unittest import TestCase

import permissions32
import test_language33 as fixture
import test_permissions32 as gates
import test_understand31 as planner


COMPARE = '请核对「青箱.txt」和「蓝箱.md」的「批号」。'
OUTPUT = '原值完全一致才新建「标签.txt」，只写一次原值。'
GOAL = '目标是比较「青箱.txt」和「蓝箱.md」的「批号」。'
REPEATED = '核对「青箱.txt」的“批号”和「蓝箱.md」的“批号”。'
CONDITIONAL = '如果青箱.txt和蓝箱.md的批号完全一致才新建「标签.txt」，只写一次原值。'
SAME = '没有差异就新建「标签.txt」，正文只写一次原值。'


class GroundedOperands(TestCase):
    # Reuse real temporary files, controller, archive and mock positive review.
    # Each approved copy checks pending state, input hash, approved bytes and
    # the original file snapshot. No model process or network is involved.
    setUp = fixture.NaturalLanguage.setUp
    snapshot = fixture.NaturalLanguage.snapshot
    send = fixture.NaturalLanguage.send
    approved_copy = fixture.NaturalLanguage.approved_copy
    blocked_write = fixture.NaturalLanguage.blocked_write
    no_task = fixture.NaturalLanguage.no_task
    forbid_open = fixture.NaturalLanguage.forbid_open
    refuse = fixture.NaturalLanguage.refuse
    check_reply = fixture.NaturalLanguage.check_reply
    conflict = fixture.NaturalLanguage.conflict

    def test_goal_describes_comparison_instead_of_destination(self):
        self.approved_copy(GOAL+OUTPUT)

    def test_conditional_can_introduce_bare_source_list(self):
        self.approved_copy(CONDITIONAL)

    def test_bare_field_after_attribute(self):
        self.approved_copy('逐一对照青箱.txt跟蓝箱.md所列批号。'+OUTPUT)

    def test_bare_field_before_modal(self):
        self.approved_copy('核对「青箱.txt」和「蓝箱.md」中批号须逐字比较。'+OUTPUT)

    def test_repeated_same_label_is_one_field(self):
        self.approved_copy('目标是比较「青箱.txt」的“批号”和「蓝箱.md」的“批号”。'+OUTPUT)

    def test_complete_pair_keeps_its_existing_offline_contract(self):
        self.assertIsNotNone(permissions32.project56.agreement(REPEATED+OUTPUT))
        self.assertFalse(permissions32.handles(planner.message(REPEATED+OUTPUT)))

    def test_per_file_different_labels_stay_on_separate_path(self):
        request='核对「青箱.txt」的“批号”和「蓝箱.md」的“颜色”。'+OUTPUT
        self.assertFalse(permissions32.handles(planner.message(request)))

    def test_named_sources_and_field_are_sufficient_for_read_only(self):
        self.api.return_value=planner.response(gates.READ)
        self.check_reply(COMPARE,True)
        self.review.assert_not_called()

    def test_conflict_from_two_named_sources_needs_no_target(self):
        self.api.return_value=planner.response(gates.READ)
        self.conflict()
        self.check_reply(COMPARE,False)
        self.review.assert_not_called()

    def test_absence_of_difference_is_equality(self):
        self.approved_copy(COMPARE+SAME)

    def test_strict_save_as_and_agreement_share_one_proof(self):
        self.approved_copy(COMPARE[:-1]+'，仅当原值完全相同时，保存为「标签.txt」，只写一遍原值。')

    def test_no_mutation_is_a_protection_not_an_edit(self):
        self.approved_copy('不要修改原件。'+COMPARE+OUTPUT)

    def test_explicit_mutation_cannot_be_hidden_by_protection(self):
        self.refuse('不要修改原件。'+COMPARE+OUTPUT+'然后修改原件。')
        self.api.assert_not_called()

    def test_ambiguous_veto_never_becomes_a_conflict(self):
        for suffix in ('我不同意新建。','有别的要求，不要写。','如果没有差别，也不能写。','并不是没有差异就可以写。'):
            with self.subTest(suffix=suffix):
                self.blocked_write(COMPARE+OUTPUT+suffix)

    def test_paired_delimiters_preserve_exact_operands(self):
        self.approved_copy('核对『青箱.txt』和【蓝箱.md】的【批号】。'+OUTPUT)

    def test_unpaired_operands_cannot_be_grounded(self):
        with self.assertRaises(permissions32.agreement.Unclear):
            permissions32._literals('比较【青箱.txt』和『蓝箱.md】')

    def test_universal_veto_after_conflict(self):
        for ending in ('相符或不相符，都不要新建文件。','如果不相符则说明原因，两种情况都不要新建文件。',
                       '一致、不一致均不写。','相同还是不同，不要创建文件。'):
            with self.subTest(ending=ending):
                self.blocked_write(COMPARE+OUTPUT+ending)

    def test_never_shorten_a_source_or_a_label(self):
        for prefix in ('当','若'):
            self.refuse(prefix+'青箱.txt和蓝箱.md的批号完全一致才新建「标签.txt」，只写一次原值。')
        for prefix in ('出','明'):
            self.refuse('核对青箱.txt和蓝箱.md所列'+prefix+'批号。'+OUTPUT)

    def test_absence_of_difference_can_also_veto_creation(self):
        self.blocked_write(COMPARE+OUTPUT+'但如果没有差异，不要新建文件。')

    def test_no_difference_condition_stops_with_evidence_on_mismatch(self):
        self.conflict()
        self.check_reply(COMPARE+SAME,False)
        self.review.assert_not_called()

    def test_single_separate_copy_is_not_an_additional_operation(self):
        self.approved_copy(COMPARE+'原值完全相同才另建一份新文件「标签.txt」，只写一次原值。')

    def test_explicit_extra_copy_is_not_reduced_to_one(self):
        self.blocked_write(COMPARE+OUTPUT+'还要另建一份新文件。')

    def test_veto_applies_to_entire_request_even_with_repeated_label(self):
        self.blocked_write(REPEATED+OUTPUT+'这次只读，不要新建文件。')

    def test_wrong_destination_never_read_as_source(self):
        self.api.return_value=planner.response(dict(planner.ANSWER,
            sources=['青箱.txt','标签.txt'],target='蓝箱.md'))
        self.refuse(GOAL+OUTPUT)
        self.api.assert_called_once()

    def test_no_suffix_of_longer_source_after_conditional(self):
        self.refuse(CONDITIONAL.replace('如果青箱.txt','如果深青箱.txt'))
        self.api.assert_called_once()

    def test_no_suffix_of_longer_field_after_attribute(self):
        self.refuse('逐一对照青箱.txt跟蓝箱.md所列出货批号。'+OUTPUT)
        self.api.assert_called_once()

    def test_denied_access_precedes_filename_matching(self):
        self.refuse(GOAL+OUTPUT+'第二份只允许查看文件名。')
        self.api.assert_not_called()
        self.review.assert_not_called()
