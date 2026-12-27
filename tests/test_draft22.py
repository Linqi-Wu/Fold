"""Offline draft regressions using invented requests and simulated completions."""
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller


class DraftGrounding(TestCase):
    def ask(self,goal,answer):
        c=Controller.__new__(Controller)
        c.dialog=[]
        c.window48=2048
        c.recall48=None
        choice=dict(message=dict(content=answer),finish_reason='stop')
        with patch('qwen.api',return_value=dict(choices=[choice])) as api:
            result=c.chat(goal)
        api.assert_called_once()
        self.system=api.call_args.args[1]['messages'][0]['content']
        return result

    def test_new_drafts_do_not_claim_a_source_text(self):
        for title in ('会议邀请邮件','讲座邀请函','排练通知','展览公告'):
            with self.subTest(title=title):
                answer=self.ask('请起草一份'+title+'。','保留了原稿。')
                body,note=answer.split('\n\n撰写依据\n')
                self.assertIn('[时间]',body)
                self.assertIn(title,note)
                self.assertIn('方括号',note)
                self.assertNotRegex(answer,'措辞|原稿|原文')

    def test_brackets_in_a_name_do_not_imply_an_unfilled_field(self):
        goal='拟一份“展厅[A]”展览通知，主题：木刻，时间：周二上午九点，地点：长廊。'
        body,note=self.ask(goal,'展览。').split('\n\n撰写依据\n')
        for term in ('“展厅[A]”','木刻','周二上午九点','长廊'):
            self.assertIn(term,body)
        self.assertNotRegex(note,'方括号|留待|措辞')

    def test_group_and_time_belong_in_the_body(self):
        for goal in ('请给竹笛三组写一条提醒。周六晚上七点在一号厅排练。',
                     '请写一则群提醒。竹笛三组，周六晚上七点在一号厅排练。',
                     '替我给竹笛三组写一条排练提醒。时间：周六晚上七点。地点：一号厅。',
                     '写一条提醒。\n竹笛三组周六晚上七点排练。\n地点是一号厅。',
                     '请给竹笛三组的同学们写条提醒。周六晚上七点在一号厅排练。'):
            with self.subTest(goal=goal):
                reply='笛友们，周六晚7点排练。记得提前到。\n\n撰写依据\n面向竹笛三组。'
                body,note=self.ask(goal,reply).split('\n\n撰写依据\n')
                for term in ('竹笛三组','周六晚上七点','一号厅','排练'):
                    self.assertIn(term,body)
                self.assertNotRegex(body,'笛友|提前|本周|7点')
                self.assertNotIn('措辞',note)

    def test_explicit_format_wins(self):
        for constraint in ('只给正文。','写成两句。','只输出 JSON。'):
            with self.subTest(constraint=constraint):
                goal='给山雀队写条提醒。周五九点训练。'+constraint
                self.assertEqual(self.ask(goal,'  指定内容  '),'  指定内容  ')
                self.assertNotIn('撰写依据',self.system)
        reply='山雀队，周五九点训练。请留意时间。'
        self.assertEqual(self.ask('给山雀队写两句提醒。周五九点训练。',reply),reply)
        self.assertIn('组名',self.system)
        self.assertNotIn('撰写依据',self.system)

    def test_unknown_clauses_and_changes_are_not_dropped(self):
        for request in ('周五在体育馆改期训练。','周五在体育馆暂停训练。','周五在体育馆改到操场训练。',
                        '周五训练。地点：体育馆中止训练。','周五训练。地点：体育馆。务必带水。',
                        '周五在体育馆提前到场训练。','周五训练。地点：体育馆限十人。',
                        '周五训练。地点：体育馆。地点：操场。','周五训练。请先确认人数。'):
            with self.subTest(request=request):
                self.assertEqual(self.ask('给山雀队写条提醒。'+request,request),request)
        self.assertEqual(self.ask('写条提醒。用英语给山雀队周五训练。','Practice on Friday.'),'Practice on Friday.')
