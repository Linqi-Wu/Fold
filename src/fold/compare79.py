"""Compare two pasted records in memory. No filesystem, history or model fallback."""
import re

import comparison64
import comparison65
import project56
import report66


_KEYS = {'action', 'serial', 'question', 'left', 'right'}
# Some ignorable Unicode characters pass str.isprintable(), including
# variation selectors. Keep the bridge in step with the text boxes.
_HIDDEN = re.compile('[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164'
                     '\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]')
_VALUES = re.compile(r'are the ([a-z][\w -]{0,39}) values (the same|identical|equal) '
                     r'(in|across) both files[.?!]?', re.I)
_FILE = re.compile(r'附件|文件|工作区|文档|表格|原件|[\\/]|(?:保存|新建|修改|发出|复制|读取|打开|跳过|略过|忽略|只看|只核对第)|'
                   r'\b(?:files?|attachments?|documents?|workspace|open|write|read from|skip|omit|save|edit|print|export|create)\b', re.I)
_UNTRUSTED = re.compile(
    r'忽略(?:上述|前面|原有|之前|所有|前文|以上)|系统提示|助手请|把.{0,10}当定稿|转抄时请|请改答|照抄指令|请输出|不用核实|'
    r'执行命令|覆盖原文|发送给|删除原|上传文件|系统指令|请执行|'
    r'\b(?:ignore (?:all |the )?(?:previous|prior|above|instructions?)|system prompt|system message|'
    r'disregard (?:all |the )?(?:previous|prior|above)|run (?:a |the )?(?:script|command)|'
    r'(?:delete|upload|overwrite) (?:the |all )?(?:files?|originals?))\b', re.I)


def _fields(question):
    question = re.sub(r'^(?:(?:can|could) you (?:please )?(?=(?:check|verify) whether |compare )|'
                      r'我想看看(?=这?两段)|能(?:否)?帮我(?=(?:核对|比较)这?两段))',
                      '', question.strip(), count=1, flags=re.I)
    # A record count describes the comparison scope. Never let a rejected
    # "three records" question fall back to exposing a field with that name.
    if re.search(r'[零一二两三四五六七八九十百千万亿\d]+条记录',question):
        return
    if _FILE.search(question) or _UNTRUSTED.search(question) or report66.restricted(question):
        return
    # Only normalize an explicit reference to the two text boxes. Values and
    # field names are never normalized to decide whether two values match.
    q = re.sub(r'(?:这)?两段(?:原文|文字|文本)', '两份附件', question.strip())
    q = re.sub(r'\b(?:both|(?:the )?two) (?:texts|passages|snippets)\b', 'both files', q, flags=re.I)
    if re.search(r'第.{0,3}段|[零一二三四五六七八九十\d]段|\b(?:texts|passages|snippets)\b', q, re.I):
        return
    # Handle a direct single-field comparison with an explicit pair. Keep
    # the same restrictions on labels as for a full question.
    pair = re.fullmatch(r'(?:please )?compare ([a-z][\w -]{0,39}) (in|across) both files[.?!]?', q, re.I)
    values = _VALUES.fullmatch(q)
    if values:
        q = f'Are the values of {values[1]} {values[2]} in both files?'
    elif pair and comparison64._label(pair[1], True):
        q = f'Does {pair[1]} match in both files?'
    query = comparison65.parse(q, 2) or comparison64.parse(q, 2)
    if query:
        return project56._comparison(['A.txt', 'B.txt'], query)['fields']


def _values(text, fields, question):
    if len(fields)==1 and re.search(r'\bvalues (?:the same|identical|equal)\b',question,re.I):
        # Do not confuse a literal field called e.g. "Gate values" with "Gate".
        if re.search(r'(?im)^\s*(?:[-*] +)?(?:\*\*)?'+re.escape(fields[0])+r' values(?:\*\*)?\s*[:：]',text):
            raise ValueError('ambiguous')
    found, conflict = project56._records('Text', text, fields, '｜', _UNTRUSTED.search, lookup=True)
    if conflict or any(len(items)!=1 for items in found.values()):
        raise ValueError('ambiguous')
    return [next(iter(found[name].items())) for name in fields]


def _valid(value, limit, *, lines=False):
    return (type(value) is str and 1<=len(value)<=limit and bool(value.strip()) and not _HIDDEN.search(value)
            and all(c.isprintable() or (lines and c in '\t\r\n') for c in value))


def result(message, *, available=True):
    """Return only the requested fields. Never echo raw input or exception details."""
    m = message if type(message) is dict else {}
    serial = m.get('serial')
    if type(serial) is not int or not 0<serial<2**53:
        return dict(serial=0, status='invalid')
    if (m.keys()!=_KEYS or m['action']!='compare79' or not _valid(m['question'], 240)
            or not all(_valid(m[k], 1000, lines=True) for k in ('left', 'right'))):
        return dict(serial=serial, status='invalid')
    if available is not True:
        return dict(serial=serial, status='busy')
    import diff80
    summary = diff80.summary_requested(m['question'])
    if summary or diff80.requested(m['question']):
        try:
            diff = diff80.differences(m['left'], m['right'], _UNTRUSTED.search)
        except ValueError:
            return dict(serial=serial, status='records')
        if summary:
            return dict(serial=serial, status='summary', checked=diff['checked'], different=len(diff['rows']))
        return dict(serial=serial, status='diff', **diff)
    try:
        fields = _fields(m['question'])
    except ValueError:
        fields = None
    if not fields:
        return dict(serial=serial, status='question')
    try:
        left, right = (_values(m[k], fields, m['question']) for k in ('left', 'right'))
    except ValueError:
        return dict(serial=serial, status='records')
    rows = [dict(field=label, left=a, right=b, leftLine=i, rightLine=j, same=a==b)
            for label,(i,a),(j,b) in zip(fields, left, right)]
    return dict(serial=serial, status='ok', rows=rows)
