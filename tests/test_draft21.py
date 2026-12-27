"""Synthetic requests and deliberately inaccurate replies. No model or device."""
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller


class DraftFacts(TestCase):
    def ask(self,goal,answer,*,history=None,reason='stop'):
        # Exercise the text path without initialising a workspace or a device.
        c=Controller.__new__(Controller)
        c.dialog=history or []
        c.window48=2048
        c.recall48=None
        choice=dict(message=dict(content=answer),finish_reason=reason)
        with patch('qwen.api',return_value=dict(choices=[choice])) as endpoint:
            result=c.chat(goal,smart=True)
        endpoint.assert_called_once()
        payload=endpoint.call_args.args[1]
        self.assertNotIn('tools',payload)
        self.assertEqual(payload['messages'][-1],dict(role='user',content=goal))
        self.assertEqual(c.dialog[-1],dict(role='assistant',content=result))
        return result

    def body(self,goal,bad):
        result=self.ask(goal,bad)
        text,mark,note=result.partition('\n\n撰写依据\n')
        self.assertTrue(text and mark and note)
        self.assertNotIn('撰写依据',note)
        self.assertNotIn(bad,result)
        return text

    def test_invites_have_one_editable_subject(self):
        for kind in ('邀请','邀请函','邀请邮件'):
            with self.subTest(kind=kind):
                body=self.body('写一封会议'+kind+'。','请扫码入群。')
                for field in ('主题','时间','地点'):
                    self.assertEqual(body.count('['+field+']'),1)

    def test_event_name_is_data_and_week_is_not_inferred(self):
        for when in ('周四下午三点','下周四 15:30','本周四晚八点','第十二周周四'):
            with self.subTest(when=when):
                body=self.body('帮我写一则'+when+'的“潮汐 A.7”项目例会通知。',
                               '下下周四晚九点举行潮夕项目例会。')
                self.assertIn('“潮汐 A.7”项目例会',body)
                self.assertIn(when,body)
                self.assertNotIn('下下周',body)
                if when.startswith('周'):self.assertNotRegex(body,'[本下这]周')

    def test_topic_and_location_replace_instead_of_following_blanks(self):
        body=self.body('拟一封研讨会邀请邮件，主题：滨河慢行，时间：星期二上午九点半，地点：北楼 B-3。',
                       '本周二上午九点在北楼 3 层召开，务必携带证件。')
        for word in ('滨河慢行','星期二上午九点半','北楼 B-3'):
            self.assertIn(word,body)
        self.assertNotRegex(body,r'本周|证件|\[(主题|时间|地点)\]')

    def test_ordinary_notice_does_not_set_policy(self):
        body=self.body('请起草一份「山野」活动通知。',
                       '仅限会员，名额二十个，先到先得。')
        self.assertIn('「山野」活动',body)
        self.assertNotRegex(body,'会员|名额|先到|收费|扫码')

    def test_team_and_time_can_appear_on_either_side_of_reminder(self):
        for request in ('帮我给星河二组写一条提醒，周六晚上七点排练。',
                        '写一条提醒：星河二组周六晚上七点排练。',
                        '替我写条群消息，提醒星河二组周六晚上七点排练。',
                        '请写一份周六晚上七点星河二组排练提醒。',
                        '起草一条星河二组排练提醒，周六晚上七点。',
                        '写给星河二组的排练提醒，时间：周六晚上七点。'):
            with self.subTest(request=request):
                body=self.body(request,'星河合唱团本周六晚7点集合，请提前十五分钟到。')
                for term in ('星河二组','周六晚上七点','排练'):self.assertIn(term,body)
                self.assertNotRegex(body,'本周|集合|提前|合唱团')
                self.assertNotIn('[',body)

    def test_venue_and_event_name_in_a_sentence(self):
        body=self.body('起草一则通知：周一 09:10 在东区 A-5 室举行“拾光”分享会。',
                       '本周一上午九点在东区五楼举办时光分享会。')
        for term in ('周一 09:10','东区 A-5 室','“拾光”分享会'):self.assertIn(term,body)
        self.assertNotIn('本周',body)
        body=self.body('写一条提醒：周五“青鹭”读书会。','青鹭小组本周五集合。')
        self.assertIn('“青鹭”读书会',body)

    def test_replacement_date_is_explicit(self):
        body=self.body('拟一则周一的项目周会改期公告，改到周三上午10点。','项目周会挪至下周。')
        self.assertIn('周一',body)
        self.assertIn('周三上午10点',body)
        self.assertNotIn('下周',body)

    def test_original_date_is_not_the_new_date(self):
        body=self.body('帮我写一条周日下午两点的“野径”讲座延期通知。',
                       '“野径”讲座改到下周日下午两点，地点不变。')
        self.assertIn('原定',body)
        self.assertIn('周日下午两点',body)
        self.assertIn('“野径”讲座延期',body)
        self.assertNotRegex(body,'下周|不变')

    def test_location_must_not_consume_a_change_of_plan(self):
        for change in ('暂停','停止','中止','推迟','推后','取消','暂缓','不再','延期','谢绝参加','改成线上'):
            goal=f'写一则通知：周五在体育馆{change}训练。'
            reply=f'周五在体育馆{change}训练。'
            with self.subTest(change=change):
                self.assertEqual(self.ask(goal,reply),reply)

    def test_preserve_format_even_after_a_free_text_label(self):
        for phrase in ('地点在二楼 用两句写完','主题是春游 写成三段','地点在礼堂 限两行','主题：交流会 用英语'):
            with self.subTest(phrase=phrase):
                self.assertEqual(self.ask('写一份会议通知，'+phrase+'。','原稿。'), '原稿。')

    def test_bounded_venue_retains_action(self):
        body=self.body('写一条提醒：周五在体育馆训练。','周五在北门集合。')
        self.assertIn('在体育馆训练',body)

    def test_decline_partial_matches_and_leave_constraints_intact(self):
        for goal in ('写一份活动通知，仅限会员，须提前登记。','写一封英文会议邀请邮件。',
                     '写一份活动通知，地点：北楼，地点：南楼。','写一份活动通知，地点：北楼只给正文。',
                     '写一条周五的例会通知，只返回一行。','请写一封读书会邀请邮件，主题：月光。不要解释。',
                     '拟一份简短但正式的培训通知。','写一条活动通知，时间：周五或周六。',
                     '写条提醒，桃花社周一排练，先问我地点。','写条提醒，别提醒吉他组周一排练。',
                     '写一条提醒，月光队周一排练，周二改成比赛。','写一条提醒，周一排练，地点不变。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'  模型答复  '),'  模型答复  ')
        history=[dict(role='user',content='后续只输出标题。'),dict(role='assistant',content='明白。')]
        goal='写一则周六的展览通知。'
        self.assertEqual(self.ask(goal,'展览',history=history),'展览')
        self.assertIn('已截断',self.ask(goal,'展',reason='length'))
