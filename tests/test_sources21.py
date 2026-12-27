"""First-turn named inputs, explicit constraints and correction without access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import assist
import binding61
import project56
import qwen
from center_core import Controller, details
from conversations47 import Archive


NAMES = '「检验 单.md」和「发货.txt」'
CLAUSE = '我关心的是'+NAMES+'中的「批号」'
GATE = '。这两份原值完全一致才新建「批次.txt」。正文只写一次原值。'
MSG = dict(action='ask', mode='smart', thread47='', request61=21, preview=False)


class NamedRequests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base/'Workspace'
        self.root.mkdir()
        for name in ('检验 单.md', '发货.txt'):
            (self.root/name).write_bytes('旧批号：204\n批号：00204\n'.encode())
        self.target = self.root/'批次.txt'
        self.c = Controller(self.root, base/'State', test=True)
        self.addCleanup(self.c.close)
        self.archive = Archive(self.root, base/'State')
        self.addCleanup(self.archive.close)
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        self.model = self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('offline')))

    def submit(self, text):
        self.assertEqual(binding61.initial(text, dispatch=True), ('auto', None))
        ids = []
        self.archive.ask(self.c, dict(MSG,text=text), ids.append, None, lambda _:None)
        job, = ids
        view = details(self.c.w, job)
        self.assertEqual(view['goal'], text)
        self.assertEqual(view['review'], 'pending')
        self.assertEqual(view['agreement18']['field'], '批号')
        self.assertFalse(self.target.exists())
        return job, view['ticket']

    def test_quoted_focus_and_raw_value(self):
        before = {p:p.read_bytes() for p in self.root.iterdir()}
        job,ticket = self.submit(CLAUSE+GATE)
        self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()},{**before,self.target:b'00204'})
        view = details(self.c.w,job)
        self.assertTrue(view['agreement18']['verified'])
        self.assertEqual(len(view['sources']),2)
        self.model.assert_not_called()

    def test_soft_verb_still_requires_exact_equality(self):
        (self.root/'发货.txt').write_bytes('批号：204\n'.encode())
        job,ticket = self.submit('有劳您帮忙看一看'+NAMES+'的「批号」'+GATE)
        self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        self.assertIn('不一致',details(self.c.w,job)['error'])
        self.assertFalse(self.target.exists())
        self.model.assert_not_called()

    def test_unsolved_clause_is_localized_before_any_read(self):
        scene = '今天要交接'
        text = CLAUSE+'。'+scene+GATE
        msg = dict(MSG,text=text)
        for mode in (dict(dispatch=True),dict(clarify=True)):
            with self.assertRaises(binding61.EditAgreement) as cm:
                binding61.initial(text,**mode)
            exc = cm.exception
            event = binding61.picker_event(exc,msg)
            self.assertNotIn('pick61',event)
            self.assertEqual(event['clarifySpan'],[len(CLAUSE)+1,len(CLAUSE)+1+len(scene)])
            self.assertEqual(exc.review_text,text)
            self.assertNotIn('clarifySpan',binding61.picker_event(exc,dict(msg,text=text+'。')))
            with patch.object(qwen,'local_session','offline'):
                review = assist.Review()
                review.issue(exc,msg,event,'')
                self.assertTrue(event['reviewOnly'])
                review.clear()
                self.assertIsNone(review.pending)
        self.model.assert_not_called()

    def test_no_shortening_unknown_constraints(self):
        for text in (CLAUSE+GATE.replace('这两份','这三份'), CLAUSE+GATE.replace('完全','大致'),
                     CLAUSE+GATE+'也写上日期。', CLAUSE+GATE+'随后删除原件。',
                     CLAUSE.replace('检验 单.md','发货.txt')+GATE,
                     '不要读取原件。'+CLAUSE+GATE, '再参考上次的文件。'+CLAUSE+GATE,
                     CLAUSE+GATE.replace('原值完全一致才','原值完全一致。')):
            with self.subTest(text=text):
                self.assertIsNone(project56.agreement(text))
        self.assertFalse(self.target.exists())
        self.model.assert_not_called()
