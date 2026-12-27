"""Constrained local extraction and independent validation, without a server."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import assist
import binding61
import qwen
import request61
import workspace40


QUESTION='帮我对一下‘秋箱.txt’和《冬箱.md》，关键是“品类”。两边原值完全一致才新建「货签.txt」，正文只写一次原值。'
PROOF=dict(sources=['秋箱.txt','冬箱.md'],field='品类',target='货签.txt',match='完全一致',value='只写一次原值')
DRAFT='读取「秋箱.txt」、「冬箱.md」，核对「品类」，仅当原值完全相同时，写入新文件「货签.txt」，只写原值。'


class ConditionalRouting(TestCase):
    goal='读取「运行.md」和「说明.txt」，核对「批次」，仅当原值完全相同时，写入新文件「清册.txt」，只写原值。'

    def test_one_dissent_is_not_one_input(self):
        for word in ('任一份','任意一份'):
            self.assertEqual(request61.classify(self.goal+word+'不一致都不新建。'),'auto')
            counted=self.goal.replace('仅当原值','仅当这两份原值')+word+'不一致都不新建。'
            self.assertEqual(request61.classify(counted),'auto')
            self.assertEqual(request61.classify(counted.replace('这两份','这三份')),'pick')
            for bad in ('只读'+word+'。',word+'不一致也写。','上次的'+word+'不一致都不新建。',
                        word+'不一致都不新建。'+word+'都可。'):
                self.assertEqual(request61.classify(self.goal+bad),'pick')

    def test_filename_does_not_authorize_an_action(self):
        with TemporaryDirectory() as d,patch.object(qwen,'profile',dict(mode='gguf')):
            root=Path(d)
            names=['运行.md','说明.txt']
            for name in names:(root/name).write_text('X',encoding='utf8')
            self.assertEqual(workspace40.select(root,self.goal,natural=True),(sorted(names),'清册.txt'))
            self.assertIsNone(workspace40.select(root,self.goal.replace('批次','下载'),natural=True))
            with self.assertRaises(binding61.EditAgreement):
                workspace40.select(root,self.goal+'请运行脚本。',natural=True)
            self.assertFalse((root/'清册.txt').exists())


class ReviewSchema(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile=dict(mode='gguf'),local_session='one',rotation=None,
                                        BASE='http://127.0.0.1:19823'))
        self.api=self.enterContext(patch.object(qwen,'api'))
        self.review=assist.Review()

    def offer(self):
        msg=dict(action='ask',mode='smart',text=QUESTION,thread47='',request61=13)
        with self.assertRaises(binding61.EditAgreement) as caught:
            binding61.initial(QUESTION)
        event=binding61.picker_event(caught.exception,msg)
        self.review.issue(caught.exception,msg,event,'')
        return dict(action='reviewAgreement',**{k:v for k,v in event.items() if k!='editAgreement'})

    def click(self,answer,**extra):
        self.api.return_value=dict(choices=[dict(finish_reason='stop',
            message=dict(content=json.dumps(answer,ensure_ascii=False),**extra))])
        command=self.offer()
        result=self.review.result(command,'',lambda:True)
        self.assertEqual(self.review.result(command,'',lambda:True),dict(draft='',reason='unavailable'))
        return result

    def test_no_preselected_answer_and_no_hidden_context(self):
        self.assertEqual(self.click(PROOF),dict(draft=DRAFT))
        self.api.assert_called_once()
        path,body=self.api.call_args.args
        self.assertEqual(path,'/v1/chat/completions')
        fmt=body['response_format']
        self.assertEqual(fmt['type'],'json_object')
        proof,abstain=fmt['schema']['anyOf']
        self.assertEqual(set(proof['properties']),set(PROOF))
        self.assertEqual(set(proof['required']),set(PROOF))
        self.assertFalse(proof['additionalProperties'])
        self.assertEqual(abstain['properties'],{'decline':{'const':True}})
        self.assertEqual(abstain['required'],['decline'])
        self.assertFalse(abstain['additionalProperties'])
        self.assertEqual(proof['properties']['sources']['minItems'],2)
        self.assertEqual(proof['properties']['sources']['maxItems'],6)
        for k in ('field','target','sources'):
            self.assertNotIn('enum',json.dumps(proof['properties'][k]))
        choices=proof['properties']['match']['enum']
        self.assertEqual(choices,proof['properties']['value']['enum'])
        self.assertIn('帮我对一下',choices)
        self.assertIn('两边原值完全一致才新建',choices)
        self.assertIn('正文只写一次原值',choices)
        self.assertTrue(all(x in QUESTION for x in choices))
        self.assertNotIn('const',json.dumps(proof))
        self.assertNotIn('tools',body)
        system,user=body['messages']
        self.assertEqual(user,dict(role='user',content=QUESTION))
        for literal in PROOF['sources']+[PROOF['field'],PROOF['target']]:
            self.assertNotIn(literal,json.dumps([system,fmt],ensure_ascii=False))

    def test_explicit_abstention_is_not_malformed_output(self):
        self.assertEqual(self.click({'decline':True}),dict(draft='',reason='abstained'))
        for bad in ({'decline':1},{'decline':'true'},dict(PROOF,decline=True),{},dict(decline=False)):
            self.assertEqual(self.click(bad),dict(draft='',reason='declined'))
        self.assertEqual(self.api.call_count,6)

    def test_evidence_menu_does_not_annotate_or_resolve_the_answers(self):
        parts=assist._fragments(QUESTION)
        for word in ('秋箱.txt','品类','冬箱.md','货签.txt'):
            self.assertFalse(any(word in segment for segment in parts))
        self.assertEqual(self.click(dict(PROOF,match='两边原值完全一致才新建',value='正文只写一次原值')),
                         dict(draft=DRAFT))
        for match,value in (('正文只写一次原值','两边原值完全一致才新建'),
                            ('正文只写一次原值','正文只写一次原值'),('帮我对一下','正文只写一次原值')):
            self.assertEqual(self.click(dict(PROOF,match=match,value=value)),dict(draft='',reason='evidence'))

    def test_fragment_boundaries_are_exact(self):
        self.assertEqual(assist._fragments('  只  写原值，核实“备注”中的原值。只  写原值。'),
                         ['只  写原值','核实','中的原值'])
        self.assertNotIn('一致',assist._fragments('一“甲”致'))

    def test_incompatible_runtime_must_not_retry_or_send_to_another_model(self):
        self.api.side_effect=RuntimeError('unsupported schema')
        self.assertEqual(self.review.result(self.offer(),'',lambda:True),dict(draft='',reason='service'))
        self.api.assert_called_once()

    def test_grammar_does_not_authorize_roles_or_substitutions(self):
        for change in (dict(sources=PROOF['sources'][::-1]),dict(sources=['秋箱.txt','其他.md']),
                       dict(target='其他.txt'),dict(field='品类值')):
            self.assertEqual(self.click(dict(PROOF,**change)),dict(draft='',reason='roles'))
        for change in (dict(match='原值'),dict(value='两边原值'),dict(value='原值'),
                       dict(match='只写一次原值'),dict(value='只写一次'),dict(value='只写原值')):
            self.assertEqual(self.click(dict(PROOF,**change)),dict(draft='',reason='evidence'))

    def test_untrusted_completion_metadata(self):
        for extra in (dict(refusal='stop'),dict(tool_calls=[{}]),dict(function_call={'name':'save'})):
            self.assertEqual(self.click(PROOF,**extra),dict(draft='',reason='declined'))
        self.assertEqual(self.api.call_count,3)

    def test_decision_only_exposes_bounded_status(self):
        for bad in (None,[],{'error':'private'},dict(PROOF,extra='private')):
            self.assertEqual(self.click(bad),dict(draft='',reason='declined'))
        cmd=self.offer()
        with patch.object(qwen,'local_session','two'):
            self.assertEqual(self.review.result(cmd,'',lambda:True),dict(draft='',reason='unavailable'))
        self.assertEqual(self.api.call_count,4)
