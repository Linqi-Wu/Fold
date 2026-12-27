"""Offline synthetic Smart creation and read-boundary regression."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from center_core import Controller, details
from conversations47 import Archive, LinkedPanels
from delivery50 import contract
from binding61 import NeedSources
import qwen
import scope53


class ExactText(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root, self.state = base/'Workspace', base/'State'
        self.root.mkdir()
        self.dest = self.root/'Memo.txt'
        (self.root/'Unused.txt').write_text('unselected',encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf',context=8192)))
        for api in ('qwen.api','socket.create_connection','holo.vision.request','autonomy.plan',
                    'server.PrivateServer.spawn','reason41.infer','workflow.Agent.execute',
                    'workspace40.digest','workflow.render','grounding.confirm_new_document'):
            trap = self.enterContext(patch(api, side_effect=AssertionError(api)))
            self.addCleanup(trap.assert_not_called)
        self.panels = LinkedPanels(self.root, None)
        self.c = Controller(self.root, self.state, test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.a = Archive(self.root, self.state)
        self.addCleanup(self.a.close)
        self.ids = []
        self.views = []

    def ask(self, text, **extra):
        msg = dict(action='ask', mode='smart', thread47='', preview=False, text=text)
        with patch.object(Path,'iterdir',side_effect=AssertionError('implicit folder access')):
            self.a.ask(self.c,dict(msg, **extra), self.ids.append,self.panels,self.views.append)

    def plan(self, text='把“红灯 002”保存为“Memo.txt”。', body='红灯 002'):
        self.ask(text)
        self.job, = self.ids
        info = details(self.w,self.job)
        self.assertEqual(info['literal68'],dict(target='Memo.txt',text=body))
        self.assertFalse(info['visual'])
        self.assertFalse(info['sources'])
        self.assertFalse(info['answer'])
        self.assertEqual(info['review'],'pending')
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.views[0]['turns'][0]['ask'],text)
        self.ticket = info['ticket']

    def act(self, action='approve', **extra):
        self.c.perform(dict(action=action,id=self.job,ticket=self.ticket,**extra),self.assertIsNotNone)

    def test_colon_prose_whitespace(self):
        self.plan('将以下文字原样写入“Memo.txt”：  007\r\nBlue\t \n','  007\nBlue\t \n')
        self.act()
        self.assertEqual(self.dest.read_bytes(),b'  007\nBlue\t \n')
        page = self.a.view(self.w,self.views[0]['id'])
        self.assertEqual(page['files'],[dict(path='Memo.txt',kind='output')])
        self.assertEqual(page['sources'],[])

    def test_literal_ui_words_never_trigger_actions(self):
        self.plan('新建“Memo.txt”，内容是“记事本 视觉保存 双模型”。','记事本 视觉保存 双模型')
        self.act()
        self.assertEqual(self.dest.read_text('utf8'),'记事本 视觉保存 双模型')

    def test_exact_spelling_is_data(self):
        self.plan('Save the text "Unused.txt" as "Memo.txt".','Unused.txt')
        self.act()
        self.assertEqual(self.dest.read_bytes(),b'Unused.txt')

    def test_forged_direct_grant_has_no_effect(self):
        self.plan()
        self.w.db.execute('delete from center_reviews where job=?',(self.job,))
        self.w.db.commit()
        self.w.resume(self.job)
        self.assertEqual(self.w.job(self.job)['status'],'failed')
        self.assertFalse(self.dest.exists())

    def test_replaced_draft_after_prepare(self):
        self.plan()
        self.act(hold=True)
        self.w.prepare(self.job,1,self.dest,'wrong')
        self.act('resume')
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.w.job(self.job)['status'],'failed')

    def test_target_created_since_prepare_never_adopted(self):
        self.plan()
        self.act(hold=True)
        self.w.prepare(self.job,1,self.dest,'红灯 002')
        self.dest.write_text('红灯 002',encoding='utf8')
        with patch('workflow.digest',side_effect=AssertionError) as digest:
            self.act('resume')
        digest.assert_not_called()
        self.assertEqual(self.w.job(self.job)['status'],'failed')

    def test_no_repeat_on_restart(self):
        self.plan()
        self.act()
        self.assertEqual(self.w.milestones(self.job)[1]['hash'],sha256('红灯 002'.encode()).hexdigest())
        other = Controller(self.root,self.state,test=True)
        self.addCleanup(other.close)
        with patch('workflow.Workflows.write',side_effect=AssertionError) as spy:
            other.w.resume(self.job)
        spy.assert_not_called()
        self.assertEqual(other.w.job(self.job)['status'],'done')

    def test_combined_request_does_not_reinterpret_text(self):
        for kwargs in (dict(attachments=['Unused.txt']),dict(temporary47=True),
                       dict(git47='project'),dict(reuse59='wrong')):
            with self.assertRaises(ValueError):
                self.ask('Save the text "ABC" as "Memo.txt".',**kwargs)
        self.assertEqual(self.ids,[])

    def test_ambiguous_no_input(self):
        from pending69 import NeedText
        from binding61 import picker_event
        for text in ('把刚才说的写入“Memo.txt”。','Save the paragraph above as "Memo.txt".'):
            with self.subTest(text=text), self.assertRaises(NeedText) as result:
                self.ask(text)
            self.assertEqual(picker_event(result.exception,dict(action='ask',request61=1)),{})
            self.assertIn('Memo.txt',self.views[-1]['turns'][-1]['reply'])
        for text in ('请把这段话保存为“Memo.txt”。','帮我写成“工作区材料.md”。'):
            with self.subTest(text=text), self.assertRaises(NeedSources):
                self.ask(text)
        self.assertFalse(self.ids)
        self.assertFalse(self.dest.exists())

    def test_unscoped_legacy_plan_cannot_resume(self):
        goal='把会议纪要导出到“Memo.txt”。'
        record = scope53.record(goal,['Unused.txt'],'Memo.txt')
        steps=[dict(op='read',path='Unused.txt'),dict(op='create',path='Memo.txt',workspace=True),
               dict(op='answer',scope53=record)]
        with self.assertRaisesRegex(ValueError, '正文'):
            contract(goal,steps)
