"""Compare two records, returning only counts or explicitly requested locations."""
import re

import project56


# The page uses the same two whole-request patterns. Do not infer permission
# to disclose other fields from missing names or from a failed named lookup.
_ZH = (
    r'(?:请)?(?:帮我)?(?:(?:这)?两(?:段(?:文字|文本|原文)|条记录)(?:中|里|之间)?(?:的)?[，, ]*)?'
    r'(?:(?:有)?哪(?:些|几个)(?:字段|项)(?:的值)?(?:不同|不一致|有差异|不相同|不一样|有区别)|'
    r'(?:有)?哪些(?:差异|不同|不同点|区别)|哪里(?:不同|不一样)|'
    r'(?:找出|列出|显示|标出)(?:(?:这)?两(?:段(?:文字|文本|原文)|条记录)(?:中|里|之间)?(?:的)?)?'
    r'(?:所有|全部)?(?:的)?(?:差异|不同点|区别|(?:不同|不一致|有差异|不相同|不一样)的(?:字段|项)))'
    r'[。？?！!]?' )
_EN = (
    r'(?:(?:can|could) you )?(?:please )?'
    r'(?:(?:which|what) fields (?:differ|are different|do not match|are missing or different)|'
    r'(?:what are |show (?:me )?|find |list |identify )(?:all (?:the )?|the )?(?:differences|different fields|mismatched fields|fields that differ)|'
    r'what (?:differs|is different))'
    r'(?: (?:between|in|across) (?:(?:the |these )?two|both) (?:texts|records|passages|snippets))?[.?!]?')


def requested(question):
    text = question.strip()
    return bool(re.fullmatch(_ZH, text) or re.fullmatch(_EN, text, re.ASCII | re.I))


_SUMMARY_ZH = re.compile(
    r'(?:请问[，, ]*)?(?:这)?两条记录(?:是否(?:完全)?(?:一致|相同|一样)|(?:完全)?(?:一致|相同|一样)吗)[。？?]?')
_SUMMARY_EN = re.compile(
    r'(?:do (?:these two|the two|both) records match|are (?:these two|the two|both) records '
    r'(?:identical|the same|equal))[.?]?', re.ASCII | re.I)


def summary_requested(question):
    """An equality question does not authorize returning individual fields."""
    text = question.strip()
    return bool(_SUMMARY_ZH.fullmatch(text) or _SUMMARY_EN.fullmatch(text))


def _parse(text, unsafe):
    # Reuse the comparison parser for every line, including untrusted content,
    # numeric time literals, delimiters, and the exact spelling of field keys.
    names = [project56.record_key(re.split(r'[:：]', s.strip(), maxsplit=1)[0])
             for s in text.splitlines() if s.strip()]
    if not 1<=len(names)<=12 or len({project56._fold(n) for n in names})!=len(names):
        raise ValueError('record size or duplicate label')
    values, conflict = project56._records('Text', text, names, '｜', unsafe, lookup=True)
    if conflict or any(len(items)!=1 for items in values.values()):
        raise ValueError('ambiguous record')
    return {project56._fold(k):(k, *next(iter(values[k].items()))) for k in names}


def differences(left, right, unsafe):
    """Return labels and locations only. A missing field never equals an empty value."""
    a, b = _parse(left, unsafe), _parse(right, unsafe)
    keys = list(a) + [k for k in b if k not in a]
    if len(keys)>12 or a.keys().isdisjoint(b):
        raise ValueError('incompatible records')
    rows = []
    for k in keys:
        label, i, x = a.get(k, (None, None, None))
        other, j, y = b.get(k, (None, None, None))
        if i and j:
            # NFKC/case folding detects collisions but is never enough to
            # establish that non-ASCII labels refer to the same field.
            if label!=other and not (label.isascii() and other.isascii() and label.lower()==other.lower()):
                raise ValueError('ambiguous label')
            if x==y:
                continue
        kind = 'onlyRight' if i is None else 'onlyLeft' if j is None else 'changed'
        rows.append(dict(field=label or other, leftLine=i, rightLine=j, kind=kind))
    return dict(checked=len(keys), rows=rows)
