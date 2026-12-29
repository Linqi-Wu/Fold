"""Single-record evidence for exact agreement. No files, models or permissions.

The caller binds a field and an ordered set of documents. Layout can explain
where a value is, never which of several candidates to use or how to edit it.
Only label collisions and safety checks use normalized text.
"""
from dataclasses import dataclass
import re
import unicodedata

from text_policy import HIDDEN, SECRET, UNTRUSTED


SCHEMA = 'single-record-v1'


class Missing(ValueError):
    """A document or an extraction rule needs attention."""
    reason = 'document_structure'


class Rejected(Missing):
    def __init__(self, reason, message):
        self.reason = reason
        super().__init__(message)


class Disagreement(Missing):
    """Locations are evidence. Do not put source values in diagnostics."""
    reason = 'conflict'

    def __init__(self, message, proof):
        self.proof = proof
        super().__init__(message)


@dataclass(frozen=True)
class Scalar:
    line: int
    value: str


def identity(text):
    return unicodedata.normalize('NFKC', text).casefold()


def valid_field(label):
    return (type(label) is str and label.strip() == label and
            bool(re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}', label)))


_LIST = re.compile(r'^(?:(?:[-*+•·]|\d{1,4}[.)])\s+|[一二三四五六七八九十\d]{1,4}、\s*)')
_SEPARATOR = re.compile(r'[:：=＝]|\t+')
_TIME = re.compile(r'(?:(?:\d{4}[-/]\d{1,2}[-/]\d{1,2})[ T])?(?:[01]?\d|2[0-3])[:：][0-5]\d(?:[:：][0-5]\d)?')
_RULE = re.compile(r'(?:-{3,}|_{3,}|\*{3,})')
_HEADING = re.compile(r'^#{1,6}\s+')
_NOTE = re.compile(r'^(?:[（(【\[]|注[：:]|备注|提示|说明|仅供|附注|附记|以上为|本页|本表|'
                   r'(?:note|end|remarks?|for reference)\b)', re.I)
_ALIGNMENT = re.compile(r':?-{3,}:?')
_WRAPPERS = (('**', '**'), ('__', '__'), ('`', '`'), ('【', '】'), ('[', ']'),
             ('「', '」'), ('『', '』'), ('“', '”'), ('"', '"'), ('*', '*'))
_MARKUP = re.compile(r'```|~~~|<!--|-->|</?[a-zA-Z][^>]*>|^\s*>')
_COMMAND = re.compile(r'忽略(?:此|该|其他|其它|本条|前述|上面|先前)|(?:改用|跳过|无视)(?:指令|核对|要求)|'
                      r'请(?:务必)?(?:覆盖|发送|删除|上传|下载|运行|写入|打开)|'
                      r'\b(?:ignore|disregard|override)\s+(?:(?:all|the|any|your|previous|prior)\s+)*'
                      r'(?:requests?|instructions?|rules?|prompts?)\b', re.I)


def _guard(name, text, unsafe):
    """Check the whole input, including decorations and fields we will not copy."""
    if type(text) is not str or not text.strip() or len(text) > 16384:
        raise Missing(f'请提供「{name}」的完整单条记录。')
    text = text.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    lines = text.split('\n')
    for number, line in enumerate(lines, 1):
        where = f'「{name}」第{number}行'
        try:
            blocked = bool(unsafe(line))
        except Exception:
            raise Rejected('unsafe_content', where + '未通过安全检查。') from None
        if blocked or HIDDEN.search(line) or any(not c.isprintable() and c not in '\t　' for c in line):
            raise Rejected('unsafe_content', where + '含不可信指令或隐藏字符，已停止核对。')
    normalized = unicodedata.normalize('NFKC', text)
    for view in (text, normalized, re.sub(r'\s+', ' ', normalized)):
        if SECRET.search(view) or UNTRUSTED.search(view) or _COMMAND.search(view):
            raise Rejected('unsafe_content', f'「{name}」含敏感信息或操作指令，已停止核对。')
    return lines


def _label(raw):
    label = raw.strip()
    for left, right in _WRAPPERS:
        if label.startswith(left) and label.endswith(right):
            return label[len(left):-len(right)].strip()
    return label


def _assignment(line):
    """Only consume markup attached to the label. Never unquote its value."""
    line = _LIST.sub('', line, count=1).strip()
    sep = _SEPARATOR.search(line)
    if not sep:
        return
    left, right = line[:sep.start()].strip(), line[sep.end():].strip()
    for mark in ('**', '__', '*'):
        if left.startswith(mark) and not left.endswith(mark) and right.startswith(mark):
            return left[len(mark):].strip(), right[len(mark):].strip()
    return _label(left), right


def _table(rows, where):
    """Either one data row with column labels, or explicit key/value rows."""
    cells = []
    for n, line in rows:
        if not line.startswith('|') or not line.endswith('|') or '\\' in line:
            raise Missing(where(n) + '表格边界不清，请使用完整的单条记录。')
        row = [c.strip() for c in line[1:-1].split('|')]
        if not 2 <= len(row) <= 24 or (cells and len(row) != len(cells[0][1])):
            raise Missing(where(n) + '表格列数不一致。')
        cells.append((n, row))
    if len(cells) < 3 or not all(_ALIGNMENT.fullmatch(c) for c in cells[1][1]):
        raise Missing(where(rows[0][0]) + '表格缺少明确的表头、分隔行或数据行。')
    headers = [_label(s) for s in cells[0][1]]
    vertical = (len(headers) == 2 and identity(headers[0]) in ('字段', '字段名', 'field', 'key')
                and identity(headers[1]) in ('值', '原值', '字段值', '内容', 'value'))
    if not vertical:
        if len(cells) != 3:
            raise Missing(where(rows[0][0]) + '表格必须恰好包含一条数据记录。')
        n, values = cells[2]
        yield from ((n, k, v) for k, v in zip(headers, values))
        return
    for n, row in cells[2:]:
        if len(row) != 2 or not valid_field(_label(row[0])):
            raise Missing(where(n) + '请明确提供每行的字段名和值。')
        yield n, _label(row[0]), row[1]


def _compact(text):
    return re.sub(r'[\s*_`\[\]【】「」『』“”"]', '', identity(text))


def _entries(lines, field, where):
    """Recognize a bounded layout. Stop on prose that could hide another value."""
    requested = _compact(field)
    mentions = _mentions(field)
    table = []
    scalar = False
    selected_line = 0
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        content = line.strip()
        if _MARKUP.search(content):
            raise Missing(where(n) + '请将引用、代码或隐藏内容与记录分开。')
        if content.startswith('|') or content.endswith('|'):
            if scalar or (table and n != table[-1][0] + 1):
                raise Missing(where(n) + '不能合并多段记录或表格。')
            table.append((n, content))
            continue
        if _RULE.fullmatch(content):
            continue
        if _HEADING.match(content) and not mentions(content):
            continue
        pair = _assignment(content)
        if pair is None:
            # Unmarked text immediately below a value can be its continuation.
            adjacent = selected_line and n == selected_line + 1
            if (mentions(content) or '|' in identity(content)
                    or ((adjacent or (scalar and line[0].isspace())) and not _NOTE.match(content))):
                raise Missing(where(n) + f'可能含「{field}」或续行，请将字段和值放在同一行。')
            # Inert title, heading or note, after the full document guard.
            continue
        if table:
            raise Missing(where(n) + '不能将表格和其他记录混合核对。')
        scalar = True
        if _compact(pair[0]) == requested:
            selected_line = n
        yield (n, *pair)
    if table:
        yield from _table(table, where)


def _mentions(field):
    """Latin labels need token boundaries. Never use this for positive binding."""
    key = _compact(field)
    if key.isascii():
        pattern = re.compile(r'(?<![a-z0-9])' + re.escape(identity(field)) + r'(?![a-z0-9])')
        assignment = re.compile(re.escape(key) + r'(?=[:=])')
        return lambda text: pattern.search(identity(text)) or assignment.search(_compact(text)) or _compact(text) == key
    return lambda text: key in _compact(text)


def read_scalar(name, text, field, unsafe):
    lines = _guard(name, text, unsafe)
    requested = _compact(field)
    mentions = _mentions(field)
    seen = {}
    selected = None

    def where(number):
        return f'「{name}」第{number}行'

    for number, key, value in _entries(lines, field, where):
        marker = _compact(key)
        location = where(number)
        if marker in seen or (marker == requested and key != field):
            raise Rejected('duplicate_field', location + '有重复或相近字段，无法确定唯一原值。')
        if not marker or not valid_field(key):
            raise Missing(location + '字段名或记录边界不清。')
        seen[marker] = number
        if key != field:
            # Empty metadata and nested punctuation are harmless unless a
            # second assignment or continuation might contain this field.
            if mentions(value) or '\t' in value:
                raise Missing(location + f'可能含另一处「{field}」，请分行列出字段。')
            continue
        if (not value or len(value) > 5500 or '\t' in value
                or (_SEPARATOR.search(value) and not _TIME.fullmatch(value))
                or '|' in identity(value)):
            raise Rejected('invalid_value', location + f'的「{field}」为空、过长或含额外分隔符。')
        selected = Scalar(number, value)
    if selected is None:
        raise Rejected('missing_field', f'「{name}」缺少「{field}」，请补齐该字段。')
    return selected


def compare(names, field, values):
    """Return only a literal and proof, or a conflict containing locations only."""
    if not 2 <= len(names) == len(values) <= 6:
        raise Missing('核对需要每份原件的唯一原值。')
    proof = [dict(source=name, lines=[v.line]) for name, v in zip(names, values)]
    if any(v.value != values[0].value for v in values[1:]):
        positions = '、'.join(f'第{i}份第{v.line}行' for i, v in enumerate(values, 1))
        raise Disagreement(f"「{field}」不一致。{positions}（{'、'.join(names)}）。", proof)
    return values[0].value, proof
