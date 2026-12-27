"""Pure workspace verification. Only a fresh text proposal can be requested here."""
from hashlib import sha256
import json
import re

import intent55


class Unmet(ValueError):
    """Observable output mismatch, with no authority to change the task."""


# These existing, literal diagnostics refer only to the shape of a proposed body.
SHAPE_ERRORS = frozenset((
    '正文行数不符。', '成品句数不符合要求。', '成品超过指定字数。',
    '实际正文段落或行数不符合要求。', '逐行字段不完整。', '逐行分隔符不符合要求。',
    '每行的字段数量或分隔符与要求不符。', '正文含多余空行。',
    '最后一行与指定内容不一致。', '正文包含用户明确要求排除的文字。'
))
_LAYOUT = re.compile(r'(?:每行|一行|输出|正文|字段)格式(?:为|是|用|按|固定为|[：: ])*[「“"]([^」”"\n]{3,120})[」”"]')
_PAIR = re.compile(r'\s*([\w（）()]{1,24})\s*[:：]\s*(\S[^\r\n]{0,119}?)\s*')


def fingerprint(obj):
    return sha256(json.dumps(obj,ensure_ascii=False,allow_nan=False,
                            sort_keys=True,separators=(',',':')).encode()).hexdigest()


def field_check(goal, docs, content):
    """Check an explicit single-record field layout against unique literal source labels."""
    if (len(docs)!=1 or not re.search(r'(?:只写|仅写|恰好|只要|正文(?:共|为)?)(?:一|1)行', goal)
            or re.search(r'换算|计算|汇总|翻译|改写|替换|缩写|摘要|脱敏|遮挡|打码|隐去|格式化|转换|补充】',goal)):
        return 0
    layouts=_LAYOUT.findall(goal)
    if len(layouts)!=1:
        return 0
    separators=set(re.findall(r'[｜|\t]',layouts[0]))
    if len(separators)!=1:
        return 0
    sep=next(iter(separators))
    fields=[t.strip() for t in layouts[0].split(sep)]
    if not 2<=len(fields)<=12 or len(set(fields))!=len(fields):
        return 0
    source={}
    for line in next(iter(docs.values())).splitlines():
        if not line.strip():
            continue
        match=_PAIR.fullmatch(line)
        if not match or match[1] in source or sep in match[2]:
            return 0
        source[match[1]]=match[2]
    if not all(k in source for k in fields):
        return 0
    if [c.strip() for c in content.split(sep)]!=[source[k] for k in fields]:
        raise Unmet('输出字段与原文中同名字段的值或排列不符。')
    return len(fields)


def inspect(intent,goal,docs,content):
    try:
        intent55.validate(intent,content)
    except ValueError as exc:
        raise Unmet(str(exc)) from exc
    fields=0
    if intent['strategy']!='sheet':
        fields=field_check(goal,docs,content)
    return fields


def finish(intent,goal,docs,proposal,authorize,repair,guard,event):
    """At most one clean recomposition before writing. No automatic retry of an action."""
    attempts=[]
    for turn in range(2):
        guard()
        attempts.append(fingerprint(proposal))
        try:
            checked=authorize(proposal)
            inspect(intent,goal,docs,checked)
        except ValueError as exc:
            allowed=(isinstance(exc,Unmet) or (type(exc) is ValueError and str(exc) in SHAPE_ERRORS))
            if not allowed or repair is None:
                raise
            if turn or intent['strategy']=='sheet':
                raise Unmet(str(exc)) from exc
            # Never feed a rejected body back into a new prompt.
            guard()
            event('workspace content correction '+attempts[0])
            proposal=repair(str(exc)[:128])
        else:
            guard()
            event('workspace constraints accepted '+str(len(intent['checks'])))
            return checked,attempts
    raise Unmet('未通过内容校验。')


def proof(intent,goal,docs,content,route,attempts):
    fields=inspect(intent,goal,docs,content)
    return dict(strategy=intent['strategy'],rules=len(intent['checks']),fields=fields,
                contract=fingerprint(intent),route=route,accepted=fingerprint(content),
                proposals=attempts)


def replay(intent,goal,docs,content,route,evidence):
    if not isinstance(evidence,dict):
        raise Unmet('缺少交付检查记录。')
    attempts=evidence.get('proposals')
    if (type(attempts) is not list or len(attempts)>2 or
        any(type(x) is not str or not re.fullmatch('[0-9a-f]{64}',x) for x in attempts) or
        fingerprint(evidence)!=fingerprint(proof(intent,goal,docs,content,route,attempts))):
        raise Unmet('交付检查记录发生变化。')
