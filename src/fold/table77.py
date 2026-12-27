"""Explicit comparison-table clauses and canonical, inert Markdown rows."""
import re
from html import unescape

# Only remove the layout part of an affirmative save instruction. The
# original comparison, verb, file selection and destination still need
# independent authorization through report66 and attachments57.
_CN = re.compile(
    r'(?P<sep>[，,。；;！？?]\s*|并且|然后|并)(?:请)?'
    r'(?:(?:把|将)?(?:核对|比较|比对|对比)?(?:的)?(?:结果|结论|报告))?'
    r'(?:以|用|使用|整理成|整理为|制成|做成)\s*Markdown\s*表格(?:形式|格式)?[，,]?\s*'
    r'(?:再|并)?(?P<verb>保存为|另存为|存为|写入|输出为)$', re.I)
_EN = re.compile(
    r'(?P<sep>[.?!;,]\s*| (?:then|and) )(?:please )?'
    r'(?:(?P<verb>save|export|write)(?: (?:the )?(?:comparison|result|results|report|it))? '
    r'as (?:a )?Markdown table (?:in|to|as|named)|'
    r'use (?:a )?Markdown table(?:,? (?:and |then )?|, )(?P<end>save|export|write)(?: it)? (?:as|to))$', re.I)
_AFTER = re.compile(r'(?:[，,]\s*(?:用|使用|采用)\s*Markdown\s*表格(?:格式)?[。！]?|'
                    r',?\s*(?:using|as|in) (?:a )?Markdown table[.!]?)', re.I)


def layout(prefix, tail):
    """Return the save clause without a single, explicitly requested layout."""
    if tail and _AFTER.fullmatch(tail):
        return prefix
    if tail not in ('', '。', '.', '!', '！'):
        return None
    m = _CN.search(prefix)
    if m:
        return prefix[:m.start()] + m['sep'] + m['verb']
    m = _EN.search(prefix)
    if m:
        return prefix[:m.start()] + m['sep'] + (m['verb'] or m['end']) + ' as'
    return None


_ESCAPE = frozenset('\\|&<>[]!*_~' + chr(96) + '@:$^#')


def cell(value):
    if type(value) is not str or not value or value != value.strip() or not value.isprintable():
        raise ValueError('Invalid Markdown table value')
    # Character references keep literal source data from acting as Markdown
    # syntax. Escape each original character once, including literal '&'.
    encoded = []
    for i, char in enumerate(value):
        if char == ' ' and i and value[i-1] == ' ':
            # Keep repeated spaces visible in HTML. A literal NBSP is not
            # printable here, so this can be reversed without ambiguity.
            encoded.append('&#160;')
        elif char in _ESCAPE or (char == '.' and value[max(0, i-3):i].lower() == 'www'):
            encoded.append(f'&#{ord(char)};')
        else:
            encoded.append(char)
    return ''.join(encoded)


def render(spec, values):
    names, fields = spec['sources'], spec['fields']
    zh = (spec.get('compare64') or spec.get('compare65')) == 'zh'
    if len(values) != len(names) or any(len(row) != len(fields) for row in values):
        raise ValueError('Invalid Markdown table dimensions')
    def row(items):
        return '| ' + ' | '.join(cell(item) for item in items) + ' |'
    rows = [row(['文件' if zh else 'File', *fields]), row(['---'] * (len(fields)+1))]
    rows.extend(row([name, *data]) for name, data in zip(names, values))
    labels = ('一致', '不一致') if zh else ('Match', 'Mismatch')
    rows.append(row(['结论' if zh else 'Result', *(labels[len(set(col)) != 1] for col in zip(*values))]))
    output = '\n'.join(rows)
    if len(output) > 5500 or len(output.encode('utf8')) > 16384:
        raise ValueError('表格过长，请减少文件或字段。 / Select fewer files or fields.')
    return output


def validate(spec, body):
    """Check canonical layout and verdicts. The caller also replays the source evidence."""
    rows = body.split('\n')
    values = [[unescape(c.replace('&#160;', ' ')) for c in line[2:-2].split(' | ')[1:]]
              for line in rows[2:-1]]
    if body != render(spec, values):
        raise ValueError('Unexpected Markdown report layout')
