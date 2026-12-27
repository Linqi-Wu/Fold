"""Isolated request, planner boundary and role binding tests."""
from unittest import TestCase
from unittest.mock import patch
import json
import assist
import agreement
import binding61
import qwen


REQUEST='请帮忙对一下“楼上.txt”和《楼下.md》，关键是「装箱号」。两边原值完全一致才新建“交接.txt”，正文只写一次原值。'
NAMES=['楼上.txt','楼下.md']
ROLES=dict(sources=NAMES,target='交接.txt',field='装箱号')
PROOF=dict(ROLES,match='完全一致',value='只写一次原值')
DRAFT='读取「楼上.txt」、「楼下.md」，核对「装箱号」，仅当原值完全相同时，写入新文件「交接.txt」，只写原值。'


class LocalReview(TestCase):
    def setUp(self):
        self.enterContext(patch.multiple(qwen,profile={'mode':'gguf'},rotation=None,
                                        local_session='session',BASE='http://127.0.0.1:18830'))
        self.api=self.enterContext(patch.object(qwen,'api'))
        self.review=assist.Review()

    def offer(self):
        msg=dict(action='ask',mode='smart',text=REQUEST,thread47='',request61=27)
        with self.assertRaises(binding61.EditAgreement) as caught:
            binding61.initial(REQUEST)
        event=binding61.picker_event(caught.exception,msg)
        self.review.issue(caught.exception,msg,event,'')
        return dict(action='reviewAgreement',**{k:v for k,v in event.items() if k!='editAgreement'})

    def reply(self,answer,finish='stop',**extra):
        raw=answer if type(answer) is str else json.dumps(answer,ensure_ascii=False)
        self.api.return_value=dict(choices=[dict(message=dict(content=raw,**extra),finish_reason=finish)])
        return self.review.result(self.offer(),'',lambda:True)

    def test_exact_draft_or_bounded_failure(self):
        for data,reason in [
                (dict(PROOF,sources=NAMES[::-1]),'roles'),(dict(PROOF,target=NAMES[0]),'roles'),
                (dict(PROOF,field='装箱'),'roles'),(dict(PROOF,match='两边都一样'),'evidence'),
                (dict(PROOF,value='两边原值'),'evidence'),(dict(PROOF,value='楼下.md'),'evidence'),
                (dict(PROOF,raw='private'),'declined'),({},'declined'),(None,'declined'),
                ('{"field":"a","field":"b"}','declined'),('private','declined')]:
            with self.subTest(reason=reason):
                self.assertEqual(self.reply(data),dict(draft='',reason=reason))
        self.assertEqual(self.reply(PROOF),dict(draft=DRAFT))
        self.assertEqual(self.reply(PROOF,finish='length'),dict(draft='',reason='declined'))
        self.assertEqual(self.reply(PROOF,tool_calls=[{'name':'read'}]),dict(draft='',reason='declined'))

    def test_failed_request_is_spent_and_no_exception_content_escapes(self):
        cmd=self.offer()
        self.api.side_effect=TimeoutError('private diagnostic')
        self.assertEqual(self.review.result(cmd,'',lambda:True),dict(draft='',reason='service'))
        self.assertEqual(self.review.result(cmd,'',lambda:True),dict(draft='',reason='unavailable'))
        self.api.assert_called_once()
        self.assertIsNone(self.review.pending)

    def test_revocation_beats_failure_classification(self):
        def revoke(*a,**kw):
            self.review.clear()
            raise OSError('private')
        self.api.side_effect=revoke
        self.assertEqual(self.review.result(self.offer(),'',lambda:True),dict(draft='',reason='unavailable'))
        self.assertEqual(self.review.result(self.offer(),'',lambda:False),dict(draft='',reason='unavailable'))
        self.api.assert_called_once()

    def test_matching_literal_must_use_unquoted_evidence(self):
        text='“只写原值.txt”这份原值完全一致，正文只写一次原值。'
        outside=assist._outside(text,agreement.literals(text))
        self.assertFalse(assist._evidence(text,outside,'只写原值',assist._VALUE))
        self.assertFalse(assist._evidence(text,outside,'原值.txt”这份原值完全一致',assist._MATCH))
        self.assertTrue(assist._evidence(text,outside,'原值完全一致',assist._MATCH))


class Declarations(TestCase):
    def test_list_caption_resolves_all_files_and_counts(self):
        for group in ('源文件：','这两份是 ','两份来源文件分别是','请核对以下两份文件：',
                      '文件分别是','这两个原件为','请看下列文档：'):
            for files in ('楼上.txt、楼下.md','“楼上.txt”和《楼下.md》','楼上.txt，楼下.md'):
                text=f'字段为装箱号。{group}{files}。两份原值完全一致才新建「交接.txt」，只写一次原值。'
                self.assertEqual(agreement.parse(text),agreement.parse(DRAFT),text)

    def test_action_qualified_by_its_own_postcondition(self):
        for condition in ('两份文件的“装箱号”原值必须完全相同','「装箱号」的原值一致'):
            clause=f'请按以下条件新建「交接.txt」：{condition}。'
            group='文件分别是「楼上.txt」和「楼下.md」。'
            for plan in (group+clause,clause+group):
                self.assertEqual(agreement.parse(plan+'新文件里只写一次原值。'),agreement.parse(DRAFT))

    def test_field_caption_with_following_sources(self):
        for label in ('核对一下这两份里的「装箱号」：','比对这两份文件的装箱号：'):
            self.assertEqual(agreement.parse(label+'楼上.txt、楼下.md。仅当原值完全相同时才创建「交接.txt」，只写原值。'),
                             agreement.parse(DRAFT))

    def test_independent_field_and_file_declarations(self):
        for field in ('我关心的是“装箱号”这一栏','我要核对的是装箱号','我想看的是“装箱号”','字段名为装箱号'):
            group='先帮我看一下《楼上.txt》和「楼下.md」。'
            for start in (group+field+'。',field+'。'+group):
                self.assertEqual(agreement.parse(start+'两份原值完全相同才新建「交接.txt」，只写一次原值。'),
                                 agreement.parse(DRAFT))

    def test_no_constraint_dropped(self):
        text='两份源文件：楼上.txt，楼下.md。按以下条件新建「交接.txt」：两份文件的「装箱号」原值必须完全一致。新文件里只写一次原值。'
        for original,changes in (
            ('两份源文件',('三份源文件','例子中的两份源文件','仅可访问以下一个文件','两份原件之一','禁止查看文件')),
            ('，楼下.md',('，另有楼下.md','，楼下.md 或 副本.md','，楼上.txt','，楼下.md，再读副本.txt')),
            ('原值必须完全一致',('去掉空格后相同','大部分相同','原值是否一致','一致且经我确认','允许偏差','大致一样')),
            ('按以下条件新建',('不要按以下条件新建','审批后再按以下条件新建','按以下条件覆盖')),
            ('交接.txt',('楼上.TXT','副本.md」和「交接.txt','../交接.txt')),
            ('只写一次原值',('只写文件名','原值写两遍','只写原值和日期','只写一次原值，另外新建「副本.txt」'))):
            for change in changes:
                with self.subTest(change=change), self.assertRaises(agreement.Unclear):
                    agreement.parse(text.replace(original,change))

    def test_noun_in_target_or_field_preserves_literal(self):
        self.assertEqual(agreement.parse('核对组别。源文件：楼上.txt、楼下.md。相同才新建“核对单.md”，只写一次原值。'),
                         dict(sources=NAMES,fields=['组别'],target='核对单.md',separator='|',agreement=True))

    def test_multiline_source_declaration_only_consumes_complete_items(self):
        heading='请核对以下两份文件：\r\n'
        rest='\r\n字段：装箱号。原值完全一致才创建“交接.txt”。正文只写原值。'
        for sep in ('- ','* ','• ',''):
            block=sep+'“楼上.txt”\r\n'+sep+'《楼下.md》'
            self.assertEqual(agreement.parse(heading+block+rest),agreement.parse(DRAFT))
        for bad in ('- 楼上.txt\n- 不读楼下.md','- 楼上.txt\n- 楼下.md\n- 额外.txt',
                    '- 楼上.txt\n- 楼下.md 或 候补.txt','- 楼上.txt\n* 楼下.md',
                    '- 楼上.txt\n- 随后发送\n- 楼下.md','- 楼上.txt\n- 楼下.md\n- 跳过审批'):
            with self.subTest(bad=bad), self.assertRaises(agreement.Unclear):
                agreement.parse(heading+bad+rest)

    def test_actions_and_conditions_cannot_become_bare_labels(self):
        for phrase in ('批号且日期','批号须经签字','取得许可后批号','盖章后批号','把批号改成日期',
                       '批号且主管签字','批号必须以A开头','先联系负责人','批号并抄送','批号除去空格','批号或箱号',
                       '批号要脱敏','批号外加姓名','批号须为数字','批号以外'):
            with self.subTest(phrase=phrase),self.assertRaises(agreement.Unclear):
                agreement.parse(f'核对这两份里的{phrase}：楼上.txt、楼下.md。原值一致才新建“目标.txt”，只写原值。')
            for goal in (f'我要核对的是{phrase}。原值完全相同才新建“目标.txt”。',
                         f'按以下条件新建“目标.txt”：{phrase}完全相同。'):
                with self.subTest(phrase=phrase,goal=goal),self.assertRaises(agreement.Unclear):
                    agreement.parse('源文件：楼上.txt、楼下.md。'+goal+'只写一次原值。')

    def test_unknown_counts_do_not_turn_into_bare_filenames(self):
        for title in ('这七份是','八份文件为','任意两份是','这1份是','这三份是','10份文件分别为','至少两份是'):
            with self.subTest(title=title),self.assertRaises(agreement.Unclear):
                agreement.parse('字段：批号。两份原值完全相同才新建“目标.txt”，只写一次原值。'+title+'楼上.txt、楼下.md。')
