"""Guided conversation layered on the existing permission and checkpoint engine."""
import re
from copy import deepcopy
from pathlib import Path
from agent import require
from journal import SECRET
from pipeline import headings,heading
from mission24 import pick,signatures,seal
from mission_plan24 import candidates,plan,KINDS
from resume25 import Resumable,STABLE
from requirements26 import (initial,extract,update,question,summary,canonical,guided,
                            validate_text,OUTPUT,smart_summary)

EDIT=tuple(STABLE)
def ordinal(text):
    match=re.fullmatch(r'(?:就|请)?(?:用|选|选用|选择)?第?([一二三四五六七八九十]|\d{1,3})(?:个|份|项|条|种)?[。！]?',text)
    if not match:return None
    n=match[1]
    return int(n)-1 if n.isdigit() else '一二三四五六七八九十'.index(n)

def delta(a,b):
    a,b=dict(summary(a)),dict(summary(b))
    return [[k,a.get(k,'无'),b.get(k,'无')] for k in dict.fromkeys([*a,*b]) if a.get(k)!=b.get(k)]

class Dialogue(Resumable):
    def __init__(self,*args,**kwargs):
        self.recent=None
        super().__init__(*args,**kwargs)

    def forget(self):
        self.brief=None
        self.prompt=None
        self.carry=None

    def detach(self):
        self.forget()
        super().detach()

    def put(self,phase,value=None):
        if value and self.brief and phase in ('work','plan') and 'dialog26' not in value:
            value=dict(value,dialog26=self.brief)
        super().put(phase,value)

    def choose(self,m):
        super().choose(m)
        point=self.ledger.get(self.key,self.rev)[2]
        self.brief=point.get('dialog26')
        if self.brief and self.brief['draft']:
            self.show(self.brief,save=False)

    def examples(self):
        pairs=[]
        def add(label,g,v):
            if not (g and v and heading(g) and heading(v) and not SECRET.search(g+v)):return
            if not any(row[1:]==(g,v) for row in pairs):pairs.append((label,g,v))
        if self.recent:add('上次完成',*self.recent)
        for row in self.book.view():
            if row['active'] and 'table' in row['steps']:
                _,s,_=self.book.get(row['id'])
                add('技能「'+row['name']+'」',s['group'],s['measure'])
        for x in self.ledger.items()[:8]:
            if x['id']==self.key or x['phase']!='work':continue
            try:d=self.ledger.get(x['id'],x['rev'])[2]['data']
            except ValueError:continue
            t=d.get('table')
            if t:add('任务 #'+str(x['id']),t['group'],t['measure'])
        return pairs[:5]

    def ask(self,f):
        return question(f,candidates(self.root),signatures(self.bot),self.examples())

    def show(self,brief,save=True):
        f=brief['facts']
        q=self.ask(f)
        title=brief['first']
        if save:
            self.put('plan',dict(data=dict(goal=title,done=[],steps=['clarify']),version=None,dialog26=brief))
        self.reset()
        self.brief,self.prompt=brief,q
        turns=brief['turns']
        self.data.update(goal=title,steps=['clarify'],field=q['field'],choices=[x[0] for x in q['items']],
            facts=summary(f),turns=[[v['question'],v['reply']] for v in turns],canUndo=len(turns)>1,
            changes=delta(brief['before'],f) if brief.get('before') is not None else [],
            revised='before' in brief, canReuse=self.compatible(f))
        self.wait('clarify',q['text'])

    def from_plan(self):
        p=self.p
        f=initial()
        slots=self.choice if self.choice is not None else [
            dict(kind=s['kind'],path=s['options'][0] if len(s['options'])==1 else s['wanted']) for s in p['slots']]
        for s in slots:
            if s['kind']=='doc':
                f['document']=True
                if s['path']:f['docs'].append(s['path'])
            else:
                f.update(table=True,source=s['path'],exact=self.choice is not None)
                if s['kind']=='web':f['channel']=p['channel']
        skill=p['skill']
        if self.choice is not None:f['exactDocs']=list(f['docs'])
        if not skill and len(p.get('options',[]))==1:skill=p['options'][0]
        t=self.data.get('table') or {}
        f.update(out=p['out'],gate=p['gate'],link=p['link'],dest=self.data['dest'] if self.bound else p['dest'],
                 desktop=bool(skill or p.get('options')),skill=skill['name'] if skill else '',
                 group=t.get('group',p['group']),measure=t.get('measure',p['measure']))
        if f['table'] and not (f['group'] and f['measure']):f['later']=True
        return f

    def snapshot(self,f):
        # An in-memory optimization only. Never carry a window result, an approval or a report.
        if not (self.bound and self.data['table'] and self.inputs and not self.data['documents']):return None
        if self.bound!=seal([self.p,self.choice]) or self.clock()>=self.expires:return None
        return deepcopy(dict(facts=f,inputs=self.inputs,table=self.data['table'],groups=self.groups,
                             engine=self.data.get('engine',''),visual=self.data.get('visual',''),expires=self.expires))

    def compatible(self,f):
        return bool(self.carry and self.clock()<self.carry['expires'] and all(
            f[k]==self.carry['facts'][k] for k in ('table','source','channel','link','group','measure','later')))

    def advance(self):
        cache=self.carry
        self.carry=None
        if cache and self.brief and self.pending[:2] in (['sheet','table'],['web','table']):
            f=self.brief['facts']
            table=next(x for x in self.choice if x['kind']!='doc')
            if (self.clock()<cache['expires'] and table['path']==f['source'] and
                all(f[k]==cache['facts'][k] for k in ('source','channel','link','group','measure','later'))):
                self.remember(cache['inputs'])
                self.live()
                self.data.update(table=cache['table'],engine=cache['engine'],visual=cache['visual'])
                self.groups=cache['groups']
                self.data['done']=self.pending[:2]
                self.pending=self.pending[2:]
                self.note('新授权已核对原件，沿用已完成的读取和核算，重新判断后续条件')
        return super().advance()

    def table(self):
        if not self.brief:return super().table()
        f=self.brief['facts']
        names=headings(self.grid)
        from amount34 import numeric as numeric_columns
        numeric=numeric_columns(self.grid)
        require(numeric,'明细中没有可求和的数字列')
        if not f['later'] and f['group'] in names and f['measure'] in numeric:
            return self.apply_columns(f['group'],f['measure'])
        self.data.update(names=names,numeric=numeric,proposed=[f['group'],f['measure']])
        self.wait('columns','已读取表头，请指定分组和合计列。' if f['later'] else '原先的列名与本次明细不符，请按实际表头选择。')

    def done(self,msg):
        t=self.data.get('table')
        super().done(msg)
        if t:self.recent=(t['group'],t['measure'])
        self.forget()

    def begin(self,goal,*,smart_table=False):
        require(not self.key and self.state in ('idle','done','failed'),'请先暂存当前任务')
        text=validate_text(goal)
        f=initial()
        p=extract(self.root,f,text,'start',candidates(self.root),signatures(self.bot),self.model)
        brief=dict(first=text,facts=update(f,p),draft=True,turns=[dict(question='任务目标',reply=text,prior=f)])
        if smart_table:brief['smartTable']=True
        self.forget()
        self.show(brief)

    def change(self,m):
        cmd=m['cmd']
        editing=cmd=='amend26'
        self.check(m,EDIT if editing else ['clarify'])
        if self.key:self.ledger.verify(self.key,self.rev)
        require(self.phase!='publishing','当前交付待核验，不能修改')
        if editing:
            f=self.from_plan()
            goal=self.data['goal']
            brief=dict(first=goal,facts=f,draft=True,before=f,turns=[dict(question='原计划',reply=goal,prior=f)])
            field,title='edit','补充或变更'
        else:
            brief=deepcopy(self.brief)
            f=brief['facts']
            field,title=self.prompt['field'],self.prompt['text']
        turns=brief['turns']
        if cmd=='undo26':
            require(len(turns)>1,'没有更早的补充')
            brief['facts']=turns.pop()['prior']
            return self.show(brief)
        if cmd=='reload26':return self.show(brief)
        if cmd=='build26':
            require(field=='ready','请先补齐当前要求')
            return self.build()
        if cmd=='pick26':
            answer,patch=pick(self.prompt['items'],m.get('index'))
        else:
            answer=validate_text(m.get('text'))
            n=ordinal(answer) if not editing else None
            if n is not None:
                label,patch=pick(self.prompt['items'],n)
                answer+=' · '+label
            elif field=='columns' and re.fullmatch('(?:按|沿用|和)?上次(?:一样|那样|的分组|的规则|的做法)?',answer):
                recipes=[x for x in self.prompt['items'] if 'group' in x[1]]
                require(len(recipes)==1,'没有唯一的历史分组，请明确选择或写出两列')
                label,patch=recipes[0]
                answer+=' · '+label
            else:
                patch=extract(self.root,f,answer,field,candidates(self.root),signatures(self.bot),self.model)
        if field=='columns' and (cmd=='pick26' or ' · ' in answer) and 'group' in patch:
            require(any(item==patch for _,item in self.ask(f)['items']),'分组建议已变化，请刷新候选')
        new=update(f,patch)
        require(new!=f,'没有识别出明确变化，请按当前问题补充，或直接选择下方选项')
        if editing:self.carry=self.snapshot(f)
        turns.append(dict(question=title,reply=answer,prior=f))
        if len(turns)>13:turns.pop(1)
        brief['facts']=new
        self.show(brief)
        if (self.prompt['field'] in ('output','ready')
                and smart_summary(brief,picked_columns=field=='columns' and cmd=='pick26')):
            return self.build(default_read=not new['out'])

    def build(self,*,default_read=False):
        f=self.brief['facts']
        # Keep the original draft available if compilation fails or candidates change.
        if default_read:f=update(f,dict(out='read'))
        if self.ask(f)['field']!='ready':return self.show(self.brief)
        goal=canonical(f)
        p=plan(self.root,goal,signatures(self.bot),self.model)
        wanted=([f['source']] if f['table'] else [])+f['docs']
        require([x['wanted'] for x in p['slots']]==wanted and p['out']==f['out'] and p['gate']==f['gate']
                and p['dest']==f['dest'] and p['link']==f['link'] and (not f['channel'] or f['channel']==p['channel'])
                and [x['name'] for x in p['options']]==([f['skill']] if f['desktop'] else []),
                '计划与已确认的范围不符，请核对材料、条件、窗口与输出')
        for s in p['slots']:
            require(s['wanted'] in s['options'],'材料清单已经改变，请刷新候选')
            s['options']=[s['wanted']]
        p.update(group=f['group'],measure=f['measure'])
        self.brief=dict(self.brief,draft=False,facts=f)
        if default_read:self.brief['defaultRead26']=True
        self.reset()
        self.p=p
        self.data.update(goal=goal,events=['已根据本轮补充重新核对范围，等待独立授权'])
        if self.brief.get('defaultRead26'):self.data['defaultRead26']=True
        try:self.review()
        except Exception:
            self.wait('failed','计划保存失败，请返回原断点')
            raise

    def replan(self):
        if self.brief:return self.build()
        return super().replan()

    def act(self,m):
        cmd=m.get('cmd')
        if cmd=='discuss26' or (cmd=='start' and guided(m.get('goal'))):
            return self.begin(m.get('goal'),smart_table=cmd=='start' and m.get('smartTable') is True)
        if cmd in ('reply26','amend26','undo26','pick26','build26','reload26'):
            return self.change(m)
        if self.brief and cmd=='refresh' and self.state in ('review','missing','failed'):
            self.check(m,['review','missing','failed'])
            require(self.phase!='publishing','交付待复核')
            if self.brief['draft']:return self.show(self.brief)
            return self.build()
        if cmd in ('start','reuse') and not self.key:self.forget()
        return super().act(m)
