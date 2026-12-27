"""Independent non-blind fixtures for workspace planning, policy and calculation operators."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import calculations40 as ops
import evidence40
import workspace40
import qwen
from planning import valid_goal


class ContextTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        (self.root/'场次.txt').write_text('开场：08:45',encoding='utf8')
        config=patch.object(qwen,'profile',{'mode':'gguf'})
        config.start()
        self.addCleanup(config.stop)

    def test_scope(self):
        goal='按手头材料查一下开场时间，写成入场说明.md'
        selection=workspace40.select(self.root,goal)
        self.assertEqual(selection,(['场次.txt'],'入场说明.md'))
        steps,stamps=workspace40.plan(self.root,goal,selection)
        self.assertEqual([s['op'] for s in steps],['read','create','answer'])
        self.assertEqual(set(stamps),{'场次.txt'})
        self.assertFalse((self.root/'入场说明.md').exists())

    def test_explicit(self):
        self.assertIsNone(workspace40.select(self.root,'读取「场次.txt」的开场时间'))
        self.assertIsNone(workspace40.select(self.root,'如何统计文件数量'))
        self.assertIsNone(workspace40.select(self.root,'你会说什么语言'))
        self.assertIsNone(workspace40.select(self.root,'根据资料写到../越界.txt'))

    def test_guard(self):
        for goal in ['覆盖原表','删除文档','把材料上传','提交页面']:
            with self.assertRaises(ValueError):valid_goal(goal)
        valid_goal('请确认覆盖范围。')

    def test_negative(self):
        self.assertIsNone(workspace40.select(self.root,'结合资料不要写成结果.txt')[1])
        self.assertIsNone(workspace40.select(self.root,'若许可就生成位置.md')[1])

    def test_untrusted_api(self):
        with patch.object(qwen,'profile',{'mode':'api'}):
            self.assertIsNone(workspace40.select(self.root,'材料中开场时间'))

    def test_nested(self):
        d=self.root/'old'
        d.mkdir()
        (d/'other.txt').write_bytes(b'unrelated')
        self.assertEqual(workspace40.select(self.root,'结合文件核对时间')[0],['场次.txt'])

    def test_limit(self):
        for i in range(6):(self.root/f'{i}.txt').write_text(str(i))
        with self.assertRaises(ValueError):
            workspace40.select(self.root,'结合手头文件核对时间')

    def test_snapshot(self):
        goal='按资料写成清单.txt'
        choice=workspace40.select(self.root,goal)
        (self.root/'清单.txt').write_bytes(b'original')
        with self.assertRaises(ValueError):workspace40.plan(self.root,goal,choice)
        self.assertEqual((self.root/'清单.txt').read_bytes(),b'original')


class OperatorTests(unittest.TestCase):
    def test_filter(self):
        data=[[dict(rows=[['部','品种','数量'],['甲','伞','22'],['乙','伞','8'],['甲','帽','4']])]]
        self.assertIn('合计 30',ops.table('伞在甲、乙各有多少，给出合计',data,''))

    def test_order(self):
        data=[[dict(rows=[['编号','件数','时刻'],['007','2','11:00'],['008','2','9:30'],['009','3','19:00']])]]
        result=ops.table('件数降序，时刻升序，只留编号和件数',data,'.xlsx')
        self.assertEqual(json.loads(result),[['编号','件数'],['009',3],['008',2],['007',2]])

    def test_status(self):
        data=[[dict(rows=[['编码','状态'],['abc','已确认'],['def','已确认']])],
              [dict(rows=[['状态','编码'],['作废','abc'],['已确认','def']])]]
        result=ops.table('已确认的编码去重，多少条',data,'')
        self.assertIn('共 1',result)
        self.assertIn('def',result)
        self.assertNotIn('abc',result)

    def test_intersect(self):
        self.assertIn('14:10–14:50',ops.spans('14点到15点，至少40分钟',['14:00–14:50','14:10~15:30']))
        self.assertIn('没有',ops.spans('14点到15点，至少41分钟',['14:00–14:50','14:10~15:30']))

    def test_midnight(self):
        self.assertIn('次日 00:10',ops.relative_time('实际到达 23:40。过30分钟可操作'))

    def test_pdf(self):
        docs,_=evidence40.sources('核对时刻',[dict(op='read',path='b.pdf',data={'text':'15 \n分钟后给信号'})])
        self.assertIn('15 分钟',docs['b.pdf'])

    def test_comment(self):
        docs,_=evidence40.sources('查公告',[dict(op='web',path='a.html',data={'text':'公告\n总数21\n评论区\n另报100'})])
        self.assertNotIn('100',docs['a.html'])

    def test_date(self):
        self.assertIn('2028-01-01',ops.date_limit('登记日期：2025-12-31\n次月1日保留2年'))

    def test_labels(self):
        self.assertEqual(evidence40.labels('格式“工号：…”','工号 00035'),'工号：00035')
        with self.assertRaises(ValueError):evidence40.labels('格式“批号：…”','批号 A7\n批号 B9')

    def test_syntax(self):
        with self.assertRaises(ValueError):ops.number('=35')
        with self.assertRaises(ValueError):ops.number('nan')
        with self.assertRaises(ValueError):ops.table('数量合计',[[dict(rows=[['数量'],['=1']])]],'')


class TransferTests(unittest.TestCase):
    def test_wrap(self):
        docs,_=evidence40.sources('核对说明',[dict(op='read',path='m.pdf',data={'text':'说明：桥面施\n工。'})])
        self.assertEqual(evidence40.literal('只抄说明',docs['m.pdf']),'桥面施工')

    def test_cutover(self):
        text='08:20生效：集合改为09:50，闭馆13:40\n09:15生效：改为11:00'
        self.assertEqual(evidence40.as_of('截至08:50的有效集合时间',text),'集合改为09:50')

    def test_units(self):
        self.assertIsNone(evidence40.unit_check('是否一致',{'a':'15厘米','b':'150mm'}))
        self.assertIn('不一致',evidence40.unit_check('是否一致',{'a':'15厘米','b':'155mm'}))

    def test_before_after(self):
        self.assertEqual(evidence40.literal('先新后旧','原编号 N-33 改成新编号 Z-40'),'Z-40\nN-33')

    def test_echo(self):
        def write(text):
            proposal=dict(answer=text,quotes=['杭州'],math=[])
            with patch('planning.completion',return_value=proposal):
                return evidence40.verified_answer('请只写当天的出发时间以及离开地点',{'记录':'地点杭州'},[],'.txt',True)
        with self.assertRaises(ValueError):write('请只写当天的出发时间以及离开地点')
        with self.assertRaises(ValueError):write('联系人乙')
        self.assertEqual(write('杭州'),'杭州')

    def test_verified_calc(self):
        self.assertIn(26,evidence40.compute(['13+39=52','52/2=26'],'单价13、39，分为2份'))
        for expr in [['7+3=10'],['13*3=25'],['13/0=9'],['13*3+1=40'],['abc()=1']]:
            with self.assertRaises(ValueError):evidence40.compute(expr,'13和3')

    def test_repair(self):
        drafts=[dict(answer='单价18',quotes=[q],math=[]) for q in ['单价99','单价18']]
        with patch('planning.completion',side_effect=drafts) as api:
            self.assertEqual(evidence40.verified_answer('核对本期报价',{'回单':'单价18'},[],'',False),'单价18')
            self.assertEqual(api.call_count,2)

    def test_project_before_model(self):
        sheet=[['项目','是否授权'],['发布日','公开'],['成本','内部']]
        result=evidence40.public_only('核实可公开字段',[[dict(rows=sheet)]])
        self.assertEqual(result[0][0]['rows'],sheet[:2])

    def test_quotes_and_formulas(self):
        for obj in [dict(answer=[['地区'],['=12']],quotes=['大连'],math=[]),
                    dict(answer=[['地区'],['上海']],quotes=['大连'],math=[])]:
            with patch('planning.completion',return_value=obj):
                with self.assertRaises(ValueError):
                    evidence40.verified_answer('仅写地区',{'材料':'地区 大连'},[],'.xlsx',True)

    def test_extract_name(self):
        self.assertEqual(workspace40.TARGET.findall('做成报告.md：按日期排列'),['报告.md'])

    def test_structured_round_trip(self):
        # Use the real planning.completion boundary, including JSON deserialization.
        answer=dict(answer='取样 17 份',quotes=['取样'],math=['10+7=17'])
        def respond(route,payload):
            self.assertEqual(payload['response_format'],{'type':'json_object'})
            return dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(answer)))])
        with patch.object(qwen,'api',side_effect=respond):
            self.assertEqual(evidence40.verified_answer('计算份数',{'台账':'取样先10份后7份'},[],'',False),'取样 17 份')

    def test_malformed_response_repair(self):
        good=json.dumps(dict(answer='东侧',quotes=['东侧'],math=[]))
        replies=[dict(choices=[dict(finish_reason='stop',message=dict(content=x))]) for x in ['{',good]]
        with patch.object(qwen,'api',side_effect=replies) as api:
            self.assertEqual(evidence40.verified_answer('查位置',{'资料':'东侧'},[],'',False),'东侧')
            self.assertEqual(api.call_count,2)


class PostEvaluationTests(unittest.TestCase):
    def test_available_with_exclusions(self):
        data=[['状态','数量'],['可用','9'],['待审核','11'],['已冻结','7']]
        self.assertEqual(ops.table('可用数量合计，已冻结的不算',[[dict(rows=data)]],''),'合计 9')
        self.assertEqual(ops.table('目前能领多少，给出合计，已冻结的不算',[[dict(rows=data)]],''),'合计 9')

    def test_median_and_strict_threshold(self):
        rows=[['编号','类型','耗时'],['A','常规','3'],['B','常规','9'],['C','预热','77']]
        answer=ops.table('预热剔掉，中位数必须低于6',[[dict(rows=rows)]],'')
        self.assertIn('中位数为 6。未达标',answer)
        answer=ops.table('预热剔掉，中位数不超过6',[[dict(rows=rows)]],'')
        self.assertIn('中位数为 6。达标',answer)

    def test_empty_group(self):
        rows=[['产地','状态','件数'],['北','完成','4'],['东','未到','8'],['南','完成','2']]
        value=ops.table('只看完成的，按南、东、北这个顺序汇总，空项写0，「产地」「完成件数」',[[dict(rows=rows)]],'.xlsx')
        self.assertEqual(json.loads(value),[['产地','完成件数'],['南',2],['东',0],['北',4]])

    def test_partial_ids(self):
        rows=[['原始代码','部门','其他'],['R-001','财务','内部']]
        value=ops.table('按格式“代码末三位｜部门”输出',[[dict(rows=rows)]],'.txt')
        self.assertEqual(value,'001｜财务')
        with self.assertRaises(ValueError):ops.table('按格式“代码末五位｜部门”输出',[[dict(rows=rows)]],'.txt')

    def test_plain_save_as(self):
        self.assertEqual(workspace40.TARGET.findall('另存当班说明.txt。'),['当班说明.txt'])
        self.assertEqual(workspace40.TARGET.findall('另存为“库存.md”'),['库存.md'])
        self.assertTrue(workspace40.NEGATIVE.search('不要另存新的报告.txt'))

    def test_ignore_zero(self):
        rows=[['产品','借用数','已还'],['手套','4','4'],['推车','12','1']]
        self.assertEqual(json.loads(ops.table('借用数减去已还，两列「产品」「差额」',[[dict(rows=rows)]],'.xlsx')),
                         [['产品','差额'],['手套',0],['推车',11]])

    def test_cost(self):
        rows=[['份数','未税单价'],['3','1.25'],['4','2.5']]
        result=ops.table('本期含税总额',[[dict(rows=rows)]],'')
        self.assertIn('13.75',result)
        self.assertIn('未确认',result)

    def test_no_sum(self):
        rows=[['读数'],['2.57'],['5.47']]
        self.assertIsNone(ops.table('实际数值相差多少',[[dict(rows=rows)]],''))

    def test_two_points(self):
        rows=[['采样时刻','读数'],['12:25','50.9'],['13:35','60.2'],['13:52','98']]
        self.assertIn('差值 9.3',ops.table('12:25和13:35读数之差',[[dict(rows=rows)]],''))
        with self.assertRaises(ValueError):
            ops.table('12:25和13:10读数之差',[[dict(rows=rows)]],'')

    def test_custom_order(self):
        rows=[['站点','等级','编号','状态'],['法兰','甲','18','启用'],['铁塔','乙','19','启用'],['河畔','乙','20','停用']]
        self.assertEqual(ops.table('只列编号和站点，先乙后甲，停用不要抄',[[dict(rows=rows)]],'.md'),'19、铁塔\n18、法兰')

    def test_active_revisions(self):
        self.assertIsNone(evidence40.as_of('现在是07:35生效了吗','08:00生效：发车08:55'))

    def test_stop_permission(self):
        self.assertTrue(workspace40.NEGATIVE.search('不要把交接条写成单独文件'))
        self.assertIsNone(workspace40.NEGATIVE.search('别把撤销当成保存'))
        self.assertTrue(workspace40.ACTION.search('把记录发给同事'))
        self.assertFalse(workspace40.ACTION.search('本次发出数量'))
