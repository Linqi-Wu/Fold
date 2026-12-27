"""Exact, local extraction of one ordered text record per approved source.

This module never opens a path. Both source selection and creation authority stay
with the caller. A clarification can select an existing line, never provide text.
"""
import re
import unicodedata


class Missing(ValueError):
    """A source or an extraction rule needs attention."""


class RecordBoundary(Missing):
    """The user must determine whether one file describes a single record."""
    def __init__(self, row, source, field, lines):
        self.info = dict(row=row, source=source, field=field, lines=lines)
        super().__init__(f"第{row}份「{source}」的未查询字段「{field}」在第{lines[0]}、{lines[1]}行重复。"
                         f"若只有一条记录，回复“第{row}份确认单条记录”。本次不采用该字段。")


class Ambiguous(Missing):
    def __init__(self, source, field, row, column, lines):
        self.row = row
        self.column = column
        self.lines = list(lines)
        options = "、".join(map(str, self.lines))
        super().__init__(f"「{source}」中「{field}」有多条记录，请从原文件第{options}行选择一行。")


def _fold(s):
    return unicodedata.normalize("NFKC", s).casefold()


def _path(name):
    if type(name) is not str or not 1 <= len(name) <= 160 or not name.lower().endswith((".txt", ".md")):
        return False
    parts = re.split(r"[\\/]", name)
    return all(re.fullmatch(r"[\w .()（）-]+", p) and p.strip(" .") == p
               and not re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", p) for p in parts)


def _files(names, *, minimum=2):
    return (type(names) is list and minimum <= len(names) <= 6 and all(map(_path, names))
            and len({_fold(n).replace("\\", "/") for n in names}) == len(names))


def _field(label):
    return (type(label) is str and label.strip() == label and
            bool(re.fullmatch(r"[A-Za-z\u3400-\u9fff][\w -]{0,39}", label)))


_SEP = r"(?: {0,2}[｜|，,；;、/] {0,2}|\t)"


def _format(fields, sep, *, minimum=2):
    return (type(fields) is list and minimum <= len(fields) <= 12 and all(map(_field, fields))
            and len(set(map(_fold, fields))) == len(fields)
            and type(sep) is str and re.fullmatch(_SEP, sep) is not None)


# Opaque markers keep quoted punctuation and literal file names out of the grammar.
# Controls that could forge either marker are rejected before tokenization.
_FILE = r"\x00([0-6])\x00"
_QUOTED = r"\x01([0-9]+)\x01"
_QUOTES = (r'「[^「」\n]+」|“[^“”\n]+”|"[^"\n]+"|‘[^‘’\n]+’|《[^《》\n]+》'
           r"|'[^'\n]+'|\x60[^\x60\n]+\x60")
_LIST = _FILE + rf"(?:\s*(?:(?:、|和|与|及|以及|and|&)\s*)?{_FILE}){{1,5}}"
_SOURCE = (r"(?:(?:仅|只)?(?:根据|依据|参考|参照|使用|读取|从|提取自)|"
           r"(?:(?:using|use|read|from|based on)(?: only)?|only (?:use|read))\s+)")
_TARGET = (r"(?:新建|生成|创建|另存为|输出到|输出为|整理成|保存为|写入新文件|交付物为|"
           r"(?:create(?: a new file(?: named)?)?|save as|write to|output to)\s+)")
_PATTERNS = {
    "source": _SOURCE + r"\s*" + _LIST + r"(?:中|里)?",
    "ordered_source": r"(?:依次读取|按顺序读取|read in order\s+)\s*" + _LIST,
    "target": _TARGET + r"\s*" + _FILE,
    "order": (r"(?:按|按照|保持)(?:来源的?|文件的?|原文件|上述文件|上述|以上|上面|给出的?|所列|列出的|提及的?|"
              r"文件提及的?|文件出现的?|文件列出的?|我提到的|我给出的|给出的文件|列出的文件|上述的文件|"
              r"文件在(?:问题|请求|指令)中出现的)(?:先后)?顺序"
              r"|(?:按|按照|保持)(?:先后|(?:附件的?|所选(?:文件|附件)的?|(?:文件|附件)的?(?:选择|选中)的?|"
              r"(?:我)?(?:选择|选中)(?:的?(?:文件|附件))?的?)(?:先后)?)顺序"
              r"|in (?:the )?(?:file |attachment )?order (?:of mention|of selection|selected|listed|given|mentioned|shown|provided|above)"
              r"|in (?:the )?(?:listed|given|specified|original|selected|selection) (?:file |attachment )?order"
              r"|in (?:the )?attachment order"
              r"|in the order (?:the )?(?:files|attachments) (?:are|were) (?:mentioned|listed|selected)"
              r"|keep (?:the )?(?:file|selection|attachment) order"),
    "one": (r"(?:(?:每|一)(?:个|份)?(?:文件|附件|材料|文档|来源)|每份)(?:对应|各占|占|写|输出|各)?(?:一|1)行"
            r"|一行一(?:份|个)(?:文件|附件)"
            r"|one (?:line|row) (?:per|for each) (?:selected )?(?:file|attachment|document|source)"),
    "raw": (r"(?:仅|只)?(?:写|输出|保留|保持|使用|抄录|填写|提取)(?:字段)?(?:原值|原始值|原文)"
            r"|原值照抄|不改写|(?:use |copy |write |output )?(?:only )?(?:the )?"
            r"(?:original|source|raw|verbatim) (?:field )?values(?: only)?|copy verbatim"),
    "no_header": (r"(?:不加|不要|不带|不要加|无需|不写|不含|无|省略)(?:任何)?(?:表头|标题|列名|列标题)"
                  r"|(?:no|without|omit) (?:a |the )?(?:header|heading|title|column names)s?"),
    "chat": r"直接回答|直接回复|只在对话中回复|不新建文件|不要创建文件|reply directly|answer directly|no new file",
}
_FORMAT = (r"(?:(?:每行|各行)?(?:的?格式|输出格式)(?:为|是)?|每行(?:写成|输出|按|为)|"
           r"(?:each (?:line|row) (?:should be|uses?|format)|(?:use )?(?:the )?(?:line |row |output )?format"
           r"(?: is)?|format each (?:line|row) as))\s*[：:]?\s*(.+)")

# Match entire compound phrases before splitting. Never strip an arbitrary "with"
# or "using" tail, as it could carry a second instruction or an unknown template.
_FRONT_ORDER = re.compile(rf"(?=[按保])(?P<order>{_PATTERNS['order']})\s*(?P<target>{_PATTERNS['target']})", re.I)
_WITH_ROWS = re.compile(rf"(?P<target>{_PATTERNS['target']})\s+with\s+(?P<body>.+)", re.I)
_USING_TEMPLATE = re.compile(rf"using\s+(?:(?:the )?format\s+)?({_QUOTED})", re.I)
_ROW_ORDERS = [
    re.compile(rf"(?P<before>{_PATTERNS[a]})(?:\s+|(?=[按保每一]))(?P<after>{_PATTERNS[b]})"
               rf"(?:\s+(?P<template>{_USING_TEMPLATE.pattern}))?", re.I)
    for a, b in (("one", "order"), ("order", "one"))
]


def _clauses(parts):
    for raw in parts:
        part = re.sub(r"^(?:请|please\s+)", "", raw.strip(), flags=re.I).strip()
        front = _FRONT_ORDER.fullmatch(part)
        if front:
            yield front["order"]
            yield front["target"]
            continue
        joined = _WITH_ROWS.fullmatch(part)
        body = joined["body"] if joined else part
        for rule in _ROW_ORDERS:
            match = rule.fullmatch(body)
            if match:
                if joined:
                    yield joined["target"]
                yield match["before"]
                yield match["after"]
                if match["template"]:
                    yield match["template"]
                break
        else:
            if joined and re.fullmatch(_PATTERNS["one"], body, re.I):
                yield joined["target"]
                yield body
            else:
                yield part


def _template(body, quoted):
    whole = re.fullmatch(_QUOTED, body)
    if whole:
        body = quoted[int(whole[1])]
    parts = re.split(f"({_SEP})", body)
    fields = []
    for item in parts[::2]:
        match = re.fullmatch(_QUOTED, item)
        fields.append(quoted[int(match[1])] if match else item)
    separators = set(parts[1::2])
    if len(separators) == 1 and _format(fields, parts[1]):
        return fields, parts[1]
    return None


def _tokenize(goal, files):
    quoted = []
    bare = [re.escape(name) for name in sorted(files, key=len, reverse=True) if " " not in name]

    def replace(m):
        token = m[0] if m.lastgroup == "bare" else m[0][1:-1]
        if token in files:
            return f"\x00{files.index(token)}\x00"
        quoted.append(token)
        return f"\x01{len(quoted)-1}\x01"

    pattern = _QUOTES + (r"|(?P<bare>" + "|".join(bare) + ")" if bare else "")
    text = re.sub(pattern, replace, goal)
    text = re.sub(r"(?<=\x00)\s*[,，]\s*(?:and\s+)?(?=\x00)", "、", text, flags=re.I)
    text = re.sub(r"(?<=\x00)[ \t]*(?=(?:请)?" + _TARGET + ")", "，", text, flags=re.I)
    text = re.sub(r"(?<=\x00)[ \t]+(?=(?:from|using|based on)\s+)", "，", text, flags=re.I)
    text = re.sub(r"(?:\s+and\s+|且)(?=" + _PATTERNS["no_header"] + ")", "，", text, flags=re.I)
    return re.split(r"(?:[，,；;。\n]|\.(?=\s|$))\s*", text), quoted


def _comparison(names, query):
    label,language=query
    if type(label) is list:
        if not (_files(names) and _format(label,'｜') and len(label)<=6 and language in ('zh','en')):
            raise Missing('请确认要逐项核对的原文字段。 / Check the exact labels to compare.')
        return dict(sources=names,fields=label,separator='｜',lookup58=True,compare65=language)
    if (not _files(names) or not _field(label) or language not in ('zh','en')):
        raise Missing('比较需要至少两份原件和同一个字段。 / Choose at least two records and one field.')
    return dict(sources=names,fields=[label],separator='｜',lookup58=True,compare64=language)


_COPY_ORDER = r"(?:按(?:照)?|保持)(?:文件|原件|来源|材料|提及|列出)?顺序"
_COPY_SEPARATORS = {"竖线":"|","竖杠":"|","半角逗号":",","逗号":",","中文逗号":"，","顿号":"、","制表符":"\t"}


def _extract_request(goal, sources, output):
    """Copy only explicitly selected scalar values. Consume every clause."""
    if (type(goal) is not str or not 1<=len(goal)<=1600 or not _files(sources,minimum=1)
            or type(output) is not str or (output and (not _path(output)
                or _fold(output) in {_fold(s) for s in sources}))
            or any(not c.isprintable() and c not in "\t\r\n" for c in goal)):
        return None
    files=sources+([output] if output else [])
    parts,quoted=_tokenize(goal.strip().replace('\r\n','\n').replace('\r','\n'),files)
    if parts and not parts[-1].strip():parts.pop()
    if not parts:return None
    # Require a named list. Never select implicit workspace files here.
    source=re.fullmatch(r'(?:请)?(?:(?:只|仅)?(?:根据|依据|读取|从|查阅|使用)|(?:来源|材料|输入文件|原件)\s*[:：])'
                        r'\s*('+_FILE+r'(?:\s*(?:、|和|与|及|以及)\s*'+_FILE+r'){0,5})'
                        r'(?:中|里)?\s*(?P<inline>提取.+)?',parts[0].strip())
    if not source:return None
    names=[files[int(i)] for i in re.findall(_FILE,source[1])]
    if sorted(names)!=sorted(sources):return None
    tail=parts[1:]
    if source['inline']:tail.insert(0,source['inline'])
    seen=set()
    fields=sep=None
    for raw in tail:
        part=raw.strip().removeprefix('请').strip()
        if not part:return None
        if part.startswith('按') and (m:=re.fullmatch(_COPY_ORDER+r'(提取.+)',part)):
            if 'order' in seen:return None
            seen.add('order')
            part=m[1]
        if m:=re.fullmatch(r'(?:新建|另存为|生成|创建|写入|写到|保存到|保存为|输出到)(?:新文件)?\s*'
                           +_FILE+r'|(?:输出文件名|结果文件名)\s*[:：]\s*'+_FILE,part):
            if not output or files[int(m[1] or m[2])]!=output:return None
            key='target'
        elif re.fullmatch(_COPY_ORDER,part):key='order'
        elif re.fullmatch(r'每(?:份|个文件|份文件|个来源|份材料)(?:各|取|占|写)?一行',part):key='rows'
        elif re.fullmatch(r'(?:正文)?(?:只|仅)(?:写|回答|输出|保留)(?:字段)?原值',part):
            if output and '回答' in part:return None
            key='raw'
        elif m:=re.fullmatch(r'提取(?:字段(?:\s*[:：]|\s+))?\s*(.+)',part):
            if fields is not None or re.search('然后|之后|最新|最早|排序|去重|不含|排除|合计|一共|并且|再|仅|只|的值|前两|最后',m[1]):
                return None
            fields=[x.strip() for x in re.split('、|以及|和|与',m[1])]
            key='fields'
        elif m:=re.fullmatch(r'(?:用|以)(.+?)(?:分隔|隔开)',part):
            if sep is not None or m[1] not in _COPY_SEPARATORS:return None
            sep=_COPY_SEPARATORS[m[1]]
            key='separator'
        elif m:=re.fullmatch(r'(?:每行)?格式(?:为|是|[:：])?(.+)',part):
            if fields is not None or sep is not None:return None
            template=_template(m[1],quoted)
            if not template:return None
            fields,sep=template
            key='template'
        else:return None
        if key in seen:return None
        seen.add(key)
    if not fields or ('target' in seen)!=bool(output):return None
    if len(names)>1 and not {'order','rows'}<=seen:return None
    if len(fields)==1:
        if sep is not None or (len(names)==1 and 'raw' not in seen):return None
        sep='|'
    if not _format(fields,sep,minimum=1):return None
    return dict(sources=names,fields=fields,separator=sep,raw_fields=True)


_STEM = r'[\w（）() \-]{1,64}\.(?:txt|md)'
_REF = r'(?:「'+_STEM+r'」|“'+_STEM+r'”|"'+_STEM+r'"|《'+_STEM+r'》|[\w（）()\-]{1,64}\.(?:txt|md))'
_AGREEMENT = re.compile(
    r'(?:请)?(?:读取|根据|依据|对照)\s*(?P<inputs>'+_REF+
    r'(?:\s*(?:、|和|与|以及|及)\s*'+_REF+r'){1,5})\s*[，,。；;]\s*'
    r'(?:核对|比较|比对)\s*(?P<label>[\w -]{1,40})\s*[，,。；;]\s*'
    r'(?:仅当|只有|若|如果)(?:原值|字段值)?(?:都|均|全部)?(?:完全)?(?:相同|一致)(?:时)?'
    r'(?:\s*[，,]\s*|[ \t]*)(?:才|则|才可)?(?:新建|创建|另存为|保存为|写入|写到)(?:新文件(?=\s|[「“"《]))?\s*'
    r'(?P<target>'+_REF+r')\s*[，,。；;]\s*(?:正文)?(?:只|仅)(?:写|输出|保留)(?:字段)?原值[。.]?',re.I)
_NOT_LITERAL = re.compile(
    r'不要|严禁|禁止|不许|不准|不可|不应|不必|不得|暂不|先不|别|勿|未授权|跳过|不读|不看|不用|不写|'
    r'只读|只允许|仅限|忽略|排除|等我|确认后|审批|同意|授权|如果|除非|否则|'
    r'删除|覆盖|另存|发送|上传|移动|执行|创建|新建|写入|生成|保存|输出|修改|读取|打开|访问|查看|比较|核对')


def agreement(goal):
    """Bind a single, strictly conditional copy without inferring any file names."""
    if (type(goal) is not str or len(goal)>1600 or not goal.isprintable()
            or not (m:=_AGREEMENT.fullmatch(goal.strip()))):
        return None
    from attachments57 import _safe
    def name(token):
        return token[1:-1] if token[0] in '「“"《' else token
    inputs=[name(token) for token in re.findall(
        r'(?:^|\s*(?:、|和|与|以及|及)\s*)('+_REF+r')',m['inputs'],re.I)]
    target=name(m['target'])
    label=m['label'].strip()
    if (m['target'].startswith('新文件') or not _field(label)
            or re.search(r'和|与|及|或者|还是|然后|按|并|去重|转换|只取|合计',label)
            or _NOT_LITERAL.search(label) or not _files(inputs)
            or not _path(target) or _fold(target) in {_fold(n) for n in inputs}
            or any(not _safe(n) or _NOT_LITERAL.search(n) for n in inputs+[target])):
        return None
    return dict(sources=inputs,fields=[label],separator='|',agreement=True,target=target)


def conditional_copy(goal):
    """Unsupported variations must not fall through to an unconditional write."""
    create=r'(?:创建|新建|建立|写入|保存|另存|写到|写进|生成|输出到|输出为|导出)'
    if type(goal) is not str or not re.search(create,goal):
        return False
    from planning import FILE_EXT
    if len(re.findall(FILE_EXT,goal,re.I))<3:
        return False
    test=r'(?:相同|一致|一样|相符|相等|匹配|等同|吻合|无差异|无误|无冲突|没差别)'
    # Recognize a broader set of conditions than we can safely execute.
    # A comma, reordered clauses or an unsupported synonym must not remove a gate.
    return bool(re.search(test+r'[\s，,。；;]*(?:时|则|才|再|方可|后|就|的话|的情况下|的前提下|'+create+r')|'
                          r'(?:仅当|仅在|只在|只有|如果|若|前提是|条件是)[^。；;\n]{0,55}'+test,goal))


def compile_request(goal, sources, output, *, followup=False):
    spec=agreement(goal)
    if spec:
        if followup or not _files(sources) or sorted(sources)!=sorted(spec['sources']) or output!=spec.pop('target'):
            raise Missing('一致性核对需要全部指定原件和唯一的新文件。')
        return spec
    from attachments57 import roles
    if output and type(goal) is str and len(goal)<=1600:
        bound=roles(goal)
        if bound and bound[1]:
            from report66 import parse as report
            requested=report(goal.partition('\n')[2],bound[0],bound[1][0],with_layout=True)
            if requested:
                comparison,table=requested
                if followup or not _files(sources) or sorted(bound[0])!=sorted(sources) or bound[1]!=[output]:
                    raise Missing('报告范围已变化，请重新选择。 / Report scope changed. Select the files again.')
                spec=dict(_comparison(bound[0],comparison),report66=True)
                if table:
                    spec['table77']=True
                return spec
    explicit=_explicit(goal,sources,output)
    if explicit is None and not followup:
        explicit=_extract_request(goal,sources,output)
    if explicit is not None or output != '' or not _files(sources,minimum=2 if followup else 1) or type(goal) is not str:
        return explicit
    # Only a bound local selection may imply a default display. Unrelated
    # writes keep their explicit-template grammar.
    bound=roles(goal)
    if not bound and not followup:
        from named63 import named_comparison,resolve
        comparison=named_comparison(goal)
        if comparison:
            names,query=comparison
            if sorted(names)!=sorted(sources):
                raise Missing('比较来源已变化，请重新选择。 / Comparison sources changed. Choose files again.')
            return _comparison(names,query)
        direct=resolve(goal,sources)
        if direct:
            names,fields=direct
            if not _format(fields,'｜',minimum=1):
                raise Missing('请核对原文字段。 / Check the exact labels in the source.')
            return dict(sources=names,fields=fields,separator='｜',lookup58=True,selected62=True)
    if not bound or bound[1] or set(bound[0])!=set(sources):
        return None
    from lookup58 import parse
    import field62
    body=goal.partition('\n')[2]
    if not followup:
        field62.check_scope(body,len(sources))
    from comparison64 import parse as compare,guard as guard_comparison
    import comparison65
    query=compare(body,len(sources)) or comparison65.parse(body,len(sources))
    if query:
        return _comparison(bound[0],query)
    if len(sources)>1:
        comparison65.guard(body)
    if len(sources)>1 and not followup:
        guard_comparison(body)
    columns=parse(body,len(sources))
    if columns is None and followup:
        from followup59 import parse as single_field
        label=single_field(body,len(sources))
        if _field(label):
            return dict(sources=bound[0],fields=[label],separator='｜',lookup58=True,single59=True)
    if columns is None:
        if not followup:
            fields=field62.parse(body,len(sources))
            if fields:
                if not _format(fields,'｜',minimum=1):
                    raise Missing('请检查原件中的字段名。 / Check the field labels in your files.')
                return dict(sources=bound[0],fields=fields,separator='｜',lookup58=True,selected62=True)
        return None
    if not _format(columns,'｜'):
        raise Missing('需要明确且互不重复的原文字段。')
    return dict(sources=bound[0],fields=columns,separator='｜',lookup58=True)


def _explicit(goal, sources, output):
    """Compile only a fully consumed, ordered, single-record-per-file request."""
    if (type(goal) is not str or not 1 <= len(goal) <= 1600 or not _files(sources)
            or type(output) is not str or (output and (not _path(output) or
                _fold(output).replace("\\", "/") in {_fold(s).replace("\\", "/") for s in sources}))
            or any(not c.isprintable() and c not in "\t\r\n" for c in goal)):
        return None
    files = sources + ([output] if output else [])
    parts, quoted = _tokenize(goal.strip().replace("\r\n", "\n").replace("\r", "\n"), files)
    if parts and not parts[-1].strip():
        parts.pop()
    seen = set()
    # A fully specified row and separator can also be given in two clauses.
    # Keep the caller's ordering and exact-record renderer, including ambiguity
    # handling and revalidation against the approved source hashes.
    expanded=[]
    for i,part in enumerate(parts):
        layout=re.fullmatch(r'每行(?:按|按顺序|依次)?([\w -]+(?:、[\w -]+){1,11})(?:列出|输出|排列)',part.strip())
        if layout and i+1<len(parts):
            separator=re.fullmatch(r'(?:用|以)(竖线|竖杠|半角逗号|中文逗号|顿号|制表符)(?:分隔|隔开)',parts[i+1].strip())
            if separator:
                fields=[s.strip() for s in layout[1].split('、')]
                sep={'竖线':'|','竖杠':'|','半角逗号':',','中文逗号':'，','顿号':'、','制表符':'\t'}[separator[1]]
                if not _format(fields,sep) or seen:return None
                seen.update(('format','one'))
                parts[i+1]=''
                continue
        if part or not expanded:expanded.append(part)
    parts=expanded
    for part in _clauses(parts):
        match = re.fullmatch(_FORMAT, part, re.I) or _USING_TEMPLATE.fullmatch(part)
        if match:
            choice = _template(match[1], quoted)
            if not choice:
                return None
            fields, sep = choice
            label = "format"
        else:
            label = next((k for k, rule in _PATTERNS.items() if re.fullmatch(rule, part, re.I)), None)
            if not label:
                return None
            if label == "ordered_source":
                if "order" in seen:
                    return None
                seen.add("order")
                label = "source"
            if label in ("source", "target"):
                mentioned = [files[int(i)] for i in re.findall(_FILE, part)]
                if label == "source":
                    if len(mentioned) != len(sources) or set(mentioned) != set(sources):
                        return None
                    ordered = mentioned
                elif not output or mentioned != [output]:
                    return None
        if label in seen:
            return None
        seen.add(label)
    if not {"source", "order", "one", "format"} <= seen:
        return None
    if ("target" in seen) != bool(output) or ("chat" in seen and output):
        return None
    return {"sources": ordered, "fields": fields, "separator": sep}


def record_key(raw):
    """Read the label preceding the colon using the supported Markdown forms."""
    key = re.sub(r"^[-*] +", "", raw).strip()
    return key[2:-2] if key.startswith("**") and key.endswith("**") else key


def _records(name, text, fields, sep, unsafe, *, lookup=False, table=False):
    if type(text) is not str or not text.strip() or len(text) > 16384:
        raise Missing(f"请提供「{name}」的完整单条记录。")
    lines = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    found = {k: {} for k in fields}
    labels, positions = {}, {}
    for n, line in enumerate(lines, 1):
        where = f"「{name}」第{n}行"
        try:
            blocked = bool(unsafe(line))
        except Exception:
            raise Missing(where + "未通过安全检查，请核对原文。") from None
        if blocked or any(not c.isprintable() and c != "\t" for c in line):
            raise Missing(where + "包含不可信指令或不可见字符，请核对原文。")
        if not line.strip():
            continue
        pair = re.split(r"[:：]", line.strip(), maxsplit=1)
        key = record_key(pair[0])
        if len(pair) != 2 or not _field(key):
            raise Missing(where + "不是清晰的单行字段，请使用字段名和冒号分隔原值。")
        value = pair[1].strip()
        identity = _fold(key)
        expected = next((k for k in fields if _fold(k) == identity), None)
        if identity in labels and (labels[identity] != key or not (expected or lookup)):
            raise Missing(where + "有重复或相近的字段名，请先确认原件只有一条记录。")
        labels[identity] = key
        positions.setdefault(key, []).append(n)
        if expected and expected != key:
            if lookup and expected.isascii() and key.isascii() and key.lower()==expected.lower():
                key=expected
            else:
                raise Missing(where + f"的字段名与「{expected}」不完全一致，请核对。")
        hint = f"的「{key}」" if key in found else ""
        # A time is a scalar. Other internal colons could conceal a second field.
        body = re.sub(r"(?<!\d)(?:[01]?\d|2[0-3])[:：][0-5]\d(?:[:：][0-5]\d)?(?!\d)", "", value)
        if (not value or "\t" in value or re.search(r"[:：]", body)
                or (not table and _fold(sep.strip(" ") or "\t") in _fold(value))):
            raise Missing(where + hint + "为空或含额外分隔符，请提供独立的原值。")
        if key in found:
            found[key][n] = value
    for field in fields:
        if not found[field]:
            raise Missing(f"「{name}」缺少「{field}」，请补齐该字段。")
    requested = {_fold(f) for f in fields}
    unused = any(len(nums)>1 and _fold(key) not in requested for key,nums in positions.items())
    if unused:
        from record60 import eligible
        conflict = eligible(positions, fields)
        if conflict is None:
            raise Missing(f"「{name}」有多处冲突，请先整理出明确的单条记录。")
        return found, conflict
    return found, None


def render(spec, docs, unsafe, choices=None, *, confirmed=None):
    """Return text and physical source line numbers. No raw text is stored in proof."""
    lookup=type(spec) is dict and spec.get('lookup58') is True
    single=lookup and spec.get('single59') is True
    selected=lookup and not single and spec.get('selected62') is True
    compare=lookup and not single and not selected and spec.get('compare64') in ('zh','en')
    multi=lookup and not single and not selected and not compare and spec.get('compare65') in ('zh','en')
    keys={'sources','fields','separator'}
    match=type(spec) is dict and not lookup and spec.get('agreement') is True
    if match:
        if (set(spec)!=keys|{'agreement'} or spec['separator']!='|' or choices not in (None,{})
                or confirmed is not None):
            raise Missing("一致性核对不能替换候选行或更改规则。")
        keys.add('agreement')
    raw=type(spec) is dict and not lookup and spec.get('raw_fields') is True
    if raw:keys.add('raw_fields')
    if lookup:keys.add('lookup58')
    if single:keys.add('single59')
    if selected:keys.add('selected62')
    if compare:keys.add('compare64')
    if multi:keys.add('compare65')
    if (compare or multi) and spec.get('report66') is True:keys.add('report66')
    if 'report66' in keys and spec.get('table77') is True:keys.add('table77')
    if (type(spec) is not dict or set(spec) != keys or (lookup and spec['separator']!='｜')
            or not _files(spec["sources"],minimum=1 if selected or raw else 2) or not (
                type(spec['fields']) is list and len(spec['fields'])==1 and _field(spec['fields'][0])
                if single or compare or match else _format(spec["fields"], spec["separator"],minimum=1 if selected or raw else 2))
            or ((selected or multi) and len(spec['fields'])>6)):
        raise Missing("提取计划无效，请重新确认文件、列和分隔符。")
    names, fields, sep = spec["sources"], spec["fields"], spec["separator"]
    if type(docs) is not dict or not callable(unsafe):
        raise Missing("请提供完整原件和安全检查。")
    for name in names:
        if name not in docs:
            raise Missing(f"缺少原件「{name}」，请重新提供该文件。")
    if len(docs) != len(names):
        raise Missing("原件范围与批准的文件不一致，请重新确认。")
    # Validate every line in every input before offering a narrow exception.
    # Only the Markdown renderer encodes column separators inside literal values.
    parsed = [_records(name, docs[name], fields, sep, unsafe, lookup=lookup,
                       table='table77' in keys) for name in names]
    records = [record for record, _ in parsed]
    if match:
        # Compare exact source strings, never normalized identifiers or model output.
        values,proof=[],[]
        for name,record in zip(names,records):
            candidates=record[fields[0]]
            if len(candidates)!=1:
                raise Missing(f"「{name}」的「{fields[0]}」重复，不能选择其中一项作为一致依据。")
            line,value=next(iter(candidates.items()))
            proof.append(dict(source=name,lines=[line]))
            values.append(value)
        if len(set(values))!=1:
            positions='、'.join(f"第{i}份第{p['lines'][0]}行" for i,p in enumerate(proof,1))
            raise Missing(f"「{fields[0]}」不一致。{positions}（{'、'.join(names)}）。")
        return values[0],proof
    conflicts = [(i, conflict) for i, (_, conflict) in enumerate(parsed, 1) if conflict]
    choices = {} if choices is None else choices
    if type(choices) is not dict:
        raise Missing("请按输出行、列指定候选原文行号。")
    if conflicts:
        if (not lookup or len(conflicts)!=1 or choices
                or any(len(values)!=1 for record in records for values in record.values())):
            raise Missing("存在多处冲突，请先整理出明确的单条记录。")
        row, (label, lines) = conflicts[0]
        if confirmed is None:
            raise RecordBoundary(row, names[row-1], label, lines)
        if type(confirmed) is not int or confirmed!=row:
            raise Missing("需要确认的文件已变化，请重新核对。")
    elif confirmed is not None:
        raise Missing("没有需要确认的单条记录。")
    for pos, line in choices.items():
        if (type(pos) is not tuple or len(pos) != 2 or not all(type(i) is int for i in pos)
                or not 1 <= pos[0] <= len(names) or not 1 <= pos[1] <= len(fields) or type(line) is not int):
            raise Missing("选择位置无效，请使用从 1 开始的输出行、列和原文行号。")
        r, c = pos
        candidates = records[r-1][fields[c-1]]
        if len(candidates) < 2 or line not in candidates:
            raise Missing(f"「{names[r-1]}」的「{fields[c-1]}」没有这项候选，请重新核对行号。")
    rows, proof, compared = [], [], []
    for r, (name, record) in enumerate(zip(names, records), 1):
        line_numbers, values = [], []
        for c, field in enumerate(fields, 1):
            candidates = record[field]
            if len(candidates) > 1 and (r, c) not in choices:
                raise Ambiguous(name, field, r, c, candidates)
            line = choices.get((r, c), next(iter(candidates)))
            values.append(candidates[line])
            line_numbers.append(line)
        if compare or multi:
            compared.append(values)
        include_name=single or compare or multi or (selected and len(names)>1)
        rows.append(sep.join(([name] if include_name else [])+values))
        proof.append({"source": name, "lines": line_numbers})
        if r==confirmed:
            proof[-1]['record60']=dict(field=label,lines=lines)
    if compare or multi:
        # Compare each column's raw values, never rendered lines or other columns.
        if spec.get('table77'):
            import table77
            return table77.render(spec, compared), proof
        zh=spec['compare65' if multi else 'compare64']=='zh'
        verdicts=[]
        for label,column in zip(fields,zip(*compared)):
            same=all(value==column[0] for value in column[1:])
            verdict=('一致' if same else '不一致') if zh else ('Match' if same else 'Mismatch')
            verdicts.append(label+('：' if zh else ': ')+verdict if multi else verdict)
        rows.insert(0,sep.join(verdicts))
    return "\n".join(rows), proof
