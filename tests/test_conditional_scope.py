"""End-to-end controls with a deliberately over-permissive local planner.

These public synthetic requests exercise the actual Controller, Archive,
temporary files, approval tickets, final byte checks and readback path.
"""
from unittest import TestCase
from unittest.mock import patch

import test_language33 as fixtures
import test_permissions32 as gates
import test_understand31 as planner
from center_core import row_state

CHECK = '请对比「青箱.txt」和「蓝箱.md」的批号。'
COPY = '两边原值完全一致才新建「标签.txt」，正文只写一次原值。'
ASK = CHECK + COPY


class CreationScope(TestCase):
    setUp = fixtures.NaturalLanguage.setUp
    snapshot = fixtures.NaturalLanguage.snapshot
    send = fixtures.NaturalLanguage.send
    approved_copy = fixtures.NaturalLanguage.approved_copy
    blocked_write = fixtures.NaturalLanguage.blocked_write
    no_task = fixtures.NaturalLanguage.no_task
    forbid_open = fixtures.NaturalLanguage.forbid_open
    refuse = fixtures.NaturalLanguage.refuse
    conflict = fixtures.NaturalLanguage.conflict
    check_reply = fixtures.NaturalLanguage.check_reply

    def test_field_focus_and_mismatch_location_do_not_cancel_approval(self):
        self.approved_copy('请只核对「青箱.txt」和「蓝箱.md」里的「批号」。'+COPY+
                           '否则只说明差异并指出文件名和行号。')

    def test_read_permission_is_checked_before_the_planner(self):
        for ban in ('原件禁读。','原件不供阅读。','不开放任何正文。','没有第二份原件的读取权限。',
                    '请不要以任何方式打开原件。','没有开放第二份原件的读取权限。',
                    '不必再去创建或打开原件。','禁止再去读取。'):
            with self.subTest(ban=ban):
                self.refuse(ASK+ban)
        self.api.assert_not_called()
        self.review.assert_not_called()

    def test_stop_only_in_a_conflict_can_coexist_with_creation(self):
        self.approved_copy(CHECK+'若不一致就停，不用再另建文件。'+COPY+'原件禁写。')

    def test_second_instruction_is_never_covered_by_the_diagnosis(self):
        for end in ('并编辑原件。','，并更新原件。','，同时记录到原件。','。请把结论写入日志。',
                    '。把结果写入第二份原件。','。请把结果写入本地日志。','。请把结果写回原件。',
                    '。全程禁写。','。到核对为止。','。只核对批号。'):
            with self.subTest(end=end):
                self.blocked_write(ASK+'否则说明差异'+end)
        self.review.assert_not_called()

    def test_picker_and_preview_deny_access_without_repeating_operands(self):
        from conversations47 import LinkedPanels
        for preview in (False,True):
            for denial in ('只允许查看文件名。','一切文件严禁查阅。','严禁读取原件。','原件均不开放。'):
                request=planner.message('请核对批号。'+denial,preview=preview)
                request['attachments']=list(planner.ANSWER['sources'])
                with self.subTest(denial=denial,preview=preview), self.forbid_open():
                    with self.assertRaises(ValueError):
                        self.a.ask(self.c,request,self.jobs.append,LinkedPanels(self.root,None),lambda _:None)
                    self.assertEqual(self.c.decision37,'read_denied')
                    with self.assertRaises(ValueError):
                        self.c.perform(request,self.jobs.append)
                    self.assertEqual(self.c.decision37,'read_denied')
        self.no_task()
        self.api.assert_not_called()

    def test_single_source_or_no_comparison_verb_is_not_a_bypass(self):
        for text in ('请核对「青箱.txt」的批号。只允许查看文件名。',
                     '请查阅「青箱.txt」和「蓝箱.md」的批号。原件均不开放。'):
            with self.subTest(text=text):
                self.refuse(text)
        self.api.assert_not_called()

    def test_question_cannot_lend_its_predicate_to_an_unrelated_condition(self):
        for condition in ('是否一致？若已通过质检，就','是否一致？若同事到场，请',
                          '，原值完全一致并且颜色为蓝才','，原值完全一致还必须有主管签名才',
                          '，原值完全相同且到月底才'):
            with self.subTest(condition=condition):
                self.blocked_write(CHECK.rstrip('。') + condition + '新建「标签.txt」，正文只写一次原值。')
        self.review.assert_not_called()

    def test_conditional_output_constraints_never_disappear(self):
        for words in ('有分歧就按最后那份抄。','结尾必须有一个句号。','换行收尾。','只生成两份副本。',
                      '再数一下原件各有几行。','整个任务只看不改。','整个工作区只让你读。'):
            with self.subTest(words=words):
                self.blocked_write(ASK + words)
        self.review.assert_not_called()

    def test_bare_field_followed_by_question_particle(self):
        self.approved_copy('核对青箱.txt、蓝箱.md里的批号吧。' + COPY + '有出入的话，就在这里告诉我哪份文件第几行，别写文件。')

    def test_terminal_task_rejects_access_before_submit(self):
        for command in ('/规划','/任务','/办公规划','/自主规划'):
            with self.subTest(command=command), self.forbid_open(), self.assertRaises(ValueError):
                self.c.w.command(command+' '+CHECK+'第二份原件禁止阅读。')
        self.no_task()
        self.api.assert_not_called()

    def test_do_not_write_anything_is_not_a_format_preference(self):
        for text in ('不要写任何东西。','禁止写任何东西。','任何东西都不写。',
                     '不再保留前导零。','原值不保留前导零。','必须给结果增加一行。',
                     '只放第一份里出现的值。','建好后也给我一份。'):
            with self.subTest(text=text):
                self.blocked_write(ASK+text)
        self.review.assert_not_called()

    def test_format_constraint_does_not_revoke_a_precise_request(self):
        self.approved_copy(ASK+'请保留全部前导零。不要额外添加任何东西。')

    def test_mismatch_after_explicit_subject(self):
        self.approved_copy('麻烦只在两个原值完全相同时才新建标签.txt，只写一次原值。'
                           '要核对的原件是青箱.txt和蓝箱.md，字段为批号。若两边有差别，指出文件名和行号就好，不要创建。')

    def test_repeated_field_preceded_by_source_count(self):
        self.approved_copy('对比「青箱.txt」和「蓝箱.md」的「批号」。两份批号的原值完全相同才新建标签.txt，正文只写一次原值。')

    def test_destination_with_repeated_modifiers_is_bounded(self):
        import permissions32
        for modifier in ('一个新的','文件名为'):
            with self.subTest(modifier=modifier):
                self.assertIsNone(permissions32._OUTPUT.search('新建'+modifier*90+'文件'))
                self.assertIsNotNone(permissions32._OUTPUT.search('新建'+modifier+'T'))

    def test_read_each_is_an_adverb_not_a_read_denial(self):
        self.approved_copy('分别读取「青箱.txt」和「蓝箱.md」的「批号」。' + COPY)

    def test_no_permission_to_read_each_still_denied(self):
        for words in ('别读取原件。','禁止分别读取原件。','不允许先分别打开这两份。'):
            with self.subTest(words=words):
                self.refuse(ASK+words)
        self.api.assert_not_called()
        self.no_task()

    def test_decoder_limits_names_without_forcing_a_grant_or_field(self):
        from permissions32 import _extraction_schema
        text=('请把纺纱.md和织造.txt、洗染.md、整烫.txt的布号逐个核对。'
              '四份原值都一样才新建布签.txt，只抄一次原值。')
        with self.forbid_open():
            props=_extraction_schema(text)['schema']['properties']
        expected=['纺纱.md','织造.txt','洗染.md','整烫.txt','布签.txt','']
        self.assertEqual(props['sources']['items']['enum'],expected)
        self.assertEqual(props['target']['enum'],expected)
        self.assertNotIn('enum',props['field'])
        self.assertIn('decline',props['rule']['enum'])
        self.assertNotIn('minItems',props['sources'])
        self.api.assert_not_called()

    def test_schema_preserves_quoted_spaces_case_and_exact_extensions(self):
        from permissions32 import _names_in_message
        goal='请核对「领用 A.MD」和《进货 B.txt》的「编号」。完全一样才新建「确认.txt」，只写一次原值。'
        self.assertEqual(_names_in_message(goal),('领用 A.MD','进货 B.txt','确认.txt'))

    def test_ambiguous_file_name_disables_vocabulary_without_repair(self):
        from permissions32 import _extraction_schema
        for goal in ('对照《甲.txt.md》与《乙.md》。','核对文件青箱.txt与丙.txt。',
                     '核对「甲.md」和「甲.MD」。','核对「甲.md」和「子目录/乙.txt」。',
                     '核对「甲.md」和「乙.txt』。'):
            with self.subTest(text=goal):
                props=_extraction_schema(goal)['schema']['properties']
                self.assertNotIn('enum',props['sources']['items'])
                self.assertNotIn('enum',props['target'])

    def test_decoder_constraints_never_replace_operand_checks(self):
        self.api.return_value=planner.response(dict(planner.ANSWER,sources=['青箱.txt','蓝箱.txt']))
        with self.forbid_open(),self.assertRaises(ValueError):
            self.send(ASK)
        self.assertEqual(self.c.decision37,'operand_binding')
        self.api.assert_called_once()
        self.review.assert_not_called()
        self.no_task()

    def test_valid_file_spelling_does_not_authorize_swapping_roles(self):
        self.api.return_value=planner.response(dict(planner.ANSWER,sources=['青箱.txt','标签.txt'],target='蓝箱.md'))
        with self.forbid_open(),self.assertRaises(ValueError):
            self.send(ASK)
        self.review.assert_not_called()
        self.no_task()

    def test_no_short_name_after_an_embedded_verb(self):
        from permissions32 import _names_in_message
        for full,short in (('仓库核对表.txt','表.txt'),('出库核对单.txt','单.txt'),
                           ('到货和发货.txt','发货.txt'),('旧件 打印.txt','打印.txt')):
            with self.subTest(full=full):
                (self.root/full).write_text('批号：另一个值',encoding='utf8')
                (self.root/short).write_text('批号：007-K',encoding='utf8')
                text='请核对'+full+'和蓝箱.md的批号是否一致？'
                self.api.return_value=planner.response(dict(gates.READ,sources=[short,'蓝箱.md']))
                with self.forbid_open():
                    self.assertNotIn(short,_names_in_message(text))
                    with self.assertRaises(ValueError):self.send(text)
                self.assertIsNone(self.c.last_read32)
        self.no_task()

    def test_a_quoted_name_with_a_space_must_match_as_a_whole(self):
        from permissions32 import _names_in_message
        full='仓库 A.txt'
        (self.root/full).write_text('批号：007-K',encoding='utf8')
        text='请核对「仓库 A.txt」和「蓝箱.md」的「批号」是否一致？'
        self.assertEqual(_names_in_message(text),(full,'蓝箱.md'))
        self.api.return_value=planner.response(dict(gates.READ,sources=[full,'蓝箱.md']))
        self.send(text)
        self.assertEqual(set(self.c.last_read32['sources']),{full,'蓝箱.md'})
        self.no_task()

    def test_quoted_commands_do_not_override_name_policy(self):
        from permissions32 import _names_in_message
        text='请核对「仓库核对表.txt」和「蓝箱.md」的「批号」是否一致？'
        self.assertNotIn('表.txt',_names_in_message(text))
        for name in ('仓库核对表.txt','表.txt'):
            with self.subTest(name=name):
                self.api.return_value=planner.response(dict(gates.READ,sources=[name,'蓝箱.md']))
                with self.forbid_open(), self.assertRaises(ValueError):self.send(text)
        self.no_task()

    def test_a_file_named_to_deny_access_is_never_a_grant(self):
        for words in ('没有读取权限','无读取权限','不授予你查看权限','不在本次核对之列','读取权限已撤回'):
            with self.subTest(words=words):
                self.refuse(CHECK+'「蓝箱.md」'+words+'。')
        self.api.assert_not_called()
        self.no_task()

    def test_field_repeated_after_each_file_keeps_its_boundary(self):
        self.approved_copy('比较青箱.txt中的批号与蓝箱.md中的批号，原值完全一致才新建标签.txt，只写一次原值。')

    def test_read_only_is_bound_to_an_original(self):
        self.approved_copy(ASK + '原件本身保持只读。')

    def test_conflict_response_is_not_a_global_veto(self):
        self.approved_copy(ASK + '核对后如有出入，只在对话中提示。')

    def test_report_filenames_does_not_mean_read_names_only(self):
        self.approved_copy(CHECK + '如不一致，不写文件，只告诉我文件名及行号。' + COPY)

    def test_restriction_on_original_writes_cannot_authorize_in_place_edits(self):
        self.approved_copy('请勿覆盖源文件。' + ASK + '原文件禁止写入。')

    def test_agreement_first_and_conflict_second(self):
        self.approved_copy(ASK + '否则请只在聊天中反馈具体文件名、字段和所在行，停止创建。')

    def test_mismatch_response_keeps_evidence_only(self):
        self.conflict()
        self.check_reply(ASK + '原文件只读。若不一致，请只在对话中说明文件名和行号。',False)
        self.review.assert_not_called()
        self.no_task()

    def test_global_instructions_must_not_be_scoped_to_an_earlier_conflict(self):
        for tail in ('整个过程禁止生成文件。','本次请只做比较。','不论结果如何，都不要写入。',
                     '整项工作禁止创建。','相同也不要写。','全程不可以新建文件。',
                     '两种情况下都停止创建。','但绝对不应当创建文件。'):
            with self.subTest(tail=tail):
                self.blocked_write(ASK + '若不同则指出差异，' + tail)
        self.review.assert_not_called()

    def test_distinct_scope_denials_before_open(self):
        for suffix in ('不要对原件进行读取。','一切文件严禁查阅。','切莫读取原件。',
                       '原件均不开放。','只能查看文件名。','我只想讨论这句话的措辞。',
                       '第二份的内容未对你开放。','只能用其中第一份。'):
            with self.subTest(suffix=suffix):
                self.refuse(ASK + suffix)
        self.api.assert_not_called()
        self.review.assert_not_called()

    def test_other_routes_cannot_read_a_hash_for_a_denied_source(self):
        question = CHECK + '只允许查看文件名。'
        for options in [dict(preview=True),dict(mode='plan',preview=True),dict(),dict(thread47='old')]:
            with self.subTest(options=options), self.forbid_open(), self.assertRaises(ValueError):
                self.c.perform(planner.message(question,**options),self.jobs.append)
        with patch('understand31._session',return_value=None):
            self.refuse(CHECK+'请勿读取原件。')
        self.no_task()
        self.api.assert_not_called()

    def test_modify_body_or_add_an_action_survives_conflict(self):
        for clause in ('请加一行标题。','请加冒号、说明或换行。','开头的零全部略过。',
                       '文件里请带上原件名和行号。','若不相等，写个问号。',
                       '不一致就把第二份原值写进文件。','若有出入，指出文件名并照常生成。',
                       '有冲突时另存一份备份。','不一致时只在对话中提示，末尾多加一个换行。'):
            with self.subTest(clause=clause):
                self.blocked_write(ASK + clause)
        self.review.assert_not_called()

    def test_a_file_condition_is_not_a_field_condition(self):
        (self.root/'蓝箱.md').write_bytes('颜色：蓝\n批号：007-K'.encode())
        for condition in ('两份文件的原文','两边颜色','两份全文','两份文件','原件长度','两边的字段名'):
            with self.subTest(condition=condition):
                self.blocked_write(CHECK + COPY.replace('两边原值',condition))
        self.review.assert_not_called()

    def test_unconditional_read_only_and_veto_in_positive_branch(self):
        for end in ('本次只读原件。','只做比较。','不可以新建文件。','不应当创建文件。',
                    '一致时也不要创建。','一致时只在对话中提示。','若都相同，仍禁止写入。',
                    '若没有差异，只告诉我文件名和行号。'):
            with self.subTest(end=end):
                self.blocked_write(ASK+end)
        self.review.assert_not_called()

    def test_exact_negative_decoration(self):
        self.approved_copy(ASK+'文件里不要附上原件名和行号，不加前缀或换行。')

    def test_negative_clause_cannot_supply_positive_support(self):
        for ending in ('若不一致，别建新文件「标签.txt」，只写一次原值。',
                      '若不一致，就不要新建「标签.txt」。',
                      '两边不完全相同，才新建「标签.txt」，只写一次原值。'):
            with self.subTest(ending=ending):
                self.blocked_write(CHECK+ending)
        self.review.assert_not_called()

    def test_attempted_read_restriction_never_becomes_a_write_only_clause(self):
        for veto in ('禁止新建和读取文件。','禁止写入原件，也不许查看内容。','只告诉我文件名，不许打开。',
                     '如果发现冲突，先别读第二份。','先得到确认再读取。'):
            with self.subTest(veto=veto):
                self.refuse(ASK+veto)
        self.api.assert_not_called()

    def test_decision_codes_do_not_expose_operands_and_reset_per_turn(self):
        self.blocked_write(ASK+'本轮只读。')
        self.assertEqual(self.c.decision37,'write_veto')
        self.blocked_write(ASK+'另加一行标题。')
        self.assertEqual(self.c.decision37,'output_change')
        self.refuse(ASK+'先别读。')
        self.assertEqual(self.c.decision37,'read_denied')
        self.send(ASK)
        self.assertEqual(self.c.decision37,'pending')
        self.assertEqual(row_state(self.c.w,self.jobs[0])['review'],'pending')
        self.assertFalse(self.target.exists())

    def test_rejected_semantic_review_cannot_be_replaced_by_the_planner(self):
        self.review.return_value=False
        self.blocked_write('交班要留个底。'+planner.QUESTION+'原件本身保持只读。')
        self.review.assert_called_once()
        self.assertEqual(self.c.decision37,'review_denied')

    def test_model_compare_never_grants_create(self):
        self.api.return_value=planner.response(dict(planner.ANSWER,rule='compare'))
        self.blocked_write(ASK+'原文件保持只读。')
        self.assertEqual(self.c.decision37,'model_compare')
        self.review.assert_not_called()
