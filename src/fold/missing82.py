"""Recognize a single quoted literal for a new file whose type, but not name, is known.

This grammar grants no authority to read or create anything. A later filename,
a fresh preview and an explicit approval remain separate operations.
"""
import re
import unicodedata

import literal68


# No untyped "file" default. Directional verbs such as "write to" require
# a new destination; a save-as or create command already supplies that intent.
_ZH_KIND = r'(?P<kind>纯文本|文本|\.?txt|markdown|\.?md) *文件'
_ZH_NEW = r'(?:(?:一个|一份) *)?新(?:的)? *'
_ZH_FILE = r'(?:(?:一个|一份) *)?(?:新的? *)?' + _ZH_KIND
_ZH_DATA = rf'(?:{literal68._INLINE}|{literal68._NOUN}) *'
_ZH_BODY = rf'(?:的?(?:文件)?(?:正文|内容)(?: *(?:是|为|如下))?|(?:{literal68._EXACT})?写入)'
_EN_KIND = r'(?P<kind>plain +text|text|\.?txt|markdown|\.?md) +file'
_EN_DATA = r'(?:(?:the |this )?(?:following )?(?:text|sentence|phrase|content) )?(?:exactly )?'
_TEXT = literal68._TEXT
_END = literal68._END
_FORMS = tuple(re.compile(pattern + _END, re.I | re.ASCII) for pattern in (
    rf'{literal68._ZH}(?:新建|创建) *{_ZH_FILE}(?: *[，,。])? *{_ZH_BODY} *(?:[:：] *)?{_TEXT}',
    rf'{literal68._ZH}(?:把|将) *(?:{_ZH_DATA})?{_TEXT} *(?:{literal68._EXACT})?'
    rf'(?:另存为|保存为|保存成|存为|存成) *{_ZH_FILE}',
    rf'{literal68._ZH}(?:把|将) *(?:{_ZH_DATA})?{_TEXT} *(?:{literal68._EXACT})?'
    rf'(?:写入|写到|保存到|存到) *{_ZH_NEW}{_ZH_KIND}',
    rf'(?:please )?create an? (?:new )?{_EN_KIND}{literal68._EN_CONTENT}{_TEXT}',
    rf'(?:please )?save {_EN_DATA}{_TEXT} (?:verbatim )?as an? (?:new )?{_EN_KIND}',
    rf'(?:please )?(?:write|save) {_EN_DATA}{_TEXT} (?:verbatim )?(?:to|into|in) a new {_EN_KIND}',
))

# A lone quoted name, path or reference is ambiguous in a missing-name
# request. Never resolve it as a source, or silently save its spelling.
_REFERENCE = re.compile(
    r'.+\.[a-z][a-z0-9]{0,15}|(?:[a-z]:[\\/]|[\\/]|\.{1,2}[\\/]|~[\\/]|https?://).*|'
    r'(?:这|那|所选|已选|我的)?(?:些|份|个|两份)?(?:附件|源文件|原件|工作区文件)|'
    r'上文|原文|(?:核对|比较|对比)结果|'
    r'(?:刚才|上面|上次|上轮|之前|前面|上一?|前一)的?(?:那|这)?(?:一?[段条个句])?的?'
    r'(?:消息|回复|回答|答复|内容|文字|文本|原文|文件|附件|核对结果|比较结果|对比结果)|'
    r'(?:(?:the|this|that|my) )?(?:(?:(?:last|previous|above|selected|attached|source) )?'
    r'(?:attachments?|files?|comparison(?: results?)?)|(?:last|previous|above) '
    r'(?:message|reply|response|text|answer)|(?:message|reply|response|text|answer) above)',
    re.I | re.ASCII)


def parse(text: str) -> tuple[str, str] | None:
    """Return the required suffix and literal body only for a complete request."""
    if type(text) is not str or not 1 <= len(text) <= 1600:
        return None
    request = text.replace('\r\n', '\n').strip(' ')
    for form in _FORMS:
        match = form.fullmatch(request)
        if not match:
            continue
        try:
            body = literal68._content(match['text'], True)
        except ValueError:
            return None
        # Normalize for rejection only. Never alter the quoted value for output.
        view = unicodedata.normalize('NFKC', body).strip()
        if _REFERENCE.fullmatch(view) or literal68._INJECT.search(view):
            return None
        return ('.md' if match['kind'].lower().lstrip('.') in ('markdown', 'md') else '.txt'), body
    return None
