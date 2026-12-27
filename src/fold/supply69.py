"""Bind a reference to prior prose to a new name, then accept explicit quoted text.

This module never reads the referenced message. Only the caller can establish
that a request is pending, or present an exact new-file instruction for approval.
"""
import re

import literal68


_POLITE = r'(?:请你?|麻烦你?)?(?:帮我|替我|给我)?'
_Z_TEXT = r'(?:正文|文字|文本|内容|话|句子|段落|消息|信息|回答|回复|答复|发言|留言|短文)'
_Z_PREV = (
    rf'(?:(?:你|我)?(?:'
    rf'(?:上面|前面|刚才|刚刚|方才)(?:的)?(?:那|这)?(?:一?[段句条个])?{_Z_TEXT}'
    rf'|(?:上面|前面|刚才|刚刚)的?那一?[段句]'
    rf'|(?:上|前)一?(?:条|句|段|个|次)(?:的)?{_Z_TEXT}'
    rf'|(?:上一?|前一)(?:条|句|段)'
    rf'|(?:刚才|刚刚|上次|上面|前面)(?:说|写|发|回复|回答|给出)过?的(?:那一?[段句条])?(?:{_Z_TEXT})?)'
    rf'|上文(?:的?{_Z_TEXT})?)')
_Z_SAVE = r'(?:(?:保存|另存|存|导出)(?:为|成|到|至|入)|写入|写到|放入|放到)'
_Z_TARGET = re.compile(
    rf'{_POLITE} *(?:(?:将|把)? *{_Z_PREV} *(?:原样|照原样|原封不动地?)?{_Z_SAVE}'
    rf'|(?:保存|另存|导出){_Z_PREV}(?:为|到|至)) *{literal68._FILE}{literal68._TARGET}{literal68._END}',
    re.I)

_E_TEXT = r'(?:message|text|paragraph|sentence|reply|response|answer|content|passage|statement)'
_E_ART = r'(?:(?:the|my|your|our) )?'
_E_PREV = (
    rf'(?:{_E_ART}(?:last|previous|preceding|most recent|above) {_E_TEXT}'
    rf'|{_E_ART}{_E_TEXT} above'
    rf'|{_E_ART}(?:text|content) (?:of|from) {_E_ART}(?:last|previous) {_E_TEXT}'
    r'|what (?:i|you) just (?:said|wrote|typed|sent|posted))')
_E_TARGET = re.compile(
    rf'(?:please )?(?:write|save|store|export|put) {_E_PREV} (?:(?:verbatim|exactly) )?(?:as|to|in|into) '
    rf'{literal68._EN_FILE}{literal68._TARGET}{literal68._END}', re.I)


def target(text: str) -> str | None:
    """Only start a clarification for one unambiguous new filename and prior prose."""
    if type(text) is not str or not 1 <= len(text) <= 1600 or not text.isprintable():
        return None
    request = text.strip()
    m = _Z_TARGET.fullmatch(request) or _E_TARGET.fullmatch(request)
    if not m:
        return None
    try:
        return literal68._target(m['target'])
    except ValueError:
        return None


_Z_LABEL = (r'(?:(?:我的|实际|补充的?|要写入的|要保存的|待写入的?|需要写入的)?'
            r'(?:文件的?)?(?:正文|内容|文本|文字|原文))')
_E_LABEL = r'(?:(?:the|my) )?(?:exact |file )?(?:text|content|contents|body|message)'
_INTRO = (
    rf'(?:{_Z_LABEL} *(?:(?:是|为|如下) *[:：]?|[:：])'
    rf'|{_E_LABEL}(?:(?: is as follows| is| are| follows) *[:：]?| *[:：])'
    rf'|(?:here is|here[’\x27]s) {_E_LABEL} *[:：]?'
    r'|use the following text *[:：])')
_SUPPLY = re.compile(rf'{_INTRO}[ \t\n]*(?P<data>{literal68._QUOTED}){literal68._END}', re.I)
# Only a dedicated reply is accepted. Do not accept an otherwise valid clause
# embedded in an instruction to send, replace, or read something else.
_HINT = re.compile(
    rf'^(?:{_Z_LABEL}(?:\s*(?:是|为|如下|[:：]|{literal68._OPEN})|$)'
    rf'|{_E_LABEL}(?:\s*(?:\b(?:is|are|follows)\b|[:：]|{literal68._OPEN})|$)'
    rf'|(?:here is|here[’\x27]s) {_E_LABEL}\b|use the following text\b)', re.I)
_MIXED = re.compile(
    r'删除|覆盖|移除|替换|另存|追加|上传|发送|外发|发给|提交|转发|运行|执行|打开|读取|'
    r'如果|除非|等我|先问|不要|'
    r'\b(?:delete|remove|replace|overwrite|append|upload|send|email|submit|forward|'
    r'execute|run|open|read|if|unless|before|after|not)\b', re.I)
_CLAUSE = re.compile(rf'{_INTRO}', re.I)
_SUPPLY_HELP = ('请单独回复正文是「要写入的文字」，保留一对引号。'
                ' / Reply with The text is "your exact text" and no other action.')
_BUILD_HELP = ('请指定一个新 TXT 或 Markdown 文件名，并提供可原样写入的短正文。'
               ' / Use one new .txt or .md name and short, literal text.')


def supply(text: str) -> str | None:
    """Return only the text inside one matched pair of delimiters, with LF line breaks."""
    if type(text) is not str or not text:
        return None
    request = text.replace('\r\n', '\n').strip(' \t\n')
    match = _SUPPLY.fullmatch(request) if len(text) <= 1600 else None
    if match:
        return literal68._content(match['data'], True)
    if labelled(request) or (_MIXED.search(request) and _CLAUSE.search(request)):
        raise ValueError(_SUPPLY_HELP)
    return None


def labelled(text: str) -> bool:
    """Recognize a leading reply marker, even if the quoted data still needs correction."""
    return type(text) is str and bool(_HINT.match(text.strip()))


def compose(target: str, body: str) -> str:
    """Construct one instruction and require lossless replay by the literal writer."""
    if (type(target) is not str or type(body) is not str or not target
            or len(target) + len(body) > 1600):
        raise ValueError(_BUILD_HELP)
    if literal68._target('「' + target + '」') != target:
        raise ValueError(_BUILD_HELP)
    request = f'新建「{target}」，内容为「{body}」。'
    if len(request) > 1600 or literal68.parse(request) != (target, body):
        raise ValueError(_BUILD_HELP)
    return request


_CANCEL = re.compile(
    rf'(?:{_POLITE}(?:取消(?:本次|这次)?(?:保存(?:请求|操作)?|新建|写入)?|放弃(?:本次)?保存|'
    r'(?:不用|不要|暂不|不)(?:保存|写入|新建)了?)|'
    r"(?:please )?(?:cancel(?: (?:this |the )?(?:save|saving|save request|save operation))?"
    r"|(?:do not|don['’]t) save(?: it)?|stop saving|never mind|nevermind))"
    r' *[。.!！]?', re.I)


def cancel(text: str) -> bool:
    """Cancel only on a standalone, explicit reply, never on a substring in the body."""
    return type(text) is str and text.isprintable() and bool(_CANCEL.fullmatch(text.strip()))
