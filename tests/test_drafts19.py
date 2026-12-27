"""Draft boundaries with synthetic, single-request model replies."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller
from conversations47 import Archive


class DraftBoundaries(TestCase):
    def setUp(self):
        home=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.c=Controller(home/'workspace',home/'local',test=True)
        self.addCleanup(self.c.close)
        self.archive=Archive(self.c.w.root,home/'local')
        self.addCleanup(self.archive.close)
        self.api=self.enterContext(patch('qwen.api'))
        self.enterContext(patch.object(self.c.w,'submit',side_effect=AssertionError))
        self.c.window48=2048

    def ask(self,goal,response,*,sid='',reason='stop'):
        self.api.reset_mock()
        self.api.return_value=dict(choices=[dict(message=dict(content=response),finish_reason=reason)])
        views=[]
        self.archive.ask(self.c,dict(action='ask',mode='smart',thread47=sid,text=goal),
                         self.fail,None,views.append)
        self.api.assert_called_once()
        _,args=self.api.call_args.args
        self.assertNotIn('tools',args)
        self.assertLessEqual(sum(len(m['content'].encode())+14 for m in args['messages'])
                             +args['max_tokens'],2048)
        row=views[-1]['turns'][-1]
        self.assertEqual(row['ask'],goal)
        self.assertFalse(row.get('job'))
        return row['reply']

    def test_unconfirmed_facts_do_not_become_an_announcement(self):
        for topic,change,bad in (
            ('讲座','延期','讲座延期，地点不变。'),
            ('培训','推迟','培训推迟至下周五。'),
            ('比赛','取消','因暴雨取消比赛，费用将于7日内退回。'),
            ('活动','改期','活动改期到明天，仍在南大厅。'),
            ('例会','延期','请先提供延期原因和地点？'),
            ('读书会','取消','读书会照常举行。'),
            ('演出','延期','演出延期。已通知所有观众。'),
        ):
            with self.subTest(topic=topic):
                goal='请帮我起草一份'+topic+change+'通知。'
                result=self.ask(goal,bad)
                body,mark,note=result.partition('\n\n撰写依据\n')
                self.assertTrue(mark and note)
                self.assertIn(topic,body)
                self.assertIn(change,body)
                self.assertIn(topic+change,note)
                self.assertNotIn(bad,body)
                self.assertNotRegex(body,'地点不变|新日期不变|照常|暴雨|明天|南大厅|已通知|[?？]')

    def test_clean_draft_retained_and_note_is_separate(self):
        text='各位好，活动延期。感谢理解。'
        result=self.ask('写一条活动延期通知。',text)
        self.assertEqual(result.split('\n\n撰写依据\n')[0],text)
        self.assertIn('撰写依据',result)

    def test_explicit_and_structured_turns_are_literal(self):
        for text,answer in (
            ('帮我写一条会议改期通知，地点不变，改为周日九点。只给正文。','会议改至周日九点，地点不变。'),
            ('写一份演出延期通知，只输出 JSON。','{"原因":null}'),
            ('只写一句培训取消通知。','培训已取消。'),
            ('翻译“例会延期通知”，只给英文。','Meeting postponement notice'),
            ('按原话输出「讲座取消，费用原路退回」。','讲座取消，费用原路退回。'),
            ('写一条活动延期通知，请先问我原因。','原因是什么？'),
        ):
            self.assertEqual(self.ask(text,answer),answer)

    def test_respects_prior_details_in_the_same_conversation(self):
        sid=self.archive.append('','分享会改到周日，教室不变。','好。')
        reply='分享会改到周日，教室不变。'
        self.assertEqual(self.ask('帮我写一条分享会改期通知。',reply,sid=sid),reply)

    def test_never_hide_errors_or_truncation(self):
        goal='帮我拟一份活动取消通知。'
        self.assertIn('回答已截断',self.ask(goal,'活动已',reason='length'))
        with self.assertRaisesRegex(ValueError,'模型未返回文字'):
            self.ask(goal,'  ')
