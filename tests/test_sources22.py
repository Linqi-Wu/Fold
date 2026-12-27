"""Independent file-field references and local interpretation without access."""
import json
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


MSG = dict(action='ask', mode='smart', request61=61, thread47='', preview=False)
PAIR = '请比较「白塔.txt」中的「卡号」和「河岸.md」的「卡号」'
TAIL = '。这两份原值完全一致才新建「领卡单.txt」。正文只写一次原值。'
CONTEXT = '下午要交班'
GOAL = CONTEXT+'，核对「白塔.txt」和「河岸.md」的「卡号」'+TAIL


class LinkedReferences(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base/'Docs'
        self.root.mkdir()
        self.a = self.root/'白塔.txt'
        self.b = self.root/'河岸.md'
        self.target = self.root/'领卡单.txt'
        for path in (self.a,self.b):
            path.write_bytes('旧卡号：42\n卡号：0042\n'.encode())
        self.ctrl = Controller(self.root,base/'State',test=True)
        self.addCleanup(self.ctrl.close)
        self.archive = Archive(self.root,base/'State')
        self.addCleanup(self.archive.close)
        self.enterContext(patch.multiple(qwen,profile=dict(mode='gguf',context=65536),
                                         local_session='local',rotation=None,BASE='http://127.0.0.1:18081'))
        self.api = self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('unexpected model')))

    def approved(self,goal):
        self.assertEqual(binding61.initial(goal,dispatch=True),('auto',None))
        ids = []
        self.archive.ask(self.ctrl,dict(MSG,text=goal),ids.append,None,lambda _:None)
        job, = ids
        before = details(self.ctrl.w,job)
        self.assertEqual(before['goal'],goal)
        self.assertEqual(before['review'],'pending')
        self.assertFalse(self.target.exists())
        self.assertEqual(before['agreement18']['field'],'卡号')
        self.ctrl.perform(dict(action='approve',id=job,ticket=before['ticket']),lambda _:None)
        self.api.assert_not_called()
        return details(self.ctrl.w,job)

    def test_adjacent_pairs_match_full_name_and_preserve_originals(self):
        originals = {p:p.read_bytes() for p in self.root.iterdir()}
        after = self.approved(PAIR+TAIL)
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()},{**originals,self.target:b'0042'})
        self.assertTrue(after['agreement18']['verified'])
        self.assertEqual(len(after['sources']),2)

    def test_separate_extractions_compared_as_strings(self):
        self.b.write_bytes('卡号：42\n'.encode())
        after = self.approved('从「白塔.txt」里取「卡号」，再从「河岸.md」中提取「卡号」'+TAIL)
        self.assertIn('不一致',after['error'])
        self.assertFalse(self.target.exists())

    def test_more_than_two_pairs(self):
        goal = PAIR+'与《另一本.md》的“卡号”'+TAIL.replace('两份','三份')
        self.assertEqual(project56.agreement(goal)['sources'],['白塔.txt','河岸.md','另一本.md'])
        self.assertIsNone(project56.agreement(goal.replace('“卡号”','“旧卡号”')))

    def test_do_not_merge_other_roles_or_restrictions(self):
        for goal in (PAIR.replace('河岸.md','白塔.txt')+TAIL,PAIR.replace('河岸.md','领卡单.txt')+TAIL,
                     PAIR.replace('卡号','旧卡号',1)+TAIL,PAIR+TAIL.replace('两份','三份'),
                     PAIR.replace('和','但不要读')+TAIL,PAIR+TAIL+'同时另存到「台账.txt」。',
                     PAIR+TAIL.replace('原值完全一致才','前两位相同才'),
                     PAIR+TAIL.replace('原值完全一致才','原值完全一致。')):
            with self.subTest(goal=goal):
                self.assertIsNone(project56.agreement(goal))

    def test_later_actions_are_not_earlier_sources(self):
        extra='再从「蓝楼.txt」中读取「卡号」'
        rule='。仅当原值完全一致才新建「领卡单.txt」。正文只写一次原值。'
        for text in (PAIR+rule+extra+'。',PAIR+rule+'再读取「蓝楼.txt」的「卡号」。',
                     PAIR+'。'+extra+rule, PAIR+rule.replace('才','，'+extra+'，才'),
                     PAIR+rule.replace('才','，再读取「蓝楼.txt」的「卡号」，才')):
            with self.subTest(text=text):
                self.assertIsNone(project56.agreement(text))
                with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                        patch.object(Path,'open',side_effect=AssertionError('access')):
                    with self.assertRaises(ValueError):
                        self.ctrl.perform(dict(MSG,text=text),lambda _:self.fail('job'))
        self.api.assert_not_called()

    def event(self,goal=GOAL,**flags):
        msg=dict(MSG,text=goal)
        msg.update(flags)
        with self.assertRaises(binding61.EditAgreement) as cm:
            binding61.initial(goal,clarify=True)
        event=binding61.picker_event(cm.exception,msg)
        review=assist.Review()
        review.issue(cm.exception,msg,event,msg['thread47'])
        return review,event

    def test_one_local_review_preserves_original_text_and_has_no_tools(self):
        review,event=self.event()
        self.assertTrue(event['checkNow'] and event['reviewOnly'])
        self.assertNotIn(CONTEXT,str(event))
        command=dict(action='reviewAgreement',thread47='',request61=61,reviewToken=event['reviewToken'])
        reply=dict(sources=['白塔.txt','河岸.md'],field='卡号',target='领卡单.txt',
                   match='这两份原值完全一致才新建',value='正文只写一次原值')
        self.api.side_effect=None
        self.api.return_value=dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(reply)))])
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                patch.object(Path,'open',side_effect=AssertionError('access')):
            result=review.result(command,'',lambda:True)
        self.assertEqual(result,dict(reason='clarify',draft='',evidence=[reply['match'],reply['value']]))
        self.assertEqual(review.result(command,'',lambda:True)['reason'],'unavailable')
        self.api.assert_called_once()
        payload=self.api.call_args.args[1]
        self.assertNotIn('tools',payload)
        self.assertEqual(payload['messages'][1],dict(role='user',content=GOAL))
        self.assertFalse(self.ctrl.w.db.execute('SELECT 1 FROM workflows').fetchone())

    def test_only_fresh_plain_smart_turns(self):
        for flags in (dict(preview=True),dict(thread47='a'*32),dict(temporary47=True),dict(origin47='old'),
                      dict(queued97=True),dict(once48='temp'),dict(attachments=[]),dict(reuse59=True)):
            with self.subTest(flags=flags):
                self.assertNotIn('checkNow',self.event(**flags)[1])
        for clause in ('这是保密任务','仅供人工核对模型','先等负责人','另有安排。下午交班',
                       '全程仅限人工分析','仅准人工处理','今天仅限人工交接','仅供人工使用'):
            with self.subTest(clause=clause):
                self.assertNotIn('checkNow',self.event(GOAL.replace(CONTEXT,clause))[1])
        with self.assertRaises(binding61.NeedSources):
            binding61.initial(GOAL.replace(CONTEXT,'不用机器帮忙'),dispatch=True)
        self.api.assert_not_called()
