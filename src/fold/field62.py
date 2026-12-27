"""Bind a read-only field question to an explicit file selection.

Only the words in the request participate in matching. No filesystem, content,
conversation state or inferred values. Existing entity-per-document lookups
are tried separately, with the same scope checks.
"""
import re
from lookup58 import Unclear, document_columns, outside


_ZDOC = r'(?:文件|文档|材料|资料|附件|报告|原件|记录|文本|清单|表单|表格|账单|合同|订单|单据)'
_EDOC = r'(?:file|document|record|report|attachment|text|source|list|contract|invoice|form|receipt|note)'
_NUMBER = {'one':1, 'both':2, 'two':2, 'three':3, 'four':4, 'five':5, 'six':6,
           'seven':7, 'eight':8, 'nine':9, 'ten':10, '两':2,
           **{s:i for i,s in enumerate('零一二三四五六七八九十')}}
_NUM = r'(?:[0-9]{1,2}|[零一二两三四五六七八九十]|one|two|both|three|four|five|six|seven|eight|nine|ten)'
_COUNT = re.compile(rf'(?P<zh>[零一二两三四五六七八九十\d]{{1,2}})(?:个|份|篇|张){_ZDOC}|'
                    rf'\b(?P<en>{_NUM}) (?:selected |attached )?{_EDOC}s?\b',re.I)
_SINGULAR = re.compile(rf'(?:这|那|某)(?:个|份|篇|张){_ZDOC}|'
                       rf'\b(?:my|the|that|this|a|an) (?:attached |selected )?{_EDOC}\b'
                       r'(?=$|[^\w ]| (?:that|which|where|from|for|of|to|and|in|above|below|says?|is|has)\b)',re.I)
_PLURAL = re.compile(rf'(?:这些|那些|这几份|那几份|几份){_ZDOC}|\b(?:those|these|my|the) (?:selected |attached )?{_EDOC}s\b',re.I)
_Z_SCOPE = re.compile(
    rf'^(?:从|在|根据|依据|核对|查看|查阅|读取|看看|看一下|看下|以)?'
    rf'(?:我(?:的)?|已选的?|所选的?|选中的?|随附的?)?(?:这|那|某|本|各|每)?'
    rf'(?:一|[零二两三四五六七八九十\d]{{1,2}}|些|几)?(?:份|个|张|篇)?{_ZDOC}'
    r'(?:当中|里面|里|中|内|上)?(?:写明|列出|标注|注明|提到|记录|写|列)?(?:分别|各自)?(?:的|[,，]\s*|(?=请|告诉|帮我|查|列|显示|给出))')
_EN_SCOPE = (rf'(?:(?:each|every|all)(?: of)? )?(?:(?:the|this|that|my|these|those|a|an) )?'
             rf'(?:{_NUM} )?(?:attached |selected )?{_EDOC}s?')
_EN_ASK = re.compile(r"^(?:please )?(?:(?:what|who|which) (?:is|are)|(?:what|who)['’]s|"
                     r"(?:tell|show|give)(?: me)?|list|extract|find|identify|provide|check) (.+)$",re.I)
_Z_ACTION = re.compile(r'^(?:请问|请|麻烦你?|帮我|能帮我)?(?:帮我)?(?:分别|各自|逐份|逐个|依次)?'
                       r'(?:告诉我|给我|帮我找|查一下|查查|找一下|核对一下|提取|列出|列一下|给出|显示|提供|我想知道)?')
_Z_END = re.compile(r'(?:分别|各自|各)?(?:(?:是|为)(?:谁|什么|哪位|哪个|多少|哪些|几号|哪天)|呢)$')
_OTHER = re.compile(
    r'每|各|分别|逐份|逐个|这份|那份|这些|那些|附件|文档|文件|资料|材料|报告中|有何|有什么|为何|'
    r'怎么|如何|为什么|吗$|说了|讲了|意思|概览|内容$|概要|摘要|详情|全文|全部|所有|翻译|'
    r'帮我|麻烦|给我|笑话|故事|一段|一首|^一个|^一些|^谁是|^哪个|^有什么|里面|原文|'
    r'什么|哪[一位个些]|^你|^我|^他|^她|^它|文件名|原件名|合同中|这张|哪个|有几|'
    r'\b(?:about|why|where|how|whether|else|another|between|into|against|other|whose|difference|'
    r'a|an|my|your|you|we|our|file ?name|joke|story|some|advice|ideas?|contents?|overview|details|description of|meaning|purpose|everything|all|according|'
    r'listed|mentioned|recorded|shown|written|found|related|selected|attached|says?|including)\b',re.I)


def check_scope(body, count):
    """Reject contradictory document counts before computing file digests."""
    text=' '.join(body.split())
    for m in _COUNT.finditer(text):
        raw=next(s for s in m.groups() if s).lower()
        stated=int(raw) if raw.isdecimal() else _NUMBER.get(raw)
        if stated!=count:
            raise Unclear('问题中的文件数与选择不符，请核对来源。 / The file count does not match your selection.')
    if (count!=1 and _SINGULAR.search(text)) or (count==1 and _PLURAL.search(text)):
        raise Unclear('请核对问题和已选原件的数量。 / Check whether you meant one file or several.')


def _chinese(text):
    # Allow polite/request words on either side of the reference to the file.
    a=_Z_ACTION.match(text)[0]
    text=text[len(a):]
    who=text.startswith('谁是')
    if who:
        text=text[2:]
    scope=_Z_SCOPE.match(text)
    b=''
    if scope:
        text=text[scope.end():]
        b=_Z_ACTION.match(text)[0]
        text=text[len(b):]
    ending=_Z_END.search(text)
    if ending:
        text=text[:ending.start()]
    else:
        if not who and not re.search('告诉我|列出|列一下|显示|查一下|查查|给出|提供|提取|找一下|我想知道',a+b):
            return
    return text, bool(scope)


def _english(text):
    inverted=re.fullmatch(rf'(?:what|which) (.+?) (?:is|are) (?:in|on) {_EN_SCOPE}',text,re.I)
    if inverted:
        return inverted[1],True
    head=re.fullmatch(rf'(?:in|from|for|according to|based on) ({_EN_SCOPE}),\s*(.+)',text,re.I)
    ask=_EN_ASK.fullmatch(head[2] if head else text)
    if not ask:
        return
    fields=ask[1]
    possessive=re.fullmatch(rf"({_EN_SCOPE})[’']s (.+)",fields,re.I)
    if possessive and not head:
        return possessive[2],True
    tail=re.fullmatch(rf'(.+?)(?: (?:listed|shown|given|found|stated|specified|recorded|mentioned))? '
                      rf'(?:in|of|on|for|from) ({_EN_SCOPE})',fields,re.I)
    if head and tail:
        return
    return tail[1] if tail else fields, bool(head or tail)


def parse(body, count):
    """Return one to six literal labels, or None outside file-field questions."""
    if (type(body) is not str or not body.isprintable() or not 1<=len(body)<=480
            or type(count) is not int or not 1<=count<=6):
        return
    text=re.sub(r'^(?:只读|read[- ]only)\s*[.。:：,，]\s*','',body.strip(),count=1,flags=re.I)
    text=re.sub(r'[?？。.!！]$','',text).strip()
    text=re.sub(' +',' ',text)
    # Row ID and Line ID are literal labels. A row layout or count still
    # belongs to the separate formatting and calculation paths.
    view=re.sub(r'\b(?:row|line) id\b','ID',text,flags=re.I)
    if not text or outside(view) or re.search(r'[。！？!?;；:：.<>|｜]',text):
        return
    check_scope(text,count)
    english=text[0].isascii()
    split=_english(text) if english else _chinese(text)
    if not split:
        return
    body,scoped=split
    if not body or _OTHER.search(body):
        return
    if count>1 and re.search(r'总(?:金额|价|量|数|额|费用)',body):
        return
    fields=document_columns(body,english)
    if fields and not scoped and count>1:
        raise Unclear('已选多份文件，请指明逐份查询或只选一份。 / Ask for each file or choose just one.')
    return fields
