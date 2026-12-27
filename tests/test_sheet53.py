"""Synthetic, in-memory worksheet checks. No files, models or desktop session."""
import copy
import json
from unittest import TestCase

from sheet53 import SPEC, execute


class Sheet53(TestCase):
    def setUp(self):
        self.tables = [[["单号", "组", "料号", "数量", "状态"],
                        ["017", "蓝", "A", "10", "撤销"],
                        ["017", "蓝", "A", "2", "有效"],
                        ["018", "蓝", "B", "1", "有效"],
                        ["019", "黄", "A", "4", "有效"],
                        ["018", "蓝", "B", "1", "有效"]],
                       [["编号", "单价"], ["A", "3.005"], ["B", "0.995"]]]
        self.example = json.loads(SPEC.splitlines()[1])
        self.plain = {"select": [["单号", "$单号"]]}

    def test_prompt_example_is_executable_and_repeatable(self):
        snapshot = copy.deepcopy((self.example, self.tables))
        for i in range(2):
            result = execute(self.example, self.tables)
            self.assertEqual(result, [["组", "金额"], ["黄", 12.02], ["蓝", 7.01]])
            self.assertIs(type(result[2][1]), float)
            result[0][1] = "caller edit"
            self.assertEqual(snapshot, (self.example, self.tables))

    def test_source_selection_distinct_and_stable_order(self):
        plan = {"distinct": ["单号"], "order": [["份", "desc"], ["号", "asc"]],
                "select": [["号", "$单号"], ["份", ["num", "$数量"]]]}
        data = execute(plan, self.tables)
        self.assertEqual(data, [["号", "份"], ["017", 10], ["019", 4], ["018", 1]])
        self.assertIs(type(data[1][1]), int)
        self.assertEqual(execute({"table": 1, "select": [["价", "$单价"]]}, self.tables),
                         [["价"], ["3.005"], ["0.995"]])

    def test_aggregates_and_expression_over_aggregates(self):
        plan = {"group": [], "where": ["ne", "$状态", "撤销"],
                "select": [["笔", ["count"]], ["订单", ["unique", "$单号"]],
                           ["最少", ["min", "$数量"]], ["最多", ["max", "$数量"]],
                           ["均量", ["avg", "$数量"]],
                           ["每单", ["round", ["div", ["sum", "$数量"], ["unique", "$单号"]], 2]]]}
        self.assertEqual(execute(plan, self.tables), [["笔", "订单", "最少", "最多", "均量", "每单"],
                                                      [4, 3, 1, 4, 2, 2.67]])

    def test_join_modes_only_unique_typed_keys(self):
        self.tables[1].pop()
        plan = {"join": {"table": 1, "on": ["料号", "编号"]},
                "group": [], "select": [["总", ["count"]], ["有价", ["count", "$right.单价"]]]}
        self.assertEqual(execute(plan, self.tables), [["总", "有价"], [3, 3]])
        plan["join"]["how"] = "left"
        self.assertEqual(execute(plan, self.tables), [["总", "有价"], [5, 3]])
        for value in ("A", 1, None, ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                execute(plan, [self.tables[0], self.tables[1] + [[value, 5]]])

    def test_right_names_and_missing_value_guard(self):
        plan = {"join": {"table": 1, "on": ["编号", "编号"], "how": "left"},
                "select": [["编号", "$编号"], ["左", "$数"], ["右", "$right.数"],
                           ["和", ["if", ["eq", "$right.数", None], "$数",
                                  ["add", "$数", "$right.数"]]]]}
        data = [[["编号", "数"], ["02", 3], ["01", 6]], [["编号", "数"], ["01", 8]]]
        self.assertEqual(execute(plan, data), [["编号", "左", "右", "和"], ["02", 3, None, 3],
                                               ["01", 6, 8, 14]])

    def test_lazy_conditions_and_half_up_rounding(self):
        plan = {"where": ["and", ["not", ["lt", "$量", 0]],
                          ["or", ["eq", "$量", 0], ["ge", ["div", 5, "$量"], 1]]],
                "select": [["结果", ["if", ["gt", "$量", 0],
                                   ["round", ["div", ["sub", 0, "$额"], "$量"], 2], "待定"]]]}
        self.assertEqual(execute(plan, [[["量", "额"], [0, "略"], [1, 2.675], [7, 1], [2, "-4.01"]]]),
                         [["结果"], ["待定"], [-2.68], [2.01]])

    def test_decimal_accuracy_and_preserved_identifiers(self):
        plan = {"select": [["结果", ["add", "$额", 0.2]], ["编号", "$号"]]}
        self.assertEqual(execute(plan, [[["额", "号"], ["0.1", "00012"]]]),
                         [["结果", "编号"], [0.3, "00012"]])
        with self.assertRaises(ValueError):
            execute(plan, [[["额", "号"], ["00012", "00012"]]])

    def test_numeric_range_comparisons_on_office_reader_text(self):
        plan = {"where": ["gt", "$数量", "$门槛"], "select": [["编号", "$编号"]]}
        data = [[["编号", "数量", "门槛"], ["07", "12", "3"], ["08", "9", "10"]]]
        self.assertEqual(execute(plan, data), [["编号"], ["07"]])
        plan["where"] = ["eq", "$编号", "7"]
        with self.assertRaises(ValueError):
            execute(plan, data)

    def test_whitespace_key_does_not_silently_drop_a_match(self):
        plan = {"join": {"table": 1, "on": ["料号", "编号"]}, **self.plain}
        self.tables[1][1][0] = " A"
        with self.assertRaises(ValueError):
            execute(plan, self.tables)

    def test_key_sort_order_multi_field_and_stable_ties(self):
        plan = {"order": [["组", "asc"], ["数", "desc"]],
                "select": [["组", "$组"], ["数", "$数"], ["批", "$批"]]}
        data = [[["组", "数", "批"], ["B", 3, 1], ["A", 1, 2], ["A", 2, 3], ["A", 2, 4]]]
        self.assertEqual(execute(plan, data), [["组", "数", "批"], ["A", 2, 3], ["A", 2, 4],
                                               ["A", 1, 2], ["B", 3, 1]])

    def test_reject_invalid_tables_and_unused_unsafe_cells(self):
        for table in ([], [["单号"]], [["单号"], []], [["单号"], [1, 2]],
                      [[1], [1]], [["单号", "单号"], [1, 1]],
                      [["单号", "A", "ａ"], [1, 2, 3]], [["单号", "right.单号"], [1, 2]],
                      [["单号"]] + [[1]] * 100, [["单号"] + list(map(str, range(24))), [1] * 25]):
            with self.subTest(table=table[:1]), self.assertRaises(ValueError):
                execute(self.plain, [table])
        for x in (True, [], {}, "\x00", "\ufeff=1", "\t  @SUM(1)", "+foo", "－cmd", "-1+5",
                  "＝1", "=cmd", "a" * 501, float("nan"), float("inf"), -10**15, 10**5000):
            with self.subTest(kind=type(x)), self.assertRaises(ValueError):
                execute(self.plain, [self.tables[0], [["忽略"], [x]]])
        with self.assertRaises(ValueError):
            execute(self.plain, self.tables * 3)

    def test_reject_bad_plans(self):
        for change in ({"table": -1}, {"table": True}, {"table": "0"}, {"table": 2},
                       {"url": "https://example.invalid"}, {"file": "test.csv"},
                       {"where": ["eq", "$状态", "不存在"]}, {"where": "假"},
                       {"distinct": []}, {"distinct": ["单号", "单号"]}, {"distinct": ["未定义"]},
                       {"join": {"table": 0, "on": ["组", "组"]}},
                       {"join": {"table": 1, "on": ["料号", "编号"], "how": "outer"}},
                       {"join": {"table": 1, "on": ["料号", "编号"], "extra": 1}},
                       {"group": ["组"]}, {"group": None}, {"group": []},
                       {"order": [["组", "asc"]]}, {"order": [["单号", "descending"]]},
                       {"select": [["号", "$单号"], ["号", "$组"]]},
                       {"select": [["=1", "$单号"]]}, {"select": [["号", "单号"]]},
                       {"select": []}, {"select": [["号", "$单号"]] * 25}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                execute({**self.plain, **change}, self.tables)

    def test_reject_unknown_invalid_and_unsafe_expressions(self):
        for expr in (["unknown", "$单号"], ["eval", "3+2"], ["__import__", "os"], ["num", "$单号"],
                     ["add", 1], ["add", "$组", 1], ["div", "$数量", 0], ["sum", "$数量"],
                     ["mul", "$数量", 10**14], ["round", "$数量", 9], ["round", "$数量", 0.1],
                     ["eq", "$单号", "018"], ["if", ["eq", 1, 1], "$单号", "$无此列"],
                     ["if", ["eq", 1, 1], "$单号", ["exec", "pass"]],
                     "=SUM(1)", "https://example.invalid", r"C:\foo", ["a" * 100], [], {}, True):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                execute({"select": [["组", "$组"], ["值", expr]]}, self.tables)
        with self.assertRaises(ValueError):
            execute({"group": [], "select": [["值", ["sum", ["sum", "$数量"]]]]}, self.tables)

    def test_reject_excessive_depth_and_work(self):
        expr = "$数量"
        for _ in range(8):
            expr = ["add", expr, expr]
        cycle = ["num"]
        cycle.append(cycle)
        for value in [expr, cycle]:
            with self.assertRaises(ValueError):
                execute({"select": [["量", value]]}, self.tables)
