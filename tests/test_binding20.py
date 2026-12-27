"""Synthetic, offline agreements with unquoted Chinese column phrases."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import agreement
import approvals
import binding61
import project56
import qwen
import request61
from center_core import Controller, details
from conversations47 import Archive


FILES='「车队.txt」和「司机.md」'
SOURCE='来源是'+FILES+'。'
ASK='能帮我看看车牌号这一栏有没有出入？'
GATE='只有两份原值完全一致才'
CREATE='新建「提醒.txt」'
BODY='正文只写一次原值'
GOAL=ASK+SOURCE+GATE+CREATE+'，'+BODY+'。'
SPEC=dict(sources=['车队.txt','司机.md'],target='提醒.txt',fields=['车牌号'],separator='|',agreement=True)
MSG=dict(action='ask',mode='smart',request61=20,thread47='',preview=False)


class BareField(TestCase):
    def accepted(self,text,field='车牌号'):
        self.assertEqual(project56.agreement(text),dict(SPEC,fields=[field]),text)
        self.assertEqual(request61.classify(text),'auto',text)

    def blocked(self,text):
        self.assertIsNone(project56.agreement(text),text)
        self.assertTrue(project56.conditional_copy(text),text)
        self.assertEqual(binding61.smart_plan(text,MSG),text)

    def test_explicit_name_keeps_its_suffix(self):
        for field in ('备用字段','净重这一栏','销售的原值','确认日期'):
            for label in (field,'「'+field+'」'):
                self.accepted(SOURCE+'字段名为'+label+'。'+GATE+CREATE+'，'+BODY+'。',field)

    def test_ambiguous_verb_and_column_must_not_select_a_shorter_key(self):
        for name in ('确认日期','核对日期'):
            goal=SOURCE+name+'是否相同？'+GATE+CREATE+'，'+BODY+'。'
            self.blocked(goal)
            self.accepted(goal.replace(name,'「'+name+'」'),name)

    def test_question_and_source_never_become_part_of_the_key(self):
        for selection in (ASK+SOURCE,SOURCE+'核对两份文件的车牌号字段。',
                          '这次只核对车牌号这一项。'+SOURCE,SOURCE+'我只关心车牌号。',
                          '核对车牌号的原值。'+SOURCE,'核对车牌号在'+FILES+'里的值。',
                          '请核对'+FILES+'里面的车牌号。','请核对车队.txt与司机.md里面的车牌号。',
                          '从'+FILES+'这两份文件里，分别提取车牌号这一栏的原值。',
                          '请把'+FILES+'里记录的车牌号比一比。'):
            self.accepted(selection+GATE+CREATE+'，'+BODY+'。')
        for question in ('可以帮忙核对一下车牌号吗？'+SOURCE,
                         '麻烦查一下这两份材料里的「车牌号」有没有出入。'+SOURCE,
                         '请帮忙查一下这两份文件里的「车牌号」有无差异？'+SOURCE,
                         SOURCE+'车牌号在两份文件里是否完全相同？',
                         SOURCE+'车牌号有无差别？',SOURCE+'看看车牌号有没有出入。',
                         '能帮我看看'+FILES+'里的车牌号一样吗？',
                         '请核对'+FILES+'这两份文件里的车牌号是否一致？'):
            text=question+GATE+CREATE+'，'+BODY+'。'
            self.accepted(text)
            ungated=text.replace(GATE,'')
            self.blocked(ungated)
            self.assertEqual(agreement.correction(ungated)[1],'equality',ungated)
            self.assertEqual(agreement.correction(text.replace('，'+BODY,''))[1],'body',text)

    def test_repeated_label_must_be_exact(self):
        for rule in ('两份的车牌号都必须','车牌号的原值','两份车牌号的值','车牌号在两份文件里'):
            text=GOAL.replace('两份原值',rule)
            self.accepted(text)
            self.blocked(GOAL.replace('两份原值',rule.replace('车牌号','旧车牌号')))
        for field in ('摘要','首都','安全','偏好','净值','组别','选项','「车牌号这一栏」'):
            self.accepted(GOAL.replace('车牌号这一栏',field),field.strip('「」'))
        for field in ('能耗','请款号'):
            self.accepted(GOAL.replace(ASK,field+'是否相同？'),field)
        self.blocked(GOAL.replace(ASK,'核对摘。').replace('两份原值','两份的摘要'))

    def test_restrictions_and_unbound_references(self):
        for field in ('该字段','这两项','这一栏','原值','车牌号和车型','车牌号去空格',
                      '车牌号后两位','车牌号但先问我','车牌号要经批准','车牌号有没有问题',
                      '车牌号加日期','车牌号要等复核','车牌号跟日期','车牌号取整'):
            self.blocked(GOAL.replace('车牌号这一栏',field))
        for old,new in (('两份','三份'),('完全一致','差不多一致'),(BODY,'只写一次旧车牌号的原值'),
                        (GATE,'如有出入就停止。'),(GATE,'只要一份相同就'),(GATE,'先问我。'+GATE),
                        ('司机.md','车队.TXT'),('提醒.txt','司机.MD'),('新建','覆盖'),
                        (SOURCE,SOURCE+'不要读取「司机.md」。'),(SOURCE,SOURCE+'另建「备份.txt」。')):
            self.blocked(GOAL.replace(old,new))


class SmartApproval(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root=base/'Workspace'
        self.root.mkdir()
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        model=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('offline')))
        self.addCleanup(model.assert_not_called)
        self.c=Controller(self.root,base/'State',test=True)
        self.addCleanup(self.c.close)
        self.archive=Archive(self.root,base/'State')
        self.addCleanup(self.archive.close)
        for name in SPEC['sources']:
            (self.root/name).write_bytes('车牌号这一栏：123\n车牌号：00A-1\n旧车牌号：987\n'.encode())
        (self.root/'旁注.txt').write_bytes('车牌号：888\n'.encode())

    def files(self):
        return {p.name:p.read_bytes() for p in self.root.iterdir()}

    def submit(self,action,goal=GOAL,field='车牌号'):
        self.originals=self.files()
        ids=[]
        self.archive.ask(self.c,dict(MSG,text=goal),ids.append,None,lambda _:None)
        job,=ids
        w=self.c.w
        pending=details(w,job)
        self.assertEqual(pending['review'],'pending')
        self.assertEqual(pending['agreement18'],dict(count=2,field=field,verified=False,defaultBody=False))
        self.assertEqual(pending['ticket'],approvals.ticket(w.job(job)))
        self.assertCountEqual(w.job(job)['sources'],SPEC['sources'])
        self.assertFalse(w.milestones(job))
        self.assertEqual(self.files(),self.originals)
        self.c.perform(dict(action=action,id=job,ticket=pending['ticket']),lambda _:None)
        if action=='reject':self.assertFalse(w.milestones(job))
        return details(w,job)

    def test_approved_bytes_and_evidence(self):
        result=self.submit('approve')
        self.assertTrue(result['agreement18']['verified'])
        self.assertEqual(self.files(),{**self.originals,SPEC['target']:b'00A-1'})
        self.assertCountEqual([s['path'] for s in result['sources']],SPEC['sources'])
        for source in result['sources']:
            self.assertEqual(source['project56']['fields'],[dict(name='车牌号',line=2)])

    def test_rejection(self):
        self.submit('reject')
        self.assertEqual(self.files(),self.originals)

    def test_declared_field_not_a_matching_shorter_key(self):
        for n,name in enumerate(SPEC['sources']):
            (self.root/name).write_text(f'备用：A\n备用字段：{n}\n',encoding='utf8')
        goal=SOURCE+'字段名为备用字段。'+GATE+CREATE+'，'+BODY+'。'
        result=self.submit('approve',goal,'备用字段')
        self.assertIn('不一致',result['error'])
        self.assertFalse(result['agreement18']['verified'])
        self.assertEqual(self.files(),self.originals)

    def test_disagreement_despite_matching_decoys(self):
        other=self.root/'司机.md'
        other.write_bytes(other.read_bytes().replace(b'00A-1',b'0A-1'))
        result=self.submit('approve')
        self.assertIn('不一致',result['error'])
        self.assertFalse(result['agreement18']['verified'])
        self.assertEqual(self.files(),self.originals)
