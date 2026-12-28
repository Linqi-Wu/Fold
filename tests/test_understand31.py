"""Isolated, synthetic intent and workflow checks. No live services."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import binding61
import qwen
import understand31 as u
from center_core import Controller,row_state
from conversations47 import Archive,LinkedPanels

QUESTION='帮我对一下“青箱.txt”和《蓝箱.md》，关键是「批号」这一栏。两边原值完全一致才新建“标签.txt”，正文只写一次原值。'
ANSWER=dict(sources=['青箱.txt','蓝箱.md'],field='批号',target='标签.txt',rule='equal_raw_once')


def message(text=QUESTION,**options):
    return dict(dict(action='ask',mode='smart',text=text,preview=False,thread47='',
                     request61=1,temporary47=False),**options)


def response(answer=ANSWER,**extra):
    raw=answer if isinstance(answer,str) else json.dumps(answer,ensure_ascii=False)
    return dict(choices=[dict(finish_reason='stop',message=dict(content=raw,**extra))])


class Interpret(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,BASE='http://127.0.0.1:18400',rotation=None,
                            local_session='synthetic',profile={'mode':'gguf'}))
        self.api=self.enterContext(patch.object(qwen,'api',return_value=response()))

    def test_scope(self):
        self.assertTrue(u.eligible(message()))
        for opt in [dict(thread47='previous'),dict(reuse59=None),dict(preview=True),dict(mode='chat'),
                    dict(temporary47=True),dict(git47={}),dict(attachments=[]),dict(once48='x'),
                    dict(origin47=1),dict(queued97=True),dict(after97=1),dict(request61=True)]:
            self.assertFalse(u.eligible(message(**opt)))
        for opt in [dict(local_session=None),dict(profile={'mode':'api'}),dict(rotation='changing'),
                    dict(BASE='http://example.invalid:8000')]:
            with patch.multiple(qwen,**opt):self.assertFalse(u.eligible(message()))
        for prefix in ['不要访问文件，','请勿交给模型，','只读，','假设这句话，','直接上传，','密码：','../',
                       '仅检查文件名，','不要交给 AI，','不要给 Qwen，','不可打开，','不允许访问，']:
            self.assertFalse(u.eligible(message(prefix+QUESTION)),prefix)
        self.api.assert_not_called()

    def test_conflicting_claims(self):
        for wrong in [dict(sources=['蓝箱.md','青箱.txt']),dict(field='编号'),dict(target='青箱.txt'),
                      dict(target='标签.txt.bak'),dict(target='../标签.txt'),dict(sources=['青箱.txt',None]),
                      dict(field=42),dict(rule='any_match'),dict(approve=True)]:
            self.api.return_value=response(dict(ANSWER,**wrong))
            with self.assertRaises(binding61.EditAgreement):u.interpret(message(),lambda:True)

    def test_untrusted_response(self):
        for r in [response({'decline':True}),response(dict(ANSWER,rule='decline')),
                  response('{"field":0,"field":1}'),response(tool_calls=[{}]),
                  response('[]'),dict(choices=[]),None,response('X'*3000)]:
            self.api.return_value=r
            with self.assertRaises(binding61.EditAgreement):u.interpret(message(),lambda:True)
        self.api.side_effect=TimeoutError
        with self.assertRaises(binding61.EditAgreement):u.interpret(message(),lambda:True)

    def test_gate(self):
        for old,new in [('两边','三份'),('完全一致','不完全一致'),('一致才','一致也不能'),
                        ('一致才','一致或接近就'),('原值完全','去掉空格后完全'),('才新建','才覆盖'),
                        ('一次','两遍'),('一次','一次编号和'),('原值。','原值和文件名。'),
                        ('这一栏','和颜色'),('新建','等我答复再新建'),('批号','出货批号')]:
            self.assertIsNone(u.verify(QUESTION.replace(old,new),ANSWER,None),new)
        for kind in ['文件名','来源文件内容','字段名']:
            self.assertIsNone(u.verify(QUESTION.replace('两边原值','两边'+kind),ANSWER,None))
        t=QUESTION.replace('“青箱.txt”','青箱.txt')
        self.assertIsNone(u.verify(t,dict(ANSWER,sources=['帮我对一下青箱.txt','蓝箱.md']),None))
        for end in ['撤回。','相同也不要建。','然后发给同事。','还要另一份文件。','等我说可以再读。',
                    '另起一份文件。','给出来源文件。','记下来源。','原值。']:
            self.assertIsNone(u.verify(QUESTION+end,ANSWER,None),end)

    def test_resolve_without_file_access(self):
        for s in [QUESTION,QUESTION+'否则不建文件。',
                  '请比对青箱.txt和蓝箱.md的批号，原值一样才创建标签.txt，只放一次原值。',
                  '请核对「青箱.txt」和「蓝箱.md」的「批号」，完全相同才新建「标签.txt」，正文只写原值。']:
            with patch('builtins.open',side_effect=AssertionError):
                plan=u.interpret(message(s),lambda:True)
                self.assertEqual(plan.request()['sources'],ANSWER['sources'])
                self.assertEqual(plan.receipt()['inputSha256'],sha256(s.encode()).hexdigest())
            self.assertEqual(self.api.call_args.args[1]['messages'][1],dict(role='user',content=s))
        self.assertEqual(self.api.call_count,4)

    def test_session_change(self):
        with self.assertRaises(ValueError):u.interpret(message(),lambda:False)
        self.api.assert_not_called()
        def rotate(*args,**kw):
            qwen.local_session='changed'
            return response()
        self.api.side_effect=rotate
        with self.assertRaises(ValueError):u.interpret(message(),lambda:True)

    def test_equivalent_new_wording(self):
        goal='交接班要留个底。请拿“青箱.txt”和“蓝箱.md”对一下「批号」。两边一模一样才新建《标签.txt》，只存一次原值。否则不要创建文件。'
        self.api.side_effect=[response(),response(dict(decision='allow'))]
        plan=u.interpret(message(goal),lambda:True)
        self.assertEqual(plan.target,'标签.txt')
        self.assertEqual(self.api.call_count,2)
        second=self.api.call_args.args[1]
        self.assertEqual(json.loads(second['messages'][1]['content']),dict(request=goal,plan=plan.goal))
        self.assertNotIn('tools',second)

    def test_semantic_veto(self):
        goal='交接班要留个底。'+QUESTION
        for value in [dict(decision='reject'),dict(decision='allow',file='X'),dict(),None]:
            self.api.side_effect=[response(),response(value)]
            with self.assertRaises(binding61.EditAgreement):u.interpret(message(goal),lambda:True)
        self.assertEqual(self.api.call_count,8)

    def test_conditional_stop_is_not_a_global_denial(self):
        goal='核对青箱.txt 和蓝箱.md 里的批号。两边原值完全一致才新建标签.txt，只写一次批号原值。不同就指出差异，不要写文件。'
        self.api.side_effect=[response(),response(dict(decision='allow'))]
        plan=u.interpret(message(goal),lambda:True)
        self.assertEqual(plan.label,'批号')
        self.assertEqual(plan.original,goal)
        self.assertEqual(self.api.call_count,2)
        with patch.object(u,'_equivalent',return_value=True):
            for variant in [goal+'先别建。',goal+'要是没完成就登记。',goal.replace('不同','相同'),
                            goal.replace('完全一致才','不一致才'),goal.replace('不要写文件','另外生成文件')]:
                self.assertIsNone(u.verify(variant,ANSWER,u._session(),enabled=lambda:True),variant)

    def test_semantic_stop(self):
        def service(*a,**k):
            if self.api.call_count==1:return response()
            qwen.local_session='replaced'
            return response(dict(decision='allow'))
        self.api.side_effect=service
        with self.assertRaisesRegex(ValueError,'本机服务'):
            u.interpret(message('交接班要留个底。'+QUESTION),lambda:True)

    def test_even_a_positive_review_has_no_authority(self):
        with patch.object(u,'_equivalent',return_value=True):
            for extra in ['文件还要加上日期。','相同也不要建。','直接发送。','如果有一个不同也创建。','只准看标题。','另起一份记录。',
                          '记下来源。','给出来源文件。','只看压缩包里的。','同时覆盖旧稿。','只保留最后三位。']:
                self.assertIsNone(u.verify(QUESTION+extra,ANSWER,u._session(),enabled=lambda:True),extra)


class Workflow(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,BASE='http://127.0.0.1:18400',rotation=None,
                            local_session='synthetic',profile={'mode':'gguf'}))
        self.api=self.enterContext(patch.object(qwen,'api',return_value=response()))
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root=base/'Workspace'
        self.c=Controller(self.root,base/'state',test=True)
        self.addCleanup(self.c.close)
        self.a=Archive(self.root,base/'state')
        self.addCleanup(self.a.close)
        for n in ANSWER['sources']:(self.root/n).write_bytes('颜色：赤\n批号：007-K\n'.encode())
        self.target=self.root/ANSWER['target']
        self.jobs=[]

    def ask(self):
        self.a.ask(self.c,message(),self.jobs.append,LinkedPanels(self.root,None),lambda _:None)

    def prepare(self):
        self.ask()
        self.api.assert_called_once()
        self.assertNotIn('007-K',repr(self.api.call_args))
        n,=self.jobs
        state=row_state(self.c.w,n)
        self.assertEqual(state['review'],'pending')
        self.assertFalse(self.target.exists())
        job=self.c.w.job(n)
        self.assertEqual(job['steps'][2]['interpretation31'],dict(kind='equal_copy',
            inputSha256=sha256(QUESTION.encode()).hexdigest(),planner='local'))
        self.assertNotIn('007-K',repr(job['steps']))
        self.assertNotEqual(job['goal'],QUESTION)
        self.assertEqual(self.a.view(self.c.w,self.a.linked(n))['turns'][0]['ask'],QUESTION)
        return dict(action='approve',id=n,ticket=state['ticket'])

    def test_approved_equal(self):
        m=self.prepare()
        self.c.perform(m,lambda _:None)
        self.assertEqual(self.target.read_bytes(),b'007-K')
        self.api.assert_called_once()

    def test_mismatch_before_approval(self):
        (self.root/'蓝箱.md').write_bytes('批号：7-K'.encode())
        self.ask()
        self.assertEqual(self.jobs,[])
        self.assertFalse(self.c.last_read32['consistent'])
        self.assertIn('「批号」不一致。第1份第2行、第2份第1行',self.c.last_read32['reply'])
        self.assertFalse(self.target.exists())

    def test_reject_or_change(self):
        m=self.prepare()
        with self.assertRaises(ValueError):self.c.perform(dict(m,ticket='bad'),lambda _:None)
        self.c.perform(dict(m,action='reject'),lambda _:None)
        self.assertFalse(self.target.exists())

    def test_interpretation_bound_to_ticket(self):
        import approvals
        m=self.prepare()
        j=self.c.w.job(m['id'])
        j['steps'][2]['interpretation31']['inputSha256']='0'*64
        self.assertNotEqual(approvals.ticket(j),m['ticket'])

    def test_source_drift(self):
        m=self.prepare()
        (self.root/'青箱.txt').write_bytes('批号：008-K'.encode())
        try:self.c.perform(m,lambda _:None)
        except ValueError:pass
        self.assertFalse(self.target.exists())
        self.assertNotEqual(row_state(self.c.w,m['id'])['state'],'done')

    def test_stop(self):
        def stop(*args,**kwargs):
            self.c.intent_enabled=lambda:False
            return response()
        self.api.side_effect=stop
        with patch('workspace40.select',side_effect=AssertionError):
            with self.assertRaises(ValueError):self.ask()
        self.assertEqual(self.jobs,[])

    def test_declined_before_selection(self):
        self.api.return_value=response(dict(ANSWER,field='颜色'))
        with patch('workspace40.select',side_effect=AssertionError):
            with self.assertRaises(binding61.EditAgreement):self.ask()
        self.assertEqual(self.jobs,[])
