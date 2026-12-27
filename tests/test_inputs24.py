"""Bind source roles before asking a user to select the same set again."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import inline68
import project56
import request61
import save67
from center_core import Controller, details
from conversations47 import Archive


NAMES='「左岸.md」与「右岸.txt」'
FILES=['左岸.md','右岸.txt']
LIST='原件共两份：\n一、「左岸.md」\n二、「右岸.txt」'
FIELD='请核对这些文件里的「测点号」。'
RULE='这两份原值完全一致才新建「对照条.txt」。正文只写一次原值。否则不建。'
MSG=dict(action='ask',mode='smart',thread47='',request61=13,preview=False)


class BindInputs(TestCase):
    def expect(self,goal):
        self.assertEqual(project56.agreement(goal),dict(sources=FILES,fields=['测点号'],
                         target='对照条.txt',separator='|',agreement=True),goal)
        for flags in ({},{'dispatch':True},{'clarify':True}):
            self.assertEqual(binding61.initial(goal,**flags),('auto',None),goal)
        self.assertIsNone(inline68.request(dict(MSG,text=goal)))
        self.assertIsNone(save67.parse(goal))

    def test_named_and_numbered_sources_are_a_single_set(self):
        for declaration in (LIST,LIST.replace('一、','1.').replace('二、','2.'),
                            LIST.replace('一、','- ').replace('二、','- '),
                            '来源一：「左岸.md」。来源二：「右岸.txt」',
                            '这次要核对的两份原件是'+NAMES,'资料：'+NAMES):
            with self.subTest(declaration=declaration):
                self.expect(declaration+'\n'+FIELD+RULE)

    def test_target_not_part_of_the_count(self):
        self.expect('请从以下两份文件里核对「测点号」：'+NAMES+'。'+RULE)
        self.expect('输入：'+NAMES+'。请逐份比对它们的「测点号」。'+RULE)
        self.expect('核对'+NAMES+'的「测点号」。'+RULE.replace('这两份','这些文件的'))
        self.expect('核对'+NAMES+'的测点号。'+RULE.replace('正文只','正文：只'))

    def test_no_binding_on_partial_or_ambiguous_lists(self):
        for head in (LIST.replace('二、','三、'),LIST.replace('一、','二、'),
                     LIST.replace('二、','- '),LIST.replace('两份','三份'),
                     LIST.replace('右岸.txt','左岸.MD'),LIST.replace('左岸.md','对照条.txt'),
                     '原件共两份：\n- 「左岸.md」\n- 「右岸.txt」待定',
                     '原件：\n1.「左岸.md」\n2.「右岸.txt」\n3.「河心.txt」'):
            with self.subTest(head=head):
                self.assertIsNone(project56.agreement(head+'\n'+FIELD+RULE))

    def test_history_and_forward_references_remain_unbound(self):
        for text in (FIELD+LIST+'\n'+RULE, LIST+'\n'+FIELD.replace('这些文件','上轮这些文件')+RULE,
                     LIST+'\n'+FIELD.replace('这些文件','其中一份')+RULE,
                     LIST+'\n'+FIELD+RULE.replace('这两份','这几份'),
                     LIST+'\n'+FIELD+RULE.replace('这两份','任意两份'),
                     '如果原值完全一致，请读取以下两份文件：\n- 「左岸.md」\n- 「右岸.txt」\n'
                     '核对「测点号」。才新建「对照条.txt」。正文只写一次原值。'):
            with self.subTest(text=text):
                self.assertIsNone(project56.agreement(text))

    def test_diagnostic_points_to_missing_role_without_access(self):
        goal=LIST+'\n'+FIELD+'这两份原值完全一致才新建「对照条.txt」。'
        with patch.object(Path,'open',side_effect=AssertionError('access')), \
                patch.object(Path,'iterdir',side_effect=AssertionError('listing')):
            with self.assertRaises(binding61.EditAgreement) as ctx:
                binding61.initial(goal,clarify=True)
        self.assertEqual(ctx.exception.gap,'body')

    def test_policy_view_does_not_relax_unrelated_text(self):
        for text in ('分别读取「左岸.md」。','别读取'+NAMES+'。'+FIELD+RULE,
                     '等我确认后分别读取'+NAMES+'。'+FIELD+RULE):
            self.assertEqual(request61.access_view(text),text)

    def test_condition_before_access_is_not_a_source_grant(self):
        for condition in ('两份原值完全一致后','条件：只有两份原值完全一致','两份原值完全一致的情况下'):
            for access in ('分别读取'+NAMES,'请使用以下两份原件：'+NAMES,
                           '请读取下面两份文件：\n一、「左岸.md」\n二、「右岸.txt」'):
                text='核对字段：「测点号」。'+condition+'，'+access+'\n才新建「对照条.txt」。正文只写一次原值。'
                with self.subTest(text=text):
                    self.assertIsNone(project56.agreement(text))
                    self.assertEqual(request61.access_view(text),text)
                    import workspace40
                    with patch.object(workspace40,'validate',side_effect=AssertionError('access')):
                        try:
                            self.assertIsNone(workspace40.select(None,text,natural=True))
                        except binding61.EditAgreement:
                            pass

    def delivery(self,last):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=base/'Docs'
        docs.mkdir()
        for name,value in zip(FILES,('03A',last)):
            (docs/name).write_bytes(('测点号：'+value+'\n').encode())
        original={p:p.read_bytes() for p in docs.iterdir()}
        c=Controller(docs,base/'State',test=True)
        self.addCleanup(c.close)
        archive=Archive(docs,base/'State')
        self.addCleanup(archive.close)
        goal=LIST+'\n'+FIELD+RULE
        jobs=[]
        with patch('qwen.api',side_effect=AssertionError('model')):
            archive.ask(c,dict(MSG,text=goal),jobs.append,None,lambda _:None)
            job,=jobs
            plan=details(c.w,job)
            self.assertEqual(plan['goal'],goal)
            self.assertEqual(plan['review'],'pending')
            self.assertEqual({p:p.read_bytes() for p in docs.iterdir()},original)
            c.perform(dict(action='approve',id=job,ticket=plan['ticket']),lambda _:None)
        end=details(c.w,job)
        if last=='03A':
            self.assertTrue(end['agreement18']['verified'])
            self.assertEqual(len(end['sources']),2)
            original[docs/'对照条.txt']=b'03A'
        else:self.assertIn('不一致',end['error'])
        self.assertEqual({p:p.read_bytes() for p in docs.iterdir()},original)

    def test_approval_and_exact_provenance(self):
        self.delivery('03A')

    def test_conflict_stops_writing(self):
        self.delivery('3A')
