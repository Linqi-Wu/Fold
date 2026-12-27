"""Classify an explicit per-source lookup without reading or guessing source data.

The caller supplies the approved attachment count and must bind the returned labels
to the original records. This grammar grants no actions and does not produce text.
"""
import re
import unicodedata


class Unclear(ValueError):
    """The requested lookup needs a user decision before matching any values."""


_ZH_DOC = r"(?:文件|材料|附件|文档|资料|文本|记录|原件|报告|表单|清单|单据|账单|合同|订单)"
_EN_DOC = r"(?:files?|documents?|attachments?|sources?|records?|texts?|reports?|receipts?|invoices?|contracts?|forms?|notes?)"
_NUMBERS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
_NUMBERS.update({w: i for i, w in enumerate("零一二三四五六七八九十")})
_NUMBERS.update({"两": 2, "both": 2})
_ZH_N = r"[0-9]{1,2}|[零一二两三四五六七八九十]"
_EN_N = r"[0-9]{1,2}|zero|one|two|both|three|four|five|six|seven|eight|nine|ten"
_ZH_CONTEXT = re.compile(
    rf"^(?:在|从|根据|依据|对照)?(?:这|那|上述|所选|给定的|所附的)?(?P<n>{_ZH_N}|几|些)?"
    rf"(?:份|个|篇|张)?{_ZH_DOC}(?:(?:里|中|内|当中)[,，]?|[,，])\s*")
_EN_CONTEXT = re.compile(
    rf"^(?:in|from|across|based on|according to) (?:(?:these|the|those|all|my|selected) )?"
    rf"(?:({_EN_N}) )?{_EN_DOC},\s*", re.I)

# Reject an operation even when its words could syntactically look like a field.
# A label may contain a date or contact field name but not a temporal filter.
_ZH_OUTSIDE = re.compile(
    r"计算|总计|合计|汇总|统计|一共|加总|求和|平均|最多|最少|最早|最晚|最大|最小|差额|相差|"
    r"比较|对比|区别|差异|异同|一样|相似|总和|均值|相同|不同|一致|匹配|交集|并集|合并|去重|计数|几条|有多少|数量之和|"
    r"修改|改为|改成|改写|翻译|概括|简写|缩写|总结|推断|推测|补齐|补全|转换|"
    r"今天|今日|昨天|昨日|明天|本[周月年]|上[周月]|下[周月]|最新|最近|当前|现任|截至|截止|"
    r"此前|之后|之前|期间|过去|近[一二三四五六七八九十\d]|(?:\d{2,4}|[一二三四五六七八九十\d])[年月日天]|"
    r"如果|若有|只[要看取列写显给保读]|仅[看取列写显给保读]|只含|只选|仅限|排除|除去|除了|除外|"
    r"满足|符合|过滤|筛选|大于|小于|超过|不少于|高于|低于|倒序|排序|升序|降序|顺序|第[一二三四五六\d]|"
    r"最后|开头|结尾|末尾|末[几位一二三四五六\d]|前[几位一二三四五六\d]|后[几位一二三四五六\d]|"
    r"隐去|脱敏|打码|遮挡|掩码|隐藏|匿名|保密|遮盖|省略|格式|表格|模板|每行|一行|分隔|换行|标题|"
    r"写入|创建|新建|生成|另存|保存|复制|删除|上传|发送|分享|发给|转发|提交|通知|导出|打印|"
    r"执行|打开|忽略|联网|搜索|并且|然后|同时|顺便|另外|寄出|发邮件|输出|不要|禁止|不能|能否|是否|哪些人")
_EN_OUTSIDE = re.compile(
    r"\b(?:calculate|compute|sum|total|average|mean|aggregate|count|compare|contrast|combine|merge|"
    r"difference|distinct|unique|same|different|common|minimum|maximum|least|most|how many|how much|"
    r"rewrite|rephrase|translate|summari[sz]e|summary|abbreviate|guess|infer|convert|normalize|"
    r"today|yesterday|tomorrow|newest|latest|earliest|most recent|recent|current|currently|now|"
    r"last|first|next|after|before|since|until|during|between|as of|(?:19|20)[0-9]{2}|"
    r"only|except|exclude|excluding|unless|without|if|where|filter|matching|chosen|"
    r"sort|sorted|order|ordered|rank|top|bottom|ascending|descending|group by|grouped|alphabetically|"
    r"redact|redacted|mask|masked|hide|hidden|anonymous|anonymi[sz]e|initials|obscure|omit|"
    r"format|formatted|template|table|csv|json|xml|yaml|markdown|bullet|lines?|rows?|delimiter|"
    r"create|save|store as|export|write|append|upload|delete|remove|print|share|send|forward|"
    r"notify|post|submit|ignore|open|execute|run|search|then|also|instead|never|not|do not|"
    r"email (?:it|them|me|this|to)|text (?:it|them|me|this|to))\b", re.I | re.ASCII)

_ZH_ACTION = (r"^(?:请问|请|麻烦你?|帮我|我想知道)?(?:帮我)?"
              r"(?P<separate>分别|逐一|逐份|逐个|依次)?"
              r"(?:列出|列一下|给出|告诉我|指出|显示|展示|提取|写出|提供|说明|查一下)?")
_ZH_END = r"(?P<separate>分别|各自|各)?(?:是|为)(?:谁|什么|哪位|哪一个|哪个|多少|哪些)$"
_ZH_UNIT = r"[个份处家篇台张位座间项所条栋名种]"
_EN_ASK = re.compile(
    r"^(?:please )?(?:(?:who|what|which) (?:is|are)|(?:list|show|give|tell|provide|display|identify|"
    r"extract|find|state)(?: me)?) (.+)$", re.I)
_QUOTES = {"「": "」", "“": "”", '"': '"', "'": "'", "‘": "’"}
_QUOTED = re.compile("|".join(re.escape(a) + "[^" + re.escape(a + b) + "]+" + re.escape(b)
                              for a, b in _QUOTES.items()))
_DECLARATION = re.compile(
    r"^(?:(?P<readonly>只读|read only|read-only)|(?P<order>按文件顺序|按附件顺序|in file order))"
    r"\s*(?:[，,。:：;；]|\.(?=\s))\s*", re.I)


def _agrees(value, count):
    if value and value not in ("几", "些"):
        stated = int(value) if value.isascii() and value.isdigit() else _NUMBERS[value.casefold()]
        if stated != count:
            raise Unclear(f"问题中指定了 {stated} 份，实际选择了 {count} 份。请确认要对照的范围。")


def _label(raw):
    value = raw.strip()
    quoted = value and value[0] in _QUOTES and value.endswith(_QUOTES[value[0]])
    if quoted:
        value = value[1:-1]
    if not re.fullmatch(r"[A-Za-z\u3400-\u9fff][\w -]{0,39}", value) or value.strip() != value:
        return None
    if quoted:
        return value
    if re.search(r"^(?:请|另|并|再|按|且|先|只|仅)|的|各自|分别|对应|每个|每份|列出|告诉我|给出|是什么|是谁|以及|和|与|或者|还是|"
                 r"\b(?:and|or|each|every|per|the|its|their|is|are|in|at|for|from|with|who|what|"
                 r"which|as|using|that|when|by|list|show|give|tell|please|this|it|them|selected)\b", value, re.I):
        return None
    return value


def _columns(subject, body, english, *, minimum=2):
    # A conjunction inside an explicitly delimited field is data, not a split.
    quoted = {}
    def protect(match):
        marker = f"\x00{len(quoted)}\x00"
        quoted[marker] = match[0]
        return marker
    body = _QUOTED.sub(protect, body)
    if re.search(r"(?:或者|还是|或|/|\bor\b)", body, re.I):
        raise Unclear("请确认要列出的字段，多个字段请用顿号或 and 连接。")
    if english:
        parts = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", body, flags=re.I)
        parts = [re.sub(r"^(?:the|their|its) (?:corresponding )?", "", p, flags=re.I) for p in parts]
        doc = _EN_DOC
    else:
        parts = re.split(r"\s*(?:[、，,](?:以及|和|与)?|以及|和|与|及)\s*", body)
        parts = [re.sub(r"^(?:对应的|原文中的|记录的|标注的)", "", p) for p in parts]
        if re.search("和|与|及", body) and any(re.fullmatch(r"[\u3400-\u9fff]", p) for p in parts):
            raise Unclear("字段中可能含有连接词，请给每个字段加上引号。")
        doc = _ZH_DOC
    key = _label(subject)
    values = [_label(quoted.get(p, p)) for p in parts]
    if not key or not all(values):
        return None
    if not re.fullmatch(doc, key, re.I):
        values.insert(0, key)
    if len({unicodedata.normalize("NFKC", v).casefold() for v in values}) != len(values):
        raise Unclear("字段名重复或过于相似，请确认每一列要使用的原文字段。")
    return values if minimum <= len(values) <= 6 else None


def document_columns(body, english):
    """Parse a list of requested labels. Scope is already bound by the caller."""
    return _columns("file" if english else "文件", body, english, minimum=1)


def outside(text):
    return bool(_ZH_OUTSIDE.search(text) or _EN_OUTSIDE.search(text))


def _chinese(text, count):
    text = re.sub(r"^(?:请问|请|麻烦你?)\s*[,，]?\s*", "", text)
    context = _ZH_CONTEXT.match(text)
    if context:
        text = text[context.end():]
    action = re.match(_ZH_ACTION, text)
    text = text[action.end():]
    ending = re.search(_ZH_END, text)
    if ending:
        text = text[:ending.start()]
    # Do not split the first occurrence of 中 in an arbitrary name such as 中心.
    text = re.sub(rf"({_ZH_DOC})(?:中|里|内)(?:(?:记录|注明|写明|提到)?的)?", r"\1的", text, count=1)
    match = re.fullmatch(r"(?:对于|针对)?([^的，,]+?)(各自|分别|各)?(的|，|,)\s*(.+)", text)
    if not match:
        return None
    head, marker, delimiter, body = match.groups()
    if delimiter != "的":
        ask = re.match(_ZH_ACTION, body)
        body = body[ask.end():]
    scope = re.fullmatch(rf"(?:每一?|各){_ZH_UNIT}?(.+)", head)
    stated = None
    if scope:
        subject = scope[1]
    else:
        separate = marker or action["separate"] or (ending and ending["separate"])
        if not separate:
            return None
        scope = re.fullmatch(rf"(?:这|那|上述|所选)?(?P<n>{_ZH_N}|几|些)?{_ZH_UNIT}?(?P<word>.+)", head)
        if not scope:
            return None
        subject, stated = scope["word"], scope["n"]
    if context:
        _agrees(context["n"], count)
    _agrees(stated, count)
    return _columns(subject, body, False)


def _english(text, count):
    text = re.sub("^please ", "", text, flags=re.I)
    context = _EN_CONTEXT.match(text)
    if context:
        text = text[context.end():]
    prefix = re.fullmatch(r"(?:for|in|from|at) ((?:each|every) [^,]+),\s*(.+)", text, re.I)
    if prefix:
        scope, question = prefix.groups()
        ask = _EN_ASK.fullmatch(question)
        if not ask:
            return None
        body = ask[1]
    else:
        ask = _EN_ASK.fullmatch(text)
        if not ask:
            return None
        suffix = re.fullmatch(r"(.+?) (?:for|in|of|at|from) ((?:each|every) .+)", ask[1], re.I)
        possessive = re.fullmatch(r"((?:each|every) [^,]+?)['’]s (.+)", ask[1], re.I)
        if suffix:
            body, scope = suffix.groups()
        elif possessive:
            scope, body = possessive.groups()
        else:
            return None
    scoped = re.fullmatch(rf"(?:each|every) (?:of (?:the |these )?(?:({_EN_N}) )?)?(.+)", scope, re.I)
    if not scoped:
        return None
    if context:
        _agrees(context[1], count)
    _agrees(scoped[1], count)
    return _columns(scoped[2], body, True)


def parse(instruction, count):
    """Return ordered source labels, None outside the grammar, or Unclear for a conflict."""
    if (type(count) is not int or not 2 <= count <= 6 or type(instruction) is not str
            or not 1 <= len(instruction) <= 480 or not all(c.isprintable() for c in instruction)):
        return None
    text = instruction.strip()
    declarations = set()
    while match := _DECLARATION.match(text):
        if match.lastgroup in declarations:
            return None
        declarations.add(match.lastgroup)
        text = text[match.end():]
    text = re.sub(r"[?？。.!！]$", "", text).strip()
    if (not text or re.search(r"[。！？!?;；:：.<>|｜]", text)
            or outside(text)):
        return None
    text = re.sub(" +", " ", text)
    return _english(text, count) if text[0].isascii() else _chinese(text, count)
