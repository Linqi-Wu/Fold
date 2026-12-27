"""Local, typed preferences and data-independent recipes over verified workflows."""
import json,re
from collections import Counter,defaultdict
from pathlib import Path
from agent import require
from journal import now,SECRET
from planning import dumps,valid_goal
from autonomy import READ,WRITE,OPS

COMMANDS=('/偏好','/停用偏好','/记忆','/学习建议','/采纳','/学技能','/技能','/停用技能','/启用技能','/技能规划','/运行技能')
OPTIONS={'报告格式':('Word','PDF','Markdown','TXT'),'保存方式':('后台保存','视觉保存'),'答复风格':('简短','分点')}
FORMATS={'.docx':'Word','.pdf':'PDF','.md':'Markdown','.txt':'TXT'}
TITLES={'sum':'表格汇总','extract':'逐行摘录','summary':'材料摘要'}
BLANK=r'(新建|创建|生成|导出)(一份|一个)?(报告|简报)(?=[，,。 ]*(?:(?:双模型)?视觉保存|后台保存)?[。 ]*$)'
NAME=r'[\w\u4e00-\u9fff-]{1,24}'
def label(text,maxlen=32):
    require(type(text)==str and 1<=len(text)<=maxlen and text==text.strip() and
        re.fullmatch(r'[\w（）()· -]+',text) and not SECRET.search(text),'名称或参数含不支持的字符或敏感信息')
    valid_goal(text)
    require(not re.search('新建|生成|创建|写入|运行|导出|另存|保存|上传|确认|打开|文件夹|目录|点击|执行|删除|授权|密码',text),'名称或参数中不能包含执行指令')
    return text

def verify_recipe(r):
    keys={'kind','inputs','outputs','metric','group','gate','visual'}
    require(type(r)==dict and set(r)==keys and r['kind'] in TITLES and type(r['visual'])==bool,'技能结构错误')
    for key,limit,allowed in [('inputs',8,READ),('outputs',5,WRITE)]:
        vals=r[key]
        require(type(vals)==list and 1<=len(vals)<=limit and all(type(v)==str and v in allowed for v in vals),'技能格式不可用')
    if r['kind']=='sum':
        require(r['inputs']==['.xlsx'],'汇总技能只允许表格来源')
        label(r['metric'])
        if r['group']!='':label(r['group'])
        require(r['group']!=r['metric'],'分组和合计列不能相同')
        gate=r['gate']
        if gate is not None:
            require(type(gate)==list and len(gate)==2 and gate[0] in OPS and type(gate[1])==str and
                    re.fullmatch(r'-?\d{1,12}(?:\.\d{1,4})?',gate[1]),'条件无效')
    else:
        require(r['metric']==r['group']=='' and r['gate'] is None and '.xlsx' not in r['outputs'],'技能参数异常')
    return r

def describe(r):
    verify_recipe(r)
    what=TITLES[r['kind']]
    if r['kind']=='sum':
        what+=' · '+('按'+r['group']+'分组，' if r['group'] else '')+'合计'+r['metric']
        if r['gate']:what+='，仅当总数'+''.join(r['gate'])+'时新建'
    elif r['kind']=='extract':what+=' · 每次指定匹配关键词'
    return what+'　'+' / '.join(r['inputs'])+' → '+'、'.join(r['outputs'])+('　视觉保存' if r['visual'] else '')

def recipe(w,n,live=False):
    """Derive only from verified steps. Never retain material, sample answers or paths."""
    job=w.job(n)
    require(job['status']=='done','只可学习已完成的任务')
    steps=job['steps']
    auto=steps[0].get('auto')
    require(auto or any(s['op']=='aggregate' and s.get('office') for s in steps),'请选择已完成的自主任务或办公汇总')
    marks=w.milestones(n)
    require(len(marks)==len(steps) and all(marks.get(k,{}).get('state')=='done' for k in range(1,len(steps)+1)),'存在未核验步骤')
    creates=[(k,s) for k,s in enumerate(steps,1) if s['op']=='create']
    require(creates and all(marks[k]['hash'] for k,s in creates),'没有可学习的已核验产物')
    log=[e for e, in w.db.execute('select event from workflow_log where job=? order by rowid',(n,))]
    require(log.count('created')==len(creates) and 'failed' not in log and 'reconciled' not in log,'请选全部一次完成或正常暂停后继续的任务')
    require('记事本' not in job['goal'] and all(s.get('tool')!='notepad' for _,s in creates),'独立应用窗口动作不录入技能')
    if live:w.check(job,marks)
    stage=next(((k,s) for k,s in enumerate(steps,1) if s['op'] in ('aggregate','analyze')),None)
    require(stage,'没有分析步骤')
    k,s=stage
    mode=s.get('tool','sum')
    if mode=='draft':
        require(re.search('摘要|概括|总结|归纳',steps[0]['control']['intent']),'开放式问答暂不录入技能')
        mode='summary'
    ctl=steps[0].get('control',{})
    outputs=[Path(s['path']).suffix.lower() for _,s in sorted(creates,key=lambda t:t[1].get('ref',str(t[0])))]
    r={'kind':mode,'inputs':sorted({Path(p).suffix.lower() for p in job['sources']}),'outputs':outputs,
       'metric':'','group':'','gate':None,'visual':'holo_verified' in log}
    if mode=='sum':
        result=marks[k]['result']
        t=result['table'] if auto else result
        r.update(metric=t['measure'],group=t['group'],gate=ctl.get('gate'))
    return verify_recipe(r)

def paths(value):
    items=[x.strip().strip('“”"') for x in re.split('[、;；]',value)]
    require(all(p and not re.search(r'["“”「」《》|\r\n]',p) for p in items),'使用完整相对路径，多个名称用顿号分隔')
    return items

def compile_goal(r,params):
    """Bind fresh paths to data slots. All paths are checked again by the stage 6 planner."""
    verify_recipe(r)
    mode=r['kind']
    require(len(params)==(3 if mode=='extract' else 2),'格式为 技能名 | 新来源 | 新目标。摘录技能末尾再加 | 关键词')
    dst=paths(params[1])
    require([Path(p).suffix.lower() for p in dst]==r['outputs'],'请按技能要求提供新目标，格式依次为 '+'、'.join(r['outputs']))
    quoted=lambda items:'、'.join('“'+p+'”' for p in items)
    if params[0].startswith('目录='):
        folder=paths(params[0][3:])
        require(mode=='sum' and len(folder)==1 and folder[0] not in ('.','..'),'只能为表格汇总指定单个子目录')
        src='汇总'+quoted(folder)+'文件夹中的所有 Excel'
    else:
        names=paths(params[0])
        require(1<=len(names)<=8 and all(Path(p).suffix.lower() in r['inputs'] for p in names),'请提供 1 至 8 份技能支持的来源文件')
        src='读取'+quoted(names)
    if mode=='sum':
        operation=('按'+r['group']+'分组，' if r['group'] else '')+'合计'+r['metric']
        if r['gate']:operation+='，若总数'+''.join(r['gate'])+'则'
        else:operation+='，'
    elif mode=='extract':operation='提取包含“'+label(params[2],50)+'”的原文行，'
    else:operation='根据材料概括主要内容，'
    goal=src+'，'+operation+'新建'+quoted(dst)+('，双模型视觉保存' if r['visual'] else '')+'。'
    valid_goal(goal)
    return goal

class Library:
    def __init__(self,w):
        self.w=w
        self.db=w.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS preferences(
            id INTEGER PRIMARY KEY, key TEXT NOT NULL, choice TEXT NOT NULL, origin TEXT NOT NULL, stamp TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS recipes(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, origin INTEGER NOT NULL, spec TEXT NOT NULL,
            active INTEGER NOT NULL, stamp TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS skill_runs(
            job INTEGER PRIMARY KEY, skill INTEGER NOT NULL);
        """)
    def prefs(self):
        rows=self.db.execute('select key,choice from preferences where id in (select max(id) from preferences group by key)')
        return {key:v for key,v in rows if key in OPTIONS and v in OPTIONS[key]}
    def remember(self,payload,origin='手动'):
        k,sep,v=payload.partition('=')
        k,v=k.strip(),v.strip()
        require(sep and k in OPTIONS,'可选项为 '+self.choices())
        v=next((q for q in OPTIONS[k] if q.casefold()==v.casefold()),'')
        require(v,'可选值为 '+'、'.join(OPTIONS[k]))
        with self.db:
            current=self.prefs().get(k)
            if v==current:return '已记住相同偏好，无需重复保存。'
            require(not current,'已有偏好，保留原设置。修改前请先输入 /停用偏好 '+k)
            self.db.execute('insert into preferences(key,choice,origin,stamp) values(?,?,?,?)',(k,v,origin,now()))
        return '已记住 '+k+'='+v+'。从新规划的任务开始使用。'
    def choices(self):return '　'.join(k+'（'+'、'.join(v)+'）' for k,v in OPTIONS.items())
    def apply(self,goal,skill=None):
        prefs=self.prefs()
        used={}
        if not skill and '报告格式' in prefs and re.search(BLANK,goal):
            fmt=prefs['报告格式']
            goal=re.sub(BLANK,lambda m:m[1]+(m[2] or '')+' '+fmt+' '+m[3],goal,count=1)
            used['报告格式']=fmt
        style=prefs.get('答复风格')
        if style and not re.search('一句话|简短|简洁|详细|分点|逐条|列表|逐字|原样|只回答|只返回|不要|格式|字以内',goal):
            used['答复风格']=style
        return goal,used
    def bind(self,goal,steps,used,skill):
        first=steps[0];c=first['control']
        if not any(s.get('tool')=='draft' for s in steps):used.pop('答复风格',None)
        if not skill and any(s['op']=='create' for s in steps) and not re.search('视觉保存|双模型|后台保存|不要|无需|禁止|不用|不弹窗',goal):
            mode=self.prefs().get('保存方式')
            if mode:
                used['保存方式']=mode
                c['visual']=mode=='视觉保存'
        if skill:
            sid,name,r=skill
            action=next(s for s in steps if s['op']=='analyze')
            require(action['tool']==('draft' if r['kind']=='summary' else r['kind']),'计划偏离技能，停止')
            require((list(c['gate']) if c['gate'] else None)==r['gate'] and c['visual']==r['visual'],'保存方式或条件与技能不符')
            require(all(s.get('tool')!='notepad' for s in steps),'技能不操作记事本窗口')
            first['skill']={'id':sid,'name':name,'spec':r}
        if used:first['preferences']=used
    def log(self,n,first):
        if first.get('skill'):
            r=first['skill']
            self.db.execute('insert into skill_runs(job,skill) values(?,?)',(n,r['id']))
            self.w.log(n,0,'auto 复用技能 '+r['name']+'，按本次来源重新规划')
        for k,v in first.get('preferences',{}).items():self.w.log(n,0,'auto 应用偏好 '+k+'='+v)
    def fetch(self,name,active=True):
        row=self.db.execute('select id,spec,active from recipes where name=?',(name,)).fetchone()
        require(row,'技能不存在，输入 /技能 查看名称')
        require(not active or row[2],'技能已停用，任务不会继续')
        return row[0],name,verify_recipe(json.loads(row[1]))
    def validate(self,record):
        i,name,r=self.fetch(record['name'])
        require(i==record['id'] and r==record['spec'],'技能已变化，请重新规划')
    def learn(self,payload):
        val,_,name=payload.partition(' ')
        name=name.strip()
        require(val.isdigit(),'格式为 /学技能 已完成任务编号 技能名')
        n=int(val)
        with self.w.lock(n):
            r=recipe(self.w,n,live=True)
            if not name:return describe(r)+'\n仅预览。输入 /学技能 '+val+' 技能名 保存。'
            require(re.fullmatch(NAME,name) and not SECRET.search(name),'技能名仅支持 1 至 24 个汉字、字母、数字、下划线或短横线')
            with self.db:
                require(not self.db.execute('select 1 from recipes where name=?',(name,)).fetchone(),'已有同名技能，未覆盖')
                self.db.execute('insert into recipes(name,origin,spec,active,stamp) values(?,?,?,1,?)',(name,n,dumps(r),now()))
        return '已学习 '+name+'　'+describe(r)+'\n'+self.usage(name,r)
    def usage(self,name,r):
        inputs='来料.xlsx' if r['kind']=='sum' else '材料'+r['inputs'][0]
        outputs='、'.join('结果'+str(i)+v for i,v in enumerate(r['outputs'],1))
        return '/技能规划 '+name+' | '+inputs+' | '+outputs+(' | 关键词' if r['kind']=='extract' else '')
    def skills(self,name=''):
        rows=self.db.execute('select id,name,origin,spec,active from recipes where name=? or ?="" order by id desc',(name,name))
        info=[]
        for sid,title,source,body,active in rows:
            r=verify_recipe(json.loads(body))
            counts=Counter(s for s, in self.db.execute('select w.status from workflows w join skill_runs r on w.id=r.job where r.skill=?',(sid,)))
            info.append(title+'　'+('启用' if active else '停用')+'　来自任务 #'+str(source)+'　完成 '+str(counts['done'])+' 次，待处理 '+str(counts['failed'])+' 次\n'+describe(r))
            if name:info.append(self.usage(title,r))
        return '\n'.join(info) or '未找到技能。先用 /学技能 编号 预览。'
    def candidates(self):
        """Only successful, distinct inputs count. Never treat our own defaults as evidence."""
        seen=set();combos=defaultdict(list);formats=[]
        names={body for body, in self.db.execute('select spec from recipes')}
        rows=self.db.execute("select id from workflows where status='done' order by id desc limit 60").fetchall()
        for (n,) in rows:
            job=self.w.job(n)
            first=job['steps'][0]
            if first.get('skill') or not (first.get('auto') or first.get('office')):continue
            try:r=recipe(self.w,n)
            except (ValueError,KeyError,TypeError):continue
            key=dumps(r)
            fingerprint=tuple(sorted(job['sources'].values()))
            if (key,fingerprint) in seen:continue
            seen.add((key,fingerprint))
            if key not in names:combos[key].append(n)
            if len(r['outputs'])==1 and r['outputs'][0] in FORMATS and not first.get('preferences',{}).get('报告格式'):
                if not any(prev==fingerprint for prev,_ in formats):formats.append((fingerprint,FORMATS[r['outputs'][0]]))
        suggestions=[]
        choices=[v for _,v in formats[:5]]
        if len(choices)>=2 and '报告格式' not in self.prefs():
            fmt,count=Counter(choices).most_common(1)[0]
            if count>=2 and count*2>len(choices):suggestions.append(('报告格式='+fmt,count,len(choices)))
        return suggestions,[(json.loads(key),ids) for key,ids in combos.items() if len(ids)>=2]
    def propose(self):
        prefs,patterns=self.candidates()
        lines=[f'最近 {total} 组来源中有 {count} 次选择相同格式，可输入 /采纳 {value}' for value,count,total in prefs]
        lines+=[describe(r)+f'　来自 {len(ids)} 组来源，可先输入 /学技能 {ids[0]}' for r,ids in patterns]
        return '\n'.join(lines) or '暂无新建议。不同来源的同类成功任务至少两次才会推荐。'
    def hint(self,n):
        # A recommendation is information, never an automatic activation.
        try:
            job=self.w.job(n)
            if job['steps'][0].get('skill') or not job['steps'][0].get('auto'):return ''
            r=recipe(self.w,n)
            prefs,patterns=self.candidates()
            items=[]
            if any(n==ids[0] for _,ids in patterns):items.append('可将同类任务保存为技能，先预览 /学技能 '+str(n))
            if prefs and len(r['outputs'])==1 and prefs[0][0]=='报告格式='+FORMATS.get(r['outputs'][0],''):
                items.append('有格式偏好建议，输入 /学习建议 查看')
            return '。'.join(items)
        except (ValueError,KeyError,TypeError):return ''
    def search(self,key):
        q=key.strip().casefold()
        items=['偏好　'+k+'='+v for k,v in self.prefs().items()]
        items+=['技能　'+name for name, in self.db.execute('select name from recipes where active=1 order by id desc')]
        items+=['事实　'+k+'='+v for k,v in self.db.execute('select k,v from facts order by stamp desc') if not SECRET.search(k+v)]
        return '\n'.join([t for t in items if q in t.casefold()][:30]) or '没有匹配的长期记忆'
    def command(self,cmd,arg):
        if cmd=='/记忆':return self.search(arg)
        if cmd=='/偏好':
            if arg:return self.remember(arg)
            return ('\n'.join(k+'='+v for k,v in self.prefs().items()) or '尚未设置偏好')+'\n可选　'+self.choices()
        if cmd=='/停用偏好':
            require(arg in self.prefs(),'该偏好未启用')
            with self.db:self.db.execute("insert into preferences(key,choice,origin,stamp) values(?,'','停用',?)",(arg,now()))
            return '已停用 '+arg+'，保留本地历史，已规划的任务保持原设置。'
        if cmd=='/学习建议':return self.propose()
        if cmd=='/采纳':
            require(any(k==arg for k,_,_ in self.candidates()[0]),'没有该建议，请先查看 /学习建议')
            return self.remember(arg,'采纳')
        if cmd=='/学技能':return self.learn(arg)
        if cmd=='/技能':return self.skills(arg)
        if cmd in ('/停用技能','/启用技能'):
            sid,_,_=self.fetch(arg,False)
            with self.db:self.db.execute('update recipes set active=? where id=?',(int(cmd=='/启用技能'),sid))
            return '已'+cmd[1:3]+' '+arg
        require(cmd in ('/技能规划','/运行技能'),'未知技能命令')
        fields=[p.strip() for p in arg.split('|')]
        skill=self.fetch(fields[0])
        goal=compile_goal(skill[2],fields[1:])
        n=self.w.submit(goal,auto=True,skill=skill)
        if cmd=='/技能规划':return self.w.status(n)
        if self.w.verbose:print(self.w.status(n),flush=True)
        return self.w.resume(n)
