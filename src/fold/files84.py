"""Validate one request and compare records from a trusted pair reader."""
import hashlib
import json
import re
import time

import compare79
import diff80
import project56


_KEYS = {'action', 'serial', 'files', 'question'}
_FLAGS = re.ASCII | re.IGNORECASE
_NAME = re.compile(r'([a-z0-9\u4e00-\u9fff_ ()（）-]{1,64})\.(?:txt|md)', _FLAGS)
_DEVICE = re.compile(r'(?:con|prn|aux|nul|(?:com|lpt)[0-9])', _FLAGS)


# A yes/no question about differences grants no permission to list fields.
# Match only complete utterances naming the pair. These local extensions do
# not change the scope of the pasted-record and named-field parsers.
_ZH = (r'(?:请问[，, ]?|(?:请|能否|能不能)?(?:帮我|帮忙)?(?:看看|看一下|(?:检查|核对|确认)(?:一下)?)[，, ]?)?'
       r'这?两(?:[份个]文件|条记录)')
_GAP = r'(?:差别|区别|差异|不同点?|不一样的地方)'
_SUMMARY_ZH = re.compile(
    _ZH + rf'(?:(?:之间)?(?:(?:有没有|是否有){_GAP}|有{_GAP}吗)|'
    r'(?:是不是|是否)(?:完全)?(?:一致|相同|一样)的?|(?:完全)?(?:一致|相同|一样)吗|一不一样|相不相同|一致不一致)[。？！?!]?')
_DIFF_ZH = re.compile(
    _ZH + r'(?:差在(?:哪里|哪儿|什么地方)|(?:哪里|哪儿|哪些地方)(?:不一样|不同|不一致|有差别|有区别|有差异)|'
    rf'(?:之间)?(?:有什么|有哪些|有何)(?:{_GAP}|不一样|不同的地方|不一致的地方))[。？！?!]?')

_PAIR = r'(?:these(?: two)?|the(?: two)?|both) (?:files|records)'
_POLITE = r'(?:(?:can|could|would) you )?(?:please )?'
_STATE = r'(?:different|identical|equal|the same)'
_VERB = r'(?:match|differ|have any differences)'
_SUMMARY_EN = re.compile(
    rf'(?:do {_PAIR} {_VERB}|are {_PAIR} {_STATE}|'
    rf'(?:are there (?:any )?differences|is there (?:a|any) difference) between {_PAIR}|'
    rf'{_POLITE}(?:check|verify|confirm) (?:whether|if) {_PAIR} (?:{_VERB}|are {_STATE}))[.?!]?', _FLAGS)
_DIFF_EN = re.compile(
    rf'(?:(?:how|where) do {_PAIR} differ|how are {_PAIR} different|'
    rf"what(?:['’]s| is) different between {_PAIR}|what (?:is the difference|are the differences) between {_PAIR}|"
    rf'{_POLITE}(?:show me|tell me|show) (?:where|how) {_PAIR} differ)[.?!]?', _FLAGS)


def name_ok(name) -> bool:
    """Check spelling only. The reader still has to validate the actual file."""
    match = _NAME.fullmatch(name) if type(name) is str else None
    if not match:
        return False
    stem = match[1]
    return stem == stem.strip() and not _DEVICE.fullmatch(stem)


def _question(text: str) -> str:
    original = text.strip()
    # Only change the noun for the selected pair. Do not discard a source,
    # an extra instruction, or any part of a named field comparison.
    text = re.sub('两[份个]文件', '两条记录', text, count=1)
    text = re.sub(r'\bfiles\b', 'records', text, count=1, flags=_FLAGS)
    if text.count('两条记录') > 1 or re.search(r'两段|\b(?:texts|passages|snippets)\b', text, _FLAGS):
        return 'question'
    if diff80.summary_requested(text):
        return 'summary'
    if diff80.requested(text):
        return 'diff'
    if _SUMMARY_ZH.fullmatch(original) or _SUMMARY_EN.fullmatch(original):
        return 'summary'
    if _DIFF_ZH.fullmatch(original) or _DIFF_EN.fullmatch(original):
        return 'diff'
    return 'question'


def intent(message) -> tuple[int, str]:
    """Only 'summary' and 'diff' authorize starting the separate safe read checks."""
    if type(message) is not dict:
        return 0, 'invalid'
    serial = message.get('serial')
    if type(serial) is not int or not 1 <= serial <= 2147483647:
        return 0, 'invalid'
    if (message.keys() != _KEYS or any(type(key) is not str for key in message)
            or type(message['action']) is not str or message['action'] != 'compareFiles84'):
        return serial, 'invalid'
    files = message['files']
    if (type(files) is not list or len(files) != 2 or not all(map(name_ok, files))
            or files[0].casefold() == files[1].casefold()
            or not compare79._valid(message['question'], 240)):
        return serial, 'invalid'
    return serial, _question(message['question'])


def _text(blob):
    return blob.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')


def _decode(blob):
    text = _text(blob)
    if not compare79._valid(text, 1000, lines=True):
        raise ValueError('Invalid record')
    return text


def _read(message, read_pair):
    try:
        pair = read_pair(tuple(message['files']))
    except Exception:
        # Do not expose native error messages, paths or a partial result.
        return None
    if type(pair) is tuple and len(pair) == 2 and all(type(x) is bytes for x in pair):
        return pair


def result(message, *, available, read_pair):
    """Authorize the whole request before asking the host for the selected bytes."""
    serial, mode = intent(message)
    if mode not in ('summary', 'diff'):
        return dict(serial=serial, status=mode)
    if available is not True:
        return dict(serial=serial, status='busy')
    pair = _read(message, read_pair)
    if pair is None:
        return dict(serial=serial, status='unavailable')
    try:
        left, right = map(_decode, pair)
        diff = diff80.differences(left, right, compare79._UNTRUSTED.search)
    except ValueError:
        return dict(serial=serial, status='records')
    if mode == 'summary':
        return dict(serial=serial, status=mode, checked=diff['checked'], different=len(diff['rows']))
    return dict(serial=serial, status=mode, checked=diff['checked'], rows=diff['rows'])


def _binding(message, workspace):
    # Store no file names, question, content or individual field hashes.
    data = [str(workspace), message['serial'], message['files'], message['question']]
    return hashlib.sha256(json.dumps(data, ensure_ascii=True).encode('ascii')).digest()


def offer(message, response, workspace):
    """Scope one explicit re-read to a failed, otherwise authorized comparison."""
    if response.get('status') != 'records':
        return None
    serial, mode = intent(message)
    if mode in ('summary', 'diff') and response.get('serial') == serial:
        return time.monotonic() + 300, _binding(message, workspace)


def _diagnose(pair):
    """Only the original comparison parser can declare a record pair ready."""
    texts = []
    unsafe = compare79._UNTRUSTED.search
    for side, blob in zip(('A', 'B'), pair):
        try:
            text = _text(blob)
        except UnicodeDecodeError:
            return 'encoding', side, 0
        if len(text) > 1000:
            return 'length', side, 0
        if not text.strip():
            return 'empty', side, 0
        if not compare79._valid(text, 1000, lines=True) or any(unsafe(s) for s in text.splitlines()):
            return 'ambiguous', 'pair', 0
        texts.append(text)
    try:
        diff80.differences(*texts, unsafe)
    except ValueError:
        pass
    else:
        return 'ready', 'pair', 0

    # Localize only well-understood failures. Never return parser text or labels.
    names = set()
    for side, text in zip(('A', 'B'), texts):
        seen = set()
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            parts = re.split(r'[:：]', line.strip(), maxsplit=1)
            if len(parts) != 2:
                return 'separator', side, number
            name = project56.record_key(parts[0])
            if not project56._field(name):
                return 'ambiguous', 'pair', 0
            key = project56._fold(name)
            if key in seen:
                return 'duplicate', side, number
            seen.add(key)
        names.update(seen)
    if len(names) > 12:
        return 'fields', 'pair', 0
    try:
        left, right = (diff80._parse(text, unsafe) for text in texts)
    except ValueError:
        return 'ambiguous', 'pair', 0
    if left.keys().isdisjoint(right):
        return 'disjoint', 'pair', 0
    return 'ambiguous', 'pair', 0


def check_format(message, *, workspace, ticket, available, read_pair):
    """The host consumes the pending offer before passing it here, even on rejection."""
    if type(message) is not dict or type(message.get('serial')) is not int or not 1 <= message['serial'] < 2**31:
        return dict(serial=0, status='invalid')
    serial = message['serial']
    invalid = dict(serial=serial, status='invalid')
    if (message.keys() != _KEYS | {'prior'} or any(type(k) is not str for k in message)
            or type(message['action']) is not str or message['action'] != 'checkFormat87'
            or type(message['prior']) is not int or not 1 <= message['prior'] < serial
            or ticket is None or not time.monotonic() < ticket[0]):
        return invalid
    original = dict(action='compareFiles84', serial=message['prior'],
                    files=message['files'], question=message['question'])
    if intent(original)[1] not in ('summary', 'diff') or _binding(original, workspace) != ticket[1]:
        return invalid
    if available is not True:
        return dict(serial=serial, status='busy')
    pair = _read(original, read_pair)
    if pair is None:
        return dict(serial=serial, status='unavailable')
    issue, side, line = _diagnose(pair)
    return dict(serial=serial, status='advice', issue=issue, side=side, line=line)
