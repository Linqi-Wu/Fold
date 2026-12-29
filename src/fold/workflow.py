"""Durable, sequential workflows with read-only evidence and create-only commits."""
from contextlib import contextmanager
from hashlib import sha256
import json,os,msvcrt
import approvals
import background_mode
from quality42 import NeedsInput
import project56
from agent import Agent,require,read,safe,validate,_workspace_root
from journal import now
from planning import plan,render,digest,dumps,STEP_NAMES,TEXT,FORMATS,sheet_totals,valid_goal
from office_tools import inspect_document,prepare_document
from learning import Library,COMMANDS as LEARNING_COMMANDS

LABELS={'planned':'已规划','running':'执行中或上次中断','paused':'暂停','failed':'等待处理','done':'完成','cancelled':'已取消'}
COMMANDS=('/规划','/任务','/任务列表','/进度','/单步','/继续','/暂停','/取消','/办公','/办公规划','/自主','/自主规划','/轨迹')+LEARNING_COMMANDS
class Workflows:
    def __init__(self,root,journal,verbose=False,secondary=False,center=False):
        self.center=center
        self.secondary=secondary
        self.root=_workspace_root(root.absolute(),create=True)
        self.journal=journal
        self.db=journal.conn
        self.verbose=verbose
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS workflows(
          id INTEGER PRIMARY KEY, goal TEXT NOT NULL, root TEXT NOT NULL,
          steps TEXT NOT NULL, sources TEXT NOT NULL, status TEXT NOT NULL,
          last_error TEXT, modified TEXT NOT NULL, pause INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS milestones(
          job INTEGER, seq INTEGER, state TEXT NOT NULL, result TEXT,
          fingerprint TEXT, draft BLOB, stamp TEXT NOT NULL, PRIMARY KEY(job,seq));
        CREATE TABLE IF NOT EXISTS workflow_log(
          job INTEGER, seq INTEGER, event TEXT NOT NULL, stamp TEXT NOT NULL);
        """)
        self.library=Library(self)
        approvals.install(self.db)
    @contextmanager
    def lock(self,n):
        path=self.journal.directory/f'job-{n}.lock'
        validate(path)
        with path.open('a+b') as f:
            f.seek(0)
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e:raise ValueError('另一个进程正在处理这个任务') from e
            try:yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
    def log(self,n,k,event):
        self.db.execute('insert into workflow_log values(?,?,?,?)',(n,k,event,now()))
    def submit(self,goal,office=False,auto=False,skill=None,workspace=None,*,reuse=None,comparison=None,literal=False,naming=None,default_body=False,interpretation=None,read32=None):
        require((read32 is None)==(interpretation is None),'只读记录和模型理解不能单独授权。')
        if interpretation is not None:
            require(read32.intent is interpretation and self.center and workspace and not (auto or skill or literal or office or default_body)
                    and reuse is comparison is naming is None,'请重新核对计划')
        require(naming is None or (self.center and workspace and reuse is None and comparison is None),
                '请在原对话中补名。 / Supply the name in the original chat.')
        require(reuse is None or workspace,'请在当前工作区重新选择来源。')
        require(comparison is None or (self.center and workspace and reuse is None),
                '请从原对话发起报告审批。 / Request approval in the original chat.')
        if literal:
            import inline68
            require(self.center and not (workspace or auto or office or skill or reuse or comparison),inline68.SCOPE)
            steps,inputs=inline68.plan(goal),{}
            path=safe(self.root,steps[0]['path'])
            if path.exists():
                if path.is_file():
                    raise inline68.Occupied('文件已存在，请换一个名字。 / Choose an unused name.')
                raise ValueError('目标名称不可用。 / Destination unavailable.')
        elif workspace:
            from workspace40 import plan as workspace_plan
            # A conflicting document count must not trigger even a source digest.
            selected,target=workspace
            request=project56.compile_request(goal,selected,target or '',followup=reuse is not None)
            if interpretation is not None:
                require(goal==interpretation.goal and target==interpretation.target and
                        request==interpretation.request(),'请重新核对计划')
            if reuse is not None:
                require(not target and request and request['sources']==list(reuse[1]),
                        '请明确要核对的原文字段，例如「编号呢？」 / Specify a field, e.g. “What about the ID?”')
            steps,inputs=workspace_plan(self.root,goal,workspace)
            if read32 is not None:
                require(inputs==read32.stamps and request==read32.request(),
                        '原件已变化，未申请写入。 / Sources changed. No write requested.')
            if reuse is not None:
                require(inputs==reuse[1],'原件已变，请重新选择文件。 / Sources changed. Attach the current files again.')
            from scope41 import compile_steps
            steps=compile_steps(steps)
            from intent55 import analyze
            stage=steps[len(inputs)]
            if reuse is not None:stage['reuse59']=reuse[0]
            if naming is not None:
                receipt,expected=naming
                require(inputs==expected and target and request and request.get('report66')
                        and not stage['visual'],'原件或范围已变，请重新核对。 / Recheck the originals and report scope.')
                stage['nameReceipt78']=receipt
            if comparison is not None:
                source,receipt,expected=comparison
                require(inputs==expected and target and request and request.get('report66')
                        and not stage['visual'],'原件或范围已变，请重新核对。 / Recheck the originals and report scope.')
                stage.update(fromJob67=source,receipt67=receipt)
            stage['intent55']=analyze(goal,stage['sources'],stage['output'])
            if request:
                stage['project56']=request
                if request.get('agreement') is True:
                    # The approval ticket covers the grammar as well as the operands.
                    stage['recordSchema']=project56.RECORD_SCHEMA
                if interpretation is not None:
                    require(target and not stage['visual'] and sum(s['op']=='create' for s in steps)==1,
                            '请重新核对计划')
                    stage['interpretation31']=interpretation.receipt()
                    if read32 is not None:stage['read32']=read32.marker()
            elif len(inputs)>=2 and all(name.lower().endswith(TEXT) for name in inputs):
                import re
                if (re.search(r'每(?:个|份)?(?:文件|来源|文档).{0,6}(?:一|1)行|one (?:line|row) per file',goal,re.I)
                        and re.search(r'(?:原值|原始值|原文照抄|raw values|original values)',goal,re.I)
                        and re.search(r'(?:格式|\bformat\b)',goal,re.I)):
                    raise ValueError('无法确定逐文件摘录条件。请明确列出来源，按文件提及顺序，每个文件一行，并指定每行格式，例如「姓名｜班次」。')
        elif auto:
            from autonomy import plan as auto_plan
            requested=goal
            goal,used=self.library.apply(goal,skill)
            steps,inputs=auto_plan(self.root,goal)
            self.library.bind(goal,steps,used,skill)
            if goal!=requested:steps[0]['requested']=requested
        elif office:
            from office_flow import office_plan
            steps,inputs=office_plan(self.root,goal)
        else:steps,inputs=plan(self.root,goal)
        from delivery50 import contract
        contract(goal,steps)
        if read32 is not None:read32.current(self.root)
        with self.db:
            n=self.db.execute("insert into workflows(goal,root,steps,sources,status,modified) values(?,?,?,?,'planned',?)",
                (goal,str(self.root),dumps(steps),dumps(inputs),now())).lastrowid
            self.log(n,0,'plan')
            if default_body:
                from binding61 import DEFAULT_BODY,BODY_NOTE
                require(self.center and workspace and goal.endswith(DEFAULT_BODY)
                        and any((s.get('project56') or {}).get('agreement') and s.get('output') for s in steps)
                        and sum(s['op']=='create' for s in steps)==1,'请重新核对计划')
                self.log(n,0,BODY_NOTE)
            if auto:
                self.library.log(n,steps[0])
                for msg in steps[0]['corrections']:self.log(n,0,'auto '+msg)
                self.log(n,0,'auto Qwen 初始计划　'+' → '.join(s.get('ref','')+' '+s.get('tool','答复') for s in steps))
            if self.center:approvals.stage(self,n)
        return n
    def job(self,n):
        row=self.db.execute("select goal,root,steps,sources,status,last_error,modified,pause from workflows where id=?",(n,)).fetchone()
        require(row is not None,'找不到任务编号')
        goal,root,steps,sources,status,err,stamp,pause=row
        require(str(self.root)==root,'任务与当前工作区不符')
        return dict(id=n,goal=goal,steps=json.loads(steps),sources=json.loads(sources),status=status,error=err,time=stamp,pause=bool(pause))
    def milestones(self,n):
        rows=self.db.execute("select seq,state,result,fingerprint,stamp from milestones where job=? order by seq",(n,))
        return {i:dict(state=state,result=json.loads(r) if r else None,hash=h,time=t) for i,state,r,h,t in rows}
    def status(self,n):
        job=self.job(n)
        marks=self.milestones(n)
        desc=[]
        for i,s in enumerate(job['steps'],1):
            m=marks.get(i,{})
            label={'done':'已核验','intent':'待核对写入'}.get(m.get('state'),'待执行')
            desc.append(f"{i}. [{label}] {STEP_NAMES[s['op']]} {s['path']}  {s['purpose']}")
            if s.get('office'):
                names={'office_ok':'原生 Office 核验通过','library_ok':'本地计算或文档库核验通过',
                       'reuse_office_ok':'复用原生 Office 路径','reuse_library_ok':'复用本地备用路径',
                       'replan':'原路径未通过，已重新规划','holo_verified':'双模型保存核验通过'}
                events=[names[k] for k, in self.db.execute('select event from workflow_log where job=? and seq=? order by rowid',(n,i)) if k in names]
                if events:desc.append('   '+' → '.join(events))
        out=[f"任务 #{n}  {LABELS[job['status']]}  {job['goal']}"]+desc
        first=job['steps'][0]
        if first.get('skill'):out.append('复用技能　'+first['skill']['name'])
        if first.get('preferences'):out.append('应用偏好　'+'、'.join(k+'='+v for k,v in first['preferences'].items()))
        if job['error']:out.append('原因　'+job['error'])
        if job['status']=='done':
            out.append('结果　'+marks[len(job['steps'])]['result']['answer'])
            hint=self.library.hint(n)
            if hint:out.append('学习建议　'+hint)
        return '\n'.join(out)
    def catalog(self):
        rows=self.db.execute("select id,status,goal from workflows order by id desc limit 20")
        return '\n'.join(f"#{n}  {LABELS[s]}  {goal[:70]}" for n,s,goal in rows) or '没有长任务'
    def change(self,n,status,error=None):
        if status=='done':
            from delivery50 import final_check
            final_check(self,n)
        with self.db:
            self.db.execute('update workflows set status=?,last_error=?,modified=?,pause=0 where id=?',(status,error,now(),n))
            self.log(n,0,status)
    def pause(self,n):
        job=self.job(n)
        require(job['status'] not in ('done','cancelled'),'任务已经结束')
        # Repeated pause requests must not clear the recorded reason or
        # turn a failed delivery into a normal resumable pause.
        if job['status'] in ('paused','failed'):
            return self.status(n)
        if job['status']=='running':
            with self.db:self.db.execute('update workflows set pause=1 where id=?',(n,))
            return '已请求在当前步骤结束后暂停。'
        self.change(n,'paused')
        return self.status(n)
    def cancel(self,n):
        with self.lock(n):
            require(self.job(n)['status']!='done','任务已经完成')
            with self.db:
                self.db.execute("update center_reviews set decision='rejected',decided=? where job=? and decision='pending'",(now(),n))
                self.change(n,'cancelled')
        return '已取消，保留此前生成的文件。'
    def check(self,job,marks,reviewing=False,*,created_literal=False):
        validate(self.root)
        from scope41 import check_plan
        check_plan(job)
        if any(s.get('workspace') for s in job['steps']):
            from delivery50 import contract
            contract(job['goal'],job['steps'])
        if not reviewing:approvals.check(self.db,job)
        if any('literal68' in step for step in job['steps']):
            import inline68
            inline68.validate(self,job,marks,reviewing)
        for stage in job['steps']:
            if 'nameReceipt78' in stage:
                import named_report78
                named_report78.verify(self,job,stage)
            if 'fromJob67' in stage:
                import replay67
                replay67.verify(self,job,stage,marks)
        if job['steps'][0].get('auto'):
            from autonomy import check_folder
            if job['steps'][0].get('skill'):self.library.validate(job['steps'][0]['skill'])
            check_folder(self.root,job)
        for key,h in job['sources'].items():
            p=safe(self.root,key,True)
            require(p.is_file() and digest(p)==h,'源文件已改变或缺失，停止续跑。请恢复原件或另建任务。')
        # Text marks are cached across restarts. Compare them to the approved files,
        # including whitespace and blank lines, before trusting physical line numbers.
        if any('project56' in s for s in job['steps']):
            for index,s in enumerate(job['steps'],1):
                if s['op']=='read' and index in marks:
                    cached=marks[index]
                    require(cached['state']=='done' and cached['hash']==job['sources'][s['path']]
                            and cached['result']=={'text':read(safe(self.root,s['path'],True))},
                            '上次读取的内容与已批准的原件不符，请重新发起任务。')
        for i,s in enumerate(job['steps'],1):
            if s['op']!='create':continue
            p=safe(self.root,s['path'],True)
            saved=marks.get(i)
            if saved and saved['state']=='intent' and 'literal68' in s and not created_literal:
                require(not p.exists(),'目标已被占用，停止恢复。 / Destination exists. Recovery stopped.')
            if not saved:
                require(not p.exists(),'未执行的目标路径已被占用，禁止覆盖')
            elif saved['state']=='done' or p.exists():
                require(p.is_file() and digest(p)==saved['hash'],'已生成的文件被修改或缺失，保留现状并停止。')
    def complete(self,n,i,value,h=None,action='verified'):
        with self.db:
            self.db.execute("insert or replace into milestones values(?,?,'done',?,?,NULL,?)",
                            (n,i,dumps(value),h,now()))
            self.log(n,i,action)
            self.db.execute("update workflows set modified=? where id=?",(now(),n))
    def prepare(self,n,i,p,content,office=False):
        if p.suffix.lower() in TEXT:
            data=content.replace('\r\n','\n').encode()
            require(0<len(data)<=16384 and not any(a<32 and a not in (9,10) for a in data),'文本不符合写入条件')
        elif office and p.suffix.lower() in ('.docx','.pdf'):
            from office_flow import office_document
            data=office_document(p,content,self.journal,lambda event:self.record_route(n,i,event))
        else:
            data=prepare_document(p,content)
            if p.suffix.lower()=='.xlsx':
                from office_tools import inspect_bytes
                require(len(json.dumps(inspect_bytes(data,'.xlsx'),ensure_ascii=False))<=8500,'生成的表格过长，请分批执行')
        h=sha256(data).hexdigest()
        receipt=None
        if self.job(n)['steps'][i-1].get('verified41'):
            from preflight44 import verify
            receipt=dumps(dict(preflight44=verify(self,n,i,p,data)))
        with self.db:
            self.db.execute("insert into milestones values(?,?,'intent',?,?,?,?)",(n,i,receipt,h,data,now()))
            if receipt:self.log(n,i,'workspace preflight prepared')
            self.log(n,i,'prepared')
    def record_route(self,n,i,event):
        with self.db:self.log(n,i,event)
    def write(self,n,i,s,job):
        p=safe(self.root,s['path'],True)
        h,data=self.db.execute("select fingerprint,draft from milestones where job=? and seq=? and state='intent'",(n,i)).fetchone()
        require(sha256(data).hexdigest()==h,'暂存内容损坏')
        recovered=p.exists()
        literal='literal68' in s
        if literal:
            require(not recovered,'待写目标已被占用，请核实原文件。 / Destination occupied. Check the file.')
        def recheck():
            if literal:
                import inline68
                inline68.commit(self,job,p,data)
            elif s.get('verified41'):
                from preflight44 import verify
                verify(self,n,i,p,data,commit=True)
                self.record_route(n,i,'workspace preflight verified')
        if recovered:recheck()
        if not recovered:
            text=p.suffix.lower() in TEXT
            if text and not literal and ('记事本' in job['goal'] or s.get('route')=='notepad'):
                background_mode.interactive_only('打开记事本')
            if text and not literal and not s.get('workspace') and not background_mode.enabled() and (not s.get('auto') or s.get('route')=='notepad'):
                require(not self.secondary,'副屏测试不启动位置由系统决定的记事本')
                dual=job['steps'][0]['control']['visual'] if s.get('auto') else any(t in job['goal'] for t in ('双模型','视觉保存'))
                bot=Agent(self.root,journal=self.journal,dual=dual)
                try:
                    bot.task=job['goal']
                    result=bot.execute('note_new',dict(path=s['path'],content=data.decode()))
                    require(result.get('verified'),'记事本写入未核验')
                    if dual:
                        with self.db:self.log(n,i,'holo_verified')
                finally:bot.close()
            else:
                if not literal and (s.get('visual') or (job['steps'][0]['control']['visual'] if s.get('auto') else
                    (s.get('office') or text) and any(t in job['goal'] for t in ('视觉保存','双模型')))):
                    from grounding import confirm_new_document
                    if background_mode.enabled() or s.get('workspace'):
                        detail=confirm_new_document(p.name,background=True)
                        self.record_route(n,i,'screen '+dumps(detail))
                    elif self.secondary:
                        detail=confirm_new_document(p.name,secondary=True)
                        self.record_route(n,i,'screen '+dumps(detail))
                    else:confirm_new_document(p.name)
                    self.check(job,self.milestones(n))
                    require(p==safe(self.root,s['path'],True) and not p.exists(),'目标已变化，未写入')
                    self.record_route(n,i,'holo_verified')
                recheck()
                from preflight44 import hold_sources
                with hold_sources(self,job,i,p,data), p.open('xb') as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
        require(digest(p)==h,'发现同名文件且内容不相符，停止写入')
        val=inspect_document(p) if p.suffix.lower() in FORMATS else dict(text=read(p))
        if literal:
            require(val=={'text':s['literal68']},'回读正文与原文不符。 / Text verification failed.')
        self.check(job,self.milestones(n),created_literal=literal)
        self.complete(n,i,val,h,'reconciled' if recovered else 'created')
    def read_step(self,s,job):
        name=s['path']
        if s['op']=='web':
            from web_tools import browse
            return browse(self.root,name,'',job['goal'])
        p=safe(self.root,name,True)
        if p.suffix.lower() in FORMATS:return inspect_document(p)
        if '记事本' not in job['goal'] or any(step.get('project56') for step in job['steps']):
            return {'text':read(p)}
        background_mode.interactive_only('打开记事本')
        bot=Agent(self.root,journal=self.journal)
        try:return bot.execute('note_read',{'path':name})
        finally:bot.close()
    def evidence(self,job,marks):
        out=[]
        for i,row in marks.items():
            if row['state']!='done':continue
            s=job['steps'][i-1]
            v=row['result']
            item={'path':s['path'],'op':s['op'],'data':v}
            sums=sheet_totals(v)
            if sums:item['数字列校验']=sums
            if s['op']=='web':
                item['data']={key:v[key] for key in ('title','text','clipped')}
            out.append(item)
        return out
    def resume(self,n,one=False,*,literal_ticket=None):
        with self.lock(n):
            job=self.job(n)
            if literal_ticket is not None:
                import inline68
                require(self.center and not one and job['status']=='planned' and not job['pause']
                        and not self.milestones(n) and approvals.ticket(job)==literal_ticket,inline68.CHANGED)
                inline68.validate(self,job,{})
            require(job['status']!='cancelled','任务已取消，不能自动恢复')
            if job['status']=='paused' and (job['error'] or '').startswith(('待澄清。','未交付。')):
                return self.status(n)
            if job['status']=='done':return self.status(n)
            approvals.check(self.db,job)
            from routing52 import validate_job
            validate_job(job)
            self.change(n,'running')
            try:
                if job['steps'][0].get('auto'):
                    from autonomy import execute
                    execute(self,n,one)
                    return self.status(n)
                for i,s in enumerate(job['steps'],1):
                    m=self.milestones(n)
                    self.check(job,m)
                    if m.get(i,{}).get('state')=='done':continue
                    if self.job(n)['pause']:
                        self.change(n,'paused')
                        return self.status(n)
                    if self.verbose:print(f"  {i}/{len(job['steps'])}  {STEP_NAMES[s['op']]} {s['path']}",flush=True)
                    if s['op']=='reason':
                        from reason41 import resolve
                        def guard():
                            current=self.job(n)
                            require(current['status']=='running' and not current.get('pause')
                                    and all(current[k]==job[k] for k in ('goal','steps','sources')),
                                    '任务状态或范围已变化，停止推理。')
                            self.check(current,self.milestones(n))
                        result=resolve(job,s,self.evidence(job,m),lambda event:self.record_route(n,i,event),guard)
                        self.check(job,m)
                        self.complete(n,i,result,action='reviewed')
                    elif s['op']=='aggregate':
                        from office_flow import aggregate
                        values=aggregate(s,[v['result'] for v in m.values()],self.journal,lambda event:self.record_route(n,i,event))
                        self.check(job,m)
                        self.complete(n,i,values,action='aggregate')
                    elif s['op']=='create':
                        if i not in m:
                            if 'literal68' in s:
                                content=s['literal68']
                            elif s.get('verified41'):
                                from reason41 import verified
                                content=verified(job,m,s['path'])
                            elif s.get('office'):
                                from office_flow import office_content
                                table=next(m[k]['result'] for k,t in enumerate(job['steps'],1) if t['op']=='aggregate')
                                content=office_content(s,table)
                            else:content=render(job['goal'],s,self.evidence(job,m))
                            self.check(job,m)
                            self.prepare(n,i,safe(self.root,s['path'],True),content,s.get('office',False))
                        self.check(job,self.milestones(n))
                        self.write(n,i,s,job)
                    elif s['op'] in ('read','web'):
                        v=self.read_step(s,job)
                        require(not v.get('error') and not v.get('clipped') and not v.get('more_sheets') and not any(t.get('clipped') for t in v.get('sheets',[])),'来源有错误或截断，请缩小范围')
                        self.check(job,m)
                        self.complete(n,i,v,job['sources'].get(s['path']),'read')
                    else:
                        material=self.evidence(job,m)
                        made=[q['path'] for q in material if q['op']=='create']
                        if made:
                            answer='已生成并回读核验 '+'、'.join(made)
                            if s.get('verified41'):
                                independently_checked=any(m[k]['result'].get('ledger52') is True for k,t in enumerate(job['steps'],1) if t['op']=='reason')
                                answer+=('。已按原始明细独立复算并核对表格，请复核业务口径。' if independently_checked
                                         else '。已核对写入内容，请复核业务结论。')
                            if s.get('office'):
                                table=next(q['data'] for q in material if q['op']=='aggregate')
                                answer+=f"。共 {table['count']} 条明细，{table['measure']}合计 {table['total']}。"
                        elif s.get('verified41'):
                            # Replay the stored evidence before committing an answer.
                            # The answer text alone cannot reveal swapped citations.
                            from reason41 import verify_delivery
                            require(all(t.get('output')=='' for t in job['steps'] if t['op']=='reason'),
                                    '本次交付需要文件，请检查创建步骤。')
                            answer=verify_delivery(self,job,m)
                        else:
                            answer=render(job['goal'],s,material)
                        self.check(job,m)
                        self.complete(n,i,dict(answer=answer),action='answered')
                    if one and i<len(job['steps']):
                        self.change(n,'paused')
                        return self.status(n)
                self.change(n,'done')
            except KeyboardInterrupt:
                self.change(n,'paused','已中断，使用 /继续 加任务编号恢复。')
            except project56.Missing as e:
                self.change(n,'paused','未交付。'+str(e)[:150]+' 请核对原件后重新发起任务。')
            except NeedsInput as e:
                self.record_route(n,i,'workspace clarification required')
                from semantic43 import challenge
                message='待澄清。'+str(e)[:190]
                if not self.center or not challenge(dict(job,status='paused',error=message)):
                    message+=' 请在新任务中补充说明。'
                self.change(n,'paused',message)
            except background_mode.ForegroundRequired as e:
                self.change(n,'paused',str(e))
            except Exception as e:
                err=str(e) if isinstance(e,ValueError) else type(e).__name__+'，请检查输入或本机服务。'
                self.change(n,'failed',err[:250])
            return self.status(n)
    def command(self,line):
        cmd,_,payload=line.strip().partition(' ')
        payload=payload.strip()
        if cmd in LEARNING_COMMANDS:return self.library.command(cmd,payload)
        if cmd=='/任务列表':return self.catalog()
        if cmd in ('/任务','/规划','/办公','/办公规划','/自主','/自主规划'):
            # Text commands have no UI picker. Honour explicit access
            # restrictions before planning can take a source digest.
            import permissions32
            permissions32.guard_comparison(payload,None)
            n=self.submit(payload,cmd.startswith('/办公'),cmd.startswith('/自主'))
            if cmd in ('/规划','/办公规划','/自主规划'):return self.status(n)
            if self.verbose:print(self.status(n),flush=True)
            return self.resume(n)
        require(payload.isdigit(),'请给出数字任务编号')
        n=int(payload)
        if cmd=='/轨迹':
            from autonomy import trace
            return trace(self,n)
        if cmd=='/进度':return self.status(n)
        if cmd=='/取消':return self.cancel(n)
        if cmd=='/暂停':return self.pause(n)
        if cmd in ('/单步','/继续'):return self.resume(n,cmd=='/单步')
        raise ValueError('未知长任务指令')
