"""Property tests use unrelated synthetic examples and independent brute-force oracles."""
from decimal import Decimal
from itertools import product
from random import Random
from unittest import TestCase

from operations41 import collect,exact
from proof43 import fewest,fit_percent,increment
from quality42 import NeedsInput
from reason41 import validate_sheet


class Operators(TestCase):
    def test_bounded_oracle(self):
        rng=Random(801)
        for _ in range(400):
            vals=rng.sample(range(1,25),4)
            counts=[rng.randrange(6) for _ in vals]
            target=rng.randrange(1,80)
            possible=[sum(v) for v in product(*(range(n+1) for n in counts)) if sum(q*p for q,p in zip(v,vals))==target]
            found=fewest(target,vals,counts)
            if possible:
                self.assertEqual(sum(found),min(possible))
                self.assertTrue(all(a<=b for a,b in zip(found,counts)))
                self.assertEqual(sum(q*p for q,p in zip(found,vals)),target)
            else:self.assertIsNone(found)

    def test_reject_bounds(self):
        for args in [(3,[1,1],[1,2]),(0,[1],[2]),(8,[2],[-1]),(31000,[10],[1]),(8,[True],[2])]:
            with self.assertRaises(ValueError):fewest(*args)

    def test_percentage_oracle(self):
        rng=Random(30)
        for _ in range(500):
            w,h=rng.randrange(100,1000),rng.randrange(100,1000)
            x,y=rng.randrange(20,w),rng.randrange(20,h)
            p,a,b=fit_percent(w,h,x,y)
            self.assertEqual(p,max(k for k in range(1,101) if w*k<=x*100 and h*k<=y*100))
            self.assertEqual((a,b),(Decimal(w*p)/100,Decimal(h*p)/100))

    def test_increment_oracle(self):
        for n in (8,12,27):
            for start in range(n):
                for step in range(n):
                    self.assertEqual(increment(start,(start+step)%n,n),step)
        for bad in [(-1,3,10),(4,10,10),(1,1,1)]:
            with self.assertRaises(ValueError):increment(*bad)

    def solve(self,goal,rows=None,note=None,ext=''):
        data=[]
        if rows:data.append(dict(path='用量.xlsx',op='read',data=dict(sheets=[dict(rows=rows)])))
        if note:data.append(dict(path='说明.txt',op='read',data=dict(text=note)))
        return exact(goal,collect(goal,data),ext)

    def test_select(self):
        rows=[['面额','可用数量','已用数量'],['9','1','8'],['6','2','2'],['1','6','3']]
        task='如何凑齐12元，张数最少？'
        self.assertEqual(self.solve(task,rows),('bounded-sum','6元×2张，共12元，最少2张。'))
        self.assertIsNone(self.solve(task+'优先使用大额。',rows))
        self.assertIsNone(self.solve(task,rows,'单笔另有使用限制。'))
        self.assertIn('无法',self.solve(task.replace('12','31'),rows)[1])

    def test_fit(self):
        note='图案宽360毫米、高180毫米。画布宽320毫米，高123毫米。'
        goal='必须保持原比例，禁止旋转。最大整数百分比和相应宽高是多少？'
        self.assertEqual(self.solve(goal,note=note),('uniform-scale','最大整数缩放比例为68%，宽244.8毫米，高122.4毫米。'))
        self.assertIsNone(self.solve(goal,note=note.replace('画布','留白后画布')))
        self.assertIsNone(self.solve(goal.replace('禁止','可以'),note=note))
        self.assertIsNone(self.solve(goal,note=note.replace('360','3.60')))

    def test_meters(self):
        rows=[['机台','前次读数','本次读数','状态'],['北','81','3','有效'],['北','81','16','作废'],['南','22','23','有效']]
        note='从89后回到0，最多回绕一次。本次小于前次才回绕。只取有效记录。'
        goal='按南、北的顺序计算读数差，表头为“机台”和“增量”。'
        self.assertEqual(self.solve(goal,rows,note,'.xlsx'),('counter-delta','[["机台","增量"],["南",1],["北",12]]'))
        self.assertIsNone(self.solve(goal,rows,note.replace('一次','两次'),'.xlsx'))
        self.assertIsNone(self.solve(goal+'另加合计。',rows,note,'.xlsx'))
        with self.assertRaises(NeedsInput):self.solve(goal,rows+[rows[1]],note,'.xlsx')
        with self.assertRaises(NeedsInput):self.solve(goal,[rows[0],rows[2]],note,'.xlsx')

    def test_invalid_json_help(self):
        with self.assertRaisesRegex(ValueError,'表格数据格式不完整'):validate_sheet('[[坏数据]]')
