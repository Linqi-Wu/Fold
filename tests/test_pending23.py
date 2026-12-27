"""A complete new comparison can start with its destination's name."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import filename71
import inline68
import pending69
import project56
import save67
from center_core import Controller, details
from conversations47 import Archive


GOAL = ('新文件名：「发车牌.md」\n请核对「始发站.txt」和「调度室.md」的「车次号」。\n'
        '这两份原值完全相同才新建。\n正文只写一次原值。\n否则不新建。')
MSG = dict(action='ask',mode='smart',thread47='',text=GOAL,request61=3,
           preview=False,git47=None,origin47=0,temporary47=False)


class DestinationFirst(TestCase):
    def setUp(self):
        folder=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.docs=folder/'Docs'
        self.docs.mkdir()
        for name in ('始发站.txt','调度室.md'):
            (self.docs/name).write_bytes('车次号：B007\n'.encode())
        self.c=Controller(self.docs,folder/'State',test=True)
        self.addCleanup(self.c.close)
        self.a=Archive(self.docs,folder/'State')
        self.addCleanup(self.a.close)
        for name in ('qwen.api','qwen.call','model_api.request','socket.create_connection'):
            guard=self.enterContext(patch(name,side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)

    def blocked(self,msg):
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                patch.object(Path,'open',side_effect=AssertionError('access')):
            self.assertTrue(pending69.route(msg,self.a))
            with self.assertRaises(ValueError):
                pending69.dispatch(self.a,self.c,msg,self.fail,self.fail)
        self.assertIsNone(self.a.pending69)
        self.assertFalse(self.c.w.db.execute('SELECT 1 FROM workflows').fetchone())

    def test_first_turn_reaches_exact_pending_plan(self):
        self.assertTrue(filename71.labelled(GOAL))
        self.assertFalse(pending69.route(MSG,self.a))
        self.assertIsNone(inline68.request(MSG))
        self.assertIsNone(save67.parse(GOAL,clarify=True))
        self.assertEqual(binding61.initial(GOAL,dispatch=True),('auto',None))
        jobs=[]
        self.a.ask(self.c,MSG,jobs.append,None,lambda _:None)
        job,=jobs
        detail=details(self.c.w,job)
        self.assertEqual((detail['goal'],detail['review']),(GOAL,'pending'))
        steps=self.c.w.job(job)['steps']
        self.assertEqual(steps[-3]['project56'],dict(sources=['始发站.txt','调度室.md'],
                         fields=['车次号'],separator='|',agreement=True))
        self.assertEqual((steps[-2]['op'],steps[-2]['path']),('create','发车牌.md'))
        self.assertFalse(self.c.w.milestones(job))
        self.assertFalse((self.docs/'发车牌.md').exists())

    def test_incomplete_restricted_or_historical_stays_reserved(self):
        for raw in ('新文件名：「发车牌.md」', GOAL.replace('正文只写一次原值。',''),
                    GOAL.replace('这两份原值完全相同才',''), GOAL+'\n禁止读取「始发站.txt」。',
                    GOAL+'\n再新建「回执.txt」。', GOAL+'\n按上次的核对结果处理。',
                    GOAL.replace('调度室.md','始发站.txt')):
            with self.subTest(raw=raw):
                self.blocked(dict(MSG,text=raw))

    def test_context_is_never_dropped(self):
        for flags in (dict(thread47='a'*32),dict(attachments=[]),dict(reuse59=True),dict(origin47=2),
                      dict(git47={}),dict(temporary47=True),dict(once48='token'),dict(queued97=True),
                      dict(after97=5),dict(request61=False)):
            with self.subTest(flags=flags):
                self.blocked(dict(MSG,**flags))

    def test_another_chat_or_current_prompt_prevents_bypass(self):
        for kind in (pending69.Pending,pending69.PendingName):
            for sid in ('','a'*32):
                with self.subTest(kind=kind,sid=sid):
                    self.a.pending69=kind('a'*32,1,'旧.md','ask','reply',float('inf'))
                    self.blocked(dict(MSG,thread47=sid))

    def test_prompt_arriving_after_preflight_is_consumed(self):
        self.assertFalse(pending69.route(MSG,self.a))
        self.a.pending69=pending69.PendingName('b'*32,1,'旧.md','ask','reply',float('inf'))
        with self.assertRaisesRegex(ValueError,'新文件名未生效'):
            self.a.ask(self.c,MSG,self.fail,None,self.fail)
        self.assertIsNone(self.a.pending69)
        self.assertFalse(self.c.w.db.execute('SELECT 1 FROM workflows').fetchone())

    def test_strict_parser_must_accept_the_unmodified_request(self):
        with patch.object(project56,'agreement',return_value=None) as strict:
            self.blocked(MSG)
        self.assertTrue(strict.called)
        self.assertTrue(all(call.args==(GOAL,) for call in strict.call_args_list))
