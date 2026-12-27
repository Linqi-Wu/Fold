"""Synthetic, in-memory checks of the same three sources across clause orders."""
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import binding61
import project56


FILES = ['票簿.md', '花册.txt', '底稿.md']
TARGET = '入场签.txt'
SOURCES = '原件：' + '、'.join(f'「{name}」' for name in FILES) + '。'
FIELD = '核对这组文件里的「票根号」。'
QUESTION = '核对这组文件里的「票根号」是否一致？'
VALUE = '请核对上述文档中的「票根号」的值。'
NAME = f'新文件名：「{TARGET}」。'
CREATE = f'新建「{TARGET}」。'
RULE = '新建条件：三份原值完全一致。'
JOINED = '三份原值完全一致才' + CREATE
BODY = '正文只写一次原值。'
COPIES = ('只把原值写一次。', '原值只写一次。')
PLAN = dict(sources=FILES, fields=['票根号'], separator='|', agreement=True)


class Compositions(TestCase):
    def setUp(self):
        for method in ('open', 'iterdir'):
            self.enterContext(patch.object(Path, method, side_effect=AssertionError(method)))

    def bound(self, text, target=TARGET):
        self.assertEqual(project56.agreement(text), dict(PLAN, target=target), text)
        self.assertEqual(binding61.initial(text, dispatch=True), ('auto', None), text)
        spec = project56.compile_request(text, list(reversed(FILES)), target)
        self.assertEqual(spec, PLAN)
        return spec

    def blocked(self, text):
        self.assertIsNone(project56.agreement(text), text)
        self.assertTrue(project56.conditional_copy(text), text)

    def test_reference_and_body_order(self):
        for field, body, first in product((FIELD, QUESTION, VALUE), (BODY, *COPIES), (False, True)):
            output = body + NAME + RULE if first else NAME + RULE + body
            with self.subTest(field=field, body=body, body_first=first):
                self.bound(SOURCES + field + output)

    def test_joined_condition_and_quoted_target(self):
        for field, article in product((FIELD, QUESTION, VALUE), ('', '一个')):
            with self.subTest(field=field, article=article):
                self.bound(SOURCES + field + JOINED.replace('新建', '新建' + article) + BODY)
        # A word inside the quotes belongs to the actual name.
        self.bound(SOURCES + FIELD + JOINED.replace(TARGET, '一个' + TARGET) + BODY, '一个' + TARGET)
        self.blocked(SOURCES + FIELD + '三份原值完全一致才新建一个入场签.txt。' + BODY)

    def test_each_requirement_is_independent(self):
        for field, body in product((QUESTION, VALUE), COPIES):
            with self.subTest(field=field, body=body):
                self.blocked(SOURCES + field + CREATE + body)
        for text in (SOURCES + NAME + RULE + BODY, SOURCES + QUESTION + RULE + BODY,
                     SOURCES + VALUE + NAME + RULE,
                     SOURCES + QUESTION + NAME + '新建条件：三份原值是否一致？' + BODY,
                     SOURCES + QUESTION + NAME + '若不一致就别新建。' + BODY):
            with self.subTest(text=text):
                self.blocked(text)

    def test_no_silent_changes_to_count_condition_or_action(self):
        base = SOURCES + QUESTION + NAME + RULE + COPIES[0]
        for old, new in (('三份', '两份'), ('三份', '任意两份'), ('完全一致', '大致一致'),
                         ('完全一致', '不一致'), ('完全一致', '去掉空格后完全一致'),
                         ('一次', '两次'), ('原值写一次', '原值写一次并加日期'),
                         (TARGET, FILES[1]), (FILES[2], FILES[0])):
            with self.subTest(change=new):
                self.blocked(base.replace(old, new))
        for extra in ('不要新建。', '另建「存根.txt」。', '再发送给前台。', '原值只写一次。'):
            with self.subTest(extra=extra):
                self.blocked(base + extra)

    def test_reference_cannot_grant_or_reschedule_access(self):
        for field in (QUESTION, VALUE):
            subset = field.replace('里的', '中的').replace('中的', '中前两份的')
            for prefix in (field + SOURCES, SOURCES + '等我确认后再读取。' + field,
                           SOURCES + '禁止读取「花册.txt」。' + field,
                           SOURCES + field.replace('核对', '核对上轮'), SOURCES + subset):
                with self.subTest(prefix=prefix):
                    self.blocked(prefix + JOINED + BODY)
            text = SOURCES + '只有三份原值完全一致，' + field + '才' + CREATE + BODY
            with self.subTest(delayed=text):
                self.blocked(text)

    def test_single_raw_value_and_ordered_line_proof(self):
        docs = {FILES[2]: '旧票根号：93\n场次：夜场\n票根号：0042',
                FILES[0]: '票根号：0042\n旧票根号：91', FILES[1]: '旧票根号：92\n票根号：0042'}
        proof = [dict(source=name, lines=[i]) for i, name in enumerate(FILES, 1)]
        for text in (SOURCES + FIELD + JOINED + BODY, SOURCES + QUESTION + COPIES[0] + NAME + RULE,
                     SOURCES + VALUE + NAME + RULE + COPIES[1]):
            with self.subTest(text=text):
                spec = self.bound(text)
                self.assertEqual(project56.render(spec, docs, lambda _: False), ('0042', proof))
                for name in FILES:
                    changed = {**docs, name: docs[name].replace('0042', '42')}
                    with self.assertRaisesRegex(project56.Missing, '不一致'):
                        project56.render(spec, changed, lambda _: False)
                with self.assertRaises(project56.Missing):
                    project56.compile_request(text, FILES[:2], TARGET)
                with self.assertRaises(project56.Missing):
                    project56.compile_request(text, FILES, '另签.txt')

    def test_polite_questions_cannot_bring_a_read_forward(self):
        for intro,suffix in product(('能', '你能', '可以帮我', '请'), ('？', '?', '？\n')):
            clause=intro+'再核对这组文件里的「票根号」吗'+suffix
            text=SOURCES+'只有三份原值完全一致，'+clause+'才'+CREATE+COPIES[1]
            with self.subTest(clause=clause):
                self.blocked(text)

    def test_a_question_predicate_cannot_extend_a_bare_field_name(self):
        for verb in ('写得', '填得', '记录得', '填写得', '标注的'):
            prompt=SOURCES+'核对这组文件里的{}'+verb+'一致吗？'+JOINED+COPIES[1]
            with self.subTest(verb=verb):
                self.blocked(prompt.format('票根号'))
                self.bound(prompt.format('「票根号」'))
