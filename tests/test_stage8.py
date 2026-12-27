"""Offline regression of the real control bridge, using temporary journals."""
import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from server import RUN
from test_stage3 import example
from test_stage7 import qwen_stub
from center_core import Controller,details
from journal import Journal
from workflow import Workflows

GOAL='读取“材料.txt”，提取包含“重点”的原文行，新建“收集.md”。'
class CenterChecks(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        t=tempfile.TemporaryDirectory(dir=RUN);self.addCleanup(t.cleanup)
        self.root=Path(t.name)/'Workspace'
        self.mem=self.root.parent/'Journal'
        self.c=Controller(self.root,self.mem,True);self.addCleanup(self.c.close)
        self.db=self.c.db.conn
        self.w=self.c.w
        self.src=self.root/'材料.txt'
        self.src.write_text('重点 青梅\n其他内容',encoding='utf8')
        self.dst=self.root/'收集.md'
        self.focus=[]
        mocked=patch('autonomy.completion',side_effect=qwen_stub);mocked.start();self.addCleanup(mocked.stop)
    def run_action(self,a,**kw):return self.c.perform(dict(action=a,**kw),self.focus.append)
    def setup_plan(self):
        self.run_action('ask',text=GOAL)
        return details(self.w,1)['ticket']
    def test_fresh(self):
        info=self.c.snapshot()
        self.assertEqual(info['jobs'],[])
        self.assertEqual(info['files'],['材料.txt'])
    def test_block_on_new(self):
        self.setup_plan()
        self.assertEqual(details(self.w,1)['review'],'pending')
        self.assertFalse(self.dst.exists())
    def test_no_cli_bypass(self):
        self.setup_plan()
        db=Journal(self.mem)
        try:
            cli=Workflows(self.root,db)
            for cmd in ['/继续 1','/单步 1']:self.assertRaises(ValueError,cli.command,cmd)
            self.assertFalse(self.w.milestones(1))
            self.assertFalse(self.dst.exists())
        finally:db.close()
    def test_rejected(self):
        token=self.setup_plan()
        self.run_action('reject',id=1,ticket=token)
        self.assertRaises(ValueError,self.run_action,'approve',id=1,ticket=token)
        self.assertRaises(ValueError,self.w.resume,1)
        self.assertEqual(self.w.job(1)['status'],'cancelled')
        self.assertFalse(self.dst.exists())
    def test_cancel_sync(self):
        self.setup_plan()
        self.w.cancel(1)
        self.assertEqual(details(self.w,1)['review'],'rejected')
    def test_source_change(self):
        t=self.setup_plan();self.src.write_text('changed',encoding='utf8')
        self.assertRaises(ValueError,self.run_action,'approve',id=1,ticket=t)
        self.assertFalse(self.dst.exists())
        self.assertEqual(details(self.w,1)['review'],'pending')
    def test_new_conflict(self):
        t=self.setup_plan()
        self.dst.write_bytes(b'unrelated')
        self.assertRaises(ValueError,self.run_action,'approve',id=1,ticket=t)
        self.assertEqual(self.dst.read_bytes(),b'unrelated')
    def test_new_conflict_after_hold(self):
        t=self.setup_plan()
        self.run_action('approve',id=1,ticket=t,hold=True)
        self.dst.write_bytes(b'existing')
        self.run_action('resume',id=1)
        self.assertEqual(details(self.w,1)['state'],'failed')
        self.assertEqual(self.dst.read_bytes(),b'existing')
    def test_ticket_required(self):
        self.setup_plan()
        for invalid in [None,'','invalid',True]:self.assertRaises(ValueError,self.run_action,'approve',id=1,ticket=invalid)
        self.assertFalse(self.dst.exists())
    def test_wrong_scope(self):
        t=self.setup_plan()
        self.run_action('ask',text=GOAL.replace('收集.md','别的.md'))
        self.assertRaises(ValueError,self.run_action,'approve',id=2,ticket=t)
        self.assertFalse((self.root/'别的.md').exists())
    def test_target_tamper(self):
        t=self.setup_plan()
        self.run_action('approve',id=1,ticket=t,hold=True)
        steps=self.w.job(1)['steps']
        steps[2]['path']='旁路.md'
        with self.db:self.db.execute('update workflows set steps=? where id=1',(json.dumps(steps),))
        self.assertRaises(ValueError,self.w.resume,1)
        self.assertFalse((self.root/'旁路.md').exists())
    def test_persist_after_restart(self):
        t=self.setup_plan()
        c=Controller(self.root,self.mem,True)
        try:
            self.assertEqual(c.snapshot(1)['detail']['ticket'],t)
            c.perform(dict(action='approve',ticket=t,id=1),self.focus.append)
            self.assertEqual(self.dst.read_text(encoding='utf8'),'重点 青梅')
            self.assertEqual(details(self.w,1)['state'],'done')
        finally:c.close()
    def test_step(self):
        t=self.setup_plan()
        self.run_action('approve',id=1,ticket=t,hold=True)
        self.run_action('step',id=1)
        data=details(self.w,1)
        self.assertEqual((data['state'],data['count']),('paused',1))
        self.run_action('resume',id=1)
        self.assertEqual(self.dst.read_text(encoding='utf8'),'重点 青梅')
    def test_no_rewrite(self):
        t=self.setup_plan()
        self.run_action('approve',id=1,ticket=t)
        before=self.dst.stat().st_mtime_ns
        self.assertRaises(ValueError,self.run_action,'approve',id=1,ticket=t)
        self.run_action('resume',id=1)
        self.assertEqual(before,self.dst.stat().st_mtime_ns)
    def test_existing_console_plan(self):
        cli=Workflows(self.root,self.c.db)
        cli.submit(GOAL,auto=True)
        cli.resume(1,True)
        self.run_action('resume',id=1)
        d=details(self.w,1)
        self.assertEqual(d['review'],'pending')
        self.assertEqual(d['count'],1)
        self.run_action('approve',id=1,ticket=d['ticket'])
        self.assertTrue(self.dst.is_file())
    def test_unsafe_requests(self):
        for term in ['删除','覆盖','发送','上传','提交','执行命令','付款']:
            self.assertRaises(ValueError,self.run_action,'ask',text=GOAL+term)
        self.assertFalse(self.c.snapshot()['jobs'])
    def test_unsafe_id(self):
        for i in ['1',True,None,-1,0]:self.assertRaises(ValueError,self.run_action,'cancel',id=i)
    def test_only_named_actions(self):
        for a in ['exec','shell','write','email','submit','export','approveAll']:self.assertRaises(ValueError,self.run_action,a)
    def test_memory(self):
        self.run_action('fact',key='配色',value='墨绿')
        self.assertEqual(self.c.snapshot()['facts'][0]['value'],'墨绿')
        self.assertRaises(ValueError,self.run_action,'fact',key='配色',value='天蓝')
        self.assertRaises(ValueError,self.run_action,'fact',key='密码',value='test')
    def test_prefs(self):
        self.run_action('pref',key='报告格式',value='PDF')
        self.run_action('disablePref',key='报告格式')
        self.assertFalse(self.c.snapshot()['prefs'])
    def test_skill_requires_fresh_review(self):
        t=self.setup_plan()
        self.run_action('approve',id=1,ticket=t)
        self.run_action('learn',id=1,name='摘录')
        self.run_action('skill',name='摘录',input='材料.txt',output='其他.md',keyword='重点')
        self.assertEqual(details(self.w,2)['review'],'pending')
        self.run_action('toggle',name='摘录',active=False)
        self.assertRaises(ValueError,self.run_action,'approve',id=2,ticket=details(self.w,2)['ticket'])
        self.assertFalse((self.root/'其他.md').exists())
    def test_sample(self):
        with self.db:self.db.execute('insert into examples(stamp,body) values(?,?)',('test',json.dumps(example())))
        t=self.c.sample(1)['token']
        self.assertRaises(ValueError,self.run_action,'acceptSample',id=1,token='expired')
        self.run_action('acceptSample',id=1,token=t)
        self.assertFalse(self.c.snapshot()['samples'])
        self.assertFalse(list(self.mem.glob('*.jsonl')))
    def test_chat_context(self):
        with patch('qwen.api',return_value={'choices':[{'message':{'content':'收到'}}]}) as api:
            for _ in range(10):self.run_action('ask',text='测试',mode='chat')
            self.assertLessEqual(len(api.call_args[0][1]['messages']),14)
            self.run_action('reset')
            self.assertFalse(self.c.dialog)
            self.assertFalse(self.c.snapshot()['jobs'])
if __name__=='__main__':unittest.main()
