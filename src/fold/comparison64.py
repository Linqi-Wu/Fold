"""Recognize exact, single-field equality questions on an already bound selection.

No file access or name inference. A successful parse never authorizes reading,
choosing a subset, normalizing values or deciding which record is correct.
"""
import re

from lookup58 import Unclear, document_columns, outside


_COUNTS = {s: i for i, s in enumerate('zero one two three four five six seven eight nine ten'.split())}
_COUNTS.update({s: i for i, s in enumerate('零一二三四五六七八九十')})
_COUNTS.update({'两': 2, 'both': 2})
_ZN = r'(?:[0-9]{1,2}|[零一二两三四五六七八九十])'
_EN = r'(?:[0-9]{1,2}|zero|one|two|three|four|five|six|seven|eight|nine|ten)'
_ZDOC = r'(?:文件|文档|材料|资料|附件|单据|记录|报告|原件|文本|清单|表单|表格|订单|合同|账单|来源)'
_EDOC = r'(?:file|document|attachment|source|record|report|note|form|contract|invoice|receipt|text)'
_ZSCOPE = re.compile(
    rf'^(?:在|从|根据|依据)?(?:所选的?|选择的|选中的|已选的?|附带的|所有|全部|每|各)?'
    rf'(?:这|那)?(?P<n>{_ZN}|几|些)?(?:个|份|篇|张)?{_ZDOC}'
    r'(?P<suffix>(?:之间|里面|当中|中|内|里|上)?(?:所列|标注|记录|写明|提到|注明)?(?:的|[，,])?)\s*')
_ZSHORT = re.compile(rf'^(?:这|那)?(?P<n>{_ZN}|几)(?:份|边|者)(?:里|中)?(?:的|[，,])\s*')
_ZASK = re.compile(
    r'^(?:请问|请|麻烦你?|能否|能不能)?(?:帮我|替我)?'
    r'(?P<action>核对|确认|查|对比|比较|比对|检查|判断|看看|看|查查|告诉我|我想知道)?'
    r'(?:一下|下)?\s*')
_ZEQUAL = re.compile(
    r'(?P<check>是否|是不是)?(?:全都|全部|都|全)?(?:完全)?'
    r'(?P<verb>相不相同|一不一样|相不相符|相同|一样|一致|相符|匹配)(?:的)?(?P<ask>吗|么)?$')

_ESCOPE = (rf'(?:(?:both|all)(?: of)? )?(?:(?:these|those|the|my|our) )?(?:{_EN} )?'
           rf'(?:(?:selected|attached|provided) )?{_EDOC}s|(?:each|every) {_EDOC}|both')
_EPREP = r'(?:in|on|across|between|for|among)'
_ECHECK = re.compile(
    r'^(?:(?:can|could|would) you )?(?:please )?'
    r'(?P<check>(?:check|verify|determine|confirm|tell me|see)(?: whether| if| that) )?', re.I)
_EEQUAL = (r'(?:(?:all|both) )?(?:exactly )?(?:the (?:exact )?same|identical|consistent|equal)')
_PAIRED = {'"': '"', "'": "'", '“': '”', '‘': '’', '「': '」'}
# A capturing expression for the label must not absorb a second instruction,
# a partial comparison or a modifier that changes how equality is defined.
_REMAINDER = re.compile(
    r'不|否|无须|无需|勿|未|^别|若|只|仅|除|或|与|和|且|再|并|先|然后|忽略|去掉|'
    r'区分|大小写|大写|小写|首尾|空格|空白|符号|前导|前缀|后缀|小数|四舍五入|数值|数额|'
    r'换算|单位|统一|近似|差不多|语义|意思|脱敏|部分|任意|有些|所有|全部|完全|一样|两者|两边|'
    r'分别|各自|每个|有几|哪个|解释|总结|比较|对照|核对|确认|检查|选择|过期|正确|'
    r'^(?:这|那|它|他们|文件|资料|原件|文档|请|按|在|把|将|用|从|是否|都|能|算|给|返回|先|帮|列|说|读|看|查)|'
    r'的|[零一二两三四五六七八九十0-9](?:个|份|篇|张)|'
    r'\b(?:and|or|but|any|some|either|both|all|none|each|other|these|those|selected|provided|'
    r'every|whether|please|check|checklist|verify|confirm|return|answer|read|compare|tell|'
    r'for|in|of|to|at|on|from|between|across|among|by|with|than|is|are|has|have|does|do|'
    r'it|they|them|their|this|that|my|our|your|its|a|an|the|there|which|what|how|'
    r'^no|no(?!$)|totals?|sums?|averages?|omit|except|ignoring|disregard|disregarding|insensitive|sensitive|uppercase|lowercase|'
    r'zeros?|zeroes|casefold|spaces?|whitespace|units?|converted|rounded?|rounding|numerical|'
    r'numeric|approximately|approximate|similar|equivalent|meaning|partial|exactly|identical|'
    r'consistent|equal|matches|match|values?|fields?|files?|documents?|attachments?|sources?)\b',
    re.I | re.ASCII)


def _label(text, english):
    raw = text.strip()
    if raw and raw[0] in _PAIRED and raw.endswith(_PAIRED[raw[0]]):
        raw = raw[1:-1]
    if not re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}', raw) or raw != raw.strip():
        return
    # In a literal field position, "Order ID" names an identifier. Never
    # treat a general sorting directive as a field or drop its modifiers.
    view = re.sub(r'\b(?:row|line) id\b', 'ID', raw, flags=re.I)
    if re.fullmatch(r'Order (?:ID|Number|No|Code|Date|Status)', raw, re.I):
        view = 'ID'
    if outside(view) or _REMAINDER.search(raw) or re.fullmatch(_ZDOC, raw):
        return
    try:
        labels = document_columns(raw, english)
    except Unclear:
        return
    if labels == [raw]:
        return raw


def _quantity(tokens, count):
    for token in tokens:
        if not token or token in ('几', '些'):
            continue
        number = int(token) if token.isdecimal() else _COUNTS[token.lower()]
        if number != count:
            raise Unclear('问题中的文件数与选择不符，请核对来源。 / Check the number of selected files.')
    if count < 2:
        raise Unclear('比较至少需要两份原件。 / Select at least two files to compare.')


def _chinese(text, count, question):
    end = _ZEQUAL.search(text)
    if not end:
        return
    head = text[:end.start()].rstrip()
    ask = _ZASK.match(head)
    head = head[ask.end():]
    scope = _ZSCOPE.match(head) or _ZSHORT.match(head)
    # Do not discard a prefix that is actually part of a label, e.g. 合同号.
    if scope and re.fullmatch(_ZDOC, scope[0]):
        scope = None
    if scope:
        head = head[scope.end():]
    # An unquoted suffix describes how to compare, never normalize the value.
    head = re.sub(r'(?<=.)(?:的)?(?:原文|原值|逐字)$', '', head)
    if not (question or ask['action'] or end['check'] or end['ask'] or '不' in end['verb']):
        return
    label = _label(head, False)
    if label:
        _quantity([scope['n']] if scope else [], count)
        return label, 'zh'


def _english(text, count):
    ask = _ECHECK.match(text)
    text = text[ask.end():]
    scope = None
    prefix = re.fullmatch(rf'{_EPREP} ({_ESCOPE}),\s*(.+)', text, re.I)
    if prefix:
        scope, text = prefix.groups()
    shared = re.fullmatch(
        rf"(?:do )?({_ESCOPE}) (?:all )?(?:share|have|use|show|list|contain) "
        r"(?:(?:exactly )?the (?:exact )?same|an identical) (?:value for (?:the )?)?(.+)", text, re.I)
    if shared:
        if scope or not (ask['check'] or text.lower().startswith('do ')):
            return
        scope, raw = shared.groups()
    else:
        # A scope may precede the question, follow the label, or follow the verb.
        suffix = re.fullmatch(rf'(.+?) {_EPREP} ({_ESCOPE})', text, re.I)
        if suffix:
            if scope:
                return
            text, scope = suffix.groups()
        if ask['check']:
            clause = re.fullmatch(rf'(.+?) (?:(?:is|are) {_EEQUAL}|(?:all )?match(?:es)?)', text, re.I)
        else:
            clause = (re.fullmatch(rf'(?:is|are) (.+?) {_EEQUAL}', text, re.I) or
                      re.fullmatch(r'(?:do|does) (.+?) (?:all )?match', text, re.I))
        if not clause:
            return
        raw = clause[1]
        inside = re.fullmatch(rf'(.+?) {_EPREP} ({_ESCOPE})', raw, re.I)
        if inside:
            if scope:
                return
            raw, scope = inside.groups()
        raw = re.sub(r'^(?:the )?(?:values? (?:of|for) (?:the )?)?', '', raw, flags=re.I)
    label = _label(raw, True)
    if label:
        tokens = re.findall(rf'\b(?:both|{_EN})\b', scope or '', re.I)
        _quantity(tokens, count)
        return label, 'en'


def parse(body: str, count: int):
    """Return (literal source label, reply language), None, or Unclear for a scope conflict."""
    if (type(body) is not str or not 1 <= len(body) <= 480 or not body.isprintable()
            or type(count) is not int or not 1 <= count <= 6):
        return
    text = re.sub(r'^(?:只读|read[- ]only)\s*[.。:：,，]\s*', '', body.strip(), count=1, flags=re.I)
    question = text.endswith(('?', '？'))
    text = re.sub(r'[?？。.!！]$', '', text).strip()
    pair = re.fullmatch(rf'(?:please )?compare ([^.;!?]+)[.;] (?:are they|are the values) ({_EEQUAL})', text, re.I)
    if pair:
        text = f'Are {pair[1]} {pair[2]}'
    if text and not re.search(r'[。！？!?;；:：.<>|｜]', text):
        return _chinese(text, count, question) or _english(text, count)


_UNCERTAIN = re.compile(
    r'(?:(?:一致|一样|相同|相符|相等|匹配)(?:的)?(?:吗|么|[？?。]|$)|'
    r'(?:是否|是不是|有无|一不|相不)(?:完全|都|全部)?(?:一致|一样|相同|相符|匹配|相等|差异|不同))|'
    r'\b(?:(?:is|are|check|confirm|compare|do|does|verify)\b.{1,180}\b(?:identical|consistent|equal|the same|match|different)|'
    r'compare\b.{1,140}\b(?:send|email|export|upload|post|submit|save|delete|write))\b', re.I)


def guard(body):
    """Do not treat an unsupported exact comparison as a free-form answer."""
    if _UNCERTAIN.search(body):
        raise Unclear('请只指定同一个字段，按各文件的原值比较。 / Ask to compare one exact field across files.')
