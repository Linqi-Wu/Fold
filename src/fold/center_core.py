"""Typed commands and read models for the Windows control center."""
import json,re,hashlib
from pathlib import Path
from agent import listing,require
from workflow import Workflows,LABELS
from journal import Journal,SECRET,checked_workspace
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
_PLEASE=r'(?:请)?(?:帮我|给我|替我|麻烦你)?'
_WRITE=r'(?:起草|拟写|拟|写|草拟|撰写)(?:一?[份条封则个])?(?:关于)?'
_NUM=r'[零〇一二两三四五六七八九十\d]{1,3}'
_DAY=(rf'(?:第{_NUM}周(?:周[一二三四五六日天])?|(?:本|这|下下?|下个)?(?:周|星期|礼拜)[一二三四五六日天末]|'
      rf'今天|明天|后天|今晚|明晚|(?:\d{{4}}年)?{_NUM}月{_NUM}[日号])')
_PERIOD=r'(?:清晨|早上|上午|中午|下午|傍晚|晚上|早|晚)'
_CLOCK=rf'(?:\d{{1,2}}[:：]\d{{2}}|{_NUM} *[点时](?:半|一刻|三刻|{_NUM}分?)?)'
_TIME=rf'(?:{_DAY}(?: *{_PERIOD})?(?: *{_CLOCK})?|(?:{_PERIOD} *)?{_CLOCK})(?: *(?:至|到|[-—~]) *{_CLOCK})?'
_QUOTED=r'(?:“[^“”\n]{1,48}”|「[^「」\n]{1,48}」|《[^《》\n]{1,48}》|"[^"\n]{1,48}")'
_TEAM=rf'(?:{_QUOTED}|[\w·-]{{1,14}}?)(?:组|队|社|班|团|部门)(?:的?(?:成员|同学|同事|伙伴|队员|团员)们?)?'
_GROUP=rf'(?:{_TEAM}|{_QUOTED})'
# 会 is also the ending of event names. Only interpret it as a recipient
# next to an explicit 给/为, never inside an unlabelled heading.
_CLUB=r'[\u4e00-\u9fff]{1,12}?会(?:的?(?:会员|成员|朋友|伙伴)们?)?'
_RECIPIENT=rf'(?:{_GROUP}|{_CLUB})'
_OPENING=re.compile(_PLEASE+rf'(?:(?P<role>给|为)(?P<before>{_RECIPIENT}) *)?'+_WRITE+
                    rf'(?:给(?P<after>{_RECIPIENT})的? *)?')
_EVENT=(rf'(?P<event>(?:{_QUOTED} *)?(?:线上|线下|季度|月度|年度|部门|项目|公司|团队|全体)?'
        r'(?:会议|开会|例会|周会|晨会|年会|组会|评审会|交流会|研讨会|活动|讲座|培训|课程|面试|读书会|分享会|展览|比赛|演出|聚会|排练|彩排|训练|集训|集合))')
_WHEN=rf'(?:(?P<when>{_TIME}) *的? *)?'
_REMINDER=r'(?:群消息|短信|群)?提醒(?:信息|消息|短信)?'
_HEADING=re.compile(_WHEN+rf'(?:(?P<audience>{_TEAM})的? *)??'+_EVENT+
    rf'(?:(?P<change>延期|延后|推迟|取消|改期|报名)?的?(?P<genre>通知|公告|{_REMINDER})|的?邀请(?P<invite>函|信|邮件|))(?:草稿)?')
_NAMED_ACTIVITY=re.compile(rf'(?:(?P<when>{_TIME})(?: *的 *| +))?'
                           r'(?P<name>[\u4e00-\u9fff]{2,14})活动的?(?P<genre>通知|公告)(?:草稿)?')
# An audience may come before the writing verb or beside the date, but
# never bind two audiences. Only an explicit time licenses this word order.
_PAUSE=r' *[，,：:；;。]?(?:\r?\n)? *'
_DETAILS=re.compile(rf'(?:(?:给|请)?(?P<first>{_GROUP}){_PAUSE})?(?:于)?(?P<when>{_TIME}) *的? *'
                    rf'(?:(?P<last>{_TEAM}) *)?(?:在 *(?P<place>[\w· -]{{1,24}}?) *)?'
                    r'(?P<verb>召开|举行|举办|进行|参加|开|来)?'+_EVENT)
_LEAD=re.compile(rf'(?P<genre>{_REMINDER}|群消息|消息|短信|通知|公告){_PAUSE}(?:提醒|通知)? *')
_MODIFIER=re.compile(r'请|提醒|通知|务必|不要|需要|必须|不得|仅|另|然后|要求|限|提前|输出|改成|正文|写成|英文|英语|或|别|禁止|不|取消|改到|改为|只|避免|勿|以及|并且|还要|当作')
_SEPARATOR=r' *(?:[，,；;。](?:\r?\n)?|\r?\n) *'
_KEY=r'(?:主题|时间|地点)'
_LINK=r' *(?:[:：]|为|是|在) *'
_FIELD=re.compile(rf'({_KEY}){_LINK}(.+)')
# A location immediately followed by an activity has no punctuation boundary.
# Only accept an identifiable place ending. Otherwise a change of plans
# such as 暂停训练 could become an invitation with 暂停 inside the venue.
_VENUE=re.compile(r'[\w· -]{0,22}(?:馆|场|室|厅|楼|中心|操场|门口|礼堂|广场|公园|教室|球场|校区|剧院)')
_CHANGE_WORDS=re.compile(r'停|缓|延|推|改|撤|终止|中止|取消|放弃|谢绝|错开|调整|避免|禁止|换|无须|无需')
# Never consume a second request, a count or a nested fact as a free-text
# slot. Quoted labels have their own explicit boundaries.
_CLAUSE=re.compile(rf'^(?:还|再|先)|并|同时|分别|顺便|若|如遇|如果|假如|然后|之后|后去|'
                   rf'{_NUM}(?:条|份|则|封|版|篇|人|名|位|场|元)|'
                   rf'{_KEY}{_LINK}|{_TIME}|须|需|每人|预约|签到|打印|转发|发布|提交|发送|前提|否则|表格|版(?!画)')
_TIME_TAIL=re.compile(r'前|后|左右|之前|之后|以前|以后|开始|结束|截止')
# Restrict bare names to one compact title. A date, venue, policy, style
# request or a second instruction must not become part of that title.
_QUALIFIER=re.compile(r'活动|主题|时间|地点|安排|日期|当天|本周|下周|下月|周末|下次|上次|最近|原定|待定|'
                      r'在|到|至|于|从|面向|针对|给|为了|关于|举办|举行|参加|报名|名额|人数|资格|'
                      r'免费|费用|收费|付费|登记|会员|邀请|条件|规则|携带|带上|'
                      r'重新|继续|恢复|变更|暂|先|再|确认|询问|附上|包含|保留|'
                      r'简短|简洁|简要|正式|轻松|活泼|幽默|温馨|语气|语言|双语|中文|文案|标题|内容|'
                      r'字数|标点|要点|详细|精简|群发|群里|通知|公告|撰写|起草|草拟|每|的|^[把将为用按以让向若如]')
_LABEL=re.compile(r'[\w·-]{1,24}(?: +[A-Za-z0-9-]{1,10})?')
_STYLE=re.compile(r'语气|口吻|双语|简短|简洁|简要|详细|精简|字数|字以内|标点|排版|中英|'
                  r'(?:用|要|更|需|偏|风格)(?:中文|日文|法文|正式|轻松|温馨|活泼|幽默)')
_OTHER_INSTRUCTION=re.compile(r'抄送|密送|转达|代发|代为|转给|副本|转寄|发给|副送|寄给|带上|记得|携带|'
                              r'提醒|带好|附上|附带|还要|记住|顺带|叫上|通知到|注明|写明|包括|包含|列出')
_DRAFT=re.compile(rf'起草|草拟|撰写|拟写|[写拟](?:一|(?:{_NUM} *)?[份条封则个句段篇])|'
                  r'^(?:(?:please|can you|could you) )*(?:compose|draft|write)\b',re.I)
_STRICT=re.compile(r'仅正文|[只仅](?:给|要|写|输出|返回)|不要(?:解释|说明)|不加|逐字|原样|格式|'
                 r'限字|[一二两三四五六七八九十百\d]+\s*(?:字|句|行|段)|'
                   r'\b(?:json|csv|xml|only|exactly|verbatim)\b',re.I)
_COURTESY=re.compile(r'各位(?:好|同事|同学|老师|朋友|伙伴|大家好)?|大家好|您好|'
                       r'请(?:大家)?(?:知悉|留意后续安排|谅解)|'
                       r'(?:给(?:大家|您)?带来(?:的)?不便|由此带来的不便|敬请谅解|深表歉意|非常抱歉)|'
                       r'(?:感谢|谢谢)(?:您|大家|各位)?(?:的)?(?:理解|配合|支持)(?:与配合|和支持)?|特此通知')


def _timed_message(text):
    lead=_LEAD.match(text)
    if lead:
        genre=lead['genre']
        details=text[lead.end():]
    else:
        end=re.search(rf'的?({_REMINDER}|通知|公告)$',text)
        if not end:return
        genre=end[1]
        details=text[:end.start()]
    match=_DETAILS.fullmatch(details)
    if not match:return
    if match['first'] and match['last']:return
    if match['place'] and (not _VENUE.fullmatch(match['place']) or _MODIFIER.search(match['place'])
                           or _CHANGE_WORDS.search(match['place']) or _CLAUSE.search(match['place'])):return
    return dict(event=match['event'],when=match['when'],audience=match['first'] or match['last'],
                place=match['place'],verb=match['verb'],genre=genre,change=None,invite=None)


def _named_activity(heading):
    match=_NAMED_ACTIVITY.fullmatch(heading)
    if not match:return
    name=match['name']
    # An exchange is an activity, but a replacement is a change of plan.
    check=re.sub(r'(?:交|互|置)换(?![成至到为])','',name)
    if (_MODIFIER.search(name) or _CHANGE_WORDS.search(check) or _CLAUSE.search(name) or _QUALIFIER.search(name)
            or _TIME_TAIL.match(name)
            or re.search(rf'{_PERIOD}|{_NUM}(?:个|月|日|号)',name)):
        return
    return dict(event=name+'活动',when=match['when'],genre=match['genre'],named=True,
                audience=None,change=None,invite=None)


def _direct_recipient(opening,group):
    """Keep an event's owner, a writer and multiple parties out of the greeting."""
    if opening['before']:
        if opening['role']!='给':return False
    elif not opening['after'] or not opening[0].endswith(('的',' ')):
        return False
    # Quote boundaries can separate a name from a suffix, such as “山海”队.
    # Neither a conjunction nor a second group can hide in a free stem.
    label=re.sub(_QUOTED,'·',group)
    if _OTHER_INSTRUCTION.search(label) or _STYLE.search(label):return False
    if re.search(r'和|与|及|跟|还有|给|替|代表|代写|转告|转交|^[为向按把将]|^我?(?:代|帮)|'
                 r'(?:各|每|两|多)个?(?:组|队|社|班|团|部门|会)',label):
        return False
    stem=re.sub(r'的?(?:会员|成员|同学|同事|伙伴|队员|团员|朋友)们?$','',label)
    return not re.search(r'(?:组|队|社|班|团|部门|会).+(?:组|队|社|班|团|部门|会)$',stem)


def _plural_recipient(group):
    # Explicit names are not necessarily teams. Avoid assuming plural
    # solely because a person was named in quotation marks.
    return (not re.fullmatch(_QUOTED,group) or
            group[1:-1].endswith(('组','队','社','班','团','会','部门','们','全体成员')))


def _group_salutation(group):
    if not _plural_recipient(group):
        return group+'，您好！'
    if group.endswith(('组','队','社','班','团','会','部门')):
        return group+'的各位，大家好！'
    return group+'，大家好！'


def _event_request(goal):
    """Bind literal fields only if the entire request describes a single event."""
    if len(goal)>220 or _STRICT.search(goal):return
    opening=_OPENING.match(goal)
    if not opening or (opening['before'] and opening['after']):return
    group=opening['before'] or opening['after']
    text=re.sub(r'[。！!]$','',goal[opening.end():])
    heading,*fields=re.split(_SEPARATOR,text)
    match=_HEADING.fullmatch(heading)
    scope=match.groupdict() if match else _named_activity(heading)
    # With two adjacent open-ended names, the end of the recipient
    # must be explicit. Otherwise a person's role can become the title.
    if scope and scope.get('named') and opening['after'] and not opening[0].endswith(('的',' ')):return
    if not scope:
        # Keep punctuation between audience and time. Only labelled fields
        # can follow this complete sentence, validated below like the heading.
        message,*fields=re.split(_SEPARATOR+rf'(?={_KEY}{_LINK})',text)
        scope=_timed_message(message)
        if not scope:return
    if group and scope['audience']:return
    group=group or scope['audience']
    if group and not re.fullmatch(_QUOTED,group):
        stem=re.sub(r'的(?:会员|成员|同学|同事|伙伴|队员|团员|朋友)们?$','',group)
        if _CLAUSE.search(group) or '的' in re.sub(_QUOTED,'',stem):return
        if scope['when'] and _TIME_TAIL.match(group):return
    if group and (_MODIFIER.search(group) or _CHANGE_WORDS.search(group)):return
    if group and (scope['change'] or scope['invite'] is not None):
        if scope['change']=='报名' or not _direct_recipient(opening,group):return
    if scope['genre'] not in ('通知','公告',None) and scope['change']:return
    scope['group']=group
    if scope['change'] not in (None,'报名'):
        # A trailing time could be the old date or the replacement.
        if not fields:return scope
        if len(fields)>1 or scope['change']=='取消':return
        new=re.fullmatch(rf'(?:改到|改至|改为|推迟至|延期至|新时间[:：为]) *({_TIME})',fields[0])
        if not new:return
        scope['new']=new[1]
        return scope
    facts={}
    if scope['when']:facts['时间']=scope['when']
    if scope.get('place'):facts['地点']=scope['place']
    for item in fields:
        field=_FIELD.fullmatch(item)
        if field:key,value=field.groups()
        else:key,value='时间',item
        if key in facts:return
        if key=='时间':
            if not re.fullmatch(_TIME,value):return
        elif not re.fullmatch(_QUOTED,value):
            if (not _LABEL.fullmatch(value) or _MODIFIER.search(value) or
                    _CHANGE_WORDS.search(value) or _CLAUSE.search(value) or _STYLE.search(value)
                    or _OTHER_INSTRUCTION.search(value)):return
        facts[key]=value
    scope['facts']=facts
    return scope


def _notice_reply(scope,reply):
    """Keep a grounded draft or substitute a minimal notice, never an action."""
    event,change=scope['event'],scope['change']
    topic=event+change
    title=topic+scope['genre']
    parts=[s.strip() for s in re.split(r'[，。！、：,:!\n]+',reply) if s.strip()]
    statement=re.compile(r'(?:原定的|本次|此次|本场|本期|这次)?'+re.escape(event)+
                         r'(?:现已|现|将|已|决定)?'+change+('' if change=='取消' else r'(?:举行|进行|召开)?'))
    facts=[p for p in parts if not _COURTESY.fullmatch(p) and p!=title]
    single_title=title not in parts or (parts.count(title)==1 and reply.startswith(title+'\n'))
    if scope['group'] or scope['when'] or scope.get('new') or not (single_title and len(parts)<=8 and len(facts)==1 and statement.fullmatch(facts[0])):
        # No scheduled date, location, commitment, sender or reason can be
        # inferred. Avoid partial deletion that could reverse a negation.
        prefix=f'原定于{scope["when"]}的' if scope['when'] else '本次'
        greeting=_group_salutation(scope['group']) if scope['group'] else '各位好，'
        body=f'{greeting}{prefix}{topic}。'
        if scope.get('new'):body+=f'新时间为{scope["new"]}。'
        elif scope['group'] and change!='取消':body+='新时间：[新时间]。'
        elif change!='取消':body+='新的时间安排请以确认后的通知为准。'
        reply=title+'\n\n'+body+'感谢理解。'
    elif scope['genre']=='公告' and not reply.startswith(title+'\n'):
        reply=title+'\n\n'+reply
    note=f'根据你提供的{topic}信息起草，省略了未说明的原因。'
    if scope['group']:
        used=['收件人','变更事项']+(['原定时间'] if scope['when'] else [])+(['新时间'] if scope.get('new') else [])
        note='根据你提供的'+'、'.join(used)+'起草，未添加变更原因。'
        if not scope.get('new') and change!='取消':note+='新时间留待填写。'
    return reply+'\n\n撰写依据\n'+note


def _event_reply(scope,reply):
    """Use literal slots and at most one validated sentence from the model."""
    if 'facts' not in scope:return _notice_reply(scope,reply)
    event=scope['event']
    invite=scope['invite']
    facts=scope['facts']
    if scope['genre'] not in ('通知','公告',None):
        who=scope['group'] or '大家'
        when=facts.get('时间','[时间]')
        place='在'+facts['地点'] if '地点' in facts else ''
        subject='，主题是'+facts['主题'] if '主题' in facts else ''
        verb=scope.get('verb') or ('' if event in ('开会','排练','彩排','训练','集训','集合') else '参加')
        intro='好，' if verb in ('召开','举办','举行','进行') else '，请记得'
        body=f'{who}{intro}{when}{place}{verb}{event}{subject}。'
        note='根据你给出的事项写成简短提醒。'
        if '时间' not in facts:note+='时间留待填写。'
        return body+'\n\n撰写依据\n'+note
    keys=['主题','时间','地点']
    if scope.get('named') and '主题' not in facts:keys.remove('主题')
    if invite=='邮件':keys.remove('主题')
    if scope['change']=='报名':keys.append('报名方式')
    lines=[key+'：'+facts.get(key,'['+key+']') for key in keys]
    if invite is None:
        title=event+(scope['change'] or '')+scope['genre']
        who=scope['group'] or '各位'
        greeting=who+'好，'
        if scope.get('named') or re.fullmatch(_CLUB,who):
            if who.endswith(('会','社','组','队','班','团','部门')):greeting=who+'的各位，大家好！'
            elif scope['group']:greeting=who+'，大家好！'
        body=title+'\n\n'+greeting+'以下是本次'+event+'的安排。\n'+'\n'.join(lines)
    else:
        title=event+'邀请'+invite
        sentence=re.compile(r'(?:我们)?(?:诚挚邀请|诚邀|邀请|欢迎)(?:您|你|大家|各位)(?:参加|出席)(?:本次|这次)?'+re.escape(event))
        parts=re.split(r'[，。！!：:\n]+',reply)
        phrase=next((s.strip() for s in parts if sentence.fullmatch(s.strip())),f'诚邀您参加{event}')
        recipient=scope['group']
        plural=recipient and _plural_recipient(recipient)
        if recipient:phrase=('诚邀大家参加' if plural else '诚邀您参加')+event
        closing='期待大家的到来！' if plural else '期待您的到来！'
        if invite:
            heading='主题：'+facts.get('主题','[主题]')+'｜'+event+'邀请' if invite=='邮件' else title
            greeting=_group_salutation(recipient) if recipient else '[收件人]，您好！'
            body=f'{heading}\n\n{greeting}\n\n{phrase}。\n'+'\n'.join(lines)+'\n\n'+closing+'\n[署名]'
        else:
            greeting=_group_salutation(recipient) if recipient else ''
            body=greeting+phrase+'。'+'。'.join(lines)+'。'+closing
    note=f'按你的要求起草{title}。'
    if invite is not None and scope['group']:
        used=['收件人','邀请事项']+[key for key in ('主题','时间','地点') if key in facts]
        note='根据你提供的'+'、'.join(used)+'起草。'
    if scope.get('named'):
        used=['活动名称']+(['收件人'] if scope['group'] else [])+[key for key in keys if key in facts]
        note='根据你提供的'+'、'.join(used)+'起草。'
    if invite or any(key not in facts for key in keys):note+='方括号内的信息留待填写。'
    return body+'\n\n撰写依据\n'+note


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
                if stage.get('interpretation31'):item['interpreted31']=True
                if stage.get('read32'):item['read32']=stage['read32']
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
        folder=checked_workspace(folder)
        self.db=Journal(mem)
        try:
            self.w=Workflows(folder,self.db,secondary=test,center=True)
            self.lib=self.w.library
            self.desk=DesktopFlow(self.db.conn,test)
        except Exception:
            self.db.close()
            raise
        self.dialog=[]
        self.recall48=None
        self.window48=None
        self.intent_enabled=lambda:True
        self.last_read32=None
        self.route32='unset'
        self.reason33='none'
        self.decision37='none'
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
        event=_event_request(goal)
        window=self.window48 or qwen.profile.get('context',4096)
        if event or _DRAFT.search(goal):
            rules=('如需起草，只用已给事实。未另作要求时，正文照抄组名等专名、周次和时刻，不改用简称或昵称，不推算。缺项省略或用方括号占位。不要擅加资格、数量、流程、回执、承诺或不变的安排。')
            if event and event.get('named') and not self.dialog:
                rules+=('独立起草活动通知且无其他要求时，正文只列活动全名、指定对象、已给主题、时间和地点。'
                        '缺少时间或地点时用[时间]或[地点]占位，不自行设计活动。')
            if not _STRICT.search(goal):
                rules+=('仅当确实要求起草且未限定格式、篇幅或正文范围、允许解释时，'
                        '稿后空一行，单列“撰写依据”（英文 Draft basis），只说明实际采用的信息或缺项处理，未提供原稿时不声称沿用措辞。')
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
        elif (fresh and event and choice.get('finish_reason') in (None,'stop')
              and len(args['messages'])==2 and args['messages'][-1]==dict(role='user',content=goal)):
            draft=reply.partition('\n\n撰写依据\n')[0].strip()
            reply=_event_reply(event,draft)
        self.dialog=messages+[dict(role='assistant',content=reply)]
        return reply
    def perform(self,m,focus,*,reuse=None):
        w=self.w;action=m.get('action')
        if action=='ask':
            self.last_read32=None
            self.route32='unset'
            self.reason33='none'
            self.decision37='none'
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
            import attachments57,binding61,permissions32
            if mode!='chat':
                permissions32.guard_comparison(goal,self,selected='attachments' in m)
            if permissions32.handles(m):
                return permissions32.perform(self,m,focus)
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
                permissions32.guard_comparison(instruction,self,selected=True)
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
