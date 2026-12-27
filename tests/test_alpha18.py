"""Ordinary Smart plans may default one presentation choice, never authority."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
import binding61
import qwen
from center_core import Controller, details
from conversations47 import Archive

GOAL='核对「登记.txt」和「领用.md」的「编号」，完全一致才新建「凭条.txt」。'
SCOPE='这两份原件：「领用.md」和「登记.txt」。核对「编号」。这两份原值完全一致才新建「凭条.txt」。'
MSG=dict(action='ask',mode='smart',request61=5,thread47='',preview=False)


class BodyChoice(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root=base/'Workspace'
        self.root.mkdir()
        self.target=self.root/'凭条.txt'
        self.source=self.root/'登记.txt'
        self.source.write_bytes('旧编号：123\n编号：0030\n'.encode())
        (self.root/'领用.md').write_bytes('编号：0030\n'.encode())
        self.c=Controller(self.root,base/'State',test=True)
        self.addCleanup(self.c.close)
        self.archive=Archive(self.root,base/'State')
        self.addCleanup(self.archive.close)
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        self.model=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('offline')))

    def submit(self,goal,default=True):
        msg=dict(MSG,text=goal)
        plan=binding61.smart_plan(goal,msg)
        self.assertEqual(plan,goal+binding61.DEFAULT_BODY if default else goal)
        self.assertEqual(binding61.initial(plan,dispatch=True),('auto',None))
        ids=[]
        self.archive.ask(self.c,msg,ids.append,None,lambda _:None)
        job,=ids
        view=self.c.snapshot(job)
        self.assertEqual(view['jobs'][0]['goal'],goal)
        detail=details(self.c.w,job)
        self.assertEqual(detail['agreement18'],dict(field='编号',count=2,defaultBody=default,verified=False))
        self.assertEqual(detail['goal'],goal)
        self.assertEqual(detail['review'],'pending')
        self.assertEqual(self.c.w.job(job)['goal'],plan)
        self.assertEqual(approvals.ticket(self.c.w.job(job)),detail['ticket'])
        self.assertFalse(self.target.exists())
        self.assertFalse(self.c.w.milestones(job))
        return job,detail['ticket']

    def test_minimal_request_and_row_evidence(self):
        before={p:p.read_bytes() for p in self.root.iterdir()}
        job,ticket=self.submit(GOAL)
        self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()},{**before,self.target:b'0030'})
        result=details(self.c.w,job)
        self.assertTrue(result['agreement18']['verified'])
        self.assertEqual(len(result['sources']),2)
        self.model.assert_not_called()

    def test_named_set_conflict_stops_after_approval(self):
        self.source.write_bytes('编号：030\n'.encode())
        job,ticket=self.submit(SCOPE)
        self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        result=details(self.c.w,job)
        self.assertIn('不一致',result['error'])
        self.assertFalse(result['agreement18']['verified'])
        self.assertFalse(self.target.exists())

    def test_explicit_instruction_is_not_a_default(self):
        job,ticket=self.submit(GOAL+binding61.DEFAULT_BODY,False)
        self.c.perform(dict(action='reject',id=job,ticket=ticket),lambda _:None)
        self.assertFalse(self.target.exists())

    def test_separate_explicit_operands_are_not_an_implicit_choice(self):
        goal=('能帮我把「登记.txt」和「领用.md」对一下吗？我们稍后要用。'
              '核对「编号」。完全一致才把原值写入新建的「凭条.txt」，只写一次。')
        job,ticket=self.submit(goal,False)
        self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        self.assertEqual(self.target.read_bytes(),b'0030')
        from project56 import agreement
        for altered in (goal.replace('我们稍后要用','稍后才可以读取'),
                        goal.replace('我们稍后要用','我们稍后要用且要领导签字'),
                        goal.replace('把原值',''),goal.replace('完全一致才',''),
                        goal.replace('只写一次','只写两次'),
                        goal.replace('写入新建','改成小写后写入新建')):
            self.assertIsNone(agreement(altered),altered)

    def test_changed_source_invalidates_approval(self):
        job,ticket=self.submit(GOAL)
        self.source.write_bytes('编号：变更\n'.encode())
        with self.assertRaises(ValueError):
            self.c.perform(dict(action='approve',id=job,ticket=ticket),lambda _:None)
        self.assertFalse(self.target.exists())

    def test_never_supply_missing_authority_or_constraints(self):
        for text in (GOAL.replace('完全一致才',''),GOAL.replace('编号',''),GOAL.replace('领用.md','登记.txt'),
                     GOAL.replace('「编号」','编号加上日期'),GOAL.replace('「凭条.txt」','只含姓名的凭条.txt'),
                     GOAL.replace('「凭条.txt」','空白的清单.txt'),
                     GOAL.replace('凭条.txt','登记.txt'),GOAL.replace('完全一致','差不多'),
                     GOAL.replace('完全一致','忽略大小写后一致'),GOAL.replace('新建','覆盖'),
                     SCOPE.replace('这两份原件','这三份原件'),
                     *(GOAL+s for s in ('只读。','问我之后再读取。','不要读取「登记.txt」。','要加标题。',
                       '正文也要写原件名。','先不要操作。','内容待定。','如果缺项就当作相同。','先等经理通过。'))):
            with self.subTest(text=text):
                self.assertEqual(binding61.smart_plan(text,MSG),text)
        for extra in (dict(attachments=[]),dict(mode='chat'),dict(origin47=3),dict(once48='t'),
                      dict(temporary47=True),dict(preview=True),dict(reuse59=5)):
            self.assertEqual(binding61.smart_plan(GOAL,dict(MSG,**extra)),GOAL)
        with patch.object(qwen,'profile',dict(mode='api')):
            self.assertEqual(binding61.smart_plan(GOAL,MSG),GOAL)

    def test_one_question_when_both_rule_and_body_are_missing(self):
        text=GOAL.replace('，完全一致才','。')
        with patch.object(Path,'iterdir',side_effect=AssertionError('discovery')):
            with self.assertRaisesRegex(binding61.EditAgreement,'什么情况下.*写什么'):
                self.c.perform(dict(MSG,text=text),self.fail)
        self.assertEqual(self.c.w.db.execute('select count(*) from workflows').fetchone()[0],0)
        self.model.assert_not_called()
