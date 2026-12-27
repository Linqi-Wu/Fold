"""A comma at a line break must not change a fully bound creation rule."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
import binding61
import project56
import qwen
from center_core import Controller, details
from conversations47 import Archive


NAMES = ['竹简.md', '碑帖.txt', '拓印.md', '简牍.txt', '石刻.md', '卷轴.txt']
TARGET = '入库卡.txt'
QUESTION = '核对这组文件里的「库位号」是否一致？'
ACTION = f'才新建「{TARGET}」。'
MSG = dict(action='ask', mode='smart', thread47='', request61=29, preview=False)


def goal(separator='，\n', n=3):
    files = '、'.join(f'「{name}」' for name in NAMES[:n])
    count = '两三四五六'[n-2]
    return f'原件：{files}。{QUESTION}只有{count}份原值完全一致{separator}{ACTION}'


class WrappedRule(TestCase):
    def setUp(self):
        self.enterContext(patch.object(qwen, 'profile', dict(mode='builtin')))
        for method in ('open', 'iterdir'):
            self.enterContext(patch.object(Path, method, side_effect=AssertionError(method)))

    def test_comma_and_line_break_have_the_same_plan_as_either_alone(self):
        separators = ('，', ',', '\n', '\r\n', '，\n', ',\n', '，\r\n  ', ',\r\n  ')
        for count, separator in product(range(2, 7), separators):
            with self.subTest(count=count, separator=separator):
                text = goal(separator, count)
                plan = binding61.smart_plan(text, MSG)
                self.assertEqual(plan, text + binding61.DEFAULT_BODY)
                self.assertEqual(binding61.initial(plan, clarify=True), ('auto', None))
                self.assertEqual(binding61.initial(plan, dispatch=True), ('auto', None))
                self.assertEqual(project56.agreement(plan), dict(sources=NAMES[:count],
                                 fields=['库位号'], target=TARGET, agreement=True, separator='|'))

    def test_adjacent_gate_and_one_quoted_creation_are_required(self):
        raw = goal()
        for old, new in (
                ('三份', '两份'), ('三份', '任意两份'), ('完全一致', '是否完全一致'),
                ('完全一致', '大致一致'), ('完全一致', '去掉前导零后完全一致'),
                ('只有三份原值完全一致', ''), ('，\n', '，\n等我确认，\n'),
                ('，\n', '，\n再读取「别册.txt」，\n'), ('，\n', '，\n额外确认。'),
                ('，\n', '，，\n'), ('，\n', '，\n，'), ('才新建', '新建'),
                ('才新建', '才创建'), ('才新建', '才覆盖'), ('才新建', '才另建'),
                ('「库位号」', '库位号'), ('「库位号」', '「库位号”'),
                ('「竹简.md」', '竹简.md'), ('碑帖.txt', '竹简.MD'),
                ('「入库卡.txt」', '入库卡.txt'), ('「入库卡.txt」', '「入库卡.txt”'),
                (TARGET, NAMES[0]), ('库位号', '密码'), ('库位号', '令牌')):
            text = raw.replace(old, new)
            with self.subTest(text=text):
                self.assertEqual(binding61.smart_plan(text, MSG), text)

    def test_no_extra_instruction_is_lost(self):
        for extra in ('先问我再读。', '禁止读取「竹简.md」。', '只读。', '只能看前两份。',
                      '等管理员批准。', '再新建「存根.md」。', '另加日期。', '随后发给同事。',
                      '不一致就用第一份。', '请保留空格。', '正文只写一次原值。', '原值写两遍。'):
            for text in (extra + goal(), goal() + extra):
                with self.subTest(text=text):
                    self.assertEqual(binding61.smart_plan(text, MSG), text)

    def test_the_break_cannot_repair_unrelated_punctuation(self):
        for text in ('，' + goal(), goal() + ',', goal().replace('？', '？，'),
                     goal().replace('原件：', '原件：，'), goal().replace('，\n', '，\n\n')):
            with self.subTest(text=text):
                self.assertEqual(binding61.smart_plan(text, MSG), text)

    def test_new_comparison_in_an_open_chat_cannot_borrow_old_inputs(self):
        request = dict(MSG, thread47='a'*32, origin47=0, git47=None, temporary47=False)
        for separator in ('，', '，\n'):
            text = goal(separator)
            self.assertEqual(binding61.smart_plan(text, request), text + binding61.DEFAULT_BODY)
            for prior in ('按上轮核对结果处理。' + text, text.replace('这组', '上次那组'),
                          text[text.index(QUESTION):], text.replace(QUESTION, '核对上轮的字段。')):
                with self.subTest(prior=prior):
                    self.assertEqual(binding61.smart_plan(prior, request), prior)

    def test_preview_attachments_and_other_modes_stay_literal(self):
        text = goal()
        self.assertIsNone(project56.agreement(text))
        with self.assertRaises(binding61.EditAgreement) as exc:
            binding61.initial(text, clarify=True)
        self.assertEqual(exc.exception.gap, 'body')
        for changes in (dict(preview=True), dict(temporary47=True),
                        dict(origin47=7), dict(once48='once'), dict(attachments=[]),
                        dict(reuse59=4), dict(git47={}), dict(queued97=True), dict(after97=5),
                        dict(mode='chat'), dict(mode='auto'), dict(action='approve')):
            with self.subTest(changes=changes):
                self.assertEqual(binding61.smart_plan(text, dict(MSG, **changes)), text)
        with patch.object(qwen, 'profile', dict(mode='api')):
            self.assertEqual(binding61.smart_plan(text, MSG), text)


class WrappedApproval(TestCase):
    def setUp(self):
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf')))
        for name in ('qwen.api', 'qwen.call', 'model_api.request', 'socket.create_connection'):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.docs = root / 'Docs'
        self.docs.mkdir()
        for name in NAMES[:3]:
            (self.docs / name).write_bytes('类别：新藏\n库位号：0032\n'.encode())
        self.target = self.docs / TARGET
        self.c = Controller(self.docs, root / 'State', test=True)
        self.addCleanup(self.c.close)
        self.archive = Archive(self.docs, root / 'State')
        self.addCleanup(self.archive.close)
        self.write = self.enterContext(patch.object(self.c.w, 'write', wraps=self.c.w.write))

    def pending(self, thread=''):
        text = goal('，\r\n  ')
        jobs = []
        self.archive.ask(self.c, dict(MSG, text=text, thread47=thread), jobs.append, None, lambda _: None)
        job, = jobs
        view = details(self.c.w, job)
        self.assertEqual((view['goal'], view['review']), (text, 'pending'))
        self.assertEqual(view['agreement18'], dict(field='库位号', count=3, defaultBody=True, verified=False))
        plan = self.c.w.job(job)
        self.assertEqual(plan['goal'], text + binding61.DEFAULT_BODY)
        self.assertEqual(view['ticket'], approvals.ticket(plan))
        self.assertFalse(self.c.w.milestones(job))
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())
        return dict(action='approve', id=job, ticket=view['ticket'])

    def test_fifth_turn_is_a_new_plan_from_the_current_message(self):
        thread = self.archive.append('', '把「旧清单.txt」用作示例。', '好的。')
        for name in ('图书', '版画', '竹简'):
            self.archive.append(thread, '举一个' + name + '的例子。', '示例。')
        approval = self.pending(thread)
        self.assertCountEqual(self.c.w.job(approval['id'])['sources'], NAMES[:3])
        self.c.perform(dict(approval, action='reject'), lambda _: None)
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_approval_preserves_the_value_and_each_source_line(self):
        before = {p: p.read_bytes() for p in self.docs.iterdir()}
        approval = self.pending()
        self.c.perform(approval, lambda _: None)
        result = details(self.c.w, approval['id'])
        self.assertTrue(result['agreement18']['verified'])
        self.assertCountEqual([(s['path'], s['excerpt']) for s in result['sources']],
                              [(name, '库位号：0032') for name in NAMES[:3]])
        self.assertEqual({p: p.read_bytes() for p in self.docs.iterdir()}, {**before, self.target: b'0032'})
        self.write.assert_called_once()

    def test_disagreement_still_pauses(self):
        (self.docs / NAMES[2]).write_bytes('库位号：032\n'.encode())
        approval = self.pending()
        self.c.perform(approval, lambda _: None)
        result = details(self.c.w, approval['id'])
        self.assertEqual(result['state'], 'paused')
        self.assertIn('不一致', result['error'])
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_changed_source_still_invalidates_approval(self):
        approval = self.pending()
        (self.docs / NAMES[1]).write_bytes('类别：旧藏\n库位号：0032\n'.encode())
        with self.assertRaisesRegex(ValueError, '源文件已改变'):
            self.c.perform(approval, lambda _: None)
        self.write.assert_not_called()
        self.assertFalse(self.target.exists())
