"""Bind picker selections to a workspace request before any reads or model routing.

A picker entry is a source name only. This module has no filesystem access.
"""
import re
import unicodedata


_EXT=r'\.(?:txt|md|htm|html|xlsx|docx|pdf)'
_NAME=r'[\w（）() \-]{1,64}'+_EXT
_QUOTE=re.compile(r'[“「《"]('+_NAME+r')[”」》"]',re.I)
_BARE=re.compile(r'(?P<cue>新建|创建|生成|另存为|保存为|保存成|整理成|汇总为|输出到|\bcreate\b |\bsave as |\bwrite to |'
                 r'\b(?:save|write|export) (?:the )?(?:comparison results?|results?|comparison|report) (?:as|to) )'
                 r'(?P<space>\s*)(?P<name>[\w（）()\-]{1,64}'+_EXT+r')(?=[，。！？、,;；\s]|$|\.(?:\s|$))',re.I)
_EN_WRITE=re.compile(r'\b(?:create(?: a new file(?: named)?)?|save as|write to|output to)\s*$',re.I)
_ZH_WRITE=re.compile(r'(?:新建|创建|写入新文件|生成|制作|导出|另存为?|输出到|输出为|整理成|保存为|汇总为|交付物为|写成|存为)(?:一份|一个|一张|文件|命名为|名为|[：: ])*$')
_UNCLEAR=re.compile(
    r'(?:别|不要|不许|不得|不必|禁止|不准|勿|不能|不用|先不|暂不|无需|拒绝|不允许|请勿|不)[^。！？；，,\n]{0,10}'
    r'(?:读取|读第|读[“「"]|查阅|访问|打开|处理(?:第|附件)|使用(?:第|附件|文件|材料)|看第)'
    r'|(?:排除|跳过|忽略|不要用|仅用|只用|只读|只看|只处理|仅处理|仅限|只允许|不要看|除去)(?:附件|文件|材料|来源|所选|上面|这)?(?:第|首|最后|最前|前|后|[“「"]|\d)'
    r'|(?:第.{1,5}(?:个|份|项|件)|[”」"])[^，。；\n]{0,4}(?:除外|不能读|不可读|先别读|不读|别读|不看|待定)'
    r'|先(?:请)?(?:问我|确认|征得|征询).{0,24}(?:文件|材料|附件|读|来源)|读取前.{0,12}(?:问|确认|许可)'
    r'|来源.{0,8}待定|(?:是否|能否|可否|可以)(?:先)?读取'
    r'|(?:不要|别|排除|忽略|跳过|未经同意请勿|禁止)(?:读|看|使用)?\s*[「“《"]'
    r'|(?:只|仅)(?:允许)?(?:读|用|看|读入|处理|查阅|使用|读取)(?:取)?(?:第|首|末|前|后|最|[“「《"]|\d)'
    r'|(?:不读|别读|不看|不要看|别看|不打开|未经许可|等我确认|暂不读取)(?:任何|附件|文件|原件|资料|材料|这|第|前|后|[，。]|$)'
    r'|(?:不要|不许|不|勿|禁止|别|请勿)(?:使用|处理|打开|查看|看|用|访问|读取|读)(?:前者|后者|这份|任何|已选|所选|最后|第一|第二)'
    r'|(?:不要|别|勿|禁止|不准)(?:去)?(?:读|看|用)(?:这|那|所选|附件|材料|文件)'
    r"|\b(?:do not|don['’]t|never|must not|avoid)\s+(?:look at|touch|include|check|consider|analy[sz]e|process|inspect|open|read)\b"
    r'|\b(?:ignore|skip|except|exclude|excluding|omit|without access to)\s+[“"「《]'
    r'|\b(?:ask me first|wait for (?:my )?(?:consent|approval)|before (?:you )?(?:read|access|open)\b|do not touch|only the (?:first|last|second) file)\b'
    r"|\b(?:do not|don['’]t|never|must not|avoid|without|no permission to)\s+(?:ever\s+)?(?:read|access|open|use|inspect|process)\b"
    r'|\b(?:ignore|skip|except|exclude|excluding|omit)\s+(?:the\s+)?(?:first|second|third|fourth|fifth|sixth|last|file|attachment|document|input|\d)'
    r'|\b(?:ask|confirm|permission|approval)\b.{0,35}\b(?:before|which|prior to)\b.{0,16}\b(?:read\w*|access\w*|open\w*|file\w*)\b'
    r'|\b(?:only (?:read|use|access|open|inspect|process)|(?:read|use|inspect|access|open|process) only)\s+(?:the\s+)?(?:first|second|third|fourth|fifth|sixth|last|file|attachment|document|input|\d)'
    r'|\b(?:first|second|third|fourth|fifth|sixth|last) (?:file|attachment|document) only\b',re.I)
_RESTRICTED=re.compile(
    r"(?:\b(?:if|unless|until|maybe|whether|never|no|not|only if|ask first|instead of|rather than)\b|\bdon['’]t\b|read[- ]only\b|"
    r'只读|是否|能否|要不要|先不|不许|请勿|不要|不得|禁止|暂不|先问|不确定|待定|别建|别写|别保存|例[如子]|举例|样例|示例|假设|(?:^|[，。])若|如果|除非|确认后|等我|[?？])',re.I)
_TAIL=re.compile(r'(?:[。？！.!?]\s*[,，、]|[,，、]\s*)\s*[“「《"]'+_NAME+
                 r'[”」》"](?:\s*[,，、]\s*[“「《"]'+_NAME+r'[”」》"])*\s*$',re.I)
_PREFIX=re.compile(r'^(读取|Read )((?:“'+_NAME+r'”)(?:(?:、|, )“'+_NAME+r'”){0,5})(?:。|\.)\n(.+)$',re.S)
_NEED='请移除不应读取的文件，明确来源后重试。 / Remove any excluded files and confirm the inputs.'
_SCOPE='请选择 1 至 6 个工作区文件，只给出一个新的输出文件名。 / Select 1–6 input files and name at most one new output.'


def require(value,why=_SCOPE):
    if not value:
        raise ValueError(why)


def _key(name):
    return unicodedata.normalize('NFKC',name).casefold()


def _safe(name):
    return (type(name) is str and name==name.strip() and re.fullmatch(_NAME,name,re.I)
            and not re.match(r'(?:con|prn|aux|nul|lpt\d|com\d) *\.',_key(name)))


def guard_legacy(goal):
    """Do not feed a denied or ambiguous picker suffix to an automatic planner."""
    require(not re.search(
        r'(刚才|刚刚|上次|上轮|上一轮|之前|前面|上面)(?:的|选的|选中|看过|读过|看的|用过的|那|这|几|些|[两三四五六\d]){0,5}'
        r'(?:份|文件|附件|材料|来源|文档)|\b(?:same|previous|earlier|last|those) (?:\w+ )?(?:files|attachments|documents|sources)\b',
        goal,re.I),'请先选用上轮来源或手动选择文件。 / Select the previous sources or attach files first.')
    if not re.search(_EXT,goal,re.I):
        return
    require(not _UNCLEAR.search(goal),_NEED)
    suffix=_TAIL.search(goal)
    if suffix and (not re.search(_EXT,goal[:suffix.start()],re.I)
                   or goal[suffix.start()] in '。？！.!?'):
        before=goal[:suffix.start()].rstrip()
        if not re.search(r'(?:读取|参考|来源|依据|材料|根据|文件|附件|输入|from|read|inputs?|files?)\s*[：:]?$',before,re.I):
            raise ValueError(_NEED)


def from_picker_text(goal):
    """Recover a clearly delimited old picker list only with explicit read intent.

    A list after a finished sentence is otherwise ambiguous. Never use the workspace
    contents to decide the file roles, or accept a request to skip an input.
    """
    suffix=_TAIL.search(goal)
    lead=re.fullmatch(r'Read\s+(“'+_NAME+r'”(?:,\s*“'+_NAME+r'”){0,5})[,;]\s+(.+)',goal,re.S|re.I)
    if lead:
        label,task=lead.groups()
    elif suffix and goal[suffix.start()] in '。.!！':
        task=goal[:suffix.start()+1].strip()
        label=suffix[0]
        if not (re.match(r'^(?:请)?(?:只读|仅查阅|仅读取|read[- ]only\b)',task,re.I) or
                re.search(r'每(?:个|份)?(?:文件|材料|文档|附件)(?:占|输出|写)?(?:一|1)行|'
                          r'\bone (?:line|row) per (?:file|attachment|document)\b',task,re.I)):
            return
    else:
        return
    require(not _UNCLEAR.search(goal),_NEED)
    names=_QUOTE.findall(label)
    require(all(item[0]=='“'+item[1]+'”' for item in _QUOTE.finditer(label)),_NEED)
    return task,names


def _target(text,selected):
    """A named file in the instruction must be an explicit, unique new destination."""
    refs=list(_QUOTE.finditer(text))
    require(len(refs)==len(re.findall(_EXT,text,re.I))<=1)
    if not refs:
        from report66 import require_destination
        require_destination(text)
        require(not re.search(r'新建|另存|保存为|生成文件|创建文件|写入文件|导出文件|\b(?:create|save as|write to|output to)\b',text,re.I))
        return ''
    item=refs[0]
    name=item[1]
    require(item[0][-1]=={'“':'”','「':'」','《':'》','"':'"'}[item[0][0]])
    prefix=text[:item.start()].rstrip()
    require(_safe(name) and _key(name) not in {_key(s) for s in selected})
    # A question may ask about equality before a separate, affirmative save
    # clause. Require the whole comparison and destination to parse together.
    from report66 import parse as report
    if report(text,selected,name):
        return name
    # Narrowly scoped layout modifiers are independent of the creation decision.
    permission=re.sub(r'\bno (?:header|title|column names)\b|不要(?:加|带)?(?:列名|标题|表头)',
                      '',text[:item.start()]+text[item.end():],flags=re.I)
    require(not _RESTRICTED.search(permission))
    require(_EN_WRITE.search(prefix) or _ZH_WRITE.search(prefix))
    return name


def bind(instruction,names):
    require(type(names) is list and 1<=len(names)<=6 and all(_safe(n) for n in names))
    require(len({_key(n) for n in names})==len(names))
    require(type(instruction) is str and 0<len(instruction.strip())<=1600 and
            not re.search(r'[/\\]|【用户补充】|\.\.|[\x00-\x08\x0b\x0c\x0e-\x1f]',instruction))
    raw=instruction.strip()
    require(not _UNCLEAR.search(raw),_NEED)
    raw=_BARE.sub(lambda m:m['cue']+m['space']+'“'+m['name']+'”',raw)
    target=_target(raw,names)
    en=bool(re.match(r'[A-Za-z]',raw))
    cue,sep,end=('Read ',', ','.') if en else ('读取','、','。')
    goal=cue+sep.join('“'+n+'”' for n in names)+end+'\n'+raw
    require(len(goal)<=1600)
    return goal,target


def roles(goal):
    """Replay only the exact canonical prefix produced by bind. Never infer inputs."""
    m=_PREFIX.fullmatch(goal)
    if not m:return
    names=_QUOTE.findall(m[2])
    try:rebuilt,target=bind(m[3],names)
    except ValueError:return
    if goal==rebuilt:
        return names,([target] if target else []),_QUOTE.sub('〔文件〕',goal)
