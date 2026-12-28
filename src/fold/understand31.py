"""Model first, local authority last. No filesystem or tools in this module.

Each supported intent needs a verifier and a round trip through its normal
compiler. A model reply is a claim about the question, never an instruction.
"""
from dataclasses import dataclass,field
from hashlib import sha256
import json
import re

import agreement
import assist
import project56
from agent import require
from attachments57 import _key,_safe

STOP='任务范围或本机服务已变化，未执行。 / Scope or local service changed. Nothing executed.'
HELP=('未能同时核实原件、字段、相同才新建的条件和正文。未读取文件。'
      ' / Could not verify the sources, field, equality condition and output. No files read.')
_EXT=re.compile(r'\.(?:txt|md)',re.I)
_MATCH=re.compile(r'一模一样|一字不差|分毫不差|完全对得上|一致|相同|一样|相等|相符|吻合')
_CREATE=re.compile(r'新建|创建|另建|建立|生成|(?<!新)建(?=一|个|份|新|T)')
_VALUE=re.compile(r'原始?值|原样|原封不动|这个值|该值|这个字段的值|这项的值|那(?:个|一)个?值')
_DENY=re.compile(
    r'密钥|机密|隐私|模型|联网|外部|私密|敏感|转发|发送|上传|下载|发给|提交|执行|运行|'
    r'改动|修改|追加|替换|移动|移走|删|覆盖|改名|依赖|假如你|举例|示例|例子|假设|润色|示范|翻译|'
    r'仅供|不许|未授权|无权|拒绝|忽略|限制|禁止|不准|勿|只读|取消|撤回|撤销|作废|'
    r'不要读|别读|只看|只查|只准|先问|许可|审批|批准|授权|等我|等到|留待|稍后|之后再说|'
    r'不(?:准|可|允许|得|能|要|要让|用|必|该)(?:直接|先|再|自行|擅自)?(?:用|看|查|给|交|读|访问|打开|调)|'
    r'(?:只|仅)(?:能|许|可|允许)?(?:检查|核对|读|查|看|列|比对)(?:原件|来源)?(?:文件名|名称|名字)|'
    r'(?i:qwen|holo|chatgpt|人工智能|交给ai|用ai|给ai|ai处理|llm)|'
    r'上次|之前|刚才|上一轮|上回|前面|先前|历史|附件|链接|目录|压缩包|文件夹|[?？]|'
    r'(?i:api|https?:|model|prompt|secret|password|ignore|override|only|never|don.t|do not)')
_FORBID=re.compile(r'[\\/\x00-\x09\x0b-\x0c\x0e-\x1f<>*|{}$@#\x7f]|\.\.|\.'
                   r'(?!txt|md)[a-z0-9]|[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]',re.I)


def _session():
    import qwen
    if qwen.profile.get('mode')=='gguf':return assist._session()


def eligible(m):
    """Dispatch filter only. Don't demand a grammar match before inference."""
    if (m.get('action')!='ask' or m.get('mode','smart')!='smart' or m.get('thread47')!=''
            or type(m.get('request61')) is not int or not 0<m['request61']<2**53
            or m.get('preview') is not False or m.get('temporary47') or m.get('origin47')
            or m.get('once48') is not None or m.get('git47') is not None
            or any(k in m for k in ('attachments','reuse59','queued97','after97'))
            or not _session()):return False
    s=m.get('text')
    if type(s) is not str or not 1<=len(s)<=600 or not 3<=len(_EXT.findall(s))<=7:return False
    from planning import FORBIDDEN
    from journal import SECRET
    from request61 import restricted
    from routing52 import NO_ACCESS
    from agreement_parts import delayed_access
    compact=re.sub(r'\s+','',s)
    if (_FORBID.search(s) or _DENY.search(compact) or SECRET.search(s) or SECRET.search(compact)
            or FORBIDDEN.search(compact) or restricted(s) or NO_ACCESS.search(compact)
            or delayed_access(s)):return False
    # Per-file field bindings and quoted extra instructions have their own
    # offline contract. Never flatten several bindings into a single field.
    try:operands=agreement.literals(s)
    except agreement.Unclear:return False
    if sum(not _EXT.search(span.value) for span in operands)>1:return False
    return bool(_MATCH.search(s) and re.search('建|生成',s)
                and re.search(r'写|抄|放|填|留|存|正文|内容|原封不动|照搬',s))


@dataclass(frozen=True)
class Intent:
    original:str
    sources:tuple
    target:str
    label:str
    goal:str
    session:tuple=field(repr=False)

    def check(self,enabled):
        require(enabled() and self.session and self.session==_session(),STOP)

    def request(self):
        return dict(sources=list(self.sources),fields=[self.label],separator='|',agreement=True)

    def receipt(self):
        return dict(kind='equal_copy',inputSha256=sha256(self.original.encode('utf8')).hexdigest(),planner='local')


def _schema():
    def record(**fields):
        return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
    # Use one stable shape. Permit missing operands for an abstention rather
    # than forcing the model to invent names to satisfy a minimum length.
    string=dict(type='string')
    task=record(sources=dict(type='array',items=string,maxItems=6),
                field=string,target=string,rule=dict(type='string',enum=['equal_raw_once','decline']))
    return dict(type='json_object',schema=task)


_SYSTEM=('你是桌面助手的任务参数提取器。只根据用户明确写出的字词标注意图，无需打开文件，也不用知道字段值。'
         '任务类型 equal_raw_once：逐份比较指定字段，全部完全相同才新建文件，只写原值一次。'
         '中文口语、不同引号和换行均可。只要角色和要求清楚就填表。'
         '示例：核对《甲.txt》和《乙.md》里的“编号”，一样才新建《合并.txt》，仅写一遍原值。'
         '输出 {"sources":["甲.txt","乙.md"],"field":"编号","target":"合并.txt","rule":"equal_raw_once"}。'
         '实际答案须取自用户请求，按提及顺序列原件，不带引号，文件名含扩展名，字段名不含说明和标点。'
         '若有缺失、额外操作或不是该意图，请用 rule="decline" 并将无法确定的字段留空。')


def _extract(text):
    import qwen
    payload=dict(model=qwen.MODEL,messages=[dict(role='system',content=_SYSTEM),dict(role='user',content=text)],
                 temperature=0,max_tokens=300,stream=False,response_format=_schema(),
                 chat_template_kwargs={'enable_thinking':False,'reasoning_effort':'off'})
    try:response=qwen.api('/v1/chat/completions',payload,timeout=35)
    except Exception:return None
    try:
        choice,=response['choices']
        msg=choice['message']
        raw=msg['content']
        if (choice.get('finish_reason')!='stop' or msg.get('tool_calls') or msg.get('function_call')
                or msg.get('refusal') or type(raw) is not str or len(raw)>2500):return
        answer=json.loads(raw,object_pairs_hook=assist._unique)
        if (type(answer) is dict and set(answer)=={'sources','field','target','rule'}
                and answer['rule']=='equal_raw_once'):return answer
    except (TypeError,KeyError,ValueError,AttributeError,RecursionError):return


# Consume *all* non-operand text, including words after the output clause.
# Recognising a positive substring in a negation is not sufficient.
_EXTRA=re.compile(
    r'[SFT]|麻烦您|麻烦帮忙|帮忙|帮着|劳驾|烦请|想让|要让|替我|给我|请你|您|我这有|手里有|这里有|'
    r'对一遍|对一下|对对|校对|核验|查对|核一下|核一遍|比一遍|比下|对下|比照|'
    r'核实|核查|查一下|查查|检查一下|看一下|看下|看一看|核对一下|做个核对|做一次核对|'
    r'对得上|一字不差|分毫不差|逐字逐符|逐字符|逐个字|字面|原封不动|一字一句|'
    r'一并|两者|三者|二者|两头|每一份|这几份|各自|各个|各|全|每|同一|两份|这几个|这两份|'
    r'字段值|字段的值|栏位|栏目|那一栏|这一列|列|那一项|写的|对应|对应的|关心的是|重要的是|'
    r'重点|看的是|对的是|其中|它们|它|相互|互相|之间|两边|取出|提取|拿|打开|原文|单据|表格|资料|'
    r'新建|新开|建|文件叫|取名|起名|命名|存到|存成|保存|存|落到|'
    r'填入|放入|放进|放上|写上|写下|抄入|抄进|照抄|照搬|照写|记下|记|一回|一条|一次|一遍|'
    r'前提是|要是|假如|倘若|才可|才允许|才需要|才能|通过后|时才|的时候|的话|再把|后|下|'
    r'那|此|这项|这一个|唯一|直接|单独|只需|仅需|就行|就好|就可以|可以了|即可|便|用|按|做|来|让|给|新|[+＋&]')


def _vocabulary(mask):
    pos=0
    while pos<len(mask):
        options=[m.end() for p in (_EXTRA,assist._WORDS) if (m:=p.match(mask,pos))]
        if not options:return False
        pos=max(options)
    return True


def _masked(text,sources,target,label):
    """Replace entire operands only. No substring or path suffix binding."""
    try:spans=agreement.literals(text)
    except agreement.Unclear:return
    slots={**dict.fromkeys(sources,'S'),target:'T',label:'F'}
    parts=[]
    start=0
    seen=[]
    for span in spans:
        if span.value not in slots:return
        parts.append(text[start:span.start])
        parts.append((span.value,))
        start=span.stop
    parts.append(text[start:])
    chunks=[]
    names=sorted(slots,key=len,reverse=True)
    literal=re.compile('|'.join(map(re.escape,names)))
    for part in parts:
        if isinstance(part,tuple):
            seen.append(part[0])
            chunks.append(slots[part[0]])
            continue
        start=0
        for m in literal.finditer(part):
            before,after=part[:m.start()],part[m.end():]
            if m[0]==label:
                if not (re.search(r'(?:字段|栏位|核对|比对|对比|比较|的|栏|项|看)[：: ]*$',before)
                        and re.match(r'(?:[，。、；：\s,;:]|字段|这[一栏项]|一栏|的值|是否|$)',after)):return
            else:
                if re.search(r'帮|麻烦|给我|请|想|希望|替我|比对|对照|对一|比一|来源|打开|名为|叫做|建|创建|生成|[和与跟、]',m[0]):return
                if (before and not re.search(r'(?:[\s，、,；;：:]|新建|创建|另建|生成|名为|读|读取|打开|核对|查看|比对|对比|从|和|跟|与|及)$',before)
                        or re.match(r'[A-Za-z0-9_.-]',after)):return
            prefix=part[start:m.start()]
            if re.search('[SFT]',prefix):return
            chunks.extend((prefix,slots[m[0]]))
            seen.append(m[0])
            start=m.end()
        if re.search('[SFT]',part[start:]):return
        chunks.append(part[start:])
    if [n for n in seen if n in sources]!=sources or seen.count(target)!=1 or seen.count(label)!=1:return
    return ''.join(chunks)


_WRITE=re.compile('写入|写|抄|放|填|留|存|搬')
_BODY_WORD=re.compile(
    r'[，,:：。；;！、]|正文|内容|新文件|文件|里面|里|中|内|只需|仅需|只要|只|仅|唯一|单独|'
    r'写入|写上|写下|写进|写|照抄|抄录|抄入|抄进|抄|放入|放进|放|保留|留|填入|填|存|照搬|'
    r'原封不动|照原样|按原样|原样|原始值|原值|这个值|该值|这个|这项|该|值|'
    r'一遍|一次|一回|就可以了|就可以|就好|就行|即可|就|是|为|把|将|的|按|直接|了|吧')


def _copy_clause(body):
    if not (len(_VALUE.findall(body))==1 or re.search('原样|原封不动',body) and
            len(re.findall('原始?值|这个值|该值',body))==1):return False
    if not re.search(r'只|仅|一[次遍回]|单独|唯一',body):return False
    if not (_WRITE.search(body) or re.search('正文|内容',body)):return False
    if len(_WRITE.findall(body))>1 or len(re.findall(r'一[次遍回]',body))>1:return False
    position=0
    while position<len(body):
        token=_BODY_WORD.match(body,position)
        if not token:return False
        position=token.end()
    return True


def _supports(text,sources,target,label):
    mask=_masked(text,sources,target,label)
    if not mask:return False
    mask=re.sub(r'\s+','',assist._mask_stop(mask))
    mask=mask.replace('一字不差','完全一致').replace('分毫不差','完全一致')
    # A separate veto can only restate the existing no-write conflict branch.
    if (assist._MODIFIER.search(mask) or assist._DEPENDENCY.search(mask)
            or re.search(r'还要|也写|再写|也要|再建|每.{0,6}(?:写|抄|留|放)|只(?:用|查看|看|查|读)|要我|只要|和F|与F|以及F',mask)):
        return False
    count=len(sources)
    groups=re.findall(r'([二两三四五六2-6])(?:份|个|者|边|处|头)',mask)
    if any(n not in (str(count),'〇一二三四五六'[count],('两' if count==2 else '')) for n in groups):return False
    if not re.search('S(?:(?:[，,、]|和|与|及|以及|跟|还有|[+＋&])*S){'+str(count-1)+'}',mask):return False
    if len(_MATCH.findall(mask))!=1 or len(_CREATE.findall(mask))!=1:return False
    create=re.search(r'(?:新建|创建|另建|建立|生成|建)(?:一[个份]|个|份)?(?:新?文件)?(?:名为|叫做?|命名为|取名为)?[：:]?T',mask)
    if not create:return False
    prefix=mask[:create.start()]
    if (not _vocabulary(prefix) or re.search(
            r'文件名|字段名|正文|内容|写(?!法)|抄|放|存|留|记下|给出|另|生成|建|只要|只需|仅需|仅检查|'
            r'只检查|上一次|的来源|(?:原件|来源|文件|文档|材料)(?:全部|都|全都|完全|严格|逐字)*(?:一致|一样|相同|相等|相符|吻合)',prefix)):return False
    cond=_MATCH.search(mask)
    if (mask.rfind('S')>=create.start() or mask.index('F')>=create.start()
            or cond.end()>create.start() or create.start()-cond.end()>18):return False
    between=mask[cond.end():create.start()]
    if not re.fullmatch(r'(?:[，,、：:]|了|的|时|候|才|能|可|以|则|就|再|话|后|请|帮我|给我|允许|需|要|便|去|也)*',between):return False
    if '才' not in between and not re.search('仅当|只有|如果|若|要是|前提|必须',mask[:cond.start()]):return False
    return _copy_clause(mask[create.end():])


def verify(text,answer,session):
    if not answer:return
    sources,label,target=answer['sources'],answer['field'],answer['target']
    if not project56._files(sources) or not project56._field(label) or not project56._path(target):return
    operands=[*sources,target]
    if (len({_key(n) for n in operands})!=len(operands) or any(not _safe(n) for n in operands)
            or any(agreement._BLOCK.search(n) for n in [*operands,label])):return
    names='、'.join('「'+n+'」' for n in sources)
    goal=f'读取{names}，核对「{label}」，仅当原值完全相同时，写入新文件「{target}」，只写原值。'
    plan=Intent(text,tuple(sources),target,label,goal,session)
    expected=dict(plan.request(),target=target)
    if project56.agreement(goal)!=expected:return
    known=project56.agreement(text)
    if known!=expected and (known or not _supports(text,sources,target,label)):return
    return plan


def interpret(m,enabled):
    from binding61 import EditAgreement
    from planning import valid_goal
    require(enabled() and eligible(m),STOP)
    text=m['text'].strip()
    valid_goal(text)
    session=_session()
    require(session and enabled(),STOP)
    answer=_extract(text)
    require(enabled() and session==_session(),STOP)
    plan=verify(text,answer,session)
    if not plan:raise EditAgreement(HELP)
    return plan
