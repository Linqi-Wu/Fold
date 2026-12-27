"""Public literal-file lookup checks without file discovery or model calls."""
import unittest

from binding61 import NeedSources, direct_inputs
from named63 import named_fields, resolve
from project56 import compile_request, render, Missing, Ambiguous
from request61 import classify


class Named(unittest.TestCase):
    def test_named_bare(self):
        self.assertEqual(named_fields('What is the Dock ID in Pier.md?'),(['Pier.md'],['Dock ID']))

    def test_spaces(self):
        self.assertEqual(named_fields('Who is the pilot in "Fog Bank.txt"?'),(['Fog Bank.txt'],['pilot']))
        self.assertIsNone(named_fields('Who is the pilot in Fog Bank.txt?'))
        self.assertRaises(NeedSources,direct_inputs,'Who is the pilot in Fog Bank.txt?')

    def test_chinese_quoted(self):
        for name in ('「雾港.txt」','“雾港.txt”','《雾港.txt》','"雾港.txt"'):
            self.assertEqual(named_fields(name+'里的班次是什么？'),(['雾港.txt'],['班次']))

    def test_multiple_labels(self):
        self.assertEqual(named_fields('请列出“Call Sheet.md”里的灯号和泊位。'),
                         (['Call Sheet.md'],['灯号','泊位']))

    def test_explicit_inquiry(self):
        self.assertEqual(named_fields('请查一下「潮汐.md」中的备注。'),(['潮汐.md'],['备注']))

    def test_mention_order(self):
        q='分别列出「紫帆.txt」、「晴空.md」和「长桥.txt」的登记号。'
        pair=named_fields(q)
        self.assertEqual(pair,(['紫帆.txt','晴空.md','长桥.txt'],['登记号']))
        self.assertEqual(direct_inputs(q)[0],pair[0])

    def test_mixed_names(self):
        self.assertIsNone(named_fields('Show the Row ID in Zone.txt, one row per file.'))
        self.assertEqual(named_fields('Show the Row ID in West.txt, "East Port.txt" and A.md.'),
                         (['West.txt','East Port.txt','A.md'],['Row ID']))

    def test_possessive(self):
        self.assertEqual(named_fields("Who is “Gate 3.txt”’s guide?"),(['Gate 3.txt'],['guide']))

    def test_bilingual(self):
        self.assertEqual(named_fields('What is the 看护员 in "站点.txt"?'),(['站点.txt'],['看护员']))
        self.assertEqual(named_fields('「南站.txt」里的Tag是什么？'),(['南站.txt'],['Tag']))

    def test_duplicate(self):
        self.assertRaises(NeedSources,named_fields,'Show me the ID in A.md and "a.md".')

    def test_cap(self):
        self.assertRaises(NeedSources,named_fields,'Show me the ID in '+', '.join(f'Z{i}.txt' for i in range(7)))

    def test_unsafe_names(self):
        for n in ('Nul.txt','PRN.md','Com1.txt'):
            self.assertRaises(NeedSources,named_fields,'What is the ID in '+n+'?')

    def test_delimiters(self):
        self.assertRaises(NeedSources,named_fields,'「晴空.txt”里的航程是多少？')
        for q in ('What is the ID in "A.txt?', 'What is the ID in A.txt.bak?', 'What is the ID in "A.txt.md"?'):
            self.assertIsNone(named_fields(q))

    def test_no_location_guess(self):
        for n in ('../Alpha.md','https://example.invalid/Alpha.md',r'\\net\Alpha.md',r'C:\Alpha.md','A/B.md'):
            self.assertIsNone(named_fields('What is the ID in '+n+'?'))

    def test_no_intent_from_prose(self):
        for q in ('请翻译这句话：“谁是 Palm.txt 的作者？”','Translate this sentence: “What is the ID in Lane.md?”',
                  'Suppose the ID is in Top.txt. What is the ID?', 'For example "A.md", what does .md mean?',
                  '请改写下文：看看「记录.md」的数量。','Explain the name "Zone.txt".'):
            self.assertIsNone(named_fields(q))

    def test_example_is_chat(self):
        for s in ('比如“雾港.txt”，这个文件名的后缀是什么意思？',
                  'Example filename "Edge.md". What does this file extension mean?'):
            self.assertEqual(classify(s),'chat')

    def test_actual_file_still_requires_evidence(self):
        self.assertEqual(classify('Who is the pilot in this document?'),'single')
        self.assertEqual(classify('这份报告的编号是什么？'),'single')

    def test_not_an_extraction(self):
        for q in ('请对比「西.txt」与「南.md」的登记号有哪些差异。','What is the total in Hill.txt?',
                  'What is the difference between Edge.txt and Port.md?', 'Summarize the booking in "Air.md".',
                  'What is the latest ID in Rise.md?', 'Show the ID in Hand.txt in CSV format.'):
            self.assertIsNone(named_fields(q))

    def test_extra_action(self):
        for q in ('请列出「春天.txt」里的姓名并且新建「结果.md」。','What is the ID in A.md? Then send it.',
                  'Show code in "A.txt" and write a copy.', '请查一下「记录.md」中的姓名，再提交。'):
            self.assertIsNone(named_fields(q))

    def test_no_approval_implicit(self):
        for q in ('不要查看「雾港.txt」的船长。','打开「雾港.txt」前先问我。','Never access "A.md".',
                  'Ask before reading A.txt. What is the ID in A.txt?', 'Show ID in B.md instead of A.txt.'):
            self.assertIsNone(named_fields(q))

    def test_non_text(self):
        for name in ('page.html','wire.pdf','Data.xlsx','Paper.docx','Chart.csv'):
            self.assertIsNone(named_fields(f'What is the ID in {name}?'))

    def test_visible_message(self):
        for q in ('',True,'What is the ID in X.txt?\n','What is the ID in B.txt?\x00',' ' * 482):
            self.assertIsNone(named_fields(q))


class Replay(unittest.TestCase):
    names=['Sea.txt','Air.md']
    docs={'Sea.txt':'Vessel: Reef\nSerial: 008','Air.md':'Serial: 006\nVessel: Cloud'}
    question='What is the Serial in Sea.txt and Air.md?'

    def test_original_names(self):
        self.assertEqual(resolve(self.question,self.names[::-1]),(self.names,['Serial']))

    def test_ambiguous_selection(self):
        self.assertRaises(NeedSources,resolve,'What is the Serial in this document?',self.names)
        self.assertIsNone(resolve('Who is the author?',self.names[:1]))

    def test_unique(self):
        self.assertEqual(resolve('What is the Serial in this document?',self.names[:1]),(self.names[:1],['Serial']))

    def test_no_mismatch(self):
        for chosen in (self.names[:1], ['Sea.txt','AIR.md'],self.names+['More.txt']):
            self.assertRaises(NeedSources,resolve,self.question,chosen)

    def test_answer_keeps_order(self):
        spec=compile_request(self.question,sorted(self.names),'')
        text,proof=render(spec,self.docs,lambda _:False)
        self.assertEqual(text,'Sea.txt｜008\nAir.md｜006')
        self.assertEqual(proof,[dict(source='Sea.txt',lines=[2]),dict(source='Air.md',lines=[1])])

    def test_one_source_same_value(self):
        for q in ('What is the Serial in Sea.txt?','What is the Serial in this document?'):
            spec=compile_request(q,self.names[:1],'')
            self.assertEqual(render(spec,{'Sea.txt':self.docs['Sea.txt']},lambda _:False),
                             ('008',[dict(source='Sea.txt',lines=[2])]))

    def test_no_overwrite_or_reuse(self):
        self.assertIsNone(compile_request(self.question,self.names,'copy.md'))
        self.assertIsNone(compile_request(self.question,self.names,'',followup=True))

    def test_missing_or_conflict(self):
        spec=compile_request(self.question,self.names,'')
        for actual,error in [('Serial ID: 10',Missing),('Serial: 009\nSerial: 010',Ambiguous)]:
            self.assertRaises(error,render,spec,{**self.docs,'Air.md':actual},lambda _:False)

    def test_single_file_restriction(self):
        self.assertIsNone(resolve('不要看这份文件，告诉我它的编号。',['Sea.txt']))
        self.assertIsNone(resolve('Ask before reading this document. What is the Serial?',['Sea.txt']))
