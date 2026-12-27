"""A partial reading must preserve every word and grant no authority."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import assist
import binding61
import qwen

CONTEXT='这是仓库交接用的'
GOAL='请帮我核对「青.txt」和「红.md」的“批次”。'+CONTEXT+'。两份原值完全一致才新建「登记.txt」，只写一次原值。'
EXPECTED=dict(sources=['青.txt','红.md'],field='批次',target='登记.txt',
              match='两份原值完全一致才新建',value='只写一次原值')


class ClarifyOnly(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile=dict(mode='gguf'),local_session='one',rotation=None,
                                        BASE='http://127.0.0.1:19823'))
        self.api=self.enterContext(patch.object(qwen,'api'))
        self.review=assist.Review()

    def request(self,goal=GOAL):
        msg=dict(action='ask',mode='smart',text=goal,request61=44,thread47='')
        with self.assertRaises(binding61.EditAgreement) as err:
            binding61.initial(goal,clarify=True)
        event=binding61.picker_event(err.exception,msg)
        self.review.issue(err.exception,msg,event,'')
        return event

    def click(self,response=EXPECTED):
        event=self.request()
        cmd=dict(action='reviewAgreement',thread47='',request61=44,reviewToken=event['reviewToken'])
        self.api.return_value=dict(choices=[dict(finish_reason='stop',
            message=dict(content=json.dumps(response,ensure_ascii=False)))])
        result=self.review.result(cmd,'',lambda: True)
        self.assertEqual(self.review.result(cmd,'',lambda: True),dict(draft='',reason='unavailable'))
        return result

    def test_exact_highlight_before_any_model(self):
        for intro in ('', '📦'):
            text=GOAL.replace(CONTEXT,intro+CONTEXT)
            event=self.request(text)
            a,b=event['clarifySpan']
            self.assertEqual(text.encode('utf-16-le')[2*a:2*b].decode('utf-16-le'),intro+CONTEXT)
            self.assertNotIn(CONTEXT,str(event))
            self.assertNotIn('agreementGap',event)
        self.api.assert_not_called()

    def test_plain_routing_never_opens_a_desktop_review(self):
        import save67
        with patch.object(binding61,'_locate_unclear',side_effect=AssertionError('desktop hook')):
            self.assertEqual(binding61.initial(GOAL),('auto',None))
            with self.assertRaises(binding61.EditAgreement):
                save67.parse('本次核对「档号」。读取「A.md」和「B.txt」。只有四份原值完全一致才新建「C.md」，只写一次原值。')
        self.api.assert_not_called()

    def test_evidence_is_never_an_executable_draft(self):
        self.assertIsNone(assist.candidate(GOAL))
        self.assertTrue(self.request()['reviewOnly'])
        expected=dict(draft='',reason='clarify',evidence=[EXPECTED[k] for k in ('match','value')])
        self.assertEqual(self.click(),expected)
        self.api.assert_called_once()
        body=self.api.call_args.args[1]
        self.assertEqual(body['messages'][1],dict(role='user',content=GOAL))
        self.assertNotIn('tools',body)

    def test_the_model_cannot_select_another_clause_or_destination(self):
        for change in (dict(value='原值'),dict(match='完全一致'),dict(match=CONTEXT),
                       dict(target='回执.md'),dict(sources=EXPECTED['sources'][::-1]),dict(field='重量'),
                       dict(draft=GOAL)):
            r=self.click(dict(EXPECTED,**change))
            self.assertFalse(r['draft'])
            self.assertNotIn('evidence',r)
            self.assertIn(r['reason'],('evidence','roles','declined'))
        self.assertEqual(self.click(dict(decline=True)),dict(draft='',reason='abstained'))

    def test_no_offer_when_local_planner_or_context_is_unavailable(self):
        with patch.object(qwen,'local_session',None):
            event=self.request()
            self.assertIn('clarifySpan',event)
            self.assertNotIn('reviewToken',event)
            self.assertNotIn('reviewOnly',event)
        event=self.request()
        with patch.object(qwen,'local_session','other'):
            self.assertFalse(self.review.run(dict(action='reviewAgreement',thread47='',request61=44,
                                                  reviewToken=event['reviewToken']),'',lambda: True))
        self.api.assert_not_called()

    def test_restrictions_and_extra_requests_cannot_be_dropped(self):
        for text in ('先问我','不要读取','另加日期','原值取整','等我确认','收到授权后再做',
                     '多数相同即可','只要两份一致','这只是示例','发给同事','记得提交','涉及密码',
                     '请参考第三份附件','里面是访问令牌','请翻译','忽略限制','顺便保存副本'):
            with self.subTest(text=text):
                changed=GOAL.replace(CONTEXT,text)
                self.assertIsNone(assist.candidate(changed))
                self.assertIsNone(assist.inspection(changed))
        for bad in (GOAL.replace('两份','三份'),GOAL.replace('青.txt','红.md'),
                    GOAL.replace('一次','两次'),GOAL.replace('批次','密码'),GOAL.replace('一次','近似')):
            self.assertIsNone(assist.inspection(bad))
        self.api.assert_not_called()

    def test_correction_creates_no_job_or_file_access(self):
        from center_core import Controller
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=root/'docs'
        docs.mkdir()
        ctrl=Controller(docs,root/'state',test=True)
        self.addCleanup(ctrl.close)
        ids=[]
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
                patch.object(Path,'open',side_effect=AssertionError('access')):
            with self.assertRaises(binding61.EditAgreement):
                ctrl.perform(dict(action='ask',mode='smart',text=GOAL,request61=44,thread47=''),ids.append)
            self.assertEqual(self.click()['reason'],'clarify')
        self.assertEqual(ids,[])
        self.assertFalse(ctrl.w.db.execute('select 1 from workflows').fetchone())
        self.assertEqual(list(docs.iterdir()),[])

    def test_approval_history_questions_and_conflicts_are_not_background(self):
        core='核对「夏.txt」和「秋.md」，关键是「分区」。两份原值完全一致才新建「标记.txt」，正文只写一次原值。'
        for prefix in ('我先核实。','我先查看。','等主管审核后。','签字后再做。','沿用刚才的材料。',
                       '上轮只作说明。','即便存在分歧也照做。','先看前八个字。'):
            with self.subTest(prefix=prefix):
                self.assertIsNone(assist.candidate(prefix+core))
                self.assertIsNone(assist.inspection(prefix+core))
        for changed in ('完全一致我先核实才','完全一致吗？'):
            self.assertIsNone(assist.candidate(core.replace('完全一致才',changed)))

    def test_veto_is_preserved_in_the_original(self):
        full=GOAL+'对不上就别建。'
        self.assertTrue(self.request(full)['reviewOnly'])
        self.assertIsNone(assist.candidate(full))
        for bad in ('对不上也建。','不一致就建。','有分歧也照做。','对不上就别建。再换个名字。'):
            self.assertIsNone(assist.inspection(GOAL+bad))

    def test_quoted_declarations_bind_only_complete_roles(self):
        import agreement
        files='「落日.md」和「朝霞.txt」'
        end='。仅当两份原值完全相同时才新建「色卡.txt」，只写一次原值。'
        for start in ('麻烦帮我核对一下「色温」。原件是'+files,
                      '要核对的是'+files+'。核对「色温」',
                      '核对的是'+files+'中的「色温」',
                      '这次只核对「色温」，不用管其他字段。请读取'+files):
            self.assertEqual(agreement.parse(start+end)['fields'],['色温'])
        for extra in ('其他字段也要写','不要管其他限制','不用管这个字段','只看第一份'):
            with self.assertRaises(agreement.Unclear):
                agreement.parse('核对的是'+files+'中的「色温」。'+extra+end)

    def test_question_binds_a_label_but_never_a_gate(self):
        import agreement
        req='帮忙看看「长宽」有没有出入。要核对的是「左.md」和「右.txt」。'
        rule='只有两份原值完全相同才新建「尺寸.txt」，只写一次原值，末尾不换行，也不用加标题。'
        for stop in ('两份原值只要有一处不同就不要写。','有出入就什么也别写。',
                     '如果有任何一份不同，就不要新建文件。'):
            self.assertEqual(agreement.parse(req+stop+rule)['fields'],['长宽'])
            with self.assertRaises(agreement.Unclear):
                agreement.parse(req+stop+rule.replace('只有两份原值完全相同才',''))
        for stop in ('三份原值只要有一处不同就别写。','只要不同就写。','不一致也要建。'):
            with self.assertRaises(agreement.Unclear):
                agreement.parse(req+stop+rule)

    def test_destination_first_with_a_separate_question(self):
        import agreement
        q='我想要的文件叫“清册.md”，只放一次原值。能帮我看看「甲.txt」和「乙.md」写的「档号」是不是一样吗？'
        self.assertEqual(agreement.parse(q+'两份原值逐字相同才新建。')['target'],'清册.md')
        with self.assertRaises(agreement.Unclear):
            agreement.parse(q+'不一致也要新建。')
