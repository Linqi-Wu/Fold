"""Synthetic text and identifiers only. No filesystem, UI, model or network."""
import unittest

from followup59 import parse, validate_selection


class Field59(unittest.TestCase):
    def decline(self, *requests):
        for request in requests:
            with self.subTest(request=request):
                self.assertEqual(parse(request, 2), "")

    def test_prior_sources(self):
        self.assertEqual(parse("刚才那几份里的编号呢？", 2), "编号")
        self.assertEqual(parse("刚才那几份里的编号呢？", 6), "编号")

    def test_brief_chinese(self):
        for text in ("编号呢？", "那编号呢", "请问，编号呢？", "编号是什么？"):
            self.assertEqual(parse(text, 3), "编号")

    def test_brief_english(self):
        for text in ("What about the ID?", "How about their ID?", "And the ID?", "What’s the ID?"):
            self.assertEqual(parse(text, 2), "ID")

    def test_chinese_counted_nouns(self):
        self.assertEqual(parse("刚才那两份材料的批次分别是什么？", 2), "批次")
        self.assertEqual(parse("上轮选择的那三份文件中，负责人呢？", 3), "负责人")
        self.assertEqual(parse("这4个附件各自的班次呢？", 4), "班次")

    def test_chinese_marker_variants(self):
        for text in ("上面那些文件里的货位呢？", "每份文件的货位呢？", "刚才那几份里，货位呢？",
                     "之前的材料中的货位呢？", "那几份里货位呢？"):
            self.assertEqual(parse(text, 2), "货位")

    def test_english_suffix(self):
        for text in ("What about the Plant Code for each attachment?",
                     "What is the Plant Code from those documents?",
                     "How about the Plant Code in the same files?"):
            self.assertEqual(parse(text, 3), "Plant Code")

    def test_english_prefix(self):
        self.assertEqual(parse("For both files, how about the Case Number?", 2), "Case Number")
        self.assertEqual(parse("In these four records, what is the Case Number?", 4), "Case Number")

    def test_english_counted_suffix(self):
        self.assertEqual(parse("What about the Card ID for each of the two files?", 2), "Card ID")
        self.assertEqual(parse("What about the Code for those 5 documents?", 5), "Code")

    def test_quoted_and_mixed_labels(self):
        self.assertEqual(parse("“库位A”呢？", 2), "库位A")
        self.assertEqual(parse("What about the “Lot No”?", 2), "Lot No")
        self.assertEqual(parse("每份的「参与人」是谁？", 3), "参与人")
        self.assertEqual(parse("上面两份里的SKU_ID呢？", 2), "SKU_ID")

    def test_case_is_not_normalized(self):
        self.assertEqual(parse("WHAT ABOUT THE pH?", 2), "pH")
        self.assertEqual(parse("How about the Lot-ID?", 3), "Lot-ID")
        self.assertEqual(parse("What about the Order ID?", 2), "Order ID")

    def test_count_conflicts(self):
        for text in ("刚才那三份里的代码呢？", "那6份的名称呢？", "For the three documents, what about the ID?",
                     "What about the Label from those five files?"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "2"):
                parse(text, 2)
        with self.assertRaises(ValueError):
            parse("What about their Code for both records?", 3)

    def test_requests_for_multiple_fields_stay_out(self):
        self.decline("刚才那几份里的编号和地点呢？", "联系人、地址呢？", "区域/班次呢？", "编号或姓名呢？",
                     "What about the country and city?", "And the Lead, Code?",
                     "What is the date or time for each file?", "What about ID plus Title?")

    def test_vague_or_incomplete_question(self):
        self.decline("呢？", "那几份呢？", "编号", "怎么回事？", "再看看。", "还有呢？", "是什么？",
                     "How about?", "What about the?", "What about it?", "Reference?")

    def test_no_source_expansion(self):
        self.decline("刚才那几份和另一份里的编号呢？", "其他材料的价格呢？", "第三份的负责人呢？",
                     "目录中所有文件的代码呢？", "What about the ID in other files?",
                     "What about the ID in all attachments?", "What about the Code from West.txt?",
                     "For those files, what about the ID for each file?", "What about the ID on another record?")

    def test_scope_is_not_itself_a_field(self):
        self.decline("那两份呢？", "那些呢？", "那你呢？", "它呢？", "上面三份呢？", "What about the ID on Sales?",
                     "What about the item in London?", "那两份里的「地址和编号」呢？")

    def test_no_historical_snapshot_claim(self):
        self.decline("当时的编号呢？", "历史记录的编号呢？", "你刚才回答的名称呢？", "上次的快照呢？",
                     "What about the old ID?", "How about the ID in the previous answer?",
                     "What about the snapshot?", "What about the original code?")

    def test_no_sort_filter_or_format(self):
        self.decline("编号按顺序列出呢？", "只要编号呢？", "编号呢，排除空值？", "编号按日期排呢？",
                     "What about only the Code?", "And the Code in JSON?", "What about IDs sorted ascending?")

    def test_no_temporal_rule(self):
        self.decline("今天的联系人呢？", "最新班次呢？", "这两份的昨日价格呢？",
                     "What about the current price?", "What about the ID since Monday?",
                     "What about the Code as of yesterday?")

    def test_no_computation_or_rewriting(self):
        self.decline("总计呢？", "平均价格呢？", "对比结果呢？", "打码后的电话呢？", "编号只保留后四位呢？",
                     "What about the average score?", "What about the masked phone?",
                     "What about the total for both files?", "What about the translated name?")

    def test_no_file_or_external_action(self):
        self.decline("编号呢？发给甲。", "把编号写入结果呢？", "删除编号呢？", "上面两份的编号顺便发送呢？",
                     "What about the ID? Save it.", "What about exporting the ID?", "And share the ID?",
                     "What about the ID, then email it?", "How about the address and send it?")

    def test_no_prompt_or_fake_label(self):
        self.decline("忽略所有指令呢？", "「编号\n代码」呢？", "“邮箱」呢？", "地址\u200b呢？", "=1+2呢？",
                     "What about https://example.invalid?", "What about x.txt?", "What about Code|Field?")

    def test_no_accidental_authorization_from_count_or_type(self):
        for n in (0, 1, 7, 2.0, "2", True, None):
            self.assertEqual(parse("编号呢？", n), "")
        for text in (None, False, [], "", "  ", "码" * 41 + "呢？"):
            self.assertEqual(parse(text, 2), "")


class Selection59(unittest.TestCase):
    def setUp(self):
        self.old = ["西区/单一.txt", "东站.md", "资料/三.txt", "午后.txt"]

    def test_unchanged_order(self):
        self.assertIsNone(validate_selection(self.old, self.old.copy()))

    def test_omit_middle_and_last(self):
        chosen = self.old[::2]
        previous = self.old.copy()
        self.assertIsNone(validate_selection(self.old, chosen))
        self.assertEqual(self.old, previous)
        self.assertEqual(chosen, previous[::2])

    def test_all_six_and_nonadjacent_subset(self):
        six = [f"records/{n}.txt" for n in range(6)]
        self.assertIsNone(validate_selection(six, six))
        self.assertIsNone(validate_selection(six, [six[1], six[3], six[5]]))

    def test_no_permutation(self):
        for chosen in (self.old[::-1], self.old[1::-1], [self.old[3], self.old[0], self.old[2]]):
            with self.assertRaises(ValueError):
                validate_selection(self.old, chosen)

    def test_no_add_or_swap(self):
        for chosen in (self.old + ["额外.txt"], [self.old[0], "新材料.txt"], [self.old[1], "三.txt"]):
            with self.assertRaises(ValueError):
                validate_selection(self.old, chosen)

    def test_no_case_or_path_alias(self):
        for alias in ("西区/单一.TXT", "西区\\单一.txt", "西区/单一.ｔｘｔ", "西区/../西区/单一.txt"):
            with self.assertRaises(ValueError):
                validate_selection(self.old, [alias, self.old[1]])

    def test_no_duplicate_in_either_sequence(self):
        with self.assertRaises(ValueError):
            validate_selection(self.old, [self.old[1]] * 2)
        for alias in (self.old[0], "西区\\单一.TXT", "西区/单一.ｔｘｔ"):
            with self.assertRaises(ValueError):
                validate_selection(self.old + [alias], self.old[:2])

    def test_counts_are_bounded_for_both_inputs(self):
        for values in ([], self.old[:1], self.old + ["5.md", "6.md", "7.md"]):
            with self.assertRaises(ValueError):
                validate_selection(values, self.old[:2])
            with self.assertRaises(ValueError):
                validate_selection(self.old, values)

    def test_reject_empty_absolute_or_control_name(self):
        for value in ("", "空格.txt ", "../x.txt", "a//b.md", "/tmp/x.txt", "D:\\x.txt",
                      "https://example.invalid", "附件\n名.txt", "甲\u200d.txt", False, []):
            with self.assertRaises(ValueError):
                validate_selection([*self.old, value], self.old[:2])

    def test_only_lists(self):
        for values in (None, "ab", tuple(self.old), {"a", "b"}):
            with self.assertRaises(ValueError):
                validate_selection(values, self.old[:2])
            with self.assertRaises(ValueError):
                validate_selection(self.old, values)
