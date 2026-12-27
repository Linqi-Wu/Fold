"""Faults for the isolated --test stage17-* host. No daily settings or binaries are changed."""
import re
from pathlib import Path
from recovery import RecoveryConductor
from web_tools import BrowserUnavailable
from server import RUN

class TestHost(RecoveryConductor):
    def __init__(self,root,db,secondary):
        path=Path(root).resolve()
        if not (secondary and path.name=='Workspace' and path.parent.parent==RUN.resolve() and
                re.fullmatch(r'stage17-\d{8}-\d{6}',path.parent.name)):
            raise ValueError('只支持独立的第十七阶段测试目录')
        self.counts=dict(browser=0,compress=0,publish=0,xlsx=0,docx=0)
        super().__init__(root,db,secondary)
    def start_browser(self,*args):
        self.counts['browser']+=1
        if self.counts['browser']==1:raise BrowserUnavailable('simulated launch fault')
        return super().start_browser(*args)
    def generate(self,kind):
        self.counts[kind]+=1
        return super().generate(kind)
    def compress(self):
        self.counts['compress']+=1
        if self.counts['compress']==1:raise TimeoutError('simulated ZIP timeout')
        return super().compress()
    def publish(self):
        self.counts['publish']+=1
        if self.counts['publish']==1:
            dest=self.target(self.data['dest'])
            dest.mkdir()
            with (dest/'原有内容.txt').open('x',encoding='utf8') as f:f.write('保留这份材料')
        return super().publish()
    def view(self):
        return {**super().view(),'testCounts':dict(self.counts)}
