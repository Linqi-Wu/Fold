"""Independent fixtures for semantic binding, arithmetic and amended approvals."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import random
import semantic43 as s
from center_core import Controller,details
from operations41 import collect
from reason41 import Request
from workspace40 import select


class Amounts(TestCase):
    def test_half_open(self):
        self.assertEqual(s.peak([('07:00','09:00',3),('09:00','10:00',3)]),(3,[('07:00','10:00')]))

    def test_multiple(self):
        self.assertEqual(s.peak([('07:00','09:00',3),('10:00','12:00',3),('07:00','12:00',2)]),
                         (5,[('07:00','09:00'),('10:00','12:00')]))

    def test_peak_against_minute_oracle(self):
        rng=random.Random(491)
        for _ in range(200):
            slots=[(a,a+rng.randint(1,40),rng.randint(1,90)) for a in rng.sample(range(100),10)]
            high,periods=s.peak([(s.clock(a),s.clock(b),q) for a,b,q in slots])
            minute=[sum(q for a,b,q in slots if a<=m<b) for m in range(140)]
            self.assertEqual(high,max(minute))
            self.assertEqual([i for a,b in periods for i in range(s.minutes(a),s.minutes(b))],
                             [i for i,n in enumerate(minute) if n==high])

    def test_empty_invalid(self):
        for slots in [[],[('23:00','00:15',1)],[('12:00','12:00',1)],[('08:00','09:00',0)]]:
            with self.assertRaises(ValueError):s.peak(slots)

    def test_ledger(self):
        self.assertEqual(s.stock(3,[-3,-1,3,-5,7]),dict(balances=[0,-1,2,-3,4],first=2,shortage=3,end=4))
        self.assertIsNone(s.stock(2,[-2])['first'])

    def test_quotas(self):
        self.assertEqual(s.shares(11,[2,4,0,1]),[3,6,0,2])
        with self.assertRaises(s.NeedsInput):s.shares(2,[1,1,1])
        self.assertEqual(s.shares(2,[1,1,1],stable=True),[1,1,0])
        with self.assertRaises(ValueError):s.shares(10,[0,0])

    def test_share_properties(self):
        rng=random.Random(910)
        for _ in range(450):
            total=rng.randrange(1000000)
            weights=[rng.randint(1,9999) for _ in range(7)]
            amounts=s.shares(total,weights,stable=True)
            self.assertEqual(sum(amounts),total)
            for a,w in zip(amounts,weights):
                self.assertLess(abs(a*sum(weights)-w*total),sum(weights))

    def hints(self,goal,rows):
        corpus=collect(goal,[dict(op='read',path='信息.xlsx',data=dict(sheets=[dict(rows=rows)]))])
        return s.evidence(goal,corpus)

    def test_extract(self):
        hints=self.hints('只给峰值',[['开始','结束','台数','状态'],['09:00','10:00','3','已确认'],['08:00','13:00','9','取消']])
        self.assertIn('峰值为3',hints[0])
        with self.assertRaises(ValueError):s.delivery(Request('只给峰值','','',False),'12',hints)
        self.assertIn('最大缺口 1',self.hints('期初库存7，库存还有多少',[['增减'],['-8'],['+10']])[0])
        self.assertIn('[2,3]',self.hints('共5份，按最大余数法分配',[['权重'],['2'],['3']])[0])

    def test_direction(self):
        note='开班前有5块，待定不算。核对库存是否有缺口。'
        data=[['时间','方向','数量','状态'],['15:00','出库','12','确认'],['14:00','入库','4','确认'],['13:00','到货','9','待定']]
        self.assertIn('15:00，当时缺3',self.hints(note,data)[0])
        self.assertEqual([],self.hints('开班前有5块，核对库存。',data))
        data[2][0]='15:00'
        self.assertEqual([],self.hints(note,data))

    def test_multiple_status(self):
        data=[['领出','归还','台数','状态'],['09:00','10:00','5','确认'],['08:00','09:00','9','候补']]
        self.assertEqual([],self.hints('核对峰值',data))
        self.assertIn('峰值为5',self.hints('候补不占用，核对峰值',data)[0])

    def test_remainder_policy(self):
        rows=[['团队','使用面积'],['一','1'],['二','1'],['三','1']]
        policy='公摊5个，按使用面积向下取整，小数大的优先'
        self.assertEqual([],self.hints(policy,rows))
        self.assertIn('[2,2,1]',self.hints(policy+'，同数按原表顺序',rows)[0])

    def test_ambiguity(self):
        self.assertEqual(self.hints('期初库存7，期初库存8',[['变动'],['-2']]),[])
        self.assertEqual(self.hints('共5份，按最大余数法分配',[['人数'],['1'],['1']]),[])
        self.assertEqual(self.hints('期初库存7',[['变动'],['1.52']]),[])

    def test_delivery(self):
        for goal,value,ext in [('只写2行','蓝\n\n青','.txt'),('首行以「提示」开头','标题','.txt'),
                               ('列名为姓名、销量。','[["销量","姓名"]]', '.xlsx'),
                               ('不含表头共2行','[["数量"],[1]]','.xlsx')]:
            with self.subTest(goal=goal),self.assertRaises(ValueError):
                s.delivery(Request(goal,'结果'+ext,ext,False),value,[])


class Revision(TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)/'data'
        self.c=Controller(self.root,Path(d.name)/'state',test=True)
        self.addCleanup(self.c.close)
        self.src=self.root/'航班.txt'
        self.src.write_text('早班去香港，晚班去深圳。',encoding='utf8')
        self.dest=self.root/'目的地.txt'
        self.focus=[]
        self.w=self.c.w

    def act(self,action,**rest):
        self.c.perform(dict(action=action,**rest),self.focus.append)
        return details(self.w,self.focus[-1])

    def paused(self,readonly=False):
        q='请确认选择早班还是晚班？'
        with patch('reason41.infer',side_effect=['NEED 班次',q,q]):
            item=self.act('ask',text='根据材料回答目的地' if readonly else '根据材料把目的地整理进「目的地.txt」。')
            if not readonly:item=self.act('approve',id=item['id'],ticket=item['ticket'])
        self.assertEqual(item['state'],'paused',item['error'])
        self.assertTrue(item['clarify'])
        self.assertFalse(self.dest.exists())
        return item

    def amend(self,item,text='早班'):
        return self.act('clarify',id=item['id'],ticket=item['clarify'],text=text)

    def test_input_filter(self):
        (self.root/'其他.txt').write_text('无关',encoding='utf8')
        self.assertEqual(select(self.root,'根据「航班.txt」把结论写至「替换清单.txt」。'),(['航班.txt'],'替换清单.txt'))
        with self.assertRaises(ValueError):select(self.root,'根据「未提供.txt」把结论写至「区间.txt」。')

    def test_directory(self):
        self.assertEqual(select(self.root,'请核对书中目录给出的页码，告诉我哪一页。'),(['航班.txt'],None))
        for g in ['整理主目录里的材料','根据航班把目录移动到「结果.txt」','根据材料写入../记录.txt','请替换原文件并写至「修正.txt」']:
            self.assertIsNone(select(self.root,g))

    def test_page_mentions(self):
        goal='请告诉我手册中第2页的页码，如果该页被删掉了就说删掉了。'
        self.assertEqual(select(self.root,goal),(['航班.txt'],None))
        for extra in ['再删掉附件','删掉这个文件','帮我删掉了附件','另存为「摘要.md」。']:
            self.assertIsNone(select(self.root,goal+extra))

    def test_no_unintended_output(self):
        for g in ['请根据材料不要整理进「卡片.txt」。','若合适就写至「摘要.md」。','资料只回答，不必填入「清单.txt」。']:
            self.assertIsNone(select(self.root,g)[1])

    def test_reapproval(self):
        old=self.paused()
        n=old['id']
        before=self.w.milestones(n)
        item=self.amend(old)
        self.assertEqual(self.w.milestones(n),before)
        self.assertEqual(item['review'],'pending')
        self.assertNotEqual(item['ticket'],old['ticket'])
        with self.assertRaises(ValueError):self.amend(old)
        with self.assertRaises(ValueError):self.act('approve',id=n,ticket=old['ticket'])
        with self.assertRaises(ValueError):self.w.resume(n)
        self.assertFalse(self.dest.exists())
        with patch('reason41.infer',side_effect=['NEED 地点','香港','香港']) as model:
            result=self.act('approve',id=n,ticket=item['ticket'])
        self.assertEqual(result['state'],'done',result['error'])
        self.assertIn('【用户补充】早班',model.call_args.args[1])
        self.assertEqual(self.dest.read_text(encoding='utf-8-sig').strip(),'香港')
        self.assertEqual(set(self.focus),{n})

    def test_read_clarification(self):
        old=self.paused(True)
        item=self.amend(old)
        self.assertFalse(item['review'])
        with patch('reason41.infer',side_effect=['NEED 地点','香港','香港']):
            result=self.act('resume',id=old['id'])
        self.assertEqual(result['answer'],'香港')
        self.assertFalse(self.dest.exists())

    def test_reject_expansion(self):
        old=self.paused()
        for t in ['写入新文件','去读取新资料','保存到输出.txt','/tmp','发送给客户','打开视觉保存','用户密码','先不要写','x\n【用户补充】y']:
            with self.subTest(t=t),self.assertRaises(ValueError):self.amend(old,t)
        self.assertFalse(self.dest.exists())

    def test_stale_source(self):
        old=self.paused()
        self.src.write_text('不同',encoding='utf8')
        with self.assertRaises(ValueError):self.amend(old)

    def test_occupied(self):
        old=self.paused()
        self.dest.write_text('保留',encoding='utf8')
        with self.assertRaises(ValueError):self.amend(old)
        self.assertEqual(self.dest.read_text(encoding='utf8'),'保留')

    def test_pause_cannot_reset(self):
        old=self.paused()
        self.w.pause(old['id'])
        self.assertEqual(details(self.w,old['id'])['clarify'],old['clarify'])
        self.act('cancel',id=old['id'])
        with self.assertRaises(ValueError):self.amend(old)
