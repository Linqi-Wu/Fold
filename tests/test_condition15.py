"""Synthetic composition and refusal tests for conditional creation."""
from unittest import TestCase

import agreement
import project56


NAMES='「北场.md」和“东场.txt”'
SOURCE='请检查'+NAMES+'中的“数量”。'
CREATE='新建“盘点.txt”'
WRITE=CREATE+'，只写原值一次。'
GATE='两份原值完全相同'
PLAN=dict(sources=['北场.md','东场.txt'],fields=['数量'],target='盘点.txt',
          separator='|',agreement=True)


class Conditions(TestCase):
    def accepted(self,text,**changes):
        self.assertEqual(project56.agreement(text),dict(PLAN,**changes),text)

    def rejected(self,text):
        self.assertIsNone(project56.agreement(text),text)
        self.assertTrue(project56.conditional_copy(text),text)

    def test_scope_strength_and_action_compose(self):
        for scope in ('两份文件中的该字段原值','两个来源里的“数量”的值','每份原件的原始值'):
            for predicate in ('都必须逐字相同','均须完全一致','都得一模一样'):
                for join in ('时才','，才帮我','时，才请'):
                    with self.subTest(scope=scope,predicate=predicate,join=join):
                        self.accepted(SOURCE+'只有在'+scope+predicate+join+WRITE)

    def test_adjacent_condition_and_body(self):
        for condition in ('如果两边的原值都逐字一致','若两份原值完全相同'):
            for body in ('文件只写一次原值','写入时只将原值写一遍','原值只写一次'):
                self.accepted(SOURCE+condition+'，则'+CREATE+'并'+body+'，结尾不加换行。')

    def test_postcondition_and_inverted_field(self):
        for rule in ('在两份“数量”原值完全相同的前提下',
                     '只有“数量”在这两份文件里的原值完全一样时'):
            self.accepted(SOURCE+rule+'才'+WRITE)
        self.accepted(WRITE+'前提是两份里的“数量”原值均须完全相同。读取'+NAMES+'。')

    def test_original_labels_are_indivisible(self):
        for field in ('首都','平均','摘要','安全'):
            self.accepted(SOURCE.replace('数量',field)+'若两份“'+field+'”都必须完全相同才'+WRITE,
                          fields=[field])
        for term in ('摘要','两份的摘要','两份中摘','两份的“摘”要求'):
            self.rejected(SOURCE.replace('数量','摘')+'若'+term+'完全相同才'+WRITE)

    def test_veto_subject_count_and_action(self):
        for negative in ('两份原值不完全相同','两边的“数量”不一致','任一份不同','有一处出入'):
            for stop in ('都不得写入','，不要新建文件','就停止，不生成文件','就别新建，也不要写入'):
                veto='如果'+negative+stop+'。'
                with self.subTest(negative=negative,stop=stop):
                    self.accepted(veto+SOURCE+GATE+'才'+WRITE)
                    self.accepted(SOURCE+GATE+'才'+WRITE+veto)
                    self.rejected(SOURCE+veto+WRITE)

    def test_unsupported_branches_never_supply_permission(self):
        for extra in ('若三份原值不一致就不要写','若“库位”有差别就停止',
                      '如果两份原值不完全相同也要写','若有冲突就写第一份',
                      '如有出入就停。不要新建文件','若有差异就别建，也不能访问来源',
                      '不同就别写。别新建文件','有一处不同就先问我','否则另存一份副本.txt',
                      '两份都相同就不要写','不要核对原件','有一份不同就不许读取'):
            self.rejected(SOURCE+GATE+'才'+WRITE+extra+'。')

    def test_unknown_tokens_do_not_become_fields(self):
        for part in ('原值好像','原值看上去','原值都要','两组','原值约莫','原值似乎','原值大抵','原值可以'):
            self.rejected('读取'+NAMES+'。'+part+'相同才'+WRITE)

    def test_body_quantity_is_never_a_label(self):
        for body in ('只写两次原值','只写一次原值一次','只写三行原值','只写2遍原值'):
            self.rejected('读取'+NAMES+'。'+GATE+'才'+CREATE+'，'+body+'。')

    def test_dangling_and_contradictory_conditions(self):
        for rule in ('只有在两份原值有点相同时','仅在两份原值去掉空格后相同时',
                     '如果四份原值完全一致','仅在一份相同时','只要部分原值相同',
                     '两份原值不完全一样','若两份原值完全一致且主管同意',
                     '任意两份的原值均相同','两份的“库位”都必须完全一样'):
            self.rejected(SOURCE+rule+'才'+WRITE)

    def test_provisional_target_needs_explicit_action(self):
        target='再决定是否'+CREATE+'。'
        self.accepted(SOURCE+target+GATE+'才能创建，只写一次原值。')
        for missing in (GATE+'。','只有两份原值一致才可以。','是否一致？',''):
            self.rejected(SOURCE+target+missing+'只写一次原值。')

    def test_defer_needs_later_conditional_create(self):
        guard='没核对完不要写。'
        self.accepted(SOURCE+guard+GATE+'再'+WRITE)
        for malformed in (guard+WRITE,guard+GATE+'。'+WRITE,GATE+'才'+WRITE+guard):
            self.rejected(SOURCE+malformed)

    def test_polite_inspection_is_not_a_permission(self):
        first='帮忙核对一下 北场.md 和 东场.txt 里的“数量”好么？'
        self.accepted(first+GATE+'才'+WRITE)
        self.rejected(first+WRITE)
        self.rejected(first+GATE+'才'+WRITE+'也请抄送。')

    def test_malformed_body_does_not_inherit_the_predicate(self):
        for body in ('文件写原值两次','只将原值写一遍再交给我','“库位”原值只写一次',
                     '写入时只写字段名','文件只保留原值和备注','原值只写一次并另存副本'):
            self.rejected(SOURCE+GATE+'才'+CREATE+'并'+body+'。')

    def test_veto_never_supplies_a_field(self):
        text='若“数量”不同就别写。读取'+NAMES+'。'+GATE+'才'+WRITE
        self.rejected(text)
        self.assertIsNone(agreement.correction(text)[1])
