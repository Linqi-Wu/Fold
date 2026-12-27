"""Smart routing through real Archive and Controller, with synthetic files only."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import approvals
import binding61
from center_core import Controller, details, row_state
from conversations47 import Archive, LinkedPanels
import qwen


class SmartRouting(TestCase):
    names = ['Willow.md', 'Atlas.txt']
    question = '这两份材料里，每个站点的负责人是谁？'

    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.root = base / 'Workspace'
        self.root.mkdir()
        self.willow, self.atlas = [self.root / name for name in self.names]
        self.extra = self.root / 'Garden.txt'
        self.willow.write_text('站点：松山\n负责人：王蕾\n编号：0017', encoding='utf8')
        self.enterContext(patch.object(qwen, 'profile', dict(mode='gguf', context=65536)))
        for target in ('qwen.api', 'holo.vision.request', 'server.PrivateServer.spawn', 'socket.create_connection'):
            mock = self.enterContext(patch(target, side_effect=AssertionError(target)))
            self.addCleanup(mock.assert_not_called)
        self.c = Controller(self.root, base / 'State', test=True)
        self.addCleanup(self.c.close)
        self.w = self.c.w
        self.a = Archive(self.root, base / 'State')
        self.addCleanup(self.a.close)
        self.panel = LinkedPanels(self.root, None)

    def add_more(self):
        self.atlas.write_text('负责人：秋临\n编号：0052\n站点：东苑', encoding='utf8')
        self.extra.write_text('不相关的园艺记录', encoding='utf8')

    @contextmanager
    def watch(self, allowed=(), *, scan=True):
        original, listing = Path.open, Path.iterdir
        opened, scans = [], []

        def observe(p, *args, **kwargs):
            if p.parent == self.root:
                opened.append(p.name)
            return original(p, *args, **kwargs)

        def enumerate_paths(p):
            if p == self.root:
                scans.append(p)
            return listing(p)

        with patch.object(Path, 'open', observe), patch.object(Path, 'iterdir', enumerate_paths):
            yield
        self.assertEqual(set(opened), set(allowed))
        if not scan:
            self.assertFalse(scans)

    def ask(self, text, **options):
        self.jobs, self.views = [], []
        self.request = dict(action='ask', mode='smart', preview=True, request61=13, text=text, **options)
        self.a.ask(self.c, self.request, self.jobs.append, self.panel, self.views.append)

    def preview(self, names, output=''):
        self.job, = self.jobs
        view, = self.views
        self.assertEqual(view['turns'][-1]['ask'], self.request['text'])
        self.assertEqual(view['turns'][-1]['job'], self.job)
        plan = approvals.scope(self.w.job(self.job))
        self.assertEqual(plan['input'], sorted(['read', n] for n in names))
        self.assertEqual(set(plan['sources']), set(names))
        self.assertEqual(plan['outputs'], [output] if output else [])
        self.assertFalse(self.w.milestones(self.job))
        status = row_state(self.w, self.job)
        self.assertEqual(status['state'], 'planned')
        self.assertEqual(status['review'], 'pending' if output else '')
        self.assertEqual(bool(status['ticket']), bool(output))
        return view

    def need_selection(self, text, **options):
        old = self.a.index()
        count = self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone()
        with self.assertRaises(binding61.NeedSources) as error:
            self.ask(text, **options)
        self.assertEqual(binding61.picker_event(error.exception, self.request),
                         dict(pick61=True, request61=13, thread47=options.get('thread47', '')))
        self.assertFalse(self.jobs or self.views)
        self.assertEqual(self.a.index(), old)
        self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM workflows').fetchone(), count)

    def test_chat_and_examples_do_not_scan_or_attach(self):
        self.add_more()
        reply = dict(choices=[dict(finish_reason='stop', message=dict(content='chat stub'))])
        for text in ('What makes a rainbow visible?', '请解释一下文件名和扩展名的区别。',
                     '比如“Willow.md”，这里的后缀是什么意思？', 'Translate this sentence: Read Atlas.txt.',
                     '起草一条道谢短信，不要发送。'):
            with self.subTest(text=text), self.watch(scan=False), \
                    patch('agent.listing', side_effect=AssertionError('listing')), \
                    patch.object(qwen, 'api', return_value=reply) as transport:
                self.ask(text)
                transport.assert_called_once()
                self.assertFalse(self.jobs)
                view, = self.views
                self.assertEqual(view['turns'][-1]['reply'], 'chat stub')
                self.assertFalse(view['files'] or view['sources'] or view['jobs'])

    def test_missing_prior_or_attached_sources_stop_before_scan(self):
        self.add_more()
        for text in ('查一下刚才选中的文件里写的日期。', 'Summarize the attached document.',
                     '先问我再读取“Atlas.txt”。', 'Read all files except the last one.'):
            with self.subTest(text=text), self.watch(scan=False):
                self.need_selection(text)

    def test_explicit_picker_resubmission_and_thread_scope(self):
        self.add_more()
        with self.watch(scan=False):
            self.need_selection(self.question)
        with self.watch(self.names):
            self.ask(self.question, attachments=self.names.copy())
            view = self.preview(self.names)
            self.assertEqual([f['path'] for f in view['files']], self.names)
            self.c.perform(dict(action='resume', id=self.job), self.assertIsNotNone)
        self.assertEqual(details(self.w, self.job)['answer'], '松山｜王蕾\n东苑｜秋临')
        history = self.a.view(self.w, view['id'])
        self.assertEqual(history['reuse59']['names'], self.names)
        self.assertEqual([s['path'] for s in history['sources'] if s['cited']], self.names)
        with self.watch(scan=False):
            self.need_selection('编号呢？', thread47=view['id'])
            self.need_selection('刚才那几份里的编号呢？', thread47='')

    def test_literal_single_unquoted_source(self):
        self.add_more()
        with self.watch(['Atlas.txt']):
            self.ask('Who is the lead in Atlas.txt?')
        view = self.preview(['Atlas.txt'])
        self.assertEqual([f['path'] for f in view['files']], ['Atlas.txt'])

    def test_explicit_pair_ignores_other_documents(self):
        self.add_more()
        with self.watch(self.names):
            self.ask('请比较“Willow.md”和“Atlas.txt”中的编号。')
        view = self.preview(self.names)
        self.assertCountEqual([f['path'] for f in view['files']], self.names)

    def test_single_candidate_ceases_to_be_unique(self):
        text = 'Summarize this file.'
        with self.watch([self.willow.name]):
            self.ask(text)
        self.preview([self.willow.name])
        self.add_more()
        with self.watch():
            self.need_selection(text)

    def test_explicit_exclusion_even_with_just_one_candidate(self):
        with self.watch(scan=False):
            self.need_selection('不要读取“Willow.md”，先等我选择。')

    def test_whole_workspace_only_when_requested(self):
        self.add_more()
        all_files = self.names + [self.extra.name]
        with self.watch(all_files):
            self.ask('Summarize every file in this workspace.')
        self.preview(all_files)
        with self.watch():
            self.need_selection('Summarize every file in this workspace except Garden.txt.')

    def test_named_creation_preview_keeps_scope_and_waits(self):
        self.add_more()
        with self.watch(['Atlas.txt']):
            self.ask('请按“Atlas.txt”中的信息新建“核对.txt”，写下站点和负责人。')
        self.preview(['Atlas.txt'], '核对.txt')
        self.assertFalse((self.root / '核对.txt').exists())

    def test_selected_creation_requires_current_approval(self):
        self.add_more()
        target = self.root / '核对.txt'
        self.ask('新建“核对.txt”。按文件提及顺序，每个文件一行，每行格式为「站点｜编号」，只写原值，不加标题。',
                 attachments=self.names.copy())
        self.preview(self.names, target.name)
        with self.assertRaises(ValueError):
            self.c.perform(dict(action='approve', id=self.job, ticket='wrong'), self.assertIsNotNone)
        self.assertEqual(row_state(self.w, self.job)['review'], 'pending')
        self.assertFalse(target.exists())
        ticket = row_state(self.w, self.job)['ticket']
        self.c.perform(dict(action='approve', id=self.job, ticket=ticket), self.assertIsNotNone)
        self.assertEqual(target.read_text(encoding='utf8'), '松山｜0017\n东苑｜0052')


class Dispatch(TestCase):
    def test_picker_event_not_replayed_for_other_modes(self):
        event = binding61.picker_event
        err = binding61.NeedSources('Never send this text back as metadata.')
        req = dict(action='ask', text='private question', request61=3)
        self.assertEqual(event(err, req), dict(pick61=True, request61=3, thread47=''))
        self.assertFalse(event(ValueError(), req))
        for update in (dict(temporary47=True), dict(once48='unused'), dict(attachments=['A.txt']),
                       dict(mode='chat'), dict(thread47='invalid'), dict(request61=True), dict(action='approve')):
            with self.subTest(update=update):
                self.assertFalse(event(err, dict(req, **update)))

    def test_device_and_browser_requests_distinct_from_quoted_prose(self):
        from orchestration import routes_here
        for text in ('查看监控软件的设备状态。', '请用浏览器汇总到货情况并生成日报。'):
            with self.subTest(text=text):
                self.assertTrue(routes_here(dict(action='ask', text=text)))
                self.assertEqual(binding61.initial(text, dispatch=True), ('auto', None))
                quoted = '翻译以下句子：' + text
                self.assertEqual(binding61.initial(quoted, dispatch=True), ('chat', None))
