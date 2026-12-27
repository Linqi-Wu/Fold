"""A field can refer back to the complete set named in the same request."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import project56
from center_core import Controller, details
from conversations47 import Archive


FILES = ['场记.md', '放映单.txt', '片盒.txt', '片头.md', '剪辑单.txt', '底片册.md']
TARGET = '片签.txt'
FIELD = '请逐份核对这几份的「胶片号」。'
BODY = '正文只写一次原值。'
MSG = dict(action='ask', mode='smart', request61=26, thread47='', preview=False)


def originals(count):
    return '原件：' + '、'.join(f'「{name}」' for name in FILES[:count]) + '。'


def condition(number):
    return f'这{number}份原值完全一致才新建「{TARGET}」。' + BODY


class SameRequest(TestCase):
    def test_field_references_preserve_the_named_set(self):
        for count, number in enumerate('两三四五六', 2):
            for field in ('请核对这组文件里的「胶片号」。', FIELD,
                          '请核对上面列出的文件中的「胶片号」。',
                          f'核对上述{number}份原件里的「胶片号」。'):
                goal = originals(count) + field + condition(number)
                with self.subTest(goal=goal):
                    self.assertEqual(project56.agreement(goal), dict(
                        sources=FILES[:count], fields=['胶片号'], target=TARGET,
                        separator='|', agreement=True))
                    self.assertEqual(binding61.initial(goal, dispatch=True), ('auto', None))

    def test_references_cannot_expand_access_or_supply_a_gate(self):
        names, rule = originals(3), condition('三')
        for goal in (FIELD + names + rule,
                     names + '核对上轮这组文件里的「胶片号」。' + rule,
                     names + '只核对这几份中前两份的「胶片号」。' + rule,
                     names + '核对上述四份原件里的「胶片号」。' + rule,
                     names + '核对转发的这组文件里的「胶片号」。' + rule,
                     names + '等我确认后再读取。' + FIELD + rule,
                     names + '只有三份原值完全一致，核对这组文件里的「胶片号」，才新建「片签.txt」。' + BODY,
                     names + FIELD + condition('两'),
                     names + FIELD + condition('几')):
            with self.subTest(goal=goal):
                self.assertIsNone(project56.agreement(goal))
                self.assertTrue(project56.conditional_copy(goal))

    def test_counted_group_can_be_used_twice(self):
        text=(originals(3)+'核对这些文件里的「胶片号」。'
              '这些文件的原值完全相同才新建「片签.txt」。'+BODY)
        self.assertEqual(binding61.initial(text,dispatch=True),('auto',None))
        self.assertEqual(project56.agreement(text)['sources'],FILES[:3])

    def test_unquoted_property_cannot_absorb_a_selection(self):
        refs=('这组文件','上面列出的原件','上述三份材料')
        for ref in refs:
            select='请核对'+ref+'中的胶片号。'
            text=originals(3)+select+condition('三')
            self.assertEqual(project56.agreement(text)['fields'],['胶片号'])
            self.assertEqual(binding61.initial(text,dispatch=True),('auto',None))
            self.assertIsNone(project56.agreement(select+originals(3)+condition('三')))
        for ref in ('随信附的文件','转发的原件','另一组材料','这组或那组文件','上周列出的文件'):
            text=originals(3)+'请核对'+ref+'中的胶片号。'+condition('三')
            self.assertIsNone(project56.agreement(text),ref)
        self.assertIsNone(project56.agreement(originals(3)+'请核对这组文件中的胶片号一致。'+condition('三')))

    def test_request_only_the_missing_detail(self):
        for field in (FIELD,'核对上面列出的文件里的「胶片号」。'):
            text=originals(3)+field+condition('三').removesuffix(BODY)
            for stage in ('clarify','dispatch'):
                with self.assertRaises(binding61.EditAgreement) as exc:
                    binding61.initial(text,**{stage:True})
                self.assertEqual(exc.exception.gap,'body')
                self.assertIsNone(exc.exception.review_text)
            with patch('qwen.profile',dict(mode='builtin')):
                self.assertEqual(binding61.smart_plan(text,MSG),text+binding61.DEFAULT_BODY)
                self.assertEqual(binding61.smart_plan(text,dict(MSG,preview=True)),text)

    def test_review_will_not_choose_between_file_groups(self):
        import assist
        for group in ('随信附的文件','另外两份或这两份材料','上次选中的这些文件',
                      '这组或那组文件','随函附的文件','上周列出的文件','其余材料','另一组原件'):
            text=originals(3)+'请核对'+group+'里的「胶片号」。'+condition('三')
            self.assertIsNone(project56.agreement(text))
            self.assertIsNone(assist.candidate(text))
            self.assertIsNone(assist.inspection(text))


class SmartDelivery(TestCase):
    def deliver(self, last):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        docs = base / 'Docs'
        docs.mkdir()
        names = FILES[:3]
        for name, value in zip(names + ['散页.md'], ['0047', '0047', last, '99']):
            (docs / name).write_bytes(f'旧胶片号：81\n胶片号：{value}\n'.encode())
        before = {p.name: p.read_bytes() for p in docs.iterdir()}
        for name in ('qwen.api', 'qwen.call', 'model_api.request', 'socket.create_connection'):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)
        ctrl = Controller(docs, base / 'State', test=True)
        self.addCleanup(ctrl.close)
        archive = Archive(docs, base / 'State')
        self.addCleanup(archive.close)

        opened = set()
        original_open = Path.open

        def track(path, *args, **kwargs):
            if path.parent == docs:
                opened.add(path.name)
            return original_open(path, *args, **kwargs)

        goal = originals(3) + FIELD + condition('三')
        jobs = []
        with patch.object(Path, 'open', track):
            archive.ask(ctrl, dict(MSG, text=goal), jobs.append, None, lambda _: None)
            job, = jobs
            plan = details(ctrl.w, job)
            self.assertEqual((plan['goal'], plan['review']), (goal, 'pending'))
            self.assertFalse(plan['agreement18']['defaultBody'])
            self.assertFalse((docs / TARGET).exists())
            self.assertNotIn(TARGET, opened)
            ctrl.perform(dict(action='approve', id=job, ticket=plan['ticket']), lambda _: None)
            result = details(ctrl.w, job)
        self.assertEqual(opened - {TARGET}, set(names))
        self.assertEqual({p.name: p.read_bytes() for p in docs.iterdir() if p.name != TARGET}, before)
        return result, docs / TARGET

    def test_exact_value_and_cited_lines(self):
        result, target = self.deliver('0047')
        self.assertEqual(target.read_bytes(), b'0047')
        self.assertTrue(result['agreement18']['verified'])
        self.assertCountEqual([(s['path'], s['excerpt']) for s in result['sources']],
                              [(name, '胶片号：0047') for name in FILES[:3]])

    def test_last_source_disagrees(self):
        result, target = self.deliver('47')
        self.assertEqual(result['state'], 'paused')
        self.assertIn('不一致', result['error'])
        self.assertFalse(result['agreement18']['verified'])
        self.assertFalse(target.exists())
