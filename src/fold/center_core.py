"""Typed commands and read models for the Windows control center."""
import json,re,hashlib
from pathlib import Path
from agent import listing,require
from workflow import Workflows,LABELS
from journal import Journal,SECRET
from autonomy import trace
from learning import OPTIONS,describe,recipe
from planning import STEP_NAMES,FORBIDDEN,FILE_EXT,valid_goal
from holo import vision
from quality import show as quality
from desktop_flow import DesktopFlow
import approvals,qwen
from request61 import capability_request


# Full-match only. Never drop a modifier, format request or previous turn
# to fit a one-event draft.
_EVENT=(
    r'(?:请)?(?:帮我|给我|替我|麻烦你)?(?:起草|拟写|拟|写|草拟|撰写)(?:一?[份条封则个])?(?:关于)?'
    r'(?P<event>(?:线上|线下|季度|月度|年度|部门|项目|公司|团队|全体)?'
    r'(?:会议|例会|周会|晨会|年会|研讨会|活动|讲座|培训|课程|面试|读书会|分享会|展览|比赛|演出|聚会|排练))')
_NOTICE=re.compile(_EVENT+r'(?P<change>延期|延后|推迟|取消|改期)的?(?P<genre>通知|公告)(?:草稿)?[。！!]?')
_INVITE=re.compile(_EVENT+r'的?邀请(?P<genre>(?:函|信|邮件)?)(?:草稿)?[。！!]?')
_DRAFT=re.compile(r'起草|草拟|撰写|拟写|[写拟](?:一|[份条封则个句段篇])|'
                  r'^(?:(?:please|can you|could you) )*(?:compose|draft|write)\b',re.I)
_STRICT=re.compile(r'仅正文|[只仅](?:给|要|写|输出|返回)|不要(?:解释|说明)|不加|逐字|原样|格式|'
                   r'限字|\d+\s*字|\b(?:json|csv|xml|only|exactly|verbatim)\b',re.I)
_COURTESY=re.compile(r'各位(?:好|同事|同学|老师|朋友|伙伴|大家好)?|大家好|您好|'
                       r'请(?:大家)?(?:知悉|留意后续安排|谅解)|'
                       r'(?:给(?:大家|您)?带来(?:的)?不便|由此带来的不便|敬请谅解|深表歉意|非常抱歉)|'
                       r'(?:感谢|谢谢)(?:您|大家|各位)?(?:的)?(?:理解|配合|支持)(?:与配合|和支持)?|特此通知')


def _notice_reply(scope,reply):
    """Keep a grounded draft or substitute a minimal notice, never an action."""
    event,change=scope['event'],scope['change']
    topic=event+change
    title=topic+scope['genre']
    parts=[s.strip() for s in re.split(r'[，。！、：,:!\n]+',reply) if s.strip()]
    statement=re.compile(r'(?:原定的|本次|此次|本场|本期|这次)?'+event+
                         r'(?:现已|现|将|已|决定)?'+change+('' if change=='取消' else r'(?:举行|进行|召开)?'))
    facts=[p for p in parts if not _COURTESY.fullmatch(p) and p!=title]
    single_title=title not in parts or (parts.count(title)==1 and reply.startswith(title+'\n'))
    if not (single_title and len(parts)<=8 and len(facts)==1 and statement.fullmatch(facts[0])):
        # No scheduled date, location, commitment, sender or reason can be
        # inferred. Avoid partial deletion that could reverse a negation.
        body=f'各位好，本次{topic}。'
        if change!='取消':body+='新的时间安排请以确认后的通知为准。'
        reply=title+'\n\n'+body+'感谢理解。'
    elif scope['genre']=='公告' and not reply.startswith(title+'\n'):
        reply=title+'\n\n'+reply
    note=f'你只说明了“{topic}”。按简短{scope["genre"]}起草，未补写具体时间、地点或原因。'
    return reply+'\n\n撰写依据\n'+note


def _invitation(scope,reply):
    """Use one invitation sentence. Leave terms and commitments to the user."""
    event=scope['event']
    heading=event+'邀请'
    heading='主题：'+heading if scope['genre']=='邮件' else heading+scope['genre']
    sentence=re.compile(r'(?:我们)?(?:诚挚邀请|诚邀|邀请|欢迎)(?:您|你|大家|各位)(?:参加|出席)(?:本次|这次)?'+event)
    lines=re.split(r'[，。！!：:\n]+',reply)
    phrase=next((s.strip() for s in lines if sentence.fullmatch(s.strip())),f'诚邀您参加{event}')
    if not scope['genre']:
        return (f'{phrase}。时间：[时间]。地点：[地点]。期待您的到来！'
                f'\n\n撰写依据\n你指定了{event}邀请。按简短消息起草，时间和地点留待填写。')
    return (f'{heading}\n\n[收件人]，您好！\n\n{phrase}。\n时间：[时间]\n地点：[地点]\n\n'
            f'期待您的到来！\n[署名]\n\n撰写依据\n你指定了{event}邀请{scope["genre"]}。'
            '按简短正式的口吻起草，方括号内的信息留待填写。')


def capability_reply(language,smart):
    if language=='en':
        mode=('You’re in Smart mode. This reply uses no tools or files.' if smart else
              'You’re in Local chat, which uses no tools or files. Switch to Smart for file tasks.')
        return ('Hi, I’m Fold. I can answer questions, draft messages and revise text you paste here. '
                +mode+' In Smart, select two workspace files and ask me to compare a field such as the order number. '
                'Saving the result to a new file requires your approval and leaves the originals unchanged.')
    mode=('当前是「智能选择」，这次回答没有调用工具或读取文件。' if smart else
          '当前是「本地问答」，只聊文字，不调用工具或读取文件。要处理文件，请切换到「智能选择」。')
    return ('你好，我是折页。我可以回答问题、起草邮件，或润色你粘贴的文字。'
            +mode+'你可以在工作区选两份文件，让我核对订单号是否一致。如需新建文件保存结果，我会先请你审批，保留原件不变。')

def text(v,limit=1600,empty=False):
    require(type(v)==str and (empty or v.strip()) and len(v)<=limit and not any(ord(c)<32 and c not in '\n\t\r' for c in v),'输入为空、过长或包含控制字符')
    return v.strip()

def number(v):
    require(type(v)==int and 0<v<2**53,'任务编号无效')
    return v

def display_goal(w,n,plan):
    # A user can explicitly type the same suffix. Only the atomic plan
    # record distinguishes an actual default from their own instruction.
    from binding61 import DEFAULT_BODY,BODY_NOTE
    if plan.endswith(DEFAULT_BODY) and w.db.execute(
            'select 1 from workflow_log where job=? and seq=0 and event=?',(n,BODY_NOTE)).fetchone():
        return plan[:-len(DEFAULT_BODY)]
    return plan


def row_state(w,n):
    j=w.job(n)
    marker=w.db.execute('select decision,ticket from center_reviews where job=?',(n,)).fetchone()
    return dict(id=n,state=j['status'],goal=display_goal(w,n,j['goal']),modified=j['time'],review=marker[0] if marker else '',
                ticket=marker[1] if marker else '',error=j['error'],auto=bool(j['steps'][0].get('auto')))

def task_guidance(w,n,state,review,error,job=None):
    """Return only an action code. Keep errors, file names and tickets in details."""
    if review in ('pending','rejected'):
        return ''
    if state=='paused':
        if (error or '').startswith('待澄清。'):
            from semantic43 import challenge
            return 'clarify' if challenge(job or w.job(n)) else 'recheck'
        if (error or '').startswith('未交付。'):
            return 'recheck'
        return 'paused'
    if state=='failed':
        if review=='approved' and any(s['op']=='create' for s in (job or w.job(n))['steps']):
            return 'verify'
        return 'failed'
    return ''


def details(w,n):
    j=w.job(n)
    item=row_state(w,n)
    hint=task_guidance(w,n,j['status'],item['review'],j['error'],j)
    if hint:item['guidance']=hint
    marks=w.milestones(n)
    from panels47 import sources
    item['sources']=sources(j['steps'],marks,j,w)
    item['steps']=[]
    for i,s in enumerate(j['steps'],1):
        m=marks.get(i,{})
        item['steps'].append(dict(name=STEP_NAMES[s['op']],op=s['op'],path=s['path'],purpose=s['purpose'],state=m.get('state','waiting')))
    item['count']=sum(step['state']=='done' for step in item['steps'])
    item['answer']=marks.get(len(j['steps']),{}).get('result',{}).get('answer','') if j['status']=='done' else ''
    if j['status']=='paused' and (j['error'] or '').startswith('待澄清。'):
        from semantic43 import challenge
        item['answer']=j['error']
        item['clarify']=challenge(j)
        if item['clarify'] and any(s.get('project56') for s in j['steps']):
            from reason41 import pending_record
            record=pending_record(j,w.evidence(j,marks),w=w,marks=marks)
            if record:item['record60']=record
    for seq,stage in enumerate(j['steps'],1):
        if 'intent55' in stage:
            from intent55 import analyze
            current=analyze(j['goal'],stage['sources'],stage['output'])
            reviewed=marks.get(seq,{}).get('result') or {}
            proof=reviewed.get('proof55') or {}
            item['validation55']=dict(checks=current['checks'],strategy=current['strategy'],
                fields=proof.get('fields',0),route=proof.get('route',''),
                revised=len(proof.get('proposals',[]))==2)
            lookup=stage.get('project56') or {}
            if lookup.get('agreement') is True:
                defaulted=item['goal']!=j['goal']
                item['agreement18']=dict(field=lookup['fields'][0],count=len(lookup['sources']),
                    defaultBody=defaulted,verified=j['status']=='done' and item['review']=='approved'
                    and len(item['sources'])==len(lookup['sources'])
                    and all(source.get('project56') for source in item['sources']))
            if 'reuse59' in stage and not stage['output']:
                item['validation55']['reuse59']=dict(job=stage['reuse59'],filename=bool(lookup.get('single59')))
            report=lookup.get('report66') is True and bool(stage['output'])
            if lookup.get('lookup58') is True and (not stage['output'] or report):
                item['validation55']['lookup58']=dict(columns=lookup['fields'],files=len(lookup['sources']),
                    verified=j['status']=='done' and len(item['sources'])==len(lookup['sources'])
                    and all(source.get('project56') for source in item['sources']))
                if lookup.get('selected62') and len(lookup['sources'])>1:
                    item['validation55']['lookup58']['filename']=True
                if lookup.get('compare64'):
                    item['validation55']['lookup58'].update(compare64=True,filename=True)
                if lookup.get('compare65'):
                    item['validation55']['lookup58'].update(compare65=True,filename=True)
                if report:
                    view=item['validation55']['lookup58']
                    if (item['review']=='rejected' or item['state'] in ('cancelled','failed')
                            or (item['state']=='paused' and item['error'] and item['review']!='pending')):
                        status='stopped'
                    elif item['state']=='done':
                        status='saved' if item['review']=='approved' and view['verified'] else 'stopped'
                    elif item['review']=='pending':
                        status='approval'
                    else:
                        status='running' if item['review']=='approved' else 'preview'
                    view['verified']=status=='saved'
                    view['report66']=dict(target=stage['output'],state=status)
                    if 'nameReceipt78' in stage:
                        view['report66']['named78']=True
                    if lookup.get('table77') is True:
                        view['report66']['table77']=True
                    if 'fromJob67' in stage:
                        view['report66']['fromJob67']=stage['fromJob67']
                        import replay67
                        history=replay67.reuse_card(w,j,stage,marks)
                        if history:
                            view['report66']['reuse76']=history
    item['log']=[v for v in trace(w,n).splitlines()[1:] if '  screen {' not in v][-36:]
    item['learn']=''
    if item['state']=='done':
        try:item['learn']=describe(recipe(w,n))
        except (ValueError,KeyError,TypeError):pass
    item['prefs']=j['steps'][0].get('preferences',{})
    item['visual']=j['steps'][0].get('control',{}).get('visual','视觉保存' in j['goal'])
    if 'literal68' in j['steps'][0]:
        item['visual']=False
        item['literal68']=dict(target=j['steps'][0]['path'],text=j['steps'][0]['literal68'])
    return item

class Controller:
    def __init__(self,folder,mem,test=False):
        self.db=Journal(mem)
        self.w=Workflows(folder,self.db,secondary=test,center=True)
        self.lib=self.w.library
        self.desk=DesktopFlow(self.db.conn,test)
        self.dialog=[]
        self.recall48=None
        self.window48=None
    def close(self):self.db.close()
    def file_names(self):
        return listing(self.w.root)
    def snapshot(self,selected=0,*,display_files=None):
        # Only the status monitor can supply already enumerated names. Reads,
        # plans and approvals continue to resolve actual workspace paths.
        w=self.w;db=w.db
        jobs=db.execute("""select w.id,w.goal,w.status,w.modified,coalesce(c.decision,''),w.last_error from workflows w
            left join center_reviews c on w.id=c.job where w.root=? order by w.id desc""",(str(w.root),)).fetchall()
        items=[]
        for i,g,s,t,d,error in jobs:
            item=dict(id=i,goal=display_goal(w,i,g),state=s,modified=t,review=d)
            hint=task_guidance(w,i,s,d,error)
            if hint:item['guidance']=hint
            items.append(item)
        facts=[dict(key=k,value=v) for k,v in db.execute('select k,v from facts order by stamp desc') if not SECRET.search(k+v)]
        prefs,patterns=self.lib.candidates()
        hints=[dict(value=k,count=n,total=total) for k,n,total in prefs]
        recipes=[]
        for name,origin,body,active in db.execute('select name,origin,spec,active from recipes order by id desc'):
            spec=json.loads(body)
            recipes.append(dict(name=name,active=bool(active),origin=origin,desc=describe(spec),spec=spec,
                                usage=self.lib.skills(name).splitlines()[0]))
        return dict(type='state',jobs=items,files=self.file_names() if display_files is None else display_files,
                    folder=str(w.root),flows=self.desk.recipes(),
                    routes=self.desk.routes.view(),
                    detail=details(w,selected) if selected and any(item['id']==selected for item in items) else None,
                    prefs=self.lib.prefs(),options=OPTIONS,facts=facts,skills=recipes,hints=hints,
                    samples=[dict(id=n,stamp=t) for n,t in db.execute('select id,stamp from examples where approved=0 order by id desc')],
                    suggestions=[dict(id=ids[0],count=len(ids),desc=describe(r)) for r,ids in patterns][:8])
    def chat(self,goal,*,smart=False,intro=None):
        messages=self.dialog[-12:]+[dict(role='user',content=goal)]
        if intro:
            reply=capability_reply(intro,smart)
            self.dialog=messages+[dict(role='assistant',content=reply)]
            return reply
        mode='智能选择' if smart else '本地问答'
        system=(f'你是「折页」。当前选择「{mode}」。本次没有工具或文件权限，'
                '不能声称已读取文件或执行操作，不编造事实或来源。'
                '「智能选择」另可核对指定工作区文本的同一字段，原值一致才新建，计划待用户审批。勿要求切换模式。'
                '用用户的语言结合上下文，先给可直接使用的答案或成稿，再简述依据和关键假设。'
                '排版用合理默认值，保留术语和时间原文，不添要求或规则。未知事实请说明无法确认，不要猜测。无法作答才问一个会改变结果的关键问题，不重复问。'
                '权限内优先遵守用户的明确要求。精确输出或限定格式时，不加额外说明。')
        notice=_NOTICE.fullmatch(goal)
        invite=_INVITE.fullmatch(goal)
        window=self.window48 or qwen.profile.get('context',4096)
        if notice or invite or _DRAFT.search(goal):
            rules=('如需起草，只用已给事实。缺项省略或用方括号占位。严禁擅加周次、资格、数量、流程、回执、承诺或不变的安排。')
            if not _STRICT.search(goal):
                rules+=('仅当确实要求起草且未限定格式、篇幅或正文范围、允许解释时，'
                        '稿后空一行，单列“撰写依据”（英文 Draft basis），用一句话说明事实和假设。')
            # Optional guidance must not crowd an otherwise valid long request
            # out of a small local context. Allow for recall framing and output.
            if len((system+goal+rules).encode('utf8'))+640<=int(window or 4096):
                system+=rules
        args=dict(model=qwen.MODEL,stream=False,temperature=.25,max_tokens=1450,
                  messages=[dict(role='system',content=system)]+messages,chat_template_kwargs={'enable_thinking':False,'reasoning_effort':'off'})
        fresh=not self.dialog
        if self.recall48:
            context=self.recall48(goal,system,window)
            new_thread=context.pop('freshThread',False)
            fresh=fresh and new_thread
            args.update(context)
        else:
            from memory48 import assemble
            current=self.dialog[-12:]
            pairs=[dict(seq=i,ask=a['content'],reply=b['content']) for i,(a,b) in
                   enumerate(zip(current[::2],current[1::2])) if a['role']=='user' and b['role']=='assistant']
            limited=assemble(goal,system,window,pairs[::-1],[])
            args.update(messages=limited['messages'],max_tokens=limited['max_tokens'])
        choice=qwen.api('/v1/chat/completions',args)['choices'][0]
        reply=choice['message'].get('content') or ''
        require(reply.strip(),'模型未返回文字')
        if choice.get('finish_reason')=='length':reply+='\n（回答已截断）'
        elif (fresh and (notice or invite) and choice.get('finish_reason') in (None,'stop')
              and len(args['messages'])==2 and args['messages'][-1]==dict(role='user',content=goal)):
            draft=reply.partition('\n\n撰写依据\n')[0].strip()
            reply=_notice_reply(notice,draft) if notice else _invitation(invite,draft)
        self.dialog=messages+[dict(role='assistant',content=reply)]
        return reply
    def perform(self,m,focus,*,reuse=None):
        w=self.w;action=m.get('action')
        require(('reuse59' not in m and reuse is None) or
                (reuse is not None and action=='ask' and 'attachments' in m and 'reuse59' in m),
                '请选择当前对话的来源。 / Select sources from this chat.')
        if action=='reset':
            self.dialog=[]
            return ''
        if action=='ask':
            goal=text(m.get('text'))
            mode=m.get('mode','smart')
            require(mode in ('smart','chat','auto','office','plan'),'请选择支持的任务模式')
            import inline68
            if inline68.request(m):
                focus(w.submit(m['text'],literal=True))
                return ''
            import attachments57,binding61
            submitted=goal
            goal=binding61.smart_plan(goal,m)
            defaulted=goal!=submitted
            if mode!='chat':
                import save67
                require(not save67.parse(goal,clarify=mode=='smart' and 'attachments' not in m),
                        '请在原对话中保存核对结果。 / Save from the original comparison chat.')
            route61,recovered=(binding61.initial(goal,clarify=True)
                               if mode=='smart' and 'attachments' not in m else ('auto',None))
            if mode=='smart' and 'attachments' not in m and route61=='auto':
                import output68
                if output68.unbound(goal):
                    raise binding61.NeedSources(output68.HELP)
            if 'attachments' in m or recovered:
                require(mode=='smart' and not m.get('temporary47') and m.get('once48') is None,
                        '附件仅限本地智能任务。 / Attachments require local Smart mode.')
                instruction,names=recovered or (goal,m['attachments'])
                require(not binding61.restricted(instruction),
                        '请确认可读取的来源，检查请求中的限制。 / Review access restrictions before reading.')
                goal,target=attachments57.bind(instruction,names)
                require(reuse is None or not target,'沿用来源只允许查阅。 / Reused sources are read-only.')
                import workspace40
                selection=workspace40.select(w.root,goal)
                require(selection and selection[0]==sorted(names) and (selection[1] or '')==target,
                        '附件或输出不明确，未读取文件。 / Check the selected sources and destination.')
                n=w.submit(goal,workspace=selection,reuse=reuse)
                focus(n)
                if m.get('preview') is not True and row_state(w,n)['review']!='pending':
                    w.resume(n)
                return ''
            if route61=='chat':
                return self.chat(goal,smart=True,intro=capability_request(m))
            if mode=='smart' and self.recall48:
                from memory48 import RECALL
                if RECALL.search(goal) and not FORBIDDEN.search(goal) and not re.search(FILE_EXT+'|新建|创建|导出|另存|提交|发送|打开文件|生成文件',goal,re.I):
                    mode='chat'
            readonly=False
            if goal.startswith('组合核算 '):
                require(mode=='smart','组合核算仅支持本地智能模式。')
                readonly=True
            draft=False
            if mode=='smart':
                from delivery50 import draft_only
                normalized=draft_only(goal)
                draft=normalized!=goal
                goal=normalized
                from scope41 import read_guard
                guarded=read_guard(goal)
                if guarded:
                    goal=guarded
                    readonly=True
            bound_only=False
            if mode!='chat':
                if FORBIDDEN.search(goal):
                    import routing52
                    bound_only=mode=='smart' and routing52.contextual(goal)
                    require(bound_only,'已拦截。控制中心不能自动覆盖、删除、发送、提交或运行系统命令。')
                require(not goal.startswith('/'),'请使用左侧功能或切换到原命令行入口。')
            selection=None
            if mode=='smart':
                import workspace40
                selection=workspace40.select(w.root,goal,natural=True)
                if defaulted:
                    import project56
                    spec=project56.agreement(goal)
                    require(goal==submitted+binding61.DEFAULT_BODY and selection and spec and
                            sorted(spec['sources'])==selection[0] and spec['target']==selection[1],
                            '请核对原件和新文件。 / Check the sources and destination.')
                if route61 in ('all','single') and (not selection or
                        (route61=='single' and len(selection[0])!=1)):
                    raise binding61.NeedSources()
                if bound_only:
                    require(selection,'请求含操作用词，只能在明确的本地材料范围内核对。')
                if draft:
                    require(selection and selection[1] and selection[1].lower().endswith(('.txt','.md')),
                            '只能根据材料新建命名核对稿，不能操作原件。')
                if readonly:
                    require(selection and not selection[1],'只能查阅本地材料，请明确指定来源。')
            if selection:
                mode='plan'
            if mode=='chat' or (mode=='smart' and not re.search(FILE_EXT+'|文件夹|目录|自主|新建|创建|导出|另存|提交|发送|打开文件|生成文件',goal,re.I)):
                return self.chat(goal,smart=m.get('mode','smart')=='smart',intro=capability_request(m))
            goal=re.sub('^(?:请)?自主(?:规划)?[：， ]*','',goal)
            if selection:
                from routing52 import check
                check(goal)
            else:valid_goal(goal)
            if mode=='smart':
                mode='plan' if re.match(r'^(?:(?:请)?(?:新建|创建)|精确提取\s*「)',goal) else 'auto'
            if mode=='plan':
                require('://' not in goal,'图形入口只允许本地材料')
            if defaulted:
                require(mode=='plan' and selection,'未生成核对计划。 / No comparison plan.')
                n=w.submit(goal,workspace=selection,default_body=True)
            else:
                n=w.submit(goal,workspace=selection) if selection else w.submit(goal,auto=mode=='auto',office=mode=='office')
            focus(n)
            if m.get('preview') is not True and row_state(w,n)['review']!='pending':
                w.resume(n)
            return ''
        if action=='clarify':
            from semantic43 import clarify
            n=number(m.get('id'))
            clarify(w,n,m.get('ticket'),text(m.get('text'),360))
            focus(n)
            return ''
        if action in ('approve','reject','step','resume','cancel'):
            n=number(m.get('id'));focus(n)
            if action in ('step','resume') and approvals.adopt(w,n):return '这是既有计划，请先审批剩余的新建操作。'
            if action in ('approve','reject'):
                approvals.decide(w,n,m.get('ticket'),action=='approve')
                if action=='reject':return '已拒绝剩余步骤，已完成的文件保持原样。'
                if m.get('hold') is True:return '已批准，可手动单步执行。'
            if action=='cancel':return w.cancel(n)
            w.resume(n,action=='step')
            return ''
        if action=='fact':
            self.db.remember(text(m.get('key'),36),text(m.get('value'),300))
            return '已写入本机记忆库'
        if action=='acceptSample':
            n=number(m.get('id'))
            row=w.db.execute('select body from examples where id=? and approved=0',(n,)).fetchone()
            require(row and hashlib.sha256(row[0].encode()).hexdigest()==m.get('token'),'样本已经变化或已审批')
            self.db.approve(n)
            return '样本已通过人工审核，未导出、未训练。'
        if action in ('pref','disablePref','adopt'):
            if action=='adopt':return w.command('/采纳 '+text(m.get('value'),45))
            key=text(m.get('key'),20)
            require(key in OPTIONS,'未知偏好')
            if action=='disablePref':return w.command('/停用偏好 '+key)
            return self.lib.remember(key+'='+text(m.get('value'),20))
        if action=='learn':
            result=self.lib.learn(str(number(m.get('id')))+' '+text(m.get('name'),24))
            return result.splitlines()[0]
        if action=='toggle':
            require(type(m.get('active'))==bool,'技能状态无效')
            return self.lib.command('/启用技能' if m['active'] else '/停用技能',text(m.get('name'),24))
        if action=='skill':
            fields=[text(m.get(k),800) for k in ('name','input','output')]
            if m.get('keyword'):fields.append(text(m.get('keyword'),50))
            require(not any('|' in v for v in fields),'字段不能含竖线')
            status=self.lib.command('/技能规划',' | '.join(fields))
            focus(int(re.match(r'任务 #(\d+)',status)[1]))
            return ''
        if action=='vision':
            require(type(m.get('load')) is bool,'视觉状态无效')
            if m['load']:
                if vision.profile['mode']=='api' and vision.running():vision.close()
                vision.start()
            else:vision.close()
            return '视觉模型已就绪' if m['load'] else ('已断开视觉接口，原服务继续运行' if vision.profile['mode']=='api' else '已释放本次启动的视觉模型')
        raise ValueError('不支持此操作')

    def sample(self,n):
        n=number(n)
        row=self.w.db.execute('select body from examples where id=? and approved=0',(n,)).fetchone()
        require(row,'待审批样本不存在')
        result=quality(self.w.db,n)
        return dict(id=n,quality=result,body=json.loads(row[0])['messages'],
                    token=hashlib.sha256(row[0].encode()).hexdigest())
