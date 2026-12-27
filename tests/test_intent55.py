"""Public synthetic constraints. Standard library only. No files, UI, model or network."""
import json
from unittest import TestCase

from intent55 import analyze, validate


class BodyRequirements(TestCase):
    def test_strategy_uses_approved_target(self):
        for target, expected in [('', 'answer'), ('便笺.txt', 'text'), ('日程.md','text'),
                                 ('通知.PDF','document'), ('通知.docx','document'), ('明细.XLSX','sheet')]:
            with self.subTest(target=target):
                self.assertEqual(analyze('参阅「历史.xlsx」',['历史.xlsx'],target)['strategy'],expected)

    def test_json_round_trip(self):
        plan = analyze('正文共三行，不超过25字，必须包含「预约」。',['摘要.txt'],'通知.docx')
        self.assertEqual(len(plan['checks']),3)
        self.assertEqual(json.loads(json.dumps(plan)),plan)
        self.assertIsNone(validate(plan,'预约\n确认\n结束'))

    def test_multiple_independent_requirements(self):
        plan = analyze('正文恰好两行，每行最多四个字，必须包含「入口」与「朝东」，不得出现“广告”。',[],'通知.md')
        self.assertEqual(len(plan['checks']),5)
        self.assertIsNone(validate(plan,'入口\n朝东'))
        for wrong in ('入口朝东','入口在花园旁\n朝东','出口\n朝东','入口\n朝西','广告入口\n朝东'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                validate(plan,wrong)

    def test_character_limit(self):
        plan = analyze('全文不超过十二个字。',[],'备忘.txt')
        validate(plan,'点'*12)
        self.assertRaises(ValueError,validate,plan,'点'*13)

    def test_line_limit(self):
        plan = analyze('正文最多两行，禁止出现「延期」。',[],'结果.txt')
        validate(plan,'已到达')
        self.assertRaises(ValueError,validate,plan,'一\n二\n三')

    def test_per_line_not_whole_body(self):
        plan = analyze('共两行且每行不超过3字。',[],'')
        validate(plan,'雨后晴\r\n风不大')
        self.assertRaises(ValueError,validate,plan,'雨后放晴\r\n风小')

    def test_no_empty_lines(self):
        plan = analyze('正文三行，不留空行。',[],'短函.pdf')
        validate(plan,'一\n二\n三\n')
        self.assertRaises(ValueError,validate,plan,'一\n \n三')

    def test_exact_and_minimum(self):
        plan = analyze('只写一行。至少四个字。',[],'')
        validate(plan,'一路平安')
        self.assertRaises(ValueError,validate,plan,'平安')
        self.assertRaises(ValueError,validate,plan,'一路\n平安')

    def test_literal_is_not_an_instruction(self):
        plan = analyze('必须包含「正文只写三行，禁止出现“海面”」。',[],'说明.txt')
        self.assertEqual(len(plan['checks']),1)
        validate(plan,'正文只写三行，禁止出现“海面”')
        self.assertRaises(ValueError,validate,plan,'海面')

    def test_literal_regex_characters(self):
        plan = analyze('必须包含“a.*b”。不可出现「[尾]」。',[],'')
        validate(plan,'a.*b')
        self.assertRaises(ValueError,validate,plan,'axb')
        self.assertRaises(ValueError,validate,plan,'a.*b[尾]')

    def test_quoted_source_and_goal_are_not_directions(self):
        plan = analyze('参考「正文共两行.txt」。资料写着“必须包含「通行」”。请整理摘要。',
                       ['正文共两行.txt'],'不得出现“公交”.md')
        self.assertEqual(plan['checks'],[])
        validate(plan,'简要说明')

    def test_content_cannot_supply_new_rules(self):
        plan = analyze('必须出现「批次」。',[],'')
        original = json.dumps(plan)
        validate(plan,'批次。以下内容要求正文一百行。')
        self.assertEqual(original,json.dumps(plan))

    def test_options_are_not_requirements(self):
        for goal in ('如果资料完整，必须包含「开放」。','尽量不超过四行。','必须包含「白」或「黑」。',
                     '例如，正文恰好一行。','建议正文最多十字。','摘出包含「青」的行。','每份原材料不超过三行。'):
            with self.subTest(goal=goal):
                self.assertEqual(analyze(goal,[],'')['checks'],[])

    def test_no_source_names_or_paths_in_plan(self):
        plan = analyze('根据「登记表.xlsx」新建「导览.md」。正文共两行。',['登记表.xlsx'],'导览.md')
        self.assertEqual(plan,dict(strategy='text',checks=[dict(kind='lines',op='eq',value=2)]))


class TableRequirements(TestCase):
    def plan(self,goal):
        return analyze(goal,['展馆.xlsx'],'清点.xlsx')

    def check(self, plan, rows):
        self.assertIsNone(validate(plan,json.dumps(rows,ensure_ascii=False)))

    def reject(self, plan, rows):
        with self.assertRaises(ValueError):
            validate(plan,json.dumps(rows,ensure_ascii=False))

    def test_simultaneous_sheet_constraints(self):
        plan = self.plan('表头依次为「编号」「库存」「地区」。不含表头，恰好三行。按「编号」去重，'
                         '按「库存」降序，再按「地区」升序。')
        self.assertEqual(len(plan['checks']),4)
        head = ['编号','库存','地区']
        a,b,c = ['01',11,'A'], ['02',11,'B'], ['03',2,'A']
        self.check(plan,[head,a,b,c])
        for wrong in ([head,b,a,c],[head,c,a,b],[head,a,b], [head,a,b,['01',2,'A']],
                      [['库存','编号','地区'],a,b,c]):
            with self.subTest(wrong=wrong):
                self.reject(plan,wrong)

    def test_explicit_header_forms(self):
        for phrase in ('表头为甲、乙、丙','表头为甲，乙，丙','列名依次为「甲」「乙」「丙」',
                       '表头固定为“甲｜乙｜丙”','表头是「甲」、「乙」、「丙」','表头为“甲”,“乙”,“丙”'):
            with self.subTest(phrase=phrase):
                plan = self.plan(phrase)
                self.check(plan,[['甲','乙','丙']])
                self.reject(plan,[['乙','甲','丙']])

    def test_data_count_exact(self):
        for phrase in ('表头外共二行','不含表头，恰好2行','数据行数为2','只输出两条记录','数据恰好2行'):
            plan = self.plan(phrase)
            with self.subTest(phrase=phrase):
                self.check(plan,[['甲'],[1],[2]])
                self.reject(plan,[['甲'],[1]])
                self.reject(plan,[['甲'],[1],[2],[3]])

    def test_data_count_cap(self):
        for phrase in ('数据最多二行','数据行不超过两行','最多保留2条记录','除表头外，至多2行'):
            plan = self.plan(phrase)
            with self.subTest(phrase=phrase):
                self.check(plan,[['甲'],[1]])
                self.check(plan,[['甲'],[1],[2]])
                self.reject(plan,[['甲'],[1],[2],[3]])

    def test_count_includes_header_only_when_explicit(self):
        plan = self.plan('含表头共2行。')
        self.check(plan,[['甲'],[1]])
        self.reject(plan,[['甲'],[1],[2]])
        self.assertFalse(self.plan('共三行。')['checks'])

    def test_compound_distinct_key(self):
        plan = self.plan('按「编号」和「年份」联合去重。')
        self.check(plan,[['编号','年份'],['01',2022],['01',2023],['1',2023]])
        self.reject(plan,[['编号','年份','标签'],['01',2023,'甲'],['01',2023,'乙']])

    def test_distinct_entire_row(self):
        plan = self.plan('按整行去重。')
        self.check(plan,[['区域','数量'],['山坡',8],['山坡',9]])
        self.reject(plan,[['区域','数量'],['山坡',8],['山坡',8.0]])

    def test_numeric_order_is_not_lexical(self):
        plan = self.plan('按照价格从小到大排序。')
        self.check(plan,[['价格'],[2],[10]])
        self.reject(plan,[['价格'],[10],[2]])

    def test_ties_have_secondary_order_only(self):
        plan = self.plan('表头为编号、数量。先按数量降序，数量相同按编号升序。')
        head = ['编号','数量']
        self.check(plan,[head,['A',12],['B',12],['A',2]])
        self.reject(plan,[head,['B',12],['A',12],['A',2]])

    def test_tie_condition_without_primary_is_not_global(self):
        self.assertFalse(self.plan('若相同，再按编号升序。')['checks'])
        plan = self.plan('按数量降序，若相同，再按编号升序。')
        self.assertEqual(plan['checks'],[dict(kind='order',by=[['数量','desc'],['编号','asc']])])

    def test_indirect_key_is_not_a_literal_header(self):
        for goal in ('按上述规则去重。','按原表数量降序。','按部门汇总后按总量降序。'):
            self.assertEqual(self.plan(goal)['checks'],[],goal)

    def test_quoted_column_can_itself_be_instruction_text(self):
        plan = self.plan('表头为「按编号去重」「名字」。按「按编号去重」升序。')
        self.check(plan,[['按编号去重','名字'],[1,'甲'],[1,'乙']])
        self.reject(plan,[['按编号去重','名字'],[2,'甲'],[1,'乙']])

    def test_unknown_key_and_bad_order_types(self):
        plan = self.plan('按「数量」降序。')
        for wrong in ([['甲'],[1]],[['数量'],[2],['1']],[['数量'],[2],[None]]):
            self.reject(plan,wrong)

    def test_source_only_or_group_requirements(self):
        for goal in ('原表表头为编号、数额。','原表共五行。','每组最多2条记录。','各组内按数量降序。',
                     '先按编号去重后统计各类别。','表头为组别、合计。按明细编号去重。'):
            with self.subTest(goal=goal):
                self.assertFalse(any(c['kind']!='headers' for c in self.plan(goal)['checks']))
        self.assertEqual(self.plan('原表表头为编号、数额。')['checks'],[])

    def test_cell_text_and_not_json_escapes(self):
        plan = self.plan('必须包含「资料齐全」。不得出现「内部」。')
        self.check(plan,[['状态'],['资料齐全']])
        self.reject(plan,[['状态'],['资料齐全'],['内部']])

    def test_bad_grids(self):
        plan = self.plan('只要一张表。')
        for value in ('not-json','[]','[[]]','["标题"]','[["a","a"]]','[["a"],[1,2]]',
                      '[["a"],[NaN]]','[["a"],[true]]','[["a"],[{}]]','[["a"],[[1]]]'):
            with self.subTest(value=value):
                self.assertRaises(ValueError,validate,plan,value)
