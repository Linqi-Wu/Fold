"""Exercise orchestration without stopping the user's server or loading another large model."""
import tempfile
import threading
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import launch, qwen, holo, server

class Startup(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.temp=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(launch,'RUN',self.temp))
        self.planner=stack.enter_context(patch.object(launch,'PrivateServer')).return_value
        self.planner.process=None
        self.planner.running.return_value=False
        self.planner.spawn.side_effect=self.spawn
        self.listening=stack.enter_context(patch.object(launch,'listening',return_value=False))
        self.vision=stack.enter_context(patch.object(holo,'vision'))
        self.api=stack.enter_context(patch.object(qwen,'api',side_effect=self.response))
        self.steps=[]
        self.stop=threading.Event()
        self.before=qwen.BASE,qwen.local_session
    def spawn(self,args,key,log):
        self.planner.process=object()
        self.planner.running.return_value=True
    def response(self,path,**kwargs):
        return {'/health':{'status':'ok'},'/v1/models':{'data':[{'id':qwen.MODEL}]},
                '/props':{'default_generation_settings':{'n_ctx':65536},
                          'chat_template_caps':{'supports_tool_calls':True}}}[path]
    def start(self):
        return launch.local_model(warm=True,stop=self.stop,progress=self.steps.append)
    def test_cold_start_and_cleanup(self):
        with self.start() as state:
            self.assertEqual(state,dict(owned=True,warning='',nctx=65536))
            self.assertEqual(self.steps,['planner','vision'])
            self.assertEqual(qwen.BASE,'http://127.0.0.1:18081')
            self.assertTrue(qwen.local_session)
            args,key,path=self.planner.spawn.call_args.args
            self.assertEqual(key,qwen.local_session)
            self.assertEqual(args[args.index('-c')+1],str(server.QWEN_CONTEXT))
            self.assertEqual(args[args.index('--port')+1],str(server.PORT))
            self.assertEqual(args[args.index('--host')+1],'127.0.0.1')
            self.assertIn('--offline',args)
            self.vision.start.assert_called_once_with(self.stop)
        self.assertEqual((qwen.BASE,qwen.local_session),self.before)
        self.planner.close.assert_called_once()
        self.vision.close.assert_called_once()
        self.assertFalse((self.temp/'stop.request').exists())
    def test_external_reuse(self):
        self.listening.side_effect=lambda p:p==8080
        with self.start() as s:
            self.assertFalse(s['owned'])
            self.assertIsNone(qwen.local_session)
            self.assertEqual(qwen.BASE,'http://127.0.0.1:8080')
            self.assertEqual(self.steps,['connecting','vision'])
        self.planner.spawn.assert_not_called()
        self.vision.close.assert_called_once()
    def test_occupied_private_port_and_compatible_external_server(self):
        self.listening.return_value=True
        def endpoint(path,**kwargs):
            if qwen.BASE.endswith(':18081'):raise RuntimeError('HTTP 401')
            return self.response(path)
        self.api.side_effect=endpoint
        with self.start() as s:
            self.assertFalse(s['owned'])
            self.assertTrue(qwen.BASE.endswith(':8080'))
        self.planner.spawn.assert_not_called()
    def test_incompatible_service(self):
        self.listening.side_effect=lambda p:p==8080
        self.api.side_effect=[{'status':'ok'},{'data':[{'id':'other'}]}]
        with self.assertRaises(RuntimeError),self.start():pass
        self.planner.spawn.assert_not_called()
        self.vision.start.assert_not_called()
    def test_loading_external_service(self):
        self.listening.side_effect=lambda p:p==8080
        self.api.side_effect=[RuntimeError('HTTP 503: loading'),self.response('/health'),
                             self.response('/v1/models'),self.response('/props')]
        with self.start() as s:self.assertFalse(s['owned'])
        self.planner.spawn.assert_not_called()
    def test_cancel_during_startup(self):
        def loading(*args,**kwargs):
            self.stop.set()
            raise RuntimeError('HTTP 503: loading')
        self.api.side_effect=loading
        with self.assertRaises(InterruptedError),self.start():pass
        self.planner.close.assert_called_once()
        self.vision.start.assert_not_called()
        self.assertEqual((qwen.BASE,qwen.local_session),self.before)
    def test_visual_failure_leaves_planner(self):
        self.vision.start.side_effect=RuntimeError('missing vision weights')
        with self.start() as s:
            self.assertTrue(s['warning'])
            self.assertTrue(s['owned'])
            self.assertTrue(qwen.local_session)
        self.assertEqual((qwen.BASE,qwen.local_session),self.before)
    def test_cli_keeps_vision_optional(self):
        with launch.local_model():self.vision.start.assert_not_called()
    def test_launch_failure_releases_handles(self):
        self.planner.spawn.side_effect=FileNotFoundError()
        with self.assertRaises(FileNotFoundError),self.start():pass
        self.planner.close.assert_called_once()
        self.assertEqual((qwen.BASE,qwen.local_session),self.before)
