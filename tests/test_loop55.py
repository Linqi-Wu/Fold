"""Public, synthetic proposal and independent delivery checks, without tools or files."""
from copy import deepcopy
import json
from unittest import TestCase
from unittest.mock import Mock

import intent55
import loop55
import tools55


class Loop55(TestCase):
    def setUp(self):
        self.goal='正文必须包含「蓝」。正文不超过8字。'
        self.docs={'便笺.txt':'批次：03\n标签：蓝'}
        self.intent=intent55.analyze(self.goal,list(self.docs),'小结.md')
        self.ask=Mock(return_value='蓝')
        self.guard=Mock()
        self.events=[]

    def run_check(self, text, authorize=lambda s:s):
        return loop55.finish(self.intent,self.goal,self.docs,text,authorize,self.ask,
                             self.guard,self.events.append)

    def test_success_without_repair(self):
        accepted,record=self.run_check('蓝')
        self.assertEqual((accepted,record),('蓝',[loop55.fingerprint('蓝')]))
        self.ask.assert_not_called()

    def test_single_repair_without_bad_payload(self):
        accepted,record=self.run_check('未采用草稿')
        self.assertEqual(accepted,'蓝')
        self.assertEqual(len(record),2)
        self.ask.assert_called_once()
        self.assertNotIn('未采用草稿',str(self.ask.call_args))
        self.assertNotIn('未采用草稿',str(self.events))

    def test_does_not_accept_second_invalid_draft(self):
        self.ask.return_value='仍然无依据'
        self.assertRaises(loop55.Unmet,self.run_check,'错误')
        self.ask.assert_called_once()

    def test_untrusted_identifier_is_not_repaired(self):
        self.assertRaisesRegex(ValueError,'编号',self.run_check,'蓝',Mock(side_effect=ValueError('未经核对的编号')))
        self.ask.assert_not_called()

    def test_new_body_also_needs_authorization(self):
        def validate(text):
            if text=='蓝':
                raise ValueError('restricted')
            return text
        self.assertRaisesRegex(ValueError,'restricted',self.run_check,'过长的测试内容用于复核',validate)
        self.ask.assert_called_once()

    def test_revocation_between_requests(self):
        self.guard.side_effect=[None,ValueError('changed')]
        self.assertRaisesRegex(ValueError,'changed',self.run_check,'红')
        self.ask.assert_not_called()

    def test_revocation_after_repair(self):
        self.guard.side_effect=[None,None,None,ValueError('changed')]
        self.assertRaisesRegex(ValueError,'changed',self.run_check,'红')
        self.ask.assert_called_once()

    def test_clarification_is_terminal(self):
        class Question(ValueError):
            pass
        self.assertRaises(Question,self.run_check,'蓝',Mock(side_effect=Question('正文行数不符。')))
        self.ask.assert_not_called()

    def test_exact_source_field_order(self):
        layout='正文一行，每行格式为「标签｜批次」。'
        self.assertEqual(loop55.field_check(layout,self.docs,'蓝｜03'),2)
        for text in ('03｜蓝','红｜03','蓝｜3','蓝｜03｜补充'):
            self.assertRaises(loop55.Unmet,loop55.field_check,layout,self.docs,text)

    def test_no_silent_guess_for_composed_sources(self):
        layout='只写一行，每行格式为「标签｜批次」。'
        for doc in ({'a':'标签：绿\n标签：青\n批次：02'}, {'a':'标签：绿','b':'批次：02'},
                    {'a':'批次：02\n还有一行说明'},{}):
            self.assertEqual(loop55.field_check(layout,doc,'草稿'),0)

    def test_new_constraints_require_recheck(self):
        p=loop55.proof(self.intent,self.goal,self.docs,'蓝','reviewed',[])
        other=intent55.analyze('正文必须包含「绿」。',[],'结果.md')
        self.assertRaises(loop55.Unmet,loop55.replay,other,'',{},'蓝','reviewed',p)

    def test_proof_json_round_trip(self):
        p=loop55.proof(self.intent,self.goal,self.docs,'蓝','reviewed',[])
        copy=json.loads(json.dumps(p))
        loop55.replay(self.intent,self.goal,self.docs,'蓝','reviewed',copy)
        for bad in (None,{},dict(p,route='corrected'),dict(p,proposals=['a']),
                    dict(p,accepted=loop55.fingerprint('x')),dict(p,fields=100)):
            self.assertRaises(loop55.Unmet,loop55.replay,self.intent,self.goal,self.docs,'蓝','reviewed',bad)

    def test_sheet_does_not_guess_a_new_number(self):
        self.goal='列名用「地点」「件数」，数据行恰好2行。'
        self.intent=intent55.analyze(self.goal,[],'核对.xlsx')
        self.assertRaises(loop55.Unmet,self.run_check,'[["错误","表头"],["西区",10]]')
        self.ask.assert_not_called()

    def test_tool_projection_and_verifier(self):
        goal=('根据「交接.xlsx」，只保留「状态」为「确认」的记录，计算「时长」=「次数」×「分钟」，'
              '输出列为「组名」「时长」，按「时长」降序，生成「时长.xlsx」。')
        source=[[['组名','状态','次数','分钟'],['一','确认','3','1.5'],
                 ['二','撤回','9','9'],['三','确认','2','4']]]
        original=deepcopy(source)
        plan,rows=tools55.solve(goal,source,'.xlsx')
        self.assertEqual(rows,[['组名','时长'],['三',8],['一',4.5]])
        self.assertEqual(source,original)
        intent=intent55.analyze(goal,['交接.xlsx'],'时长.xlsx')
        body=json.dumps(rows,ensure_ascii=False)
        receipt=loop55.proof(intent,goal,{},body,'projection55',[])
        loop55.replay(intent,goal,{},body,'projection55',receipt)
        self.assertRaises(loop55.Unmet,loop55.replay,intent,goal,{},body.replace('4.5','5.5'),'projection55',receipt)
