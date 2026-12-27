"""Controller-level acceptance for the verified workspace loop on Windows."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from openpyxl import load_workbook
import qwen
from center_core import Controller, details, row_state
from planning import dumps
from office_tools import create_document
import reason41


class Execution55(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'docs'
        self.root.mkdir()
        self.c=Controller(self.root,self.root.parent/'state',test=True)
        self.addCleanup(self.c.close)
        self.w=self.c.w
        fake=patch.object(qwen,'profile',dict(mode='gguf',context=65536))
        fake.start()
        self.addCleanup(fake.stop)

    def submit(self,goal):
        ids=[]
        self.c.perform(dict(action='ask',mode='smart',text=goal,preview=True),ids.append)
        n,=ids
        state=row_state(self.w,n)
        self.assertEqual(state['review'],'pending',state)
        return n,state['ticket']

    def accept(self,n,ticket):
        self.c.perform(dict(action='approve',id=n,ticket=ticket),lambda _:None)
        return self.w.job(n)

    def sheet(self,goal,data,want):
        src=self.root/'交接.xlsx'
        create_document(src,dumps(data))
        digest=sha256(src.read_bytes()).hexdigest()
        out=self.root/'清点.xlsx'
        with patch.object(qwen,'api',side_effect=AssertionError('unneeded model request')) as model:
            n,ticket=self.submit(goal)
            self.assertFalse(out.exists())
            self.assertEqual(details(self.w,n)['validation55']['strategy'],'sheet')
            job=self.accept(n,ticket)
            self.assertEqual(job['status'],'done',job.get('error'))
            model.assert_not_called()
        status=details(self.w,n)
        self.assertEqual(status['validation55']['route'],'projection55')
        self.assertEqual({p.name for p in self.root.iterdir()},{src.name,out.name})
        self.assertEqual(sha256(src.read_bytes()).hexdigest(),digest)
        wb=load_workbook(BytesIO(out.read_bytes()),read_only=True,data_only=False)
        try:
            self.assertEqual([list(r) for r in wb.active.values],want)
        finally:
            wb.close()
        return n

    def test_approved_calculation_and_disk_readback(self):
        goal=('根据「交接.xlsx」，只保留「状态」为「确认」的记录，计算「时长」=「次数」×「分钟」，'
              '输出列为「组名」「时长」，按「时长」降序，生成「清点.xlsx」。')
        data=[['组名','状态','次数','分钟'],['甲','确认',3,1.5],['乙','撤回',9,9],['丙','确认',2,4]]
        n=self.sheet(goal,data,[['组名','时长'],['丙',8],['甲',4.5]])
        job=self.w.job(n)
        marks=self.w.milestones(n)
        marks[2]['result']['proof55']['rules']=200
        self.assertRaises(ValueError,reason41.verify_delivery,self.w,job,marks)

    def test_numeric_filter_and_group(self):
        goal=('根据「交接.xlsx」，筛选「件数」大于等于2的行，按「库区」分组，求「件数」合计为「总件数」，'
              '统计行数为「笔数」，输出列为「库区」「总件数」「笔数」，按「总件数」降序，生成「清点.xlsx」。')
        data=[['库区','件数'],['丙',2],['乙',1],['甲',8],['丙',3]]
        self.sheet(goal,data,[['库区','总件数','笔数'],['甲',8,1],['丙',5,2]])

    def test_bad_field_corrected_without_changing_scope(self):
        src=self.root/'入场.txt'
        src.write_text('入口：东站\n编号：A-710',encoding='utf8')
        goal='根据「入场.txt」，新建「通行.md」。只写一行，每行格式为「入口｜编号」。'
        n,token=self.submit(goal)
        with patch('reason41.infer',side_effect=['REF S1R1','北站｜A-710','北站｜A-710','东站｜A-710']) as api:
            job=self.accept(n,token)
        self.assertEqual(job['status'],'done',job.get('error'))
        self.assertEqual(api.call_count,4)
        self.assertNotIn('北站',api.call_args.args[1])
        self.assertTrue(details(self.w,n)['validation55']['revised'])
        self.assertEqual((self.root/'通行.md').read_text('utf8'),'东站｜A-710')
        self.assertEqual(details(self.w,n)['validation55']['fields'],2)

    def test_repair_cannot_change_input_or_write_stale_content(self):
        src=self.root/'货物.txt'
        src.write_text('地点：西区',encoding='utf8')
        n,token=self.submit('根据「货物.txt」，新建「核对.md」。正文必须包含「西区」。')
        replies=iter(['REF S1R1','地点未列','地点未列','西区'])
        def infer(*args,**kwargs):
            result=next(replies)
            if result=='西区':
                src.write_text('地点：北区',encoding='utf8')
            return result
        with patch('reason41.infer',side_effect=infer) as api:
            job=self.accept(n,token)
        self.assertEqual(api.call_count,4)
        self.assertNotEqual(job['status'],'done')
        self.assertFalse((self.root/'核对.md').exists())

    def test_contract_is_bound_to_initial_goal(self):
        from scope41 import check_plan
        (self.root/'凭单.txt').write_text('站台：八号',encoding='utf8')
        n,_=self.submit('根据「凭单.txt」，新建「记录.md」。正文不超过20字。')
        job=self.w.job(n)
        stage=next(s for s in job['steps'] if s['op']=='reason')
        self.assertTrue(stage['intent55']['checks'])
        stage['intent55']['checks'].clear()
        self.assertRaises(ValueError,check_plan,job)
