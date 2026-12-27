"""Synthetic task language tests using the two public pure functions only."""
from copy import deepcopy
import json
import unittest

import sheet53
import tools55


class Tools55(unittest.TestCase):
    def setUp(self):
        self.rows = [["匣号", "花房", "标记", "支数", "单价"],
                     ["004", "东", "待点", "12", "1.25"],
                     ["004", "西", "完成", "3", "0.5"],
                     ["018", "东", "完成", "8", "2.5"],
                     ["027", "南", "完成", "1", "20"],
                     ["018", "南", "完成", "3", "2.75"]]

    def check_result(self, goal, expected, table=None):
        tables = [self.rows if table is None else table]
        before = deepcopy(tables)
        result = tools55.solve(goal, tables, ".xlsx")
        self.assertIsNotNone(result, goal)
        plan, actual = result
        self.assertEqual(actual, expected)
        restored = json.loads(json.dumps(plan, ensure_ascii=False, allow_nan=False))
        self.assertEqual(sheet53.execute(restored, tables), expected)
        self.assertEqual(tables, before)
        return plan

    def fallback(self, *goals):
        for goal in goals:
            with self.subTest(goal=goal):
                self.assertIsNone(tools55.solve(goal, [self.rows], ".xlsx"))

    def test_named_file_full_flow(self):
        goal = ("仅根据「盘点.xlsx」，只保留「标记」为「完成」的记录，按「匣号」去重保留第一条，"
                "计算「价值」=「支数」×「单价」，输出列为「匣号」「价值」，按「价值」降序，生成「复核.xlsx」。")
        plan = self.check_result(goal, [["匣号", "价值"], ["018", 20], ["027", 20], ["004", 1.5]])
        self.assertEqual(plan["where"], ["eq", "$标记", "完成"])
        self.assertEqual(plan["distinct"], ["匣号"])
        self.assertEqual(plan["order"], [["价值", "desc"]])
        self.assertNotIn("xlsx", json.dumps(plan))

    def test_grouped_filter_and_tie_break(self):
        goal = ("根据「采样.xlsx」，筛选「支数」大于等于2的行，按「花房」分组，求「支数」合计为「总数」，"
                "统计行数为「笔数」，输出列为「花房」「总数」「笔数」，按「总数」降序，再按「笔数」升序，生成「汇总.xlsx」。")
        self.check_result(goal, [["花房", "总数", "笔数"], ["东", 20, 2], ["西", 3, 1], ["南", 3, 1]])

    def test_projection_reorders_columns_exactly(self):
        self.check_result("根据领用.xlsx，请输出列为「签字人」、「架位」，另存为签收.xlsx。",
                          [["签字人", "架位"], ["阿晨", "05"], ["小谷", "16"]],
                          [["架位", "用途", "签字人"], ["05", "摄影", "阿晨"], ["16", "讲座", "小谷"]])

    def test_explicit_label_separators_and_quote_pairs(self):
        self.check_result('请新建“扇面.xlsx”；表头依次为“面料”和"折数"。',
                          [["面料", "折数"], ["绢", 8]], [["折数", "面料"], [8, "绢"]])

    def test_compound_text_and_numeric_condition(self):
        goal = "仅保留「标记」等于「完成」且「支数」>2的数据，输出字段为「匣号」及「支数」，按「支数」升序。"
        self.check_result(goal, [["匣号", "支数"], ["004", 3], ["018", 3], ["018", 8]])

    def test_exclusion_is_applied_before_dedup(self):
        goal = "筛选出「花房」不等于「东」的行，按「匣号」去重，保留首条，输出列为「匣号」和「花房」。"
        self.check_result(goal, [["匣号", "花房"], ["004", "西"], ["027", "南"], ["018", "南"]])

    def test_text_code_is_not_a_number(self):
        self.check_result("只取「匣号」为「004」的记录，输出列为「标记」「匣号」。",
                          [["标记", "匣号"], ["待点", "004"], ["完成", "004"]])

    def test_numeric_range_comparison(self):
        goal = "筛选「单价」不小于1.25并且「单价」小于2.75，输出列为「单价」。"
        self.check_result(goal, [["单价"], [1.25], [2.5]])

    def test_distinct_keys_only(self):
        self.check_result("按「花房」去重，输出「花房」。", [["花房"], ["东"], ["西"], ["南"]])

    def test_composite_distinct_keeps_first(self):
        goal = "按「花房」「支数」去重，保留第一条，输出列为「单价」。"
        self.check_result(goal, [["单价"], [5], [9], [2]],
                          [["花房", "支数", "单价"], ["A", 2, 5], ["A", 2, 8], ["A", 1, 9], ["B", 2, 2]])

    def test_decimal_factor_and_round_at_requested_scale(self):
        goal = "新增列「折后」＝「零售价」乘以0.85（四舍五入保留2位小数），输出列为「货号」「折后」。"
        self.check_result(goal, [["货号", "折后"], ["D", 2.81], ["F", 0.43]],
                          [["货号", "零售价"], ["D", "3.3"], ["F", "0.5"]])

    def test_subtraction_and_division(self):
        goal = "计算「余数」=「总量」-「已用」，「占比」=「已用」÷「总量」，输出列为「占比」「余数」。"
        self.check_result(goal, [["占比", "余数"], [0.25, 9], [0.5, 1]],
                          [["已用", "总量"], [3, 12], [1, 2]])

    def test_derived_expression_feeds_aggregate(self):
        goal = ("「毛重」=「皮重」+「净重」，按「库」分组，求「毛重」合计为「总重」，"
                "求「毛重」的平均值为「均重」（四舍五入保留1位小数），输出列为「库」「均重」「总重」。")
        self.check_result(goal, [["库", "均重", "总重"], ["K", 2.6, 5.1], ["L", 8, 8]],
                          [["库", "净重", "皮重"], ["K", 2, 0.1], ["K", 2, 1], ["L", 7, 1]])

    def test_counting_nulls_and_distinct_values(self):
        goal = "统计「桌号」去重数为「桌数」，统计「桌号」非空数为「登记数」，行数记为「总数」，输出列为「桌数」「登记数」「总数」。"
        self.check_result(goal, [["桌数", "登记数", "总数"], [2, 3, 5]],
                          [["桌号"], [None], ["A"], ["A"], [""], ["B"]])

    def test_composite_groups_and_sorting_ties(self):
        goal = ("按「区」和「档」分组，求「量」最大值为「上限」，「量」最小值记为「下限」，"
                "按「上限」降序，再按「下限」升序，输出列为「区」「档」「下限」「上限」。")
        self.check_result(goal, [["区", "档", "下限", "上限"], ["南", 1, 2, 5], ["北", 1, 3, 5], ["北", 2, 1, 1]],
                          [["量", "区", "档"], [3, "北", 1], [5, "南", 1], [5, "北", 1], [2, "南", 1], [1, "北", 2]])

    def test_renamed_and_permuted_source(self):
        self.check_result("按「辐面」分组，计算「克重」总和命名为「合重」，列顺序为「合重」「辐面」。",
                          [["合重", "辐面"], [9, "R"]], [["克重", "辐面"], [3, "R"], [6, "R"]])

    def test_kind_count_and_shape_must_match(self):
        for tables, kind in (([self.rows], ".txt"), ([self.rows], ""), ([], ".xlsx"),
                             ([self.rows, self.rows], ".xlsx"), ([[["匣号"], []]], ".xlsx"),
                             ([[["匣号", "匣号"], [3, 1]]], ".xlsx")):
            self.assertIsNone(tools55.solve("输出列为「匣号」。", tables, kind))

    def test_missing_ambiguous_or_repeated_labels(self):
        self.fallback("输出列为「支」。", "输出列为「支数」「支数」。", "输出列为「匣号」，输出列为「花房」。",
                      "输出列为「标记」，按「支数」降序。", "筛选「缺项」为「东」，输出列为「花房」。")

    def test_unhandled_condition_never_vanishes(self):
        self.fallback("只保留「标记」为「完成」或「花房」为「南」的行，输出列为「支数」。",
                      "排除南区，输出列为「花房」。", "输出列为「花房」，除非是取消的记录。", "输出列为「标记」，只要最后三条。",
                      "除「花房」为「东」外，输出列为「支数」。")

    def test_no_winner_or_temporal_guess(self):
        self.fallback("按「匣号」去重，输出列为「匣号」「标记」。", "按「匣号」去重保留最新一条，输出列为「花房」。",
                      "只看最近一天，输出列为「匣号」。", "输出列为「单价」，按「单价」降序，并列的取最近一条。",
                      "按「支数」升序，按「匣号」去重保留第一条，输出列为「匣号」。")

    def test_unconsumed_or_conflicting_calculations(self):
        self.fallback("「金额」=「单价」×「支数」，输出列为「匣号」。", "「单价」=「支数」×2，输出列为「单价」。",
                      "按「花房」分组，输出列为「花房」「匣号」。", "按「花房」分组，统计行数为「数」，输出列为「数」。",
                      "按「支数」分组，求「单价」合计为「总」，输出列为「支数」「单价」「总」。")

    def test_permissions_and_additional_actions_are_not_ignored(self):
        self.fallback("输出列为「支数」，不要新建。", "输出列为「支数」，保存为「一.xlsx」，发送给群里。",
                      "如果已授权，输出列为「匣号」。", "输出列为「支数」，再草拟通知。",
                      "能否输出列为「单价」？", "输出列为「单价」，覆盖「旧.xlsx」。")

    def test_ambiguous_files(self):
        self.fallback("根据「甲.xlsx」，输出列为「匣号」，新建「甲.xlsx」。",
                      "根据「甲.xlsx」，根据「乙.xlsx」，输出列为「单价」。",
                      "生成「一.xlsx」，输出列为「支数」，生成「二.xlsx」。")

    def test_unsupported_units_coercion_and_sorting(self):
        self.fallback("将数量换算成千支，输出列为「支数」。", "按「花房」升序，输出列为「花房」。",
                      "筛选「匣号」大于0的行，输出列为「匣号」。", "输出列为「支数」，按「支数」降序，按「支数」升序。",
                      "「折价」=「单价」×90%，输出列为「折价」。")

    def test_no_silent_default_for_unknown_literal_or_missing_value(self):
        self.fallback("筛选「标记」为「已完成」的行，输出列为「匣号」。", "筛选「标记」为待点的行，输出列为「单价」。")
        goal = "筛选「类别」不等于「坏」的记录，输出列为「类别」。"
        self.assertIsNone(tools55.solve(goal, [[["类别"], ["好"], ["坏"], [None]]], ".xlsx"))

    def test_unsafe_or_incomplete_expressions(self):
        self.fallback("计算「值」=sum(「单价」)，输出列为「值」。", "输出列为「匣号”，生成「甲.xlsx」。",
                      "计算「差」=「单价」-，输出列为「差」。", "计算「额」=「支数」*「单价」+10，输出列为「额」。")
        with self.assertRaises(ValueError):
            tools55.solve("输出列为「记录」。", [[["记录"], ["=2+2"]]], ".xlsx")

    def test_exact_but_impossible_arithmetic_fails_closed(self):
        with self.assertRaises(ValueError):
            tools55.solve("计算「值」=「支数」÷0，输出列为「值」。", [self.rows], ".xlsx")

    def test_quoted_punctuation_cannot_be_consumed_as_syntax(self):
        goal = "输出列为「批次去重，保留首条」。"
        tables = [[["批次去重保留首条"], ["P"]]]
        self.assertIsNone(tools55.solve(goal, tables, ".xlsx"))

    def test_numeric_order_cannot_collapse_distinct_textual_keys(self):
        goal = "按「架号」去重，输出列为「架号」，按「架号」升序。"
        self.assertIsNone(tools55.solve(goal, [[["架号"], ["1.0"], ["1"]]], ".xlsx"))
        goal = "按「类」分组，行数为「数」，输出列为「类」「数」。"
        self.assertIsNone(tools55.solve(goal, [[["类"], [8], ["8"]]], ".xlsx"))

    def test_no_rounded_constant_during_translation(self):
        self.fallback("计算「值」=「支数」×123456789123456.12345，输出列为「值」。",
                      "计算「值」=「单价」×0.1234567890123，输出列为「值」。")
