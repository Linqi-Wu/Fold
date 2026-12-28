"""One-shot local review of a quoted, incomplete Smart request.

No archive, filesystem, tool or workflow handles. The model can recognize or
decline a role assignment. A partial reading can never produce a draft.
"""
import json
from hashlib import sha256
import re
import secrets
import time

import agreement
from attachments57 import _safe, _key


_DEST_VERB = (r'(?:新建|创建|建立|另建|建个|建(?=一个|一份|个|新文件)|生成|写入|写到|写进|写至|'
              r'存入|另存为|保存为|保存到|输出到)')
_TARGET = re.compile(r'(?:'+_DEST_VERB+r'(?:一个|一份|个)?(?:新文件)?(?:名为|叫做?|命名为)?|'
                     r'新文件(?:名)?(?:叫|为|是|名为|[：:])?)\s*$')
_MATCH = re.compile(r'一致|相同|一样|相等|相符|吻合')
_VALUE = re.compile(r'原值|原样|原始值')
_COPY_VERB = r'(?:写入|写进|写到|写至|写|抄录|抄|放|保留|留|填)'
_BODY = re.compile(
    _COPY_VERB+r'\s*(?:一次|一遍)?\s*(?:这个|该|这项)?\s*(?:原值|原始值)|'
    r'(?:原值|原始值|这个值|该值)\s*(?:照原样|按原样|原样)?\s*(?:只|仅|单独)?\s*'+_COPY_VERB)
# Even a perfect literal match is not permission to drop a modifier. Every
# unquoted token must be part of a limited comparison/copy vocabulary. The
# order stays flexible. Unknown words and secondary requests fail closed.
_WORDS = re.compile(
    r'[\s，。、！？,；：:;?!]+|[二两三四五六2-6](?:份|个文件|个文档|个原件|边|处)|'
    r'逐一|分别|逐份|帮忙|麻烦|帮我|请|我|想要|想|需要|希望|要求|要|能|可以|你|吧|吗|呢|一下|'
    r'核对|查阅|查看|翻阅|确认|核实|比对|对照|对比|检查|比较|比比|对一对|比一比|对一下|比一下|'
    r'查|看看|看|读一下|读取|读|取自|来源|原件|文档|文件名|文件|记录|资料|材料|'
    r'原值|原始值|原样|照原样|按原样|取值|填写|填|写法|值|正文|内容|字段名|字段|'
    r'关键|关心|关注|前提|条件|结果|这件事|这项|这个|那个|该|这一|一栏|一项|栏|项|'
    r'全部|全都|每份|每个|所有|各份|都|均|完全|严格|逐字|一模一样|一致|相同|相等|一样|相符|吻合|'
    r'只有|仅当|如果|若|必须|才能|才|再|时|则|先|建个|新建|创建|建立|一个|一份新文件|一份|'
    r'另建|生成|写至|建(?=一个|一份|新文件)|命名为|叫做|'
    r'新文件|名为|叫|写入|写进|写到|写|抄录|抄|保留|留|保存到|输出到|另存为|保存为|存入|'
    r'里面|还有|给出|一次|一遍|单独|仅|只|把|将|放|到|也|这|上|里|中|内|的|得|是|为|跟|和|与|'
    r'以及|及|有|在|从|了|就|好|行|即可|比|个')
_COUNT = re.compile(r'([一二两三四五六七八九十\d]+)(?:份|个文件|个文档|个原件|边|处)')
_MODIFIER = re.compile(
    r'确认|(?<!帮)我核|(?<!帮)我查|要我|请我|经我|每(?:个|份).{0,6}(?:写|抄|留|放)|'
    r'(?:只|仅)(?:查|读|看|翻阅|用|比对|对照|核对)|'
    r'(?:和|与|及|还有|跟)(?:文件|字段|名字|正文|内容|原值)|'
    r'(?:文件名|字段名|原值|正文)(?:和|与|及|还有|跟)|'
    r'(?:写|抄|留|放)(?:上)?(?:原值)?(?:两|[二三四五六])')
_ACTION = 'reviewAgreement'


def _instruction(text):
    index=0
    while index<len(text):
        match=_WORDS.match(text,index)
        if not match:return False
        index=match.end()
    return True


def _outside(text, spans):
    """Exclude every operand from the evidence, preserving character positions."""
    mask=list(text)
    for span in spans:
        mask[span.start:span.stop]=' '*(span.stop-span.start)
    return ''.join(mask)


def _evidence(text, outside, phrase, pattern):
    if type(phrase) is not str or not 2<=len(phrase)<=100:return False
    offset=text.find(phrase)
    while offset>=0:
        end=offset+len(phrase)
        if outside[offset:end]!=phrase:
            offset=text.find(phrase,offset+1)
            continue
        if pattern is _VALUE:
            # A single noun is not proof of the requested writing action.
            # Require the complete copy phrase, separate from the equality.
            if any(offset<=b.start() and b.end()<=end and pattern.search(b[0])
                   for b in _BODY.finditer(outside)):return True
        elif pattern.search(outside,offset,end):return True
        offset=text.find(phrase,offset+1)
    return False


def candidate(text):
    """Bind whole literal roles locally, without guessing a name or reading a file."""
    return _recognize(text,partial=False)


def inspection(text):
    """Recognize operands for explanation only. Never construct a revised goal."""
    from journal import SECRET
    if type(text) is not str or not 1<=len(text)<=600 or SECRET.search(text):return
    return _recognize(text,partial=True)


_STOP_REVIEW=re.compile(
    r'拒绝|限制|禁|不要|不许|不得|先问|确认|审批|许可|授权|同意|征得|等我|通知|勿|忽略|只读|不要读|'
    r'只要|大致|近似|误差|允许|前几|后几|[前后末][一二两三四五六\d]|多数|任意|任选|部分|取整|'
    r'翻译|举例|例子|示例|假设|聊天|历史|上次|附件|链接|密码|口令|令牌|私钥|密钥|'
    r'覆盖|移动|修改|删除|替换|追加|加上|另加|再加|上传|下载|发给|发送|发到|转发|提交|执行|运行|'
    r'同时|顺便|副本|[二两三四五六2-6]次|[二两三四五六2-6]遍|第[一二两三四五六\d]|'
    r'标题|日期|名字|一起|加在|也放|先别|之前|授权|参考|另存|再写|改成|间隔|换算|解释|润色|'
    r'对不上|否则|分歧|冲突|差别|不同|差异|出入|照做|即使|即便|废弃|审核|批准|签字|征求|'
    r'沿用|上轮|上回|刚才|上次|等到|待我|[前后末][一二两三四五六七八九十\d]')
_DEPENDENCY=re.compile(r'我(?:先|再|要先)(?:核|看|查|读|确)|由我|经我|等我|先由|才问|[吗么][？?]|[?？]')
# A literal list alone cannot settle an alternative group, a forwarded
# attachment or a list from another occasion. Never offer to resolve these
# through model review, including when the original would be retained.
_OTHER_GROUP=re.compile(
    r'随(?:信|文|邮件|函|件|消息)?附|附来|转发的|另外|或(?:者)?另|二选一|'
    r'(?:另(?:一)?|那|其余|其他|别的|剩下的|任选)(?:一?[组批份]|文件|材料|文档|原件|来源)|'
    r'(?:上(?:个)?(?:周|月|星期)|昨天|昨日|前天|之前|上回|上轮|上次).{0,8}(?:列|选|传|交|发)')


def _mask_stop(text):
    """Ignore at most one standalone veto when counting positive evidence.

    Preserve every offset. The original text including the veto is shown,
    never rewritten, and must still pass validation if submitted.
    """
    from agreement_parts import _VETO
    for m in re.finditer(r'[^，。！？,；;?!\r\n]+',text):
        veto=_VETO.fullmatch(m[0].strip())
        if veto and not veto['subject']:
            return text[:m.start()]+' '*len(m[0])+text[m.end():]
    return text


def _recognize(text,*,partial):
    if type(text) is not str or not 1<=len(text)<=600:return
    from request61 import restricted
    if restricted(text):return
    try:quoted=agreement.literals(text)
    except agreement.Unclear:return
    if not 4<=len(quoted)<=8:return
    surrounding=_outside(text,quoted)
    from agreement_parts import delayed_access,frame
    if delayed_access(text):return
    if not partial and (evidence:=frame(text)) and evidence.unresolved:return
    compact=re.sub(r'\s+','',surrounding)
    # This reviewer can check a single literal equality clause. It cannot
    # verify an indirect condition, a pass definition or an outside reply.
    if (_DEPENDENCY.search(compact) or _OTHER_GROUP.search(compact) or re.search(
            r'通过|(?:条件|前提)(?:成立|满足|得到满足)|满足(?:这项|这一|这个|该|上述|此)?(?:条件|前提)|'
            r'收到|回复|答复|消息后|批准后|签字后',compact)):return
    if partial:
        # Unfamiliar context may be displayed for correction, never elided
        # to synthesize a command. Keep the exact input for the single click.
        from save67 import _HISTORY
        if _HISTORY.search(surrounding):return
        surrounding=_mask_stop(surrounding)
        if (_STOP_REVIEW.search(re.sub(r'\s+','',surrounding))
                or any(_STOP_REVIEW.search(q.value) for q in quoted)
                or re.search(r'[^\u3400-\u9fff0-9\s，。、！？,；：:;?!]',surrounding)
                or re.search(r'不(?!加换行|换行)|别|无须|无需|跳过|排除',surrounding)
                or len(_BODY.findall(surrounding))!=1):return
    elif not _instruction(surrounding):return
    if (_MODIFIER.search(re.sub(r'\s+','',surrounding))
            or re.search(r'只要|只读|只看|先问|是否|还要|另加|再写|也写',re.sub(r'\s+','',surrounding))
            or len(_MATCH.findall(surrounding))!=1
            or not _VALUE.search(surrounding)
            or not re.search(r'只(?!有)|仅(?!当)|一遍|一次|单独',surrounding)
            or not re.search(r'写(?!法)|抄|放|留|保存|输出|存入',surrounding)
            or not re.search('前提|仅当|只有|才|条件是|必须|若|如果',surrounding)
            or not re.search('新文件|新建|创建|另建|生成|建立|建个',surrounding)):
        return
    names=[]
    last_source=None
    count_mask=surrounding
    field=target=None
    for match in quoted:
        word=match.value
        if re.fullmatch(r'[\w（）() \-]{1,60}\.(?:txt|md)',word,re.I):
            if not _safe(word) or agreement._BLOCK.search(word):return
            prefix=text[:match.start].rstrip()
            suffix=text[match.stop:].lstrip()
            role=_TARGET.search(prefix)
            if role or (prefix.endswith(('叫','名为')) and suffix.startswith('的新文件')):
                if target:return
                target=word
                if role:
                    count_mask=surrounding[:role.start()]+' '*(match.start-role.start())+surrounding[match.start:]
            else:
                if last_source is not None and not re.fullmatch(
                        r'[\s、，,]*(?:和|与|及|以及|跟|还有)?\s*',text[last_source:match.start]):
                    return
                if re.search(r'(?:新建|生成|写入|写进|写到|存到|另存为|输出到|保存为|创建|名为|叫)(?:一个|一份|到)?$',prefix):
                    return
                names.append(word)
                last_source=match.stop
        elif field is None and re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}',word):
            field=word
        else:return
    if not target or not field or not 2<=len(names)<=6:return
    if len({_key(n) for n in names+[target]})!=len(names)+1:return
    # A comparison can itself mention "original value". Only accept one
    # separate, explicit copy requirement that identifies its own payload.
    body=_BODY.search(count_mask)
    if (not body or re.search(r'字段名|文件名|文件内容|原件内容|文档内容',re.sub(r'\s+','',count_mask))
            or re.search(_COPY_VERB,count_mask[:body.start()]+' '+count_mask[body.end():])):
        return
    # count_mask excludes the destination's own verb. A second creation
    # cannot be represented by the one-target suggestion, even on a click.
    rest=count_mask[:body.start()]+' '+count_mask[body.end():]
    # A trailing predicate can refer back to a destination already named
    # before the sources ("...完全一致才可以新建。"). It has no second object.
    rest=re.sub(r'(?:'+_MATCH.pattern+r')\s*才(?:能|可|可以)?(?:新建|创建)\s*[。！!]?\s*\Z','',rest)
    if re.search(_DEST_VERB,rest) or re.search(
            r'(?:还|又|也|想|要|需|给我|再|另)(?:再|另|需要|要)?(?:一个|一份|个)?新文件',rest):return
    for n in _COUNT.findall(count_mask):
        if agreement._NUM.get(n,n)!=len(names) and n!=str(len(names)):return
    if partial:return dict(sources=names,field=field,target=target)
    draft=('读取'+'、'.join('「'+n+'」' for n in names)+'，核对「'+field+
           '」，仅当原值完全相同时，写入新文件「'+target+'」，只写原值。')
    try:
        bound=agreement.parse(draft)
    except agreement.Unclear:
        return
    if bound!=dict(sources=names,fields=[field],target=target,separator='|',agreement=True):return
    return dict(sources=names,field=field,target=target),draft


def _unique(pairs):
    data=dict(pairs)
    if len(data)!=len(pairs):raise ValueError()
    return data


def _session():
    """Bind a suggestion to one local service without storing its credential."""
    import qwen
    session=qwen.local_session
    if (qwen.rotation is None and qwen.profile.get('mode') in ('builtin','gguf')
            and type(session) is str and session and re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}',qwen.BASE)):
        return qwen.BASE,qwen.MODEL,sha256(session.encode()).digest()


def _fragments(text):
    """Return all short, literal-free spans in order, without assigning roles."""
    parts=[]
    start=0
    for stop,end in [(q.start,q.stop) for q in agreement.literals(text)]+[(len(text),len(text))]:
        for raw in re.split(r'[，。、！？,；：:;?!\r\n]',text[start:stop]):
            phrase=raw.strip()
            if 2<=len(phrase)<=100:parts.append(phrase)
        start=end
    return list(dict.fromkeys(parts))


def _review_format(fragments):
    """Restrict the shape, never supply a role assignment or force agreement."""
    def record(**fields):
        return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    string=dict(type='string',minLength=1)
    files=dict(type='array',items=string,minItems=2,maxItems=6)
    # Use the same unlabelled choices for both roles. The local verifier
    # still checks each claim against the source, even with a valid schema.
    evidence=dict(type='string',enum=fragments)
    extraction=record(sources=files,field=string,target=string,match=evidence,value=evidence)
    abstention=record(decline=dict(const=True))
    return dict(type='json_object',schema=dict(anyOf=[extraction,abstention]))


def _suggest(text, session, *, partial=False, automatic=None):
    import qwen
    known=inspection(text) if partial else candidate(text)
    if not session or session!=_session() or not known:return dict(draft='',reason='unavailable')
    if partial:expected=known
    else:expected,draft=known
    outside=_outside(text,agreement.literals(text))
    if partial:outside=_mask_stop(outside)
    fragments=_fragments(text)
    if len(fragments)<2 or len(fragments)>40:return dict(draft='',reason='evidence')
    system=('你只负责从一句中文请求中摘录信息，供用户复核。不执行，不解释。\n'
            '若用户只要求核对多个文件的同一字段、全部相同才新建文件且只写一次原值，输出五项 JSON。\n'
            'sources 数组仅列出要读取的文件，按出现顺序，每个文件名一个字符串。不要列新文件。'
            'field 只取要比较的字段名称，不要加字段、关键是等介绍词。target 仅取新建文件的名字。'
            '名称的引号可各不相同，包括书名号和反引号。只去外层引号，保留扩展名和空格。\n'
            '格式示意：{"sources":["来源一","来源二"],"field":"字段名","target":"新文件名","match":"相等条件","value":"正文写法"}。\n'
            '从以下片段原样选择两段不同的证据。match 是相等条件，value 是正文写法，须包含写入动作。\n'
            +json.dumps(fragments,ensure_ascii=False)+'\n'
            '如果只是举例、有其他要求、部分相同即可、被禁止或无法确定，输出 {"decline":true}。')
    if partial:
        system=('本次仅标出原话中明确的文件角色和两段依据，另有待澄清的句子。保留所有限制，不改写请求。\n'+system)
    payload=dict(model=qwen.MODEL,messages=[dict(role='system',content=system),dict(role='user',content=text)],
                 response_format=_review_format(fragments),temperature=0,stream=False,max_tokens=320,
                 chat_template_kwargs={'enable_thinking':False,'reasoning_effort':'off'})
    try:
        response=qwen.api('/v1/chat/completions',payload,timeout=35)
    except Exception:
        return dict(draft='',reason='service')
    # Return only a locally constructed draft or a fixed reason. Neither
    # the model's wording nor a transport diagnostic belongs in the UI.
    declined=dict(draft='',reason='declined')
    try:
        choice,=response['choices']
        msg=choice['message']
        if (choice.get('finish_reason')!='stop' or msg.get('tool_calls')
                or msg.get('function_call') or msg.get('refusal')):return declined
        raw=msg.get('content')
        if type(raw) is not str or len(raw)>2500:return declined
        answer=json.loads(raw,object_pairs_hook=_unique)
    except (AttributeError,KeyError,TypeError,ValueError,RecursionError):
        return declined
    if type(answer) is not dict:return declined
    if set(answer)=={'decline'} and answer['decline'] is True:
        return dict(draft='',reason='abstained')
    if set(answer)!=set(expected)|{'match','value'}:return declined
    if any(answer[k]!=v for k,v in expected.items()):return dict(draft='',reason='roles')
    if answer['match']==answer['value']:return dict(draft='',reason='evidence')
    if automatic is not None and (partial or (answer['match'],answer['value'])!=automatic):
        return dict(draft='',reason='evidence')
    for key,pattern in [('match',_MATCH),('value',_VALUE)]:
        if not _evidence(text,outside,answer[key],pattern):return dict(draft='',reason='evidence')
    if partial:
        # Return complete phrases copied from the original menu. Never
        # return model prose, a cropped condition or a replacement prompt.
        if (any(answer[k] not in fragments for k in ('match','value'))
                or not re.search(r'原值|原始值',answer['value'])):
            return dict(draft='',reason='evidence')
        return dict(draft='',reason='clarify',evidence=[answer['match'],answer['value']])
    return dict(draft=draft)


def correlation(command):
    if (type(command) is not dict or set(command)!={'action','request61','thread47','reviewToken'}
            or command['action']!=_ACTION or type(command['request61']) is not int
            or not 0<command['request61']<2**53 or type(command['thread47']) is not str
            or type(command['reviewToken']) is not str
            or not re.fullmatch('[0-9a-f]{32}',command['reviewToken'])
            or not re.fullmatch('(?:[0-9a-f]{32})?',command['thread47'])):
        return {}
    return {k:command[k] for k in ('request61','thread47','reviewToken')}


# Automatic review is deliberately narrower than manual review. Limit it
# to positive context statements, never an arbitrary unparsed instruction.
_WHEN = r'(?:(?:今天|明天|后天|周末|周[一二三四五六日])(?:早上|上午|中午|下午|晚上)?|今早|明早|今晚|明晚|早上|上午|下午|晚上|稍后)'
_SITE = r'(?:仓库|门店|前台|店里|车间|办公室|库房|现场|公司|部门|团队|小组)'
_OCCASION = r'(?:交接班?|交班|换班|值班|轮班|开会|晨会|例会|盘点|对账|交接工作|登记|交接手续|复盘|汇报|交接材料)'
_CONTEXT = re.compile(
    _WHEN+r'(?:(?:轮到)?(?:我|我们|大家|'+_SITE+r'))?(?:就)?(?:要|需要|会|准备|负责)?'+_OCCASION+
    r'|(?:这|这些|这次|本次)(?:是|用于|是给)(?:'+_SITE+r')?'+_OCCASION+r'(?:用的|用)?')


def _read_only_start(text, span, request):
    """A fresh Smart ask can check one unresolved passage locally.

    No edited text leaves this function. Only the full, original message
    goes to the planner. The smaller text is used solely to cross-check
    literal roles against the strict parser. Never submit or save it.
    """
    if (request.get('action')!='ask' or request.get('mode')!='smart'
            or request.get('thread47')!='' or request.get('preview',False) is not False
            or request.get('temporary47') or request.get('origin47')
            or request.get('once48') is not None or request.get('git47') is not None
            or any(k in request for k in ('attachments','reuse59','queued97','after97'))
            or re.search(r'模型|推理|联网|隐私|许可|授权|保密|私密|不要|无需|禁止|不能|别用|先问|示例|例子|上次|之前|系统提示',text)):
        return False
    if (type(span) is not list or len(span)!=2 or any(type(x)!=int for x in span)
            or not 0<=span[0]<span[1]<=len(text)):return False
    # inspection accepts only BMP characters in the surrounding text.
    # Enforce one code unit per position throughout before using UI offsets.
    if any(ord(x)>65535 or not x.isprintable() and x not in '\r\n\t' for x in text):return False
    match=next((m for m in re.finditer(r'[^，。！？,；;?!\r\n]+',text)
                if m.start()+len(m[0])-len(m[0].lstrip())==span[0]
                and m.start()+len(m[0].rstrip())==span[1]),None)
    if not match:return False
    phrase=match[0].strip()
    if text.count(phrase)!=1 or not _CONTEXT.fullmatch(phrase):return False
    from project56 import agreement as exact
    part=text[:match.start()].rstrip(' ，,')+'。'+text[match.end():].lstrip(' ，,')
    plan=exact(part)
    return bool(plan and inspection(text)==dict(sources=plan['sources'],field=plan['fields'][0],
                                               target=plan['target']))


_ASK_START=re.compile(
    r'(?:(?:请|麻烦)?(?:你)?(?:帮我|帮忙)?|我(?:想要?|希望|需要))'
    r'(?:逐份|逐一)?(?:比一下|比一比|对一下|对一对|核对|核实|对照|对比|比较|比对|查阅|查看|检查|看看|读取)'
    r'(?:一下)?\s*(?:原件|文件|资料|文档)?\s*S')
_FIELD_START=re.compile(r'(?:(?:我)?(?:关键|关注|关心)(?:的)?(?:是|为)?|(?:核对|比较)?字段(?:是|为)?)'
                        r'\s*F(?:这?一?[栏项])?')
_COMPLETE_BODY=re.compile(r'(?:正文|内容)?(?:只|仅)(?:原样)?(?:写入?|抄录?|保留|放)'
                          r'(?:(?:一次|一遍)(?:原值|原始值)|(?:原值|原始值)(?:一次|一遍))')


def _first_suggestion(text,request,roles):
    """Return the two complete original fragments for a local suggestion.

    The candidate reader can recognize literal roles amid flexible wording.
    Going first also requires a complete account of every clause. A typed
    copy of the user's gate and body must pass the ordinary comparison
    parser. This check returns no permission to open a source or plan a job.
    """
    if (request.get('action')!='ask' or request.get('mode')!='smart'
            or request.get('thread47')!='' or request.get('preview') is not False
            or request.get('temporary47',False) is not False or request.get('origin47',0)!=0
            or request.get('once48') is not None or request.get('git47') is not None
            or any(k in request for k in ('attachments','reuse59','queued97','after97'))
            or re.search(r'模型|推理|联网|隐私|许可|授权|保密|私密|秘密|不要|无需|禁止|不能|别用|先问|示例|例子|上次|之前|系统提示',text)
            or any(not c.isprintable() and c not in '\r\n\t' for c in text)):
        return
    # Quoted operands have distinct names, and the candidate vocabulary
    # permits no Latin letters outside them. Collapse only a contiguous
    # list with explicit separators. An extra instruction cannot disappear.
    spans=agreement.literals(text)
    names=roles['sources']
    if [q.value for q in spans]!=[*names,roles['field'],roles['target']]:return
    for left,right in zip(spans,spans[1:len(names)]):
        if not re.fullmatch(r'\s*(?:、|，|,|以及|和|与|及|跟)\s*',text[left.stop:right.start]):return
    field,target=spans[-2:]
    view=(text[:spans[0].start]+'S'+text[spans[-3].stop:field.start]+'F'+
          text[field.stop:target.start]+'T'+text[target.stop:])
    chunks=[s.strip() for s in re.split(r'[，,。；;\r\n]',view) if s.strip()]
    if len(chunks)!=4 or not _ASK_START.fullmatch(chunks[0]) or not _FIELD_START.fullmatch(chunks[1]):
        return
    action,body=chunks[2:]
    if not action.endswith('T') or not _COMPLETE_BODY.fullmatch(body):return
    gate=action[:-1].strip()
    if (not re.search(r'(?:原值|原始值)',gate) or not re.search(r'才(?:能|可|可以)?(?:新建|创建|另建)$',gate)
            or any(part not in _fragments(text) for part in (gate,body))):return
    # Never replace a vague instruction with a preferred condition. Check
    # the full original predicate, destination verb and body a second time.
    canonical=('读取'+'、'.join('「'+n+'」' for n in names)+'，核对「'+roles['field']+
               '」，'+gate+'「'+roles['target']+'」，'+body+'。')
    try:spec=agreement.parse(canonical)
    except agreement.Unclear:return
    if spec==dict(sources=names,fields=[roles['field']],target=roles['target'],separator='|',agreement=True):
        return gate,body


class Review:
    """One local host, one workspace, one short-lived request. No saved state."""
    def __init__(self):
        self.clear()

    def clear(self):
        self.generation=object()
        self.pending=None

    def issue(self,exc,request,event,thread):
        self.clear()
        if not event.get('editAgreement') or event.get('agreementGap'):return
        text=getattr(exc,'review_text',None)
        session=_session()
        partial=bool(getattr(exc,'clarify_span',None))
        if (not text or type(request.get('text')) is not str or request['text'].strip()!=text
                or event['thread47']!=thread or request.get('git47') is not None
                or any(k in request for k in ('queued97','after97','reuse59','attachments'))
                or not session or (partial and event.get('clarifySpan')!=exc.clarify_span)
                or not (known:=(inspection(text) if partial else candidate(text)))):
            return
        from journal import SECRET
        from planning import valid_goal
        if SECRET.search(text):return
        try:valid_goal(text)
        except ValueError:return
        token=secrets.token_hex(16)
        automatic=None
        if not partial and not any(k in event for k in ('clarifySpan','checkNow','reviewOnly','agreementGap')):
            automatic=_first_suggestion(text,request,known[0])
        self.pending=(dict(action=_ACTION,request61=event['request61'],thread47=thread,reviewToken=token),
                      text,time.monotonic()+120,session,partial,automatic)
        event['reviewToken']=token
        if automatic:event['suggestNow']=True
        if partial:
            event['reviewOnly']=True
            if _read_only_start(text,exc.clarify_span,request):
                event['checkNow']=True

    def run(self,command,thread,enabled):
        return self.result(command,thread,enabled)['draft']

    def result(self,command,thread,enabled):
        unavailable=dict(draft='',reason='unavailable')
        generation=self.generation
        saved,self.pending=self.pending,None
        if not saved:return unavailable
        request,text,until,session,partial,automatic=saved
        def active():
            return (time.monotonic()<until and enabled() and generation is self.generation
                    and session==_session())
        try:
            if (not correlation(command) or request!=command
                    or thread!=request['thread47'] or not active()):return unavailable
            suggestion=_suggest(text,session,partial=partial,automatic=automatic)
            if active():return suggestion
        except Exception:
            pass  # Do not return a transport error or model output to the bridge.
        return unavailable
