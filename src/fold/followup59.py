"""Recognize one field only after the caller has verified explicit source reuse.

These pure functions cannot establish approval, freshness or conversation identity.
They neither fetch documents nor consult chat history.
"""
import re
import unicodedata


def _identities(names):
    if type(names) is not list or not 2 <= len(names) <= 6:
        raise ValueError("请从已核实的原件中保留 2 至 6 份。")
    seen = set()
    for name in names:
        if type(name) is not str or not 1 <= len(name) <= 160 or not name.isprintable():
            raise ValueError("来源名称无效，请重新选择原件。")
        key = unicodedata.normalize("NFKC", name).replace("\\", "/").casefold()
        if (re.search(r'[:*?"<>|]', key) or any(not p or p.strip(" .") != p for p in key.split("/"))
                or key in seen):
            raise ValueError("来源名称无效或重复，请重新确认原件。")
        seen.add(key)


def validate_selection(previous: list[str], selected: list[str]) -> None:
    """Validate removal-only edits. Compare original spellings, even on Windows."""
    _identities(previous)
    _identities(selected)
    remaining = iter(previous)
    if any(name not in remaining for name in selected):
        raise ValueError("只可从已核实的来源中移除文件，不能添加、更换或调整顺序。")


_COUNTS = {word: n for n, word in enumerate("zero one two three four five six seven eight nine ten".split())}
_COUNTS.update({word: n for n, word in enumerate("零一二三四五六七八九十")})
_COUNTS.update({"两": 2, "both": 2})
_CN_DOC = r"(?:材料|资料|文件|附件|文档|记录|原件|文本)"
_CN_NUMBER = r"[0-9]{1,2}|[零一二两三四五六七八九十]|几"
_CN_SCOPE = re.compile(
    r"^(?:(?P<prior>刚才|刚刚|方才|上面|前面|上轮|上一轮|之前|上述)(?:选中|选择|读取)?的?)?"
    rf"(?:(?:这|那)?(?P<n>{_CN_NUMBER})(?:份|个|篇){_CN_DOC}?|"
    rf"(?:这些|那些|所选|选中的){_CN_DOC}|(?:每|各)(?:个|份){_CN_DOC}?|"
    rf"(?P<plain>{_CN_DOC}))"
    r"(?:(?:里|中|内)(?:(?:各自|分别)?的|[,，]\s*)?|(?:各自|分别)?(?:的|[,，]\s*))")
_CN_END = re.compile(r"(?:分别|各自|各)?(?:呢|(?:是|为)(?:什么|多少|谁|哪位|哪个|哪些))$")
_EN_NUMBER = r"[0-9]{1,2}|zero|one|two|three|four|five|six|seven|eight|nine|ten"
_EN_SCOPE = (
    r"(?:(?:each|every) (?:file|document|attachment|record|source)|"
    r"(?:each of )?(?:(?:(?:these|those|the)(?: same| previous| selected)? )?"
    rf"(?P<n>{_EN_NUMBER}|both) |(?:these|those|the same|the previous|the selected) )"
    r"(?:files|documents|attachments|records|sources))")
_EN_PRE = re.compile(rf"^(?:for|in|from) {_EN_SCOPE},\s*", re.I)
_EN_POST = re.compile(rf" (?:for|in|from|of) {_EN_SCOPE}$", re.I)
_EN_ASK = re.compile(r"^(?:please )?(?:(?:what|how) about|what (?:is|are)|who (?:is|are)|"
                     r"(?:who|what)['’]s|and) (?:the |their )?", re.I)
_QUOTE = {"「": "」", "“": "”", '"': '"', "‘": "’", "'": "'"}

# These qualifiers change scope or require other operations. A grammatically
# valid noun phrase alone cannot authorize them, even if it is in quotes.
_CN_OTHER = re.compile(
    r"的|每份|各自|分别|接着|再[看查问给把将]|然后|顺便|另外|还有|以及|或者|还是|"
    r"上次|刚才|之前|上轮|那几|这几|那份|这份|上面|前面|原来|快照|历史|对话|回答|记得|当时|草稿|"
    r"最新|现在|当前|今天|昨天|明天|今日|昨日|明日|最近|最早|最晚|本周|上周|截至|截止|\d+[年月日]|"
    r"全部|所有|其他|其它|别的|另一|新增|新加|额外|其中|第[一二三四五六七八九\d]|"
    r"附件|文件|材料|文档|原件|来源|目录|工作区|删除|覆盖|修改|上传|下载|发送|发给|转发|提交|"
    r"写入|新建|创建|复制|保存|导出|打开|生成|执行|搜索|忽略|输出|导入|共享|"
    r"排序|顺序|升序|降序|按.*排|格式|分隔|表格|每行|筛选|排除|除外|只看|只要|仅限|只保留|只显示|"
    r"脱敏|打码|遮挡|隐藏|匿名|缩写|改写|翻译|补全|提取|汇总|计算|总计|合计|求和|平均|最大|最小|"
    r"比较|对比|统计|匹配|相同|不同|去重|有多少|多少个|前[几\d一二三四五六]|[后末][几\d一二三四五六]|"
    r"是否|能否|如果|需要|改成|改为|呢|是什么|请|^按|^只|^仅|^再|^还|^将|^把|"
    r"^(?:这|那)?(?:几|[零一二两三四五六七八九十\d]+)(?:个|份|篇)|^(?:你|我|他|它|这些|那些|结果|情况)$")
_EN_OTHER = re.compile(
    r"\b(?:and|or|also|plus|what|how|who|where|which|when|why|if|then|the|their|its|they|them|it|"
    r"from|in|on|at|for|with|to|as|by|per|using|each|every|previous|prior|earlier|old|original|current|new|"
    r"latest|last|first|second|third|recent|next|today|yesterday|tomorrow|before|after|since|until|"
    r"history|snapshot|answer|reply|draft|remember|another|other|both|all|selected|those|these|"
    r"files?|documents?|attachments?|sources?|workspace|chat|read|search|open|ignore|execute|save|"
    r"copy|send|post|share|delete|remove|upload|create|write|overwrite|export|submit|update|"
    r"change|rewrite|translated?|summari[sz]e|hide|mask|masked|redact|redacted|anonymi[sz]e|only|"
    r"filter|except|excluding|sorted|sort|order by|ascending|descending|format|json|csv|markdown|table|"
    r"compare|different|same|match|unique|calculate|sum|total|average|maximum|minimum|count)\b",
    re.I | re.ASCII)


def _field(raw):
    value = raw.strip()
    quoted = value and value[0] in _QUOTE and value.endswith(_QUOTE[value[0]])
    if quoted:
        value = value[1:-1]
    if (not re.fullmatch(r"[A-Za-z\u3400-\u9fff][\w -]{0,39}", value)
            or value.strip() != value or _CN_OTHER.search(value) or _EN_OTHER.search(value)):
        return ""
    if (not quoted and re.search(r"和|与|及|或", value)) or re.search(r".{2}(?:和|与|以及|或).{2}", value):
        return ""
    return value


def _chinese(text):
    text = re.sub(r"^(?:请问|那请问|那么|请再看一下)[，,]?\s*", "", text)
    scope = _CN_SCOPE.match(text)
    if scope:
        if scope["plain"] and not scope["prior"]:
            return "", None
        text = text[scope.end():]
    ending = _CN_END.search(text)
    if not ending:
        return "", None
    label = text[:ending.start()]
    if not scope and label.startswith("那") and not label.startswith(("那份", "那些", "那个", "那几")):
        label = label[1:]
    return _field(label), scope["n"] if scope else None


def _english(text):
    prefix = _EN_PRE.match(text)
    if prefix:
        text = text[prefix.end():]
    question = _EN_ASK.match(text)
    if not question:
        return "", None
    body = text[question.end():]
    suffix = _EN_POST.search(body)
    if suffix:
        if prefix:
            return "", None
        body = body[:suffix.start()]
    scope = prefix or suffix
    return _field(body), scope["n"] if scope else None


def parse(instruction: str, count: int) -> str:
    """Return the exact single label, or '' for tasks needing a different parser."""
    if (type(count) is not int or not 2 <= count <= 6 or type(instruction) is not str
            or not 1 <= len(instruction) <= 300 or not instruction.isprintable()):
        return ""
    text = re.sub(r"[。.?？]$", "", instruction.strip()).strip()
    if not text:
        return ""
    label, stated = _english(text) if _EN_PRE.match(text) or _EN_ASK.match(text) else _chinese(text)
    if label and stated and stated != "几":
        number = int(stated) if stated.isascii() and stated.isdigit() else _COUNTS[stated.casefold()]
        if number != count:
            raise ValueError(f"问题中指定了 {number} 份，已确认的原件有 {count} 份。请核对选择范围。")
    return label
