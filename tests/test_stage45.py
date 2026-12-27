"""Deterministic offline watch lifecycle. No captures, input or actual models."""
import ast
from dataclasses import replace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from PIL import Image, ImageDraw
import watch45 as w


def image(reverse=False):
    im = Image.new('RGB', (256, 144), 'white' if reverse else 'black')
    ImageDraw.Draw(im).rectangle((0, 0, 100, 120), fill='black' if reverse else 'white')
    return im


class Observe(TestCase):
    def setUp(self):
        self.events, self.looks, self.calls = [], [], []
        self.target = w.Target(55, 123, 1, 'app.exe', 'example', 'window')
        self.now, self.local, self.flip = 1, True, False
        def infer(im, t, goal, history, english, cancelled):
            self.calls.append((t, goal, history, english))
            return 'note'+str(len(self.calls))
        self.a = w.Watch(lambda _, **event:self.events.append(event),
                         allowed=lambda:self.local, lookup=lambda h:self.target,
                         windows=lambda goal:[self.target], grab=self.grab, infer=infer,
                         clock=lambda:self.now, threaded=False)

    def grab(self, hwnd, cancel):
        self.looks.append(hwnd)
        return image(self.flip)

    def cmd(self, cmd, **args):
        self.a.command(dict(cmd=cmd, **args))
        return self.events[-1]

    def choose(self):
        return self.cmd('choose', goal='goal')['options'][0]['key']

    def start(self):
        return self.cmd('start', key=self.choose(), lang='en', interval=5)

    def tick(self):
        self.a.sample(self.a.cancel)
        self.a.step()

    def test_intent(self):
        for goal in ['帮我持续观察我正在玩的文明6并给出建议','看着游戏给我建议','Watch the game for tips','实时观察窗口']:
            self.assertEqual(w.intent(goal), 'choose')
        self.assertEqual([w.intent(s) for s in ['暂停观察','停止观察','继续观察','写一篇观察日记','游戏怎么玩']], ['pause','stop','resume','',''])

    def test_consent(self):
        key=self.choose()
        self.tick()
        self.assertFalse(self.looks)
        self.assertEqual(self.cmd('start', key='55')['reason'], 'lost')
        self.cmd('start', key=key)
        self.tick()
        self.assertFalse(self.looks)

    def test_expired_selection(self):
        key=self.choose()
        self.now+=121
        self.assertEqual(self.cmd('start', key=key)['reason'], 'lost')
        self.assertFalse(self.looks)

    def test_wrong_process_creation(self):
        key=self.choose()
        self.target=replace(self.target,birth=2)
        self.assertEqual(self.cmd('start', key=key)['reason'], 'lost')

    def test_title_swap(self):
        self.start()
        self.target=replace(self.target, title='other')
        self.tick()
        self.assertEqual(self.events[-1]['reason'],'lost')
        self.assertFalse(self.looks)

    def test_loss_mid_capture(self):
        self.start()
        def lose(*a):
            self.target=None
            return image()
        self.a.grab=lose
        self.tick()
        self.assertEqual(self.a.mode,'paused')
        self.assertFalse(self.calls)

    def test_black_and_error_pause(self):
        for grab in (lambda *a:Image.new('RGB',(300,200)),lambda *a:1/0):
            self.cmd('stop')
            self.start()
            self.a.grab=grab
            self.tick()
            self.assertEqual(self.events[-1]['reason'],'capture')
            self.assertFalse(self.calls)

    def test_no_remote_model(self):
        self.local=False
        self.assertEqual(self.start()['reason'],'models')
        self.tick()
        self.assertFalse(self.looks)

    def test_change_and_throttle(self):
        self.start()
        self.tick()
        self.tick()
        self.assertEqual(self.events[-1]['skipped'],1)
        self.flip=True
        self.tick()
        self.assertEqual(len(self.calls),1)
        self.now+=20
        self.tick()
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.calls[1],(self.target,'goal',['note1'],True))

    def test_return_to_baseline(self):
        self.start()
        self.tick()
        self.flip=True
        self.tick()
        self.flip=False
        self.now+=24
        self.tick()
        self.assertEqual(len(self.calls),1)

    def test_expiry(self):
        self.start()
        self.tick()
        self.now+=1801
        self.tick()
        self.assertEqual(self.events[-1]['reason'],'expired')
        self.assertEqual(len(self.looks),1)
        self.assertFalse(self.a.history)

    def test_pause_resume_old_token(self):
        self.start()
        token=self.a.cancel
        self.cmd('pause')
        self.tick()
        self.cmd('resume')
        self.a.sample(token)
        self.assertFalse(self.looks)
        self.tick()
        self.assertEqual(self.looks,[55])
        e=self.cmd('stop')
        self.assertEqual((e['options'],e['history'],e['target'],e['reads']),([],[],'',0))
        self.assertIsNone(self.a.latest)
        self.assertIsNone(self.a.pending)

    def test_late_result(self):
        self.start()
        def delayed(*args):
            self.cmd('pause')
            self.cmd('resume')
            return 'expired result'
        self.a.infer=delayed
        self.tick()
        self.assertEqual(self.a.mode,'on')
        self.assertFalse(self.a.history)

    def test_model_change(self):
        self.start()
        self.a.sample(self.a.cancel)
        self.local=False
        self.a.step()
        self.assertFalse(self.calls)
        self.assertEqual(self.events[-1]['reason'],'models')

    def test_inference_error(self):
        self.start()
        self.a.infer=lambda *args:1/0
        self.tick()
        self.assertEqual(self.events[-1]['reason'],'analysis')
        self.assertFalse(self.a.history)

    def test_no_input_dependencies(self):
        for mod in ('watch45','capture45'):
            root=Path(w.__file__).parent
            tree=ast.parse((root/(mod+'.py')).read_text('utf8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Attribute):
                    self.assertNotIn(node.attr,('SendInput','SetForegroundWindow','PostMessage','SendMessage','click','save','PrintWindow','keybd_event','mouse_event','SetCursorPos'))

    def test_image_only_payload(self):
        with patch('watch45.private_pair',return_value=True),patch('holo.vision.ask',return_value='status'),patch('qwen.api') as api:
            api.return_value={'choices':[dict(finish_reason='stop',message={'content':'safe'})]}
            self.assertEqual(w.advise(image(),self.target,'goal',[],False,lambda:False),'safe')
            body=api.call_args.args[1]
            self.assertNotIn('tools',body)
            self.assertTrue(body['messages'][1]['content'][0]['image_url']['url'].startswith('data:image/png;base64,'))
            api.return_value['choices'][0]['message']['tool_calls']=[{}]
            self.assertRaises(ValueError,w.advise,image(),self.target,'goal',[],False,lambda:False)

    def test_bounded_history(self):
        self.start()
        for _ in range(6):
            self.flip=not self.flip
            self.now+=20
            self.tick()
        self.assertEqual(len(self.a.history),3)
        self.assertEqual(self.calls[-1][2],['note4','note5'])

    def test_holo_short_response(self):
        with patch('watch45.private_pair',return_value=True),patch('holo.vision.ask',side_effect=ValueError('truncated')),patch('qwen.api') as api:
            api.return_value={'choices':[dict(finish_reason='stop',message={'content':'note'})]}
            self.assertEqual(w.advise(image(),self.target,'goal',[],False,lambda:False),'note')
            self.assertIn('No reliable location',api.call_args.args[1]['messages'][1]['content'][1]['text'])

    def test_cancel_between_models(self):
        with patch('watch45.private_pair',return_value=True),patch('holo.vision.ask',return_value='[10,20]'),patch('qwen.api') as api:
            checks=iter((False,True))
            self.assertRaises(InterruptedError,w.advise,image(),self.target,'goal',[],False,lambda:next(checks))
            api.assert_not_called()

    def test_pause_expiry(self):
        self.start()
        self.tick()
        deadline=self.a.until
        self.cmd('pause')
        self.now=deadline
        self.a._expire(deadline)
        self.assertEqual(self.events[-1]['reason'],'expired')
        self.assertFalse(self.a.history)

    def test_language(self):
        self.cmd('start',key=self.choose(),goal='帮我看游戏',lang='en')
        self.tick()
        self.assertFalse(self.calls[0][-1])
        self.assertEqual(w.intent('Resume watching'),'resume')

    def test_disallow_api_even_loopback(self):
        with patch('qwen.profile',{'mode':'api','url':'http://127.0.0.1:8080/v1'}):
            self.assertFalse(w.private_pair())

    def test_mark_earlier_suggestion(self):
        self.start()
        self.tick()
        self.flip=True
        self.tick()
        self.assertTrue(self.a.history[-1]['newer'])
