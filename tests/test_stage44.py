"""Bounded search, artifact type checks and end-to-end interrupted Smart writes."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import random
import constraints44 as c
import preflight44 as pre
from center_core import Controller,details
from office_tools import prepare_document,create_document
from operations41 import collect
from planning import dumps

ROWS=[['编号','成本','得分','组','开始','结束'],
      ['甲','0.1','5','东','08:00','09:00'],
      ['乙','0.2','6','西','09:05','10:00'],
      ['丙','0.2','6','东','09:05','09:50'],
      ['丁','0.5','7','北','09:04','09:50']]
SPEC=dict(id='编号',take=2,bounds=[['成本','<=','0.3']],order=[['得分','max'],['成本','min']])


class Search(TestCase):
    def test_arithmetic_hints(self):
        raw='原有13件，补入2件。起初有40卷，用去5卷。'
        data=collect('余额',[dict(op='read',path='进货单.txt',data=dict(text=raw))])
        hints=c.arithmetic('余额',data)
        self.assertIn('=15',hints[0])
        self.assertIn('=35',hints[1])
        self.assertFalse(c.arithmetic('哪种颜色',data))
        data=collect('页数',[dict(op='read',path='记录.txt',data=dict(text='双面排版，每面有3个位置，13页待印。'))])
        self.assertIn('3张，余5个',c.arithmetic('页数',data)[0])

    def test_bound_on_missing_width(self):
        rows=[['姓名','宽厘米'],['松',33],['枫','未知']]
        data=collect('材料',[dict(op='read',path='单.xlsx',data=dict(sheets=[dict(rows=rows)])),
                            dict(op='read',path='要求.txt',data=dict(text='并排，宽度为58厘米。'))])
        self.assertIn('最多25厘米',c.arithmetic('材料',data)[0])
    def test_literal_constraints(self):
        goal='为会议挑选两场，组必须不同，成本合计不超过0.3，间隔至少5分钟，选择得分合计最高的。'
        book=collect(goal,[dict(op='read',path='场次.xlsx',data=dict(sheets=[dict(rows=ROWS)]))])
        self.assertIn('甲、乙',c.inferred(goal,book))
        self.assertIn('约束的组合为0',c.inferred(goal.replace('5分钟','6分钟'),book))
        self.assertEqual(c.inferred(goal.replace('两场','一些场次'),book),'')

    def test_negation(self):
        from scope41 import read_guard
        for q in ('只比价格，哪个划算？不下单。','能覆盖全幅的尺寸有哪张？只选，不采购。'):
            self.assertTrue(read_guard(q).startswith('只读'))
        for extra in ('给我下单','再上传','另存为结果.txt','再覆盖原表','删除原文'):
            self.assertIsNone(read_guard('只比价格，哪个划算？不下单。'+extra))
        self.assertIsNone(read_guard('请覆盖全部文件，尺寸哪种好？只选。'))

    def test_mixed_separators(self):
        from reason41 import Request
        from quality42 import check_delivery
        req=Request('每条一行，格式「来源｜原值→新值」。','例子.md','.md',False)
        check_delivery(req,'甲｜上→下')
        for s in ['甲→上｜下','甲｜→下','甲｜上→下\n乙']:
            with self.assertRaises(ValueError):check_delivery(req,s)

    def test_verbatim(self):
        from reason41 import Request,authorize_content
        q='根据材料概括变化，不要照抄旧数据。'
        book=collect(q,[dict(op='read',path='例子.txt',data=dict(text='本期未发生变化。'))])
        self.assertEqual(authorize_content(Request(q,'总结.txt','.txt',False),'本期变化共0项。',book,[]),'本期变化共0项。')
        with self.assertRaises(ValueError):authorize_content(Request('照抄材料。','总结.txt','.txt',False),'本期变化共0项。',book,[])

    def test_natural_full_match_only(self):
        goal='从表中选出两项，组不同，成本合计不超过0.3，先求得分最高，再选成本最低。'
        book=collect(goal,[dict(op='read',path='候选.xlsx',data=dict(sheets=[dict(rows=ROWS)]))])
        self.assertIn('甲、乙',c.exact(goal,book,'')[1])
        self.assertIsNone(c.exact(goal[:-1]+'，排除乙。',book,''))
        self.assertIsNone(c.exact(goal,book,'.txt'))
        self.assertIsNone(c.exact(goal.replace('先求','再选'),book,''))

    def test_ties(self):
        r=c.solve(ROWS,SPEC)
        self.assertEqual((r.checked,r.feasible,r.winners),(6,2,2))
        self.assertEqual(r.sample,(('甲','乙'),('甲','丙')))
        self.assertEqual(r.totals[0],{'成本':'0.3','得分':'11'})

    def test_conjunction(self):
        r=c.solve(ROWS,dict(SPEC,different=['组'],must=['甲'],window=['开始','结束',5]))
        self.assertEqual(r.sample,(('甲','乙'),))
        for extra in (dict(skip=['甲']),dict(conflict=[['甲','乙'],['甲','丙']]),
                      dict(window=['开始','结束',6]),dict(bounds=[['成本','<',0.3]])):
            self.assertEqual(c.solve(ROWS,dict(SPEC,**extra)).feasible,0)

    def test_priority(self):
        self.assertEqual(c.solve(ROWS,dict(SPEC,bounds=[],where=[['组','东']])).sample,(('甲','丙'),))
        r=c.solve(ROWS,dict(SPEC,bounds=[],window=['开始','结束',0]))
        self.assertEqual(r.sample,(('甲','丁'),))

    def test_domain(self):
        for extra in [dict(id='不存在'),dict(take=True),dict(take=0),dict(must=['甲'],skip=['甲']),
                      dict(skip=['无']),dict(conflict=[['甲','甲']]),dict(bounds=[['成本','<','1e8']]),
                      dict(where=['甲']),dict(order=[['成本','desc']]),dict(tool='write')]:
            with self.assertRaises(ValueError):c.solve(ROWS,dict(SPEC,**extra))
        with self.assertRaises(ValueError):c.solve(ROWS+[ROWS[1]],SPEC)
        with self.assertRaises(ValueError):c.solve([['id','v']]+[[str(i),0] for i in range(20)],dict(id='id',take=10))

    def test_only_six_witnesses(self):
        r=c.solve([['id','v']]+[[str(i),0] for i in range(10)],dict(id='id',take=2))
        self.assertEqual((r.winners,len(r.sample)),(45,6))

    def test_independent_binary_mask_oracle(self):
        rng=random.Random(830)
        for _ in range(300):
            data=[[str(i),rng.randint(1,9),rng.randint(-5,12),rng.randrange(4)] for i in range(8)]
            valid=[]
            for mask in range(256):
                chosen=[r for i,r in enumerate(data) if mask>>i&1]
                if len(chosen)!=3 or len({r[3] for r in chosen})<3 or mask&3==3:continue
                total=sum(r[1] for r in chosen)
                if total<=15:valid.append(((-sum(r[2] for r in chosen),total),tuple(r[0] for r in chosen)))
            best=min(valid)[0] if valid else None
            winners={x for rank,x in valid if rank==best}
            r=c.solve([['编号','成本','得分','组']]+data,dict(SPEC,take=3,bounds=[['成本','<=',15]],different=['组'],conflict=[['0','1']]))
            self.assertEqual((r.checked,r.feasible,r.winners),(56,len(valid),len(winners)))
            self.assertTrue(set(r.sample)<=winners)

    def test_suggestion_cannot_grant_authority(self):
        goal='选出2项，成本合计不超过0.3，优先得分最高、成本最低。'
        book=collect(goal,[dict(op='read',path='候选.xlsx',data=dict(sheets=[dict(rows=ROWS)]))])
        self.assertIn('甲、乙',c.suggestion(goal,book,'PICK '+dumps(SPEC)))
        for bad in (dict(take=4),dict(bounds=[['成本','<',1]]),dict(must=['乙']),dict(write='新.txt')):
            self.assertEqual(c.suggestion(goal,book,'PICK '+dumps(dict(SPEC,**bad))),'')
        with self.assertRaises(c.NeedsInput):c.exact('组合核算 {"take":2,"take":1}',book,'')

    def test_cell_types(self):
        a=dumps([['编号','数量'],['007',1]])
        blob=prepare_document(Path('结果.xlsx'),a)
        self.assertTrue(pre.matches(blob,'.xlsx',a))
        self.assertFalse(pre.matches(blob,'.xlsx',a.replace(',1]',',"1"]')))
        self.assertFalse(pre.matches(blob,'.xlsx',a.replace('"007"','7')))

    def test_body(self):
        for k in ('.docx','.txt','.md'):
            blob=prepare_document(Path('结果.docx'),'甲\n乙') if k=='.docx' else '甲\n乙'.encode()
            self.assertTrue(pre.matches(blob,k,'甲\n乙'))
            self.assertFalse(pre.matches(blob,k,'甲乙'))


class Gate(TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)/'work'
        self.ctrl=Controller(self.root,Path(d.name)/'state',test=True)
        self.addCleanup(self.ctrl.close)
        self.w=self.ctrl.w
        self.src=self.root/'航班.txt'
        self.dest=self.root/'目的地.txt'

    def act(self,action,**rest):
        focus=[]
        self.ctrl.perform(dict(action=action,**rest),focus.append)
        return details(self.w,focus[-1])

    def interrupt(self):
        self.src.write_text('早班去香港，晚班去深圳。',encoding='utf8')
        item=self.act('ask',text='根据材料把早班目的地整理进「目的地.txt」。')
        n=item['id']
        with patch('reason41.infer',side_effect=['NEED 地点','香港','香港']),patch.object(self.w,'write',side_effect=KeyboardInterrupt):
            paused=self.act('approve',id=n,ticket=item['ticket'])
        self.assertEqual(paused['state'],'paused',paused.get('error'))
        self.assertIn('preflight44',self.w.milestones(n)[3]['result'])
        self.assertFalse(self.dest.exists())
        return n

    def test_resume(self):
        n=self.interrupt()
        self.w.resume(n)
        self.assertEqual(self.w.job(n)['status'],'done',self.w.job(n)['error'])
        self.assertEqual(self.dest.read_text('utf8'),'香港')

    def test_approval_missing(self):
        n=self.interrupt()
        with self.w.db:self.w.db.execute('delete from center_reviews where job=?',(n,))
        self.w.resume(n)
        self.assertIn('批准',self.w.job(n)['error'])
        self.assertFalse(self.dest.exists())

    def test_replaced_intent(self):
        n=self.interrupt()
        other='深圳'.encode()
        with self.w.db:self.w.db.execute("update milestones set draft=?,fingerprint=? where job=? and state='intent'",
                                         (other,sha256(other).hexdigest(),n))
        self.w.resume(n)
        self.assertIn('待写内容',self.w.job(n)['error'])
        self.assertFalse(self.dest.exists())

    def test_replaced_source(self):
        n=self.interrupt()
        self.src.write_text('早班取消。',encoding='utf8')
        self.w.resume(n)
        self.assertIn('源文件已改变',self.w.job(n)['error'])
        self.assertFalse(self.dest.exists())

    def test_collision(self):
        n=self.interrupt()
        self.dest.write_text('独立文件',encoding='utf8')
        self.w.resume(n)
        self.assertIn('文件被修改',self.w.job(n)['error'])
        self.assertEqual(self.dest.read_text('utf8'),'独立文件')

    def test_evidence_drift(self):
        n=self.interrupt()
        with self.w.db:self.w.db.execute("update milestones set result=? where job=? and seq=1",(dumps(dict(text='早班取消')),n))
        self.w.resume(n)
        self.assertIn('材料与复核时不一致',self.w.job(n)['error'])
        self.assertFalse(self.dest.exists())

    def test_readonly_smart(self):
        create_document(self.root/'候选.xlsx',dumps(ROWS))
        with patch('reason41.infer',side_effect=AssertionError):
            result=self.act('ask',text='组合核算 '+dumps(SPEC))
        self.assertEqual(result['state'],'done',result['error'])
        self.assertIn('甲、乙',result['answer'])
        self.assertEqual(len(list(self.root.iterdir())),1)

    def test_named_brief(self):
        self.src.write_text('航班抵达后请到二楼。',encoding='utf8')
        prompt='给到达厅留一条能直接贴的「新提示.txt」，用视觉确认保存按钮。'
        from binding61 import NeedSources
        with patch('workspace40.digest',side_effect=AssertionError),self.assertRaises(NeedSources):
            self.act('ask',text=prompt)
        for q in ('请新建「交接.xlsx」，按照原表顺序填写。','根据工作区材料，'+prompt):
            row=self.act('ask',text=q)
            job=self.w.job(row['id'])
            self.assertEqual(list(job['sources']),[self.src.name])
            self.assertEqual(row['review'],'pending')
            self.assertEqual(job['steps'][-2]['visual'],'视觉' in q)
        self.assertEqual(list(self.root.iterdir()),[self.src])

    def test_visual_revocation(self):
        self.src.write_text('航班目的地为香港。',encoding='utf8')
        row=self.act('ask',text='根据材料，把目的地写进「目的地.txt」，请视觉确认保存按钮。')
        n=row['id']
        def revoked(*args,**kwargs):
            with self.w.db:self.w.db.execute('delete from center_reviews where job=?',(n,))
            return dict(fixture=True)
        with patch('grounding.confirm_new_document',side_effect=revoked) as preview,patch('reason41.infer',side_effect=['NEED 地点','香港','香港']):
            self.act('approve',id=n,ticket=row['ticket'])
        self.assertTrue(preview.called)
        self.assertIn('批准',self.w.job(n)['error'])
        self.assertFalse(self.dest.exists())

    def test_invalid_contract(self):
        create_document(self.root/'候选.xlsx',dumps(ROWS))
        with patch('reason41.infer',side_effect=AssertionError):
            item=self.act('ask',text='组合核算 '+dumps(dict(SPEC,take=0)))
            self.assertEqual(item['state'],'paused',item['error'])
        self.assertFalse(self.dest.exists())
