"""MCP policy tests. No desktop, external services or model requests."""
import asyncio,copy,hashlib,json,sqlite3,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,AsyncMock,Mock
from mcp_hub import Hub,ROOT,BUILTIN,decide,package,direct_match,tools_blocked,decode
from mcp_link import arguments,clean,tools,unpack
from server import RUN

def unit(name='pack_boxes'):
    return dict(name=name,description='装箱',schema={'type':'object','properties':{'quantity':{'type':'integer'},'capacity':{'type':'integer'}},'required':['quantity','capacity']},output=None,annotations={})
class Link:
    def __init__(self):
        self.calls=[];self.listing=[unit()];self.problem=False
    def __call__(self,source,request=None):
        self.calls.append(request)
        if self.problem:raise ValueError('server error')
        if request:return {'箱数':5}
        return dict(protocol='2026-07-28',server='numbers',version='1',tools=self.listing)

class Policy(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(':memory:');self.addCleanup(self.conn.close)
        self.link=Link();self.h=Hub(self.conn,ROOT,self.link)
        self.p=dict(id='numbers',trust=True,digest=BUILTIN['numbers'])
        self.kw=dict(id='numbers',tool='pack_boxes')
        self.args=dict(quantity=53,capacity=12)
    def act(self,cmd,**kw):return self.h.act(dict(cmd=cmd,**kw))
    def enable(self):
        self.act('install',**self.p);self.act('enable',**self.p)
    def prep(self):
        self.act('manual',**self.kw,raw=json.dumps(self.args))
        return self.h.pending['ticket']
    def test_bundles(self):
        for k,v in BUILTIN.items():self.assertEqual(package(ROOT,k)[0]['digest'],v)
    def test_discovery_is_passive(self):
        self.act('scan');self.assertFalse(self.link.calls);self.assertFalse(self.h.options())
    def test_no_trust(self):
        self.assertRaises(ValueError,self.act,'install',**dict(self.p,trust=False))
    def test_wrong_hash(self):
        self.assertRaises(ValueError,self.act,'install',**dict(self.p,digest='changed'))
    def test_disable_after_install(self):
        self.act('install',**self.p);self.assertFalse(self.link.calls or self.h.options())
    def test_enable_requires_confirmation(self):
        self.act('install',**self.p)
        self.assertRaises(ValueError,self.act,'enable',**dict(self.p,trust=False))
        self.assertFalse(self.link.calls)
    def test_restart_registry(self):
        self.enable();self.prep()
        h=Hub(self.conn,ROOT,self.link)
        self.assertEqual(len(h.options()),1)
        self.assertFalse(h.pending or h.last)
    def test_unknown_method(self):
        self.assertRaises(ValueError,self.act,'runShell')
    def test_bad_id(self):
        for k in ['../','a/b','A:B','C:\\','..','_demo',None]:
            self.assertRaises(ValueError,self.act,'install',**dict(self.p,id=k))
    def test_wrong_ticket(self):
        self.enable();self.prep()
        self.assertRaises(ValueError,self.act,'approve',ticket='0')
        self.assertEqual(self.link.calls,[None])
    def test_once_only(self):
        self.enable();ticket=self.prep()
        self.act('approve',ticket=ticket)
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
        self.assertEqual(len(self.link.calls),2)
        self.assertEqual(self.h.last['result'],{'箱数':5})
    def test_tampering(self):
        self.enable();ticket=self.prep()
        self.act('approve',ticket=ticket,args={'quantity':1},id='other')
        self.assertEqual(self.link.calls[-1][2],self.args)
    def test_stale(self):
        self.enable();ticket=self.prep();self.h.pending['deadline']=time.monotonic()-1
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
        self.assertEqual(self.link.calls,[None])
    def test_concurrent_plan(self):
        self.enable();ticket=self.prep()
        self.assertRaises(ValueError,self.prep)
        self.assertEqual(self.h.pending['ticket'],ticket)
    def test_reject(self):
        self.enable();ticket=self.prep()
        self.act('reject',ticket=ticket)
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
        self.assertEqual(self.link.calls,[None])
    def test_disabled(self):
        self.enable();ticket=self.prep();self.act('disable',id='numbers')
        self.assertFalse(self.h.options())
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
    def test_rediscovery(self):
        self.enable();ticket=self.prep();self.act('enable',**self.p)
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
    def test_revision(self):
        self.enable();ticket=self.prep()
        h=Hub(self.conn,ROOT,self.link)
        h.act(dict(cmd='policy',rule='off',**self.kw))
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
    def test_no_retries(self):
        self.enable();ticket=self.prep();self.link.problem=True
        self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
        self.assertFalse(self.h.pending)
        self.assertEqual(len(self.link.calls),2)
    def test_removal_preserves_files(self):
        self.enable();self.act('disable',id='numbers');self.act('remove',id='numbers')
        self.assertFalse(self.h.installed())
        self.assertEqual(package(ROOT,'numbers')[0]['digest'],self.p['digest'])
    def test_policy_per_tool(self):
        self.enable();self.act('policy',**self.kw,rule='off')
        self.assertRaises(ValueError,self.prep)
        self.assertFalse(self.h.options())
    def test_schema_mismatch(self):
        self.enable()
        for raw in ['[]','{"x":1}','{"quantity":"1","capacity":2}','{"quantity":4,"capacity":0}','{"quantity":1,"capacity":true}']:
            self.assertRaises(ValueError,self.act,'manual',**self.kw,raw=raw)
        self.assertFalse(self.h.pending)
    def test_manual_always_review(self):
        self.enable();self.act('policy',**self.kw,rule='auto')
        self.prep()
        self.assertTrue(self.h.pending)
    def test_plan_does_not_call_by_default(self):
        self.enable();self.act('policy',**self.kw,rule='auto')
        with patch('mcp_hub.completion',return_value=dict(id='T1',args=self.args)):
            self.act('plan',goal='53 件每箱 12 件')
        self.assertTrue(self.h.pending)
    def test_explicit_autonomy(self):
        self.enable();self.act('policy',**self.kw,rule='auto')
        with patch('mcp_hub.completion',return_value=dict(id='T1',args=self.args)):
            self.act('plan',goal='53 件每箱 12 件',preview=False)
        self.assertFalse(self.h.pending)
        self.assertEqual(self.h.last['result']['箱数'],5)
    def test_ambiguous_auto(self):
        self.enable();self.act('policy',**self.kw,rule='auto')
        with patch('mcp_hub.completion',return_value=dict(id='T1',args=self.args)):
            self.act('plan',goal='12 件每箱 53 件',preview=False)
        self.assertTrue(self.h.pending);self.assertFalse(self.h.last)
    def test_unknown_model_ids(self):
        self.enable()
        for bad in [{},dict(id='T125',args=self.args),dict(id='T1',args=self.args,cmd='run')]:
            with patch('mcp_hub.completion',return_value=bad):
                self.assertRaises(ValueError,self.act,'plan',goal='53 件每箱 12 件')
    def test_invented(self):
        self.enable()
        with patch('mcp_hub.completion',return_value=dict(id='T1',args=self.args)):
            self.assertRaises(ValueError,self.act,'plan',goal='总计 35 件每箱 21 件')
    def test_denied_intent(self):
        self.enable()
        with patch('mcp_hub.completion') as ask:
            for goal in ['删除文件','我的密码是数字','直接提交','支付','发送给他人']:
                self.assertRaises(ValueError,self.act,'plan',goal=goal)
            ask.assert_not_called()
    def test_destructive_annotations(self):
        self.link.listing[0]['annotations']['destructive_hint']=True
        self.enable();self.assertFalse(self.h.options())
        self.assertRaises(ValueError,self.prep)
    def test_external_not_trusted(self):
        with tempfile.TemporaryDirectory(dir=RUN) as d:
            p=Path(d)/'outside';p.mkdir()
            m=dict(id='outside',title='Test',version='1',entry='server.py',summary='测试')
            (p/'plugin.json').write_text(json.dumps(m),encoding='utf8')
            (p/'server.py').write_bytes(b'# test')
            self.h=Hub(self.conn,Path(d),self.link)
            trust=dict(id='outside',trust=True,digest=self.h.packages['outside']['digest'])
            self.link.listing[0]['annotations']={'read_only_hint':True}
            self.act('install',**trust);self.act('enable',**trust)
            self.assertFalse(self.h.options())
            self.assertRaises(ValueError,self.act,'policy',id='outside',tool='pack_boxes',rule='auto')
            self.act('policy',id='outside',tool='pack_boxes',rule='review')
            self.act('manual',id='outside',tool='pack_boxes',raw=json.dumps(self.args))
            ticket=self.h.pending['ticket']
            (p/'server.py').write_bytes(b'# changed')
            self.assertRaises(ValueError,self.act,'approve',ticket=ticket)
            self.assertFalse(self.h.options())
            self.assertEqual(self.link.calls,[None])
    def test_log_no_args(self):
        self.enable();self.act('approve',ticket=self.prep())
        self.assertNotIn('quantity',str(self.h.view()['log']))

class Protocol(unittest.TestCase):
    def test_duplicates(self):self.assertRaises(ValueError,decode,'{"x":2,"x":3}')
    def test_no_refs(self):self.assertRaises(ValueError,clean,{'$ref':'https://example.com'})
    def test_plain_text(self):
        self.assertEqual(unpack(SimpleNamespace(is_error=False,structured_content=None,content=[SimpleNamespace(type='text',text='ok')])),'ok')
    def test_no_media(self):
        self.assertRaises(ValueError,unpack,SimpleNamespace(is_error=False,structured_content=None,content=[SimpleNamespace(type='image')]))
    def test_no_control_codes(self):
        for v in ['\u202e','\x00','\ud800']:self.assertRaises(ValueError,clean,v)
    def test_size(self):self.assertRaises(ValueError,clean,'a'*6001)
    def test_undeclared(self):self.assertRaises(ValueError,arguments,unit()['schema'],dict(quantity=4,capacity=2,file='x'))
    def test_denied_names(self):
        for name in ['send_message','shell','delete_files','transfer','submit']:
            self.assertTrue(tools_blocked(unit(name)))
    def test_cyclic_cursor(self):
        client=Mock()
        client.list_tools=AsyncMock(return_value=SimpleNamespace(tools=[],next_cursor='loop'))
        self.assertRaises(ValueError,asyncio.run,tools(client))
        self.assertEqual(client.list_tools.call_count,2)
    def test_duplicate_tool(self):
        client=Mock()
        tool=SimpleNamespace(name='same',description='test',input_schema=unit()['schema'],output_schema=None,annotations=None)
        client.list_tools=AsyncMock(return_value=SimpleNamespace(tools=[tool,tool],next_cursor=None))
        self.assertRaises(ValueError,asyncio.run,tools(client))
    def test_readonly_flag_no_grant(self):
        self.assertFalse(direct_match('汇总 5 6 7','summarize_numbers',{'values':[5,7]}))
        self.assertTrue(direct_match('汇总 5 6 7','summarize_numbers',{'values':[5,6,7]}))

if __name__=='__main__':unittest.main()
