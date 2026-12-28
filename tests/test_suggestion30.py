"""One explicit, local first-turn review. No model, file or desktop input."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import agreement
import assist
import binding61
import qwen


def example(n=2, field='装帧号'):
    files=['图版.txt','封套.md','插画.txt','正文.md','印单.txt','目录.md'][:n]
    quoted='、'.join('「'+x+'」' for x in files)
    rule='两三四五六'[n-2]+'份原值完全一致才新建'
    copy='正文只写一次原值'
    text=f'我想比一下{quoted}，关键是“{field}”这一栏。{rule}《书卡.txt》，{copy}。'
    return text,dict(sources=files,field=field,target='书卡.txt',match=rule,value=copy)


class LocalSuggestionTests(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile=dict(mode='builtin'),local_session='test-one',
                                        BASE='http://127.0.0.1:19120',rotation=None))
        self.api=self.enterContext(patch.object(qwen,'api'))
        self.review=assist.Review()
        self.text,self.proof=example()

    def offer(self,text=None,**extra):
        text=text or self.text
        msg=dict(action='ask',mode='smart',text=text,thread47='',request61=12,origin47=0,
                 temporary47=False,git47=None,preview=False)
        msg.update(extra)
        try:
            binding61.initial(text,clarify=True)
        except (binding61.NeedSources,binding61.EditAgreement) as e:
            event=binding61.picker_event(e,msg)
            self.review.issue(e,msg,event,msg['thread47'])
            return event
        return {}

    def get(self,event,answer):
        self.api.return_value=dict(choices=[dict(finish_reason='stop',
            message=dict(content=json.dumps(answer,ensure_ascii=False)))])
        command=dict(action='reviewAgreement',request61=event['request61'],
                     thread47=event['thread47'],reviewToken=event['reviewToken'])
        result=self.review.result(command,command['thread47'],lambda:True)
        self.assertEqual(self.review.result(command,command['thread47'],lambda:True),
                         dict(draft='',reason='unavailable'))
        return result

    def test_new_chat_uses_full_evidence_in_order(self):
        for n in range(2,7):
            text,proof=example(n)
            with self.subTest(n=n):
                event=self.offer(text)
                self.assertEqual(set(event),{'editAgreement','request61','thread47','reviewToken','suggestNow'})
                self.assertIs(event['suggestNow'],True)
                result=self.get(event,proof)
                self.assertEqual(set(result),{'draft'})
                spec=agreement.parse(result['draft'])
                self.assertEqual(spec['sources'],proof['sources'])
                self.assertEqual(spec['target'],proof['target'])
                self.assertEqual(spec['fields'],[proof['field']])
                self.assertTrue(spec['agreement'])
                args=self.api.call_args.args[1]
                self.assertEqual(args['messages'][1:], [dict(role='user',content=text)])
                self.assertNotIn('tools',args)
        self.assertEqual(self.api.call_count,5)

    def test_issue_and_review_do_not_open_files(self):
        for method in ('open','iterdir','stat'):
            self.enterContext(patch.object(Path,method,side_effect=AssertionError(method)))
        event=self.offer()
        self.assertTrue(event.get('suggestNow'))
        self.assertFalse(self.api.called)
        self.assertTrue(self.get(event,self.proof)['draft'])

    def test_automatic_proof_requires_the_exact_two_clauses(self):
        for patch_in in [dict(match='完全一致'),dict(value='只写一次原值'),dict(value=self.proof['match']),
                         dict(match='原值完全一致'),dict(value='正文只写一次原值。'),
                         dict(sources=self.proof['sources'][::-1]),dict(target='别处.txt'),
                         dict(field='版号'),dict(more='自动执行')]:
            with self.subTest(change=patch_in):
                event=self.offer()
                self.assertTrue(event.get('suggestNow'))
                self.assertFalse(self.get(event,dict(self.proof,**patch_in))['draft'])

    def test_supported_order_and_separators_do_not_change_the_bindings(self):
        for text in (self.text.replace('我想比一下','请你看看').replace('、','和'),
                     self.text.replace('「图版.txt」、「封套.md」','《图版.txt》与“封套.md”'),
                     self.text.replace('。','\r\n').rstrip()):
            with self.subTest(goal=text):
                event=self.offer(text)
                self.assertTrue(event.get('suggestNow'))
                self.assertTrue(self.get(event,self.proof)['draft'])

    def test_existing_chats_keep_their_manual_review(self):
        event=self.offer(thread47='f'*32)
        self.assertNotIn('suggestNow',event)
        self.assertIn('reviewToken',event)
        self.assertFalse(self.api.called)
        self.assertTrue(self.get(event,dict(self.proof,match='完全一致',value='只写一次原值'))['draft'])

    def test_never_infer_a_fresh_local_request(self):
        for change in (dict(thread47='f'*32),dict(mode='chat'),dict(preview=True),dict(preview=None),
                       dict(preview=0),dict(temporary47=True),dict(once48='secret'),dict(origin47=3),
                       dict(attachments=[]),dict(reuse59='row'),dict(git47={}),dict(queued97=1),
                       dict(after97=1),dict(request61=True)):
            with self.subTest(options=change):self.assertNotIn('suggestNow',self.offer(**change))
        for setting in (dict(local_session=''),dict(rotation='next'),dict(profile={'mode':'remote'}),
                        dict(BASE='https://localhost:1234')):
            with patch.multiple(qwen,**setting):self.assertNotIn('suggestNow',self.offer())
        self.assertFalse(self.api.called)

    def test_do_not_elide_a_second_request_or_dependency(self):
        for prefix in ('等我确认，','不要读取，','例如，','假如，','再建个文件。','另建一个文件。','先读，',
                       '帮我看看文件，','只读取「图版.txt」，','只作为范例。','先建一个，','把原值写两次。'):
            with self.subTest(prefix=prefix):
                self.assertNotIn('suggestNow',self.offer(prefix+self.text))
                self.assertNotIn('suggestNow',self.offer(self.text+prefix))
        for term in ('模型','上次','授权','秘密','不要','先问'):
            with self.subTest(term=term):
                self.assertNotIn('suggestNow',self.offer(example(field=term)[0]))
        self.assertFalse(self.api.called)

    def test_the_creation_rule_and_body_are_both_indispensable(self):
        for old,new in (('两份','三份'),('两份','任意一份'),('完全一致才','是否一致？'),
                        ('完全一致才','大致相同时再'),('才新建','。新建'),('才新建','才写入'),
                        ('正文只写一次原值',''),('一次','两次'),('两份原值完全一致才',''),
                        ('原值完全一致','原值完全一致才新建，原值完全一致')):
            with self.subTest(modifier=new):self.assertNotIn('suggestNow',self.offer(self.text.replace(old,new)))
        self.assertFalse(self.api.called)

    def test_a_second_creation_must_not_get_a_manual_draft_either(self):
        for action in ('先创建一个新文件。','再建个文件。','先新建一个文件，','再另建一份。','还要生成一个文件。','我也需要一个新文件。'):
            for goal in (action+self.text,self.text+action):
                with self.subTest(goal=goal):
                    self.assertIsNone(assist.candidate(goal))
                    self.assertNotIn('reviewToken',self.offer(goal))
        self.assertFalse(self.api.called)

    def test_file_and_field_names_do_not_dispatch_desktop_shortcuts(self):
        from orchestration import routes_here
        from watch45 import intent
        for field,filename in [('观察窗口','北站.md'),('设备汇总','北站.md'),('票号','归档凭单.md'),
                               ('票号','观察记录.md'),('watch window','北站.md')]:
            goal=f'请帮我比一下「{filename}」和「南站.txt」，关键是「{field}」这一栏。两份原值完全一致才新建「票据.md」，正文只写一次原值。'
            for text in (goal,'先创建一个新文件。'+goal,
                         f'读取「{filename}」、「南站.txt」，核对「{field}」，仅当原值完全相同时，写入新文件「票据.md」，只写原值。'):
                with self.subTest(text=text):
                    query=binding61.shortcut_text(text)
                    self.assertEqual(len(query),len(text))
                    self.assertNotIn(field,query)
                    self.assertFalse(intent(query))
                    self.assertFalse(routes_here(dict(action='ask',mode='smart',text=query)))
            self.assertTrue(intent(binding61.shortcut_text('帮我观察窗口。'+goal)))
            self.assertTrue(routes_here(dict(action='ask',text=binding61.shortcut_text('做完再归档。'+goal))))
        for msg in ('帮我观察窗口','归档项目',self.text.replace('完全一致','通过'),self.text.replace('」','”',1)):
            self.assertEqual(binding61.shortcut_text(msg),msg)

    def test_every_original_is_an_all_files_condition(self):
        text=self.text.replace('两份','每份')
        proof=dict(self.proof,match=self.proof['match'].replace('两份','每份'))
        event=self.offer(text)
        self.assertTrue(event.get('suggestNow'))
        self.assertEqual(self.get(event,proof)['draft'],assist.candidate(text)[1])

    def test_expired_or_stopped_offer_cannot_be_used(self):
        for cancel in ('clear','different-session','halted','wrong-request','expired'):
            event=self.offer()
            self.assertTrue(event.get('suggestNow'))
            command=dict(action='reviewAgreement',thread47='',request61=12,reviewToken=event['reviewToken'])
            if cancel=='clear':self.review.clear()
            if cancel=='wrong-request':command['request61']+=1
            with patch.object(qwen,'local_session','other' if cancel=='different-session' else 'test-one'), \
                 patch('assist.time.monotonic',return_value=10**20 if cancel=='expired' else 0):
                self.assertFalse(self.review.result(command,'',lambda:cancel!='halted')['draft'])
        self.assertFalse(self.api.called)
