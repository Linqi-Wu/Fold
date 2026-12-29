"""First-turn local text checks with independent read and create decisions.

The planner sees only the request. A locally grounded scope can read named
records. A read result contains locations and digests, never an output value.
Only a separate, verified proposal can enter the existing approval workflow.
"""
from dataclasses import dataclass
from hashlib import sha256
import re
import stat

import agreement
from agent import require,safe,validate
from attachments57 import _key,_safe
from binding61 import EditAgreement
from journal import SECRET
from planning import valid_goal,referenced,digest,dumps
import project56
import routing52
import language33 as lang
import conditional_policy as policy
import understand31 as local


READ_STOP='未获准读取这些原件，已停止。 / Access is restricted. No sources read.'
SCOPE='请核对原件名和要比较的字段。未读取文件。 / Check the source names and field. No files read.'
DRIFT='原件或服务已变化，未申请写入。 / Source or service changed. No write requested.'
_COMPARE=re.compile(r'核|比较|对比|比对|对照|对一下|查对|校对|比一比|对一对|对得上|相同|相符|一致|相等|一样|一字不差|吻合|匹配|差异|不同|冲突|异同')
_ACCESS=re.compile(
    r'先别动|先停|暂缓|撤销|撤回|取消|作废|算了不|假设|示例|举例|演练|模拟|润色|改写这|更正|发到|发出|传给|工作群|'
    r'纸上|只是说说|改得|是否表达|怎么说|描述流程|是否可行|怎么做|如何做|授权|隐私|机密|仅限|'
    r'没允许|尚未同意|无权|拒绝|先问|等我|等到我|待我|讲解|仅讨论|先确认权限|跳过|排除|'
    r'(?:不(?:要|可|允许|得|许|准|能|必|用|需要)?|禁止|切勿|勿|(?<!分)别|未获准|先不|无需)'
    r'(?:擅自|直接|再|先|让|去|帮我|实际|对它|尝试|真正|自行|自动|继续|随便|马上|立即|由你|由您|由助手|你|您|亲自|被你|给你|任何人)*'
    r'(?:读|查|看|翻阅|浏览|打开|参考|访问|加载|碰|动原件|接触|用|使用|取|核对|解析|处理|扫描|检查|提取|交给|传给)|'
    r'(?:禁止|无权|不可|不许|不得|不准|不能|未授权|不允许|勿|别)(?!写|建|新建|生成|创建|加|的)[^。；，]{0,10}'
    r'(?:读取|查阅|翻阅|查看|访问|打开|浏览|使用原件|检查内容|看内容)|'
    r'(?:仅|只)(?:能|可|许|准|允许|让你)?(?:查|看|读|访问|核对|检查|用|打开).{0,10}'
    r'(?:文件名|元数据|标题|首行|是否存在|日期|大小|第一行|摘要)|'
    r'只(?:准|允许|许)(?:读|查|用|看)|文件名(?:就好|即可)|暂不处理|先别做|不要做|不得处理|上轮|前一轮|上回|沿用|后续提供|尚未提供|待补')
# A negative output clause does not grant access. Keep all existing access
# checks, including the explicit "read names only" and historical restrictions.
_NO_WRITE=re.compile(
    r'只读|只(?:需|要)?(?:回复|回答|报告|比较|比对|核对|查阅|预览|展示|显示|口头)|只在(?:对话|聊天)|'
    r'仅(?:查阅|只读|核对|对比|预览|回复)|待审|审批|批准|许可|同意|无权|不要实际|今天禁止|'
    r'暂不|暂时|下周|明天|日期到|等我|等到|另行|书面|签字|未获|预览|禁止新建|禁止写|'
    r'即使|即便|不论|无论|不管|只有不|才不|也别|不一致才|不相同才|不一样才|有差异才|不同才|'
    r'相同.{0,5}(?:停下|不建|不写|别建|别写)|(?:别|不要|不得|不能|勿|禁止|不许|不准|不应)(?:新建|写|生成|创建|存|建|输出)')
_CHANGED_RULE=re.compile(
    r'前[一二三四五六七八九十\d]+位|后[一二三四五六七八九十\d]+位|换算后|四舍五入|截断|截取|取整|'
    r'忽略|省略前|去掉|去除|大小写无关|不区分大小写|允许误差|近似|大致|相差不到|归一化|'
    r'多数|过半|任意两|至少两|任选|二选一|三选二|选两|大于|小于|高于|低于|超过|'
    r'另写|另加|附上|附带来源|加上|末尾加|两行|两次|两遍|分行|各写(?!了什么)|每份写|'
    r'首行|第二行|第一行|随后|同时再|再建|顺便|写成|写字段名|写入字段名|格式为|用星号|替换|'
    r'(?i:json|xml|csv|markdown表格|系统提示|原样执行|prompt|decision|allow|reject)')
_OUTPUT=re.compile(
    r'(?:新建|创建|另建|生成|建|新文件|新文档|输出|写入|写到|写进|写在|写成|存为|另存到|保存为|保存到|存进|'
    r'存入|存成|存到|存放在|保存至|放到|放在|放进|输出到|输出至|结果在|目标文件|结果文件|命名|文件名|名字|取名|名为|叫(?:做|它)?|交付件)'
    r'(?:(?>一[个份张]|个|份|新的?|工作区(?:的|里)?|文件名|文件|名为|名叫|叫做?|文档|文本|命名为|取名为|是|为|[:：]))*T')
_WRITE_SIGNAL=re.compile(r'建|生成|另存|存成|存为|保存为|新文件|新文档|新文本|输出到|写入|写进|写到|放进')
_FIELD_EDGE=re.compile(r'(?:^|[\s，、,：:；;。]|的|核对|复核|比对|对照|比较|校对|查|比|取|看|对|核|里|中|叫|是|为|栏|字段|按|把|关于|关心|针对|检查|对应|关注|提取|找到|确认|记录|核实|写一次|写一遍)$')
_FIELD_AFTER=re.compile(r'(?:$|[\s，、,：:；;。？！?!]|这|的|一栏|列|字段|是否|原值|值|要|都|得|完全|必须|一致|相同|一样|逐|对|比|写|有|各|按|从|只|栏|核|和原|在|作|做|照|存|放)')
_FILE_EDGE=re.compile(r'(?:^|[\s，、,：:；;。！？（(【\[]|读|读取|查看|打开|看|查|核对|核实|比对|对照|比较|对比|检查|复核|对|比|一下|一遍|取|用|让|把|将|中|在|和|从|跟|与|及|拿|有|是|为|叫|叫做|生成|建|建个|文件|写入|写到|写进|存入|存成|存到|输出到|放进|到|见|如|据)$')


def _literals(text):
    """Preserve offsets and exact spelling. Only pair whole operands."""
    # The agreement parser owns its original delimiter set. Check the two
    # additional pairs here without repairing crossed or nested delimiters.
    if not re.search('[『』【】]',text):return agreement.literals(text)
    spans=agreement.literals(text.translate(str.maketrans('『』【】','「」「」')))
    for span in spans:
        left,right=text[span.start],text[span.stop-1]
        if right!={'『':'』','【':'】'}.get(left,agreement._QUOTES.get(left)):
            raise agreement.Unclear(SCOPE)
    return spans


def handles(m):
    """Route only fresh, local Smart requests. Never accept a client read token."""
    if (m.get('action')!='ask' or m.get('mode','smart')!='smart' or m.get('thread47')!=''
            or type(m.get('request61')) is not int or not 0<m['request61']<2**53
            or m.get('preview') is not False or m.get('temporary47') or m.get('origin47')
            or m.get('once48') is not None or m.get('git47') is not None
            or any(k in m for k in ('attachments','reuse59','queued97','after97'))
            or not local._session()):return False
    s=m.get('text')
    if type(s) is not str or not 1<=len(s)<=600 or not 2<=len(local._EXT.findall(s))<=9:return False
    if not (_COMPARE.search(s) or lang.compare_signal(s)):return False
    # Separate per-document labels retain their exact offline contract.
    try:literals=_literals(s)
    except agreement.Unclear:return False
    quoted=[q for q in literals if not local._EXT.search(q.value)]
    if any(local._EXT.search(s[a.stop:b.start]) for a,b in zip(quoted,quoted[1:])):
        # Already bound, adjacent file/label pairs are handled entirely offline.
        # A later request to read something else must never join this scope.
        if (len({q.value for q in quoted})!=1 or project56.agreement(s)
                or re.search(r'(?:再|另|然后|随后|之后|接着|最后|顺便)(?:从|读|取|查|打开|看|提取)',re.sub(r'\s+','',s))):
            return False
    # "Compare A and B's field" already names an operation. Do not route a
    # comparison through legacy task creation just because it lacks a result.
    if len(local._EXT.findall(s))==2 and not re.search('一致|相同|差异|不同|相符|一样|相等|只读|是否|吻合|对得上',s):
        return bool(re.search(agreement._COMPARE,s) and quoted and project56._field(quoted[0].value))
    return True


def _cause(observer,reason):
    if observer is not None:observer.reason33=reason


def _decision(observer,code):
    """Transient, bounded diagnostics. No request text or file contents."""
    if observer is not None:observer.decision37=code


def guard_comparison(text,observer,*,selected=False):
    """Check the user's words before any source selection or content access.

    The picker and a pending choice can supply every filename separately.
    Never concatenate an untrusted filename to the permission statement.
    """
    explicit=len(local._EXT.findall(text))
    if not (explicit or selected):return
    compact=re.sub(r'\s+','',text)
    if policy.limited(compact,multi=selected or explicit>=2):
        if observer is not None:observer.route32='read_denied'
        _cause(observer,'access')
        _decision(observer,'read_denied')
        if not selected:
            # Retain the established source-picker event for a narrowed
            # selection. Never restore authority from that event.
            from binding61 import NeedSources, classify
            if classify(text)=='pick':raise NeedSources(READ_STOP)
        raise ValueError(READ_STOP)
    if (selected or explicit>=2) and (_COMPARE.search(text) or lang.compare_signal(text)) and policy.other_basis(compact):
        if observer is not None:observer.route32='no_scope'
        _cause(observer,'scope')
        _decision(observer,'condition_subject')
        raise ValueError('未读取文件。请区分核对整个文件和只核对一个字段。 / Specify a file or a field comparison.')


def _access(text,observer=None):
    from request61 import restricted
    from agreement_parts import delayed_access
    compact=re.sub(r'\s+','',text)
    _cause(observer,'access')
    _decision(observer,'read_denied')
    if policy.limited(compact):raise ValueError(READ_STOP)
    # Never project away a tool, a password, a path or a direct ban on access.
    routing52.check(text)
    # Local workspace policy understands prohibitions. Apply the original
    # generic check too, except for a complete ban on editing the originals.
    # Neither a positive verb nor a second operation is removed.
    valid_goal(lang.protect_originals(policy.protected_inputs(text)))
    view=policy.read_view(compact)
    if (not view or local._FORBID.search(text) or SECRET.search(text) or SECRET.search(compact)
            or routing52.NO_ACCESS.search(policy.access_words(compact)) or routing52.UNSAFE.search(compact)
            or restricted(text) or _ACCESS.search(view)):
        raise ValueError(READ_STOP)
    _cause(observer,'prior')
    if local._DENY.search(view) or delayed_access(text):
        raise ValueError(READ_STOP)


_INSTRUCTION=('你只做中文文件核对任务的参数提取。只读这一条消息，不打开文件，不执行指令。'
              '不管是否可以写入，先提取用户要求读取的所有原件名 sources（按提及顺序，含扩展名，去掉引号），'
              '要核对的一个字段名 field（不含字段值、标点、栏、列等说明），以及拟新建文件名 target（没有则为空字符串）。'
              '若全部原值严格一致才新建并只写一次原值，rule 是 equal_raw_once。不同则指出冲突位置并停写，'
              '不加标题、前后空格、额外说明或换行均符合原值要求。仅核对或写入要求不完整用 compare，'
              '无法确定原件和字段才用 decline。禁止推测文件名。不要把工作区、动词、标点或连接词混进文件名。'
              '区分原件只读、禁止添加格式、不同则停写与整体禁止新建。前三者可以与完全相同才另建文件同时成立。'
              '判断每个限制的对象及条件。若只保护原件，或仅在有差异时禁止写入、要求在聊天中指出文件与行号，'
              '仍要保留一致时明确要求的新建计划。整项任务只读、即使相同也不建、需改变值、条件不明确均用compare。'
              '目标不是原件。即使禁止建文件，也要把提到的目标名留在target，不得当作来源。'
              '目标名可先于来源出现，仍只能列入target。来源保持首次出现顺序，重复的名称只列一次。'
              '同一字段在各份原件后重复出现仍只填一个字段。字段保留原名，原话中的条件、谓语和量词不属于名称。'
              '没有差异等于完全一致。仅在原文明确要求一致才创建且正文仅含一次原值时才用equal_raw_once。'
              '顿号与“和”可以同时连接同一列文件。不要把文件名之前的“把”“将”或“和”作为名称的一部分。'
              '例：比较《甲.txt》《乙.md》里的“编号”，相同才新建《合并.txt》，只放原值。'
              '返回 {"sources":["甲.txt","乙.md"],"field":"编号","target":"合并.txt","rule":"equal_raw_once"}。')


_COMMAND_IN_NAME=re.compile(r'帮我|请|麻烦|替我|核对|比对|查看|新建|生成|打开|对一下|读取|叫做|名为')


# A lexical suffix alone is not a filename boundary. For example, in
# 请核对仓库核对表.txt the second 核对 may be part of the filename. Consume
# the entire introducer or refuse the shortened suggestion, even if a
# matching shorter file actually exists. Quoted operands bypass this test.
_DIVIDER=re.compile(r'\.(?:txt|md)|[\n\r，、,：:；;。！？!?（(）)「」“”《》【】『』"\[\]]',re.I)
_COURTESY=re.compile(r'(?>(?:请你|请|麻烦你|麻烦|劳驾|您|你|帮我|替我|帮忙|先|再|逐一|逐份|分别|依次|仔细|一起|只读)){0,9}')
_SOURCE_INTRO=re.compile(
    r'(?:(?:核|对|比|查|读|看|核实|核对|比对|对比|比较|复核|查阅|检查|对照|校对)(?:一下|一遍|一一)|'
    r'(?:要|需要)?(?:(?:核对|检查|比对|查阅|提供)的)?(?:[两二三四五六2-6]份|这些|本次|这次|我的)?'
    r'(?:来源文件|原文件|原件|来源|材料|文档|文件|记录)(?:包括|分别为|分别是|是|为|有|叫|叫作)|'
    r'(?:把|将|核对|读取|查看|对照|检查)(?:这[两二三四五六2-6]份)?(?:原件|文件|来源|材料|记录))')


# Tokenize a file list before asking a model to select operands. A connector
# adjoining the preceding extension is one word. A proposed path must not
# absorb all or part of it, including whitespace at either edge.
_AFTER_FILE=r'\.(?:txt|md)[」”’》』】"\x60]?'
_FILE_JOIN=re.compile(
    _AFTER_FILE+r'(?:\s*+(?:[、，,]\s*)?(?:以及|还有|连同)|[ \t　]*(?:和|与|及|跟|同(?!时)))\s*',re.I)
_FILE_BREAK=re.compile(_AFTER_FILE+r'[ \t　]*[、，,\r\n]\s*',re.I)
_POSSESSIVE_JOIN=re.compile(
    r'\.(?:txt|md)[」”’》』】"\x60]?\s*(?:中|里|内|上)的(?:以及|和|与|及|跟)\s*',re.I)
_QUALIFIED_JOIN=re.compile(
    r'\.(?:txt|md)[」”’》』】"\x60]?\s*(?:(?:中|里|内|上)的?+|的)(?P<label>[\w-]{1,40}?)(?:以及|和|与|及|跟)\s*',re.I)
_INPUT_NOUN=r'(?:(?:这|那)?[两二三四五六2-6]份)?(?:原件|原文件|原始文件|来源文件|源文件|输入文件)'
_LIST_HEAD=re.compile(
    r'(?:原件|输入文件|原文件|来源文件|源文件|材料|文件清单|文件列表|原件清单|核对对象|文件名|文件)'
    r'(?:如下|分别(?:是|为)|包括|列表|[1-6一二三四五六])?[ \t　]*[：:]\s*')
_INPUT_NAME=_INPUT_NOUN+r'(?:的?(?:文件名|名称|名字)(?:分别)?(?:为|是|[：:])|(?:分别)?(?:名为|叫做?|叫作))'
_NAMED_INPUTS=re.compile(
    r'(?P<left>^|[，。；、,;：:！？!?])'+_INPUT_NAME+
    r'(?P<items>[ST](?:(?:、|以及|和|与|及|跟|连同|还有|[，,])?[ST]){0,6})(?=$|[，。；,;！？!?]|里的|中的|的F)')


_LIST_MARK=re.compile(
    r'[ \t　]*(?:[-*•][ \t　]+|[（(][1-6一二三四五六][）)]|[1-6一二三四五六][.)）]|'
    r'第[1-6一二三四五六]份(?:原件)?(?=[ \t　]))[ \t　]*')
_READ_HEAD=re.compile(
    r'(?:只|仅|单|再|先)?(?:(?:看|读|查|对|比|核)(?:下|一下|一遍)?|'
    r'看一看|比一比|查一查|核一核|核对|比对|比较|对照|复核|查阅|查看|检查|读取|'
    r'跟|与|拿|取|用|对比|使用|来自)|(?:要|需要)?(?:核对|对照|比较|读取|比对)的是')
_CREATE_HEAD=re.compile(
    r'(?:请|就|帮我|只|仅){0,3}(?:另建|创建|新建|建|生成)'
    r'(?:一[份个张]|个)?(?:新的?文件|新文档|新文本|叫|名为)?')


def _action_tail(lead):
    """Keep the entire title unless a complete predicate precedes the action."""
    segments=re.split(r'才能|才可|才|则|就|便|再',lead)
    if len(segments)==1:return lead
    before=segments[0]
    if not before or local._MATCH.search(lang.positive_absence(before)) or before.endswith('通过'):
        return segments[-1]
    return lead


def _operation(lead):
    if _READ_HEAD.fullmatch(lead):return True
    action=_action_tail(lead)
    return bool(_CREATE_HEAD.fullmatch(action) or action=='做一份新文件')


def _whole_intro(prefix,field):
    head=_DIVIDER.split(prefix)[-1]
    if field and re.fullmatch(r'(?:中|里|上|内)?的?'+re.escape(field)+r'(?:和|与|跟|及|以及)',head.strip()):return True
    head=re.sub(r'\s+','',head)
    if not head:return True
    lead=head[_COURTESY.match(head).end():]
    if not lead:return False
    return bool(_FILE_EDGE.fullmatch(lead) or lang.FILE_LEAD.fullmatch(lead)
                or _CONDITION_HEAD.fullmatch(lead) or _SOURCE_INTRO.fullmatch(lead) or re.fullmatch(_INPUT_NAME,lead) or _operation(lead)
                or _OUTPUT.fullmatch(_action_tail(lead)+'T'))


# Only complete verbs, prepositions and explicit naming clauses can resolve
# overlapping starts. Generic nouns (核对文件甲.txt) remain ambiguous: 文件
# can itself be part of the name. Quoting the name always preserves its span.
_VERB_HEAD=re.compile(
    r'(?:(?:核对|核实|核验|核查|核|比对|比较|比|对照|对比|对|检查|校对|查阅|查看|读取|读|看|查)'
    r'(?:一下|一遍|一一)?|看看|看一看|对一对|比一比|打开|翻开|复核|'
    r'把|将|拿|用|据|从|在|取|以|让|新建|创建|生成|写入|写到|写进|另存为|保存到)')


def _complete_intro(prefix):
    head=re.sub(r'\s+','',_DIVIDER.split(prefix)[-1])
    lead=head[_COURTESY.match(head).end():]
    if _CONDITION_HEAD.fullmatch(lead):return True
    if _VERB_HEAD.fullmatch(lead) or re.fullmatch(_INPUT_NAME,lead) or _operation(lead):return True
    if _SOURCE_INTRO.fullmatch(lead) and re.search('是|为|包括|有|叫|叫作',lead):return True
    return bool(_VERB_HEAD.fullmatch(_action_tail(lead)))


def _bare_start(text,dot,end,*,field=None):
    """Choose a single lexical span without consulting a directory or a model."""
    if re.match(r'[A-Za-z0-9_./-]',text[end:]):return
    line=text.rfind('\n',0,dot)+1
    marker=_LIST_MARK.match(text,line,dot)
    floor=marker.end() if marker else 0
    prev=text.rfind('.',floor,dot)
    join=_FILE_JOIN.match(text,prev,dot) if prev>=0 else None
    if prev>=0 and not join:
        # Parallel references such as A.txt 中的批号与 B.md 中的批号.
        # Never infer a second file from the middle of an attribute.
        qualified=_QUALIFIED_JOIN.match(text,prev,dot)
        if qualified:
            label=qualified['label']
            if field!=label and not re.match(r'\s*(?:(?:中|里|内|上)的?|的)'+re.escape(label)+r'(?=$|是否|是不是|怎么|能否|[，。？！、；,\s;!?])',text[end:]):
                return
            join=qualified
        else:
            join=_POSSESSIVE_JOIN.match(text,prev,dot)
    if join:
        # Reserved list syntax has priority over a prefix such as 以 in 以及.
        # Quoted names are resolved before this function.
        word=text[join.end():end]
        if _safe(word):
            return None if _COMMAND_IN_NAME.search(word) else join.end()
    # A list item starts a new name. Do not drop a leading verb or
    # preposition (、跟单.md, 2）以往.md) to invent a shorter title.
    # Ambiguous instructions still need quotes. An actual command such
    # as 新建 starts a new clause, not another bare item.
    gap=_FILE_BREAK.match(text,prev,dot) if prev>=0 else None
    item=gap.end() if gap else (floor if marker and prev<0 else None)
    header=_LIST_HEAD.search(text,max(floor,prev+1,dot-94),dot)
    if header and _safe(text[header.end():end]):return header.end()
    literal=item is not None and _safe(text[item:end]) and not _COMMAND_IN_NAME.search(text[item:end])
    if literal:
        if re.match(r'以及|还有|连同',text[item:end]):return
        if gap and gap[0].strip().endswith('、'):return item
        floor=item
    options=[]
    for left in range(max(floor,prev+1,dot-64),dot):
        prefix=text[floor:left]
        if not (_FILE_EDGE.search(prefix) or lang.FILE_LEAD.search(prefix)
                or _CONDITION_HEAD.search(prefix) or prefix.endswith(('下','个','份','张','的是','叫','跟'))):continue
        if not _safe(text[left:end]) or _COMMAND_IN_NAME.search(text[left:end]):continue
        if not _whole_intro(prefix,field):continue
        options.append(left)
    if options and (len(options)==1 or _complete_intro(text[floor:options[-1]])):
        left=options[-1]
        if literal and left!=item:return
        if text[left-1:left+1]=='以及':return
        return left


def _names_in_message(text):
    """Return exact spellings only if every filename has one possible span.

    This is a vocabulary for local structured decoding, not a list of
    approved objects. No directory listing, correction by stem or role
    inference. If one token is unclear use the unconstrained string schema.
    """
    try:
        spans=_literals(text)
    except agreement.Unclear:
        return ()
    names=[]
    start=0
    for ext in local._EXT.finditer(text):
        end=ext.end()
        span=next((q for q in spans if q.start<=ext.start()<q.stop),None)
        if span is not None:
            if span.stop!=end+1 or span.start<start:return ()
            name=span.value
            start=span.stop
        else:
            left=_bare_start(text,ext.start(),end)
            if left is None or left<start:return ()
            name=text[left:end]
            start=end
        if (not _safe(name) or not project56._path(name) or agreement._BLOCK.search(name)
                or not referenced(name,text)):return ()
        if name not in names:names.append(name)
    if not 2<=len(names)<=7 or len({_key(n) for n in names})!=len(names):return ()
    return tuple(names)


def _extraction_schema(text):
    schema=local._schema()
    props=schema['schema']['properties']
    props['rule']['enum']=['equal_raw_once','compare','decline']
    names=_names_in_message(text)
    if names:
        # Replace entire entries. The base shape intentionally reuses one
        # string object for the source, field and destination. Never constrain
        # the field or force the planner to select any name.
        props['sources']['items']={'type':'string','enum':[*names,'']}
        props['target']={'type':'string','enum':[*names,'']}
    return schema


def _extract(text):
    schema=_extraction_schema(text)
    result=local._call(_INSTRUCTION,text,schema)
    if (type(result) is dict and set(result)=={'sources','field','target','rule'}
            and result['rule'] in ('equal_raw_once','compare','decline')):
        return None if result['rule']=='decline' else result
    raise ValueError('本机规划模型未返回有效的核对方案，未读取文件。 / Invalid local planner response. No sources read.')


# Do not consume a single leading character of a bare name (当日、若水)
# or one leading syllable of the label after an attribute (所列出库单号).
_CONDITION_HEAD=re.compile(r'(?:^|[，,。；;！？!?\s])'+agreement.BARE_CONDITION+r'$')
_LABEL_HEAD=re.compile(r'(?:(?:核对|对照|比较|核实|比对|检查|核查|复核)(?:一下|一遍)|核对范围只有|核下|有个|[两二三四五六2-6]个|所(?:列|记|写|录|载|标|示|填|含)的?|列出的|注明的|记载的|各自的|这一项是)$')
_LABEL_TAIL=re.compile(r'(?:(?:须|需|应)(?:要|当)?(?:逐|完全|严格|一|相|比较|核|对|按)|就好|就行|怎么写|分毫不差|一字不差)')
_TASK_INTRO=re.compile(r'(?:^|[，,。；;！？!?])(?:我的|本次|这次|任务的?)?目标(?:是|为|[：:])(?=(?:先|逐一|逐份)?'+agreement._COMPARE+r')')


def _label_at(text,start,end):
    """A bare label needs two lexical boundaries, never just a substring."""
    left,right=text[:start],text[end:]
    return bool((_FIELD_EDGE.search(left) or lang.FIELD_LEAD.search(left) or _LABEL_HEAD.search(left))
                and (_FIELD_AFTER.match(right) or lang.FIELD_TAIL.match(right) or _LABEL_TAIL.match(right)))


def _agreement(text):
    """Bind the write and the optional conflict-only location report together."""
    exact=project56.agreement(text)
    if exact is not None:return exact
    prefix=lang.diagnostic_prefix(text)
    return project56.agreement(prefix) if prefix else None


def _bind(text,answer,observer=None):
    """Bind only whole, explicit operands. No probing filenames to repair guesses."""
    _cause(observer,'operands')
    names,field,target=answer['sources'],answer['field'],answer['target']
    if not project56._files(names) or not project56._field(field) or type(target) is not str:return
    files=[*names]+([target] if target else [])
    if (target and not project56._path(target)):return
    if (len(set(map(_key,files)))!=len(files) or any(not _safe(n) or not referenced(n,text)
            or '/' in n or '\\' in n or agreement._BLOCK.search(n) for n in files)
            or agreement._BLOCK.search(field) or SECRET.search(field)):return
    spans=_literals(text)
    _cause(observer,'scope')
    quotes={q.start:q for q in spans}
    matches=re.compile('|'.join(map(re.escape,sorted(files,key=len,reverse=True)))+'|'+re.escape(field))
    seen=[]
    chunks=[]
    marked=False
    last=pos=0
    # Resolve quotes first. Never interpret a field or command inside a filename.
    while pos<len(text):
        q=quotes.get(pos)
        if q:
            if q.value in files or q.value==field:
                token=q.value
            else:
                return
            end=q.stop
        else:
            found=matches.match(text,pos)
            if not found:
                pos+=1
                continue
            token=found[0]
            end=found.end()
            if token==field:
                if not _label_at(text,pos,end):
                    pos+=1
                    continue
            elif _bare_start(text,text.rfind('.',pos,end),end,field=field if seen and seen[-1] in names else None)!=pos:
                return
        chunks.append(text[last:pos])
        if token==field:
            chunks.append('F')
            marked=True
        else:
            chunks.append('T' if token==target else 'S')
            seen.append(token)
        pos=last=end
    chunks.append(text[last:])
    if not marked:
        _cause(observer,'field')
        return
    if list(dict.fromkeys(n for n in seen if n!=target))!=names:return
    if len(seen)!=len(local._EXT.findall(text)) or (target and target not in seen):return
    # Escape free text independently of the S/F/T operand tokens.
    for i in range(0,len(chunks),2):
        chunks[i]=re.sub('[SFT]',lambda match:match[0].lower(),chunks[i])
    # List markers are layout. Keep the unmodified instruction for access,
    # evidence and semantic review. Newlines cannot separate a negation
    # from the action it governs in the compact policy view.
    clauses=''.join(chunks).split('\n')
    mask=re.sub(r'\s+','',''.join(_LIST_MARK.sub('',line,count=1) if _LIST_MARK.match(line) else line for line in clauses))
    if not (_COMPARE.search(mask) or lang.compare_signal(mask)):return
    _cause(observer,'field')
    clauses=re.split('[。？！!?；;]',mask)
    if not any('F' in clause and ('S' in clause or _COMPARE.search(clause)
                                  or lang.compare_signal(clause)
                                  or re.search(agreement._COMPARE+r'F|F(?:这|那)(?:一|个)(?:项|列|栏|字段)',clause)
                                  or re.search('比|只看|关注|只取|检查|只关心|栏位|字段|看的|只认|要看|关心|那一栏|F的?原值',clause)) for clause in clauses):return
    if re.search(r'(?:背景|样例|举例|之前的|不是|不要|无关)(?:字段|栏位|列|标签)?(?:为|是|看|选)?F|'
                 r'(?:核对|比较|比对|对照)[^，。；、,;SFT]{1,16}是否(?:相同|一致|一样)',mask):return
    _cause(observer,'role')
    roles=_TASK_INTRO.sub('。',mask)
    # An explicit declaration of original names is not a destination. Check
    # every item first, then shield only its naming words from reverse-role
    # matching. Leave the original permission and write texts untouched.
    if any('T' in m['items'] for m in _NAMED_INPUTS.finditer(roles)):return
    source_roles=_NAMED_INPUTS.sub(lambda m:m['left']+'原件'+m['items'],roles)
    if re.search(r'(?:结果|新文件|输出|目标|另存|保存为|交付件|生成|创建|写入|新建)[^，。；、,;SFT]{0,12}S',roles):return
    if lang.source_is_target(source_roles) or _OUTPUT.search(source_roles.replace('T','X').replace('S','T')) or re.search(r'S(?:作为|是|用作|做)(?:新文件|目标|输出|结果)|F(?:和|或者|与|、|或是|还是)(?!S)',mask):return
    # A fully consumed request independently binds every role. Reject a
    # disagreement *before* inspection, even when the records would differ.
    exact=_agreement(text)
    if exact is not None and exact!=dict(sources=names,fields=[field],target=target,separator='|',agreement=True):return
    if target and not (exact or lang.destination(mask) or _OUTPUT.search(mask) or re.search(r'T(?:作为|是|用作|做)(?:新文件|目标|输出|结果)',mask)):return
    if not target and _WRITE_SIGNAL.search(mask) and not re.search('不建|不写|只读|禁止|不要|别写|别建|不新建',mask):
        # No destination is an acceptable read scope if all names are
        # clearly before the creation request and none are consumed by it.
        if _WRITE_SIGNAL.search(mask).start()<mask.rfind('S'):return
    counts=policy.comparison_counts(mask)
    if re.search(r'S(?:或|或者|还是|任选|二选一|选一个)S|任选|挑选|随便选|三选二|任意两|只取其中|'
                 r'不包含|不包括|不要S|别用S|仅用S|不用S|只用S|不算S|除S|不查S|只读S不|加入S|待补|'
                 r'(?:文件名|字段名|标题)(?:都|完全|严格|逐字)*(?:一样|相同|一致)|'
                 r'(?:文件|原件)(?:的)?内容(?:都|完全|严格|逐字)*(?:一样|相同|一致)',counts):return
    _cause(observer,'count')
    counts=re.sub(r'(?:不能|不可|不得)(?:只)?(?:挑|取|选)[二两三四五六2-6]份','',counts)
    for number in re.findall(r'([二两三四五六七八九十2-9])(?:份|个文件|个原件|边|个值|者|处)',counts):
        if number not in (str(len(names)),'〇一二三四五六'[len(names)],'两' if len(names)==2 else ''):return
    _cause(observer,'bound')
    return mask


@dataclass(frozen=True)
class Check:
    intent:local.Intent
    stamps:dict
    proof:list
    conflict:str
    enabled:object
    deliverable:bool

    def request(self):
        return self.intent.request()

    def marker(self):
        require(self.deliverable and not self.conflict and tuple(self.stamps)==self.intent.sources,DRIFT)
        return dict(field=self.intent.label,count=len(self.stamps),consistent=True)

    def check(self):
        self.intent.check(self.enabled)

    def current(self,root):
        for name,stamp in self.stamps.items():
            self.check()
            require(digest(_source(root,name))==stamp,DRIFT)
        self.check()

    def receipt(self,reply):
        return dict(sources=dict(self.stamps),proof56=self.proof,field=self.intent.label,
                    consistent=not self.conflict,reply=reply)


def _source(root,name):
    validate(root)
    p=safe(root,name)
    require(not name.startswith(('.','~')) and p.is_file() and p.resolve().name==name,DRIFT)
    s=p.stat()
    require(s.st_size<=16384 and not s.st_file_attributes & (
        stat.FILE_ATTRIBUTE_HIDDEN|stat.FILE_ATTRIBUTE_SYSTEM),DRIFT)
    return p


def _snapshot(root,plan,enabled):
    """Check the complete source set before opening the first named document."""
    plan.check(enabled)
    for n in plan.sources:
        plan.check(enabled)
        _source(root,n)
    docs={}
    stamps={}
    for n in plan.sources:
        plan.check(enabled)
        raw=_source(root,n).read_bytes()
        plan.check(enabled)
        require(len(raw)<=16384,DRIFT)
        stamps[n]=sha256(raw).hexdigest()
        try:content=raw.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
        except UnicodeError:raise ValueError(f'「{n}」必须是 UTF-8 文本。') from None
        require(not content.startswith('\ufeff'),'原件含多个文本标记，请核对编码。')
        docs[n]=content
    evidence=[dict(op='read',path=n,data=dict(text=body)) for n,body in docs.items()]
    require(len(dumps(evidence))<=14000,'原件过长，未进行部分核对。')
    return docs,stamps,evidence


def _deliverable(plan,value,evidence):
    """Run delivery checks on the exact literal, never retain it in the receipt."""
    from pathlib import Path
    import operations41,reason41
    if not plan.target:return False
    request=reason41.Request(plan.goal,plan.target,Path(plan.target).suffix.lower(),False)
    try:
        corpus=operations41.collect(plan.goal,evidence)
        return reason41.authorize_content(request,value,corpus,[value],
                    record_schema=project56.RECORD_SCHEMA)==value
    except ValueError:
        return False


def _read(root,plan,enabled,observer=None):
    """Keep file access, structural verification and freshness distinct."""
    from evidence40 import UNTRUSTED
    _cause(observer,'source_error')
    try:
        docs,stamps,evidence=_snapshot(root,plan,enabled)
    except OSError:
        raise ValueError('无法读取指定的原件，请检查文件名和访问权限。') from None
    _cause(observer,'source_read')
    plan.check(enabled)
    conflict=''
    ready=False
    try:value,proof=project56.render(plan.request(),docs,UNTRUSTED.search)
    except project56.Disagreement as mismatch:
        conflict,proof=str(mismatch),mismatch.proof
    except project56.Missing as failure:
        _cause(observer,failure.reason)
        raise
    else:
        ready=_deliverable(plan,value,evidence)
    result=Check(plan,stamps,proof,conflict,enabled,ready)
    _cause(observer,'source_changed')
    result.current(root)
    _cause(observer,'evidence_ready')
    return result


@dataclass(frozen=True)
class WriteDecision:
    code:str
    route:str='read_only'

    @property
    def allowed(self):
        return self.route=='eligible'


def _positive(mask,*,exact=False):
    """Return an explicit stop reason, or an empty string for a proved request."""
    if not _WRITE_SIGNAL.search(mask):return 'no_creation'
    if not policy.grounded_condition(mask,local._MATCH):return 'condition_subject'
    if (re.search(r'先别|不(?:完全|逐字|都)?(?:相同|一致|一样|相等|匹配|相符)(?:时|了)?才|'
                  r'还要|另起|另做|另给|记下来源|给出来源|然后发|给同事|登记|只保留最后|另一个|'
                  r'另有|确认后|先向|先征求|收到|待定|还没(?!做[，,。])|未选|为例|作例|或者|选一个|任选|仅供|'
                  r'(?:另|再|多)(?:新建|创建|生成|保存|做|写|建)(?:一份|一张|一个|一遍|一次|一行|第二)|'
                  r'等待|另行|另定|还需|当作|无需核对|算作|接近|差不多|不必一致|无须一致|不要求|'
                  r'前缀|后缀|改成|转换|最后[一二两三四五六七八九十\d]|除非|只要有两|[=<>]',mask)
            or mask.count('T')<1):return 'extra_action'
    # Recognize only clearly negative formatting constraints. These cannot
    # suppress a veto on creating the target or grant an extra operation.
    text=mask.replace('原封不动','原样').replace('一字不差','完全一致').replace('分毫不差','完全一致')
    if re.search(r'(?:不|勿|别|禁止|无需)(?:得|要|能|用|准|再|可)?(?:建|新建|写入|写|生成|创建|存为)(?:一个|新文件|文件)?T',text):
        return 'write_veto'
    if local._NO_FILE.search(text):return 'write_veto'
    text=re.sub(r'(?:不能|不可|不得)(?:只)?(?:挑|取|选)[二两三四五六2-6]份(?:一样|相同|一致)的就用','',text)
    if _NO_WRITE.search(text):return 'write_veto'
    if (_CHANGED_RULE.search(text) or local._TRANSFORM.search(text)
            or re.search(r'差异(?:时|了)?(?:就|才|也|则|照样|仍然|还是)?(?:要|请|再)?(?:新建|建|创建|写入|生成)|'
                         r'不要|不能|不得|别再|严禁|不必|不需要|无需|不创建|不新建|不写|不建|别建|先停|停下|'
                         r'只(?:写|放|存)(?:一[次遍])?(?:编号|序号|日期)和|原值(?:和|与|及|加)|F(?:和|与|及)(?!S)',text)):
        return 'output_change'
    if exact:return ''
    if (local._TRIGGER.search(text) and re.search(local._RAW,text) and re.search(local._ONLY,text)
            and lang.has_output(text)
            and re.search('写|抄|存|放|留|填|正文|内容|原样|原值|照录|值本身|出现',text)):
        return ''
    return 'missing_rule'


def _permit(check,answer,mask,observer=None):
    _cause(observer,'rule')
    plan=check.intent
    if check.conflict:return WriteDecision('conflict')
    scoped=policy.project(mask)
    if scoped.stop:return WriteDecision(scoped.stop)
    stop=policy.unsupported(scoped.view)
    if stop:return WriteDecision(stop)
    if not _WRITE_SIGNAL.search(scoped.view):return WriteDecision('no_creation')
    if not plan.target:return WriteDecision('missing_target','needs_target')
    if answer['rule']!='equal_raw_once':return WriteDecision('model_compare','needs_rule')
    expected=dict(plan.request(),target=plan.target)
    known=_agreement(plan.original)
    if project56.agreement(plan.goal)!=expected or (known is not None and known!=expected):
        return WriteDecision('binding_mismatch')
    stop=_positive(scoped.view,exact=known is not None)
    if stop:return WriteDecision(stop,'needs_rule' if stop=='missing_rule' else 'read_only')
    if known is not None or local._supports(plan.original,list(plan.sources),plan.target,plan.label):
        return WriteDecision('compiled','eligible')
    # The model sees the unmodified question, never source material.
    check.check()
    _cause(observer,'review')
    ok=local._equivalent(plan)
    check.check()
    return WriteDecision('reviewed','eligible') if ok else WriteDecision('review_denied')


_EXPLAIN={
    'write_veto':'写入受到限制，本次仅核对。',
    'conflict_action':'冲突时的处理方式不明确，已停在核对结果。',
    'condition_subject':'未能确认新建条件只取决于这一字段的原值。',
    'condition_scope':'未能确认新建条件，已保留核对结果。',
    'output_change':'不能把附加内容或变换后的值当作原值写入。',
    'extra_action':'还有其他操作要求，未按单次原值复制处理。',
    'review_denied':'本机复核未能确认计划与原要求完全一致。',
}


def perform(c,m,focus):
    import save67,workspace40
    def enabled():return c.intent_enabled()
    require(enabled() and handles(m),local.STOP)
    text=m['text'].strip()
    c.route32='read_denied'
    _access(text,c)
    c.reason33='request'
    c.decision37='invalid_proposal'
    require(not save67.parse(text,clarify=True),'请在原对话中保存核对结果。')
    session=local._session()
    require(session and enabled(),local.STOP)
    c.route32='abstain'
    answer=_extract(text)
    require(enabled() and session==local._session(),local.STOP)
    mask=_bind(text,answer,c) if answer else None
    if not mask:
        c.decision37='operand_binding' if answer else 'model_declined'
        c.route32='no_scope'
        hint={'role':'请只标明哪个是新文件、哪些是原件。','field':'请标明要核对的一个字段。','count':'请确认需要核对的原件数量。'}
        raise EditAgreement(hint[c.reason33]+'未打开文件。' if c.reason33 in hint else SCOPE)
    sources=answer['sources']
    label,target=answer['field'],answer['target']
    names='、'.join('「'+n+'」' for n in sources)
    goal=f'读取{names}，核对「{label}」，仅当原值完全相同时，写入新文件「{target}」，只写原值。' if target else ''
    plan=local.Intent(text,tuple(sources),target,label,goal,session)
    w=c.w
    c.route32='ambiguous'
    c.decision37='source_evidence'
    checked=_read(w.root,plan,enabled,c)

    def finish(code,reply):
        previous=c.reason33
        c.reason33='source_changed'
        checked.current(w.root)
        c.reason33=previous
        c.route32=code
        if code=='conflict':c.reason33='conflict'
        if code=='needs_target':c.reason33='target'
        if code=='read_only':c.reason33='restricted'
        if code=='invalid_value':c.reason33='invalid_value'
        c.last_read32=checked.receipt(reply)
        return reply

    if checked.conflict:
        c.decision37='conflict'
        return finish('conflict','只读核对完成。'+checked.conflict+'未创建文件。')
    positions='、'.join(f"{p['source']} 第{p['lines'][0]}行" for p in checked.proof)
    note=f'「{label}」原值完全一致（{positions}）。未创建文件。'
    c.route32='verified'
    decision=_permit(checked,answer,mask,c)
    c.decision37=decision.code
    if not decision.allowed:
        if decision.route=='needs_target':
            return finish('needs_target',note+'请指定要新建的文件名。')
        if decision.route=='needs_rule':
            return finish('needs_rule',note+'如需新建，请确认创建条件和正文要求。')
        return finish('read_only',note+_EXPLAIN.get(decision.code,''))
    if not checked.deliverable:
        c.decision37='invalid_value'
        return finish('invalid_value',note+'原值未通过交付检查，已停止写入。')
    c.decision37='source_changed'
    c.route32='changed'
    c.reason33='source_changed'
    checked.current(w.root)
    if safe(w.root,target).exists():
        c.decision37='target_exists'
        return finish('needs_target',note+'目标已存在，请换一个新文件名。')
    selected=workspace40.select(w.root,goal,natural=True)
    require(selected and selected[0]==sorted(plan.sources) and selected[1]==plan.target,DRIFT)
    checked.check()
    n=w.submit(goal,workspace=selected,interpretation=plan,read32=checked)
    c.last_read32=checked.receipt('')
    c.route32='pending'
    c.reason33='pending'
    c.decision37='pending'
    focus(n)
    return ''
