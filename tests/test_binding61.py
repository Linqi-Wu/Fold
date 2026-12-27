"""Public in-memory tests for binding and draft correlation."""
import unittest
from binding61 import initial, direct_inputs, NeedSources, picker_event


class Binding(unittest.TestCase):
    def test_stems_do_not_bind(self):
        self.assertIsNone(direct_inputs('Do the north and east paths meet?'))

    def test_question(self):
        self.assertEqual(initial('请帮我摘录说明书里的第十五页。'),('single',None))
        self.assertEqual(initial('请告诉我指南第 8 页的内容。'),('single',None))
        self.assertEqual(direct_inputs('What is the total in cards.txt?')[:2], (['cards.txt'], []))

    def test_two_names(self):
        self.assertEqual(direct_inputs('读取「夏至.txt」和「冬至.md」')[0], ['夏至.txt','冬至.md'])

    def test_mixed_order(self):
        names,targets,masked=direct_inputs('Compare west.txt and "North Hill.md" and east.txt.')
        self.assertEqual(names,['west.txt','North Hill.md','east.txt'])
        self.assertEqual(targets,[])
        self.assertNotIn('west',masked)
        self.assertNotIn('North',masked)

    def test_space(self):
        self.assertRaises(NeedSources,direct_inputs,'Read Old Trip.txt')

    def test_no_path_resolution(self):
        for word in ('../Map.txt',r'C:\Tmp\Map.txt','https://site.invalid/a.txt',r'\\host\share\Map.txt'):
            self.assertIsNone(direct_inputs('Read '+word))

    def test_bad_quote(self):
        self.assertRaises(NeedSources,direct_inputs,'读一下“西.txt」')

    def test_no_alias(self):
        self.assertRaises(NeedSources,direct_inputs,'Compare North.txt and "NORTH.txt"')

    def test_device_names(self):
        self.assertRaises(NeedSources,direct_inputs,'Read "nul.txt"')

    def test_too_many(self):
        self.assertRaises(NeedSources,direct_inputs,'Read '+' and '.join('file%d.md'%n for n in range(7)))

    def test_outputs(self):
        for task in ('根据「原文.md」新建「副本.txt」。','Read "Start.txt" and save as "End.md".',
                     '提取「总结.txt」的原文行，导出「新.txt」'):
            self.assertIsNone(direct_inputs(task))

    def test_access_limit(self):
        for task in ('禁止查阅「水池.txt」。','Do not read West.txt.','Read "One.txt" and avoid reading "Two.txt".'):
            self.assertRaises(NeedSources,initial,task)
            self.assertIsNone(direct_inputs(task))

    def test_permission_before_recovery(self):
        for task in ('Read “List.txt”, summarize the dates after my approval.',
                     'Read “List.txt”, but wait for me to confirm.'):
            self.assertRaises(NeedSources,initial,task)

    def test_picker_recovery(self):
        self.assertEqual(initial('Read “List.txt”, summarize the dates.'),
                         ('attached',('summarize the dates.',['List.txt'])))

    def test_creation_is_not_reading(self):
        self.assertEqual(initial('请写一篇关于材料科学的短文'),('chat',None))

    def test_reserved_commands(self):
        for task in ('下载并替换原稿','提交改动','删除原件','运行脚本','Upload and send it.'):
            self.assertEqual(initial(task),('auto',None))

    def test_picker_correlation(self):
        msg=dict(action='ask',request61=9,thread47='a'*32,text='draft',goal='something',files=['work.txt'])
        self.assertEqual(picker_event(NeedSources('details'),msg),
                         dict(pick61=True,request61=9,thread47='a'*32))
        self.assertNotIn('pick61',msg)

    def test_bad_serial(self):
        for serial in (True,False,1.0,0,-1,'1',2**53,None):
            self.assertFalse(picker_event(NeedSources(),dict(action='ask',request61=serial)))

    def test_editable_error_correlates_only_to_the_current_plain_request(self):
        from binding61 import EditAgreement
        msg=dict(action='ask',mode='smart',request61=13,thread47='a'*32,text='private draft')
        exc=EditAgreement('details')
        self.assertEqual(picker_event(exc,msg),dict(editAgreement=True,request61=13,thread47='a'*32))
        for delta in (dict(action='open'),dict(mode='chat'),dict(attachments=[]),dict(once48='once'),
                      dict(origin47=2),dict(temporary47=True),dict(reuse59='last'),dict(thread47=' '),
                      dict(request61=True),dict(request61=0),dict(request61=2**53)):
            self.assertEqual(picker_event(exc,dict(msg,**delta)),{})
        self.assertFalse(picker_event(ValueError('details'),msg))
        self.assertFalse(picker_event(exc,None))

    def test_bad_thread(self):
        for value in ('a'*31, 'a'*33,'A'*32,0,True,None,'work.txt'):
            self.assertFalse(picker_event(NeedSources(),dict(action='ask',request61=1,thread47=value)))

    def test_ineligible(self):
        msg=dict(action='ask',request61=3)
        for extra in (dict(action='reset'),dict(mode='chat'),dict(attachments=[]),dict(temporary47=True),
                      dict(once48='one'),dict(mode='office')):
            self.assertFalse(picker_event(NeedSources(),dict(msg,**extra)))
        self.assertFalse(picker_event(ValueError(),msg))
        self.assertFalse(picker_event(NeedSources(),None))
        self.assertEqual(picker_event(NeedSources(),msg),dict(pick61=True,request61=3,thread47=''))
