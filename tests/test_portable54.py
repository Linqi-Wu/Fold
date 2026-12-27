"""Independent deterministic checks of the public sheet53 API, entirely in memory."""
from copy import deepcopy
import unittest

import sheet53


class Portable54(unittest.TestCase):
    # Transformations and isolation

    def test_column_permutation_preserves_named_calculation(self):
        plan = {"select": [["架", "$架"], ["余量", ["sub", "$上限", "$在库"]]]}
        a = [["架", "上限", "在库"], ["F", 7, 5], ["K", 8, 1]]
        b = [["在库", "架", "上限"], [5, "F", 7], [1, "K", 8]]
        for tab in (a, b):
            self.assertEqual(sheet53.execute(plan, [tab]), [["架", "余量"], ["F", 2], ["K", 7]])

    def test_sorted_groups_ignore_input_order(self):
        plan = {"group": ["片区"], "select": [["区", "$片区"], ["件", ["sum", "$件"]]],
                "order": [["件", "desc"], ["区", "asc"]]}
        rows = [["Y", 7], ["Z", 3], ["Y", 1], ["X", 8], ["Z", 7]]
        for shift in range(len(rows)):
            tab = [["片区", "件"]] + rows[shift:] + rows[:shift]
            self.assertEqual(sheet53.execute(plan, [tab]), [["区", "件"], ["Z", 10], ["X", 8], ["Y", 8]])

    def test_split_line_preserves_weighted_cost(self):
        plan = {"group": [], "select": [["支出", ["sum", ["mul", "$卷数", "$每卷"]]]]}
        for lines in ([["12", "0.35"]], [[5, 0.35], [4, 0.35], [3, 0.35]]):
            tab = [["卷数", "每卷"], [3, "1.20"]] + lines
            self.assertEqual(sheet53.execute(plan, [tab]), [["支出"], [7.8]])

    def test_compound_dedup_is_idempotent(self):
        plan = {"distinct": ["路线", "站点"], "select": [["路线", "$路线"], ["站点", "$站点"], ["序", "$序"]]}
        tab = [["路线", "站点", "序"], ["A", "BC", 1], ["AB", "C", 2], ["A", "BC", 9], ["A", "C", 4]]
        once = sheet53.execute(plan, [tab])
        self.assertEqual(once, [tab[0], tab[1], tab[2], tab[4]])
        self.assertEqual(sheet53.execute(plan, [once]), once)

    def test_success_detaches_aliased_source_rows_and_plan(self):
        row = ["纱线", 5]
        tables = [[["材料", "米"], row, row]]
        plan = {"select": [["材料", "$材料"], ["厘米", ["mul", "$米", 100]]]}
        before = deepcopy((plan, tables))
        result = sheet53.execute(plan, tables)
        result[0][1] = "changed"
        result[1][1] = 0
        self.assertEqual(result[2], ["纱线", 500])
        self.assertEqual((plan, tables), before)

    def test_late_failure_preserves_inputs(self):
        tables = [[["柜", "箱"], ["A", 2], ["B", 0]], [["柜", "件"], ["B", 6], ["A", 8]]]
        plan = {"join": {"table": 1, "on": ["柜", "柜"]},
                "select": [["每箱", ["div", "$right.件", "$箱"]]]}
        before = deepcopy((plan, tables))
        with self.assertRaises(ValueError):
            sheet53.execute(plan, tables)
        self.assertEqual((plan, tables), before)

    def test_join_does_not_reuse_previous_lookup(self):
        plan = {"join": {"table": 1, "on": ["码", "码"]}, "select": [["色", "$right.色"]]}
        left = [["码"], ["P"]]
        for color in ("青", "橙", "青"):
            result = sheet53.execute(plan, [left, [["码", "色"], ["P", color]]])
            self.assertEqual(result, [["色"], [color]])

    def test_unchosen_sheet_does_not_supply_same_named_fields(self):
        tables = [[["课", "人数"], ["旧", 88]], [["课", "人数"], ["新", 20]]]
        plan = {"table": 1, "where": ["le", "$人数", 24], "select": [["课程", "$课"]]}
        self.assertEqual(sheet53.execute(plan, tables), [["课程"], ["新"]])
        tables[0][1] = ["另", 19]
        self.assertEqual(sheet53.execute(plan, tables), [["课程"], ["新"]])

    # Compositions across different source shapes

    def test_right_key_anti_join_separates_null_payload_from_missing_record(self):
        tables = [[["工位"], ["04"], ["05"], ["06"]], [["席", "备注"], ["04", None], ["06", ""]]]
        plan = {"join": {"table": 1, "how": "left", "on": ["工位", "席"]},
                "where": ["eq", "$right.席", None], "select": [["未登记", "$工位"]]}
        self.assertEqual(sheet53.execute(plan, tables), [["未登记"], ["05"]])

    def test_join_to_earlier_table_and_group_by_right_attribute(self):
        tables = [[["棚", "园"], ["A", "溪"], ["B", "湖"], ["C", "溪"]],
                  [["批次"], ["备份"]], [["房", "株"], ["C", 6], ["A", 8], ["B", 4]]]
        plan = {"table": 2, "join": {"table": 0, "on": ["房", "棚"]}, "group": ["right.园"],
                "select": [["园", "$right.园"], ["总株", ["sum", "$株"]]], "order": [["总株", "asc"]]}
        self.assertEqual(sheet53.execute(plan, tables), [["园", "总株"], ["湖", 4], ["溪", 14]])

    def test_filter_right_status_before_first_eligible_pick(self):
        tables = [[["船", "港"], ["S", "X"], ["S", "Y"], ["S", "Z"], ["T", "Y"]],
                  [["港", "通行"], ["X", "否"], ["Y", "是"], ["Z", "是"]]]
        plan = {"join": {"table": 1, "on": ["港", "港"]}, "where": ["eq", "$right.通行", "是"],
                "distinct": ["船"], "select": [["船", "$船"], ["首港", "$港"]]}
        self.assertEqual(sheet53.execute(plan, tables), [["船", "首港"], ["S", "Y"], ["T", "Y"]])

    def test_two_level_group_with_conditional_tally(self):
        table = [["库", "班", "报废"], ["北", 1, 2], ["北", 1, 0], ["南", 1, 0], ["北", 2, 1]]
        plan = {"group": ["库", "班"], "select": [["库", "$库"], ["班", "$班"],
                ["异常批", ["sum", ["if", ["gt", "$报废", 0], 1, 0]]], ["总批", ["count"]]]}
        self.assertEqual(sheet53.execute(plan, [table]),
                         [["库", "班", "异常批", "总批"], ["北", 1, 1, 2], ["南", 1, 0, 1], ["北", 2, 1, 1]])

    def test_weighted_ratio_with_empty_group_denominator(self):
        table = [["渠", "回", "发"], ["甲", 1, 1], ["甲", 1, 7], ["乙", 0, 0]]
        sent = ["sum", "$发"]
        rate = ["if", ["eq", sent, 0], "未发", ["mul", 100, ["div", ["sum", "$回"], sent]]]
        plan = {"group": ["渠"], "select": [["渠", "$渠"], ["百分比", rate]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["渠", "百分比"], ["甲", 25], ["乙", "未发"]])

    def test_count_ignores_missing_but_keeps_zero(self):
        table = [["读数"], [None], [0], [""], [1], [0]]
        plan = {"group": [], "select": [["记录", ["count"]], ["采集", ["count", "$读数"]],
                                         ["不同", ["unique", "$读数"]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["记录", "采集", "不同"], [5, 3, 2]])

    def test_interval_membership_excludes_upper_endpoint(self):
        table = [["时刻"], ["08:59"], ["09:00"], ["10:30"], ["11:00"]]
        plan = {"where": ["and", ["ge", "$时刻", "09:00"], ["lt", "$时刻", "11:00"]],
                "select": [["签到", "$时刻"]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["签到"], ["09:00"], ["10:30"]])

    def test_group_spread_uses_numeric_text_extremes(self):
        table = [["线", "读数"], ["L", "11.8"], ["K", "5"], ["L", "2.3"], ["L", "9.5"]]
        plan = {"group": ["线"], "select": [["线", "$线"],
                ["极差", ["sub", ["max", "$读数"], ["min", "$读数"]]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["线", "极差"], ["L", 9.5], ["K", 0]])

    # Exact arithmetic and boundaries

    def test_rounding_position_is_significant(self):
        table = [["费用"], ["0.005"], ["0.005"]]
        plan = {"group": [], "select": [["逐笔", ["sum", ["round", "$费用", 2]]],
                                         ["统一", ["round", ["sum", "$费用"], 2]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["逐笔", "统一"], [0.02, 0.01]])

    def test_eighth_decimal_half_ties_are_symmetric(self):
        table = [["差"], ["0.000000005"], ["-0.000000005"], ["0.000000004"]]
        plan = {"select": [["修约", ["round", "$差", 8]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["修约"], [1e-8], [-1e-8], [0]])

    def test_nonterminating_intermediate_cancels_exactly(self):
        table = [["基数"], [1], [41], [-23]]
        plan = {"select": [["恢复", ["mul", 7, ["div", "$基数", 7]]]]}
        result = sheet53.execute(plan, [table])
        self.assertEqual(result, [["恢复"], [1], [41], [-23]])
        self.assertTrue(all(type(r[0]) is int for r in result[1:]))

    def test_zero_place_rounding_crosses_zero(self):
        table = [["偏移"], [-1.5], [-0.5], [0], [0.5], [1.5]]
        plan = {"select": [["格", ["round", "$偏移", 0]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["格"], [-2], [-1], [0], [1], [2]])

    def test_maximum_integer_retains_type_and_long_code_retains_text(self):
        table = [["号", "值"], ["00001234567891234567", "999999999999999"]]
        plan = {"select": [["号", "$号"], ["值", ["num", "$值"]]]}
        result = sheet53.execute(plan, [table])
        self.assertEqual(result, [["号", "值"], ["00001234567891234567", 999999999999999]])
        self.assertIs(type(result[1][1]), int)

    def test_intermediate_overflow_cannot_be_hidden_by_later_subtraction(self):
        table = [["量"], [999999999999999]]
        plan = {"select": [["量", ["sub", ["add", "$量", 1], 1]]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_fractional_loss_on_output_is_rejected(self):
        table = [["整"], [100000000000000]]
        plan = {"select": [["含尾数", ["add", "$整", 0.01]]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_decimal_cancellation_in_filter(self):
        table = [["标签", "入", "出"], ["齐", 0.3, 0.2], ["差", 0.3001, 0.2]]
        plan = {"where": ["eq", ["sub", "$入", "$出"], 0.1], "select": [["匹配", "$标签"]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["匹配"], ["齐"]])

    # Ambiguity and resource limits

    def test_duplicate_numeric_lookup_keys_even_when_unmatched(self):
        tables = [[["箱"], [7]], [["码"], [7], [4], [4.0]]]
        plan = {"join": {"table": 1, "on": ["箱", "码"]}, "select": [["箱", "$箱"]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, tables)

    def test_group_does_not_guess_blank_key(self):
        table = [["店", "退件"], ["N", 2], ["", 1]]
        plan = {"group": ["店"], "select": [["店", "$店"], ["退", ["sum", "$退件"]]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_text_and_number_sort_keys_require_explicit_conversion(self):
        table = [["位次"], ["3"], [12]]
        plan = {"select": [["顺序", "$位次"]], "order": [["顺序", "asc"]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])
        plan["select"] = [["顺序", ["num", "$位次"]]]
        self.assertEqual(sheet53.execute(plan, [table]), [["顺序"], [3], [12]])

    def test_group_aggregate_cannot_read_first_nonkey_item(self):
        table = [["社", "成员"], ["云", "阿丁"], ["云", "小黎"]]
        plan = {"group": ["社"], "select": [["人数", ["count"]],
                ["代表", ["if", ["gt", ["count"], 1], "$成员", "无"]]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_null_cannot_be_ranked_as_zero(self):
        table = [["温度"], [None], [0]]
        plan = {"where": ["le", "$温度", 0], "select": [["温度", "$温度"]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_confusable_output_names_are_not_aliases(self):
        table = [["端口"], ["P5"]]
        plan = {"select": [["Slot", "$端口"], ["ＳＬＯＴ", "$端口"]]}
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table])

    def test_row_budget_counts_header(self):
        table = [["号"]] + [[i] for i in range(99)]
        plan = {"group": [], "select": [["笔数", ["count"]]]}
        self.assertEqual(sheet53.execute(plan, [table]), [["笔数"], [99]])
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [table + [[99]]])

    def test_max_columns_no_truncation(self):
        names = ["c" + str(i) for i in range(24)]
        table = [names, list(range(24))]
        plan = {"select": [[k, "$" + k] for k in reversed(names)]}
        self.assertEqual(sheet53.execute(plan, [table]), [names[::-1], list(range(23, -1, -1))])
        with self.assertRaises(ValueError):
            sheet53.execute(plan, [[names + ["extra"], table[1] + [24]]])
