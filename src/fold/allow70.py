"""Validate the small, model-free subset of the control center's JSON protocol.

This module does not bind a thread, check a persisted ticket, or authorize a
write. The caller must do those checks and always present a preview, regardless
of the UI's preview preference.
"""
import re

import literal68
import supply69
import filename71
import missing82


_ASK = frozenset(('action', 'mode', 'text', 'thread47'))
_UI = frozenset(('preview', 'origin47', 'git47', 'temporary47', 'request61'))
_DECISION = frozenset(('action', 'id', 'ticket'))
_INVALID = ('请求不在本次允许的范围内。 / This request is outside the allowed scope.')
_THREAD = re.compile(r'(?:[0-9a-f]{32})?')
_TICKET = re.compile(r'[0-9a-f]{64}')
_BREAK = r'[，,。.;；!！?？\n]'
_FOLLOW_ON = re.compile(
    rf'(?:{_BREAK}[ \t]*(?:然后|随后|另外|接着|顺便|并且|同时|[再并]|请|麻烦你?|'
    r'(?:若|如有|如果|如遇)(?:文件)?(?:已存在|重名|同名)(?:就|则)?)|[再并](?=[把将]))'
    r'[ \t]*(?:[把将][^，,。.;；!！?？\n]{1,32}?)?'
    r'(?:发给|发送|转发|传给|分享给|提交|上传|打开|运行|关机|执行|另建|新建|创建|'
    r'写入|另存|追加|覆盖|改名|重命名|删除)|'
    rf'{_BREAK}[ \t]*(?:另建|重命名原|覆盖原|分享给|转发给|发给)|'
    rf'(?:{_BREAK}[ \t]*|\b(?:then|also|afterwards) +)(?:please +)?'
    r'(?:email|send|forward|share|upload|submit|open|run|create|overwrite|rename|delete) '
    r'(?:it|this|that|the|my|a|an|another|to)\b', re.I)


def _check(condition):
    if not condition:
        raise ValueError(_INVALID)


def _keys(m, required, optional):
    _check(type(m) is dict and all(type(key) is str for key in m))
    _check(required <= m.keys() <= required | optional)


def _number(value):
    # Same integer range as the WebView's job and request numbers.
    return type(value) is int and 0 < value < 2**53


def envelope(m: dict) -> None:
    """Validate a plain smart request without interpreting or authorizing its text."""
    _keys(m, _ASK, _UI)
    _check(type(m['action']) is str and m['action'] == 'ask')
    _check(type(m['mode']) is str and m['mode'] == 'smart')
    sid, raw = m['thread47'], m['text']
    _check(type(sid) is str and _THREAD.fullmatch(sid))
    _check(type(raw) is str and 0 < len(raw) <= 1600 and raw.strip())
    _check(all(c.isprintable() or c in '\t\n' for c in raw.replace('\r\n', '\n')))
    _check(type(m.get('preview', True)) is bool)
    _check(type(m.get('origin47', 0)) is int and m.get('origin47', 0) == 0)
    _check(m.get('git47') is None and m.get('temporary47', False) is False)
    _check('request61' not in m or _number(m['request61']))


def ask(m: dict, waiting: bool = False, *, naming: bool = False) -> str:
    """Classify one smart request. waiting must refer to this specific thread."""
    envelope(m)
    _check(type(waiting) is bool and type(naming) is bool and not (waiting and naming))
    sid, raw = m['thread47'], m['text']
    question = raw.strip()
    if filename71.labelled(raw):
        _check(naming and sid and filename71.parse(raw) is not None)
        return 'filename'
    if supply69.target(question) is not None:
        return 'target'
    if supply69.cancel(question):
        _check((waiting or naming) and sid)
        return 'cancel'
    if supply69.labelled(raw):
        _check(waiting and sid and supply69.supply(raw) is not None)
        return 'supply'
    if missing82.parse(raw) is not None:
        _check(not waiting and not naming)
        return 'askName'
    literal = literal68.parse(raw)
    _check(literal is not None)
    # Only the unquoted colon syntax has no closing delimiter. A second
    # instruction there is ambiguous. Never scan an explicitly quoted body.
    body = literal[1]
    if raw.replace('\r\n', '\n').endswith(('：' + body, ':' + body)):
        _check(not _FOLLOW_ON.search(body))
    return 'literal'


def decision(m: dict) -> tuple[int, str, bool]:
    """Validate a decision envelope only. The live approval binds the ticket."""
    _keys(m, _DECISION, {'hold'})
    action, job, ticket = m['action'], m['id'], m['ticket']
    _check(type(action) is str and action in ('approve', 'reject'))
    _check(_number(job) and type(ticket) is str and _TICKET.fullmatch(ticket))
    _check(m.get('hold', False) is False)
    return job, ticket, action == 'approve'
