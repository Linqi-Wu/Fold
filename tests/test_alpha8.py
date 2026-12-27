"""Only a complete, explicit request can proceed beyond a correction."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import agreement
import binding61
import project56
import qwen
from center_core import Controller, row_state


RECORDS = ['清单.md', '票根.txt']
OUTPUT = '复核.txt'
ROLES = dict(sources=RECORDS, fields=['座号'], target=OUTPUT, separator='|', agreement=True)
PARTIAL = {
    'field': ('读取清单.md与票根.txt，若原值完全相同才新建复核.txt，只写原值。', '核对「座号」。'),
    'target': ('核对清单.md与票根.txt的座号，全部相同才新建，只写原值。', '输出文件名：「复核.txt」。'),
    'body': ('核对清单.md与票根.txt的座号，全部相同才新建复核.txt。', '正文只写原值。'),
    'equality': ('核对清单.md与票根.txt的座号，新建复核.txt，只写原值。', '只有所有原件的原值完全一致时才新建。'),
}


class Slots(TestCase):
    def test_unique_gap_is_not_a_plan(self):
        for gap,(text,addition) in PARTIAL.items():
            with self.subTest(role=gap):
                self.assertTrue(project56.conditional_copy(text))
                self.assertIsNone(project56.agreement(text))
                hint,role=agreement.correction(text)
                self.assertEqual(role,gap)
                self.assertIn(' / ',hint)
                self.assertNotIn('清单',hint)
                self.assertNotIn('座号',hint)
                self.assertEqual(agreement.parse(text+addition),ROLES)
                self.assertIsNone(agreement.correction(text+addition)[1])

    def test_no_single_click_completion_for_uncertain_scope(self):
        base=PARTIAL['body'][0]
        for text in (base.replace('座号','座号和姓名'),base.replace('座号','座号中的数字'),
                     base.replace('完全','大约').replace('全部','部分'),
                     base.replace('票根.txt','清单.MD'),base.replace(OUTPUT,'清单.md'),
                     base.replace('全部','三份'),base.replace('核对','不要核对'),
                     base+'另存为副本.md。',base+'需要我批准才能读取。',
                     '读取清单.md与票根.txt，一致才新建复核.txt。'):
            with self.subTest(text=text):
                self.assertIsNone(project56.agreement(text))
                self.assertIsNone(agreement.correction(text)[1])

    def test_literal_names_are_never_shortened(self):
        for field in ('检查人','摘要','确认日期','核实情况'):
            goal=f'核对清单.md与票根.txt的{field}，完全相同才新建复核.txt，只写原值。'
            self.assertEqual(agreement.parse(goal),dict(ROLES,fields=[field]))
        for name in ('在途.txt','从业名单.txt'):
            goal=f'{name}和清单.md的座号，完全一致才新建复核.txt，只写原值。'
            self.assertIsNone(project56.agreement(goal))
            self.assertEqual(agreement.parse(goal.replace(name,'「'+name+'」'))['sources'],[name,RECORDS[0]])

    def test_question_or_transform_is_not_an_equality_rule(self):
        for clause in ('核对是否完全一致','核对是否合格，若完全相同','核对座号是否相同',
                       '核对座号抹去空格后的结果，若完全相同','偏差小于三时','大致相近便'):
            text='读取清单.md与票根.txt，'+clause+'，新建复核.txt，只写原值。'
            self.assertIsNone(project56.agreement(text))
            self.assertTrue(project56.conditional_copy(text))

    def test_bare_filename_prefix_is_not_an_instruction(self):
        for name in ('请款.txt','确认单.md','参考资料.txt','例如资料.txt'):
            request=name+'和清单.md的座号，若完全相同才新建复查.md，只写原值。'
            self.assertIsNone(project56.agreement(request))
        for field in ('当量','工作需要'):
            request=f'读取清单.md和票根.txt，{field}完全一致才新建复查.txt，只写原值。'
            self.assertIsNone(project56.agreement(request))
        for name in ('叫号.txt','叫车.md'):
            request=f'核对清单.md和票根.txt的座号，若完全一致才新建{name}，只写原值。'
            self.assertEqual(agreement.parse(request)['target'],name)

    def test_staged_write_needs_positive_authority_after_the_check(self):
        base='先别建文件，比较清单.md与票根.txt中的座号。确认两份的值一致后，再新建复核.txt，只写原值。'
        self.assertEqual(agreement.parse(base),ROLES)
        for text in (base.replace('先别','禁止'),base.replace('再新建','新建'),
                     base.replace('确认','无需确认'),base.replace('一致后','不一致后'),base+'不要执行。'):
            self.assertIsNone(project56.agreement(text))

    def test_require_a_delimiter_for_ambiguous_initial_words(self):
        for name in ('参考文献.txt','确认记录.txt','确认名单.md','参考预算.md'):
            goal=f'{name}和票根.txt的座号，若完全相同才新建复核.txt，只写原值。'
            self.assertIsNone(project56.agreement(goal))
            self.assertIsNone(agreement.correction(goal)[1])
            self.assertEqual(agreement.parse(goal.replace(name,'「'+name+'」'))['sources'],[name,'票根.txt'])
        for name in ('当选人','当班组长','当事公司','当铺名称'):
            goal=f'读取清单.md与票根.txt，{name}完全一致才新建复核.txt，只写原值。'
            self.assertIsNone(project56.agreement(goal))
            self.assertEqual(agreement.parse(goal.replace(name,'「'+name+'」'))['fields'],[name])

    def test_word_order_and_quoted_lists(self):
        for text in (
            '我需要一份叫「复核.txt」的新文件。只留座号的原值。前提是「清单.md」「票根.txt」的座号逐字相同。',
            '核对字段“座号”。来源：清单.md、票根.txt。全部一样才新建复核.txt，正文只写原值。',
            '清单.md跟票根.txt都记录了座号。两份完全一样时才把这个值原样写入复核.txt。',
            '查看清单.md和票根.txt，核对座号。一样才新建复核.txt，否则不写。只抄一次该字段的值。',
        ):
            with self.subTest(text=text):
                self.assertEqual(agreement.parse(text),ROLES)


class Review(TestCase):
    def test_placeholder_is_never_a_role(self):
        for placeholder in ('〔填写字段名〕','〔填写新文件名〕'):
            for dispatch in (False,True):
                with self.assertRaises(binding61.EditAgreement):
                    binding61.initial(PARTIAL['field'][0]+placeholder,dispatch=dispatch)

    def test_validate_corrected_message_from_scratch(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        folder=base/'docs'
        folder.mkdir()
        for name in RECORDS:
            (folder/name).write_text('座号：09',encoding='utf8')
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        api=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('offline')))
        ctrl=Controller(folder,base/'state',test=True)
        self.addCleanup(ctrl.close)
        for n,(gap,(text,extra)) in enumerate(PARTIAL.items(),1):
            ids=[]
            msg=dict(action='ask',mode='smart',text=text,preview=True,request61=n,thread47='')
            with patch.object(Path,'iterdir',side_effect=AssertionError('discovery before clarification')):
                with self.assertRaises(binding61.EditAgreement) as err:
                    ctrl.perform(msg,ids.append)
            self.assertEqual(binding61.picker_event(err.exception,msg),
                             dict(editAgreement=True,request61=n,thread47='',agreementGap=gap))
            self.assertEqual(ids,[])
        self.assertEqual(ctrl.w.db.execute('select count(*) from workflows').fetchone()[0],0)
        # A source changes while the user is drafting. No old value is carried over.
        (folder/RECORDS[1]).write_text('座号：9',encoding='utf8')
        ctrl.perform(dict(msg,text=text+extra,request61=33),ids.append)
        key,=ids
        state=row_state(ctrl.w,key)
        self.assertEqual(state['review'],'pending')
        self.assertFalse((folder/OUTPUT).exists())
        ctrl.perform(dict(action='approve',id=key,ticket=state['ticket']),lambda _:None)
        self.assertIn('不一致',ctrl.w.job(key)['error'])
        self.assertFalse((folder/OUTPUT).exists())
        api.assert_not_called()
