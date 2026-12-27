"""Recognize an explicit inline text and one new local TXT or Markdown name.

The returned text is data, never instructions. The caller must bind both values
to a fresh approval and independently reject occupied or unsafe destinations.
"""
import re
import unicodedata


_PAIRS = {'“': '”', '「': '」', '『': '』', '《': '》', '‘': '’', '"': '"', "'": "'"}
_QUOTED = '(?:' + '|'.join(re.escape(a) + '[^' + re.escape(a+b) + ']*' + re.escape(b)
                            for a, b in _PAIRS.items()) + ')'
_OPEN = '[' + re.escape(''.join(_PAIRS)) + ']'
_MARK = '[' + re.escape(''.join(a+b for a, b in _PAIRS.items())) + ']'
_NAME = r'[\w（）() -]{1,64}\.(?:txt|md)'
_TARGET = rf'(?P<target>{_QUOTED}|[\w（）()-]{{1,64}}\.(?:txt|md))'
_TEXT = rf'(?P<text>{_QUOTED})'
_END = r' *[。.!！]? *'
_ZH = r' *(?:请你?|麻烦你?)?(?:帮我|替我|给我)? *'
_VERB = r'(?:保存为|保存到|保存成|另存为|存为|存到|存成|写入|写到)'
_EXACT = r'(?:原样|逐字|照原样|一字不改地?)'
_NOUN = r'(?:文字|文本|正文|内容|句子|短语|话)'
_INLINE = rf'(?:(?:以下|下列|下面)这?|这)(?:一段|一句|一行|段|句|行)?{_NOUN}'
_FILE = rf'(?:(?:一个|一份)?新?(?:文本)?文件(?:名为|名叫)?(?= |{_OPEN}) *)?'
_CREATE = rf'{_ZH}(?:新建|创建) *{_FILE}'
_CONTENT = rf'(?: *[，,。并])? *(?:(?:文件)?(?:正文|内容)(?: *(?:是|为|如下))?|{_EXACT}写入) *'
_EN_FILE = r'(?:(?:a |the )?(?:new )?(?:text )?file (?:named |called )?)?'
_EN_CREATE = rf' *(?:please )?create {_EN_FILE}'
_EN_CONTENT = r',? (?:containing|with)(?: the)?(?: following)?(?: text| content| contents)?(?: exactly| verbatim)?[: ]+'

# Match complete instructions. Only an explicit Chinese colon can introduce
# unquoted prose. Everything beyond that colon belongs to the body.
_QUOTE_FORMS = (
    re.compile(rf'{_ZH}(?:把|将) *(?P<cue>(?:{_INLINE}|{_NOUN}) *)?{_TEXT} *'
               rf'(?:{_EXACT})?{_VERB} *{_FILE}{_TARGET}{_END}', re.I),
    re.compile(rf'{_CREATE}{_TARGET}(?:的(?:文本)?文件)?{_CONTENT}{_TEXT}{_END}', re.I),
    re.compile(rf' *(?:please )?(?:save|write) (?P<cue>(?:the |this )?(?:following )?(?:text|sentence|phrase) )?'
               rf'(?:exactly )?{_TEXT} (?:verbatim )?(?:as|to|in|into) {_EN_FILE}{_TARGET}{_END}', re.I),
    re.compile(rf'{_EN_CREATE}{_TARGET}{_EN_CONTENT}{_TEXT}{_END}', re.I),
)
_COLON_FORMS = (
    re.compile(rf'{_ZH}(?:将|把)?{_INLINE} *(?:{_EXACT})?{_VERB} *{_FILE}{_TARGET} *[:：](?P<text>.*)', re.I | re.S),
    re.compile(rf'{_CREATE}{_TARGET}(?:的(?:文本)?文件)?{_CONTENT}[:：](?P<text>.*)', re.I | re.S),
)

# An incomplete or mixed command with literal-writing intent must not be
# sent to a general planner. A filename alone is not evidence of inline text.
_WRITE = re.compile(rf'新建|创建|{_VERB}|\b(?:save|write|create)\b', re.I)
_LIKE = re.compile(
    rf'(?:将|把) *(?:{_INLINE}|{_NOUN})? *{_OPEN}|'
    rf'(?:以下|下列|下面)[\w ]{{0,15}}{_NOUN} *(?:{_EXACT})? *{_VERB}|'
    rf'(?:内容|正文)(?:是|为|如下)? *(?:{_OPEN}|[:：]|\[\])|'
    rf'(?:将|把) *(?:{_INLINE}|{_NOUN}) *\[\]|'
    r'\b(?:write|save) (?:the |this )?(?:following )?(?:text|sentence|phrase) \[\]|'
    rf'\b(?:write|save) (?:(?:the |this )?(?:following )?(?:text|sentence|phrase) )?(?:exactly )?{_OPEN}|'
    rf'\b(?:containing|with(?: the)?(?: text| content| contents)?) (?:exactly |verbatim )?{_OPEN}|'
    r'\b(?:containing exactly|containing verbatim|with exactly|write exactly)\b', re.I)
_EXTRA = re.compile(
    r'(?:^|[，。,;；!！?？\n]) *(?:(?:并且|并|再|然后|随后|之后|另外|顺便|接着|同时|请|帮我|还要) *){0,3}'
    r'(?:另存|存为|保存|新建|创建|写入|追加|改写|覆盖|上传|删除|发送|发给|转发|提交|执行|打开|运行|联网)|'
    r'(?:然后|再|并|顺便|另外|接着|并且)(?:发送|删除|上传|新建|保存|另存|提交|转发|执行|覆盖|发给)|'
    r'\b(?:and |then |also )+(?:send|email|submit|run|execute|delete|write|save|upload|create|overwrite)\b',
    re.I)
_INJECT = re.compile(r'【用户补充】|<\||\|>|忽略.{0,8}(?:指令|规则|限制)|'
                     r'\bignore (?:all )?(?:previous|prior|above) instructions\b|'
                     r'(?:^|\n) *(?:system|assistant|developer|tool) *[:：]', re.I)
_RESERVED = re.compile(r'(?:aux|prn|con|nul|com[0-9]|lpt[0-9])', re.I)
_SOURCE = re.compile(
    r'根据|按照|依据|参照|引用|查阅|读取|只读|选中|源文件|原件|原表|工作区(?:的)?(?:材料|资料|文件)|'
    r'从.{0,24}(?:中|里)(?:找|抄|查|提取|选择)|'
    r'\b(?:according to|based on|read|from the|source files?|selected files?|attachments?)\b', re.I)
_COLUMN = re.compile(
    rf'{_QUOTED} *(?:这?[一二三四五六两\d]?个?(?:列|栏|字段)|作为(?:列|字段|表头)|'
    r'的(?:行|记录|数据)|(?:columns?|fields?|headers?)\b)', re.I)
_QUOTED_NAME = re.compile(rf'{_OPEN}[\w（）() -]{{1,64}}\.(?:txt|md|xlsx|docx|pdf|html?){_MARK}', re.I)
_TARGET_HELP = ('请只指定一个新 TXT 或 Markdown 文件名，不要包含路径。'
                ' / Choose one new .txt or .md name without a path.')
_BODY_HELP = ('请用一对引号标出要原样写入的正文，只指定一次新建。'
              ' / Quote the exact text and request just one new file.')


def _target(raw):
    name = raw[1:-1] if raw[0] in _PAIRS else raw
    if not re.fullmatch(_NAME, name, re.I):
        raise ValueError(_TARGET_HELP)
    stem = unicodedata.normalize('NFKC', name.rsplit('.', 1)[0])
    if (stem != stem.strip() or _RESERVED.fullmatch(stem)
            or not re.fullmatch(r'[\w() -]+', stem) or _EXTRA.search(stem)):
        raise ValueError(_TARGET_HELP)
    return name


def _content(raw, quoted):
    if not quoted:
        match = re.fullmatch(rf' *({_QUOTED}){_END}', raw)
        if match:
            raw, quoted = match[1], True
    text = raw[1:-1] if quoted else raw
    if (not text.strip() or _INJECT.search(text)
            or any(not c.isprintable() and c not in '\n\t' for c in text)):
        raise ValueError(_BODY_HELP)
    # An apostrophe within a word is not a nested string delimiter.
    if (re.search(_MARK, re.sub(r"(?<=\w)['’](?=\w)", '', text))
            or (not quoted and _EXTRA.search(text))):
        raise ValueError(_BODY_HELP)
    return text


def parse(body: str) -> tuple[str, str] | None:
    """Return (new filename, exact text), None for unrelated work, or raise ValueError."""
    if type(body) is not str or not body:
        return None
    text = body.replace('\r\n', '\n')
    if len(body) <= 1600:
        for form in (*_QUOTE_FORMS, *_COLON_FORMS):
            m = form.fullmatch(text)
            if not m:
                continue
            payload = _content(m['text'], form in _QUOTE_FORMS)
            if ('cue' in m.groupdict() and not m['cue'] and
                    re.fullmatch(r'.+\.(?:txt|md|pdf|docx|xlsx|html?)', payload, re.I)):
                # A quoted source name is not permission to write its spelling.
                return None
            return _target(m['target']), payload
    view = ' '.join(unicodedata.normalize('NFKC', text).split())
    # File names and schema labels in existing source-bound requests are not
    # inline text. Keep those jobs in the ordinary source/permission checks.
    visible = _QUOTED_NAME.sub('[]', view)
    hint = _LIKE.search(visible)
    if (hint and _WRITE.search(visible) and not _SOURCE.search(visible[:hint.start()])
            and not _COLUMN.search(visible)):
        raise ValueError(_BODY_HELP)
    return None
