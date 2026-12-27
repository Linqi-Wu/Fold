"""End-to-end comparison of in-memory source records, independent of the UI."""
from unittest import TestCase

from attachments57 import bind
from binding61 import initial, direct_inputs, NeedSources
from comparison64 import parse
from lookup58 import Unclear
from named63 import named_comparison
from project56 import compile_request, render, Ambiguous, Missing, RecordBoundary


def trusted(_):
    return False


class CompareRecords(TestCase):
    names=['Winter.txt','Summer.md']
    question='Do the two files have the same Stop ID?'
    direct='Do Winter.txt and Summer.md have the same Stop ID?'
    docs={'Winter.txt':'Stop: Park\n\nStop ID: 0043',
          'Summer.md':'Stop ID: 0043\nStop: West'}
    def spec(self,question=None,names=None):
        names=names or self.names
        goal,dest=bind(question or self.question,names)
        return compile_request(goal,sorted(names),dest)

    def test_full_scope(self):
        s=self.spec()
        self.assertEqual(s,dict(sources=self.names,fields=['Stop ID'],separator='｜',lookup58=True,compare64='en'))
        self.assertEqual(compile_request(self.direct,sorted(self.names),''),s)
        self.assertEqual(direct_inputs(self.direct)[:2],(self.names,[]))

    def test_physical_evidence(self):
        answer,refs=render(self.spec(),self.docs,trusted)
        self.assertEqual(answer,'Match\nWinter.txt｜0043\nSummer.md｜0043')
        self.assertEqual(refs,[dict(source='Winter.txt',lines=[3]),dict(source='Summer.md',lines=[1])])

    def test_compare_original_strings(self):
        for a,b in (('22','022'),('AA','Aa'),('0.3','0.30'),('200g','0.2kg'),('XX - YY','XX-YY'),
                    ('1','１'),('九点','09:00'),('12-1','12—1'),('ABC','A BC')):
            docs={name:'Stop ID: '+value for name,value in zip(self.names,[a,b])}
            result,refs=render(self.spec(),docs,trusted)
            self.assertEqual(result,'Mismatch\nWinter.txt｜'+a+'\nSummer.md｜'+b)
            self.assertEqual([r['lines'] for r in refs],[[1],[1]])

    def test_exact_marker_is_literal(self):
        self.assertEqual(parse('Do the two reports have exactly the same Badge No?',2),('Badge No','en'))
        self.assertEqual(parse('「班次原文」是否一致？',2),('班次原文','zh'))
        self.assertEqual(parse('班次原文是否一致？',2),('班次','zh'))

    def test_zh_output(self):
        spec=self.spec('这两份资料里的车次相同吗？')
        docs=dict(zip(self.names,['车次：E1','车次：E1']))
        self.assertEqual(render(spec,docs,trusted)[0],'一致\nWinter.txt｜E1\nSummer.md｜E1')
        docs['Summer.md']='车次：E2'
        self.assertEqual(render(spec,docs,trusted)[0],'不一致\nWinter.txt｜E1\nSummer.md｜E2')

    def test_all_sources_are_compared(self):
        names=self.names+['Spring.txt']
        spec=self.spec('Is Stop ID identical in all three records?',names)
        for i,n in enumerate(names):
            docs={s:'Stop ID: 7' for s in names}
            docs[n]='Stop ID: 9'
            text,proof=render(spec,docs,trusted)
            self.assertEqual(text.splitlines()[0],'Mismatch')
            self.assertEqual(text.splitlines()[i+1],n+'｜9')
            self.assertEqual([r['source'] for r in proof],names)

    def test_two_questions_fully_consumed(self):
        self.assertEqual(parse('Compare the Shift in both documents. Are they the same?',2),('Shift','en'))
        self.assertIsNone(parse('Compare the Shift in both documents. Send it. Are they the same?',2))
        self.assertRaises(Unclear,self.spec,'Compare the Shift in both documents and email the answer.')

    def test_repeated_labels_in_clause(self):
        a='Does the role in "Night Sky.md" match the Role in Sunrise.txt?'
        b='「甲.md」的楼号和「乙.txt」的楼号一样吗？'
        self.assertEqual(named_comparison(a),(['Night Sky.md','Sunrise.txt'],('role','en')))
        self.assertEqual(named_comparison(b),(['甲.md','乙.txt'],('楼号','zh')))

    def test_different_labels(self):
        self.assertRaises(NeedSources,named_comparison,'Does the Role in East.txt match the Old Role in West.txt?')
        self.assertRaises(NeedSources,named_comparison,'「春.txt」的编号与「秋.md」的牌号一致吗？')

    def test_no_guessing_names(self):
        # Both ambiguous trailing fragments say "Gate.md". Require selection.
        self.assertRaises(NeedSources,named_comparison,'Do Old Gate.md and New Gate.md have the same code?')
        for q in ('Do Old Road.md and New Gate.md have the same code?',
                  'Do ../North.md and South.txt have the same ID?',
                  'Do "Sea.docx" and "Air.txt" have the same number?'):
            self.assertIsNone(named_comparison(q))

    def test_original_scope_required(self):
        self.assertRaises(Missing,compile_request,self.direct,self.names[:1],'')
        self.assertRaises(Missing,compile_request,self.direct,self.names+['Spring.txt'],'')
        self.assertIsNone(compile_request(self.direct,self.names,'copy.txt'))
        self.assertRaises(NeedSources,initial,'编号是不是一样？')
        self.assertRaises(NeedSources,initial,'Do the two attached records have the same ID?')

    def test_no_value_inference(self):
        for doc in ('Stop ID:','Old Stop ID: 0043','Stop-ID: 0043','Stop ID: x ｜ y'):
            self.assertRaises(Missing,render,self.spec(),{**self.docs,'Winter.txt':doc},trusted)
        self.assertRaises(Missing,render,self.spec(),self.docs,lambda line:line.startswith('Stop:'))

    def test_duplicate_line(self):
        docs={**self.docs,'Summer.md':'Stop ID: 0099\nStop ID: 0043'}
        s=self.spec()
        self.assertRaises(Ambiguous,render,s,docs,trusted)
        self.assertTrue(render(s,docs,trusted,{(2,1):1})[0].startswith('Mismatch\n'))
        answer,proof=render(s,docs,trusted,{(2,1):2})
        self.assertTrue(answer.startswith('Match\n'))
        self.assertEqual(proof[1]['lines'],[2])

    def test_record_boundary(self):
        docs={**self.docs,'Winter.txt':self.docs['Winter.txt']+'\nStop: Junction'}
        self.assertRaises(RecordBoundary,render,self.spec(),docs,trusted)
        self.assertTrue(render(self.spec(),docs,trusted,confirmed=1)[0].startswith('Match\n'))

    def test_reject_incompatible_modes(self):
        for changes in [dict(single59=True),dict(selected62=True),dict(fields=['Stop ID','Stop']),
                        dict(compare64=False),dict(compare64=1),dict(compare64='xx'),dict(lookup58=False),
                        dict(separator='|'),dict(sources=self.names[:1])]:
            self.assertRaises(Missing,render,{**self.spec(),**changes},self.docs,trusted)

    def test_unsupported_limits(self):
        for question in ('Is the seat the same if we ignore whitespace?', '排除作废的记录后编号是不是相同？',
                         'Are the totals equal?', '按数值换算后金额是否一致？'):
            self.assertRaises(Unclear,self.spec,question)

    def test_explicit_inputs_unsupported(self):
        self.assertRaises(Unclear,named_comparison,'Ignoring case, is the seat the same in Alpha.txt and Beta.txt?')
        self.assertRaises(Unclear,named_comparison,'“西.txt”和“东.txt”的总金额除以人数后相同吗？')

    def test_record_order(self):
        spec=self.spec(names=self.names[::-1])
        self.assertEqual(render(spec,self.docs,trusted)[0].splitlines()[1:],
                         ['Summer.md｜0043','Winter.txt｜0043'])
