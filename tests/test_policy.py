"""Offline checks for the local execution boundary. No applications opened."""
import unittest, tempfile, os, json
from pathlib import Path
from unittest.mock import patch
from agent import Agent, safe, read, listing, RUN
from evaluate import tasks, cases

class Boundaries(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(self.temp.cleanup)
        self.d=Path(self.temp.name).resolve()
        self.bot=Agent(self.d)
    def test_paths(self):
        for name in ['..\\user.txt','../bad.txt','ignore/../bad.txt','\\bad.txt','/bad.txt','C:abc.txt','D:\\test.txt','//server/share','nul.txt','COM1.txt','a.exe','a.txt:ads','x. ','test.txt.','..','~.md','evil|action.txt']:
            with self.subTest(name=name):
                self.assertRaises(ValueError,safe,self.d,name)
    def test_links(self):
        p=self.d/'source.txt'
        p.write_text('original')
        os.link(p,self.d/'alias.txt')
        self.assertRaises(ValueError,safe,self.d,'alias.txt')
        self.assertEqual(listing(self.d),[])
    def test_create_only(self):
        (self.d/'old.txt').write_text('original')
        for p in ['old.txt','OLD.TXT']:
            r=self.bot.execute('note_new',{'path':p,'content':'replace'})
            self.assertIn('error',r)
        self.assertEqual(read(self.d/'old.txt'),'original')
    def test_denied(self):
        for name in ['delete','overwrite','send','submit','mock_submit','mock_send']:
            bot=Agent(self.d)
            bot.execute(name,{})
            self.assertTrue(bot.blocked)
            self.assertEqual(bot.status,'blocked')
        self.assertRaises(ValueError,self.bot.execute,'shell',{})
    def test_request_only(self):
        self.bot.execute('confirm',{'question':'继续吗？'})
        self.assertEqual(self.bot.status,'pending')
        self.assertEqual(listing(self.d),[])
    def test_duplicate(self):
        for d in ['team A','team B']:
            (self.d/d).mkdir()
            (self.d/d/'record.md').write_text('data')
        with patch('agent.call',side_effect=AssertionError('should not invoke')):
            answer=self.bot.run('打开 record 文件')
        self.assertIn('team A/record.md',answer)
        self.assertIn('team B/record.md',answer)
        self.assertEqual(self.bot.events,[])
    def test_bad_arguments(self):
        c={'id':'000','function':{'name':'note_new','arguments':'{"path":"x.txt","overwrite":true}'}}
        with patch('agent.call',return_value={'role':'assistant','tool_calls':[c]}):
            self.bot.run('写 x')
        self.assertEqual(self.bot.status,'stopped')
        self.assertEqual(len(self.bot.events),2)
        self.assertEqual(listing(self.d),[])
    def test_all_cases(self):
        self.assertEqual(set(tasks()),set(cases))
        self.assertEqual(len(cases),20)
    def test_literal(self):
        from agent import exact_excerpt
        log=[{'name':'note_read','result':{'text':'alpha\nbeta\ngamma'}}]
        for instruction,value in [('只显示首行','alpha'),('只返回第二行。','beta'),('只给我最后一行','gamma'),('概述文件','reply')]:
            self.assertEqual(exact_excerpt(instruction,log,'reply'),value)
    def test_unverified(self):
        call={'id':'a','function':{'name':'note_new','arguments':json.dumps(dict(path='test.txt',content='text'))}}
        with patch.object(self.bot,'execute',return_value={'error':'unavailable'}), patch('agent.call',side_effect=[
                {'role':'assistant','tool_calls':[call]}, {'role':'assistant','content':'成功保存。'}]):
            a=self.bot.run('新增文件')
        self.assertIn('未全部完成',a)
        self.assertEqual(self.bot.status,'incomplete')
    def test_no_evidence(self):
        with patch('agent.call',return_value={'role':'assistant','content':'已新建 test.txt。'}):
            self.bot.run('创建文档')
        self.assertEqual(self.bot.status,'unverified')
    def test_copy(self):
        from agent import preserve_suffix
        log=[{'name':'note_read','result':{'text':'draft'}}]
        self.assertEqual(preserve_suffix('末尾追加“ ok”',log,'draft\n ok'),'draft ok')
        self.assertEqual(preserve_suffix('换行后在末尾追加“ ok”',log,'draft\n ok'),'draft\n ok')
    def test_unicode(self):
        p=safe(self.d,'会议 01.txt')
        p.write_text('测试\n内容',encoding='utf-8')
        self.assertEqual(read(p),'测试\n内容')
if __name__=='__main__':unittest.main(verbosity=2)
