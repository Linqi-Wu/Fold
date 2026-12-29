"""Literal, composable parts of a conditional copy. No I/O or model calls.

The caller owns the single request. Bind a complete span or leave it to the
ordinary clause parser. References constrain an existing field or count,
never manufacture a label, a permission or a missing equality condition.
"""
import re
from dataclasses import dataclass

import agreement as a


# A quoted list and a quoted field are indivisible. In particular, do not
# strip verbs, modal particles or relative clauses from bare filenames.
_LIST = r'\s*'+a._GROUP+r'\s*'
_FIELD = r'\s*(?P<label>'+a._LABEL+r')\s*'
_LOCATION = a._PLACE+r'?的'
# In a file-by-file instruction, every field owns its own file. Do not
# flatten the literals into two lists or infer a field from the first one.
_ONE = r'\s*(?P<source>'+a._QUOTED_FILE+r')\s*'
_CELL = re.compile(_ONE+_LOCATION+_FIELD, re.I)
_TAKE = re.compile(a._SEQUENCE+r'(?:从|在)'+_ONE+a._PLACE+
                   r'(?:取出|提取|读取|查看|取)'+_FIELD, re.I)
_CELLS = re.compile(r'(?:'+a._INSPECT+r'|'+a._READ+r')\s*')
_JOIN_CELL = re.compile(a._JOIN)


def paired_fields(request, text):
    """Consume an entire comparison list or one complete extraction clause."""
    cells=[]
    if single:=_TAKE.fullmatch(text):
        cells.append(single)
    elif intro:=_CELLS.match(text):
        pos=intro.end()
        while pos<len(text):
            match=_CELL.match(text,pos)
            if not match or len(cells)>=6:return False
            cells.append(match)
            if match.end()==len(text):break
            join=_JOIN_CELL.match(text,match.end())
            if not join or join.end()==len(text):return False
            pos=join.end()
        if not cells:return False
    else:return False
    # Repeated lookups form a single leading group. A later read may
    # depend on the comparison or on approval of another operation.
    if request.target or request.seen-{'inputs','paired-fields'}:
        raise a.Unclear(a._SOURCES)
    if 'paired-fields' not in request.seen:
        request.once('inputs')
        request.once('paired-fields')
    if len(cells)>1:
        if request.names:raise a.Unclear(a._SOURCES)
        request.once('closed-set')
    for cell in cells:
        request.field_name(cell['label'])
        request.names.append(a._literal(cell['source']))
    return True
_LOOK = r'(?:对照|核对|核查|比|比对|核实|对比|比较|检查|校对)(?:一下)?|比一比|对一对|对一下'
_ACTION = r'(?:(?:先|再)?(?:逐份|逐一|分别)?(?:'+_LOOK+r'))'
# Conversational introductions identify operands, never a comparison rule
# or permission to write. Require quoted boundaries and an independent gate.
_FOCUS_SET = re.compile(
    r'(?:(?:劳驾|有劳|麻烦)(?:你|您)?(?:帮我|帮忙)?|帮忙|帮我)?'
    r'(?:(?:先)?(?:瞧瞧|看一看|看下|看一下|查一查|查一下|对一对|核对一下)|'
    r'(?:我|我们)(?:关心|关注|在意|想核对|想比较|要查)(?:的)?是[：:]?)'
    +_LIST+_LOCATION+_FIELD+r'(?:这(?:一)?[项栏列]|字段|的原值)?', re.I)
# A complete, quoted comparison can place the verb before or after the
# operands. Keep every modifier outside those boundaries unconsumed.
_INTRO = r'(?:(?:我|我们)?(?:想|希望)?请(?:你|您)?(?:帮我|帮忙)?\s*)?'
_PRE_CHECK = re.compile(_INTRO+_ACTION+_LIST+_LOCATION+_FIELD, re.I)
_POST_CHECK = re.compile(_INTRO+r'(?:先)?(?:拿|把|将)'+_LIST+
                          r'(?:'+_LOCATION+_FIELD+r'(?:放在一起)?)?'+_ACTION+r'吧?', re.I)
_SELECTIONS = tuple(re.compile(p,re.I) for p in (
    r'(?:先)?(?:把|将)'+_LIST+_LOCATION+_FIELD+_ACTION+r'吧?',
    r'(?:先)?(?:从|在)'+_LIST+a._PLACE+r'(?:各自|分别|逐份|各)?(?:读取|取出|取|提取|找出|查看)'+_FIELD,
    _ACTION+_LIST+_LOCATION+_FIELD+r'(?:这(?:一)?[项栏列]|字段|的原值)',
    _ACTION+_FIELD+r'在'+_LIST+a._PLACE+r'(?:的)?(?:填写|标注|记录)的(?:原)?值',
    r'(?:关于|核对的(?:是|字段是)|要核对的是)'+_FIELD+r'(?:这一[栏项列])?',
))
# Before a question, a bare modifier can look like part of a field name.
_QUESTION = re.compile(r'(?:(?:能|可以)?(?:帮忙|帮我)?'+a._INSPECT+r')?'+_LIST+r'(?:写的|填的|记录的|标注的|'+_LOCATION+r')'+_FIELD+
                       r'(?:是否|是不是)?(?:完全|逐字|严格)?(?:对得上|一样|相同|一致)吗[？?]',re.I)
_POLITE = re.compile(r'(?:请|帮忙|帮我|麻烦你)?(?P<selection>'+a._INSPECT+
                     r'(?=\s|[「《“"‘\x60])\s*'+a._NAMES+
                     r'\s*'+_LOCATION+_FIELD+r')好[么吗][？?]',re.I)
# A question may establish the operands without establishing the operation.
# It cannot supply the positive creation condition, field or output.
_ASK_SET = re.compile(r'(?:能|可以)(?:帮忙|帮我)?(?:先)?(?:把|将)'+_LIST+_ACTION+r'吗[？?]',re.I)
_PERSONAL_USE = re.compile(r'(?:我|我们)(?:今天|明天|后天|今晚|明早|下周|这周|稍后|一会儿?)'
                           r'(?:上午|下午|早上|晚上)?(?:就)?(?:需要用到?|要用到?|会用到?)')
_BASIS = re.compile(r'(?:先)?以(?=\s|[「《“"‘\x60])\s*(.+?)\s*为准')
_DOCUMENT = r'(?:来源文件|源文件|输入文件|来源|文件|记录|原件|材料|文档)'
_UNIT = r'(?:处|个|份|边|者)'
_SCOPE = re.compile(r'^(?:这)?(?P<count>[二两三四五六2-6])'+_UNIT+_DOCUMENT+r'?'+a._PLACE+r'?的?')
_ALL = re.compile(r'^(?:各自|每一份|每份|各份|所有|全部)'+_DOCUMENT+r'?'+a._PLACE+r'?的?')
_VALUE = re.compile(r'(?:(?:所)?(?:写|填|填写|标注|记录)(?:的|得))?(?:原值|原始值|取值|值)?')
_REPEAT = re.compile(_FIELD+r'(?:的?(?:原值|原始值|取值|值))?')
_INVERTED = re.compile(_FIELD+r'在\s*(?P<scope>.+)')
_MODAL = re.compile(r'(?:全都|全部|都|均)?(?:必须|需要|应当|要|得|须)$')
_STRENGTH = re.compile(r'(?:逐字(?:核对|比较|比对)|(?:连)?(?:空格|标点|大小写)(?:也要|都得|也得)(?:一样|相同|算在内))')
_LAYOUT = re.compile(r'(?:(?:末尾|结尾|最后)?(?:别|不要|不用|不|不得)(?:另)?(?:加|添加|添|带)?'
                     r'(?:换行符?|标题|字段名|别的内容|其他内容)|(?:只|仅)?写'+a._ONCE+r'(?:即可|就好|就行))')
_TRANSFER = re.compile(r'(?P<only>只|仅)?(?:把|将)(?P<value>.+?)'
                       r'(?P<literal>照原样|按原样|原样|原封不动地?)?(?:抄录|抄|写入|写)'+a._ONCE+
                       r'(?:进去|到里面|就好|即可|就行)?')
_FRONTED = re.compile(r'(?P<value>'+a._NAME_REFERENCE+r')(?:只|仅)写入?'+a._ONCE+r'(?:即可|就好|就行)?')
_QUANTITY = re.compile(r'^(?:这)?([一二两三四五六七八九十\d]+)'+_UNIT)

# The mismatch is a separate branch. Only a complete prohibition in that
# branch can be consumed. A following sentence is never part of the branch.
_NEGATIVE = r'(?:不同|不(?:完全|逐字|严格)?(?:一样|相同|一致|相等|匹配|相符)|对不上|不满足)'
_DIFFERENCE = (r'(?:(?:有|发现|存在)(?:任何|一处|一个字|一个)?(?:差别|差异|出入|不同|冲突|不一致)|'
               r'(?:(?:只有|有|任|任意|(?:有)?任何)?一(?:份|处|个字))?'+_NEGATIVE+r')')
_CONFLICT = (r'(?:否则|要不然|(?:如果|若|如|要是|只要|哪怕|一旦)?(?P<subject>[^，,]{0,96}?)'
             +r'(?:只要)?'+_DIFFERENCE+r'(?:时|的话)?)')
_NO_WRITE = (r'(?:什么[都也])?(?:别|不要|不得|不用|不)(?:写入|写|动|创建|新建|建|生成|保存|输出|落盘)'
             r'(?:新?文件)?了?')
_STOP = r'(?:停止(?:交付)?|停|到此为止|算了|先搁着)'
_VETO = re.compile(_CONFLICT+r'(?:，|[:：]\s*)?(?:文件)?(?:就|也|则|都)?(?:'
                   +_STOP+r'(?:，(?:也)?'+_NO_WRITE+r')?|'+_NO_WRITE+r'(?:，也'+_NO_WRITE+r')?)')
_BRANCH = re.compile(_CONFLICT)

# Parse complete declarations. A caption can bind a count, a literal field
# and a list at once. The same bindings must agree with later clauses.
_FILE_KIND = r'(?:来源文件|源文件|输入文件|原件|来源|文件|文档|材料)'
_NUMBER = r'(?P<number>[二两三四五六2-6])(?:份|个)'
_SET = r'(?:这?'+_NUMBER+_FILE_KIND+r'?|'+_FILE_KIND+r')'
_INTRO = r'(?:(?:请|麻烦)?(?:帮我|帮忙)?(?:先)?(?:'+a._COMPARE+r'|看|查看|读取)|(?:需要|要)(?:读|读取|查看|核对)的)'
_CAPTION = re.compile(
    r'(?P<intro>'+_INTRO+r')?(?:以下|下列)?'+_SET+
    r'\s*(?:(?:分别)?(?:是|为)|如下)?\s*[:：]?\s*')
_EXPLICIT = re.compile(r'(?:我?(?:想|要|需要)?(?:核对|比较|比对|看|关心|关注)的是|'
                       r'(?P<declaration>(?:核对|比较|比对)?字段名?(?:是|为|[:：])))\s*(?P<label>.+)')
_WITH_FIELD = re.compile(a._INSPECT+r'\s*'+_SET+r'\s*'+_LOCATION+
                         r'\s*(?P<label>[^：:]+?)\s*[:：]\s*')
_EXAMINE = re.compile(r'(?:先)?(?:帮我|帮忙)?(?:看一下|看看|查阅|查看|读一下|读|读取)'
                      r'(?=\s|[「《“"‘\x60])\s*')
_POST = re.compile(r'(?:按照?|根据)(?:以下|下列|如下)?条件\s*'
                   r'(?P<action>(?:新建|创建|生成)\s*(?:一个|一份)?(?:名为|叫做?|新文件)?\s*'
                   +a._QUOTED_FILE+r')\s*[:：]\s*(?P<rule>.+)',re.I)

# The same noun phrase can be the object of an inspection or the subject
# of an equality. Keep literal boundaries even when a count, column marker
# or value description separates the two operands.
_SET_OF_FILES = _LIST+r'(?:这?'+_NUMBER+_DOCUMENT+r'?\s*)?'
# A bare label needs an explicit syntactic slot. Do not make the filename
# grammar less strict or split an arbitrary noun at a final 项, 栏, 列 or 值.
_BARE = r'[A-Za-z\u3400-\u9fff][\w-]{0,39}?'
_MARKER = r'(?:[这那]一?[项栏列]|[这那]个字段|字段)'
_COLUMN_END = r'\s*(?:(?:(?<=[」”》’"\x60])一?[项栏列]|'+_MARKER+r')\s*)?'
_COLUMN = r'\s*(?P<label>'+a._LABEL+'|'+_BARE+r')'+_COLUMN_END
_READING = r'(?:所?(?:填写|标注|记录|写|填)的|的|(?<=[」”》’"\x60栏项列里中内上]))(?:原始值|原值|取值|值)'
_PROPERTY = _COLUMN+r'(?:'+_READING+r')?'
_QUOTED_PROPERTY = _FIELD+_COLUMN_END+r'(?:'+_READING+r')?'
_ASK_COLUMN = re.compile(_PROPERTY)
_DIFFERENCE_QUERY = re.compile(a._ASK_DIFFERENCE+'$')
_SCOPED_PROPERTY = r'(?:以下|下列)?'+_SET+a._PLACE+r'?的'+_PROPERTY
_COUNTED_COLUMN = re.compile(r'(?:'+a._INSPECT+r'|查一下)'+_SCOPED_PROPERTY)
_COUNT_ONLY = re.compile(r'(?:本次|这次)?(?:共有|有|共)'+_NUMBER+_FILE_KIND)
_FILE_SET = re.compile(r'(?:要|需要)?(?:看|读|读取|'+a._COMPARE+r')的(?:就)?是\s*'+_SET_OF_FILES,re.I)
_ORDINAL = {c:i for digits in ('一二三四五六','123456') for i,c in enumerate(digits,1)}
_INDEXED = re.compile(r'(?:来源|源文件|输入文件|原件)\s*([一二三四五六1-6])\s*[:：]\s*('+a._QUOTED_FILE+r')',re.I)
_FOCUS = re.compile(r'(?:(?:我)?(?:只|仅)(?:关心|'+a._INSPECT+r')(?:的是)?|帮忙'+a._INSPECT+r')'+_PROPERTY)
_PRESERVE = re.compile(r'(?:原件|原文件|源文件)(?:都)?(?:请)?(?:保留|保持原样|不要改动|别动)|'
                       r'(?:不要|别|不)(?:改动?|动|修改)(?:原件|原文件|源文件)')
_DIRECT = (_SET_OF_FILES+a._PLACE+r'?(?:所?(?:填写|标注|记录|写|填)的|的|(?<=[里中内上面]))\s*'+_PROPERTY)
_IN_FILES = _SET_OF_FILES+a._PLACE
_IN_SET = r'这?'+_NUMBER+_DOCUMENT+r'?'+a._PLACE
_LOCATED = (_DIRECT,
            *(_COLUMN+r'在'+location+r'(?:'+_READING+r')?' for location in (_IN_FILES,_IN_SET)),
            *(_COLUMN+_READING+r'在'+location for location in (_IN_FILES,_IN_SET)))
_PREDICATES = tuple(re.compile(p,re.I) for p in _LOCATED)
_FETCH_VERB = r'(?:提取|取出|取|读取|查看|'+a._COMPARE+r')'
_FETCH = a._SEQUENCE+_FETCH_VERB+r'\s*'+_PROPERTY
_FROM = r'(?:先)?(?:从|在)'+_IN_FILES
_OPERATIONS = (_COUNTED_COLUMN,_FOCUS)+tuple(re.compile(p,re.I) for p in (
    r'(?:要|需要)?'+a._COMPARE+r'的是\s*'+_DIRECT,
    *(a._INSPECT+r'\s*'+p for p in _LOCATED),
    *(r'(?:先)?(?:把|将)'+p+r'\s*'+_ACTION for p in (*_LOCATED,_PROPERTY)),
    _FROM+r'\s*'+_FETCH,
    a._READ+_SET_OF_FILES+r'(?:并且?|再)\s*'+_FETCH,
    _FETCH+r'吧?',
))
_ASK_INPUTS = re.compile(r'(?:'+a._INSPECT+r'|'+a._READ+r'(?:一下)?|'+_ACTION+r')'+_SET_OF_FILES,re.I)
_ASK_SUBJECTS = (*_OPERATIONS,*_PREDICATES,re.compile(_SCOPED_PROPERTY),_ASK_COLUMN)
_COURTESY = re.compile(r'^(?:你能|能|可以|请|麻烦你?)?(?:帮忙|帮我)?\s*'
                        r'(?=[「《“"‘\x60]|把|将|从|在|查一下|'+a._INSPECT+r'|'+a._READ+r'|'+_ACTION+r')')
_QUERY = re.compile(r'(?:是不是|是否)$')
_VALUE_DESCRIPTION = re.compile(r'(?:填写|填|写|记录|标注)(?:得|的)$')
_LOCATION_HEAD = re.compile(r'(?:请帮我|请|帮我|帮忙|麻烦你|麻烦)?\s*'+_FROM,re.I)
_LOCATION_TAIL = re.compile(_FETCH)
_CONTENT = re.compile(r'^(?:(?:新?文件的?)?(?:正文|内容)(?:要求)?(?:[：:]|中|里|为|是)?|新?文件(?:中|里|内))\s*')
_LABELED_COPY = re.compile(r'(?P<value>'+a._LABEL+r'的?'+a._VALUE+r')(?:只|仅)写入?'+a._ONCE)
_COPY_VALUE = r'(?P<value>'+a._NAME_REFERENCE+r'|'+a._LABEL+r'的?(?:原值|原始值|取值|值))'
_EXACT = r'(?:照原样|按原样|原样|原封不动地?)'
_COPY = r'(?:写入|写|抄录|抄)'
_EXACT_COPY = re.compile(r'(?:只|仅)?'+_EXACT+_COPY+r'(?P<before>'+a._ONCE+r')?'+
                         _COPY_VALUE+r'(?P<after>'+a._ONCE+r')?')
_VALUE_FIRST = re.compile(_COPY_VALUE+_EXACT+r'(?:只|仅)?'+_COPY+a._ONCE)


def join_location(parts):
    """A comma may separate a complete locative from its extraction verb."""
    result=[]
    for part in parts:
        if result and _LOCATION_HEAD.fullmatch(result[-1]) and _LOCATION_TAIL.fullmatch(part):
            result[-1]+=part
        else:
            result.append(part)
    return result


def bind_operand(request, match):
    roles=match.groupdict()
    if match.re is _FOCUS:request.once('single-column')
    if roles.get('reference'):
        # A field question and an imperative must resolve the same source
        # group. Neither the question nor its predicate authorizes creation.
        if match.re is _SET_COLUMN and a._TEST.search(roles['label']):
            raise a.Unclear(a._FIELD)
        refer_to_inputs(request,roles['reference'])
    if roles.get('number'):request.expect_count(roles['number'])
    if roles.get('names'):request.sources(roles['names'])
    if roles.get('label'):request.field_name(roles['label'],parsed=True)


def column_name(token):
    """Consume a whole column phrase at most once, never a literal suffix."""
    if prop:=_ASK_COLUMN.fullmatch(token):return prop['label']
    return token


def ask_operand(part):
    """Reuse only the bounded inspection grammar inside a question.

    A question can bind just the files, just the field, or both. Its
    predicate is consumed here and never reaches the positive gate parser.
    """
    punctuated=part.endswith(('？','?'))
    if not punctuated and not (_DIFFERENCE_QUERY.search(part) or part.endswith(('吗','么'))
                               or (tail:=a._TEST.search(part)) and _QUERY.search(part[:tail.start()].strip())):
        return
    if match:=_QUESTION.fullmatch(part) or _ASK_SET.fullmatch(part):return match
    original=part[:-1] if punctuated else part
    text=_COURTESY.sub('',original,count=1)
    courtesy=text!=original
    polite=text.endswith(('吗','么'))
    if polite:
        text=text[:-1]
        if text.endswith('好') and text[-2:-1] in a._QUOTES.values():text=text[:-1]
    test=a._TEST.search(text)
    ambiguous=False
    if question:=_DIFFERENCE_QUERY.search(text):
        text=text[:question.start()].strip()
        patterns=_ASK_SUBJECTS
    elif test:
        if test['ending']:return
        text=text[:test.start()].strip()
        if not polite and not _QUERY.search(text):return
        ambiguous=(test['strength'] or test['quantifier']) and not _QUERY.search(text)
        text=_QUERY.sub('',text).strip()
        # A written-value predicate needs a visible end of the field.
        if written:=_VALUE_DESCRIPTION.search(text):
            text=text[:written.start()].rstrip()
            if text[-1:] not in a._QUOTES.values():raise a.Unclear(a._FIELD)
        patterns=_ASK_SUBJECTS
    elif polite:
        patterns=(_ASK_INPUTS,*_OPERATIONS)
    else:
        return
    match=next((m for p in (*_REFERENCE_FIELDS,*patterns) if (m:=p.fullmatch(text))),None)
    # In a bare question both "verb + noun" and the full compound may
    # designate a column. A courtesy phrase, delimiter or explicit action
    # construction (e.g. a reduplicated verb) identifies the verb role.
    if match and not courtesy and match.groupdict().get('label') and match['label'][0] not in a._QUOTES:
        intro=text[:match.start('label')]
        if (re.fullmatch(_FETCH_VERB,intro) and not intro.endswith('一下')
                and not re.fullmatch(r'(.)一?\1',intro)):
            raise a.Unclear(a._FIELD)
    if match and ambiguous and text.endswith(match['label']) and match['label'][0] not in a._QUOTES:
        raise a.Unclear(a._FIELD)
    return match


def operand(request, text, *, predicate=False, quantifier=None):
    """Bind after full consumption. Neither use supplies permission to write."""
    if predicate:
        if modal:=_MODAL.search(text):
            if modal[0] in ('要','得') and text[modal.start()-1:modal.start()] not in a._QUOTES.values():
                return False
            text=text[:modal.start()].strip()
    elif a._TEST.search(text) or ('.' not in text and a._DECLARATION.fullmatch(text)):
        return False
    for pattern in (_PREDICATES if predicate else _OPERATIONS):
        if not (match:=pattern.fullmatch(text)):continue
        if (quantifier in ('都','均','全') and match['label'][0] not in a._QUOTES
                and text.endswith(match['label'])):
            raise a.Unclear(a._FIELD)
        bind_operand(request,match)
        return True
    return False


_TOPIC = r'(?:(?:本次|这次)?(?:需要|要)?'+a._COMPARE+r'的|(?:本次|这次)(?:使用|用))'
_SOURCE_HEADERS = tuple(re.compile(pattern+r'\s*') for pattern in (
    _TOPIC+r'(?:这?'+_NUMBER+r')?'+_FILE_KIND+r'(?:分别)?(?:是|为|[:：])',
    _FILE_KIND+r'\s*(?:共计?|有|共有)\s*'+_NUMBER+r'\s*[:：]',
    r'(?:请)?(?:从|在)(?:以下|下列|下面)这?'+_NUMBER+_FILE_KIND+a._PLACE+
    a._INSPECT+_FIELD+r'[:：]',
    r'(?:请)?(?:读取|查看|核对|使用)?(?:下面|以下|下列)这?'+_NUMBER+_FILE_KIND+r'[:：]',
    r'(?:输入|资料)\s*[:：]',
))


def source_header(text):
    """A header introduces a whole quoted list, not a filename prefix."""
    for rule in _SOURCE_HEADERS:
        header=rule.match(text)
        if header and (header.end()==len(text) or text[header.end()] in a._QUOTES):
            return header


def caption(text):
    if header:=source_header(text):return header
    match=_WITH_FIELD.match(text)
    if match:return match
    match=_CAPTION.match(text)
    if match and match[0].rstrip().endswith(('是','为','如下',':','：')):
        return match


def polite_selection(text):
    """A courtesy question can select sources and field, never a write."""
    return _POLITE.fullmatch(text)


def join_veto(parts):
    """Attach a comma-delimited stop only to its own conflict condition."""
    joined=[]
    for part in parts:
        if joined and (_BRANCH.fullmatch(joined[-1]) or _VETO.fullmatch(joined[-1])):
            branch=joined[-1]+'，'+part
            if _VETO.fullmatch(branch):
                joined[-1]=branch
                continue
        joined.append(part)
    return joined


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
            bullet=re.match(r'(?:(?P<number>[一二三四五六1-6])(?P<punct>[.、)])|(?P<bullet>[-*•]))'
                            r'(?:\s+|(?=[「“《‘"\x60]))',token)
            item=token[bullet.end():] if bullet else token
            if not a._FILE.fullmatch(item):break
            if bullet and bullet['number'] and _ORDINAL[bullet['number']]!=len(items)+1:
                raise a.Unclear(a._SOURCES)
            current=(bullet['punct'] or bullet['bullet']) if bullet else ''
            if marker is not None and marker!=current:raise a.Unclear(a._SOURCES)
            marker=current
            items.append(item)
            index+=1
        if items and (not 2<=len(items)<=6 or
                      (source_header(line.strip()) and not all(re.fullmatch(a._QUOTED_FILE,x,re.I) for x in items))):
            raise a.Unclear(a._SOURCES)
        result.append(line+'、'.join(items))
    return '\n'.join(result)


def declaration(request, text):
    # A statement of the speaker's own use is not a scheduling instruction.
    # Other dates, conditions and time filters must still parse independently.
    if _PERSONAL_USE.fullmatch(text):
        request.once('personal-use')
        return True
    if item:=_INDEXED.fullmatch(text):
        request.numbered_source(_ORDINAL[item[1]],item[2])
        return True
    # Bind cardinality even when it precedes the list or qualifies a field
    # declared in a different sentence. A count is not a grant to open files.
    if counted:=_COUNT_ONLY.fullmatch(text):
        request.once('file-count')
        request.expect_count(counted['number'])
        return True
    if group:=_FILE_SET.fullmatch(text):
        if group['number']:request.expect_count(group['number'])
        request.sources(group['names'])
        return True
    if re.fullmatch(r'其他(?:栏|列|字段)(?:不用管|无需核对)',text):
        request.once('other-columns')
        return True
    if _PRESERVE.fullmatch(text):
        request.once('preserve-originals')
        return True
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
    if scoped:=_DECLARED_READING.fullmatch(text):
        bind_operand(request,scoped)
        return True
    if '.' not in text and (field:=_EXPLICIT.fullmatch(text)):
        request.field_name(field['label'],declared=bool(field['declaration']))
        return True
    header=caption(text) or _EXAMINE.match(text)
    if not header:return False
    files=a._LIST.fullmatch(text[header.end():])
    if not files or files['tail']:return False
    # An action followed by 文件为 can also start an unquoted title.
    # Don't shorten a source based on the contents of the workspace.
    if (header.groupdict().get('intro') and header[0][-1] not in '：:'
            and not header[0][-1].isspace() and files['names'][0] not in a._QUOTES):
        raise a.Unclear(a._SOURCES)
    if source_header(text) and not re.fullmatch(a._GROUP,files['names'],re.I):
        raise a.Unclear(a._SOURCES)
    if number:=header.groupdict().get('number'):request.expect_count(number)
    if label:=header.groupdict().get('label'):request.field_name(label)
    request.sources(files['names'])
    return True


_SAME_SET = r'(?:它们|(?:这些|上述|以上|每份|各份|所有)'+_DOCUMENT+r')'
# A collective noun in the *field selector* refers to one earlier group.
# It cannot be used as a count in the creation rule or a file declaration.
_LISTED = r'(?:上面|上文|前面|以上|这里)(?:所)?列(?:出)?的'
_GROUP_REFERENCE = (r'(?:'+_SAME_SET+r'|这(?:一)?组'+_DOCUMENT+r'|这几份'+_DOCUMENT+r'?|'
                    r'这几个'+_DOCUMENT+r'|'+_LISTED+_DOCUMENT+r'|'
                    r'(?:上述|以上|'+_LISTED+r')'+_NUMBER+_DOCUMENT+r'?)')
_SELECT_GROUP = r'(?:请|请帮我|帮我|麻烦你?)?'+a._INSPECT+r'\s*(?P<reference>'+_GROUP_REFERENCE+r')'
_SET_FIELD = re.compile(_SELECT_GROUP+a._PLACE+r'?的'+_QUOTED_PROPERTY)
_SET_COLUMN = re.compile(_SELECT_GROUP+a._PLACE+r'的'+_PROPERTY)
_DECLARED_READING = re.compile(r'(?:我)?(?:要|想|需要)?'+a._COMPARE+r'的是'
                               r'(?P<reference>这'+_NUMBER+_DOCUMENT+r'?)'+a._PLACE+
                               r'(?:所?(?:填|写|填写|标注|记录)的|的)'+_QUOTED_PROPERTY)
_REFERENCE_FIELDS = (_SET_FIELD,_SET_COLUMN,_DECLARED_READING)


def _reference_field(text):
    return next((m for pattern in _REFERENCE_FIELDS if (m:=pattern.fullmatch(text))),None)
_EMBEDDED_GROUP = re.compile(
    r'(?:'+_GROUP_REFERENCE+r'|'+_DOCUMENT+r'|附件|附档)'+a._PLACE+r'?的|'
    r'随(?:信|文|函|件|邮件|消息)?附|转发的|(?:另(?:一)?|那|其余|其他|剩下的)组')


def contains_group(token):
    """An unquoted field cannot smuggle in a second source selection."""
    return bool(_EMBEDDED_GROUP.search(token))
_SET_VALUE = re.compile(r'(?P<reference>'+_SAME_SET+r')'+a._PLACE+r'?的(?:字段)?(?:原值|原始值)')


def refer_to_inputs(request,mention,*,before_target=False):
    # A plural reference can only point back to a complete named set.
    # Lock its size so that later numbered entries cannot silently extend it.
    if not 2<=len(request.names)<=6 or (not before_target and (request.target or 'output' in request.seen)):
        raise a.Unclear(a._SOURCES)
    request.expect_count(str(len(request.names)))
    request.seen.add('same-inputs')
    request.references.append(mention)


def reference_view(text,request):
    """Exclude only proven group mentions from the prior-turn detector.

    Neither the input nor the executable request is rewritten. A second
    occurrence in a title, field, or unknown clause invalidates this view.
    """
    view=text
    for mention in sorted(set(request.references),key=len,reverse=True):
        if text.count(mention)!=request.references.count(mention):return
        if any(mention in value for value in [*request.names,request.label,request.target]):return
        view=view.replace(mention,'#')
    return view


def selection(request, text):
    """Read both operands of a comparison at their original boundaries."""
    if paired_fields(request,text):return True
    if repeated:=_reference_field(text):
        bind_operand(request,repeated)
        return True
    if 'current' in request.seen and request.label and re.fullmatch(r'(?:不用管|无需核对)其他字段',text):
        request.once('single-field')
        return True
    if operand(request,text):return True
    if scoped:=_PRE_CHECK.fullmatch(text) or _POST_CHECK.fullmatch(text):
        request.once('focus-set')
        request.sources(scoped['names'])
        if scoped['label']:request.field_name(scoped['label'])
        return True
    if focus:=_FOCUS_SET.fullmatch(text):
        request.once('focus-set')
        request.sources(focus['names'])
        request.field_name(focus['label'])
        return True
    if basis:=_BASIS.fullmatch(text):
        group=a._LIST.fullmatch(basis[1])
        if not group or group['tail']:raise a.Unclear(a._SOURCES)
        request.sources(group['names'])
        return True
    match = next((m for p in _SELECTIONS if (m:=p.fullmatch(text))),None)
    if not match:
        return False
    if 'names' in match.groupdict():
        request.sources(match['names'])
    request.field_name(match['label'])
    return True


def unframe(prefix,test):
    """A locative framing a gate cannot eat the first character of 在库.txt."""
    if test['ending']=='为前提' and prefix.startswith('以'):
        return prefix[1:].strip()
    if prefix.startswith('只有在') or (prefix.startswith('在') and test['ending']=='的前提下'):
        rest=prefix.split('在',1)[1].strip()
        if not (_SCOPE.match(rest) or _ALL.match(rest) or rest[:1] in a._QUOTES
                or re.fullmatch(a._NAME_REFERENCE,rest)):
            raise a.Unclear(a._FIELD)
        return rest
    return prefix


def qualifier(request,prefix,*,negative=False,before_target=False):
    """Check the subject of a comparison, separately from its polarity."""
    if not negative and (group:=_SET_VALUE.fullmatch(prefix)) and prefix.startswith(('它们','这些','上述','以上')):
        refer_to_inputs(request,group['reference'],before_target=before_target)
        return True
    inverted=_INVERTED.fullmatch(prefix)
    text=inverted['scope'] if inverted else prefix
    scope=_SCOPE.match(text) or _ALL.match(text)
    if inverted and not scope:return False
    tail=text[scope.end():].strip() if scope else text
    # Only strip a modal from a bounded operand. A bare 摘要 may never
    # turn into a reference to a field named 摘.
    modal=None if negative or tail==request.label else _MODAL.search(tail)
    value=tail[:modal.start()].strip() if modal else tail
    label=inverted['label'] if inverted else None
    if not inverted and (repeat:=_REPEAT.fullmatch(value)):
        label=repeat['label']
    elif (not negative and scope and request.label and re.fullmatch(_MARKER,value)
          and value.startswith('这')):
        # A demonstrative points at a field already bound to this group.
        pass
    elif _VALUE.fullmatch(value) or re.fullmatch(a._NAME_REFERENCE,value):
        pass
    elif negative:
        if inverted or not re.fullmatch(r'[A-Za-z\u3400-\u9fff]\w{0,39}',value):
            raise a.Unclear(a._FIELD)
        label=value
    elif not inverted and request.label and (
            value==request.label or re.fullmatch(re.escape(request.label)+r'的?(?:原值|原始值|取值)',value)
            or value==request.label+'的值'):
        if modal and modal[0] in ('要','得'):raise a.Unclear(a._FIELD)
        if scope and scope[0].endswith(('中','里','内','上')):
            raise a.Unclear(a._FIELD)
    else:
        # A failed reference cannot fall through as a newly invented field.
        if scope or (modal and modal[0]!='要') or re.match(a._VALUE,value):
            raise a.Unclear(a._FIELD)
        return False
    if scope and (number:=scope.groupdict().get('count')):
        request.expect_count(number)
    if label:
        if negative:
            request.veto_label=a._literal(label)
        else:
            request.field_name(label)
    return True


def veto(request,part):
    match=_VETO.fullmatch(part)
    if not match:return False
    request.once('veto')
    if match['subject'] and not qualifier(request,match['subject'].strip(),negative=True):
        raise a.Unclear(a._FIELD)
    return True


def check_quantity(prefix):
    if quantity:=_QUANTITY.match(prefix):
        if quantity[1] not in (*a._NUM, '2','3','4','5','6'):
            raise a.Unclear(a._SOURCES)


def body_clause(part):
    """Return only a complete instruction to write an unchanged value."""
    part=re.sub(r'^(?:写入?|抄录)(?:的时候|时)','',part)
    part=_CONTENT.sub('',part,count=1)
    if exact:=_EXACT_COPY.fullmatch(part):
        if bool(exact['before'])==bool(exact['after']):raise a.Unclear(a._BODY)
        return exact['value']
    if exact:=_VALUE_FIRST.fullmatch(part):
        return exact['value']
    if raw:=a._RAW.fullmatch(part):
        if raw['count'] and raw['after']:raise a.Unclear(a._BODY)
        return raw['value']
    if raw:=_FRONTED.fullmatch(part) or _LABELED_COPY.fullmatch(part):
        return raw['value']
    if once:=a._ONCE_ONLY.fullmatch(part):
        return once[1]
    if (transfer:=_TRANSFER.fullmatch(part)) and (transfer['only'] or transfer['literal']):
        return transfer['value']


def detail(request, part):
    """Formatting or precision cannot supply a positive write gate."""
    if part.startswith('也') and _LAYOUT.fullmatch(part[1:]):part=part[1:]
    if _STRENGTH.fullmatch(part) or _LAYOUT.fullmatch(part):
        request.once(part)
    elif value:=body_clause(part):
        request.once('body-instruction')
        request.value(value,True)
    else:
        return False
    return True


_ACCESS_VERB = (r'(?:分别|逐一|逐份)?(?:读|看|翻阅|查看|查阅|提取|取出|从|在|对照|使用|用|'+a._COMPARE+r')')
_ACCESS = re.compile(r'(?:这次|本次)?(?:请|帮我|帮忙|麻烦你?|我想|想要|想)*(?:先|需要|要)?'+_ACCESS_VERB)
_AFTER = re.compile(r'(?:再|才|然后|接着)(?:请|帮我|帮忙|麻烦你?)?'+_ACCESS_VERB)
_GATE = re.compile(a._TEST.pattern.removesuffix('$'))
# 前提是 can explain a creation rule already given. Only an unfinished
# forward condition defers a later source statement until its consequence.
_FORWARD = re.compile(a.FORWARD_CONDITION+r'|若|当|仅在|只在')
_SEGMENT = re.compile(r'[^，。；,;\r\n？?]+[？?]?|[？?]')
_ACCESS_INTRO = re.compile(r'^(?:你能|可以|能|请|帮我|帮忙|麻烦你?|我想|想要|想)+')


def delayed_access(text):
    """Reading after a gate is not permission to read while planning.

    A trailing *declaration* of a source or field is fine. Check verbs
    outside literal names before both parsing and draft suggestion.
    """
    gated=pending=False
    for match in _SEGMENT.finditer(text):
        part=match[0].strip()
        if not part:continue
        view=re.sub(a._QUOTED_FILE+'|'+a._LABEL,'#',part,flags=re.I)
        if gated:
            compact=''.join(view.split())
            if _AFTER.match(_ACCESS_INTRO.sub('',compact,count=1)):
                return True
            if pending:
                # Inspect the same complete question accepted by the binder.
                # A courtesy prefix cannot move a read ahead of a condition.
                try:
                    if ask_operand(part) or _reference_field(part):return True
                except a.Unclear:
                    return True
                if _ACCESS.match(compact) and (re.search(r'\.(?:txt|md)',part,re.I) or caption(part)):
                    return True
        # An unqualified, independent source statement can follow a complete
        # creation rule. A read between an if and its consequence cannot.
        if ((gate:=_GATE.search(view)) and not _VETO.fullmatch(part) and not _BRANCH.fullmatch(part)
                and not view.endswith(('？','?','吗'))):
            gated=True
            clause=_RULE_HEAD.sub('',view,count=1)
            pending=bool((_FORWARD.match(clause)
                          or gate['ending'] in ('时','后','的话','的情况下','的前提下'))
                         and not re.search(a._CREATE,clause))
        elif pending and re.search(a._CREATE,view):
            pending=False
    return False


@dataclass(frozen=True)
class Frame:
    """Span indices refer to the unmodified request, never a rewritten draft."""
    request: object
    spans: tuple
    unresolved: tuple


_SLOT = re.compile(r'(?:(?:要|需要|想)?(?:比较|比对|核对|检查)的?)?(?:字段名?|栏位|核对项|比较项)'
                   r'(?:是|为|[:：])\s*'+_FIELD+r'(?:这?一?[栏项列])?')
_INPUTS = re.compile(r'(?:(?:要|需要)(?:查|核对|比较|查看|读)的)?(?:这?'+_NUMBER+r')?'
                     +_FILE_KIND+r'(?:是|为|[:：])'+_LIST,re.I)
_OUTPUT = re.compile(r'(?:新建|创建|另建)(?:(?:这个|该)?(?:新)?文件|\s*(?:新文件)?'
                     r'(?P<title>'+a._QUOTED_FILE+r'))?',re.I)
_RULE_HEAD = re.compile(r'(?P<kind>新建条件|条件|前提|创建条件)\s*[:：]\s*')
_FRAME_COPY = re.compile(r'(?:(?:新文件的?)?(?:正文|内容)|文件内容|里面)(?:[:：]\s*)?'
                   r'(?:只|仅)(?:原样)?(?:写入?|抄录?|保留|放入?)\s*(?P<before>'+a._ONCE+r')?'
                   r'(?P<value>'+a._NAME_REFERENCE+r')(?P<after>'+a._ONCE+r')?')
_BOUND = re.compile(r'(?:(?:只有当|仅当|只有|若|如果|当)\s*)?'
                    r'(?:(?:这)?(?P<count>[二两三四五六2-6])'+_UNIT+_DOCUMENT+r'?的?|'
                    r'(?:全部|所有|每份|各份)'+_DOCUMENT+r'的?)?'
                    r'(?:字段的?)?(?:原值|原始值|字段值|取值)'+a._TEST.pattern)


# A separate consequence needs a single explicit antecedent. A pass label
# (as opposed to a condition reference) needs a definition of "pass" too.
_LINK = re.compile(
    r'(?:(?:仅当|只有|若|如果|当|在)\s*)?(?:'
    r'满足(?:这项|这一|这个|该|上述|此)?(?:条件|前提)|'
    r'(?:这项|这一|这个|该|上述|此)?(?:条件|前提)(?:成立|满足|得到满足)|'
    r'(?P<pass>(?:核对|比对|检查)?通过))'
    r'(?:时|后|的情况下|的话)?\s*(?=才|再|则|就|方|$)')
_RESULT = re.compile(r'(?:才(?:允许|能|可以|可)?|再|则|就|方可|方能)\s*(?:请)?'
                     r'(?P<action>(?:新建|创建|另建|生成|建立).*)')
_TITLE = re.compile(r'(?P<title>通过条件|通过标准|新建条件|创建条件)\s*[:：]\s*')
_PASS = re.compile(r'(?:才算通过|即为通过)$')


def linked(parts):
    """Resolve one backwards reference. Never skip an intervening clause.

    Consume names, counts, content, vetoes and formatting through the same
    validators used by the ordinary reader. A reference is not an equality
    test and a permission to create is not a permission to inspect later.
    """
    links=[(i,m) for i,p in enumerate(parts) if (m:=_LINK.match(p))]
    if not links:return
    if len(links)!=1:raise a.Unclear(a._EQUAL)
    index,link=links[0]
    tail=parts[index][link.end():]
    action=index if tail else index+1
    if action>=len(parts) or not (result:=_RESULT.fullmatch(tail or parts[action])):
        raise a.Unclear(a._OUTPUT)
    verb=result['action']
    destination=a._DEST.fullmatch(verb) or a._IMPLIED.fullmatch(verb)
    if not destination or destination['before']:raise a.Unclear(a._OUTPUT)
    req=a._Request()
    defined=False
    for i,part in enumerate(parts):
        if i==action:
            if link['pass'] and not defined:raise a.Unclear(a._EQUAL)
            if 'output' in req.seen or 'equality' not in req.seen:raise a.Unclear(a._OUTPUT)
            if req.destination(result[0]):raise a.Unclear(a._OUTPUT)
            if not req.target and verb.endswith(('这个文件','该文件')):raise a.Unclear(a._OUTPUT)
            if destination.groupdict().get('verb')=='新建':req.seen.add('linked-create')
        elif i!=index:
            previous='equality' in req.seen
            if previous and i<index:
                # Between the predicate and its reference only accept
                # independent output details or a complete mismatch veto.
                if (veto(req,part) or detail(req,part)):continue
                if not (a._NAMED.fullmatch(part) or a._FORMAT.fullmatch(part)):
                    raise a.Unclear(a._EQUAL)
            title=_TITLE.match(part)
            passed=_PASS.search(part)
            if title or passed:
                part=part[title.end() if title else 0:passed.start() if passed else None].strip()
                if previous or not a._TEST.search(part):raise a.Unclear(a._EQUAL)
                defined=bool(passed or title['title'].startswith('通过'))
            req.consume(part)
            if (title or passed) and 'equality' not in req.seen:raise a.Unclear(a._EQUAL)
            if not previous and 'equality' in req.seen:
                if not req.label or len(req.names)<2:raise a.Unclear(a._EQUAL)
                req.expect_count(str(len(req.names)))
    if 'conditional-action' not in req.seen or 'defer' in req.seen:raise a.Unclear(a._EQUAL)
    return req


def _mark(req,part):
    """Bind one complete statement. No guessing of bare operands."""
    if item:=_INDEXED.fullmatch(part):
        req.numbered_source(_ORDINAL[item[1]],item[2])
        return 'source'
    if header:=source_header(part):
        if not re.fullmatch(a._GROUP,part[header.end():],re.I):raise a.Unclear(a._SOURCES)
        if declaration(req,part):return 'source+field' if header.groupdict().get('label') else 'source'
    if field:=_reference_field(part):
        bind_operand(req,field)
        return 'field'
    if (question:=ask_operand(part)) and question.groupdict().get('reference'):
        req.once('question')
        bind_operand(req,question)
        return 'field'
    if group:=_INPUTS.fullmatch(part):
        if group['number']:req.expect_count(group['number'])
        req.sources(group['names'])
        return 'source'
    if a._READ_GROUP.fullmatch(part):
        req.subject(part,False)
        return 'source'
    if a._CHECK_GROUP.fullmatch(part) or a._LABEL_FIRST.fullmatch(part):
        req.subject(part,False)
        return 'source+field'
    if slot:=_SLOT.fullmatch(part) or _EXPLICIT.fullmatch(part):
        if not re.fullmatch(a._LABEL+r'(?:这?一?[栏项列])?',slot['label']):raise a.Unclear(a._FIELD)
        req.field_name(slot['label'])
        return 'field'
    if a._CHECK_LABEL.fullmatch(part):
        req.subject(part,False)
        return 'field'
    if name:=a._NAMED.fullmatch(part):
        if not re.fullmatch(a._QUOTED_FILE,name[1],re.I):raise a.Unclear(a._OUTPUT)
        req.bind_target(name,1)
        return 'target'
    # Accept the same original-value instructions in either clause order.
    # Other uses of the word 'write' cannot complete a declarative frame.
    if copy:=_FRAME_COPY.fullmatch(part):
        if copy['before'] and copy['after']:raise a.Unclear(a._BODY)
        value=copy['value']
    else:
        value=body_clause(part)
    if value and re.fullmatch(_COPY_VALUE,value):
        req.once('body-instruction')
        req.value(value,True)
        return 'body'
    if _LAYOUT.fullmatch(part) and not re.search(a._ONCE,part):
        req.once(part)
        return 'format'
    if veto(req,part):return 'veto'
    head=_RULE_HEAD.match(part)
    content=part[head.end():] if head else part
    link=re.search(r'(?:才(?:能|可|可以)?|则|就|方可)(?=新建|创建|另建)',content)
    predicate=content[:link.start()] if link else content
    gate=_BOUND.fullmatch(predicate)
    if not gate:return None
    if gate['count']:req.expect_count(gate['count'])
    req.once('equality')
    if link:
        action=_OUTPUT.fullmatch(content[link.end():])
        if not action:raise a.Unclear(a._OUTPUT)
        if action['title']:req.bind_target(action,'title')
    elif not head or head['kind'] not in ('新建条件','创建条件'):
        raise a.Unclear(a._EQUAL)
    req.once('output')
    req.once('conditional-action')
    return 'gate+action'+('+target' if link and action['title'] else '')


def _scan_frame(text,*,diagnostic,missing_body=False):
    """Resolve independent roles across lines without changing their order.

    An adjacent condition and consequence can span a comma or a line break.
    Unknown clauses are retained for diagnostics only. A conflicting known
    declaration invalidates the entire frame, even if others are sufficient.
    """
    if (type(text) is not str or not 1<=len(text)<=600 or delayed_access(text)
            or any(not c.isprintable() and c not in '\r\n\t' for c in text)):
        return
    try:
        literals=a.literals(text)
        if not (3 if diagnostic else 4)<=len(literals)<=10:return
        segments=[]
        for fragment in _SEGMENT.finditer(text):
            piece=fragment[0].strip()
            if piece:
                start=fragment.start()+fragment[0].index(piece)
                segments.append((start,start+len(piece)))
        if not 2<=len(segments)<=20:return
        req=a._Request()
        seen=[]
        missing=[]
        i=0
        while i<len(segments):
            start,end=segments[i]
            part=text[start:end]
            i+=1
            if i<len(segments):
                following,stop=segments[i]
                right=text[following:stop]
                if (re.fullmatch(r'[ \t]*[，,]?\s*',text[end:following])
                        and _BOUND.fullmatch(_RULE_HEAD.sub('',part,count=1))
                        and re.match(r'(?:才|则|就|方可)',right)):
                    part+=right
                    end=stop
                    i+=1
            role=_mark(req,part)
            if role:seen.append((role,start,end))
            else:missing.append((start,end))
        gaps=req.gaps()
        if diagnostic:
            # Never mix an unknown requirement with a proposed completion.
            # Return only offsets or a gap name, not the partially bound plan.
            if not any(role.startswith('gate+action') for role,_,_ in seen):return
            if not missing and len(gaps)==1:return gaps[0],()
            if missing and not gaps:return None,tuple(missing)
            return
        if missing_body:
            if missing or gaps!=['body']:return
        elif gaps or len(missing)>1:return
        return Frame(req,tuple(seen),tuple(missing))
    except a.Unclear:
        return


def frame(text):
    return _scan_frame(text,diagnostic=False)


def creation_view(text):
    """Check one wrapped condition as a single line, only for body defaults."""
    separator=re.compile(r'[，,][ \t]*(\r?\n)[ \t]*')
    if not separator.search(text):return text
    evidence=_scan_frame(text,diagnostic=False,missing_body=True)
    if not evidence:return text
    for role,start,end in evidence.spans:
        # Only this exact pair was already validated as a complete predicate
        # and its adjacent action. Keep the comma and all other punctuation.
        if role=='gate+action+target' and (match:=separator.search(text,start,end)):
            return text[:match.start(1)]+text[match.end(1):]
    return text


def diagnostic(text):
    return _scan_frame(text,diagnostic=True)
