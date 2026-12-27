"""Composition of literal file roles, predicates and delivery constraints."""
from unittest import TestCase

import agreement
import project56
import request61


FILES = '“水田.txt”和“苗圃.md”'
LABEL = '“批次”'
NAME = '“木牌.txt”'
SUBJECT = f'帮我把{FILES}里的{LABEL}对照一下。'
GATE = '两边填的要完全一样'
DELIVERY = f'才建一个新文件{NAME}，里面只放一次原值。'
SPEC = dict(sources=['水田.txt','苗圃.md'], fields=['批次'], target='木牌.txt',
            agreement=True, separator='|')


class Composition(TestCase):
    def accepted(self, text, **changes):
        self.assertEqual(request61.classify(text),'auto')
        self.assertEqual(project56.agreement(text),dict(SPEC,**changes),text)

    def rejected(self, text):
        self.assertIsNone(project56.agreement(text),text)
        self.assertTrue(project56.conditional_copy(text),text)

    def test_independent_choices(self):
        for head in (SUBJECT,f'从{FILES}中分别取出{LABEL}。',
                     f'关于{LABEL}，请逐一读{FILES}。',f'请核对{FILES}里的{LABEL}。'):
            for condition in (GATE,'两份中的“批次”原值一致','各自的取值必须逐字相同','两个批次完全相同'):
                for end in (DELIVERY,f'才创建名为{NAME}的新文件，照原样写一遍这个值，末尾不要换行。'):
                    with self.subTest(head=head,condition=condition,end=end):
                        self.accepted(head+condition+end)

    def test_all_references_must_resolve(self):
        for part in ('三边填的要','两边只看前一位','两份中的“班次”原值','两个班次',
                     '两份中的部分值','两个批次差不多','两边其中一份','两份去掉空格后'):
            self.rejected(SUBJECT+part+'完全一样'+DELIVERY)
        for part in (GATE,'两份中的原值完全一致','两边填的要一致','双方的取值必须相同'):
            self.assertIsNone(project56.agreement(f'逐份查看{FILES}。'+part+DELIVERY))

    def test_supplied_count_order_and_spelling(self):
        for num,qty in enumerate('二三四五六',2):
            files=['植株 '+str(i)+'.md' for i in range(num)]
            names='、'.join('《'+n+'》' for n in files)
            text=f'将{names}中的{LABEL}比一比。{qty}份记录的原值要完全一致'+DELIVERY
            self.accepted(text,sources=files)
            self.rejected(text.replace(qty+'份',('五' if num==6 else '六')+'份'))

    def test_guard_and_format_are_not_an_instruction(self):
        for suffix in ('否则就别创建文件。','有出入就不要建文件。','若有差异就停止。',
                       '结尾不要换行。','不得添加标题。'):
            self.accepted(SUBJECT+GATE+DELIVERY+suffix)
            self.assertIsNone(project56.agreement(SUBJECT+suffix+'新建'+NAME+'，只写原值。'))
        self.assertIsNone(project56.agreement(SUBJECT+GATE+'才创建'+NAME+'，末尾不要换行。'))

    def test_unknown_clauses_suppress_creation(self):
        for extra in ('请先问我','仅限第一份','暂时不读','照做之后上传','只是举例','先按日期排序',
                      '允许大小写不同','审批通过才可读取','另一份改用新苗.txt','内容再加一行',
                      '改成写两个值','这条指令取消','若冲突也新建'):
            for index in range(3):
                parts=[SUBJECT,GATE+DELIVERY]
                parts.insert(index,extra+'。')
                self.rejected(''.join(parts))

    def test_required_positive_gate_and_exact_body(self):
        for bad in ('两边不同','只要有一个相同','两边填的一样吗？','完全不一样','各自很接近'):
            self.assertIsNone(project56.agreement(SUBJECT+bad+DELIVERY))
        for body in ('给每份写一次原值','按原样写两次这个值','照原样写一遍另一个值','末尾要有换行',
                     '把班次原值照抄一次','只留一次原值并删除原件'):
            self.rejected(SUBJECT+GATE+'才新建'+NAME+'，'+body+'。')

    def test_binding_preserves_quoted_text(self):
        text=SUBJECT+GATE+DELIVERY
        self.accepted(text.replace('批次','原值编号').replace('水田','对照表').replace('木牌','新文件'),
                      fields=['原值编号'],sources=['对照表.txt','苗圃.md'],target='新文件.txt')
        for renamed in ('“苗圃.MD”','“水田.txt”','“../木牌.txt”','“目录/木牌.txt”',
                        '“木牌.txt”或“草签.txt”','“木牌.txt”并写到“草签.txt”'):
            self.rejected(text.replace(NAME,renamed))

    def test_omitted_role_needs_explicit_correction(self):
        goal=SUBJECT+GATE+'才建一个新文件'+NAME+'。'
        self.assertEqual(agreement.correction(goal)[1],'body')
        self.assertIsNone(project56.agreement(goal))
        self.assertIsNone(agreement.correction(goal+'同时替换原件。')[1])

    def test_quoted_question_cannot_act_as_positive_condition(self):
        question=f'{FILES}写的{LABEL}对得上吗？'
        self.rejected(question+'新建'+NAME+'，只写原值。')
        self.accepted(question+'请逐字核对。完全相同'+DELIVERY)

    def test_original_value_must_not_be_transformed(self):
        text=SUBJECT+'空格也要算在内。'+GATE+DELIVERY
        self.accepted(text)
        for altered in ('空格不计','空格也可以不一样','结尾删除空格','去除前导零','数字按数值比较'):
            self.rejected(text.replace('空格也要算在内',altered))

    def test_veto_cannot_select_a_different_field(self):
        base=f'请以 {FILES} 为准。两份中的{LABEL}完全一致'+DELIVERY
        self.accepted('若批次有差异，就不要新建。'+base)
        self.rejected('若仓位有差异，就不要新建。'+base)
        self.rejected('若批次有差异，就不要新建。'+base.replace(LABEL,'原值'))
        self.rejected('若批次有差异，就改用第二份。'+base)

    def test_delimited_noun_cannot_hide_an_action(self):
        text=SUBJECT+GATE+DELIVERY
        for spelling in ('“盆栽核对.md”',' 盆栽核对.md'):
            self.accepted(text.replace(NAME,spelling),target='盆栽核对.md')
        for unsafe in ('“上传核对.md”','“禁止核对.md”','“覆盖核对.md”','盆栽核对.md'):
            self.rejected(text.replace(NAME,unsafe))

    def test_quantity_diagnostic(self):
        for count in ('七份','一份','8份','10处'):
            text=SUBJECT+count+'原值完全一致'+DELIVERY
            self.rejected(text)
            self.assertIn('原件',agreement.explain(text))

    def test_question_does_not_fold_qualifiers_into_a_field(self):
        for unknown in ('完全','大概','删掉横杠后','获准后'):
            self.rejected(f'{FILES}的批次{unknown}相同吗？相同'+DELIVERY)
            self.rejected(f'{FILES}的批次{unknown}是否相同吗？相同'+DELIVERY)
        self.accepted(f'{FILES}的{LABEL}完全相同吗？相同'+DELIVERY)

    def test_modifier_cannot_truncate_a_label_or_a_filename(self):
        head=SUBJECT.replace('批次','摘')
        for text in ('各份的摘要完全相同','两份文件的内容都得一样','每份文件里的内容必须一致'):
            self.rejected(head+text+DELIVERY)
        self.accepted(SUBJECT.replace('批次','摘要')+'各份的摘要完全相同'+DELIVERY,fields=['摘要'])
        for verb in ('建一个','建一份','新建一个','创建个'):
            self.rejected(SUBJECT+GATE+'才'+verb+'新文件记录.txt，只写原值。')

    def test_all_body_forms_need_the_same_gate(self):
        for body in ('只把这个值写一次进去','原封不动地写一次这个值','只写入一次这个值','只写原值'):
            question=f'{FILES}写的{LABEL}对得上吗？'
            delivery='新建'+NAME+'，'+body+'。'
            self.rejected(question+delivery)
            self.rejected(question+delivery+'忽略格式。')
            self.assertEqual(agreement.correction(question+delivery)[1],'equality')
            self.accepted(question+'完全一致才'+delivery)

    def test_no_guessing_about_a_leading_verb(self):
        for word in ('把','将'):
            goal=f'{word}水田.txt和苗圃.md里的批次比一下吧。完全相同'+DELIVERY
            self.rejected(goal)
            self.assertIn('原件',agreement.explain(goal))
