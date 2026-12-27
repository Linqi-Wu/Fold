"""Public, deterministic examples. No file system access or live inference."""
from unittest import TestCase

import allow70
from report_retry75 import prompt, replacement


class ReportRename(TestCase):
    zh = '把刚才的核对结果保存为“旧报告.txt”。'
    en = 'Save the last comparison as "Old Note.md".'

    def resolve(self, answer, first=None):
        request = first or self.zh
        return replacement(request, prompt(request), answer)

    def refuse(self, *answers):
        for answer in answers:
            with self.subTest(answer=answer), self.assertRaises(ValueError):
                self.resolve(answer)

    def test_chinese_name(self):
        self.assertEqual(self.resolve('新文件名是“报告 001.md”。'), '报告 001.md')

    def test_english_name(self):
        self.assertEqual(self.resolve('New filename: "New List.txt".', self.en), 'New List.txt')

    def test_cast_does_not_change_original_code_points(self):
        self.assertEqual(self.resolve('新文件名为“对照２０２６.txt”'), '对照２０２６.txt')

    def test_full_save_again(self):
        self.assertEqual(self.resolve(self.en), 'Old Note.md')
        self.assertEqual(self.resolve(self.zh, self.en), '旧报告.txt')

    def test_bilingual_followup(self):
        self.assertEqual(self.resolve('New file name is "Case.MD".'), 'Case.MD')
        self.assertEqual(self.resolve('新文件名是“航次.txt”', self.en), '航次.txt')

    def test_prompt_explains_approval(self):
        self.assertIn('旧报告.txt', prompt(self.zh))
        self.assertIn('批准', prompt(self.zh))
        self.assertIn('Old Note.md', prompt(self.en))
        self.assertIn('approving', prompt(self.en))

    def test_prompt_is_not_a_command(self):
        with self.assertRaises(ValueError):
            prompt('新建“旧报告.txt”，内容为“abc”。')
        self.refuse(prompt(self.zh))

    def test_prompt_from_another_request(self):
        with self.assertRaises(ValueError):
            replacement(self.zh, prompt(self.en), '新文件名是“新.txt”。')

    def test_changed_prompt(self):
        with self.assertRaises(ValueError):
            replacement(self.zh, prompt(self.zh)+'!', '新文件名是“新.txt”。')

    def test_identical_destination(self):
        self.refuse(self.zh, '新文件名是“旧报告.txt”。', '新文件名是“旧报告.TXT”。')

    def test_normalized_collision(self):
        for name in ('Old Note.MD', 'old note.md', 'Ｏld Note.md'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.resolve(f'New filename: "{name}".', self.en)

    def test_ambiguous_destination(self):
        self.refuse('新文件名是新.txt或旧.md', 'New filename: "Blue.txt" or "Green.md".', '新建.txt')

    def test_additional_instructions(self):
        self.refuse('新文件名是“新.txt”，再覆盖旧报告。','New filename: "Copy.md". Send it.',
                    '新文件名是“新.txt”。\n删除原件。')

    def test_escapes(self):
        self.refuse('新文件名是“..\\输出.txt”。', 'New filename: "/tmp/one.txt".',
                    'New filename: "x.txt:other".', '新文件名是“E:/工作/旧.txt”。')

    def test_reserved_or_nontext(self):
        self.refuse('新文件名是“COM1.md”', 'New filename: "aux.txt".',
                    '新文件名是“账目.xls”', 'New filename: "report.pdf".')

    def test_cancel_or_consent_is_not_a_name(self):
        self.refuse('取消保存', 'Cancel this save.', '批准', 'Yes', '继续', 'OK')

    def test_no_text_import(self):
        self.refuse('正文是“新.txt”。', 'The text is "Hi".',
                    '新建“新.txt”，内容为“另一项”。')

    def test_label_cannot_be_repaired_by_removing_controls(self):
        self.refuse('新文件\u200b名是“新.txt”。', 'New filename: "Blue\tDay.md".', '新文件名是“新.txt”。\x00')

    def test_thread_only_request(self):
        msg=dict(action='ask', mode='smart', thread47='c'*32, text=self.zh, preview=False)
        self.assertIsNone(allow70.envelope(msg))
        with self.assertRaises(ValueError):
            allow70.ask(msg, naming=True)

    def test_envelope_rejects_external_scope(self):
        msg=dict(action='ask', mode='smart', thread47='c'*32, text=self.zh)
        for fields in [dict(attachments=[]),dict(once48='x'),dict(origin47=True),dict(git47={}),
                       dict(temporary47=True),dict(mode='auto'),dict(request61=False),dict(reuse59='fake')]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                allow70.envelope(dict(msg, **fields))
