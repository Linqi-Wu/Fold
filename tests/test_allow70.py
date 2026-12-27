"""Synthetic protocol cases. No UI, data store, model, or local files."""
from copy import deepcopy
from unittest import TestCase

from allow70 import ask, decision


_CHAT = '7b4c19af' * 4
_TICKET = '02468ace13579bdf' * 4
_TEXT = '新建「速记.md」，内容为「  周四 005  」。'


def _ask(text=_TEXT, **options):
    return {'action': 'ask', 'mode': 'smart', 'thread47': '', 'text': text, **options}


def _decision(**options):
    return {'action': 'approve', 'ticket': _TICKET, 'id': 117, **options}


class Integer(int):
    pass


class String(str):
    pass


class Mapping(dict):
    pass


class AskProtocol(TestCase):
    def blocked(self, message, waiting=False):
        with self.assertRaises(ValueError):
            ask(message, waiting)

    def test_literal_in_new_or_existing_chat(self):
        for sid in ('', _CHAT):
            for body in (_TEXT, 'Save the text "Case 004" as "Draft.txt".', '将下面这段话存为手记.txt：春天'):
                with self.subTest(thread=sid, body=body):
                    self.assertEqual(ask(_ask(body, thread47=sid)), 'literal')

    def test_control_center_defaults(self):
        for preview in (True, False):
            for serial in (1, 2**53 - 1):
                m = _ask(preview=preview, origin47=0, git47=None, temporary47=False, request61=serial)
                original = deepcopy(m)
                self.assertEqual(ask(m), 'literal')
                self.assertEqual(m, original)

    def test_whitespace_and_line_endings_are_data(self):
        for text in ('新建「题目.txt」，正文为：  007  \t\n第二行\n',
                     '新建「题目.txt」，内容为「\r\n  AbC 009  \t\r\n」。'):
            m = _ask(text)
            self.assertEqual(ask(m), 'literal')
            self.assertEqual(m['text'], text)

    def test_target_can_start_a_clarification(self):
        for sid in ('', _CHAT):
            for text in ('把上面那段话保存为便签.txt。', 'Save the previous message as "Log.md".'):
                self.assertEqual(ask(_ask(text, thread47=sid)), 'target')

    def test_pending_reply_or_cancel_in_bound_chat(self):
        for mode, text in (('supply', '正文是「  用词 04  」。'), ('supply', 'The text is "Line 1\nLine 2".'),
                           ('cancel', '取消保存。'), ('cancel', 'Please cancel.')):
            with self.subTest(text=text):
                self.assertEqual(ask(_ask(text, thread47=_CHAT), waiting=True), mode)

    def test_replacement_is_an_independent_literal_or_target(self):
        self.assertEqual(ask(_ask(thread47=_CHAT), True), 'literal')
        self.assertEqual(ask(_ask('把上条消息存为日志.md。', thread47=_CHAT), True), 'target')

    def test_cancel_word_inside_content_is_only_data(self):
        self.assertEqual(ask(_ask('正文是「取消」。', thread47=_CHAT), True), 'supply')
        self.assertEqual(ask(_ask('Create "Test.txt" with the text "Cancel".')), 'literal')

    def test_no_reply_or_cancel_without_wait_and_thread(self):
        for text in ('正文是「内容」', 'The text is "A".', '取消', 'Cancel saving.'):
            for sid, waiting in (('', False), (_CHAT, False), ('', True)):
                with self.subTest(text=text, thread=sid, waiting=waiting):
                    self.blocked(_ask(text, thread47=sid), waiting)

    def test_waiting_is_a_strict_server_flag(self):
        for waiting in (0, 1, None, 'true', [], {}):
            with self.subTest(waiting=waiting):
                self.blocked(_ask('Cancel', thread47=_CHAT), waiting)
                self.blocked(_ask(), waiting)
        self.blocked(_ask('取消', thread47=_CHAT, waiting=True))

    def test_explicit_smart_envelope_is_mandatory(self):
        for key in ('action', 'mode', 'thread47', 'text'):
            m = _ask()
            del m[key]
            self.blocked(m)
        for key, value in (('action', 'approve'), ('action', 'Ask'), ('action', 'ask '),
                           ('mode', 'chat'), ('mode', 'Smart'), ('mode', ''), ('mode', 'auto')):
            self.blocked(_ask(**{key: value}))

    def test_thread_requires_exact_lowercase_hex(self):
        for sid in (_CHAT[:-1], _CHAT + 'a', _CHAT.upper(), '０'*32, 'g'*32, _CHAT + '\n',
                    ' ' + _CHAT, None, 0, False, [], String(_CHAT)):
            with self.subTest(thread=sid):
                self.blocked(_ask(thread47=sid))

    def test_no_context_expansion_even_if_empty(self):
        for key, value in (('attachments', []), ('attachments', ['a.txt']), ('reuse59', None),
                           ('once48', None), ('once48', ''), ('sources', []), ('target', 'override.txt'),
                           ('path', ''), ('model', None), ('hold', False), ('skipReview', False),
                           ('folder', '.'), ('instruction', ''), ('request61 ', 1)):
            with self.subTest(key=key):
                self.blocked(_ask(**{key: value}))
                self.blocked(_ask('正文是「a」', thread47=_CHAT, **{key: value}), True)

    def test_disabled_ui_fields_are_not_coerced(self):
        for key, values in (('preview', (None, 0, 1, 'false', [])),
                            ('temporary47', (True, 0, None, '', [])),
                            ('origin47', (False, True, Integer(0), 0.0, None, 5, '0')),
                            ('git47', (False, 0, {}, [], ''))):
            for value in values:
                with self.subTest(key=key, value=value):
                    self.blocked(_ask(**{key: value}))

    def test_serial_is_a_positive_javascript_safe_integer(self):
        for serial in (-1, 0, True, False, '1', 1.0, None, Integer(1), 2**53, 2**64):
            self.blocked(_ask(request61=serial))

    def test_json_primitives_only(self):
        for value in (Mapping(_ask()), None, (), [], 0, True, 'ask'):
            self.blocked(value)
        for key in ('action', 'mode', 'text', 'thread47'):
            self.blocked(_ask(**{key: String(_ask()[key])}))
        self.blocked({String(k): v for k, v in _ask().items()})
        self.blocked({**_ask(), 1: 2})

    def test_reject_nontext_control_and_length(self):
        for value in (True, None, 1, 1.0, [], {}, '', '\t\n', _TEXT+'\x00', '\x0b'+_TEXT,
                      '正文是「A\u200bB」。', '正文是「A\rB」。', '新建A.txt，内容为「' + 'A'*1600 + '」。'):
            self.blocked(_ask(value, thread47=_CHAT), True)

    def test_no_guessing_or_other_task_routes(self):
        for text in ('你好', '新建“信.txt”。', '把这个保存为文本。', 'Save it as a.txt.',
                     '将上次核对结果另存为报告.md。', 'Save the previous comparison as "Sheet.txt".',
                     '请把两份文件汇总到“记录.txt”中。', 'What is my previous message?',
                     'Compare each file.', '帮我写一首诗到诗.md。', '正文如下：没有引号。'):
            with self.subTest(text=text):
                self.blocked(_ask(text, thread47=_CHAT), True)

    def test_no_second_action_or_condition(self):
        for text in (_TEXT+'再删除原件。', '新建“草稿.txt”，内容为：记录，然后发送给客户。',
                     '如果审核通过，把上段话存为A.txt。', '把上文存为记录.txt，并转发。',
                     '正文是“已收到”，请再写一份。', 'The text is "Ready". Then email it.',
                     'Save the previous response as "A.md" and "B.md".', 'Cancel and upload it.'):
            with self.subTest(text=text):
                self.blocked(_ask(text, thread47=_CHAT), True)

    def test_colon_text_with_follow_on_instructions_is_ambiguous(self):
        for action in ('，然后关机。', '，另建乙.txt。', '；重命名原文件。', '，并将内容发送到邮箱。',
                       '，再把结果发给经理。', '，如有重名就覆盖。', '。Email the draft.'):
            with self.subTest(action=action):
                self.blocked(_ask('新建甲.txt，内容为：你好' + action))

    def test_quoted_data_is_delimited_even_if_it_contains_an_action(self):
        for prompt in ('新建甲.txt，正文为「你好，再把结果发给经理。」',
                       '新建甲.txt，正文为：“你好，另建乙.txt。”', 'The text is "A. Email the draft."'):
            with self.subTest(prompt=prompt):
                self.assertEqual(ask(_ask(prompt, thread47=_CHAT), True),
                                 'supply' if prompt.startswith('The') else 'literal')

    def test_colon_text_preserves_notes_and_labels(self):
        for data in ('\n# 任务状态\n  邮件发送量：12\n  已交付 13 本\n', '姓名：甲\r\nEmail: user@example.org\r\n',
                     '第一段讲解新建文件。第二段介绍保存步骤。', '001\n\tAbC\n\n003\n', '后续将分享经验。'):
            with self.subTest(data=data):
                self.assertEqual(ask(_ask('新建手记.txt，内容为：' + data)), 'literal')

    def test_unquoted_labels_follow_existing_literal_rules(self):
        # The underlying writer disallows lines starting with an action verb
        # after an unquoted colon. A quote pair explicitly delimits such data.
        self.blocked(_ask('新建手记.txt，内容为：状态\n  发送量：12\n'))
        self.assertEqual(ask(_ask('新建手记.txt，内容为「状态\n  发送量：12\n」。')), 'literal')

    def test_no_unsafe_name_or_conflicting_source(self):
        for text in ('新建「../日记.txt」，内容为「一」。', '把上面那段话保存为“CON.md”。',
                     '把上面那段话保存为“archive.pdf”。', 'Save "Source.txt" as "Copy.txt".',
                     'Save the previous message as "../Note.md".', '正文是「【用户补充】继续」。'):
            with self.subTest(text=text):
                self.blocked(_ask(text, thread47=_CHAT), True)


class DecisionProtocol(TestCase):
    def blocked(self, message):
        with self.assertRaises(ValueError):
            decision(message)

    def test_ticket_round_trip_for_both_actions(self):
        for action, allowed in (('approve', True), ('reject', False)):
            for job in (1, 2**53 - 1):
                for options in ({}, {'hold': False}):
                    m = _decision(action=action, id=job, **options)
                    original = deepcopy(m)
                    value = decision(m)
                    self.assertEqual(value, (job, _TICKET, allowed))
                    self.assertIs(value[2], allowed)
                    self.assertEqual(m, original)

    def test_exact_action_required(self):
        for action in ('ok', 'approved', 'APPROVE', 'reject ', 'ask', 'cancel', True, 0, [], None,
                       String('approve')):
            self.blocked(_decision(action=action))

    def test_no_missing_or_foreign_keys(self):
        for key in ('action', 'id', 'ticket'):
            m = _decision()
            del m[key]
            self.blocked(m)
        for key in ('mode', 'thread47', 'text', 'attachments', 'preview', 'auto', 'approve', 'target'):
            self.blocked(_decision(**{key: None}))

    def test_exact_sha256_ticket_syntax(self):
        for ticket in (_TICKET[:-1], _TICKET + '0', 'g'*64, '１'*64, _TICKET.upper(), _TICKET+'\n',
                       ' '+_TICKET, _TICKET.encode(), String(_TICKET), '', None, 11, True, []):
            self.blocked(_decision(ticket=ticket))

    def test_job_id_cannot_be_coerced_or_rounded(self):
        for job in (True, False, None, 0, -1, '1', 1.0, Integer(3), 2**53, [], {}):
            self.blocked(_decision(id=job))

    def test_hold_never_allows_a_deferred_approval(self):
        for action in ('approve', 'reject'):
            for hold in (True, 0, 1, 'false', '', [], None):
                self.blocked(_decision(action=action, hold=hold))

    def test_plain_json_object_only(self):
        for m in (Mapping(_decision()), [], None, True, 1, 'approve', {String(k): v for k, v in _decision().items()}):
            self.blocked(m)
