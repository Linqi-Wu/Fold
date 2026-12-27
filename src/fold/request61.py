"""Pre-route a smart message without attachments, before discovering any files.

These are hints, never a grant of access. Only the controller can validate a
name, count the candidates for 'single', or enforce approval and read limits.
Always pass the original message, not this module's matching view, downstream.
"""
import re
import unicodedata


_EXT = r'\.(?:txt|md|html?|xlsx?|docx?|pdf|csv|pptx?|json)(?![a-z0-9_])'
_DOC = r'(?:文件|资料|材料|文档|清单|报告|报表|表格|表单|合同|账单|订单|记录|数据|原文|来源|附件)'
_EN_DOC = r'(?:file|document|attachment|report|spreadsheet|workbook|invoice|contract|source|dataset|worksheet)s?\b'
_NAMED = re.compile(_EXT)
_QUOTED_NAME = re.compile(r'[“「《"][^“「《"”」》]{1,64}' + _EXT + r'[”」》"]')
_OUTPUT = re.compile(
    r'(?:新建|创建|生成|另存为?|存为|写入|导出|输出到|保存为|整理成|交付物为|命名为|做成|'
    r'\bcreate|\bsave as|\bwrite to|\bexport to)\s*[^.，,。；;]{0,40}$')
_READ = re.compile(
    r'读取|查阅|打开|访问|查看|读一下|看一下|读一读|浏览|参考|依据|根据|对照|核对|核实|复核|查一下|'
    r'汇总|合并|从.+?提取|统计一下|(?:读|看|查|翻|用)[一下这那第某文我「“《"]|'
    r'\b(?:read|open|access|check|review|use|inspect|look at|look up|search|based on|refer to)\b')
_CONTEXT = re.compile(
    r'工作区|手头|现有(?:的)?(?:资料|数据|材料|文件)|本地(?:的)?(?:文件|资料|文档)|'
    + _DOC + r'(?:里|上写|写着|提到|记载|中(?:的|提|有|记|写))|'
    r'\b(?:workspace|on my computer|on disk)\b')
_ALL = re.compile(
    r'(?:整个|全部|所有)(?:的)?(?:本地|当前|这个)?工作区|'
    r'工作区(?:内|中|里|下|里面)?(?:的)?(?:全部|所有|每个|每份|每一份|每一个|每张|每一张)(?:的)?' + _DOC +
    r'|工作区(?:内|中|里|下)?的?' + _DOC + r'(?:都|全都|全部|逐一|每份)|'
    r'\b(?:the )?(?:entire|whole) workspace\b|'
    r'\b(?:all|every|each)(?: of)?(?: the| my)? workspace ' + _EN_DOC +
    r'|\b(?:everything|(?:all|each|every)(?: of)?(?: the)? ' + _EN_DOC +
    r') (?:in|from|within) (?:the |this |my |our )?workspace\b')

# A restriction on an input is not a filter on its rows or on a later write.
_ASK = re.compile(
    r'(?:读(?:取)?|查看|打开|访问|查阅|使用|处理)(?:[^。；]{0,18})?(?:之?前|之前先).{0,12}(?:问我|征得|确认|许可|同意|批准)|'
    r'(?:先问|先.{0,4}确认|征得|等我|等到我|经我|我同意|我确认|确认后|获准后).{0,24}(?:再读|才读|读取|打开|查阅|访问|读哪|看哪|用哪|选哪|哪些文件|哪些资料|来源)|'
    r'(?:是否|能否|可否|可以)(?:先)?读取|来源.{0,6}待定|'
    r'\bbefore (?:you )?(?:read|open|access|inspect|use)(?:ing)?\b|'
    r'\bwait for (?:me to (?:confirm|approve)|my (?:consent|approval|permission))\b|'
    r'\b(?:ask|confirm|approval|permission|consent)\b.{0,36}\b(?:which|read|open|access|reading|opening)\b|'
    r'\b(?:read|access|open)\b.{0,42}\b(?:approval|permission|consent|ask me first|i confirm)\b')
_EXCLUDE = re.compile(
    r'(?:排除|跳过|去掉|忽略|(?<!删)除了?|除去|不含|不要(?=第|前|后|最|[「“《"])|不包括|不包含|不计入|避开|略过|不考虑)'
    r'[^，,。；;]{0,14}(?:' + _EXT + r'|[第首末前后那这某最].{0,4}(?:份|个文件|张表)|文件|文档|附件|材料|资料|来源)|'
    r'(?:' + _EXT + r'|文件|文档|附件|材料|资料|来源|第.{1,3}份)[”」》"]?(?:以外|除外|先别读|禁止读|不要读|不读|别看|不看|不参与)|'
    r'(?:不要|别|不许|不得|无需|不用|禁止|不准|切勿|不必|勿|不能|暂不|不)(?:再|去|自动|直接|擅自|先|帮我){0,3}'
    r'(?:读(?:取)?|打开|访问|查看|查阅|参考|翻阅|看|使用|用|处理)(?=工作区|整个|所有|全部|任何|本地|第|所选|这|那|前|后|最|文件|附件|材料|资料|原件|[「“《"\s，。]|$|[^。；，]{0,24}' + _EXT + r')|'
    r"\b(?:do not|don['’]t|never|must not|avoid|without)\s+(?:ever )?(?:read|open|use|access|inspect|check|look at|refer to|include)(?:ing)?\b|"
    r'\b(?:exclude|excluding|except|skip|ignore|omit|apart from|other than|without)\b.{0,42}(?:' + _EXT +
    r'|\b(?:first|last|second|third)\b|\b' + _EN_DOC + r')')
_PRIOR = re.compile(
    r'(?:我|我们)(?:昨天|今天|刚刚?|之前|早些时候|已经)?(?:发来|提供|分享|交给你|传给你|发给你)的?'
    r'(?:那|这)?(?:几|两|[一二三四五六0-9])?(?:份|张|个)?(?:说明|笔记|简报|纪要|摘录|表单|清单|资料|材料|文档|文件|记录|报告)|'
    r'\b(?:notes?|memos?|briefs?|minutes|records?|lists?) (?:that )?(?:i|we) '
    r'(?:(?:just|previously|already) )?(?:sent|shared|uploaded|attached|provided)\b|'
    r'(?:上次|上轮|上一轮|刚才|刚刚|先前|之前|前面|上面|前一轮|上一版|上回).{0,12}(?:份|张表|附件|来源|文件|材料|资料|文档|报告|表格|那几|那两|交付物|成品)|'
    r'(?:那|某|哪|任意一|其中一|任一|其中的|另一|其余|其他|别的|上面这|上面那|第[一二三四五六\d]+)(?:一?份|张表|个文件|个文档|份材料|些文件|几份|些材料)|'
    r'(?:已选|选中|所选|选定|上传|附上|附带|随附|发来|给你|我传|我发)[^，,。；;]{0,7}' + _DOC +
    r'|(?:这|那)(?:些|几|[两二三四五六\d])(?:份|张表|个文档|个文件|文件|材料|资料|文档|附件)|'
    r'\b(?:selected|attached|previous|earlier|last|same|those|these|other|uploaded|first|second|third)\b.{0,18}\b' + _EN_DOC +
    r'|\b(?:the one|the ones|' + _EN_DOC + r') (?:that )?(?:i|we|you) (?:just |already |previously )?(?:sent|read|selected|attached|used|shared|checked|opened|saw|reviewed)\b')
_SINGLE = re.compile(r'(?:这(?:一?份|一个|个|张)|本)' + _DOC + r'(?!名|类型|格式|扩展名|后缀)'
                     r'|\bthis ' + _EN_DOC + r'(?! (?:name|format|type|extension|naming)\b)')
PAGE_REFERENCE = re.compile(r'(?:手册|说明书|指南|文档|报告)(?:中|里|上|内|的)?(?:的)?第\s*[一二三四五六七八九十百零〇\d]+\s*页')
_UNBOUND = re.compile(
    r'附件|附档|我(?:的|发的|传的)' + _DOC + r'|\b(?:attachment|attached|my|our|that|your) ' + _EN_DOC +
    r'|\b(?:attached|attachments?)\b|\bthe ' + _EN_DOC + r'(?! (?:format|extension|name|type|naming)\b)')
_VAGUE = re.compile(
    r'附件|附档|某个文件|某个文档|手上那份|'
    r'(?:读一下|看一下|帮我看|读|查看|查阅|分析|总结|概括|翻译|整理|打开|检查|请看)(?:一下|下)?(?:我(?:的)?|一份|一个)?(?:文件(?!夹)|文档)(?!名|格式|扩展名|类型)|'
    r'\b' + _EN_DOC + r'|\b(?:what|how) (?:does|did) it say\b')

_EXAMPLE = re.compile(
    r'例如|比如|为例|(?:假设|假如|假定|假想|设想).{0,10}(?:文件|文档|名字|名为|叫做)|举例|只是(?:个|一个)?(?:例子|示例|例句|文件名)|示例|样例|占位符|'
    r'\b(?:for example|e\.g\.|sample (?:file ?name|name)|example (?:file(?:name)?|name)|placeholder|(?:just|as|only|merely|is) an example|suppose|imagine)\b')
_EXPLAIN = re.compile(
    r'什么是|是什么(?:意思|含义)?|什么意思|的意思|有什么区别|有何区别|有什么用|有何不同|如何|为什么|怎么(?:做|理解|看待|区分|统计|计算|使用|写)|'
    r'解释|科普|请教|讲讲|聊聊|介绍一下|能否介绍|教我|举个例子|举例说明|'
    r'(?:一般|通常|应该|最好|建议)(?:都|要|可以|是|该)?怎[么样]|怎[么样](?:命名|整理|归类|分类|管理|规划|给文件|给资料)|'
    r'(?:整理|命名|管理|归类|分类).{0,16}(?:技巧|建议|原则|思路|方法|规范|习惯|经验|作用|意义|好处|优点|缺点|利弊|好在哪里|注意|常识)|'
    r'\b(?:tips|advice|best practices|good practices|guidelines|conventions) (?:for|on|about)\b|'
    r'\b(?:explain|define|tell me about|what (?:is|are|does|do|makes)|why|how (?:do i|can i|does|do|to)|difference between|meaning of)\b')
_DRAFT = re.compile(r'草拟|起草|拟一(?:份|封|则|条)|写一封|(?:邮件|回复|通知|短信|信件|消息)草稿|'
                    r'\b(?:draft|compose|write (?:me )?an? (?:email|message|letter|reply))\b')
_EDIT = re.compile(r'改写|翻译|润色|改成|译成|改得|换个说法|缩写|扩写|'
                   r'\b(?:rewrite|translate|polish|rephrase|paraphrase|proofread)\b')
_NEG_SEND = re.compile(
    r'(?<![非没不])(?:不要|不用|无需|不必|禁止|别|勿|不)(?:直接|实际|真的|替我|帮我|对外|自动|去){0,3}'
    r'(?:发送|发出|外发|发邮件|发给|发|提交)(?=[，。！？；、,;\s]|$)|'
    r"\b(?:do not|don['’]t|never|without|no)\s+(?:actually )?(?:send(?:ing)?|submit(?:ting)?)\b")
_ACTION = re.compile(
    r'新建|创建|另存|存为|保存|导出|写入|写到|写进|粘贴|复制到|修改|移动|重命名|删除|删掉|清空|覆盖(?!率|面积)|替换|追加|'
    r'发送|提交|外发|转发|发给|发邮件|发到|发出|发出去|发至|发布|上传|下载|登录|安装|运行|执行|购买|付款|支付|转账|下单|点击|联网|上网|'
    r'不要禁止|不能不|不得不|不是不|无需禁止|不用不|'
    r'\b(?:send|forward|submit|publish|post|share|email (?:it|this|the)|save|export|write to|create|overwrite|replace|append|delete|remove|rename|move|upload|download|install|run|execute|click|pay|purchase|buy)\b')
_SMALL = re.compile(
    r'(?:你好|您好|早上好|晚上好|早安|晚安|早|嗨|谢谢(?:你)?|多谢|再见|在吗|你是谁|你能做什么|你会做什么|聊聊天|讲个笑话|'
    r'hi|hello|hey|how are you|what can you do|who are you|thanks|thank you|good (?:morning|evening|night)|bye)[啊呀吗呢，,。.!！?？ ]*')

# Match the entire question. A qualifier, historical reference or second
# request must stay on its normal route, even after a familiar greeting.
_CAP_ZH = re.compile(
    r'(?:(?:你好|您好|嗨|早上好|晚上好)[，,。.!！ ]*)?(?:(?:折页|fold)[，,。.!！ ]*)?'
    r'(?:(?:请问|请告诉我|告诉我)[，, ]*)?(?:你|您)?(?:现在|目前)?'
    r'(?:(?:能|可以|会)(?:帮我)?做些?什么|(?:能|可以)帮我什么|有(?:什么|哪些)(?:功能|能力))'
    r'[呢呀啊]?[。.!！?？ ]*')
_CAP_EN = re.compile(
    r'(?:(?:hi|hello|hey)[,!.，！ ]+)?(?:fold[,!.，！ ]+)?'
    r'(?:what can (?:you|fold) do(?: for me)?|what can you help me with|how can you help me|'
    r'what are your (?:capabilities|features))(?: (?:right )?now)?[.!?！？ ]*')


def capability_language(text):
    if not isinstance(text,str) or len(text)>1600:
        return None
    question=' '.join(text.casefold().split())
    if _CAP_ZH.fullmatch(question.replace(' ','')):
        return 'zh'
    if _CAP_EN.fullmatch(question):
        return 'en'
    return None


def capability_request(m):
    """Never discard explicit context or answer on behalf of a task mode."""
    if (m.get('action')=='ask' and m.get('mode','smart') in ('smart','chat')
            and 'attachments' not in m and 'reuse59' not in m and m.get('once48') is None
            and not m.get('origin47') and m.get('git47') is None):
        return capability_language(m.get('text'))
    return None


def _inline(text):
    """Keep quoted or pasted prose in the conversation; never mask a trailing action."""
    if not _EDIT.search(text):
        return False
    head, sep, body = text.replace('：', ':', 1).partition(':')
    if not sep:
        quoted = re.fullmatch(r'([^“「"‘]{0,80})[“「"‘]([^”」"’]+)[”」"’]([^”」"’]{0,40})', text)
        if not quoted:
            return False
        head, body, tail = quoted.groups()
        if _NAMED.search(body) and not _EDIT.search(head):
            return False
        head += tail
    elif re.match(r'\s*[“「"‘]', body):
        quoted = re.fullmatch(r'\s*[“「"‘]([^”」"’]+)[”」"’][。！？.?! ]*', body)
        if not quoted:
            return False
        body = quoted[1]
    elif _ACTION.search(body) or (_READ.search(body) and not re.search(
            r'这句|下文|以下|下面|这段|\b(?:this|following|sentence|phrase|text|paragraph)\b', head)):
        return False
    if not body.strip() or not _EDIT.search(head):
        return False
    if _READ.search(head) or _CONTEXT.search(head) or _ACTION.search(head) or _NAMED.search(head):
        return False
    if re.search(r'附件|这份|文件|文档|\b' + _EN_DOC, head):
        return False
    literal = re.search(r'句|这段|下文|以下|下面|段落|正文|文本|文字|\b(?:sentence|text|phrase|following|paragraph)\b', head)
    if not literal and _NAMED.search(body):
        return False
    return not re.search(r'[”」"’。！？；;，,]\s*(?:[，,]\s*)?(?:然后|再|并|另|请|and |then )', body)


# A list may be followed by a narrower permission. Resolve this before
# workspace discovery or hashing, including when a bare name looks like a verb.
_LIST_LIMIT = re.compile(
    r'无权|未获?授权|未经(?:许可|授权|同意)|没有(?:访问|读取)?权限|权限不足|'
    r'(?:严禁|禁止|不可|不准|不要|别|勿|不得|无需|不许|不能|不允许|不用|不应|不必|不)(?:再|去|直接|自动)?'
    r'(?:读|查看|查阅|翻阅|访问|打开|使用|参考|处理|看|用)|'
    r'(?:只|仅)(?:能|允许|可|准)?(?:读取|读|查看|使用|查阅|参考|打开|访问|看|用|根据|依据|取)(?!原值|原文|字段)|'
    r'(?:前者|后者|前一份|后一份)(?:可读|才可|才允许|为准|除外)|'
    r'\b(?:only (?:read|use|access)|(?:read|use) only|off limits|no access|not authori[sz]ed)\b')
_LAYOUT_ONLY = re.compile(
    r'(?:只|仅)用(?:半角逗号|中文逗号|逗号|制表符|竖线|竖杠|顿号)(?:分隔|隔开)|'
    r'不用(?:加|添加|写|输出|保留)?(?:标题|表头|列名|换行符?)(?=[，。；,; \r\n]|$)')


def access_view(text):
    """Disambiguate 分别读取 from 别读取 for policy checks only.

    Match the complete named list against the exact comparison first.
    Never mask a restriction on just one file or return this view as a goal.
    """
    if type(text) is not str or '分别' not in text or len(text)>1600:return text
    import agreement
    from project56 import agreement as complete
    spec=complete(text)
    if not spec:return text
    command=re.compile(r'(?:^|(?<=[，,；;。\r\n]))\s*(?:请|帮我|请帮我|麻烦你?)?先?'
                       r'(?P<each>分别)(?:读(?:取)?|查看|查阅|看)\s*'+agreement._GROUP,re.I)
    matches=list(command.finditer(text))
    if len(matches)!=1:return text
    match=matches[0]
    names=[agreement._literal(item) for item in agreement._ENTRY.findall(match['names'])]
    if names!=spec['sources']:return text
    return text[:match.start('each')]+'逐份'+text[match.end('each'):]


def limited_list(text):
    if not re.match(r'^\s*(?:来源|输入文件|材料|原件)\s*[:：]',text) or not _NAMED.search(text):
        return False
    return bool(_LIST_LIMIT.search(_LAYOUT_ONLY.sub(' ',text)))


def restricted(text):
    view = ' '.join(access_view(text).casefold().split())
    return bool(_ASK.search(view) or _EXCLUDE.search(view) or limited_list(view))


def _counted_agreement(text, words, prior):
    """A count or an explicit conflict veto can refer to the named set."""
    if re.search(r'上次|上轮|上一轮|上一版|刚才|刚刚|先前|之前|以前|此前|前面|上面|早先|过去|上回|前一轮', text):
        return False
    # One destination and two to six sources. A heading and a condition
    # may each give the count, and every mention must match the same set.
    n = len(_NAMED.findall(text.casefold()))-1
    if not 2 <= n <= 6:
        return False
    markers = [prior[0], *(m[0] for m in _PRIOR.finditer(words,prior.end()))]
    veto = None
    for marker in markers:
        count = re.fullmatch(r'这([两二三四五六2-6])(?:份|个文件|个文档)', marker)
        if count:
            if n != int(count[1].translate(str.maketrans('两二三四五六', '223456'))):
                return False
        elif marker in ('任一份','任意一份') and not veto:
            veto = marker
        elif marker in ('这些文件','这些材料'):
            # The exact parser must also bind this plural reference below.
            continue
        else:
            return False
    # Validate the complete original request, including every restriction.
    from project56 import agreement
    spec = agreement(text)
    if not spec:
        return False
    sources = spec['sources']
    if any(m in ('这些文件','这些材料') for m in markers):
        from agreement import _collect
        if 'same-inputs' not in _collect(text).seen:return False
    if any(m in v for v in [*sources, spec['target'], *spec['fields']] for m in markers):
        return False
    if veto:
        # Never turn permission to pick an arbitrary input into an all-files read.
        from agreement import _clauses
        from agreement_parts import _VETO
        if text.count(veto) != 1 or not any(
                veto in part and _VETO.fullmatch(part) for part in _clauses(text)):
            return False
    return len(sources) == n == len({unicodedata.normalize('NFKC', v).casefold() for v in sources})


def classify(text: str) -> str:
    """Return chat, pick, single, all or auto. 'auto' preserves the existing router."""
    if not isinstance(text, str) or not text.strip() or len(text) > 1600:
        return 'auto'
    s = ' '.join(text.casefold().split())
    if _SMALL.fullmatch(s) or capability_language(s) or _inline(s):
        return 'chat'
    # Strip only a complete generic no-read prefix for clear questions and drafts.
    # Never pass this view to a planner or use it to grant workspace access.
    view = re.sub(
        r'^(?:请)?(?:不要|不必|不用|无需|别|勿|不)(?:读取|读|使用|访问|查看|看|用|打开)(?:任何|本地|我的|工作区的?){0,3}'
        r'(?:文件|材料|资料|文档|工作区|附件)?[，,。；; ]+|'
        r"^(?:please )?(?:do not|don['’]t|without) (?:read|open|access|use)(?:ing)? (?:any |my |the )?(?:files?|documents?|workspace)[,.; ]+",
        '', s)
    if restricted(text if view==s else view):
        return 'pick'
    if re.fullmatch(r'(?:请问|请教一下|请教)?(?:一般)?(?:如何|怎么|怎样)(?:给|为)?'
                    r'(?:多|几|两|[一二三四五六\d])?(?:份|个)?(?:文档|文件|表格|报表|资料)'
                    r'(?:起名|命名|分类|归档|编号)(?:比较好|更好|才好|呢)?[？?。！! ]*',view):
        return 'chat'
    words = _QUOTED_NAME.sub('""', view)
    # A version adjective on an explicitly named artefact is not a reference
    # to the previous selection. A later output name must not satisfy it.
    words = re.sub(r'上一版的?(?:交付物|成品|输出文件|新文件|文件|文档)\s*(?="")', '', words)
    draft = _DRAFT.search(words)
    ignore_prohibition = draft and not re.search(r'不要禁止|不能不|不得不|不是不|无需禁止|不用不', words)
    side_effect = _ACTION.search(_NEG_SEND.sub('', words) if ignore_prohibition else words)
    evidence = _READ.search(words) or _CONTEXT.search(words)
    named = [m for m in _NAMED.finditer(view) if not _OUTPUT.search(view[:m.start()])]
    example = _EXAMPLE.search(words)
    explain = _EXPLAIN.search(words)
    prior = _PRIOR.search(words)
    unbound = prior or _UNBOUND.search(words)
    single = _SINGLE.search(words) or PAGE_REFERENCE.search(words)
    if not side_effect and not evidence and not unbound and not single:
        if example and (explain or _EDIT.search(words) or re.search(r'扩展名|后缀|文件名|extension|filename', words)):
            return 'chat'
        if not named and (explain or (draft and not _VAGUE.search(words))):
            return 'chat'
    if s != view or ((named or prior) and example):
        return 'pick'
    if re.search(r'附件|附档|\b(?:attachment|attached)\b', words):
        return 'pick'
    if prior:
        # The generic output cue can span a line break after "只写入原值".
        # Require the exact parser to bind all roles before accepting a count.
        return 'auto' if _counted_agreement(text, words, prior) else 'pick'
    if named:
        return 'auto'
    if _ALL.search(words):
        return 'all'
    if unbound:
        return 'pick'
    if single:
        return 'single'
    if _CONTEXT.search(words) or re.search(r'(?:根据|依据|按照?|结合|参考|对照|核对|基于)(?:现有|已有|当前|本地)?的?' + _DOC, words):
        return 'auto'
    if _VAGUE.search(s) and not _NAMED.search(s) and not _OUTPUT.search(s):
        return 'pick'
    return 'auto'
