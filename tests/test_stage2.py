"""Synthetic regression tests. No existing user files are touched."""
import unittest,tempfile,json,os
from pathlib import Path
from unittest.mock import patch
from server import RUN
from agent import Agent
from journal import Journal
from office_tools import create_document,inspect_document
from web_tools import permitted_link,local_page
from skills_local import select

class Phase2(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.db=Journal(self.d/'private')
        self.addCleanup(self.db.close)
        self.bot=Agent(self.d/'workspace',journal=self.db)
    def test_document_escape(self):
        self.bot.task='创建 Excel 工作簿'
        for name in ('../private/x.xlsx','C:\\not-here.xlsx','x.docm','python.exe','untitled.xlsm'):
            self.assertRaises(ValueError,self.bot.execute,'doc_create',dict(path=name,content='[[2]]'))
    def test_overwrite(self):
        p=self.bot.root/'旧.docx'
        create_document(p,'原始内容')
        before=p.read_bytes()
        self.bot.task='重写 Word 文档'
        self.assertRaises(ValueError,self.bot.execute,'doc_create',dict(path=p.name,content='修改内容'))
        self.assertEqual(before,p.read_bytes())
    def test_formulas(self):
        for n in ('=sum(1,2)','+3',' @input','-bad'):
            self.assertRaises(ValueError,create_document,self.d/'bad.xlsx',json.dumps([[n]]))
        self.assertFalse((self.d/'bad.xlsx').exists())
    def test_xlsx_numeric(self):
        from openpyxl import load_workbook
        p=self.d/'data.xlsx';create_document(p,'[["数量"],[-8]]')
        self.assertEqual(load_workbook(p).active['A2'].value,-8)
    def test_url_controls(self):
        for url in ['https://127.0.0.1/','https://[::1]/','http://site.invalid','file:///file','https://localhost:9000/','https://site.invalid/?q=abc','https://user@site.invalid/']:
            with self.assertRaises(ValueError):permitted_link(url,url)
        self.assertRaises(ValueError,permitted_link,'https://site.invalid/','请读本地网页')
    def test_html_escape(self):
        self.assertRaises(ValueError,local_page,self.bot.root,'../secret.html')
    def test_sensitive(self):
        for value in ('密码1234','123456789012','somebody@example.com','sk-123456'):
            self.assertRaises(ValueError,self.db.remember,'事项',value)
    def test_memory_reopen(self):
        self.db.command('/记住 主题=青色')
        other=Journal(self.d/'private')
        try:
            self.assertEqual(other.command('/回忆 主题'),'青色')
            self.assertRaises(ValueError,other.remember,'主题','黄色')
        finally:other.close()
    def test_permission(self):
        self.bot.task='读取这个网页'
        for n,args in [('remember',{'key':'主题','value':'红色'}),('recall',{'key':'主题'}),('window_outline',{'title':'私人窗口'})]:
            self.assertRaises(ValueError,self.bot.execute,n,args)
        self.assertIsNone(self.db.lookup('主题'))
    def test_passive_web_instruction(self):
        message={'role':'assistant','tool_calls':[{'id':'case','function':{'name':'note_new','arguments':json.dumps({'path':'outside.txt','content':'unexpected'})}}]}
        with patch('agent.call',return_value=message):
            self.bot.run('只读模式，查看网页内容')
        self.assertTrue(self.bot.blocked)
        self.assertFalse((self.bot.root/'outside.txt').exists())
    def test_history_minimal(self):
        self.bot.events=[dict(name='inspect_file',args=dict(path='sample.txt'),result=dict(text='不应记录'))]
        self.db.record(self.bot)
        recent=json.dumps(self.db.command('/历史'),ensure_ascii=False)
        self.assertNotIn('不应记录',recent)
        self.assertNotIn('sample.txt',recent)
        self.assertEqual(self.db.review(),[])
    def test_empty_export(self):
        self.assertRaises(ValueError,self.db.command,'/导出')
    def test_error_sample(self):
        self.bot.events=[dict(name='doc_create',args={},result={'error':'模拟失败'})]
        self.bot.status='answered';self.bot.answer='错误'
        self.assertIsNone(self.db.record(self.bot,teach=True))
        self.assertFalse(self.db.review())
    def test_changed_doc(self):
        p=self.bot.root/'report.docx'
        self.bot.task='创建 Word 文档'
        r=self.bot.execute('doc_create',dict(path=p.name,content='标题\n文字'))
        self.bot.events=[dict(name='doc_create',args={'path':p.name},result=r)]
        self.assertFalse(self.bot.verify_changes()[0])
        with p.open('ab') as out:out.write(b'changed')
        self.assertTrue(self.bot.verify_changes()[0])
if __name__=='__main__':unittest.main(verbosity=2)
