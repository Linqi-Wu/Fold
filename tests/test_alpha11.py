"""Test the parts of a conditional request independently of word order."""
from unittest import TestCase

import agreement
import project56
import request61
import save67


PAIR = '「雨林.txt」和「草地.md」'
SPEC = dict(sources=['雨林.txt','草地.md'],fields=['园区'],target='路条.txt',
            agreement=True,separator='|')
OUTPUT = '才新建「路条.txt」，只写原值。'


class Roles(TestCase):
    def bound(self, goal, **changes):
        self.assertEqual(request61.classify(goal),'auto')
        self.assertEqual(project56.agreement(goal),dict(SPEC,**changes))

    def blocked(self, goal):
        self.assertIsNone(project56.agreement(goal))
        self.assertTrue(project56.conditional_copy(goal))

    def test_independent_clauses(self):
        for source in ('核对项：园区。来源：'+PAIR, '# 核对园区\n逐份读取'+PAIR,
                       '请先看 '+PAIR+' 中的「园区」', '核对范围：'+PAIR+'。核对字段：园区'):
            for check in ('两份写得完全一样','各份原值必须一致','若每份的「园区」原值都相同'):
                for action in (OUTPUT,'才创建「路条.txt」并仅保留一次原值。'):
                    with self.subTest(source=source,check=check,action=action):
                        self.bound(source+'。'+check+action)

    def test_qualified_header_needs_a_predicate(self):
        self.bound('核对项：园区\n材料：'+PAIR+'\n条件：每份原值完全一样，'+OUTPUT)
        for kind in ('忽略','假设','例如','取消','改成','无需处理','来源另定','部分记录'):
            self.blocked(f'核对项：园区。原件：{PAIR}。{kind}：各份完全相同'+OUTPUT)

    def test_multiline_condition_with_create_and_verbatim_body(self):
        source=f'核对项：园区\n来源：{PAIR}\n处理：'
        target='新建「路条.txt」并只写原值。'
        self.bound(source+'两份原值完全相同才'+target)
        for bad in ('','若不同才','两份原值大致相同才','两份原值完全相同','两份原值相同也不要'):
            self.blocked(source+bad+target)

    def test_question_and_stop_do_not_authorize_creation(self):
        ask='能帮我核对'+PAIR+'的园区是不是一样吗？'
        self.bound(ask+'有出入就别写。相同的话'+OUTPUT)
        for bad in ('','有出入就别写。','如果大概相同','哪怕不同','任意一份相同'):
            self.blocked(ask+bad+'新建「路条.txt」，只写原值。')

    def test_negative_case_is_only_a_veto(self):
        head='核对'+PAIR+'的园区。'
        for veto in ('只要有出入就不创建。','若有冲突就什么都别写。','哪怕有一个字不同也不写。'):
            self.bound(head+veto+'两份逐字相同'+OUTPUT)
            self.blocked(head+veto+'新建「路条.txt」，只写原值。')
        for tail in ('只要有出入就改成较新的。','两份相同就别写。','仍要覆盖原件。','请先获得授权。'):
            self.blocked(head+'原值相同'+OUTPUT+tail)

    def test_no_implicit_comparison_from_reference(self):
        for reference in ('两份写得','每份填的值','各份的原值','两份原值必须'):
            self.assertIsNone(project56.agreement(f'读取{PAIR}。{reference}完全相同'+OUTPUT))
        for change in ('两份的「地区」原值','三份的「园区」原值','两份的「园区」去掉空格后',
                       '各份中只有部分','两份的部分原值','每份的前一位','各份允许大致'):
            self.blocked(f'核对{PAIR}的园区。{change}完全相同'+OUTPUT)

    def test_joint_output_requires_exact_content(self):
        base='核对'+PAIR+'的园区。只有相同才新建「路条.txt」'
        for tail in ('并仅写原值两遍','并只写「展区」的原值','并只写前两位','并只写原值再上传',
                     '和「册子.md」并只写原值','并只写一次原值或默认值','并只写一次原值，另建第三份.txt'):
            self.blocked(base+tail+'。')

    def test_repeated_value_reference_and_gaps(self):
        goal='请逐一查看'+PAIR+'里的「园区」。两边填的值相同才新建「路条.txt」。'
        self.assertEqual(agreement.correction(goal)[1],'body')
        self.bound(goal+'内容只写一次园区原值。')
        self.blocked(goal+'内容只写一次别的原值。')

    def test_current_scope_does_not_borrow_an_earlier_result(self):
        text='这次核对园区。范围是雨林.txt，草地.md。各份原值一致时，满足该条件就创建路条.txt并只写原值。'
        self.bound(text)
        self.assertIsNone(save67.parse(text))
        for subject in ('上次结果','前一次结论','刚才的报告','上轮的园区'):
            bad=text.replace('园区',subject)
            with self.assertRaises(ValueError):
                save67.parse(bad)
            self.blocked(bad)

    def test_condition_question_needs_a_later_positive_gate(self):
        question=f'帮我比较{PAIR}的园区是否相同吗？'
        self.blocked(question+'不同就不创建。新建「路条.txt」，只写原值。')
        self.bound(question+'相同才把原值单独写一次到新建的「路条.txt」里。')

    def test_quoted_selection_and_content_are_bound_to_one_field(self):
        ask=f'从 {PAIR} 的“园区”这一栏取原值。两份相同才新建「路条.txt」，内容只要一份原值。'
        self.bound(ask)
        for extra in ('和城市','去掉括号后','再排序并','忽略大小写后'):
            self.blocked(ask.replace('取原值',extra+'取原值'))

    def test_action_is_not_silently_treated_as_a_label(self):
        self.blocked('把雨林.txt、草地.md里的园区比对一下吧。两份一致'+OUTPUT)
        self.bound(f'核对{PAIR}的「确认」。两份一致'+OUTPUT,fields=['确认'])

    def test_current_request_cannot_shorten_bare_titles(self):
        for name in ('使用说明.txt','核实人.txt','查看记录.txt','参考手册.txt'):
            text=f'本次核对园区。{name}和草地.md。两份相同'+OUTPUT
            self.blocked(text)
            with self.assertRaises(ValueError):
                save67.parse(text)
            quoted=text.replace(name,'读取「'+name+'」')
            if name.startswith('查看'):
                self.blocked(quoted)  # Action words remain excluded even inside quotes.
            else:
                self.bound(quoted,sources=[name,'草地.md'])

    def test_ambiguous_names_and_fields_require_boundaries(self):
        base=f'本次核对园区。读取{PAIR}。条件：原值一致。要创建的文件叫'
        self.blocked(base+'做法.md，只写原值。')
        for suffix in ('「做法.md」','做「做法.md」','做 做法.md'):
            self.bound(base+suffix+'，只写原值。',target='做法.md')
        self.blocked(f'读取{PAIR}，请款单一致'+OUTPUT)
        self.bound(f'读取{PAIR}，「请款单」一致'+OUTPUT,fields=['请款单'])
