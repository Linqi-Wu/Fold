"""Synthetic role binding and refusal checks. No external files or models."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import agreement
import project56
import request61
import qwen
from center_core import Controller


PAIR = '「南园.md」与「北园.txt」'
FIELD = '「温室号」'
WRITE = '才新建「棚签.txt」，正文只写原值。'
EXPECTED = dict(sources=['南园.md','北园.txt'],fields=['温室号'],target='棚签.txt',
                agreement=True,separator='|')


class ChatScope(TestCase):
    def test_capability_guidance_is_scoped_to_the_current_mode(self):
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        folder=root/'Workspace'
        folder.mkdir()
        (folder/'私有.txt').write_text('未选中的信息',encoding='utf8')
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=4096)))
        api=self.enterContext(patch.object(qwen,'api',return_value={
            'choices':[dict(message=dict(content='答复'),finish_reason='stop')]}))
        c=Controller(folder,root/'State',test=True)
        self.addCleanup(c.close)
        for mode,title in (('smart','智能选择'),('chat','本地问答')):
            self.assertEqual(c.perform(dict(action='ask',mode=mode,text='你能做什么？'),self.fail),'答复')
            _,request=api.call_args.args
            self.assertNotIn('tools',request)
            self.assertNotIn('私有.txt',str(request))
            self.assertNotIn('未选中的信息',str(request))
            system=request['messages'][0]['content']
            self.assertIn('当前选择「'+title+'」',system)
            self.assertIn('审批',system)
            self.assertIn('没有工具或文件权限',system)


class QuotedRoles(TestCase):
    def bound(self, text, **changes):
        self.assertEqual(request61.classify(text),'auto')
        self.assertEqual(project56.agreement(text),dict(EXPECTED,**changes))

    def test_locative_and_verb_order(self):
        for subject in (f'请检查{FIELD}在{PAIR}中的值',
                        f'逐一比对{FIELD}在{PAIR}里的原值',
                        f'将{PAIR}的{FIELD}核对一下',
                        f'把{PAIR}里面的{FIELD}对比一下',
                        f'先读取{PAIR}，再核实{FIELD}',
                        f'先读{PAIR}，再核对{FIELD}'):
            with self.subTest(subject=subject):
                self.bound(subject+'。只有两者原值完全相同'+WRITE)

    def test_named_output_before_field(self):
        self.bound(f'新文件名：棚签.txt。只写原值。请逐份核对{PAIR}的{FIELD}。二者一致才创建。')

    def test_literal_boundaries(self):
        self.bound('核对「在册」在「在职.md」与「从业.txt」中的值，两者完全相同'+WRITE,
                   fields=['在册'],sources=['在职.md','从业.txt'])
        self.bound(f'检查「核实日期」在{PAIR}里面的值。二者逐字一致'+WRITE,fields=['核实日期'])
        self.bound(f'把{PAIR}里的「确认」比对一下，全部相同'+WRITE,fields=['确认'])

    def test_second_mention_is_a_constraint(self):
        subject=f'比较{FIELD}在{PAIR}中的原值。'
        self.bound(subject+'若两份都一样'+WRITE)
        self.bound(subject+'只有两者都完全相同'+WRITE)
        self.bound(subject+'二者的原值均一致'+WRITE)
        for qualifier in ('两者有一份','三者','所有原件中有两者','至少两份','两者可能',
                          '两者的前两位','一份原值','两个值近似','样本编号','只要一份'):
            with self.subTest(qualifier=qualifier):
                self.assertIsNone(project56.agreement(subject+qualifier+'相同'+WRITE))

    def test_no_permission_from_a_header_alone(self):
        head=f'来源：{PAIR}。核对字段：{FIELD}。正文只写原值。新文件名：棚签.txt。'
        self.assertIsNone(project56.agreement(head+'条件：原值一致。'))
        self.bound(head+'新建条件：所有原件的原值完全一致。')
        for tail in ('新建条件：所有原件的原值是否完全一致。','如果要新建，原值完全一致。',
                     '新建条件：两份相差不到一位。','新建条件：原值一致。新建第二份.md。'):
            self.assertIsNone(project56.agreement(head+tail))

    def test_no_trailing_or_partial_operation(self):
        for subject in (f'核对{FIELD}在{PAIR}中是否存在', f'不要核对{FIELD}在{PAIR}中的值',
                        f'核对{FIELD}在{PAIR}中的值并去掉空格', f'把{PAIR}里的{FIELD}取出后比较',
                        f'把{PAIR}里的{FIELD}和楼号比较', f'将{PAIR}里的{FIELD}对一下再排序',
                        f'先读{PAIR}，不要再检查{FIELD}', f'把{PAIR}里的{FIELD}读出来',
                        f'核对{FIELD}在「南园.md」与「南园.MD」中的值'):
            with self.subTest(subject=subject):
                text=subject+'。完全一致'+WRITE
                self.assertIsNone(project56.agreement(text))
                self.assertTrue(project56.conditional_copy(text))

    def test_referenced_count_in_new_word_order(self):
        head=f'把{PAIR}和「西园.txt」中的{FIELD}比一比。'
        self.bound(head+'只有这三份原值一致'+WRITE,sources=EXPECTED['sources']+['西园.txt'])
        self.assertIsNone(project56.agreement(head+'只有这两份原值一致'+WRITE))
        self.assertIsNone(project56.agreement(head+'二者完全相同'+WRITE))
        self.assertEqual(request61.classify(head+'只有这两份原值一致'+WRITE),'pick')

    def test_collective_reference_cannot_supply_an_implicit_label(self):
        for start in ('先读','读取'):
            for subject in ('三者','三者的原始值','双方','所有','全部值','上述材料','七份',
                            '四者各自','两者的序号','前者','后两者','各自所填的值','其他'):
                with self.subTest(subject=subject,start=start):
                    text=f'{start}{PAIR}。只有{subject}完全一致'+WRITE
                    self.assertIsNone(project56.agreement(text))
        self.bound(f'核对{PAIR}的「前者」。两者完全一致'+WRITE,fields=['前者'])
        head=f'核对{PAIR}与「春园.md」的{FIELD}。'
        self.bound(head+'三者的原值逐字相同'+WRITE,sources=EXPECTED['sources']+['春园.md'])
        self.assertIsNone(project56.agreement(head+'四者相同'+WRITE))
