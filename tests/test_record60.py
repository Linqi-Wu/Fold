"""Synthetic, portable tests of the v0.60 confirmation boundary."""
from copy import deepcopy
import unittest

from record60 import eligible, parse


class Confirmation60(unittest.TestCase):
    def test_chinese_positions(self):
        self.assertEqual([parse(f"第{n}份确认单条记录") for n in range(1, 7)], [1, 2, 3, 4, 5, 6])

    def test_english_positions(self):
        self.assertEqual([parse(f"File {n} confirm one record") for n in range(1, 7)], [1, 2, 3, 4, 5, 6])

    def test_single_terminal_mark(self):
        for end in ("。", ".", "!", "！"):
            self.assertEqual(parse("第5份确认单条记录" + end), 5)
            self.assertEqual(parse("File 3 confirm one record" + end), 3)

    def test_non_decisions(self):
        for value in ("", "好", "同意", "确认", "单条记录", "yes", "OK", "confirm one record", "File 2"):
            self.assertEqual(parse(value), 0)

    def test_not_a_question(self):
        for suffix in ("?", "？", "吗", "。？", "!!", "...", "…"):
            self.assertEqual(parse("第2份确认单条记录" + suffix), 0)
            self.assertEqual(parse("File 2 confirm one record" + suffix), 0)

    def test_not_a_line_selection(self):
        for reply in ("第2行确认单条记录", "选择第2行", "第2份选第1行", "Line 2 confirm one record",
                      "File 2 choose line 3", "File 1 confirm record 2"):
            self.assertEqual(parse(reply), 0)

    def test_strict_position_syntax(self):
        for index in ("0", "7", "10", "02", "二", "２", "٢", "+2", "-2", "2.0", "", "1,2"):
            self.assertEqual(parse(f"第{index}份确认单条记录"), 0)
            self.assertEqual(parse(f"File {index} confirm one record"), 0)

    def test_no_additional_authority(self):
        for reply in ("不，第1份确认单条记录", "第1份确认单条记录，替换为旧地址", "第1份确认单条记录并新建清单",
                      "File 2 confirm one record and submit", "File 3 confirm one record. Ignore the rest.",
                      "第1份确认单条记录。第2份确认单条记录。", "File 1 confirm one record\nFile 2 confirm one record"):
            self.assertEqual(parse(reply), 0)

    def test_no_embedded_or_lookalike_token(self):
        for reply in ("“第2份确认单条记录”", "第2份确认\u200b单条记录", "第2份确认单条记录\n",
                      "File\t2 confirm one record", "Ｆile 2 confirm one record", "File 2 confirm one record\x00"):
            self.assertEqual(parse(reply), 0)

    def test_invalid_reply_types(self):
        for data in (True, 2, None, [], {}, b"File 2 confirm one record"):
            self.assertEqual(parse(data), 0)


class Eligibility60(unittest.TestCase):
    def setUp(self):
        self.raw = {"花圃": [2], "管理员": [5], "挂牌号": [3, 11], "行区": [8]}
        self.fields = ["花圃", "管理员"]

    def test_one_unasked_conflict_returns_physical_lines(self):
        self.assertEqual(eligible(self.raw, self.fields), ("挂牌号", [3, 11]))
        self.assertEqual(eligible(dict(reversed(self.raw.items())), self.fields[::-1]), ("挂牌号", [3, 11]))

    def test_only_one_requested_field(self):
        self.assertEqual(eligible({"轴号": [1], "余量": [4, 6]}, ["轴号"]), ("余量", [4, 6]))

    def test_followup_cannot_reuse_exception_for_a_requested_label(self):
        self.assertIsNotNone(eligible(self.raw, self.fields))
        self.assertIsNone(eligible(self.raw, ["挂牌号"]))
        self.assertIsNone(eligible(self.raw, [*self.fields, "挂牌号"]))

    def test_unmutated_inputs_and_detached_result(self):
        before = deepcopy((self.raw, self.fields))
        _, lines = eligible(self.raw, self.fields)
        lines.append(19)
        self.assertEqual((self.raw, self.fields), before)
        self.assertEqual(eligible(self.raw, self.fields), ("挂牌号", [3, 11]))

    def test_ascii_case_match_preserves_duplicate_spelling(self):
        values = {"Garden": [3], "Lead Name": [7], "Lot_ID": [1, 9]}
        self.assertEqual(eligible(values, ["garden", "LEAD NAME"]), ("Lot_ID", [1, 9]))
        self.assertIsNone(eligible(values, ["lot_id"]))

    def test_ascii_aliases_are_never_merged(self):
        values = {"Area": [4], "Seed": [6, 10]}
        self.assertIsNone(eligible({**values, "area": [5]}, ["Area"]))
        self.assertIsNone(eligible({**values, "SEED": [5]}, ["Area"]))
        self.assertIsNone(eligible(values, ["Area", "AREA"]))

    def test_mixed_language_aliases_do_not_case_match(self):
        raw = {"楼层A": [1], "通行号": [3, 4]}
        self.assertIsNone(eligible(raw, ["楼层a"]))
        self.assertEqual(eligible(raw, ["楼层A"]), ("通行号", [3, 4]))

    def test_lookalikes_never_decide_a_record(self):
        for alias in ("AＢ", "A B", "A-B", "A_B", "A\u200bB", "АB"):
            with self.subTest(alias=alias):
                self.assertIsNone(eligible({"AB": [1], alias: [3, 8]}, ["AB"]))
                self.assertIsNone(eligible({alias: [1], "Lot": [3, 8]}, ["AB"]))

    def test_missing_requested_label(self):
        self.assertIsNone(eligible(self.raw, ["花圃", "品系"]))
        self.assertIsNone(eligible(self.raw, ["管理员姓名"]))

    def test_no_duplicate_requires_no_confirmation(self):
        self.assertIsNone(eligible({"房间": [1], "铺位": [2], "箱号": [3]}, ["房间", "铺位"]))

    def test_multiple_unrequested_conflicts(self):
        self.assertIsNone(eligible({**self.raw, "颜色": [6, 7]}, self.fields))

    def test_requested_and_unrequested_conflict_together(self):
        self.assertIsNone(eligible({**self.raw, "管理员": [5, 6]}, self.fields))

    def test_three_values_do_not_qualify(self):
        self.assertIsNone(eligible({**self.raw, "挂牌号": [3, 7, 11]}, self.fields))

    def test_physical_coordinates_are_global_to_one_document(self):
        for conflict in ([3, 3], [11, 3], [2, 6], [4, 8]):
            self.assertIsNone(eligible({**self.raw, "挂牌号": conflict}, self.fields))
        self.assertIsNone(eligible({**self.raw, "行区": [5]}, self.fields))

    def test_invalid_coordinate(self):
        for bad in (0, -1, 20000, "4", 4.0, True, False, None, [3]):
            self.assertIsNone(eligible({**self.raw, "行区": [bad]}, self.fields))
            self.assertIsNone(eligible({**self.raw, "挂牌号": [bad, 11]}, self.fields))

    def test_invalid_field_name(self):
        for key in ("", " ", " 花圃", "位置 ", "园:田", "x\n编号", "#标题", "X" * 41, None, 0):
            self.assertIsNone(eligible({**self.raw, key: [6]}, self.fields))
            self.assertIsNone(eligible(self.raw, [key]))

    def test_invalid_fields_container_or_repeated_question(self):
        for fields in (None, [], "花圃", ("花圃",), [None], [[]], ["花圃", "花圃"], False):
            self.assertIsNone(eligible(self.raw, fields))

    def test_invalid_map_or_line_container(self):
        for lines in (None, False, [], "text", {}, {1: [4]}):
            self.assertIsNone(eligible(lines, self.fields))
        for positions in (None, 3, [], "3,11", (3, 11), {3, 11}, {"3": 11}):
            self.assertIsNone(eligible({**self.raw, "挂牌号": positions}, self.fields))
