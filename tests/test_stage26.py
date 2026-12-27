"""Offline tests for the guided dialog, version checks and revised authorization."""
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path
import json
import test_stage24 as src
from dialogue26 import Dialogue,ordinal
from requirements26 import guided
from pipeline import compute

def fake(system,request,limit,structured):
    if '本轮用户原话' in request:return {}
    return src.fake(system,request,limit,structured)

class DialogTest(src.Base):
    def setUp(self):
        super().setUp()
        self.m=self.session()
        patcher=patch('mission24.workbook',return_value=src.GRID)
        self.book=patcher.start()
        self.addCleanup(patcher.stop)
    def session(self):
        return Dialogue(self.root,self.db,True,set(),clock=lambda:self.time,model=fake)
    def begin(self,text='帮我整理一下今天的数据'):
        self.act('discuss26',goal=text)
    def answer(self,text):
        self.act('reply26',text=text)
    def choose(self,part):
        i,=[i for i,x in enumerate(self.m.data['choices']) if part in x]
        self.act('pick26',index=i)
    def reopen(self):
        self.m=self.session()
        [row]=self.m.view()['waiting']
        self.act('open25',id=row['id'],rev=row['rev'])
    def draft(self):
        self.begin()
        self.choose('明细.xlsx')
        self.answer('按门店汇总金额')
        self.choose('仅生成 Excel')
        self.assertEqual(self.m.data['field'],'ready')
    def preview(self):
        self.draft()
        self.act('build26')
        self.act('authorize',sources=[0],dest='原件')
        self.assertEqual(self.m.state,'preview')
    def test_autoroute(self):
        self.act('start',goal='请帮我处理一下今天的数据')
        self.assertEqual(self.m.state,'clarify')
        self.assertEqual(self.m.data['field'],'source')
        self.assertFalse(guided(src.SIMPLE))
        self.assertFalse(guided(src.GOAL))
    def test_explicit_legacy(self):
        self.act('start',goal=src.BASE+'，生成报告')
        self.assertEqual(self.m.state,'review')
        self.assertEqual(self.m.p['out'],'word')
    def test_no_material_read(self):
        with patch('mission24.read_bytes',side_effect=AssertionError):
            self.draft()
            self.act('build26')
        self.book.assert_not_called()
        self.assertFalse(self.m.inputs)
    def test_empty_workspace(self):
        self.file.rename(self.root/'other.log')
        self.begin()
        self.assertFalse(self.m.data['choices'])
        self.file.write_bytes(b'fixture')
        self.act('reload26')
        self.assertEqual(self.m.data['choices'],['明细.xlsx'])
    def test_unknown_kind(self):
        self.begin('帮我整理一下')
        self.assertEqual(self.m.data['field'],'kind')
        self.choose('明细分组')
        self.assertEqual(self.m.data['field'],'source')
    def test_unspecified_source(self):
        self.begin('按门店汇总金额，只回答')
        self.assertEqual(self.m.data['field'],'source')
        self.deny('build26')
        self.deny('authorize',sources=[0],dest='')
    def test_ordinal(self):
        self.assertEqual([ordinal(s) for s in ('1','选第二个','第三份','4','第十项')],[0,1,2,3,9])
        self.begin();self.answer('第一个')
        self.assertEqual(self.m.data['field'],'columns')
        self.deny('reply26',text='第九个')
    def test_ordinal_no_bool(self):
        self.begin()
        for i in [None,True,-1,1,0.0,'0']:self.deny('pick26',index=i)
        self.assertEqual(self.m.state,'clarify')
    def test_no_guess_missing(self):
        self.begin('请读取“别处.xlsx”，按门店汇总金额，只回答')
        self.assertEqual(self.m.data['field'],'source')
        self.assertEqual(self.m.brief['facts']['source'],'别处.xlsx')
        self.deny('build26')
        self.answer('换成明细.xlsx')
        self.assertEqual(self.m.data['field'],'ready')
    def test_same_filename(self):
        (self.root/'备用').mkdir()
        (self.root/'备用'/'明细.xlsx').write_bytes(b'copy')
        self.begin(src.BASE+'，只回答')
        self.assertEqual(self.m.data['field'],'source')
        self.choose('备用/明细.xlsx');self.act('build26')
        self.assertEqual(self.m.p['slots'][0]['options'],['备用/明细.xlsx'])
    def test_no_hidden_delivery(self):
        self.begin()
        self.m.model=lambda *a:dict(source='明细.xlsx',group='店铺',measure='金额',folder='秘密',out='pack')
        self.deny('reply26',text='你自己决定')
        self.assertFalse(self.m.brief['facts']['source'])
        self.assertFalse(self.m.brief['facts']['out'])
    def test_paraphrase(self):
        self.begin();self.choose('明细.xlsx')
        self.m.model=lambda *a:dict(group='门店',measure='金额')
        self.answer('各门店的金额加起来')
        self.assertEqual(self.m.data['field'],'output')
    def test_suggested_values_require_evidence(self):
        self.begin();self.choose('明细.xlsx')
        self.m.model=lambda *a:dict(group='门店',measure='金额')
        self.deny('reply26',text='这些数加起来')
        self.assertFalse(self.m.brief['facts']['group'])
    def test_multiple_sources(self):
        (self.root/'二.xlsx').write_bytes(b'test')
        self.begin()
        self.deny('reply26',text='用“明细.xlsx”和“二.xlsx”')
    def test_scope(self):
        self.begin()
        before=deepcopy(self.m.brief)
        for text in ('../外面.xlsx','输入密码','覆盖之前的结果','提交报告','把报告发给对方','写回原文件','运行脚本','排个序再按金额排序','取平均值','筛选今天的记录','打开 https://example.org'):
            self.deny('reply26',text=text)
            self.assertEqual(self.m.brief,before)
    def test_duplicate_fields(self):
        self.begin();self.choose('明细.xlsx')
        self.deny('reply26',text='按门店汇总门店')
    def test_deferred_columns(self):
        self.begin();self.choose('明细.xlsx');self.choose('授权后选列');self.choose('只回答')
        self.act('build26')
        self.assertFalse(self.m.data.get('names'))
        self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'columns')
        self.act('select',group=0,measure=1)
        self.assertEqual(self.m.data['table']['total'],'1600')
    def test_header_mismatch(self):
        self.begin('读取“明细.xlsx”，按地区汇总预算，只回答')
        self.act('build26');self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'columns')
    def test_undo(self):
        self.draft();self.act('undo26')
        self.assertEqual(self.m.data['field'],'output')
        self.assertFalse(self.m.brief['facts']['out'])
        self.assertEqual(self.m.brief['facts']['measure'],'金额')
        self.act('undo26');self.act('undo26');self.deny('undo26')
    def test_stale_ticket(self):
        self.begin()
        token=self.m.data['ticket']
        self.choose('明细.xlsx')
        self.assertRaises(ValueError,self.m.act,dict(cmd='reply26',text='只回答',ticket=token))
    def test_corrupt_draft(self):
        self.begin();self.act('park')
        with self.db:self.db.execute("UPDATE missions25 SET body=x'01'")
        self.deny('open25',id=1,rev=1)
        self.assertEqual(self.m.state,'idle')
    def test_restart(self):
        self.begin();self.choose('明细.xlsx')
        before=self.m.data['turns']
        self.reopen()
        self.assertEqual(self.m.data['turns'],before)
        self.assertEqual(self.m.data['field'],'columns')
        self.book.assert_not_called()
    def test_restart_plan(self):
        self.draft();self.act('build26')
        self.reopen()
        self.assertEqual(self.m.state,'restore')
        self.act('continue25')
        self.assertEqual(self.m.state,'review')
        self.assertEqual(self.m.p['group'],'门店')
    def test_restart_work(self):
        self.preview();self.reopen()
        self.act('continue25')
        self.book.assert_called_once()
        self.assertEqual(self.m.state,'preview')
        self.act('amend26',text='只回答')
        self.assertEqual(self.m.state,'clarify')
    def test_encrypted_draft(self):
        self.draft()
        blob=self.db.execute('SELECT body FROM missions25').fetchone()[0]
        self.assertNotIn('门店'.encode(),blob)
        v=json.dumps(self.m.ledger.get(1,self.m.rev)[2])
        self.assertFalse(any(x in v for x in ('ticket','windows','events','choices','options','carry','expires')))
    def test_expired_reply(self):
        self.begin()
        self.time+=300
        self.deny('reply26',text='明细.xlsx')
        self.act('park');self.reopen()
        self.answer('明细.xlsx')
        self.assertEqual(self.m.data['field'],'columns')
    def test_multiple_drafts(self):
        self.begin();self.act('park');self.draft();self.act('park')
        self.assertEqual(len(self.m.view()['waiting']),2)
        self.act('open25',id=1,rev=1)
        self.assertEqual(self.m.data['field'],'source')
        self.act('clear')
        self.assertEqual(len(self.m.view()['waiting']),1)
    def test_saved_rule(self):
        self.m.book.save('门店规则',src.spec())
        self.begin();self.choose('明细.xlsx')
        self.assertEqual(self.m.brief['facts']['group'],'')
        self.choose('门店规则')
        self.assertEqual(self.m.data['field'],'output')
        self.assertFalse(self.m.brief['facts']['out'])
    def test_disabled_rule(self):
        self.m.book.save('门店规则',src.spec());self.m.book.toggle(1,False)
        self.begin();self.choose('明细.xlsx')
        self.assertNotIn('门店规则',''.join(self.m.data['choices']))
    def test_prior_task(self):
        self.preview();self.act('park');self.begin();self.choose('明细.xlsx')
        self.assertIn('任务 #1',''.join(self.m.data['choices']))
    def test_old_ticket_on_revision(self):
        self.preview();token=self.m.data['ticket']
        self.act('amend26',text='改为只回答')
        self.assertFalse(self.m.bound or self.m.receipt or self.m.inputs or self.m.data.get('body'))
        self.assertRaises(ValueError,self.m.act,dict(cmd='write',ticket=token))
        self.assertFalse((self.root/'原件').exists())
    def test_output_only_reuse(self):
        self.preview();self.act('amend26',text='改成只回答')
        self.assertTrue(self.m.data['canReuse'])
        self.act('build26');self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'done')
        self.book.assert_called_once()
    def test_changed_source_content(self):
        self.preview();self.act('amend26',text='改成只回答')
        self.file.write_bytes(b'changed');self.act('build26')
        self.deny('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'failed')
        self.assertFalse(self.m.data.get('body'))
    def test_change_columns(self):
        self.preview();self.act('amend26',text='改为按门店汇总预算，只回答')
        self.assertFalse(self.m.data['canReuse'])
        self.act('build26');self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.data['table']['total'],'1600')
        self.assertEqual(self.book.call_count,2)
    def test_change_material(self):
        self.preview()
        (self.root/'晚班.xlsx').write_bytes(b'two')
        self.act('amend26',text='换成“晚班.xlsx”，只回答')
        self.assertFalse(self.m.data['canReuse'])
        self.act('build26');self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.inputs,{'晚班.xlsx':src.digest(b'two')})
    def test_change_condition(self):
        self.preview()
        self.act('amend26',text='合计超过 100 元才生成 Excel，否则只回答')
        self.act('build26');self.act('authorize',sources=[0],dest='原件')
        self.assertEqual(self.m.state,'done')
        self.assertFalse(self.m.data['met'])
        self.assertFalse((self.root/'原件').exists())
    def test_negative_value(self):
        base=[['店','净额','预算'],['甲','-2','100'],['乙','7','90']]
        self.assertEqual(compute(base,'店','预算')[0]['total'],'190')
        self.assertEqual(compute(base,'店','净额')[0]['total'],'5')
    def test_no_report(self):
        self.begin(src.BASE+'，仅生成 Word 报告')
        self.answer('不要生成报告')
        self.assertEqual(self.m.brief['facts']['out'],'read')
        self.act('build26')
        self.assertFalse(self.m.data['files'])
    def test_remove_one_format(self):
        self.begin(src.BASE+'，生成 Excel 和 Word 并归档')
        self.answer('不需要 Word 报告，只保留 Excel')
        self.assertEqual(self.m.brief['facts']['out'],'sheet')
        self.answer('取消 Excel')
        self.assertEqual(self.m.brief['facts']['out'],'read')
    def test_output_contradiction(self):
        self.draft()
        self.deny('reply26',text='只回答，同时生成 Word')
        self.deny('reply26',text='不要 Excel 但要归档')
    def test_format_alternative(self):
        self.draft()
        self.answer('Excel 或 Word 都可以')
        self.assertEqual(self.m.data['field'],'output')
        self.deny('build26')
    def test_swap_field(self):
        self.preview()
        self.act('amend26',text='把金额改成预算')
        self.assertFalse(self.m.data['canReuse'])
        self.assertEqual(self.m.brief['facts']['measure'],'预算')
    def test_named_shortcut(self):
        self.begin()
        self.answer('用明细那份')
        self.assertEqual(self.m.brief['facts']['source'],'明细.xlsx')
    def test_stale_suggestion(self):
        self.m.book.save('规则',src.spec())
        self.begin();self.choose('明细.xlsx')
        self.m.book.toggle(1,False)
        self.deny('pick26',index=0)
    def test_duplicate_docs(self):
        sub=self.root/'archive';sub.mkdir()
        for d in [self.root,sub]:(d/'会议.txt').write_text('test',encoding='utf8')
        (self.root/'另一份.txt').write_text('test',encoding='utf8')
        self.begin('从“会议.txt”和“另一份.txt”摘录原句，只回答')
        self.assertEqual(self.m.data['field'],'docs')
        self.choose('archive/会议.txt')
        self.act('build26')
        self.assertEqual([x['wanted'] for x in self.m.p['slots']],['archive/会议.txt','另一份.txt'])
    def test_decline_unsafe_execution(self):
        self.preview()
        old=self.m.rev
        self.deny('amend26',text='改成删除原文件')
        self.assertEqual(self.m.rev,old)
        self.assertEqual(self.m.state,'preview')
    def test_stale_draft(self):
        self.begin()
        previous=self.m
        self.reopen()
        self.choose('明细.xlsx')
        self.assertRaises(ValueError,previous.act,dict(cmd='pick26',index=0,ticket=previous.data['ticket']))
    def test_negative_text_not_allowed(self):
        for value in ['-2+3','-2*3','=CMD','@name','+1','-1e3','-文本','+公式']:
            self.assertRaises(ValueError,compute,[['店','净额','预算'],['甲',value,'10']],'店','预算')
        self.assertRaises(ValueError,compute,[['店','预算'],['-2','10']],'店','预算')
