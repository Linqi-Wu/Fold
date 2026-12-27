"""Public synthetic checks of scoped questions and exact column comparisons."""
from unittest import TestCase

from attachments57 import bind
from binding61 import initial, direct_inputs, NeedSources
from comparison65 import parse, guard
from lookup58 import Unclear
from named63 import named_comparison
from project56 import compile_request, render, Missing, Ambiguous


def safe(text):
    return False


class PerField(TestCase):
    names=['Z.txt','A.md','C.txt']
    ask='逐项比较这三份文件里的班次、渠道和座位是否一致？'
    docs={'Z.txt':'渠道：A\n座位：北\n班次：003',
          'A.md':'班次：3\n渠道：A\n座位：北',
          'C.txt':'座位：南\n班次：003\n渠道：A'}
    expected='班次：不一致｜渠道：一致｜座位：不一致\nZ.txt｜003｜A｜北\nA.md｜3｜A｜北\nC.txt｜003｜A｜南'

    def spec(self):
        goal,dest=bind(self.ask,self.names)
        return compile_request(goal,self.names,dest)

    def unsupported(self,*bodies):
        for q in bodies:
            with self.subTest(q=q):
                try:
                    self.assertIsNone(parse(q,2))
                except Unclear:
                    pass

    def test_selected(self):
        self.assertEqual(self.spec(),dict(sources=self.names,fields=['班次','渠道','座位'],
                         separator='｜',lookup58=True,compare65='zh'))

    def test_independent_verdicts(self):
        text,proof=render(self.spec(),self.docs,safe)
        self.assertEqual(text,self.expected)
        self.assertEqual([r['source'] for r in proof],self.names)
        self.assertEqual([r['lines'] for r in proof],[[3,1,2],[1,2,3],[2,3,1]])

    def test_match_and_mismatch_by_column_not_by_row(self):
        spec=self.spec()
        for different in (True,False):
            for n in self.names:
                for f in spec['fields']:
                    docs={k:'\n'.join(label+'：'+('Y' if k==n and label==f and different else 'X')
                                      for label in spec['fields']) for k in self.names}
                    result,_=render(spec,docs,safe)
                    expected=[label+('：不一致' if different and label==f else '：一致') for label in spec['fields']]
                    self.assertEqual(result.splitlines()[0].split('｜'),expected)

    def test_whitespace_case_and_leading_zeros(self):
        spec=dict(self.spec(),compare65='en',fields=['Stage','Room','Code','Size'])
        docs={n:'Stage:   On  \nRoom:007\nCode: a  a\nSize:1 kg' for n in self.names}
        docs['A.md']='Stage: On\nRoom:7\nCode: a a\nSize:1 KG'
        answer,proof=render(spec,docs,safe)
        self.assertEqual(answer.splitlines()[0],'Stage: Match｜Room: Mismatch｜Code: Mismatch｜Size: Mismatch')
        self.assertEqual(answer.splitlines()[1],'Z.txt｜On｜007｜a  a｜1 kg')

    def test_explicit_zh(self):
        for q in ['请逐项核对订单号、规格和颜色是否一致？','两个文件的订单号、规格与颜色分别相同吗？',
                  '这两份材料里的订单号、规格和颜色是否分别一致？','逐项检查订单号、规格以及颜色。']:
            self.assertEqual(parse(q,2),(['订单号','规格','颜色'],'zh'),q)

    def test_differences(self):
        self.assertEqual(parse('这几份原件中尺码和款号，哪些字段不一致？',3),(['尺码','款号'],'zh'))
        self.assertEqual(parse('Which of the following fields differ between the files: SKU and Bin?',3),
                         (['SKU','Bin'],'en'))

    def test_english(self):
        for q in ['Compare each of Order ID and Day.', 'Do Order ID and Day both match?',
                  'Are Order ID and Day each the same in both files?', 'Compare Order ID and Day separately.',
                  'Do both attachments have the same Order ID and Day?',
                  'Compare Order ID and Day in both records field by field.']:
            self.assertEqual(parse(q,2),(['Order ID','Day'],'en'),q)

    def test_quoted_fields(self):
        self.assertEqual(parse('Compare each of "Room ID" and "Member Key" in both files.',2),
                         (['Room ID','Member Key'],'en'))

    def test_unnamed_picker(self):
        for q in [self.ask,'Do Code and Zone each match?', 'Which fields differ in these files: Row ID and Day?']:
            self.assertRaises(NeedSources,initial,q)

    def test_literal_sources(self):
        text='逐项核对「Z.txt」、「A.md」和「C.txt」里的班次、渠道和座位是否一致？'
        self.assertEqual(direct_inputs(text)[0],self.names)
        self.assertEqual(compile_request(text,sorted(self.names),''),self.spec())
        self.assertRaises(Missing,compile_request,text,self.names[:2],'')

    def test_english_names(self):
        question='Are Limit and Title each identical in "Work Zone.txt" and Paper.md?'
        self.assertEqual(named_comparison(question),(['Work Zone.txt','Paper.md'],(['Limit','Title'],'en')))

    def test_scope_conflicts(self):
        for q in ['两份附件里的班次和座位是否一致？','Compare each of Code and Zone in both documents.',
                  'Are Seat and Entry identical in five files?']:
            self.assertRaises(Unclear,parse,q,3)

    def test_no_implicit_cross_field(self):
        self.unsupported('编号和姓名一样吗？','Is ID the same as Zone?', 'Are Code and Zone identical?',
                         'Compare Code in the first record to Zone in the second record.',
                         '逐项核对第一份的班次和第二份的座位是否一致？')

    def test_numerical_work_not_accepted(self):
        self.unsupported('逐项核对总和和平均价格。','统一单位后逐项核对货号、规格是否一致？',
                         'Compare each of Length and Width ignoring units.',
                         'Compare the numeric values of Type and Code separately.')

    def test_actions_not_accepted(self):
        self.unsupported('逐项比较区号或门号。','分别核对栏号和座位，并把结果发给我。',
                         'Compare each of City and Zip, then send.',
                         'Do Route and Lane each match across both files? Update if different.')

    def test_unsupported_guard(self):
        for q in ['逐项比较品名和型号并另存。','Which fields differ across these files?',
                  'Compare Lot and Name field by field, then email me.',
                  'Check if Code in the first file matches Tag in the second file.']:
            self.assertRaises(Unclear,guard,q)

    def test_one_field_preserved(self):
        goal,_=bind('Are Badge values identical across three files?',self.names)
        self.assertIsNone(parse(goal.partition('\n')[2],3))
        self.assertEqual(compile_request(bind('三份附件中的区号是否一致？',self.names)[0],
                                         self.names,'')['compare64'],'zh')

    def test_duplicate_fields(self):
        self.assertRaises(Unclear,parse,'Compare each of Code and code in both files.',2)
        self.assertRaises(Unclear,parse,'逐项核对序号、名称和序号。',2)

    def test_number_of_labels(self):
        self.assertEqual(len(parse('Compare each of AA, BB, CC, DD, EE, FF.',2)[0]),6)
        self.unsupported('Compare each of AA, BB, CC, DD, EE, FF, GG.',
                         'Compare each of AA.', 'Do AA, BB and CC both match?')

    def test_tampered_flags_or_field_set(self):
        for extra in (dict(selected62=True),dict(compare64='zh'),dict(single59=True),
                      dict(compare65=''),dict(compare65=True),dict(lookup58=False),
                      dict(fields=['班次']),dict(fields=['班次','班次']),dict(fields=['aa']*7),
                      dict(separator='|'),dict(output='result.txt')):
            with self.subTest(extra=extra):
                self.assertRaises(Missing,render,{**self.spec(),**extra},self.docs,safe)

    def test_single_record_fails(self):
        self.assertRaises(Unclear,parse,'逐项核对订单号和型号是否一致。',1)
        self.assertRaises(Missing,render,dict(self.spec(),sources=['Z.txt']),{'Z.txt':self.docs['Z.txt']},safe)

    def test_missing_or_extra_docs(self):
        self.assertRaises(Missing,render,self.spec(),{**self.docs,'Extra.txt':'座位：南'},safe)
        self.assertRaises(Missing,render,self.spec(),{**self.docs,'A.md':'班次：3\n原渠道：A\n座位：北'},safe)

    def test_repeated_field_after_first_column(self):
        docs={**self.docs,'C.txt':self.docs['C.txt']+'\n渠道：B'}
        with self.assertRaises(Ambiguous) as error:
            render(self.spec(),docs,safe)
        self.assertEqual((error.exception.row,error.exception.column),(3,2))
        text,proof=render(self.spec(),docs,safe,choices={(3,2):4})
        self.assertEqual(text,self.expected.replace('渠道：一致','渠道：不一致').replace('C.txt｜003｜A','C.txt｜003｜B'))
        self.assertEqual(proof[-1]['lines'],[2,4,1])

    def test_ordinary_extraction_is_not_comparison(self):
        self.unsupported('请分别列出每份附件的姓名和工号。','What are the ID and Zone in each document?',
                         'Give me each order code and lot number.')
