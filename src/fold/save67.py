"""Recognize an explicit request to save the preceding verified comparison.

This grammar never selects a conversation, sources or comparison and never
authorizes a write. The caller must bind and verify them independently.
"""
import re
import unicodedata


_Z_PRIOR = r'(?:刚才|刚刚|方才|上次|上一次|上一轮|上轮|上回|上一回|上一步|上一条|上一个|最近一次|最后一次|上面)'
_Z_COMPARE = r'(?:核对|比对|对比|比较|对照|核验|核实|查对)'
_Z_REFERENCE = (
    rf'(?:{_Z_PRIOR}(?:的|那次的?|那份的?)?(?:已|已完成的?|完成的?|做的|做完的)?{_Z_COMPARE}'
    rf'|(?:刚刚?|刚才){_Z_COMPARE}(?:过|完|好)?)'
    r'(?:的)?(?:结果|结论|报告|结果报告)')
_Z_SAVE = r'(?:保存|另存|存|导出|输出|写入)'
_Z_HEAD = re.compile(
    r'^(?:请你?|麻烦你?|劳烦你?)?(?:帮我|替我|给我|帮忙)?'
    rf'(?:(?:把|将)?{_Z_REFERENCE}\s*[,，]?\s*(?:{_Z_SAVE}(?:为|到|成|至)|写入)'
    rf'|{_Z_SAVE}{_Z_REFERENCE}\s*(?:为|到|成|至))'
    r"""\s*(?:(?:一个|一份)?新?文件(?:名为|名叫)?(?=\s*[：:“「『《‘"']))?\s*[：:]?\s*""")
_E_PRIOR = r'(?:last|previous|prior|latest|most recent|above)'
_E_COMPARE = r'(?:comparison|cross[- ]check|verification|check)'
_E_ARTICLE = r'(?:(?:the|my|our|your) )?'
_E_REFERENCE = (
    rf'{_E_ARTICLE}(?:{_E_PRIOR} (?:verified )?{_E_COMPARE}(?: (?:results?|report|outcome|output))?'
    rf'|(?:results?|outcome|output) (?:of|from) {_E_ARTICLE}{_E_PRIOR} {_E_COMPARE}'
    rf'|{_E_COMPARE}(?: results?)? (?:that )?(?:we|you) just (?:ran|did|made|completed|verified))')
_E_HEAD = re.compile(
    rf'^(?:please )?(?:save|export|store|write) {_E_REFERENCE} (?:as|to|in) '
    r'(?:(?:a |the )?(?:new )?file (?:named|called) )?', re.I)

_QUOTES = {'“': '”', '「': '」', '『': '』', '《': '》', '‘': '’', '"': '"', "'": "'"}
_NAME = re.compile(r'(?P<stem>[\w（）() -]{1,64})\.(?:txt|md)', re.I)
_RESERVED = re.compile(r'con|prn|aux|nul|com[0-9]|lpt[0-9]', re.I)
_SUFFIX_ACTION = re.compile(
    r'(?:并|顺便|然后|再|另|同时|且|以及|还要)(?:将|把|给|请|直接|另|再)?'
    r'(?:发|通知|提交|删除|覆盖|替换|移除|执行|上传|转|保存|另存|写入|创建|新建|打开)|'
    r'\b(?:and|then|also) +(?:send|upload|email|delete|overwrite|submit|save|export|run)\b',
    re.I | re.ASCII)
_BAD_NAME = ('请只给一个新 TXT 或 Markdown 文件名，不含目录或其他操作。'
             ' / Specify one new .txt or .md name, without a path or another action.')
_AMBIGUOUS = ('请单独说明要保存上次核对结果，并指定一个新文件名。'
              ' / Ask to save the last comparison separately and name one new file.')
_RESTRICTED = ('请确认可读取的来源，检查请求中的限制。'
               ' / Review access restrictions before reading.')


def _destination(remainder):
    # Do not normalize whitespace, case or Unicode in the returned name.
    name = re.sub(r'[。.!！]$', '', remainder.strip()).rstrip()
    if name and name[0] in _QUOTES:
        if not name.endswith(_QUOTES[name[0]]):
            raise ValueError(_BAD_NAME)
        name = name[1:-1]
    elif ' ' in name:
        raise ValueError(_BAD_NAME)
    match = _NAME.fullmatch(name)
    if not match or _SUFFIX_ACTION.search(name):
        raise ValueError(_BAD_NAME)
    stem = unicodedata.normalize('NFKC', match['stem'])
    if (stem.strip() != stem or _RESERVED.fullmatch(stem)
            or not re.fullmatch(r'[\w() -]+', stem)):
        raise ValueError(_BAD_NAME)
    return name


# Recognize malformed follow-ups too. They must not reach general composition.
# A comparison and a new report requested together use the existing v0.66 path.
_WRITE = re.compile(
    r'保存|另存|存为|存成|存到|存下|导出|写入|写到|写成|输出到|输出为|覆盖(?!率|面积|范围)|追加|'
    r'\b(?:save|export|write|store|overwrite|append)\b', re.I)
_CREATE = re.compile(r'新建|创建|生成|\b(?:create|generate|make)\b', re.I)
_Z_HISTORY = rf'(?:{_Z_PRIOR}|之前|先前|前次|前面|上上次|上上轮|前[两一二三四五六\d][次轮])'
_E_HISTORY = rf"(?:{_E_PRIOR}|earlier|yesterday['’]s)"
_HISTORY = re.compile(rf'{_Z_HISTORY}|\b{_E_HISTORY}\b', re.I)
_REFERENCE = re.compile(
    rf'(?:{_Z_HISTORY}|刚|这次|本次).{{0,18}}'
    rf'(?:{_Z_COMPARE}|结果|结论|报告|答案|回答|回复)|'
    rf'\b(?:{_E_HISTORY}|this|that|those)\b.{{0,44}}'
    rf'\b(?:{_E_COMPARE}s?|results?|answer|reply|report|output)\b|'
    rf'\b{_E_COMPARE}(?: results?)? (?:that )?(?:we|you) just\b', re.I)
_CURRENT_FIELD = re.compile(r'(?:本次|这次)(?:(?:只|仅)?核对|(?:需要|要)核对的(?=这?[二两三四五六2-6][份个]))')
_WEAK = re.compile(
    rf'(?:(?:把|将)?(?:这个|那个|这份|那份|该)?{_Z_COMPARE}(?:的)?(?:结果|结论|报告)|'
    rf'(?:(?:把|将)(?:它|该结果|这个结果|那个结果)|{_Z_SAVE}(?:它|该结果|这个结果|那个结果))|'
    rf'\b(?:save|write|store|export|append|overwrite) (?:it|(?:that|this|these|those)(?= (?:as|to|in)\b|[.?!]|$)|'
    rf'{_E_ARTICLE}(?:{_E_COMPARE}|results?|answer|output))\b)', re.I)
_CURRENT = re.compile(
    r'是否一致|相不相同|相同吗|是否一样|是否相同|逐项核对|分别核对|逐项比较|'
    r'\b(?:are|is|compare|do|does|check whether|check if)\b.{0,160}\b(?:match|same|identical|'
    r'field by field|each|separately|across|both|in)\b', re.I)
_QUOTED_FILE = re.compile('|'.join(re.escape(left) + r'[\w() -]{1,64}\.\w{1,8}' + re.escape(right)
                                   for left, right in _QUOTES.items()))


def parse(body: str, *, clarify=False) -> str | None:
    """Return a literal target, None for unrelated text, or raise on an unsafe follow-up."""
    if type(body) is not str or not body.strip():
        return None
    text = body.strip()
    head = _Z_HEAD.match(text) or _E_HEAD.match(text)
    if head:
        if len(body) > 480 or not body.isprintable():
            raise ValueError(_BAD_NAME)
        return _destination(text[head.end():])
    # The normalized view is only for stopping malformed requests. Invisible
    # separators must never turn an invalid instruction into a valid command.
    view = ' '.join(unicodedata.normalize('NFKC', body).split())
    view = _QUOTED_FILE.sub('[]', ''.join(c for c in view if c.isprintable()))
    write = _WRITE.search(view)
    if (write or _CREATE.search(view)) and (reference := _REFERENCE.search(view)):
        # The only reference may be a current field declaration, even after
        # the source list. Validate the entire original request, including
        # restrictions, before deferring to the conditional-copy planner.
        current = _CURRENT_FIELD.match(view, reference.start())
        if (not current or _HISTORY.search(view) or _REFERENCE.search(view, current.end())
                or _WEAK.search(view)):
            raise ValueError(_AMBIGUOUS)
        from attachments57 import _EXT
        from binding61 import EditAgreement, restricted
        from project56 import agreement
        if restricted(text):
            raise ValueError(_RESTRICTED)
        if agreement(text):
            return None
        # File mentions only select a diagnostic. They never bind a source.
        if len(re.findall(_EXT, text, re.I)) >= 2:
            from agreement import correction
            if clarify:
                from binding61 import _locate_unclear
                _locate_unclear(text)
            raise EditAgreement(*correction(text))
        raise ValueError(_AMBIGUOUS)
    if write and not _CURRENT.search(view) and _WEAK.search(view):
        # A backtick-quoted output noun can resemble a follow-up. Only
        # defer when the complete original request binds a fresh comparison.
        if '\x60' in text and not _HISTORY.search(view):
            from request61 import restricted
            from project56 import agreement
            if not restricted(text) and agreement(text):return None
        raise ValueError(_AMBIGUOUS)
    return None
