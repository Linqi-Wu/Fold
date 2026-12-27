"""Synthetic, portable grammar tests. No source content or inference is required."""
import unittest

from lookup58 import Unclear, parse


class Lookup58(unittest.TestCase):
    def fallback(self, *goals):
        for goal in goals:
            with self.subTest(goal=goal):
                self.assertIsNone(parse(goal, 2))

    def test_counted_chinese_context(self):
        self.assertEqual(parse("这两份材料里，每个站点的负责人是谁？", 2), ["站点", "负责人"])
        self.assertEqual(parse("只读，这两份材料里，每个站点的负责人是谁？", 2), ["站点", "负责人"])

    def test_chinese_file_fields_do_not_add_a_file_column(self):
        self.assertEqual(parse("分别列出每份文件的地点和编号。", 3), ["地点", "编号"])
        for prefix in ("按文件顺序，", "只读，按文件顺序，", "按附件顺序。只读，"):
            self.assertEqual(parse(prefix + "列出每份文件的地点和编号。", 2), ["地点", "编号"])

    def test_individual_entity_marker(self):
        self.assertEqual(parse("这几个站点各自的联系人是什么", 5), ["站点", "联系人"])

    def test_english_question_keeps_entity_first(self):
        self.assertEqual(parse("Who is the lead for each station?", 2), ["station", "lead"])
        for prefix in ("Read only. ", "Read-only: ", "Read only. In file order, "):
            self.assertEqual(parse(prefix + "Who is the lead for each station?", 2), ["station", "lead"])

    def test_english_direct_list_preserves_initialism(self):
        self.assertEqual(parse("List the place and ID for each file.", 2), ["place", "ID"])

    def test_english_prefix_order(self):
        self.assertEqual(parse("For each site, show the manager and phone.", 4), ["site", "manager", "phone"])

    def test_chinese_affixes(self):
        self.assertEqual(parse("请问，在这三份附件中，每台设备的型号和电压分别是什么？", 3), ["设备", "型号", "电压"])
        self.assertEqual(parse("对照这两份文档，分别列出各场馆的馆长和邮编。", 2), ["场馆", "馆长", "邮编"])

    def test_direct_chinese_subject_and_question(self):
        self.assertEqual(parse("这四家书店的经理分别是谁？", 4), ["书店", "经理"])
        self.assertEqual(parse("各个小组的队长是哪位？", 2), ["小组", "队长"])

    def test_chinese_document_locative(self):
        for word in ("里", "中记录的", "中的", "内注明的"):
            self.assertEqual(parse(f"请列出每份文档{word}板号、材质以及厚度。", 2), ["板号", "材质", "厚度"])

    def test_quoted_chinese_exact_labels(self):
        self.assertEqual(parse("逐份列出每个附件的「车次」、「检票口」和「车厢号」。", 2), ["车次", "检票口", "车厢号"])
        self.assertEqual(parse("每个附件的「参与人」和「电话」是什么？", 2), ["参与人", "电话"])

    def test_english_counted_context(self):
        self.assertEqual(parse("In these three documents, what is the Agent ID for each Agency?", 3),
                         ["Agency", "Agent ID"])

    def test_english_every_and_oxford_comma(self):
        self.assertEqual(parse("Please list the Batch, Serial Number, and QC Code from every document.", 6),
                         ["Batch", "Serial Number", "QC Code"])

    def test_english_possessive_scope(self):
        self.assertEqual(parse("What is each Team’s contact person?", 2), ["Team", "contact person"])

    def test_english_counted_scope(self):
        self.assertEqual(parse("List the Header and Reference for each of the four attachments.", 4),
                         ["Header", "Reference"])

    def test_english_group_as_entity_is_not_a_grouping_action(self):
        self.assertEqual(parse("For each Group, give me its Coordinator and Email.", 2),
                         ["Group", "Coordinator", "Email"])

    def test_upper_bound_and_mixed_case(self):
        self.assertEqual(parse("For each District, list Campus, Building, Floor, Wing and Room ID.", 2),
                         ["District", "Campus", "Building", "Floor", "Wing", "Room ID"])

    def test_field_renaming_does_not_change_binding(self):
        for key, value in [("车间", "设备号"), ("产线", "备料员"), ("码头", "泊位号")]:
            self.assertEqual(parse(f"对于每个{key}，请给出{value}。", 2), [key, value])

    def test_count_mismatch_in_context_or_scope(self):
        for goal in ("这三份材料里，每个区域的仓库是什么？", "这4个花棚各自的面积是多少？",
                     "In five documents, list the Person and ID for each file.",
                     "For each of the six files, show Title and Date."):
            with self.subTest(goal=goal), self.assertRaises(Unclear):
                parse(goal, 2)

    def test_both_requires_exactly_two(self):
        text = "From both attachments, list Vendor and Address for each file."
        self.assertEqual(parse(text, 2), ["Vendor", "Address"])
        with self.assertRaises(Unclear):
            parse(text, 3)

    def test_duplicates_and_entity_collision(self):
        for goal in ("各场馆的场馆和电话是什么？", "每份材料的编号、编号分别是什么？",
                     "List ID and id for each file.", "For each Worksite, show Worksite and Code."):
            with self.subTest(goal=goal), self.assertRaises(Unclear):
                parse(goal, 2)

    def test_alternative_fields_need_clarification(self):
        for goal in ("列出每份文档的名字或编号。", "每个场地的主管还是经理是谁？",
                     "List the city or region for each record.", "For each file, show Name/Code."):
            with self.subTest(goal=goal), self.assertRaises(Unclear):
                parse(goal, 2)

    def test_needs_per_record_scope(self):
        self.fallback("这两份材料里，负责人是谁？", "参与人和日期", "负责人和编号是什么？",
                      "Who is the lead?", "List the company and name.", "Give me the ID and email for the files.")

    def test_no_aggregation(self):
        self.fallback("各工厂的平均产量是多少？", "列出每个小组的编号和总计。", "比较各仓库的数量差异。",
                      "Show total capacity for each venue.", "For each file, give the sum and average.")

    def test_no_temporal_conditions(self):
        self.fallback("这两份材料里，每个站点今天的负责人是谁？", "分别列出每份材料的最新名称和编号。",
                      "Who is the current Lead for each station?", "For each site, show Staff and ID as of Monday.",
                      "List City and ID for each file from 2023.")

    def test_no_filters_and_sorting(self):
        self.fallback("各站点的负责人按姓名排序。", "只列出每个站点的合格人员。", "各店的编号和名称，不含关闭的店。",
                      "List the active sites only for each District.", "For each file, list ID and Name sorted by ID.",
                      "For each file, show Title and Author, excluding interns.")

    def test_no_cross_record_inference(self):
        self.fallback("各工厂的厂商是否相同？", "各个部门的负责人有什么区别？", "每份文档的编号和姓名去重。",
                      "For each record, show matching codes.", "List common dates and names for every file.")

    def test_no_rewrite_or_privacy_changes(self):
        self.fallback("各个学校的电话只显示后四位。", "每个场地的负责人和脱敏电话是什么？", "把每份文档的名称和编号翻译成英文。",
                      "For each file, show name and masked ID.", "List initials and phone for every file.")

    def test_no_output_format(self):
        self.fallback("列出每份材料的地点和编号，用表格。", "每个场馆的联系人和地址，输出JSON。",
                      "各站点的负责人和班次，每个一行。", "For each station, give the Lead and Shift in CSV.",
                      "List Name|Code for each document.", "For each site, show the owner in bullet points.")

    def test_no_additional_actions(self):
        self.fallback("每份文件的姓名和邮箱，发给同事。", "每份附件的地点和编号，生成汇报。", "各站点的名称和电话，再给经理发邮件。",
                      "List name and ID for each file and email it.", "For each site, give the manager and send a message.",
                      "For each site, list the contact. Next save a copy.")
        self.fallback("Read only. Save the result. Who is the lead for each station?",
                      "Read only the latest. Who is the lead for each station?", "Read only. Read only. Who is the lead for each station?",
                      "只读并上传，列出每份文件的地点和编号。", "只读，按名称顺序，列出每份文件的地点和编号。",
                      "按文件顺序，列出每份文件的地点和编号，按日期排。", "只读，按文件顺序，列出每份文件的地点和编号，再寄出。")

    def test_unsupported_shape(self):
        self.fallback("每份文档的标题是什么？", "List the name for each file.",
                      "For each room, list City, Block, Floor, Chair, Desk and Row ID.",
                      "每份文档的区域、代号、房号、班次、电话、名称、标签。")

    def test_invalid_inputs(self):
        for count in (0, 1, True, 7, "2"):
            self.assertIsNone(parse("每个场地的编号是什么？", count))
        for value in (None, [], 23, "", "各学校的号\x00码", "各学校的" + "号" * 500):
            self.assertIsNone(parse(value, 2))

    def test_ambiguity_class_is_a_value_error(self):
        self.assertTrue(issubclass(Unclear, ValueError))
        with self.assertRaisesRegex(Unclear, "3.*2"):
            parse("这三份材料里，每个站点的负责人是谁？", 2)
