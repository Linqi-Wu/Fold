"""Parse requests for independent, exact per-field comparisons.

The selection and file list remain the caller's responsibility. A field list
alone (even a list of two fields) never means "compare each across files".
"""
import re
from comparison64 import (_EN, _EPREP, _ESCOPE, _EEQUAL, _ZEQUAL, _ZSCOPE,
                          _ZSHORT, _ZDOC, _quantity, _label)
from lookup58 import Unclear, document_columns

_EACH = r'(?:逐项|逐个|分别|一项一项|逐字段|按字段|一一)'
_CHECK = r'(?:核对|比对|对比|比较|检查|确认|判断|查看|看看)'
_ASK = re.compile(r'^(?:请问|请|麻烦你?)?(?:帮我|替我)?'
                  rf'(?P<before>{_EACH})?(?P<action>{_CHECK})?(?:一下)?(?P<after>{_EACH})?')
_DIFF = re.compile(r'(?:[，,])?(?:这几项|这些字段|其中|分别)?(?:中|里)?(?:哪些|哪几)(?:个|项)?(?:字段|列)?'
                   r'(?:不一致|不同|不一样|有差异|不相同|不匹配)$')
_EN_ASK = re.compile(r'^(?:(?:could|can|would) you )?(?:please )?',re.I)
_DISTINCT = re.compile(r'\b(?:differ|differs|individually|separately|distinct|normalized?|respectively|separate|'
                       r'ignore|strip|change|convert|minus|without|sum|send|email|e-mail|then|next|else|different)\b|'
                       r'哪些|各自|一致|相同|是否|比对|分别|逐项|不同|差异|匹配|字段|发送|转发|附带|去除|省去|转换|合计|至少|最多',re.I)
_AMBIGUOUS = re.compile(
    rf'{_EACH}(?:{_CHECK}|.{{0,75}}(?:一致|差异|不同|相同|匹配|相符))|哪些(?:项|字段)?(?:不同|不一致)|'
    r'\b(?:compare|check|verify|confirm)\b.{0,160}\b(?:each of|individually|separately|field[- ]by[- ]field)\b|'
    r'\b(?:check|confirm|do|does|verify|are)\b.{0,180}\bmatches\b|'
    r'\bwhich\b.{0,96}\b(?:differ|mismatch|do not match)\b',re.I)


def _parse_zh(text):
    head=_ASK.match(text)
    each=head['before'] or head['after']
    action=head['action']
    body=text[head.end():].strip()
    scope=_ZSCOPE.match(body) or _ZSHORT.match(body)
    if scope and re.fullmatch(_ZDOC,scope[0]):
        scope=None
    if scope:
        body=body[scope.end():]
        if not action:
            extra=_ASK.match(body)
            action=extra['action']
            each=each or extra['before'] or extra['after']
            body=body[extra.end():]
    end=_ZEQUAL.search(body)
    diff=_DIFF.search(body)
    if diff:
        body=body[:diff.start()]
    elif end:
        body=body[:end.start()].rstrip()
        marker=re.search(_EACH+r'$',body)
        if marker:
            each=True
            body=re.sub(r'(?:是否|是不是)$','',body[:marker.start()])
    if not diff and not ((each and (end or action)) or
                         (scope and end and (action or end['check'] or end['ask']))):
        return
    body=re.sub(r'^(?:这些|以下|下列)?字段[:：]?\s*','',body)
    body=re.sub(r'(?:的)?(?:原值|原文)$','',body)
    return body,[scope['n']] if scope else [],'zh'


def _parse_en(text):
    text=text[_EN_ASK.match(text).end():]
    listed=re.fullmatch(rf'which (?:of (?:the following|these) )?(?:fields|values) (?:differ|do not match|are different) {_EPREP} ({_ESCOPE}):\s*(.+)',text,re.I)
    if listed:
        text=f'Which of {listed[2]} differ across {listed[1]}'
    pre=re.fullmatch(rf'{_EPREP} ({_ESCOPE}),\s*(.+)',text,re.I)
    scope=None
    if pre:
        scope,text=pre.groups()
    post=re.fullmatch(rf'(.+?) {_EPREP} ({_ESCOPE})',text,re.I)
    if post:
        if scope:
            return
        text,scope=post.groups()
    raw=None
    # Require explicit field-wise intent or a shared document scope.
    shared=re.fullmatch(rf'do ({_ESCOPE}) (?:all )?(?:have|share|show|use) (?:the same|identical) (.+)',text,re.I)
    difference=re.fullmatch(r'which (?:of )?(?:these )?(?:fields?[: ]+)?(.+?) (?:differ|do not match|are different|mismatch)',text,re.I)
    direct=re.fullmatch(r'(?:compare|check|verify) (?:each of |each field[: ]+|the following fields?[: ]+)(.+)',text,re.I)
    if shared and not scope:
        scope,raw=shared.groups()
    elif difference or direct:
        raw=(difference or direct)[1]
    else:
        end=rf'(?:each |both )?(?:{_EEQUAL}|match)(?: individually| separately)?'
        question=(re.fullmatch(rf'(?:are|do) (.+?) {end}',text,re.I)
                  or re.fullmatch(rf'(?:check|verify|confirm) (?:whether|if|that) (.+?) (?:are )?{end}',text,re.I)
                  or re.fullmatch(r'(?:compare|check|verify) (.+?) (?:separately|individually|field by field)',text,re.I))
        if not question:
            return
        raw=question[1]
        inner=re.fullmatch(rf'(.+?) {_EPREP} ({_ESCOPE})',raw,re.I)
        if inner:
            if scope:
                return
            raw,scope=inner.groups()
        if not scope and not re.search(r'\b(?:separately|each|individually|field by field|both match)\b',text,re.I):
            return
    raw=re.sub(r'^(?:the )?(?:values? (?:of|for) (?:the )?)?(?:fields?[: ]+)?','',raw,flags=re.I)
    raw=re.sub(r' (?:separately|individually|field by field)$','',raw,flags=re.I)
    return raw,re.findall(rf'\b(?:both|{_EN})\b',scope or '',re.I),'en'


def parse(body,count):
    if (type(body) is not str or not 1<=len(body)<=480 or not body.isprintable()
            or type(count) is not int or not 1<=count<=6):
        return
    text=re.sub(r'^(?:只读|read[- ]only)\s*[.。:：,，]\s*','',body.strip(),count=1,flags=re.I)
    text=re.sub(r'[?？。.!！]$','',text).strip()
    if not text or re.search(r'[。！？!?;；.<>|｜]',text):
        return
    parts=_parse_zh(text) or _parse_en(text)
    if not parts:
        return
    raw,tokens,language=parts
    labels=document_columns(raw,language=='en')
    if not labels or len(labels)<2:
        return
    if language=='en' and re.search(r'\bboth match\b',text,re.I) and len(labels)!=2:
        return
    for name in labels:
        if _DISTINCT.search(name) or _label(name,language=='en')!=name:
            return
    _quantity(tokens,count)
    return labels,language


def guard(body):
    if _AMBIGUOUS.search(body):
        raise Unclear('请按原文字段逐项核对，其他要求请单独说明。 / Compare each exact label separately from other requests.')
