"""Local, synthetic OpenAI-compatible endpoints for phase 27. No user data."""
import json,os,tempfile,threading,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import model_api,qwen
from holo import vision
from launch import local_model
from model_config import (ConfigError,KEY_ENV,ModelStore,builtin,defaults,endpoint,
                          role_spec,validate_config)
from server import model_args

@contextmanager
def mock_pair():
    log=[]
    ids=['local-plan','local-plan2','local-eye','bad-tools','bad-point']
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send_obj(self,obj):
            data=json.dumps(obj).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path!='/v1/models':return self.send_error(404)
            self.send_obj({'data':[{'id':mid} for mid in ids]})
        def do_POST(self):
            if self.path!='/v1/chat/completions':return self.send_error(404)
            body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            mid=body['model']
            if mid not in ids:return self.send_error(400)
            kind='tool' if body.get('tools') else ('image' if isinstance(body['messages'][-1]['content'],list) else 'chat')
            log.append((mid,kind,'Authorization' in self.headers))
            if set(body)&{'chat_template_kwargs','parallel_tool_calls','seed'}:return self.send_error(422)
            msg=dict(role='assistant',content=mid+'-ok')
            if kind=='tool' and mid!='bad-tools':
                msg.update(content=None,tool_calls=[dict(id='probe1',type='function',function=dict(name='fold_probe',arguments='{}'))])
            elif kind=='image':
                if not any(p.get('image_url',{}).get('url','').startswith('data:image/png;base64,') for p in body['messages'][-1]['content']):return self.send_error(400)
                msg['content']='[725,333]' if mid!='bad-point' else '[30,800]'
            self.send_obj(dict(choices=[dict(message=msg,finish_reason='tool_calls' if 'tool_calls' in msg else 'stop')]))
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        thread=threading.Thread(target=srv.serve_forever,args=(.05,),daemon=True)
        thread.start()
        def spec(mid,ctx,images):
            return dict(mode='api',url='http://127.0.0.1:'+str(srv.server_port)+'/v1',id=mid,context=ctx,auth=False,images=images)
        try:yield dict(version=1,planner=spec('local-plan',16384,False),vision=spec('local-eye',4096,True)),log
        finally:srv.shutdown();thread.join(2)

class ModelTests(unittest.TestCase):
    def test_urls(self):
        self.assertEqual(endpoint('http://localhost:8091/'),'http://127.0.0.1:8091/v1')
        for u in ['http://example.invalid:8080/v1','http://127.0.0.1:8000/v1?key=x',
                  'http://127.0.0.1:8080' + '@other:8000','http://127.0.0.1:99999','http://localhost:10',
                  'http://127.0.0.1:8091/v1/other','file:///x','http://localhost:8080#foo']:
            with self.subTest(u=u),self.assertRaises(ConfigError):endpoint(u)
    def test_shape(self):
        for bad in [dict(defaults(),version=True),dict(defaults(),planner=None),dict(defaults(),key='x'),
                    dict(defaults(),vision=dict(mode='builtin',cmd='x'))]:
            with self.assertRaises(ConfigError):validate_config(bad)
    def test_managed(self):
        for role in ('planner','vision'):
            spec=dict(builtin(role),layers=0,id='custom-'+role,context=4096)
            args=model_args(role,role_spec(role,spec),29871)
            for flag,val in [('--alias',spec['id']),('-ngl','0'),('-c','4096'),('--host','127.0.0.1'),('--port','29871')]:
                self.assertEqual(args[args.index(flag)+1],val)
            self.assertIn('--offline',args)
        self.assertNotIn('--mmproj',model_args('planner',dict(builtin('planner'),projector=''),18081))
    def test_fields(self):
        for extra in [dict(context=True),dict(context=1024),dict(context=999999),dict(layers=-1),dict(layers=2.5),
                      dict(file=r'\\invalid\file.gguf'),dict(file='a.gguf'),dict(file='C:/dir/../a.gguf'),
                      dict(projector=''),dict(id='--name'),dict(id='x\n'),dict(args=['-h'])]:
            with self.subTest(extra=extra),self.assertRaises(ConfigError):role_spec('vision',dict(builtin('vision'),**extra))
        with self.assertRaises(ConfigError):validate_config(dict(defaults(),planner=builtin('vision'),vision=builtin('vision')))
        with self.assertRaises(ConfigError):validate_config(dict(defaults(),planner=builtin('vision')))
    def test_relocated_runtime_preserves_model_settings(self):
        for role,flag,value in [('vision','--image-min-tokens','1024'),('planner','--reasoning-budget','256')]:
            spec=builtin(role)
            spec['file']=str(Path('D:/可移动 模型')/Path(spec['file']).name)
            args=model_args(role,spec,29117)
            self.assertEqual(args[args.index(flag)+1],value)
            spec['file']='D:/其他模型.gguf'
            self.assertNotIn(flag,model_args(role,spec,29118))
    def test_file_header(self):
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/'sample.gguf'
            spec=dict(builtin('planner'),file=str(file),projector='')
            file.write_bytes(b'wrong'*10)
            with self.assertRaises(ConfigError):role_spec('planner',spec,True)
            file.write_bytes(b'GGUF'+bytes(30))
            self.assertEqual(role_spec('planner',spec,True),spec)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as t,mock_pair() as (pair,log):
            store=ModelStore(t)
            self.assertEqual(store.saved,defaults())
            store.commit(pair)
            store.commit(pair)
            self.assertEqual(ModelStore(t).previous,defaults())
            self.assertEqual(ModelStore(t).saved,pair)
            with self.assertRaises(ConfigError):store.commit(dict(pair,planner=dict(pair['planner'],api_key='do-not-store')))
            self.assertEqual(ModelStore(t).saved,pair)
            store.commit(store.previous)
            self.assertEqual(ModelStore(t).previous,pair)
            self.assertEqual(ModelStore(t).saved,defaults())
    def test_corrupt(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'models.json'
            path.write_bytes(b'{')
            store=ModelStore(t)
            self.assertTrue(store.problem)
            self.assertEqual(path.read_bytes(),b'{')
            store.commit(defaults())
            self.assertFalse(ModelStore(t).problem)
    def test_end_to_end(self):
        before=qwen.BASE,qwen.MODEL,vision.model
        with mock_pair() as (pair,log):
            with local_model(warm=True,strict=True,config=pair) as info:
                self.assertFalse(info['owned'])
                self.assertEqual(info['nctx'],16384)
                self.assertEqual(qwen.display_name(),'local-plan')
                self.assertEqual(vision.display_name(),'local-eye')
                self.assertEqual(vision.context,4096)
                self.assertTrue(vision.running())
                self.assertEqual(vision.ask(Image.new('RGB',(10,10)),'test'),'[725,333]')
                reply=qwen.call([dict(role='user',content='test')],[])
                self.assertEqual(reply['content'],'local-plan-ok')
            self.assertFalse(vision.running())
            self.assertEqual(before,(qwen.BASE,qwen.MODEL,vision.model))
            self.assertEqual([r[:2] for r in log],[('local-plan','tool'),('local-eye','image'),('local-eye','image'),('local-plan','chat')])
            self.assertTrue(model_api.request(pair['vision'],None,'/health'))
    def test_failed_probes(self):
        with mock_pair() as (pair,log):
            for role,mid in [('planner','missing'),('planner','bad-tools'),('vision','bad-point')]:
                with self.subTest(mid=mid),self.assertRaises(ConfigError):
                    with local_model(warm=True,strict=True,config=dict(pair,**{role:dict(pair[role],id=mid)})):self.fail()
                self.assertFalse(vision.running())
                self.assertEqual(qwen.profile,defaults()['planner'])
    def test_mixed_profiles(self):
        with mock_pair() as (pair,log):
            with local_model(config=dict(pair,vision=defaults()['vision'])):
                self.assertEqual(vision.profile,defaults()['vision'])
                self.assertFalse(vision.running())
                self.assertEqual(qwen.MODEL,'local-plan')
            pair['vision']['images']=False
            with self.assertRaises(ConfigError):validate_config(pair)
    def test_disabled_images(self):
        with mock_pair() as (pair,log):
            with self.assertRaises(ConfigError):
                model_api.chat_body(pair['planner'],dict(messages=[dict(content=[dict(type='image_url')])]))
            pair['planner']['images']=True
            model_api.probe('planner',pair['planner'])
            self.assertEqual([k for _,k,_ in log],['tool','image'])
    def test_auth(self):
        with mock_pair() as (pair,log),tempfile.TemporaryDirectory() as t:
            pair['planner']['auth']=True
            with patch.dict(os.environ,{KEY_ENV['planner']:''}),self.assertRaises(ConfigError):model_api.probe('planner',pair['planner'])
            with patch.dict(os.environ,{KEY_ENV['planner']:'sample-test-only'}):
                with local_model(config=pair,warm=True,strict=True):
                    store=ModelStore(t)
                    store.commit(pair)
                    self.assertNotIn('sample-test-only',str(store.view())+store.path.read_text())
            self.assertEqual([r[2] for r in log],[True,False])
            self.assertIsNone(qwen.local_session)
if __name__=='__main__':unittest.main()
