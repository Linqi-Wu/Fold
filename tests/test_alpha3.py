"""Original workbook round-trip fixtures. No model, Office UI or outside files."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from openpyxl import Workbook,load_workbook

import office_tools as docs
import preflight44


def content(rows):
    return json.dumps(rows,ensure_ascii=False)


class WorkbookRoundTrip(TestCase):
    def setUp(self):
        self.output=Path(self.enterContext(TemporaryDirectory()))/'温室记录.xlsx'

    def test_integral_float_is_a_number(self):
        rows=[['苗床','温度','湿度'],['038',21.0,61.25],['042',-4.0,0.0],['047',None,'']]
        body=content(rows)
        self.assertTrue(docs.create_document(self.output,body)['verified'])
        self.assertTrue(preflight44.matches(self.output.read_bytes(),'.xlsx',body))
        book=load_workbook(self.output,read_only=True)
        try:
            cells=list(book.active.values)
            self.assertEqual(cells[1],('038',21,61.25))
            self.assertEqual(cells[2],('042',-4,0))
            self.assertEqual(cells[3],('047',None,None))
        finally:book.close()

    def test_preserve_identity_and_precision(self):
        for wanted,actual in [(18,'18'),('18',18),(True,'True'),('False',False),(True,1),
                              ('003',3),(3.5,3.50001),('A','a'),(1.0,2),('1.0',1.0)]:
            with self.subTest(wanted=wanted,actual=actual):
                blob=docs.sheet_bytes(content([['值'],[actual]]))[0]
                body=content([['值'],[wanted]])
                self.assertFalse(preflight44.matches(blob,'.xlsx',body))
                with patch.object(docs,'sheet_bytes',return_value=(blob,[['值'],[str(wanted)]])):
                    with self.assertRaises(ValueError):docs.create_document(self.output,body)
                self.assertFalse(self.output.exists())

    def test_reject_extra_sheet_or_active_content(self):
        body=content([['实测'],['11']])
        for change in ('extra','formula','error','row'):
            book=Workbook()
            book.active.append(['实测'])
            book.active.append(['11'])
            if change=='extra':book.create_sheet().sheet_state='hidden'
            elif change=='row':book.active.append(['11'])
            elif change=='formula':book.active['A2']='=11'
            else:book.active['A2']='#N/A'
            buf=io.BytesIO()
            book.save(buf)
            book.close()
            with self.subTest(change=change),patch.object(docs,'sheet_bytes',return_value=(buf.getvalue(),[['实测'],['11']])):
                with self.assertRaises(ValueError):docs.create_document(self.output,body)
                self.assertFalse(self.output.exists())

    def test_existing_target_untouched(self):
        self.output.write_bytes(b'prior')
        with self.assertRaises(ValueError):docs.create_document(self.output,'[[17.0]]')
        self.assertEqual(self.output.read_bytes(),b'prior')


class ExplicitWorkspace(TestCase):
    def setUp(self):
        import qwen
        from center_core import Controller
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.workspace=root/'workspace'
        self.workspace.mkdir()
        for name in ('花圃.txt','花墙.md','无关.txt'):
            (self.workspace/name).write_text('编号：009',encoding='utf8')
        self.enterContext(patch.object(qwen,'profile',dict(mode='gguf',context=65536)))
        self.api=self.enterContext(patch.object(qwen,'api',side_effect=AssertionError('inference before approval')))
        self.ctrl=Controller(self.workspace,root/'state',test=True)
        self.addCleanup(self.ctrl.close)

    def test_precise_destination_and_no_write_before_approval(self):
        from center_core import row_state
        for goal in ('读取 `花圃.txt`，把编号写入 `便笺.txt`。',
                     '从花圃.txt中提取编号，写入新文件 便笺.txt。',
                     '读取花圃.txt，输出文件名：便笺.txt，内容只写编号。',
                     '请根据 花圃.txt，创建一个新的文本文件 便笺.txt。',
                     '只根据 花圃.txt 的内容，新建文本文件「便笺.txt」，只写编号。',
                     '阅读花圃.txt，将编号保存到便笺.txt，不要修改输入文件。'):
            with self.subTest(goal=goal):
                ids=[]
                self.ctrl.perform(dict(action='ask',mode='smart',text=goal,preview=True),ids.append)
                key,=ids
                job=self.ctrl.w.job(key)
                self.assertEqual(list(job['sources']),['花圃.txt'])
                self.assertEqual([s['path'] for s in job['steps'] if s['op']=='create'],['便笺.txt'])
                self.assertEqual(row_state(self.ctrl.w,key)['review'],'pending')
                self.assertFalse((self.workspace/'便笺.txt').exists())
        self.api.assert_not_called()

    def test_inline_marks_must_be_complete(self):
        from scope53 import explicit_roles
        for goal in ('解释这句：读取 `花圃.txt`，生成 `便笺.txt`。',
                     '读取 ```花圃.txt```。',
                     '读取 `../花圃.txt`。','读取 `花圃.txt，写入 `便笺.txt`。',
                     '读取 `花圃.txt`，写入 `便笺.txt` 以及 `乙.txt`。',
                     '不要读取 `花圃.txt`。','读取 `花圃.txt`，不要写入 `便笺.txt`。',
                     '读取 `花圃.txt`，写入 `便笺.txt`？'):
            with self.subTest(goal=goal):self.assertIsNone(explicit_roles(goal))

    def test_contract_rejects_inconsistent_output(self):
        from delivery50 import contract
        goal='读取花圃.txt，写入新文件 便笺.txt。'
        for paths in ([],['别名.txt'],['便笺.txt','另一份.txt']):
            with self.subTest(paths=paths),self.assertRaises(ValueError):
                contract(goal,[dict(op='read',path='花圃.txt',workspace=True)]+[
                    dict(op='create',path=name,workspace=True) for name in paths])

    def test_do_not_grant_later_action(self):
        from routing52 import contextual
        self.assertFalse(contextual('读取花圃.txt，写入新文件 便笺.txt，不要修改输入文件，然后删除原件。'))

    def test_sorted_measurements_are_numbers_after_commit(self):
        from center_core import row_state
        import program53
        from quality42 import NeedsInput
        docs.create_document(self.workspace/'设备.xlsx',content([['区号','读值'],['071',12.0],['029',7.5],['001',8.0]]))
        goal='读取设备.xlsx，筛选读值大于7.5的记录，写入新表 较大.xlsx，保留区号、读值两列，按读值降序排列。'
        with self.assertRaises(NeedsInput):
            program53.check_sorted_values(goal,[['区号','读值'],['071','12'],['001','8']])
        ids=[]
        self.ctrl.perform(dict(action='ask',mode='smart',text=goal),ids.append)
        n,=ids
        state=row_state(self.ctrl.w,n)
        self.assertEqual(state['review'],'pending')
        self.assertFalse((self.workspace/'较大.xlsx').exists())
        self.ctrl.perform(dict(action='approve',id=n,ticket=state['ticket']),lambda _:None)
        self.assertEqual(self.ctrl.w.job(n)['status'],'done')
        self.api.assert_not_called()
        book=load_workbook(self.workspace/'较大.xlsx',read_only=True)
        try:
            self.assertEqual(list(book.active.values),[('区号','读值'),('071',12),('001',8)])
        finally:book.close()
