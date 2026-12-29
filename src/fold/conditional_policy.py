"""Local interpretation of conditions on a grounded, single-field comparison.

The plan remains a proposal. Nothing here opens a file, edits the original
request, grants approval, calls a model or infers an operand. The unmasked
request is always used to check read restrictions and to review semantics.
"""
from dataclasses import dataclass
import re

import language33 as lang


# Look for explicit read restrictions before route selection, including
# previews and previous threads. Do not discard an intervening named source.
_READ = r'(?:读(?:取)?|阅读|打开|翻阅|查阅|翻看|翻开|触碰|[查翻](?=原|源|文|这|那|所|任|第|每|本|附|各|两|[一二三四五六])|查看|访问|浏览|调阅|查验|检查|接触|使用|看(?:下|内容|原件|文件)|核对|提取|加载|解析|审阅|扫描)'
_DENY = (r'(?:切勿|切莫|严禁|禁止|不可以|不允许|不同意|不准|不得|不可|不能|不要|不许|'
         r'不应当?|不希望|不想让|不准许|不授权|不让|不必|无需|尚未同意|未获准|勿|(?<!分)别)')
_ORIGINAL = r'(?:原始文[件档]|原文件|原件|来源(?:文件|文档|材料)?|源文件|输入文[档件]|原文档|源文档|原始材料)'
_NUMBER = r'(?:这|那|任意|其中|全部|所有|每|上述|这次的|所列)?(?:第?[一二两三四五六几1-6](?:份|个)?)?'
_EDIT = r'(?:改动?|修改|更改|改写|编辑|覆[盖写]|变更|写入|回写|写回|回填|备份)'
_PREFIX = r'(?:请|请你|务必|请务必|绝对|必须|先|一律|仅|全都|都|两者|均|请确保|确保|也)?'
_LABEL = _NUMBER + _ORIGINAL + r'(?:本身|原文|的内容)?'
_READ_VETO = re.compile(
    _DENY + r'(?:让|给|由|本人|你|您|它|程序|助手|再|先|去|对|擅自|自行|直接|实际|任意|主动|私自|继续|随意|任何|本地|所有|任何人|被|进行|逐一|分别|尝试){0,8}'
    + r'(?:' + _LABEL + r'|(?:这|那)?第?[一二两三四五六1-6](?:份|个)(?:文件|文档)?|文件|文档)?'
    r'(?:的内容|内容|的正文|的原文|进行|做|的|再|继续|实际|由你|被你){0,4}' + _READ
    + r'|(?:'+_DENY+r'|不用|不需要|无须)(?:再|去|另){0,3}(?:新建|写入|生成|创建|编辑|写文件|复制|建)(?:文件|原件)?'
    r'(?:或|和|以及|及|与|、|也不要|或是)(?:再|去)?' + _READ
    + r'|(?:尚未|还未|没|未|不)(?:向|对)?(?:外|他人|任何人|你|您|助手)?开放(?:给|访问|读取|查看|[，,。；;！!]|$)'
    + r'|禁读|(?:不可|不准|不能|禁止|不许|不允许|不得|切莫|切勿|严禁|不要|请勿|无权|拒绝|不必|无需|不用|无须|不需要)[^，,。！？!?；;]{0,14}(?:访问|查阅|打开|读取|查看内容|翻阅|阅读)'
    + r'|(?:没有|还没|未|尚未|不曾|不能)(?:提供|开放|授予|授给|允许|同意)[^，,。！？!?；;]{0,18}(?:访问|查看|读取|阅读|打开|查阅|使用)'
    + r'|(?:只|仅)(?:允许|准|可|能|同意|许)?(?:你|您)?(?:用|依据|使用|参考|查|核对|看|取)(?:其中)?(?:第|前|后|最后|首|任意)[一二两三四五六1-6]?(?:份|个|行|页)'
    + r'|(?:确认|许可|同意|允许|批准)(?:以|之)?后(?:才|再)(?:可|可以|能|允许)?' + _READ)
_NO_PERMISSION = re.compile(
    r'(?:没有|无|没|暂无|不再有|尚无|还没|未给|未给出|未获|未授予|不授予|不提供|不赋予|不给|未提供)'
    r'(?:本人|您|你|程序|助手|它|任何|对|这份|该|第?[一二两三四五六1-6][份个]|文件|原件|文档|的){0,5}'
    r'(?:访问|查看|查阅|读取|阅读|使用|读|核对)(?:内容|文件|正文|原件)?(?:的)?(?:权(?:限|利)?|许可|授权|资格)|'
    r'(?:不|未|尚未|没有)(?:对外|对你)?(?:开放|公开|提供)(?:任何|全部|这些|所有|文件|原件|文档|的){0,4}(?:正文|内容|原文)|'
    r'(?:不供|不向你提供|并不提供|不可供)(?:你|您|助手|任何人)?(?:查看|阅读|查阅|读取|浏览|使用)|'
    r'(?:访问|读取|阅读|查阅|查看)(?:权限|权利|权)(?:已|暂时|尚)?(?:关闭|禁用|撤回|收回|撤销|未开通|未提供|未授予)|'
    r'(?:不在|不属|不属于|排除在)(?:本次|这一轮|此次|这次|当前|所选|允许|的|已授权){0,5}'
    r'(?:核对|访问|比对|查阅|读取|比较|可读|操作|使用|授权)(?:的)?(?:之列|范围|名单|清单|对象|列表)')
_DISCUSS = re.compile(
    r'(?:只|仅)(?:是|想|希望|需要|要|需|请|让你|来){0,4}(?:讨论|分析|评估|解释|改写|点评|研究|探讨|检查措辞|模拟|过一遍流程)'
    r'|(?:讨论|点评|润色|解释|评价|改写|检查|分析|评估)(?:一下|这个|下面|下列|以下|上面|这条|这句|这段|该|这份){0,4}'
    r'(?:话|句子|措辞|指令|命令|请求|提示词|语法)(?:是否|的|能否|怎么|[：:，,。；;]|$)')
_END = r'(?=$|[，,。！？!?；;\n])'
_BEGIN = r'(?:^|(?<=[，,。！？!?；;\n]))'
_HERE = r'(?:在这里|在此处|在这儿)'
_CHAT = (r'(?:' + _HERE + r'|(?:在|用|通过|到)?(?:当前|本次|本轮|这次|这里|此处|原)?'
         r'(?:对话|聊天|消息|回复)(?:窗口|框|区|界面)?(?:中|里|内|上|里头)?)')
_TO_USER = r'(?:指出|汇报|反馈|告诉我|报出|告知|标出)'
_ONLY_REPORT = (r'(?:只|仅)(?:要|需|需要|用|能)?(?:' + _CHAT + r')?(?:'
                + _TO_USER + r'|提示|列明|列出|说明|写明|返回|回复|报告|报)')
_PLACE = re.compile(r'文件名|名称|行号|所在行|原件名|字段名|位置')
# Keep the location noun visible to other restrictions. A trailing 即可
# or 就好 belongs to the report only after an explicit reporting verb.
# Bare 报告 may be a noun in 查看报告文件名即可.
_REPORT_LOCATION = re.compile(
    r'(?:(?P<only>' + _ONLY_REPORT + r')|(?:' + _BEGIN + r'|请|就|则)(?:' + _CHAT + r')?' + _TO_USER + r')'
    r'(?P<place>[^，,。！？!?；;\n]+?)(?P<enough>就好|即可)?(?=$|[，,。！？!?；;\n]|并|同时|然后|且|再|也请)')


_REPORT_PAIR = re.compile(
    _ONLY_REPORT+r'(?:具体)?(?:差异|差别|冲突|出入)(?:并|并且|同时)'+_TO_USER+
    r'(?P<place>[^，,。！？!?；;\n]+)'+_END)


def _report_view(text):
    def project_report(match):
        place=match['place']
        if _PLACE.search(place) and _location(place):
            return '报告'+place
        return match[0]
    return _REPORT_LOCATION.sub(project_report,_REPORT_PAIR.sub(project_report,text))


def _report_only(view):
    """After removing mismatch diagnostics, a remaining limit applies globally."""
    return any((m['only'] or m['enough']) and _PLACE.search(m['place'])
               for m in _REPORT_LOCATION.finditer(view))


_EACH = re.compile(r'(?:^|(?<=[，。！？：；,!?;:]|请|先|再))分别(?=读取?|核对|核查|查看|比对|访问|检查|打开|查阅)')


def access_words(text):
    """At the start of a request 分别读取 means read each file, not 别读取."""
    return _EACH.sub('逐一',text)


def limited(text,*,multi=True):
    """Use original wording for denials. Never apply a write view here."""
    if (_READ_VETO.search(text) or _NO_PERMISSION.search(text)
            or _DISCUSS.search(text) or lang.restricted_scope(text,multi=multi)):
        return True
    return bool(lang.access_guard(_report_view(access_words(text))))


def read_view(text):
    """A complete report is an output constraint, not a metadata limit."""
    protected=_READ_ONLY_INPUTS.sub('保护原件',protected_inputs(access_words(text)))
    return lang.access_view(_report_view(protected))


# An edit prohibition with a complete source object can coexist with a new
# copy. Match the whole object and the end of the command. A target, generic
# 'file', additional operation or an open-ended object cannot match.
_ORIGINAL_EDIT = re.compile(
    _BEGIN + _PREFIX + r'(?:'
    + _DENY + r'(?:去|再|直接|擅自|对|进行|任何|把|往|向){0,3}(?:'
    + _EDIT + r'(?:到|至|进|任何|任意)?' + _LABEL
    + r'|' + _LABEL + r'(?:里|中|进行|做|做出)?(?:任何)?' + _EDIT + r')'
    + r'|' + _LABEL + r'(?:都|均|一律|请|绝对|务必|全都|也){0,3}(?:' + _DENY + r'|不被|不)'
    + r'(?:被|再|进行|做|任何|有){0,3}' + _EDIT + r')' + _END)
_READ_ONLY_INPUTS = re.compile(
    _BEGIN + r'(?:请|请让|让|请将|把|请把|将|务必|确保|请确保|请使)?' + _LABEL
    + r'(?:请|都|均|全都|一律|务必|始终|依然|仍然|继续|保持|设为|只作|作为|按|以){0,5}'
    r'(?:禁写|只读(?:状态|模式|方式)?(?:核对|查阅|比对)?|仅供(?:只读)?(?:核对|查阅|比对|查证)|只看不改|(?:我)?只(?:让|允许)你读|保持原样|保持不变)'
    + _END)


def protected_inputs(text):
    return _ORIGINAL_EDIT.sub('保护原件',text)


# These predicates cannot be proven by comparing a single bound field.
# Keep the check independent of the planner's answer and the legacy route.
_STRICT = r'(?:全部|严格|完全|逐字|均|都|一模|全|必须|要|一字不差){0,5}'
_SAME = r'(?:一致|相同|一样|相等|相符|吻合|对得上|没有差异|无差别|毫无差别)'
_OTHER_BASIS = re.compile(
    r'(?:文件名|字段名|标题|文件(?:的)?(?:原文|正文|文本|内容|大小|字节|长度)?|原件(?:的)?(?:原文|正文|文本|内容|长度|大小)|'
    r'(?:文档|记录|原件|材料|表格|单据|清单)(?:的)?(?:内容|原文|全文)?|全文|整份内容|整篇内容|整份原件|字符数|校验和|总字数|原文|字节数|长度)'
    + _STRICT + _SAME)
_NEW = re.compile(r'创建|建|生成|另存|输出|落盘|写入|保存|写到|写进')


def other_basis(text):
    return bool(_NEW.search(text) and _OTHER_BASIS.search(text))


# Condition parsing is over S (source), F (field), T (target) tokens only.
# Consume only a complete diagnostic or no-write action, never the rest of
# a sentence. An unparsed instruction stays restrictive.
_CONFLICT = re.compile(
    r'(?:否则|反之|要不然|不然|差一(?:个字|个字符|处)也?算冲突|(?:如果|要是|若|如|一旦)(?:冲突|有误)|'
    r'(?:有|出现|发现|存在|发生|哪怕有)?(?:一处|一份|一个字|一点儿?|一个字符|任意一处|任何一份|一项)?'
    r'(?:不(?:完全|逐字|都完全|都)?(?:相同|一样|一致|相等|相符|符|吻合|匹配)|不同|对不上|对不齐|不等|不齐|没对上|相异)|'
    r'(?:有|发生|存在|发现|出现)(?:任何|任意|一处|半点|一点|一丁点|哪怕一处|丝毫)?'
    r'(?:出入|差异|差别|偏差|区别|分歧|冲突|差错|差)|有别|不满足|不合)')
_ANY_PAIR = re.compile(
    r'(?:任意|任何|任|随便)(?:的)?(?:两|二|2)份(?:原件|文件|原值|记录)?(?:之间|中)?'
    r'(?=(?:有|出现|存在|发生)?(?:差异|出入|差别|分歧|冲突|不一致|不同|不相同|不一样))')
_LEAD = re.compile(r'(?:如果|要是|若是|若|如|一旦|万一|倘若|假如|哪怕只|哪怕|只要|假使|核对后|只有|也|则|原值|有|发现|当|仅在|'
                   r'[二两三四五六2-6](?:份|边|侧|处|者)|其中|F|该字段|各份|它们|之间|任意|哪怕一处){0,7}$')
_MANNER = re.compile(r'^(?:的情况下|的时候|时|的话|了)?[，,：:]?')
_GLOBAL = re.compile(
    r'不论|无论|不管|两种情况|任何情况|所有情况|整个|本次|全程|全部|一概|一律|总之|全局|'
    r'这次|总是|仍然|依然|一切|其它|其他|另外|此外|但|除此|本轮|另行|一切|本任务|本次任务|无条件')
_QUALIFIERS = r'(?:请|就|则|便|那就|先|仅|只|要|也|需|用|直接|马上|立即|务必|应|同时|就此|一并|明确|帮我|给我|切记){0,7}'
_STOP = re.compile(
    _QUALIFIERS + r'(?:'
    r'(?:停止|停下来|停下|暂停|放弃|终止|不再继续|别继续|停手|停写|打住|作罢|到此为止|中止|停在这一步|到(?:这里|这儿|此)就停|停)'
    r'(?:写入|写文件|创建|新建|生成|输出|落盘|写操作|创建操作|处理)?|'
    r'(?:' + _DENY + r'|无须|不需要|不用|不)(?:继续|再|去|另|实际|直接|做|有|留下|产生|进行|执行){0,3}'
    r'(?:新建|另建|创建|建|生成|写入|写出|写|保存|输出|落盘|产生|留|另存|做|产出|出|动))'
    r'(?:任何|新的?|这个|该|一个|目标|文件|文档|文本|输出|结果|操作|内容|东西|副本|一份|成品|T){0,6}'
    r'(?:就好|即可|了|就行)?')
_REPORT = re.compile(
    _QUALIFIERS + r'(?:' + _CHAT + r'|跟我)?' + _QUALIFIERS
    + r'(?:' + _TO_USER + r'|告诉|说明|说明白|报告|报|列出|列明|列|回复|回答|显示|返回|标明|'
    r'提示|给出|提醒|展示|注明|带上|还要说清|说清楚?|说一下|说|解释|标注|给我|告警|指出来|报错|提示我|讲清楚|通知我)(?P<details>.*)')
# Names and locations in a reply are allowed. An action, value,
# unrecognized imperative or additional input must not disappear here.
_DETAIL = re.compile(
    r'(?:分歧|不一致|不相同|不相符|不一样|不符|不同|差别|有差异|出入|差异|有问题|冲突|不匹配|具体|明确|'
    r'原始|所在|相关|对应|哪些|哪个|哪几|哪一|哪两|哪|第几|每一|每个|每|相应|是哪|发生|出现|存在|情况|'
    r'位置|地方|处|行号|行数|原文|文件名|原件名|字段名|名称|来源|材料|原件|文件|文档|字段|物理|记录|列名|'
    r'定位|行|点|项|份|处|版|个|编号|栏位?|结果|问题|原因|情况|分别|附上|标出|标明|并给出|包含|注明|'
    r'之|在|和|与|及|以及|、|或|的|中|各自|各|了|是|为|那|就好|即可|就行|出来|清楚|给我|我|F|有|那里|哪里|不对|上|具体到|到)')
# Additional words in the diagnostic branch are never used to rewrite the
# read guard. A location can precede or follow the reporting verb.
_DIAGNOSTIC_POSITION = re.compile(r'文件名|名称|行号|所在行|第几行|哪一行|原件名|位置')
_DIAGNOSTIC = re.compile(
    r'(?:哪里|哪儿|什么|差了|差在|名字|区别|双方|出自|还有|[二两三四五六2-6](?:份|边|个|处|侧)|'
    +_DETAIL.pattern+r')')
_FRONTED = re.compile(
    _QUALIFIERS+r'把(?P<details>.+?)(?:告诉我|也?标出来|列出来|说明白|指出来|报给我)(?:就好|即可)?')
_CONNECT = re.compile(r'(?:[，,]|并且|并(?!非|不)|同时|然后|且|再请|也请)')
_AGAIN = re.compile(r'(?<!不|要|别)再')
_POSITIVE_BRANCH = re.compile(r'^[^，,。；;]{0,36}?'+_SAME)
_DISJUNCTION = re.compile(r'(?:或(?:者是?|是)?|和|还是|以及|无论|不论|不管|[、/])$')

def _location(details,words=_DETAIL):
    """Consume each noun once. No repetition of an ambiguous expression."""
    pos=0
    while pos<len(details):
        word=words.match(details,pos)
        if not word:return False
        pos=word.end()
    return True


def _reply_or_stop(piece):
    if not piece or _GLOBAL.search(piece):return False
    if _STOP.fullmatch(piece):return True
    m=_REPORT.fullmatch(piece) or _FRONTED.fullmatch(piece)
    return bool(m and _location(m['details'],_DIAGNOSTIC))


def _actions(text):
    """Resolve ambiguous connectors only around complete actions."""
    chunks=[]
    for piece in _CONNECT.split(text):
        # 并不得再写 can join an instruction, but 并不代表 cannot.
        head,_,tail=piece.rpartition('并')
        if head and tail.startswith('不') and _STOP.fullmatch(tail) and _reply_or_stop(head):
            chunks.extend((head,tail))
        elif '再' in piece and not _STOP.fullmatch(piece):
            # 再 inside 不用再写 qualifies the stop, unlike 指出位置再写.
            chunks.extend(_AGAIN.split(piece))
        else:
            chunks.append(piece)
    return chunks


def comparison_counts(mask):
    """'Any two differ' is a veto on one mismatch, not a two-source quorum."""
    return _ANY_PAIR.sub('其中',mask)


def _split_disagreement(part):
    """Return the positive remainder, stopping at the first unknown action.

    A comma can join a location report to a stop. It cannot extend a
    conditional veto across a second, independent instruction.
    """
    m=_CONFLICT.search(part)
    if not m:return part,''
    head=part[:m.start()]
    if (lang.condition_qualifier(head) or _DISJUNCTION.search(head)
            or re.search(r'(?:无论|不管|不论|不分|不要求|不必|并非|不可|无须|无需|都不|并不)(?:是否|有无|是不是)?$',head)):
        return part,'condition_scope'
    rest=_MANNER.sub('',part[m.end():],count=1)
    # An embedded noun or qualification cannot swallow a veto.
    if rest.startswith(('意','并','的要求','才','也要','依然','照样')):
        return part,'condition_scope'
    if not rest:
        return (_LEAD.sub('',head)+'差异','')
    chunks=_actions(rest)
    end=0
    while end<len(chunks):
        piece=chunks[end]
        if not _reply_or_stop(piece):
            # A continuing noun phrase after a report can only supply
            # a source position. Never let unknown instructions trail it.
            if not (end and _DIAGNOSTIC_POSITION.search(piece)
                    and _location(piece,_DIAGNOSTIC)):
                break
        end+=1
    if end==0:
        # Only a short question ending or a noun can be a bare comparison.
        # Unknown instructions belong to the conflict, never to the positive branch.
        if re.fullmatch(r'(?:吗|呢|么|之处|在哪里|在哪|的地方|的情况|没有)',rest):
            return head+'差异'+rest,''
        return part,'conflict_action'
    # Do not turn a universal veto into a local one, or accept a second
    # operation under the mismatch. The next affirmative condition can
    # start a new branch after a comma.
    leftover='，'.join(chunks[end:])
    if leftover:
        if not _POSITIVE_BRANCH.match(leftover):
            return part,'conflict_action'
        if _CONFLICT.search(leftover):
            return part,'condition_scope'
    return _LEAD.sub('',head)+'差异诊断'+('，'+leftover if leftover else ''),''


@dataclass(frozen=True)
class Meaning:
    view: str
    stop: str = ''


# A standalone restriction on *which field* precedes a separate,
# mandatory agreement and creation instruction. A trailing correction, a
# limitation on the whole task or a permission qualifier never qualifies.
_SOURCE_LIST=r'S(?:(?:和|与|跟|、|以及|及)?S){1,5}'
_FIELD_ONLY=re.compile(
    _BEGIN+r'(?:请|麻烦|帮我)?(?:'+_SOURCE_LIST+r')?'
    r'(?P<only>只|仅)(?:核对|比较|对照|比对|查|看|查看|检查)'
    r'(?:'+_SOURCE_LIST+r'(?:(?:中|里|上|内)的?|的)?)?F(?:这(?:一)?[栏项列]|一栏|字段)?'
    r'(?:是否(?:完全|逐字)?'+_SAME+r')?'+_END)
_CONTEXT_LIMIT=re.compile(r'本次|这次|整项|全程|这回|此次|本轮|本任务|整个|仅限|为止|只做|就好[，,。]?$')


def _field_focus(view):
    def scoped(m):
        before,after=view[:m.start()],view[m.end():]
        if _NEW.search(before) or _CONTEXT_LIMIT.search(before):return m[0]
        if not re.search(_SAME,after) or not _NEW.search(after) or 'T' not in after:return m[0]
        offset=m.start('only')-m.start()
        return m[0][:offset]+m[0][offset+1:]
    return _FIELD_ONLY.sub(scoped,view)


def project(mask):
    """Scope protection, format preservation and conditional diagnostics."""
    text=_READ_ONLY_INPUTS.sub('保护原件',protected_inputs(mask))
    text=lang.raw_copy(comparison_counts(text))
    text=re.sub('核对范围只有F'+_END,'核对范围是F',text)
    text=text.replace('原封不动','原样').replace('一字不差','完全一致').replace('分毫不差','完全一致')
    # Tokens are considered from the left. Never count 差异 in 没有差异
    # as a conflict or treat 不相符 as a successful match.
    parts=[]
    for part in re.split(r'[。！？!?；;\n]',text):
        if not part:continue
        part=lang.positive_absence(part)
        if not part:return Meaning(text,'condition_scope')
        clause,stop=_split_disagreement(part)
        if stop:return Meaning(text,stop)
        parts.append(clause)
    return Meaning(lang.normalize_sole_creation(_field_focus('。'.join(parts))))


# The field has already been grounded. A new explicit subject in the
# condition (e.g. another attribute) cannot silently become that field.
_SUBJECT_PART=re.compile(
    r'(?:请|麻烦|帮我|只在|仅当|前提是|要求|方可|条件是|只有|确认|如果|倘若|假如|仅在|只要|要是|当|若|如|在|须|需要|需|必须|'
    r'完全|严格|逐字逐符|逐字符|逐字|原样|精确|确实|真的|全都|都|全部|均|字面上?|每一?|所列|上述|这|那|'
    r'[二两三四五六2-6](?:份|边|项|者|个|处|头|侧|条)|原值|原始值|字段值|该字段|该值|这个值|此值|'
    r'字段|这项|该项|值|的|处|对应|所写|写的|写得|内容|那里|里面|各自|之间|它们|相互|彼此|互相|结果|核对后|'
    r'为|了|也|才|时|需要|应当|务必|能|可以|对比|比对|核对|核实|比较|确认|检查|查验|看|先|再|是|必须要|'
    r'一栏|一项|项|栏|号|这列|一列|这一|这里|要|按|两者|双方|同一|所记|所列|这几份|所有|各份|'
    r'S|、|与|及|和|跟|都要|才算|里|中|都得|得|应|必须得|零差异)')
_BOUNDARY = re.compile(r'[。！？!?；;，,：:\n]')


def _grounded(prefix):
    """Require a field reference or a closed, anaphoric subject."""
    # An operand before the predicate is authoritative only as a whole.
    part=_BOUNDARY.split(prefix)[-1]
    after=part.rsplit('F',1)[-1]
    pos=0
    while pos<len(after):
        word=_SUBJECT_PART.match(after,pos)
        if not word:return False
        pos=word.end()
    return True


# A predicate in a question or a description of the payload is not a
# condition on creation. Bind each conditional to the predicate it modifies,
# then require a short, explicit path from that predicate to the action.
_QUESTION = re.compile(r'(?:是否|能否|是不是|有无|可否|有没有)(?:都|均|完全|全都|逐字|严格){0,4}$')
_IF = re.compile(r'如果|若是|倘若|若|假如|仅当|只要(?!写|一|放|存|抄)|要是|前提是|条件是|只有(?!一(?:个|份|次|遍|行))')
_LINK = re.compile(
    r'(?:的情况下|的时候|的话|了|时|后|之后|方可|才可以|才能|才允许|就可以|才可|就|才|则|方|便|再|可以|'
    r'请你|请|替我|帮我|麻烦你|麻烦|为我|给我|单独|直接|仅|只|允许|需要|要|在工作区里?|在工作区中|[，,：:]){0,12}'
    r'(?=另行新建|新建|创建|另建|另存|新开|建|生成|做一|做个|保存|放入|写入|写到|写进|输出|将|把|写|抄|存|建成|T)')
_GATE = re.compile(r'除非|取决于|条件还|附加条件|同时还|[且和与]需|还必须|还需要|并须|才算|通过审核|授权后|结束后|完成后再')


def grounded_condition(text,match):
    """Never combine a question about equality with an unrelated trigger."""
    if _GATE.search(text):return False
    guards=list(_IF.finditer(text))
    bound=False
    for found in match.finditer(text):
        before,after=text[:found.start()],text[found.end():]
        if lang.condition_qualifier(before):return False
        if after.startswith(('的值','的原值','的字段值')):continue
        if _QUESTION.search(before) or after.startswith(('吗','么','呢')):continue
        if not _grounded(before):return False
        # Conditions cannot cross a sentence, a different condition or
        # an unknown requirement ('and X', 'only on ...', 'subject to ...').
        boundary=max((m.end() for m in _BOUNDARY.finditer(before)),default=0)
        local=[g for g in guards if boundary<=g.start()<found.start()]
        if len(local)>1:return False
        if local:guards.remove(local[0])
        link=_LINK.match(after)
        if link:
            bound=True
        elif (not after or after[0] in '。；;') and re.search(r'(?:前提|条件)(?:是|为)?[^。，,；;]*$',before):
            bound=True
        else:
            return False
    return bound and not guards


_WHOLE_TASK = re.compile(
    r'(?:本次|本轮|整个任务|整项任务|这次|此次|全程|整个过程|本任务)(?:先|请|就|务必|仅)?(?:只读|仅读取|只看|只比|只核|不得写|不写|不做|不进行)|'
    r'(?:只|仅)(?:是|用|要|需|需要|做|想|能|允许|限于|可|保留|进行|负责|准|准许){0,4}(?:做|进行)?'
    r'(?:比较|比对|对照|查阅|核对|检查|查看|反馈|汇报|提示|列出|说|告诉我|在(?:对话|聊天)|' + _HERE + r'|报告|给出结论|输出结论)|'
    r'(?:只|仅)(?:准|让|允许|能|许|需要|可|要|负责|做){0,3}(?:你|您)?(?:读|看|查|告知|报出|列明|回复|说明)|'
    r'禁写|禁建|到(?:此|这里|核对|比对|比较|查阅)为止|(?:已经|现在|先)?停在(?:此处|这一步|核对|比对)|'
    r'什么都不|任何东西|只看不改|不落地|不落盘|再决定|由我决定|另作决定|暂不|暂时不|还未决定|以后再|'
    r'只读|不想|不应|勿要|不可以|切莫|禁止|严禁|不允许|无须|不予|不进行|不做任何|本轮不|仅限|'
    r'禁止一切|先不|不打算|不得|不准|不可|不要|不同意|不必|不用|尚未|不提供|暂缓|等我|另外确认|不要求|'
    r'哪怕|即使|无论如何|任何情况下|无论|不论|不管')
_BODY_CHANGE = re.compile(
    r'(?:加|附|带|输出|说明|标注|写|补|添|含|有|要|放|存|接|拼|写上|加上|附上|再写|附带|写入|添加|'
    r'附加|显示|包含|写明|保留|标出|注明|留|再加)(?:一[个行份条次段]|末尾|前面|外层|额外的?|上|入|进|来源的?|原件的?)?'
    r'(?:冒号|标点|引号|前缀|后缀|标签|表头|标题|单位|文件名|原件名|行号|时间|字段名|空行|空格|空白|回车|换行|出处|说明文字)|'
    r'(?:另|再|分别|都|各)(?:加|附|写|保存|放|记|抄|存|填|写入)|'
    r'(?:开头|结尾|前后|前导|大小写|空白|空格|日期|符号|零).{0,9}(?:略过|移除|不要|省去|舍弃|去掉|省略|抹掉|不计|不算|不保留)|'
    r'另(?:给|做|存|生成|建|新建)(?:一份)?(?:副本|文件|备份)|多写|各自写|再附|文末|多加|多放|附注|拼接|换成|转为|连续写|重复(?:写|两)|'
    r'换行|回车|空行|空格|句号|制表符|拿掉|去除|去掉|抹去|移除|一式|副本|增加|增添|'
    r'(?:不再|不|勿|别|无需|无须)保留(?:全部|原有)?(?:前导|开头)零|'
    r'(?:要|再|得|请|必须)(?:带|添加|写上|加上|附上|加|补)|(?:开头|前面|结尾|最后|末尾)(?:要|加|放|带|写|附|有)|'
    r'(?:抄|写|放|填|重复|连续)(?:上|入|出)?(?:两|[二三四五六七八九十2-9]|多)(?:次|遍|行|份)|'
    r'大写|小写|正规化|标准化|忽略|约等|近似|容差|去空|不计|去掉|跳过|略去|删去|合并值')
_EXTRA = re.compile(
    r'(?:写入|写到|写进|录入|保存到|存入|加入)(?:到|至|各自|对应|本地|系统|工作|日志|指定的?|该|每|上述|已有|第?[一二两三四五六1-6][个份]){0,5}'
    r'(?:日志|原件|原文|来源|源文件|原文件|资料|记录|表格|数据库|S)|'
    r'写回|记入|更[新改]|编辑|补记|补录|追加|删除|记到|记录到|另记|写日志|登记到|同步到|'
    r'附带|以.{1,8}为准|任选|取其一|取首|取第|取最后|用第|用其中|提取第|各取|优先采用|照常|'
    r'无条件|视为|前提还|另有条件|同时满足|并满足|另外还|额外操作|还得|无须核|不需要核|不作核|不要核|或是|或者|择一|'
    r'(?:帮我|接着|另|顺手|再|还|最后|请|也|并|另外|需要)?(?:统计|计算|数一下|报一下|数一数|汇总|计数|总结)|各有几|多少行|'
    r'(?:再|也|另外)给(?:我)?一份|(?:只放|照|抄|只写)第[一二三四五六1-6]份|多建|各建|另做|再做|再给|顺带|另开|第二份副本|备份|存档|抄送|推送|发给|执行|发布|保存到原|覆盖|回写|修改')


def unsupported(view):
    if _BODY_CHANGE.search(view):return 'output_change'
    if lang.write_forbidden(view) or _WHOLE_TASK.search(view) or _report_only(view):return 'write_veto'
    if _EXTRA.search(view):return 'extra_action'
    if other_basis(view):return 'condition_subject'
    return ''
