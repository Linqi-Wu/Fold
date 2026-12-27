"""Synthetic Smart messages. No model process or desktop is needed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import assist
import binding61
import listing83
import qwen
from center_core import Controller, row_state


GOAL='请帮忙对一下「签收.md」和「入库.txt」，关心的是「架位」。两边完全一致才新建「仓位.txt」，正文只写一次原值。'
DRAFT='读取「签收.md」、「入库.txt」，核对「架位」，仅当原值完全相同时，写入新文件「仓位.txt」，只写原值。'
PARSED=dict(sources=['签收.md','入库.txt'],field='架位',target='仓位.txt',match='完全一致',value='只写一次原值')
MSG=dict(action='ask',mode='smart',text=GOAL,thread47='',request61=3)


def reply(obj,finish='stop',**extra):
    content=json.dumps(obj,ensure_ascii=False) if type(obj)!=str else obj
    return dict(choices=[dict(finish_reason=finish,message=dict(content=content,**extra))])


class ReviewTests(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile=dict(mode='gguf'),rotation=None,
                                        local_session='test',BASE='http://127.0.0.1:11111'))
        self.api=self.enterContext(patch.object(qwen,'api',return_value=reply(PARSED)))
        self.review=assist.Review()

    def offer(self,request=MSG,thread=''):
        with self.assertRaises(binding61.EditAgreement) as exc:
            binding61.initial(GOAL,dispatch=True)
        event=binding61.picker_event(exc.exception,request)
        self.review.issue(exc.exception,request,event,thread)
        return dict(action='reviewAgreement',**{k:v for k,v in event.items() if k!='editAgreement'})

    def run_click(self,command=None,enabled=lambda:True):
        return self.review.run(command or self.offer(),'',enabled)

    def test_requires_a_user_choice_and_returns_only_a_draft(self):
        command=self.offer()
        self.assertFalse(listing83.may_change(command))
        self.assertNotIn('签收',str(command))
        self.api.assert_not_called()
        self.assertEqual(self.run_click(command),DRAFT)
        self.assertFalse(self.run_click(command))
        self.api.assert_called_once()
        (url,payload),kw=self.api.call_args
        self.assertEqual(url,'/v1/chat/completions')
        self.assertNotIn('tools',payload)
        self.assertEqual([m['role'] for m in payload['messages']],['system','user'])
        self.assertEqual(payload['messages'][1]['content'],GOAL)
        self.assertEqual(kw['timeout'],35)

    def test_no_offer_outside_active_smart_turn(self):
        for change in ({'mode':'chat'},{'origin47':4},{'request61':True},{'request61':0},
                       {'attachments':[]},{'temporary47':True},{'queued97':1},{'git47':1},
                       {'thread47':'f'*32},{'text':'请先别写。'+GOAL},{'once48':'t'},{'reuse59':'t'}):
            self.assertNotIn('reviewToken',self.offer(dict(MSG,**change)))
        self.api.assert_not_called()

    def test_invalid_or_stale_click_spends_token(self):
        for change in ({'request61':3.0},{'thread47':'2'*32},{'reviewToken':'a'*32},
                       {'action':'ask'},{'text':GOAL},{'request61':4}):
            valid=self.offer()
            self.assertFalse(self.run_click(dict(valid,**change)))
            self.assertFalse(self.run_click(valid))
        with patch('assist.time.monotonic',side_effect=[10.,131.]):
            self.assertFalse(self.run_click())
        self.assertFalse(self.run_click(enabled=lambda:False))
        self.assertFalse(self.review.run(self.offer(),'f'*32,lambda:True))
        self.api.assert_not_called()

    def test_session_must_still_be_local(self):
        for change in (dict(profile={'mode':'api'}),dict(local_session=None),dict(rotation=object()),
                       dict(BASE='http://localhost:5000'),dict(BASE='http://127.0.0.1:5000/other')):
            command=self.offer()
            with patch.multiple(qwen,**change):
                self.assertFalse(self.run_click(command))
                self.assertNotIn('reviewToken',self.offer())
        self.api.assert_not_called()

    def test_transport_failures_and_stop_after_reply(self):
        for raw in (reply(PARSED,'length'),reply(PARSED,tool_calls=[{}]),reply(PARSED,function_call={'x':1}),
                    reply('{"sources":[],"sources":[]}'),reply('[]'),reply('original text'),dict()):
            self.api.return_value=raw
            self.assertFalse(self.run_click())
        self.api.return_value=reply(PARSED)
        self.assertFalse(self.run_click(enabled=iter([True,False]).__next__))
        self.api.side_effect=ValueError('private transport error')
        self.assertFalse(self.run_click())

    def test_model_never_decides_permissions_or_invents_a_value(self):
        for changes in (dict(sources=['签收.md']),dict(sources=PARSED['sources'][::-1]),
                        dict(sources=['签收.md','仓位.txt'],target='入库.txt'),dict(field='位'),
                        dict(target='新文件.txt'),dict(match='近似'),dict(value='原样'),dict(text=DRAFT)):
            self.api.return_value=reply(dict(PARSED,**changes))
            self.assertFalse(self.run_click())
        self.api.return_value=reply('{"field":"架位",'+json.dumps(PARSED)[1:])
        self.assertFalse(self.run_click())

    def test_invalidation_during_review_discards_the_reply(self):
        def delayed(*args,**kwargs):
            self.review.clear()
            return reply(PARSED)
        self.api.side_effect=delayed
        self.assertFalse(self.run_click())
        self.api.assert_called_once()

    def test_restrictions_secrets_and_approximate_match_stay_blocked(self):
        for text in ('请翻译下文：'+GOAL,GOAL+'收到许可再做。',GOAL+'等通知后执行。',
                     GOAL.replace('两边','三个文件'),GOAL.replace('完全','后四位'),
                     GOAL.replace('一次','两次'),GOAL.replace('一次','前两位')):
            self.assertIsNone(assist.candidate(text))
        for secret in ('密码','访问令牌','口令','私钥'):
            text=GOAL.replace('架位',secret)
            # Even if the router were to offer a correction for this text,
            # session eligibility must independently reject sensitive data.
            error=binding61.EditAgreement('review',review_text=text)
            msg=dict(MSG,text=text)
            event=binding61.picker_event(error,msg)
            self.review.issue(error,msg,event,'')
            self.assertNotIn('reviewToken',event)
        for clause in ('以近似一致为条件','以近似一致作前提','以后四位相同为依据'):
            text=f'核对「甲.txt」和「乙.md」中的「收据」，{clause}新建「新单.txt」，原样抄一次。'
            self.assertTrue(assist.agreement.possible(text))
            self.assertIsNone(assist.candidate(text))
        self.api.assert_not_called()

    def test_denials_partial_instructions_and_unbound_quotes(self):
        for changed in ('禁止读取。'+GOAL,'请先等我确认。'+GOAL,'举个例子。'+GOAL,'回顾聊天记录。'+GOAL,
                        GOAL.replace('才新建','时，需要我确认才能新建'),GOAL+'请只查阅「附册.txt」。',
                        GOAL.replace('只写','每份只写'),GOAL.replace('原值','原值和字段名'),
                        GOAL+'再保存到「归档.txt」。',GOAL+'新建一个名为「归档.txt」的文件。',
                        GOAL+'同时提交。',GOAL+'再加上标题。',GOAL+'还要参考备忘.txt。',
                        GOAL.replace('「架位」','「架位」或「颜色」'),GOAL.replace('两边','三份'),
                        GOAL.replace('完全','大致'),GOAL.replace('架位','架位」和「姓名'),
                        GOAL.replace('签收.md','入库.TXT'),GOAL.replace('签收.md','../单.txt'),
                        GOAL.replace('「架位」','架位'),GOAL.replace('原值','内容')):
            with self.subTest(text=changed):
                self.assertIsNone(assist.candidate(changed))
        self.api.assert_not_called()

    def test_literal_and_picker_ambiguity_never_becomes_a_write(self):
        import inline68
        goal='把「架位」的原值只写一次到新文件「仓位.txt」。要求「签收.md」和「入库.txt」完全一致才可以新建。'
        with self.assertRaises(binding61.EditAgreement) as exc:
            if not inline68.request(dict(MSG,text=goal)):binding61.initial(goal)
        self.assertEqual(exc.exception.review_text,goal)
        self.api.assert_not_called()

    def test_fully_scoped_copy_goes_to_the_ordinary_approval_path(self):
        import inline68
        goal='核对「签收.md」与「入库.txt」，仅当完全一致时才将「架位」原样写入新文件「仓位.txt」。'
        self.assertIsNone(inline68.request(dict(MSG,text=goal)))
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=base/'docs'
        docs.mkdir()
        for name in PARSED['sources']:(docs/name).write_text('架位：A09',encoding='utf8')
        ctrl=Controller(docs,base/'state',test=True)
        self.addCleanup(ctrl.close)
        ids=[]
        ctrl.perform(dict(MSG,text=goal),ids.append)
        job,=ids
        status=row_state(ctrl.w,job)
        self.assertEqual(status['review'],'pending')
        self.assertFalse((docs/'仓位.txt').exists())
        ctrl.perform(dict(action='approve',id=job,ticket=status['ticket']),lambda _:None)
        self.assertEqual((docs/'仓位.txt').read_bytes(),b'A09')
        self.api.assert_not_called()

    def test_suggestion_has_no_access_to_workspace_or_permission_to_run(self):
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        docs=root/'docs'
        docs.mkdir()
        for file in PARSED['sources']:(docs/file).write_text('架位：08',encoding='utf8')
        ctrl=Controller(docs,root/'state',test=True)
        self.addCleanup(ctrl.close)
        ids=[]
        with patch.object(Path,'iterdir',side_effect=AssertionError('listing')), \
             patch.object(Path,'open',side_effect=AssertionError('access')):
            with self.assertRaises(binding61.EditAgreement):
                ctrl.perform(MSG,ids.append)
            self.assertEqual(self.run_click(),DRAFT)
        self.assertFalse(ids)
        self.assertFalse(ctrl.w.db.execute('select 1 from workflows').fetchone())
        (docs/'入库.txt').write_text('架位：8',encoding='utf8')
        ctrl.perform(dict(MSG,text=DRAFT,request61=4),ids.append)
        job,=ids
        state=row_state(ctrl.w,job)
        self.assertEqual(state['review'],'pending')
        ctrl.perform(dict(action='approve',id=job,ticket=state['ticket']),lambda _:None)
        self.assertIn('不一致',ctrl.w.job(job)['error'])
        self.assertFalse((docs/PARSED['target']).exists())
        self.api.assert_called_once()
