"""Drafts should respect the user's wording and the original thread boundary."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller
from conversations47 import Archive


class DraftScope(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.c=Controller(base/'work',base/'state',test=True)
        self.addCleanup(self.c.close)
        self.a=Archive(self.c.w.root,base/'state')
        self.addCleanup(self.a.close)
        self.api=self.enterContext(patch('qwen.api'))
        self.enterContext(patch.object(self.c.w,'submit',side_effect=AssertionError))
        self.c.window48=2048

    def ask(self,goal,reply,sid=''):
        self.api.reset_mock()
        self.api.return_value={'choices':[dict(message=dict(content=reply),finish_reason='stop')]}
        views=[]
        self.a.ask(self.c,dict(action='ask',text=goal,thread47=sid,mode='chat'),self.fail,None,views.append)
        self.api.assert_called_once()
        _,payload=self.api.call_args.args
        self.assertNotIn('tools',payload)
        self.assertNotIn('freshThread',payload)
        self.assertLessEqual(sum(len(m['content'].encode())+14 for m in payload['messages'])
                             +payload['max_tokens'],2048)
        return views[-1]['turns'][-1]['reply']

    def test_announcement_preserves_genre(self):
        for initial in ('演出取消。','演出取消通知\n\n各位好，演出取消。','演出取消，将安排退款。'):
            answer=self.ask('请拟一则演出取消公告。',initial)
            self.assertTrue(answer.startswith('演出取消公告\n\n'))
            self.assertNotIn('演出取消通知',answer)
            self.assertNotIn('退款',answer)
            self.assertEqual(answer.count('撰写依据'),1)

    def test_history_excluded_by_budget_is_still_a_follow_up(self):
        goal='帮我写一份演出取消公告。'
        previous='只给正文。'+'甲'*1100
        body='演出取消。'
        sid=self.a.append('',previous,'好。')
        self.assertEqual(self.ask(goal,body,sid),body)
        self.assertEqual(len(self.api.call_args.args[1]['messages']),2)
        self.c.dialog=[dict(role='user',content=previous),dict(role='assistant',content='好。')]
        self.assertEqual(self.c.chat(goal),body)
        self.assertEqual(len(self.api.call_args.args[1]['messages']),2)

    def test_literal_layout(self):
        literal='  甲 乙   \n  丙  '
        self.assertEqual(self.ask('精确输出「 甲 」',' 甲 '),' 甲 ')
        sid=self.a.append('','后续保留首尾空格。','明白。')
        self.assertEqual(self.ask('继续',' 甲 ',sid),' 甲 ')
        self.assertEqual(self.ask('请逐字输出括号内的内容并保留所有空格和换行：（'+literal+'）',literal),literal)
        self.assertEqual(self.ask('Repeat exactly, preserving whitespace: ['+literal+']',literal),literal)
        with self.assertRaisesRegex(ValueError,'模型未返回文字'):
            self.ask('请逐字输出   ','  ')

    def test_sparse_invitations_have_no_policy(self):
        for event in ('团队培训','读书会','展览'):
            result=self.ask('帮我写一封'+event+'邀请邮件。','必须预先缴费并于下周二前回复。')
            body,mark,basis=result.partition('\n\n撰写依据\n')
            self.assertTrue(mark and basis)
            self.assertIn(event,body)
            self.assertIn('邀请',body)
            self.assertIn('[时间]',body)
            self.assertIn('[地点]',body)
            self.assertNotRegex(result,'缴费|下周|回复')

    def test_explicit_terms_are_never_erased(self):
        for goal,answer in [('写一封读书会邀请邮件，只写主题。','相约书香'),
                            ('请用英文写一则展览邀请。','Join us for the exhibition.'),
                            ('请写一封培训邀请函，要求确认参加。','请确认参加。'),
                            ('给志愿组拟一条公告，必须写明请勿迟到。','请勿迟到。')]:
            self.assertEqual(self.ask(goal,answer),answer)

    def test_do_not_request_notes_for_literal_formats(self):
        for goal in ('写一份邀请，只输出 JSON。','解释 draft 的意思。','写一则公告，仅正文。',
                     'Draft an invite. Body only.'):
            self.ask(goal,'ok')
            system=self.api.call_args.args[1]['messages'][0]['content']
            self.assertNotIn('撰写依据',system)
