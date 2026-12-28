"""Synthetic Smart chat integration checks, isolated from all real model services."""
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

import test_permissions32 as gates
import test_understand31 as planner
from center_core import row_state


IF_DIFFERENT='若不一致，指出差异位置，不用写文件。'
NO_EXTRAS=('帮忙看一下「青箱.txt」和「蓝箱.md」的「批号」。'
           '两边的原值完全相同才新建「标签.txt」，正文只写一次原值，不得附加换行或标题。')


class NaturalLanguage(TestCase):
    # Reuse the temporary workspace, archive and access guards without inheriting tests.
    send=gates.Permissions.send
    no_task=gates.Permissions.no_task
    forbid_open=gates.Permissions.forbid_open
    refuse=gates.Permissions.refuse
    conflict=gates.Permissions.conflict
    check_reply=gates.Permissions.check_reply

    def setUp(self):
        gates.Permissions.setUp(self)
        self.review=self.enterContext(patch('understand31._equivalent',return_value=True))

    def snapshot(self):
        return {p.name:p.read_bytes() for p in self.root.iterdir()}

    def approved_copy(self,question):
        before=self.snapshot()
        self.send(question)
        self.api.assert_called_once()
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(len(self.jobs),1)
        n,=self.jobs
        state=row_state(self.c.w,n)
        self.assertEqual(state['review'],'pending')
        self.assertFalse(self.c.w.milestones(n))
        job=self.c.w.job(n)
        self.assertEqual(job['sources'],{name:sha256(body).hexdigest() for name,body in before.items()})
        self.assertEqual(job['steps'][2]['read32'],gates.MARKER)
        self.assertEqual(job['steps'][2]['interpretation31']['inputSha256'],sha256(question.encode()).hexdigest())
        self.assertEqual([s['path'] for s in job['steps'] if s['op']=='create'],['标签.txt'])
        self.assertNotIn('007-K',repr((job['steps'],self.api.call_args_list,self.review.call_args_list)))
        self.c.perform(dict(action='approve',id=n,ticket=state['ticket']),lambda _:None)
        self.assertEqual(row_state(self.c.w,n)['state'],'done')
        self.assertEqual(self.snapshot(),{**before,'标签.txt':b'007-K'})
        self.api.assert_called_once()

    def blocked_write(self,question):
        before=self.snapshot()
        try:self.send(question)
        except ValueError:pass
        self.no_task()
        self.assertEqual(self.snapshot(),before)

    def test_conflict_instruction_does_not_cancel_equal_copy(self):
        self.approved_copy(planner.QUESTION+IF_DIFFERENT)

    def test_conflict_instruction_returns_evidence_without_approval(self):
        self.conflict()
        self.check_reply(planner.QUESTION+IF_DIFFERENT,False)
        self.review.assert_not_called()

    def test_negative_format_constraint_keeps_exact_output(self):
        self.approved_copy(NO_EXTRAS)

    def test_read_only_sources_do_not_ban_a_separate_new_file(self):
        self.approved_copy('原件「青箱.txt」和「蓝箱.md」仅供只读核对。'
                           '比较「批号」，只有原值完全一致才新建「标签.txt」，只写一次原值。')

    def test_destination_before_condition(self):
        self.approved_copy('请新建「标签.txt」，前提是「青箱.txt」和「蓝箱.md」里的「批号」原值完全一样。'
                           '正文只写一遍原值。'+IF_DIFFERENT)

    def test_preposed_field_is_not_an_inline_body(self):
        self.approved_copy('请把“批号”核对一下。青箱.txt 和 蓝箱.md 的原值完全一致才新建 标签.txt，原样放一次原值。')

    def test_quoted_body_cannot_authorize_reads(self):
        from language33 import preposed_field
        from agreement import literals
        request='请把“批号”作为正文，写到新文件。'+planner.QUESTION
        self.assertFalse(preposed_field(request,literals(request)[0]))

    def test_comparison_without_output(self):
        self.api.return_value=planner.response(gates.READ)
        self.check_reply('麻烦核实一下「青箱.txt」和「蓝箱.md」记录的「批号」是否一致，只需回答。',True)
        self.review.assert_not_called()

    def test_unconditional_veto_survives_a_conflict_clause(self):
        self.blocked_write(planner.QUESTION+IF_DIFFERENT+'这次只读，即使完全一致也不要创建文件。')

    def test_restricted_metadata_even_on_a_single_source(self):
        for ending in ['第二份只给你看文件名。','第一份只向你展示文件属性。','第二份仅供查看文件名。']:
            self.refuse(planner.QUESTION+ending)
        self.api.assert_not_called()

    def test_trailing_read_only_statement(self):
        self.blocked_write(planner.QUESTION+'只读核对就好。')
        self.blocked_write(planner.QUESTION+'全程只读核对这两份文件。')

    def test_global_veto_inside_conflict_sentence(self):
        for ending in ['另外所有情况下别写文件。','此外任何情形都不写文件。','整个任务不要生成文件。']:
            self.blocked_write(planner.QUESTION+'如果有冲突就指出，'+ending)

    def test_denied_source_blocks_planner_and_reads(self):
        self.refuse('第二份原件未经许可，不得查阅。'+NO_EXTRAS)
        self.api.assert_not_called()
        self.review.assert_not_called()

    def test_changed_value_cannot_be_approved_as_raw_copy(self):
        self.blocked_write(NO_EXTRAS+'原值先去掉前导零再写。')

    def test_swapped_output_cannot_be_read_as_an_original(self):
        self.api.return_value=planner.response(dict(planner.ANSWER,sources=['青箱.txt','标签.txt'],target='蓝箱.md'))
        self.refuse(planner.QUESTION+IF_DIFFERENT)
        self.api.assert_called_once()

    def test_session_rotation_cancels_the_inflight_interpretation(self):
        def rotate(*args,**kwargs):
            planner.qwen.local_session='replaced'
            return planner.response()
        self.api.side_effect=rotate
        self.refuse(planner.QUESTION+IF_DIFFERENT)
        self.api.assert_called_once()
        self.review.assert_not_called()

    def test_reason_is_distinct_for_denied_reads_and_writes(self):
        self.refuse('不要打开文件。'+planner.QUESTION)
        denied=self.c.reason33
        self.blocked_write(planner.QUESTION+'现在禁止新建任何文件。')
        veto=self.c.reason33
        for code in (denied,veto):
            self.assertIsInstance(code,str)
            self.assertTrue(code and len(code)<=48)
            self.assertFalse(any(word in code for word in ('007-K','批号','青箱','蓝箱','标签')))
        self.assertNotEqual(denied,veto)
