"""Invented named activities and simulated completions. No model or device."""
import re
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller


class NamedActivityDrafts(TestCase):
    def ask(self,goal,reply,*,history=None,reason='stop'):
        c=Controller.__new__(Controller)
        c.dialog=history or []
        c.window48=2048
        c.recall48=None
        choice=dict(message=dict(content=reply),finish_reason=reason)
        with patch('qwen.api',return_value=dict(choices=[choice])) as api:
            result=c.chat(goal)
        api.assert_called_once()
        payload=api.call_args.args[1]
        self.assertNotIn('tools',payload)
        self.assertEqual(payload['messages'][-1],dict(role='user',content=goal))
        self.assertEqual(c.dialog[-1],dict(role='assistant',content=result))
        return result

    def draft(self,goal):
        bad=('本周六在南馆集合，仅限会员，每人两件，扫码报名，先到先得。'
             '\n\n撰写依据\n沿用原稿的收费规则。')
        result=self.ask(goal,bad)
        body,mark,note=result.partition('\n\n撰写依据\n')
        self.assertTrue(body.strip() and mark and note.strip())
        self.assertEqual(result.count('撰写依据'),1)
        self.assertLessEqual(len([s for s in re.split('[。！？]',note) if s.strip()]),2)
        self.assertNotRegex(result,'[本这下]周|南馆|会员|每人|两件|扫码|报名|先到|原稿|收费')
        return body

    def test_audience_and_activity_survive_together(self):
        for goal,group,name,kind in (
                ('请给白桦读书会写一则书签互换活动通知。','白桦读书会','书签互换','通知'),
                ('为青枝社拟一份种子交换活动公告。','青枝社','种子交换','公告'),
                ('帮我给浮云组起草一条纸鸢彩绘活动通知。','浮云组','纸鸢彩绘','通知')):
            with self.subTest(goal=goal):
                body=self.draft(goal)
                for term in (group,name+'活动',kind,'[时间]','[地点]'):
                    self.assertIn(term,body)

    def test_unaddressed_names_at_and_outside_the_boundaries(self):
        for name in ('采风','河谷自然观察与植物拓印体验日'):
            with self.subTest(name=name):
                body=self.draft('写一则'+name+'活动公告。')
                for term in (name+'活动','公告','[时间]','[地点]'):
                    self.assertIn(term,body)
        for name in ('春','河谷自然观察与植物拓印体验之旅','青叶A'):
            with self.subTest(name=name):
                reply='请保留标题中的“'+name+'”。'
                self.assertEqual(self.ask('写一则'+name+'活动公告。',reply),reply)

    def test_explicit_topic_is_distinct_from_the_activity_name(self):
        body=self.draft('请为花灯社写一则灯谜竞猜活动公告，主题：桥畔旧影，时间：周六下午两点半，地点：北楼 B-2。')
        for term in ('花灯社','灯谜竞猜活动','桥畔旧影','周六下午两点半','北楼 B-2'):
            self.assertIn(term,body)
        self.assertNotRegex(body,r'\[(主题|时间|地点)\]')

    def test_only_missing_logistics_need_placeholders(self):
        for key,value,missing in (('时间','周三 15:40','地点'),('地点','西侧长廊','时间')):
            with self.subTest(key=key):
                body=self.draft('拟一份水彩写生活动通知，'+key+'：'+value+'。')
                self.assertIn('水彩写生活动',body)
                self.assertIn(value,body)
                self.assertIn('['+missing+']',body)
                self.assertNotIn('['+key+']',body)

    def test_an_audience_or_time_prefix_cannot_consume_part_of_a_clause(self):
        body=self.draft('写给星光会的周四下午两点的折纸体验活动通知。')
        for term in ('星光会','周四下午两点','折纸体验活动'):self.assertIn(term,body)
        for text in ('给三班家长的义卖活动通知','给摄影组及美术组的外拍活动通知',
                     '给石印组志愿者观摩活动通知','周六下午三点前结束的义卖活动通知',
                     '周日八点左右的晨跑活动通知','周四 下午两点 前结束采风活动通知',
                     '周六三点前集合的摄影组训练通知','给家委会的合唱团训练通知','表格版义卖活动通知'):
            with self.subTest(text=text):
                answer='保留这条要求。'
                self.assertEqual(self.ask('请写一份'+text+'。',answer),answer)

    def test_existing_quoted_title_keeps_its_punctuation(self):
        body=self.draft('给杉木组写一则「苔原·B」活动通知。')
        for term in ('杉木组','「苔原·B」活动','[时间]','[地点]'):
            self.assertIn(term,body)

    def test_exact_outputs_keep_their_original_layout(self):
        for constraint,reply in (('只给正文。','欢迎参加木雕体验活动。'),
                                 ('逐字输出“  木雕  ”。','  木雕  '),
                                 ('只输出 JSON。','{"标题":"木雕体验活动通知"}')):
            with self.subTest(constraint=constraint):
                goal='请给松林社写一份木雕体验活动通知。'+constraint
                self.assertEqual(self.ask(goal,reply),reply)

    def test_changes_are_not_part_of_a_neutral_name(self):
        for text in ('取消陶艺体验活动通知','延期陶艺体验活动公告','更换场地的陶艺体验活动通知',
                     '陶艺体验活动取消通知','陶艺体验活动延期公告'):
            with self.subTest(text=text):
                reply='请留意'+text+'。'
                self.assertEqual(self.ask('给小溪组写一则'+text+'。',reply),reply)

    def test_quantity_and_eligibility_cannot_be_dropped(self):
        for text in ('限十人参加的拼图交流活动通知','仅限会员的拼图交流活动公告',
                     '每人两盒的拼图交流活动通知','会员专属拼图交流活动公告',
                     '拼图交流活动公告，每人带两盒','拼图交流活动通知，须有参赛资格'):
            with self.subTest(text=text):
                reply='  '+text+'  '
                self.assertEqual(self.ask('起草一则'+text+'。',reply),reply)

    def test_unparsed_clauses_and_conflicting_fields_pass_through(self):
        for extra in ('雨天转到室内','地点：中庭，地点：天台','时间：周二或周四','请附交通路线'):
            with self.subTest(extra=extra):
                goal='为星桥社写一份星空观察活动通知，'+extra+'。'
                self.assertEqual(self.ask(goal,extra),extra)

    def test_extra_actions_counts_and_combined_labels_are_not_names(self):
        for goal in ('请起草并打印活动通知。','拟写并转发棋社的会议通知。',
                     '写两条活动通知。','写两份天文组的训练提醒。',
                     '写一则捐书活动通知，地点：东楼须预约。','写一则捐书活动通知，主题：共享地点为南馆。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'保留完整要求。'),'保留完整要求。')

    def test_a_venue_cannot_swallow_a_second_step_or_condition(self):
        for goal in ('写一则通知：周五在东厅签到后去西厅排练。',
                     '起草一份彩绘活动通知，地点：东厅如遇雨去西厅。',
                     '写一份水彩活动通知，地点：东厅并保存。',
                     '写一则提醒：周二在东厅集合然后去小剧院排练。'):
            with self.subTest(goal=goal):
                self.assertEqual(self.ask(goal,'逐项保留。'),'逐项保留。')

    def test_previous_turns_and_truncated_completions_are_preserved(self):
        goal='写一份花草拓印活动通知。'
        history=[dict(role='user',content='之后只给标题。'),dict(role='assistant',content='好。')]
        self.assertEqual(self.ask(goal,'花草拓印',history=history),'花草拓印')
        partial=self.ask(goal,'各位伙伴',reason='length')
        self.assertTrue(partial.startswith('各位伙伴'))
        self.assertIn('已截断',partial)
        self.assertNotIn('撰写依据',partial)
