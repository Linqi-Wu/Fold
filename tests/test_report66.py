"""Portable report parsing checks. All names and record values are synthetic."""
from unittest import TestCase

from attachments57 import bind, roles
from binding61 import initial, NeedSources
from project56 import compile_request, render, Missing
from comparison64 import parse as single


class ReportGrammar(TestCase):
    names=['Zebra Form.md','Ant.txt']
    zh='请逐项核对两份附件的订单号和批次是否一致，将结果保存为“核对结果.txt”。'
    en='Check whether Order ID and Batch each match across both files. Save the results as "IDs.md".'

    def request(self, text, names=None):
        names=self.names if names is None else names
        goal,target=bind(text,names)
        self.assertEqual(roles(goal)[:2],(names,[target] if target else []))
        return compile_request(goal,sorted(names),target)

    def reject(self,*questions,names=None):
        for question in questions:
            with self.subTest(question=question),self.assertRaises(ValueError):
                self.request(question,names)

    def test_complete_compilation(self):
        for text,lang,fields in ((self.zh,'zh',['订单号','批次']),(self.en,'en',['Order ID','Batch'])):
            self.assertEqual(self.request(text),dict(sources=self.names,fields=fields,lookup58=True,
                             separator='｜',compare65=lang,report66=True))

    def test_single_after_question(self):
        for t in ('批次是否一致？请将结果保存为“新结果.txt”。','批次一致吗？写入新文件“新报告.md”。',
                  '这两份材料的批次相同吗？把结果写入“新报告.md”。'):
            self.assertEqual(self.request(t),dict(sources=self.names,fields=['批次'],lookup58=True,
                             separator='｜',compare64='zh',report66=True))

    def test_english_output_separate_clause(self):
        for t in ('Does Order ID match in both files? Save the report as "Group One.md".',
                  'Check whether Order ID matches in both files. Save as "New.txt".',
                  'Is Order ID the same in both attachments? Create a new file named "Checks.txt".'):
            self.assertEqual(self.request(t)['fields'],['Order ID'])

    def test_order_is_not_a_sort_request(self):
        self.assertEqual(single('Is Order Number identical in both files?',2),('Order Number','en'))
        self.assertIsNone(single('Are Order by ID values identical?',2))

    def test_bare_targets(self):
        self.assertTrue(self.request(self.en.replace('"IDs.md"','IDs.md'))['report66'])
        self.assertTrue(self.request(self.zh.replace('“核对结果.txt”','核对结果.txt'))['report66'])

    def test_create_semantics(self):
        for target in ['并保存成“清单.txt”。','，保存为“清单.txt”','。新建“清单.txt”。','，将核对结果另存为“清单.txt”。']:
            self.assertTrue(self.request('逐项核对订单号和批次是否一致'+target)['report66'])

    def test_preserve_read_only(self):
        spec=self.request('请逐项核对两份附件的订单号和批次是否一致。')
        self.assertNotIn('report66',spec)
        self.assertEqual(spec['compare65'],'zh')

    def test_file_contents_and_proof_equal_chat(self):
        report=self.request(self.zh)
        original=self.request('请逐项核对两份附件的订单号和批次是否一致。')
        records={'Zebra Form.md':'订单号：0004\n批次：A','Ant.txt':'批次：A\n订单号：4'}
        answer,proof=render(report,records,lambda _:False)
        self.assertEqual((answer,proof),render(original,records,lambda _:False))
        self.assertEqual(answer,'订单号：不一致｜批次：一致\nZebra Form.md｜0004｜A\nAnt.txt｜4｜A')
        self.assertEqual(proof,[{'source':'Zebra Form.md','lines':[1,2]},{'source':'Ant.txt','lines':[2,1]}])

    def test_mixed_equality_and_filenames(self):
        names=self.names+['Third.md']
        text='Which fields differ across all three files: Tag and Code? Save as "Notes.txt".'
        self.assertEqual(self.request(text,names)['sources'],names)

    def test_no_hint_from_destination(self):
        spec=self.request('Are Gate and Class each the same? Save as "ID and Route report.md".')
        self.assertEqual(spec['fields'],['Gate','Class'])

    def test_single_output_exact_name(self):
        goal,target=bind(self.en,self.names)
        self.assertRaises(Missing,compile_request,goal,self.names,'Other.txt')
        self.assertRaises(Missing,compile_request,goal,self.names,target.upper())
        self.assertRaises(Missing,compile_request,goal,['Other.md','Ant.txt'],target)
        self.assertRaises(Missing,compile_request,goal,self.names,target,followup=True)
        self.assertIsNone(compile_request(goal,self.names,''))

    def test_output_must_be_distinct(self):
        for name in ['ant.txt','ANT.TXT','Zebra Form.md','Ａnt.txt','../test.md','CON.md','aux.txt']:
            self.reject(self.en.replace('IDs.md',name))

    def test_only_local_text(self):
        for ext in ('xlsx','pdf','docx','html','csv','exe'):
            self.reject(self.en.replace('.md"',f'.{ext}"'))
        self.reject(self.zh,names=['Input.xlsx','Notes.md'])

    def test_many_destinations(self):
        self.reject(self.zh+'再输出到“另一份.txt”。',self.en+' Save as "Group.txt".',
                    self.en.replace('"IDs.md"','"IDs.md" or "other.txt"'))

    def test_reject_conditional_write(self):
        self.reject('如果相同就新建“结果.txt”。'+self.zh.split('，')[0],
                    self.zh.replace('，将','，只有相同时才将'),self.zh.replace('，将','，能否将'),
                    self.zh[:-1]+'？',self.en[:-1]+'?',
                    self.en.replace('Save the results','Maybe save the results'),
                    self.en+' If they match.',self.en.replace('Save','Do not save'))

    def test_compound_actions(self):
        self.reject(self.en+' Email the results.', self.en+' Delete the original.',
                    self.en.replace('Save','Send, then save'),self.zh+'然后发给采购员。',
                    self.zh.replace('将结果保存为','覆盖'),self.zh+'覆盖同名文件。')

    def test_no_read_prohibition_can_be_dropped(self):
        self.reject('先问我再读取附件。'+self.zh,'不读第二份。'+self.zh,
                    'Do not read the second attachment. '+self.en,'Read only: '+self.en)

    def test_nonliteral_transforms(self):
        self.reject('忽略大小写，'+self.zh,'换算成克后'+self.zh,
                    'Ignoring case, '+self.en,'After converting units, '+self.en)

    def test_no_free_report_when_target_missing(self):
        self.reject('比较订单号是否一致并将结果存到工作区。','Are the IDs identical? Save the result.',
                    'Compare Code and Name field by field. Export to a file.')

    def test_conflicting_count(self):
        self.reject(self.zh.replace('两份','三份'),self.en.replace('both','all five'))
        self.reject(self.zh,names=['One.txt'])

    def test_cannot_merge_different_labels(self):
        self.reject('核对第一份的商品编号和第二份的订单号是否一致，将结果保存为“结果.txt”。',
                    'Does ID in the first file match Code in the second file? Save as "Diff.txt".')

    def test_reject_bad_report_metadata(self):
        spec=self.request(self.zh)
        docs={n:'订单号：004\n批次：A' for n in self.names}
        for extra in ({'report66':1},{'report66':False},{'report66':'yes'},{'compare64':'zh'},
                      {'selected62':True},{'lookup58':False},{'extra':'out.txt'}):
            self.assertRaises(Missing,render,{**spec,**extra},docs,lambda _:False)

    def test_report_cannot_be_ordinary_lookup(self):
        self.assertRaises(Missing,render,dict(sources=self.names,fields=['ID','Title'],separator='｜',
                         lookup58=True,report66=True),{n:'ID: 02\nTitle: T' for n in self.names},lambda _:False)

    def test_disallow_ambiguous_bare_names(self):
        self.reject(self.en.replace('"IDs.md"','Some Names.md'),
                    self.zh.replace('“核对结果.txt”','“结果.txt」'))

    def test_output_name_does_not_grant_read_access(self):
        for text in (self.zh,self.en,'核对编号是否一致，将结果保存为“结果.txt”。',
                     'Compare Order ID and Lot field by field in both files. Save as "Result.txt".'):
            self.assertRaises(NeedSources,initial,text)

    def test_field_rules_after_destination_are_not_reports(self):
        from report66 import requested
        for t in ('根据材料新建「汇总.xlsx」。若地点相同，保留一个。',
                  '根据原表新建「汇总.txt」。如果编号相同，取日期最晚的一条。',
                  'Create "Table.xlsx". Keep the first row when codes match.'):
            self.assertFalse(requested(t))
            self.assertEqual(initial(t)[0],'auto')
        self.assertFalse(requested('新建「编号一致.txt」，写一段介绍。'))

    def test_extra_instructions_are_not_dropped(self):
        self.reject('分别核对订单号和批次，保存为“报告.txt”，然后发给他。',
                    'Compare each of ID and Group. Save as "x.md". Copy to Desktop.',
                    'Compare each of ID and Group. Save as "x.md" after review.')
