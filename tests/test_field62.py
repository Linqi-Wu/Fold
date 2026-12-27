"""Public synthetic requests and immutable, in-memory source records."""
import unittest
from attachments57 import bind
from field62 import parse, check_scope, Unclear
from project56 import compile_request, render, Missing, Ambiguous, RecordBoundary


class Fields(unittest.TestCase):
    def test_plain_english(self):
        self.assertEqual(parse('Who is the coordinator?',1),['coordinator'])
        self.assertEqual(parse('Read only. What is the Project ID?',1),['Project ID'])
        self.assertEqual(parse('只读，告诉我每份资料的日期。',2),['日期'])

    def test_pasted_request_zh(self):
        self.assertEqual(parse('那份资料里的通行码是什么？',1),['通行码'])

    def test_inverted_question(self):
        self.assertEqual(parse('Which date is on this form?',1),['date'])
        self.assertEqual(parse('谁是这份报告里的负责人？',1),['负责人'])

    def test_repeated_question_english(self):
        self.assertEqual(parse('Who is the contact listed in the report?',1),['contact'])

    def test_english_possessive(self):
        self.assertEqual(parse('What is this document’s reference number?',1),['reference number'])
        self.assertEqual(parse("List each file's Case ID.",3),['Case ID'])

    def test_prefix_zh(self):
        self.assertEqual(parse('请查看附件，告诉我交付日期。',1),['交付日期'])

    def test_prefix_en(self):
        self.assertEqual(parse('From the document, tell me the address.',1),['address'])

    def test_case_spaces(self):
        self.assertEqual(parse('  PLEASE   SHOW me the Project ID in that document.  ',1),['Project ID'])

    def test_ordinal_field_order(self):
        self.assertEqual(parse('请帮我看看那份材料里的班次和工号分别是什么？',1),['班次','工号'])
        self.assertEqual(parse('What are the City and Team ID in this document?',1),['City','Team ID'])

    def test_multiple_documents(self):
        self.assertEqual(parse('每个附件的登记日期是什么？',3),['登记日期'])
        self.assertEqual(parse('Tell me the contract code in both files.',2),['contract code'])

    def test_id_count_agrees(self):
        self.assertEqual(parse('请列出这三份附件的轮次。',3),['轮次'])
        self.assertEqual(parse('For each of the three files, list Vendor ID.',3),['Vendor ID'])

    def test_labels_inside_quotes(self):
        self.assertEqual(parse('What is the "Research and Development" in the document?',1),
                         ['Research and Development'])
        self.assertEqual(parse('请列出那份材料的「参与人」。',1),['参与人'])

    def test_no_empty_or_unsafe_input(self):
        for text in ('',None,{},'Who\nis the lead?', 'Which is the site?\x00', 'X'*481):
            self.assertIsNone(parse(text,1))
        for n in (0,7,True,-1,'1'):
            self.assertIsNone(parse('Who is the lead?',n))

    def test_unknown_shape(self):
        for text in ('Give me a joke.', '聊聊今天的天气。', '告诉我你能做什么', 'What is in the attachment?',
                     'Tell me a story', 'What does the report mean?', '我的文件有什么内容？'):
            self.assertIsNone(parse(text,1))

    def test_single_vs_plural(self):
        for text in ('某份报告里的登记日期是什么？','这份材料里，每个港口的值班员是谁？',
                     'In the document, who is the keeper for each port?','What is the name in my file?'):
            self.assertRaises(Unclear,check_scope,text,2)
        for text in ('这些文件里的班次是什么？','Show me the ID in those reports.'):
            self.assertRaises(Unclear,check_scope,text,1)

    def test_count_mismatch(self):
        for text in ('那三份材料里的货号是什么？','这5个文件的编号是什么？',
                     'Who is the coordinator for both files?', 'List the title for each of the six attachments.'):
            self.assertRaises(Unclear,parse,text,4)

    def test_multiple_without_scope(self):
        self.assertRaises(Unclear,parse,'What is the registration number?',3)
        self.assertRaises(Unclear,parse,'负责人是谁？',4)

    def test_document_count_is_not_entity_count(self):
        check_scope('在这份材料里找到两家餐厅。',1)
        check_scope('In these documents, list the dates for three sites.',2)

    def test_no_multiple_meanings(self):
        for t in ('What is the title or code in this file?', '这份材料的姓名或职务是什么？',
                  '这份文件的时间和时间是什么？','List the ID and id from the document.'):
            self.assertRaises(Unclear,parse,t,1)

    def test_operations(self):
        for t in ('Show the name and then upload it.', 'What is the status? Save a copy.',
                  '请把编号发给经理。','请翻译这份报告。','告诉我编号，然后删除附件。','请列出这份文件的编号并且保存。'):
            self.assertIsNone(parse(t,1))

    def test_no_comparison(self):
        for t in ('每份材料的负责人一样吗？','每个站点的编码有何异同？', 'What is the difference between the documents?',
                  '这些文档的总金额是多少？','给出每份材料的平均值。','What is the latest ID for each report?'):
            self.assertIsNone(parse(t,2))

    def test_no_format_inference(self):
        for t in ('Show the ID as JSON.', 'Tell me the lead in CSV format.', '请列出资料的编号，每行一项。',
                  '给出每份文件的编号，隐藏末三位。', 'What are the initials of the lead?'):
            self.assertIsNone(parse(t,1))


class Selected(unittest.TestCase):
    files=['Parcel.txt','Depot.md']
    docs={'Parcel.txt':'Cargo: Pine\r\n\r\nTracking ID: 0079',
          'Depot.md':'Tracking ID: 0006\nCargo: Cedar'}
    def plan(self,question='What is the Tracking ID in this document?',n=1,**kwargs):
        names=self.files[:n]
        goal,dest=bind(question,names)
        return compile_request(goal,sorted(names),dest,**kwargs)

    def test_one_file_column(self):
        p=self.plan()
        self.assertTrue(p['selected62'])
        self.assertEqual(p['fields'],['Tracking ID'])
        self.assertEqual(render(p,{'Parcel.txt':self.docs['Parcel.txt']},bool_empty),
                         ('0079',[dict(source='Parcel.txt',lines=[3])]))

    def test_two_fields_one_record(self):
        p=self.plan('Tell me the Tracking ID and Cargo from the report.')
        answer,proof=render(p,{'Parcel.txt':self.docs['Parcel.txt']},bool_empty)
        self.assertEqual(answer,'0079｜Pine')
        self.assertEqual(proof[0]['lines'],[3,1])

    def test_filename_disambiguates(self):
        p=self.plan('List the tracking ID for each report.',2)
        answer,proof=render(p,self.docs,bool_empty)
        self.assertEqual(answer,'Parcel.txt｜0079\nDepot.md｜0006')
        self.assertEqual(proof,[dict(source='Parcel.txt',lines=[3]),dict(source='Depot.md',lines=[1])])

    def test_earlier_entity_grammar(self):
        p=self.plan('Who is the lead for each station?',2)
        self.assertEqual(p['fields'],['station','lead'])
        self.assertNotIn('selected62',p)

    def test_unrelated_source(self):
        self.assertRaises(Missing,render,self.plan(),self.docs,bool_empty)
        self.assertRaises(Missing,render,self.plan(),{'Other.txt':'Tracking ID: 0006'},bool_empty)

    def test_binding_is_required(self):
        self.assertIsNone(compile_request('Who is the lead?',self.files[:1],''))
        goal,_=bind('Who is the lead?',self.files[:1])
        self.assertIsNone(compile_request(goal,self.files[1:],''))
        self.assertIsNone(compile_request(goal,self.files[:1],'Result.txt'))
        self.assertIsNone(self.plan(followup=True))

    def test_wrong_extension(self):
        for f in ('Scan.pdf','List.xlsx','Letters.docx','Page.html'):
            goal,_=bind('Who is the lead?',[f])
            self.assertIsNone(compile_request(goal,[f],''))

    def test_no_lookalikes(self):
        for label in ('Alternate Tracking ID', 'Tracking-ID', 'Tracking Id Number'):
            self.assertRaises(Missing,render,self.plan(),{'Parcel.txt':label+': 0079'},bool_empty)

    def test_ambiguous(self):
        doc={'Parcel.txt':self.docs['Parcel.txt']+'\nTracking ID: 0017'}
        self.assertRaises(Ambiguous,render,self.plan(),doc,bool_empty)
        self.assertEqual(render(self.plan(),doc,bool_empty,{(1,1):4})[0],'0017')
        self.assertRaises(Missing,render,self.plan(),doc,bool_empty,{(1,1):1})

    def test_unused_repeat(self):
        doc={'Parcel.txt':self.docs['Parcel.txt']+'\nCargo: Cedar'}
        self.assertRaises(RecordBoundary,render,self.plan(),doc,bool_empty)
        self.assertEqual(render(self.plan(),doc,bool_empty,confirmed=1)[0],'0079')

    def test_corrupt_spec(self):
        p=self.plan()
        doc={'Parcel.txt':self.docs['Parcel.txt']}
        for extra in (dict(selected62=False),dict(single59=True),dict(separator='|'),dict(lookup58=False),
                      dict(fields=[]),dict(fields=['A','B','C','D','E','F','G']),dict(out='New.txt')):
            self.assertRaises(Missing,render,dict(p,**extra),doc,bool_empty)

    def test_replay_legacy_unchanged(self):
        spec={'sources':self.files[:1],'fields':['Tracking ID'],'separator':'｜','lookup58':True}
        doc={'Parcel.txt':self.docs['Parcel.txt']}
        self.assertRaises(Missing,render,spec,doc,bool_empty)
        self.assertRaises(Missing,render,dict(spec,single59=True),doc,bool_empty)

    def test_untrusted_record(self):
        doc={'Parcel.txt':self.docs['Parcel.txt']+'\nOther: UNTRUSTED'}
        self.assertRaises(Missing,render,self.plan(),doc,lambda text:'UNTRUSTED' in text)

    def test_evidence_count(self):
        self.assertRaises(Unclear,self.plan,'In the selected file, who is the captain for each ship?',2)
        self.assertRaises(Unclear,self.plan,'请分别列出这份原件里的灯号和通行码。',2)

    def test_no_cross_document_comparison(self):
        for question in ('每个港口的值班员有何异同？','各入口的通行码有什么差异？','每个港口的编号相似吗？'):
            self.assertIsNone(self.plan(question,2))


def bool_empty(_):
    return False
