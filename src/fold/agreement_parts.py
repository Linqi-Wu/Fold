"""Literal, composable parts of a conditional copy. No I/O or model calls.

The caller owns the single request. Bind a complete span or leave it to the
ordinary clause parser. References constrain an existing field or count,
never manufacture a label, a permission or a missing equality condition.
"""
import re

import agreement as a


# A quoted list and a quoted field are indivisible. In particular, do not
# strip verbs, modal particles or relative clauses from bare filenames.
_LIST = r'\s*'+a._GROUP+r'\s*'
_FIELD = r'\s*(?P<label>'+a._LABEL+r')\s*'
_LOCATION = a._PLACE+r'?的'
_LOOK = r'(?:对照|核对|核查|比|比对|核实|对比|比较|检查|校对)(?:一下)?|比一比|对一对|对一下'
_ACTION = r'(?:(?:先|再)?(?:逐份|逐一|分别)?(?:'+_LOOK+r'))'
_SELECTIONS = tuple(re.compile(p,re.I) for p in (
    r'(?:先)?(?:把|将)'+_LIST+_LOCATION+_FIELD+_ACTION+r'吧?',
    r'(?:先)?(?:从|在)'+_LIST+a._PLACE+r'(?:各自|分别|逐份|各)?(?:读取|取出|取|提取|找出|查看)'+_FIELD,
    _ACTION+_LIST+_LOCATION+_FIELD+r'(?:这(?:一)?[项栏列]|字段|的原值)',
    _ACTION+_FIELD+r'在'+_LIST+a._PLACE+r'(?:的)?(?:填写|标注|记录)的(?:原)?值',
    r'(?:关于|核对的(?:是|字段是)|要核对的是)'+_FIELD+r'(?:这一[栏项列])?',
))
# Before a question, a bare modifier can look like part of a field name.
_QUESTION = re.compile(_LIST+r'(?:写的|填的|记录的|标注的|'+_LOCATION+r')'+_FIELD+
                       r'(?:是否|是不是)?(?:完全|逐字|严格)?(?:对得上|一样|相同|一致)吗[？?]',re.I)
_BASIS = re.compile(r'(?:先)?以(?=\s|[「《“"‘\x60])\s*(.+?)\s*为准')
_SCOPE = re.compile(r'^(?:这)?(?P<count>[二两三四五六2-6])(?:处|个|份|边|者)'
                    r'(?:文件|记录|原件|材料|文档)?(?:中|里)?的?')
_ALL = re.compile(r'^(?:各自|每一份|每份|各份|所有|全部)(?:文件|记录|原件|材料|文档)?(?:中|里)?的?')
_VALUE = re.compile(r'(?:(?:所)?(?:写|填|填写|标注|记录)(?:的|得))?(?:原值|原始值|取值|值)?')
_REPEAT = re.compile(_FIELD+r'(?:的?(?:原值|原始值|取值|值))?')
_MODAL = re.compile(r'(?:必须|需要|都得|均须|都要|要|得|须)$')
_STRENGTH = re.compile(r'(?:逐字(?:核对|比较|比对)|(?:连)?(?:空格|标点|大小写)(?:也要|都得|也得)(?:一样|相同|算在内))')
_LAYOUT = re.compile(r'(?:(?:末尾|结尾|最后)?(?:别|不要|不用|不|不得)(?:另)?(?:加|添加|添|带)?'
                     r'(?:换行符?|标题|字段名|别的内容|其他内容)|(?:只|仅)?写'+a._ONCE+r'(?:即可|就好|就行))')
_VERBATIM = re.compile(r'(?:只|仅)?(?:照原样|按原样|原样|原封不动地?)'
                       r'(?:抄录|抄|写入|写)'+a._ONCE+r'(?P<value>'+a._NAME_REFERENCE+r')')
_TRANSFER = re.compile(r'(?P<only>只|仅)?(?:把|将)(?P<value>.+?)'
                       r'(?P<literal>照原样|按原样|原样|原封不动地?)?(?:抄录|抄|写入|写)'+a._ONCE+
                       r'(?:进去|到里面|就好|即可|就行)?')
_VETO = re.compile(r'(?:(?:若|如果|只要|哪怕)?(?:原值)?(?:有(?:任何|一处|一个字)?(?:差别|出入|不同|差异|冲突)|'
                   r'(?:只有)?一(?:处|份)(?:不同|不一样|不一致)|不一致|不相同|不同)|否则)'
                   r'(?:就|也|则)?(?:到此为止|停止|(?:别|不用|不|不要)(?:写入|写|创建|新建|建|生成|保存)(?:新?文件)?了?)')
_VETO_FIELD = re.compile(r'(?:若|如果|只要)(?P<label>'+a._LABEL+r'|[A-Za-z\u3400-\u9fff]\w{0,39})'
                         r'有(?:出入|差别|差异|冲突|不同)')
_QUANTITY = re.compile(r'^(?:这)?([一二两三四五六七八九十\d]+)(?:份|个|处|边|者)')

# Parse complete declarations. A caption can bind a count, a literal field
# and a list at once. The same bindings must agree with later clauses.
_FILE_KIND = r'(?:来源文件|源文件|输入文件|原件|来源|文件|文档|材料)'
_NUMBER = r'(?P<number>[二两三四五六2-6])(?:份|个)'
_SET = r'(?:这?'+_NUMBER+_FILE_KIND+r'?|'+_FILE_KIND+r')'
_CAPTION = re.compile(
    r'(?:(?:先|请|帮我)?(?:核对|检查|看|查看|读取|比较|比对))?(?:以下|下列)?'+_SET+
    r'\s*(?:(?:分别)?(?:是|为)|如下)?\s*[:：]?\s*')
_EXPLICIT = re.compile(r'(?:我?(?:想|要|需要)?(?:核对|比较|比对|看|关心|关注)的是|'
                       r'(?:核对|比较|比对)?字段(?:名)?(?:是|为|[:：]))\s*(?P<label>.+)')
_WITH_FIELD = re.compile(a._INSPECT+r'\s*'+_SET+r'\s*'+_LOCATION+
                         r'\s*(?P<label>[^：:]+?)\s*[:：]\s*')
_EXAMINE = re.compile(r'(?:先)?(?:帮我|帮忙)?(?:看一下|看看|查阅|查看|读一下|读|读取)'
                      r'(?=\s|[「《“"‘\x60])\s*')
_POST = re.compile(r'(?:按照?|根据)(?:以下|下列|如下)?条件\s*'
                   r'(?P<action>(?:新建|创建|生成)\s*(?:一个|一份)?(?:名为|叫做?|新文件)?\s*'
                   +a._QUOTED_FILE+r')\s*[:：]\s*(?P<rule>.+)',re.I)


def caption(text):
    match=_WITH_FIELD.match(text)
    if match:return match
    match=_CAPTION.match(text)
    if match and match[0].rstrip().endswith(('是','为','如下',':','：')):
        return match


def source_blocks(goal):
    """Join a list only under a complete, explicit source heading."""
    if '\n' not in goal and '\r' not in goal:return goal
    lines=goal.splitlines()
    result=[]
    index=0
    while index<len(lines):
        line=lines[index]
        index+=1
        head=caption(line.strip())
        if not (head and head.end()==len(line.strip()) and line.rstrip().endswith(('：',':'))):
            result.append(line)
            continue
        items=[]
        marker=None
        while index<len(lines):
            token=lines[index].strip()
            bullet=re.match(r'([-*•])\s+',token)
            item=token[bullet.end():] if bullet else token
            if not a._FILE.fullmatch(item):break
            current=bullet[1] if bullet else ''
            if marker is not None and marker!=current:raise a.Unclear(a._SOURCES)
            marker=current
            items.append(item)
            index+=1
        if items and not 2<=len(items)<=6:raise a.Unclear(a._SOURCES)
        result.append(line+'、'.join(items))
    return '\n'.join(result)


def declaration(request, text):
    if post:=_POST.fullmatch(text):
        condition=post['rule']
        test=a._TEST.search(condition)
        if (not test or request.destination(post['action']) or
                re.search(r'是否|是不是',condition)):
            raise a.Unclear(a._EQUAL)
        request.compare(condition,test)
        return True
    # Labels have a separate declaration syntax. Never interpret the tail
    # of a filename or a second action as an independent field.
    if '.' not in text and (field:=_EXPLICIT.fullmatch(text)):
        request.field_name(field['label'])
        return True
    header=caption(text) or _EXAMINE.match(text)
    if not header:return False
    files=a._LIST.fullmatch(text[header.end():])
    if not files or files['tail']:return False
    if number:=header.groupdict().get('number'):request.expect_count(number)
    if label:=header.groupdict().get('label'):request.field_name(label)
    request.sources(files['names'])
    return True


def selection(request, text):
    """Read both operands of a comparison at their original boundaries."""
    if basis:=_BASIS.fullmatch(text):
        group=a._LIST.fullmatch(basis[1])
        if not group or group['tail']:raise a.Unclear(a._SOURCES)
        request.sources(group['names'])
        return True
    question = _QUESTION.fullmatch(text)
    match = question or next((m for p in _SELECTIONS if (m:=p.fullmatch(text))),None)
    if not match:
        return False
    if 'names' in match.groupdict():
        request.sources(match['names'])
    request.field_name(match['label'])
    if question:
        request.once('question')
    return True


def qualifier(request, prefix):
    """Resolve a scoped value expression without interpreting it as a new field."""
    scope = _SCOPE.match(prefix) or _ALL.match(prefix)
    if not scope:
        return False
    tail = prefix[scope.end():].strip()
    # A modal may qualify a value or a quoted label. It must never be
    # stripped to make a different bare field match (e.g. 摘要 vs 摘).
    repeated_bare = request.label and tail == request.label
    value = tail if _VALUE.fullmatch(tail) else _MODAL.sub('',tail).strip()
    if repeated:=_REPEAT.fullmatch(value):
        request.field_name(repeated['label'])
    elif not (_VALUE.fullmatch(value) or repeated_bare):
        raise a.Unclear(a._FIELD)
    if number:=scope.groupdict().get('count'):
        request.expect_count(number)
    return True


def check_quantity(prefix):
    if quantity:=_QUANTITY.match(prefix):
        if quantity[1] not in (*a._NUM, '2','3','4','5','6'):
            raise a.Unclear(a._SOURCES)


def detail(request, part):
    """Formatting, precision and a veto cannot supply a positive write gate."""
    if _VETO.fullmatch(part):
        request.once('veto')
    elif conflict:=_VETO_FIELD.fullmatch(part):
        # A field named only in a veto never selects the field to write.
        if 'veto' in request.seen:raise a.Unclear(a._HINT)
        request.once('conflict')
        request.veto_label=a._literal(conflict['label'])
    elif _STRENGTH.fullmatch(part) or _LAYOUT.fullmatch(part):
        request.once(part)
    elif literal:=_VERBATIM.fullmatch(part):
        request.value(literal['value'],True)
    elif (transfer:=_TRANSFER.fullmatch(part)) and (transfer['only'] or transfer['literal']):
        request.value(transfer['value'],True)
    else:
        return False
    return True
