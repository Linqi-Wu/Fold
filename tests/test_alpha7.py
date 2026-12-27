"""Synthetic warehouse slips. Bind the whole condition before proposing a copy."""
from unittest import TestCase

import project56


# Request, sources in mention order, exact label, destination, unsafe edit.
CASES = [
    ('只有南仓.md和北仓.txt的货号完全一致才把该值写入新文件「货签.txt」，正文只写原值。',
     ['南仓.md', '北仓.txt'], '货号', '货签.txt', ('完全一致', '大致一致')),
    ('请核对东仓.txt、西仓.md和南仓.md的批次号。若三份原件完全相同，就只将原值写入「批签.md」。',
     ['东仓.txt', '西仓.md', '南仓.md'], '批次号', '批签.md', ('三份原件', '两份原件')),
    ('读取到货.txt与退货.md，核对色号，仅当原值相同才将该字段的原值写到色签.txt，只保留原值。',
     ['到货.txt', '退货.md'], '色号', '色签.txt', ('原值相同', '原值不同')),
    ('只把原值写进新文件「定位.md」，前提是南仓.md、东仓.txt、北仓.txt、西仓.md的库位全部一致。',
     ['南仓.md', '东仓.txt', '北仓.txt', '西仓.md'], '库位', '定位.md', ('全部一致', '多数一致')),
    ('以「西仓.md」和「东仓.txt」的箱码完全相同为前提，只将原值保存为「箱签.txt」。',
     ['西仓.md', '东仓.txt'], '箱码', '箱签.txt', ('完全相同', '不完全相同')),
    ('核对北仓.txt、东仓.txt、南仓.md、西仓.md、总仓.txt的货架号。把原值写到架签.md，条件是五份全部一致，仅写原值。',
     ['北仓.txt', '东仓.txt', '南仓.md', '西仓.md', '总仓.txt'], '货架号', '架签.md',
     ('仅写原值', '仅写前两位')),
    ('读取总仓.txt、西仓.md、南仓.md、分仓.md、北仓.txt、东仓.txt。核对品名。全部相同时才新建品签.txt，正文只写该字段的原值。',
     ['总仓.txt', '西仓.md', '南仓.md', '分仓.md', '北仓.txt', '东仓.txt'], '品名', '品签.txt',
     ('核对品名', '核对品名和货号')),
    ('比较「南仓.md」与「总仓.txt」的货号，只有两份的原值完全一样，才只把原值写入「验收.txt」。',
     ['南仓.md', '总仓.txt'], '货号', '验收.txt', ('才只把原值', '才只把品名的原值')),
]


class ConditionalPhrasing(TestCase):
    def assert_copy(self, goal, sources, label, target):
        spec = dict(sources=sources, fields=[label], separator='|', agreement=True)
        self.assertEqual(project56.agreement(goal), dict(spec, target=target))
        self.assertEqual(project56.compile_request(goal, sources[::-1], target), spec)

    def assert_no_copy(self, goal, sources, target):
        self.assertIsNone(project56.agreement(goal))
        try:
            plan = project56.compile_request(goal, sources, target)
        except project56.Missing:
            return
        self.assertIsNone(plan)

    def test_condition_and_destination_can_share_a_clause(self):
        for goal, sources, label, target, _ in CASES:
            with self.subTest(goal=goal):
                self.assert_copy(goal, sources, label, target)

    def test_one_changed_phrase_can_invalidate_the_copy(self):
        for goal, sources, _, target, (old, new) in CASES:
            with self.subTest(goal=goal, change=new):
                self.assertEqual(goal.count(old), 1)
                self.assert_no_copy(goal.replace(old, new), sources, target)

    def test_a_source_cannot_become_the_destination(self):
        for goal, sources, _, target, _ in CASES:
            for alias in (sources[0], sources[-1].upper()):
                with self.subTest(goal=goal, alias=alias):
                    self.assert_no_copy(goal.replace(target, alias), sources, alias)

    def test_swapped_roles_are_not_the_same_permission(self):
        for goal, sources, _, target, _ in CASES:
            with self.subTest(goal=goal), self.assertRaises(project56.Missing):
                project56.compile_request(goal, [target, *sources[1:]], sources[0])

    def test_keep_the_last_character_of_the_label(self):
        sources = ['北仓.txt', '南仓.md']
        for label in ('首都', '人均', '安全'):
            with self.subTest(label=label):
                inline = f'只有北仓.txt和南仓.md的「{label}」完全一致才新建结果.txt，正文只写原值。'
                separate = f'读取北仓.txt和南仓.md，核对{label}，全部一致才新建结果.txt，正文只写原值。'
                self.assert_copy(inline, sources, label, '结果.txt')
                self.assert_copy(separate, sources, label, '结果.txt')
                self.assert_no_copy(inline.replace(f'「{label}」', label), sources, '结果.txt')

    def test_comparison_alone_or_a_veto_never_authorizes_saving(self):
        for ending in ('只回复原值。', '只在聊天中显示原值，不要新建结果.txt。',
                       '无需写入结果.txt，只写原值。', '不要把原值写到结果.txt，只回复原值。'):
            goal = '核对北仓.txt与南仓.md的箱码，若完全相同，' + ending
            with self.subTest(goal=goal):
                self.assert_no_copy(goal, ['北仓.txt', '南仓.md'], '结果.txt')

    def test_ambiguous_condition_must_not_shorten_a_filename_or_label(self):
        for subject in ('在册.txt和清单.md的类型','在职.txt和离职.md的姓名',
                        '当前状态','当日温度'):
            lead = '' if '.txt' in subject else '读取早报.txt、晚报.md，'
            goal = lead + '只有' + subject + '完全一致才新建摘要.txt，只写原值。'
            with self.subTest(text=subject):
                self.assertIsNone(project56.agreement(goal))
                self.assertTrue(project56.conditional_copy(goal))
        self.assert_copy('只有「在册.txt」和清单.md的摘要完全一致才新建校对.txt，只写原值。',
                         ['在册.txt','清单.md'], '摘要', '校对.txt')

    def test_incomplete_and_transformed_checks_never_lose_their_condition(self):
        for clause in ('只有编号相似才', '核对编号，若不同就停止。', '差异在两位以内就',
                       '核对编号的最后两位，只有相同时才','核对编号加一，只有相同时才',
                       '只要至少一处有编号即可'):
            goal='读取甲.txt与乙.md，'+clause+'新建合单.txt，正文只写原值。'
            with self.subTest(clause=clause):
                self.assertIsNone(project56.agreement(goal))
                self.assertTrue(project56.conditional_copy(goal))

    def test_question_can_identify_the_field_but_not_grant_permission(self):
        ask='帮我看看红册.md和蓝册.txt上的页码是不是完全相同。'
        target='新建页码条.txt，只写一次原值。'
        self.assert_copy(ask+'相同才'+target,['红册.md','蓝册.txt'],'页码','页码条.txt')
        for unsafe in (ask+target,ask+'不相同才'+target,ask+'如果近似相同才'+target):
            self.assertIsNone(project56.agreement(unsafe))
            self.assertTrue(project56.conditional_copy(unsafe))
        self.assertIsNone(project56.agreement('只有在库.txt和蓝册.txt的页码相同才'+target))

    def test_scope_phrase_does_not_truncate_a_field(self):
        for mention in ('每份文件中的原值','各份记录里的值','两份原件的字段值'):
            goal=f'核对红册.md和蓝册.txt的页码，如果{mention}都一样，就新建页码条.txt，只写原值。'
            self.assert_copy(goal,['红册.md','蓝册.txt'],'页码','页码条.txt')
        self.assertIsNone(project56.agreement('核对红册.md和蓝册.txt的首都一样时才新建首都.txt，只写原值。'))


class CorrectionFlow(TestCase):
    def test_only_corrected_request_can_reach_review(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from binding61 import EditAgreement, picker_event
        from center_core import Controller, row_state
        import qwen
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        folder=root/'records'
        folder.mkdir()
        docs={'在册.txt':'摘：错项\n摘要：0053\n','清单.md':'摘要：0053\n摘：错项\n'}
        for name, text in docs.items():
            (folder/name).write_bytes(text.encode())
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        model=self.enterContext(patch.object(qwen, 'api', side_effect=AssertionError('inference')))
        ctrl=Controller(folder,root/'state',test=True)
        self.addCleanup(ctrl.close)
        msg=dict(action='ask', mode='smart', text='只有「在册.txt」和清单.md的摘要完全一致才新建校对.txt。',
                 preview=True, request61=17)
        ids=[]
        with self.assertRaises(EditAgreement) as err:
            ctrl.perform(msg,ids.append)
        self.assertEqual(ids,[])
        self.assertEqual(picker_event(err.exception,msg),dict(editAgreement=True,agreementGap='body',
                                                              request61=17,thread47=''))
        self.assertEqual(ctrl.w.db.execute('SELECT count(*) FROM workflows').fetchone()[0],0)
        msg.update(text=msg['text']+'正文只写原值。',request61=18)
        ctrl.perform(msg,ids.append)
        key,=ids
        state=row_state(ctrl.w,key)
        self.assertEqual(state['review'],'pending')
        self.assertFalse((folder/'校对.txt').exists())
        ctrl.perform(dict(action='approve',id=key,ticket=state['ticket']),lambda _:None)
        self.assertEqual({p.name:p.read_bytes() for p in folder.iterdir()},
                         {k:v.encode() for k,v in dict(docs,**{'校对.txt':'0053'}).items()})
        model.assert_not_called()
