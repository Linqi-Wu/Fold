"""Local review must preserve the exact meaning and authority of the current turn."""
import json
from unittest import TestCase
from unittest.mock import patch

import agreement
import assist
import binding61
import inline68
import project56
import qwen

SOURCES=['朔风.txt','雨水.md']
FIELD='展厅号'
DEST='牌号.txt'
ROLES=dict(sources=SOURCES,field=FIELD,target=DEST)
TEXT='请帮忙对一下“朔风.txt”和《雨水.md》，关心的是「展厅号」。两边完全一致才新建‘牌号.txt’，正文只写一次原值。'
DRAFT='读取「朔风.txt」、「雨水.md」，核对「展厅号」，仅当原值完全相同时，写入新文件「牌号.txt」，只写原值。'
DIRECT='核对“朔风.txt”，《雨水.md》的「展厅号」。两份完全一致才新建‘牌号.txt’，只写原值。'
PROOF=dict(ROLES,match='完全一致',value='只写一次原值')


def result(data):
    return dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(data,ensure_ascii=False)))])


class Review(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile={'mode':'gguf'},rotation=None,
                                        local_session='one',BASE='http://127.0.0.1:21890'))
        self.api=self.enterContext(patch.object(qwen,'api',return_value=result(PROOF)))
        self.host=assist.Review()

    def offer(self,text=TEXT):
        msg=dict(action='ask',mode='smart',text=text,thread47='',request61=9)
        with self.assertRaises(binding61.EditAgreement) as caught:
            if not inline68.request(msg):binding61.initial(text)
        event=binding61.picker_event(caught.exception,msg)
        self.host.issue(caught.exception,msg,event,'')
        self.assertEqual(set(event),{'editAgreement','request61','thread47','reviewToken'})
        return dict(action='reviewAgreement',**{k:v for k,v in event.items() if k!='editAgreement'})

    def accept(self,command):
        return self.host.run(command,'',lambda:True)

    def test_mixed_pairs_preserve_input_for_local_inference(self):
        command=self.offer()
        self.api.assert_not_called()
        self.assertEqual(self.accept(command),DRAFT)
        payload=self.api.call_args.args[1]
        self.assertEqual(payload['messages'][1],dict(role='user',content=TEXT))
        self.assertNotIn('tools',payload)
        self.assertEqual(len(payload['messages']),2)
        self.assertEqual(self.accept(command),'')
        self.api.assert_called_once()

    def test_each_quote_style(self):
        for left,right in agreement._QUOTES.items():
            trans=str.maketrans({k:left for k in '“《「‘'}|{k:right for k in '”》」’'})
            question=TEXT.translate(trans)
            self.assertEqual(assist.candidate(question),(ROLES,DRAFT))
            self.assertEqual(self.accept(self.offer(question)),DRAFT)

    def test_no_new_session_or_changed_endpoint(self):
        for key,value in (('local_session','two'),('BASE','http://127.0.0.1:55555')):
            command=self.offer()
            with patch.object(qwen,key,value):
                self.assertFalse(self.accept(command))
        self.api.assert_not_called()

    def test_rotation_during_inference(self):
        def change(*args,**kwargs):
            qwen.local_session='two'
            return result(PROOF)
        self.api.side_effect=change
        self.assertFalse(self.accept(self.offer()))
        self.api.assert_called_once()

    def test_proof_must_come_from_the_instruction_not_a_title(self):
        text=TEXT.replace('朔风','相同原始值')
        altered=dict(PROOF,sources=['相同原始值.txt','雨水.md'])
        for key,value in [('match','相同'),('value','原始值'),('match','相同原始值.txt”')]:
            self.api.return_value=result(dict(altered,**{key:value}))
            self.assertFalse(self.accept(self.offer(text)))
        self.api.return_value=result(altered)
        self.assertTrue(self.accept(self.offer(text)))

    def test_target_first_or_last(self):
        for phrase in ('新建一个名为','创建一份叫做','建一个新文件','写入新文件','生成一个名为'):
            goal=f'要求{phrase}“牌号.txt”，正文只写一次原值。请对照《朔风.txt》和“雨水.md”，关注的是「展厅号」。前提是两份完全一致。'
            self.assertEqual(assist.candidate(goal),(ROLES,DRAFT),goal)
            self.assertEqual(self.accept(self.offer(goal)),DRAFT)

    def test_no_role_reassignment_or_new_evidence(self):
        for change in (dict(field='展厅'),dict(field='展廳号'),dict(sources=SOURCES[::-1]),
                       dict(sources=[DEST,SOURCES[1]],target=SOURCES[0]),dict(value='写2次原值'),
                       dict(reason='accepted'),dict(match='相同'),dict(value='“朔风.txt”')):
            self.api.return_value=result(dict(PROOF,**change))
            self.assertFalse(self.accept(self.offer()))

    def test_invalid_delimiters_and_conflicting_roles(self):
        for name in ('朔风.txt','“朔风.txt」','“朔风.txt','朔风.txt”','“《朔风.txt》”',
                     '“朔风.txt””','“朔风.txt”或“新单.md”','“雨水.MD”','“牌号.txt”',
                     '“朔风.txt\u200b”','“a/b.txt”','“朔风.txt”『备忘.txt』','“con.txt”'):
            text=TEXT.replace('“朔风.txt”',name)
            self.assertIsNone(assist.candidate(text),name)
            self.assertIsNone(project56.agreement(text))
        self.api.assert_not_called()

    def test_do_not_reduce_restrictions_to_a_suggestion(self):
        for clause in ('同意以后请再读。','只在两边接近时。','只看第一份。','再建一个“收据.md”。',
                       '我先确认。','也写字段名。','只用两份中的一份。','访问令牌。','还要提交。',
                       '只比较前缀。','或者都能写。','不一致时也写。','这是示例。','多写一遍。'):
            for goal in (TEXT+clause,clause+TEXT):
                self.assertIsNone(assist.candidate(goal),clause)
        self.api.assert_not_called()

    def test_punctuation_only_inside_source_lists(self):
        for separator in (', ', '，','、','和','与'):
            text=DIRECT.replace('，',separator,1)
            self.assertEqual(project56.agreement(text),project56.agreement(DRAFT))
            self.assertEqual(binding61.initial(text),('auto',None))
        for separator in ('，不读','，背景材料','，正文只写','，禁止读取','，改用','，或','，上传'):
            self.assertIsNone(project56.agreement(DIRECT.replace('，',separator,1)))
        self.api.assert_not_called()

    def test_body_cannot_borrow_value_from_the_condition(self):
        condition=TEXT.replace('两边完全','两边原值完全')
        for body in ('只写一次字段名','只写一次文件名','只写一次内容','只写一次原值，字段名也要保留',
                     '先写一次原值，再抄一次','只写一次原值，再写一遍原值','只写一次原值，也留一份',
                     '把文件名原样写一次','把字段名原样抄一次','把文件内容原样写一次',
                     '字段名也要，原值只写一次','文件名也要，原值只写一次'):
            self.assertIsNone(assist.candidate(condition.replace('只写一次原值',body)),body)
        for extra in ('我需要先确认。','我想先确认结果。','我也要先确认。','先由我确认。'):
            self.assertIsNone(assist.candidate(extra+condition),extra)
        self.api.return_value=result(dict(PROOF,value='两边原值'))
        self.assertFalse(self.accept(self.offer(condition)))
        self.api.return_value=result(PROOF)
        self.assertEqual(self.accept(self.offer(condition)),DRAFT)

    def test_output_count_is_scoped_to_the_destination(self):
        goal=TEXT.replace('新建','创建一份叫做')
        self.assertEqual(assist.candidate(goal),(ROLES,DRAFT))
        for count in ('一份','三份','四份'):
            self.assertIsNone(assist.candidate(goal.replace('两边',count)))

    def test_malformed_pair_requests_clarification_without_a_model(self):
        for text in (TEXT.replace('朔风.txt”','朔风.txt」'),TEXT.replace('《雨','雨'),TEXT.replace('展厅号','“展厅号”')):
            with self.assertRaises(binding61.EditAgreement) as caught:
                binding61.initial(text)
            self.assertIsNone(caught.exception.review_text)
            self.assertIn('引号',str(caught.exception))
        self.api.assert_not_called()

    def test_target_in_a_leading_clause_is_not_a_source(self):
        for sep in ('和','，',', '):
            goal=f'新文件叫“牌号.txt”，“朔风.txt”{sep}《雨水.md》里的‘展厅号’完全相同才新建，只写一次原值。'
            self.assertEqual(agreement.parse(goal),agreement.parse(DRAFT))
        self.api.assert_not_called()
