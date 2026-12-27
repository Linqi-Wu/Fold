"""Read-only workspace, source and Git checks. Uses temporary data only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os
import queue
import subprocess

import panels47 as panels


class SidePanels(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.workspace = self.folder/'Workspace'
        self.workspace.mkdir()
        self.panel = panels.Panels(self.workspace, None)

    def test_files_are_inert_and_scoped(self):
        html = '<script>bad()</script>'
        (self.workspace/'page.html').write_text(html, encoding='utf8')
        (self.folder/'outside.txt').write_bytes(b'private')
        (self.workspace/'file.exe').write_bytes(b'not text')
        self.assertEqual(panels.preview(self.workspace, 'page.html')['text'], html)
        for path in ['file.exe','../outside.txt',str(self.folder/'outside.txt'),None,'missing.md']:
            with self.assertRaises(panels.PanelError):
                panels.preview(self.workspace,path)

    def test_bounded_file_preview(self):
        (self.workspace/'notes.md').write_bytes(b'x'*50000)
        d = self.panel.handle(dict(cmd='preview',name='notes.md'))
        self.assertTrue(d['clipped'])
        self.assertEqual(len(d['text']), 12000)

    def test_office_table(self):
        from office_tools import sheet_bytes
        data=sheet_bytes('[["Team","Total"],["West",12]]')
        (self.workspace/'sum.xlsx').write_bytes(data[0] if isinstance(data,tuple) else data)
        self.assertIn('West  12',panels.preview(self.workspace,'sum.xlsx')['text'])

    def test_citations_are_from_completed_reads(self):
        steps=[dict(op=op,path=f'{i}.txt',ref=f'R{i}') for i,op in enumerate(
            ('read','read','web','read','create','analyze','read'),1)]
        marks={1:dict(state='done',result=dict(text='header\nread line\nother')),
               2:dict(state='waiting',result=dict(text='planned')),
               3:dict(state='done',result=dict(title='Title',source='https://example.org/a?key=x#b',text='source')),
               4:dict(state='done',result=dict(error='failed')),
               5:dict(state='done',result=dict(text='my output')),
               6:dict(state='done',result=dict(refs=['R1-2','R1-999','R2-1']))}
        result=panels.sources(steps,marks)
        self.assertEqual([row['step'] for row in result],[1,3])
        self.assertEqual(result[0]['excerpt'],'R1-2  read line')
        self.assertTrue(result[0]['cited'])
        self.assertFalse(result[1]['cited'])
        self.assertEqual(result[1]['path'],'https://example.org/a')
        self.assertTrue(result[1]['web'])

    def test_sources_are_frozen(self):
        steps=[dict(op='read',path='file.txt')]
        (self.workspace/'file.txt').write_bytes(b'current file')
        data=panels.sources(steps,{1:dict(state='done',result={'text':'original file'})})
        self.assertEqual(data[0]['excerpt'],'original file')
        self.assertEqual(panels.sources(steps,{}),[])

    def test_bridge_returns_serial_and_handles_errors(self):
        result=queue.Queue()
        self.panel.send=lambda kind,**data: result.put((kind,data))
        self.panel.submit(dict(cmd='preview',name='missing.txt',request=42))
        self.assertEqual(result.get(timeout=5),('panels47',dict(request=42,error='missing')))
        (self.workspace/'readme.md').write_bytes(b'example')
        self.panel.submit(dict(cmd='preview',name='readme.md',request=43))
        kind,answer=result.get(timeout=5)
        self.assertEqual((kind,answer['request'],answer['text']),('panels47',43,'example'))

    def test_unknown_commands_and_unscoped_repositories(self):
        for name in ['.',str(self.workspace),str(self.workspace/'..'),r'\\example\share']:
            with self.assertRaises(panels.PanelError):
                self.panel.handle(dict(cmd='status',root=name))
        for cmd in ('diff','commit','push','add','delete'):
            with self.assertRaises(panels.PanelError):
                self.panel.handle(dict(cmd=cmd,index=0,root=str(self.workspace)))

    def git(self,*args):
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
        env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',GIT_TERMINAL_PROMPT='0')
        return subprocess.check_output([panels.git_executable(),'-c','user.name=Fold Test',
            '-c','user.email=fold@example.invalid','-c','core.hooksPath='+os.devnull,*args],
            cwd=self.workspace,env=env,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

    def test_real_git_status_diff_history_and_no_changes(self):
        self.git('init','-b','test')
        base=str(self.workspace)
        self.assertEqual(self.panel.handle(dict(cmd='status',root=base))['history'],[])
        path=self.workspace/'文件 1.txt'
        path.write_bytes(b'first\n')
        self.git('add','--',path.name)
        self.git('commit','-m','First <body>')
        path.write_bytes(b'next\n')
        self.git('add','--',path.name)
        path.write_bytes(b'latest\n')
        (self.workspace/'fresh.txt').write_bytes(b'new\n')
        index=self.workspace/'.git/index'
        before=(index.read_bytes(),index.stat().st_mtime_ns,self.git('rev-parse','HEAD'))
        status=self.panel.handle(dict(cmd='status',root=base))
        self.assertEqual(status['branch'],'test')
        self.assertEqual(status['history'][0]['subject'],'First <body>')
        diffs={row['part']:self.panel.handle(dict(cmd='diff',index=i,root=base))['text']
               for i,row in enumerate(status['changes'])}
        self.assertIn('+latest',diffs['work'])
        self.assertIn('+next',diffs['index'])
        self.assertIn('+new',diffs['new'])
        self.assertIn('+first',self.panel.handle(dict(cmd='commit',root=base,index=0))['text'])
        self.assertEqual((index.read_bytes(),index.stat().st_mtime_ns,self.git('rev-parse','HEAD')),before)
        self.assertEqual(path.read_bytes(),b'latest\n')
        for index in (-1,3,'1',True):
            with self.assertRaises(panels.PanelError):
                self.panel.handle(dict(cmd='diff',index=index,root=base))
        with self.assertRaises(panels.PanelError):
            self.panel.handle(dict(cmd='diff',index=0,root=str(self.folder)))

    def test_repo_helpers_are_not_used(self):
        self.git('init')
        self.git('config','filter.example.clean','disabled')
        with self.assertRaisesRegex(panels.PanelError,'filters'):
            self.panel.handle(dict(cmd='status'))

    def test_git_missing(self):
        self.git('init')
        with patch.object(panels,'git_executable',side_effect=panels.PanelError('nogit')):
            with self.assertRaisesRegex(panels.PanelError,'nogit'):
                self.panel.handle(dict(cmd='status'))
