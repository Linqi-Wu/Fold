"""Directly addressed writing tasks. All model responses are simulated."""
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller


class DirectDraftTests(TestCase):
    def ask(self,goal,reply='请说明收件人、地址并于明天答复。',*,history=False,finish='stop'):
        c=Controller.__new__(Controller)
        c.dialog=[dict(role='user',content='单行即可。'),dict(role='assistant',content='好。')] if history else []
        c.window48=4096
        c.recall48=None
        choice=dict(message=dict(content=reply),finish_reason=finish)
        with patch('qwen.api',return_value=dict(choices=[choice])) as api:
            answer=c.chat(goal,smart=True)
        api.assert_called_once()
        payload=api.call_args.args[1]
        self.assertNotIn('tools',payload)
        self.assertEqual(payload['messages'][-1],dict(role='user',content=goal))
        self.assertEqual(c.dialog[-1],dict(role='assistant',content=answer))
        return answer

    def draft(self,goal):
        result=self.ask(goal)
        body,mark,note=result.partition('\n\n撰写依据\n')
        self.assertTrue(body and mark and note)
        self.assertIn('收件人',note)
        self.assertNotIn('[收件人]',body)
        self.assertNotRegex(result,'地址|明天答复|请说明|已发|扫码|报名')
        return body,note

    def test_direct_recipient_keeps_known_facts(self):
        body,note=self.draft('给灯塔组写一封“潮位观测”培训邀请邮件，主题：读数练习，时间：下周五 10:15，地点：东楼 B-2。')
        for term in ('灯塔组','“潮位观测”培训','读数练习','下周五 10:15','东楼 B-2','[署名]'):
            self.assertIn(term,body)
        self.assertEqual(body.count('灯塔组'),1)
        self.assertNotRegex(body,r'\[(主题|时间|地点)\]')
        for key in ('时间','地点','主题'):self.assertIn(key,note)

    def test_optional_fields_and_one_greeting(self):
        for goal,group in (('拟一封给海棠社的讲座邀请函。','海棠社'),
                           ('请给滑雪队的队员们写一封活动邀请信。','滑雪队的队员们'),
                           ('帮我给「采样 A」写一封例会邀请邮件。','「采样 A」'),
                           ('给云山班写一则研讨会邀请。','云山班')):
            with self.subTest(goal=goal):
                body,_=self.draft(goal)
                self.assertEqual(body.count(group),1)
                for x in ('[时间]','[地点]','[主题]','诚邀'):self.assertIn(x,body)
                if group.startswith('「'):self.assertNotIn('大家',body)

    def test_named_recipient_keeps_old_and_new_times_apart(self):
        body,note=self.draft('起草一则给贝壳队的周二上午九点的比赛改期通知，改至下周五 18:20。')
        self.assertIn('贝壳队',body)
        self.assertRegex(body,'原定[^。]*周二上午九点[^。]*比赛改期')
        self.assertRegex(body,'新时间[^。]*下周五 18:20')
        self.assertIn('原定时间',note)
        self.assertIn('新时间',note)

    def test_unspecified_new_time_is_not_a_commitment(self):
        body,note=self.draft('请给北辰读书会写一份展览延期公告。')
        self.assertIn('北辰读书会',body)
        self.assertIn('展览延期',body)
        self.assertIn('[新时间]',body)
        self.assertNotRegex(body,'不变|另行|保证|原定|周[一二三四五六日]')
        self.assertNotIn('原定时间',note)
        body,_=self.draft('写一则给戏剧班的第九周周三彩排取消通知。')
        self.assertIn('第九周周三',body)
        self.assertIn('彩排取消',body)
        self.assertNotRegex(body,'新时间|补课|退款|不变')

    def test_one_explicit_addressee_is_required(self):
        for goal in ('为木工组写一封培训邀请邮件。','写一份绘画组活动取消通知。',
                     '给摄影组和灯光组写一封培训邀请函。','给小溪队及杏子队写一则比赛延期通知。',
                     '给花园组写一条给山林组的集合取消通知。','写给雕塑班家长的活动邀请。',
                     '给各组分别写一封会议邀请函。','给春风组写一封会议邀请邮件，收件人：青山组。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'需核对署名和对象。'),'需核对署名和对象。')

    def test_keep_special_requirements_and_unresolved_changes(self):
        for goal in ('给风筝组写一则课程取消通知，只有下雨才取消。','给书友会写一封讲座邀请邮件，限会员。',
                     '给星辰组写一则项目例会改期通知，时间：本周三。','给地理班写一条比赛取消通知，改至明晚。',
                     '给丝竹队写一封培训邀请邮件，时间：周六；时间：周日。',
                     '写一份给版画组的课程延期通知，只要正文。','给戏剧班写一封讲座邀请邮件，逐字输出“讲座”。',
                     '给戏剧班写一封活动邀请函，地点：东楼，然后去西楼。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'  原文  '),'  原文  ')

    def test_never_replace_followup_or_truncation(self):
        goal='给鹭岛组写一份培训邀请函。'
        self.assertEqual(self.ask(goal,'一句话。',history=True),'一句话。')
        self.assertEqual(self.ask(goal,'原始回答',finish='length'),'原始回答\n（回答已截断）')

    def test_unmarked_roles_and_style_clauses_are_not_facts(self):
        for goal in ('给我代学生会写一份会议取消通知。','给甲乙两组写一封活动邀请函。',
                     '给各部门写一封会议邀请函。','给彩虹组写一封活动邀请函，地点：东厅用双语。',
                     '给花园组写一封培训邀请邮件，主题：春游要简短。',
                     '给丝竹队写一封研讨会邀请信，主题：调音语气正式一点。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'保留要求。'),'保留要求。')

    def test_quoted_name_can_still_identify_a_group(self):
        body,_=self.draft('给“长跑队的队员们”写一封比赛邀请函。')
        self.assertIn('“长跑队的队员们”',body)
        self.assertIn('大家好',body)
        self.assertNotIn('您好',body)

    def test_recipient_and_place_do_not_swallow_forwarding_or_another_instruction(self):
        for goal in ('写一封给王老师抄送家委会的培训邀请邮件。','给小林跟合唱团写一份演出取消通知。',
                     '写一封给李老师代发家委会的培训邀请邮件。','给红山组写一封会议邀请邮件，地点：东厅记得带证件。',
                     '给红山组写一封会议邀请邮件，地点：北楼A室抄送王老师。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'按完整要求处理。'),'按完整要求处理。')
