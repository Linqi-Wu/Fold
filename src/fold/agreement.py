"""Closed grammar for a create-only copy conditional on exact field agreement.

No directory lookup, fuzzy matching or model inference. The parser consumes
every clause and returns a proposal, never permission to read or create.
"""
import re
from dataclasses import dataclass, field

_QUOTES = {'「':'」','“':'”','"':'"','《':'》','\x60':'\x60','‘':'’'}
_STEM = r'[\w（）() \-]{1,64}\.(?:txt|md)'


def _quoted(pattern):
    return '(?:'+'|'.join(a+pattern+b for a,b in _QUOTES.items())+')'


_QUOTED_FILE = _quoted(_STEM)
_REF = '(?:'+_QUOTED_FILE+r'|[\w（）()\-]{1,64}\.(?:txt|md))'
_JOIN = r'(?:(?<=[」”》’"\x60])\s*(?=[「“《‘"\x60])|\s*(?:、|以及|和|与|及|跟)\s*)'
_NAMES = r'(?P<names>'+_REF+'(?:'+_JOIN+_REF+r'){1,5})'
_LIST = re.compile(_NAMES+r'(?P<tail>.*)',re.I)
_ENTRY = re.compile(r'(?:^|'+_JOIN+')('+_REF+')',re.I)
_FILE = re.compile(_REF,re.I)
_COMPARE = r'(?:核对|核查|核验|核实|确认|比对|对比|比较|检查|校对|对一下|比一比|对一对|看看)(?:一下)?'
# Accept alternate word orders only when both ends of every literal are
# visible. A verb or preposition inside a title is never a split point.
_LABEL = _quoted(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}')
_GROUP = r'(?P<names>'+_QUOTED_FILE+'(?:'+_JOIN+_QUOTED_FILE+r'){1,5})'
_PLACE = r'(?:中|里面|里|内|上)'
_SEQUENCE = r'(?:先|再)?(?:逐一|逐份|分别)?'
_INSPECT = _SEQUENCE+_COMPARE
_LABEL_FIRST = re.compile(_INSPECT+r'\s*(?P<label>'+_LABEL+r')\s*在\s*'+_GROUP+
                          r'\s*'+_PLACE+r'(?:的(?:原值|原始值|值|取值))?',re.I)
_VERB_LAST = re.compile(r'(?:先)?(?:将|把)\s*'+_GROUP+r'\s*'+_PLACE+r'?的\s*(?P<label>'+
                        _LABEL+r')\s*'+_INSPECT,re.I)
_READ = _SEQUENCE+r'(?:读取|读|查看|查阅|看)'
_READ_GROUP = re.compile(_READ+r'\s*'+_GROUP,re.I)
_CHECK_GROUP = re.compile(_INSPECT+r'\s*'+_GROUP+r'\s*'+_PLACE+r'?的\s*(?P<label>'+_LABEL+r')',re.I)
_CHECK_LABEL = re.compile(_INSPECT+r'\s*(?P<label>'+_LABEL+r')')
_SOURCE = re.compile(r'(?:(?:请|帮我)?(?:先|分别)?(?:只|仅)?(?:读取|根据|依据|对照|查看|使用|从|在|参考|查阅|看一下|核查|取自|查一下|比照|查对|'
                     +_COMPARE+r')|(?:来源|输入文件|原件|材料|文件)(?:是|为|用|[：:]))\s*')
_CREATE = (r'(?:新建|创建|另存为|保存为|写入|写到|生成|存为|输出到|写进|建立|输出为|填入|存入|写至|保存到|另建|'
           r'建(?=(?:一个|个|一份)新文件(?:\s|[「“"《‘\x60]))|(?:抄|写)(?:一次|一遍)?到|抄入)')
_NAMING = r'(?:一份|一个)?(?:名为|叫做?|名称为|命名为|取名为)(?=\s|[「“"《‘\x60])'
_DEST = re.compile(r'(?P<before>.*?)(?P<verb>'+_CREATE+r')\s*(?:'+_NAMING+r'|'
                   r'(?:一个|一份)(?=\s*[「“"《‘\x60])|'
                   r'(?:新建的|新的|个|一个|一份)?新文件(?=\s|[「“"《‘\x60])|新建的|新的(?=[「“"《‘\x60]))?'
                   r'\s*(?P<name>'+_REF+r')(?:的(?:新)?文件)?$',re.I)
# "叫做法.md" could name either 做法.md or 法.md. Require a boundary
# after 叫做 and prevent regex backtracking to the shorter 叫.
_CALL = r'(?:叫(?!做)|叫做(?=\s|[「“"《‘\x60]))'
_NAMED = re.compile(r'(?:新文件(?:名)?|输出文件(?:名)?|目标文件(?:名)?)(?:[：:]|是|为|'+_CALL+r'|名为)\s*('+_REF+')',re.I)
_IMPLIED = re.compile(r'(?P<before>.*?)(?:新建|创建|生成|建)(?:这个文件|该文件|文件|新文件)?$')
_THEN = re.compile(r'(?:才(?:允许|可以|可|能)?|则|就|方可|方能|再|便)\s*(?:请|帮我)?$')
_TRANSFER = re.compile(r'(?P<condition>.*?)(?P<only>仅|只)?(?:将|把)\s*(?P<value>.+?)(?P<alone>单独|(?:照|按)?原样|原封不动地?|一字不改地?)?$')
_REQUEST_FILE = re.compile(r'(?:我)?(?:需要|想要|要)(?:一份|一个|个)?(?:'+_CALL+r'|名为|命名为)\s*('+_REF+r')\s*的新文件',re.I)
_CREATE_NAME = re.compile(r'(?:要|需要)?(?:新建|创建)的文件(?:我想|我要)?(?:'+_CALL+r'|名为|命名为)\s*('+_REF+')',re.I)
_VALUE = r'(?:原值|原始值|原始字段值|字段原值)'
_ONCE = r'(?:一次|一遍|一回|一份)'
_RAW = re.compile(r'(?:(?:正文|内容|(?:新)?文件(?:内容)?|里面|其中|在其中|在文件中|在里面)(?:中|里|为|是|[：:])?)?'
                  r'(?:只|仅)(?:需|能|要)?(?:写入|写|抄录|抄|填|保留|留|输出|包含|放入|放|保存|含|是|为)'
                  r'\s*(?P<count>'+_ONCE+r')?\s*(?P<value>.+?)\s*(?P<after>'+_ONCE+r')?(?:即可|就好|就行)?')
_ONCE_ONLY = re.compile(r'(?:把|将)(.+?)(?:(?:照|按)?原样|原封不动地?)?(?:抄|写)(?:入)?'+_ONCE+r'(?:就好|就行|即可)')
_FORMAT = re.compile(r'(?:(?:只|按原样|原样)?写'+_ONCE+r'(?:即可|就好)?|'
                     r'保留原格式|(?:连)?(?:字段名|标题|引号)(?:也)?(?:不用|不要)写|'
                     r'(?:别|不要|不)(?:写别的|写其他内容|加标题|加引号|加字段名|加换行|换行|添加其他内容|加(?:任何)?其他内容))')
# Use the same complete conditional words for constrained decoding,
# source binding and the closed grammar. A prefix such as 若 in 若是
# must not be stripped on its own to create a different filename.
FORWARD_CONDITION = r'(?:如果|假如|若是|要是|倘若|仅当|只有|只要)'
BARE_CONDITION = r'(?:'+FORWARD_CONDITION+r'|前提是)'
_IF = re.compile(r'^(?:只有当|'+BARE_CONDITION+r'|仅在|只在|若|当|但前提是|但?条件是|必须是)')
_TEST = re.compile(r'(?P<quantifier>全部|全都|都|均|全)?(?P<strength>(?:严格|逐字)?(?:完全)?)'
                   r'(?P<equality>相同|一致|相等|一样|相符|吻合|一模一样|一字不差|毫无差异|对得上|相同无误)'
                   r'(?P<ending>时|后|的情况下|的话|为前提|的前提下)?$')
_COUNT = re.compile(r'^(?:这|所有|各|每)?([二两三四五六2-6])(?:份|个|边|处)(?:文件|原件|来源|材料|记录|文档)?(?:中|里)?的?')
_NUM = dict(zip('二两三四五六',[2,2,3,4,5,6]))
# A collective expression is not the name of a column. Preserve quoted
# labels even when they contain a word that normally denotes a whole set.
_COLLECTIVE = re.compile(r'(?:[一二两三四五六七八九十百\d]+(?:者|份|边|个|处|方|组|次|遍|行|回)|'
                         r'双方|前者|后者|所有|全部|各自|上述|其他|其余|每一?份)')
_EACH = re.compile(r'^(?:每份|每个|所有|各份|各个|各|全部)(?:文件|记录|原件|材料|文档|来源)(?:里|中)?的?|^(?:每份|各份)(?:写的|的)')
_NAME_REFERENCE = r'(?:该|这个|那个|此|同一|一致的|相同的|共同的)?(?:字段的?)?(?:原值|原始值|值|字段值)'
# The marker is only for deciding when to stop an ordinary write. Never
# use it for field binding. A quoted filename is masked separately.
_FIELD_VALUE = r'\x00\s*的?\s*(?:取值|原值|原始值|值)'
_ASK_DIFFERENCE = r'(?:有没有|有无)(?:出入|差异|差别)'
_COPY_INTENT = re.compile(r'(?:'+_VALUE+r'|'+_FIELD_VALUE+r'|(?:把|将)\s*'+_NAME_REFERENCE+r')'
                          r'\s*(?:(?:照|按)?原样|原封不动地?)?\s*(?:只|仅)?(?:写(?!法)|抄|保留|放入)|'
                          r'(?:只|仅)(?:要|需|能)?(?:写入?|抄录?|保留|放入?)\s*(?:'+_ONCE+r')?\s*'+_FIELD_VALUE)
_COUNT_REFERENCE = re.compile(r'([二两三四五六2-6])者(?:的?'+_NAME_REFERENCE+r')?')
_COLLECTIVE_SCOPE = re.compile(r'^(?:每份|各份|每一份)(?:文件|记录|原件|材料|文档|来源)?(?:里|中)?的?')
_VALUE_DESCRIPTION = re.compile(r'(?:写|填|记录|填写|标注)(?:得|的(?:值|原值|内容)?)')
_VALUE_LABEL = re.compile(r'(?P<label>'+_LABEL+r')\s*的?(?:取值|原值|原始值|值)')
_BLOCK = re.compile(
    r'禁|忽略|未授权|无权|限制|不|勿|别|无须|无需|排除|跳过|拒绝|仅用|只用|'
    r'只读|只允许|仅限|先问|等我|确认后|审批|同意|授权|如果|除非|否则|'
    r'删除|覆盖|另存|发送|上传|移动|执行|创建|新建|写入|生成|保存|输出|修改|读取|打开|访问|查看|比较|核对')
_AMBIGUOUS = re.compile(
    r'(?:中|里|内)的(?:数|字|符号|内容|部分)|抹去|抹掉|移除|替换|删去|空格后|提取|保留|取出|只留|截掉|后的结果|拼成|'
    r'的(?:最后|前|后|第)|(?:加|减|乘|除以)[零一二两三四五六七八九十\d]|[前后末][零一二两三四五六七八九十\d]+[位字]|'
    r'差异|误差|之内|以内|百分之|至多|四舍五入|截取|拼接|归一|绝对值|换算|相差|排序|之一|'
    r'和|与|及|或|还是|然后|按|并|去重|转换|只取|合计|不|未|无论|无关|即使|无需|不同|'
    r'多数|大部分|其中|任意|任一|至少|至多|任两|前[一二两三四五六\d]|部分|大致|近似|差不多|'
    r'是否|能否|几乎|基本|近乎|大体|非|格式|小写|大写|前导|去掉|去除|忽略|再|才|就|仅|只|存在|为准|满足|通过|除外|之一|相同|一致')
_PREFIX = re.compile(r'^(?:例如|举例|假设|比如|示例|例子|请|以及|或者|只|仅|若|并|再|也|另外|另有|改用|还有|读|写|使用|对照|根据|核验|核查|比对|检查|参考|不要|'
                     r'(?:这|前|任意|至少|至多|其中)?[一二两三四五六七八九十百零\d]+(?:份|个))')
# Bare declarations must denote one field. Never let a condition or a
# transformation become a lookup key, even if a document contains that key.
_QUALIFIED_LABEL = re.compile(
    r'有没有|有无|是不是|有出入|有差别|相似|(?:[吗么吧呢的]|里面|的是)$|'
    r'(?<=\w)(?:加|跟|先|要等|取整|用拼音|取首|取尾)|另写|附上|还得|去空格|'
    r'[一二两三四五六七八九十\d]+[项栏列]|^(?:该|此|这个|那个|这|那|同一|当前|取值)$|'
    r'但|暂缓|暂时|暂停|点头|同意后|等到|通过后|首尾|末尾|首位|末位|前缀|后缀|省去|空白|'
    r'且|并|须|需|批准|许可|获准|签字|签名后|盖章|同意|经.+后|之后|之前|'
    r'开头|结尾|脱敏|外加|以外|额外|还要|应当|应为|允许|开具|只要|包含|限定|'
    r'改成|改为|转为|转成|换成|改写|变成|抄送|联系|删掉|清空|除去|去除|去掉|略去|'
    r'^(?:上次|上轮|上回|刚才|之前|上一个|上一轮|字段名$|文件名$|先|把|将|待|等我|取得|要等|需要|必须|只有|当且仅当)')
_HINT = '条件不完整或有其他要求。请分开说明来源、核对字段、一致条件和新文件名。 / Review sources, field, condition and destination.'
_SOURCES = '请明确列出 2 至 6 份不同的 TXT 或 Markdown 原件。 / Name two to six distinct TXT or Markdown sources.'
_COUNT_MISMATCH = ('原件份数与列出的文件不一致。请核对数量，新文件不计入原件。'
                   ' / Check the source count. Do not include the new file.')
_FIELD = '请明确指定要核对的一个字段。 / Specify one field to compare.'
_OUTPUT = '请明确指定一个不同于原件的新文件名。 / Specify one new filename distinct from the sources.'
_BODY = '请明确新文件是否只写原值。 / Confirm whether to write only the original value.'
_EQUAL = '请明确所有原件的字段原值完全一致时才新建。 / Require exact agreement across all sources.'
_RULE = '核对后，什么情况下可以新建文件，里面写什么？ / When may I create the file after comparing, and what should it contain?'


class Unclear(ValueError):
    """A fixed diagnostic containing no source text or paths."""


_QUOTE_HINT = ('请给每个文件名和核对字段分别加上成对的引号，例如“文件名”和“字段名”。'
               ' / Use paired quotes around each filename and the field, for example “filename” and “field”.')
_DELIMITERS = frozenset(_QUOTES) | frozenset(_QUOTES.values())


@dataclass(frozen=True)
class Literal:
    start: int
    stop: int
    value: str


def literals(text):
    """Return exact spans, including the delimiters. Never repair a bad pair."""
    spans=[]
    start=None
    for i,c in enumerate(text):
        if c not in _DELIMITERS:continue
        if start is None:
            if c not in _QUOTES:raise Unclear(_QUOTE_HINT)
            start=i
        else:
            value=text[start+1:i]
            if c!=_QUOTES[text[start]] or not value or not value.isprintable():
                raise Unclear(_QUOTE_HINT)
            spans.append(Literal(start,i+1,value))
            start=None
    if start is not None:raise Unclear(_QUOTE_HINT)
    return spans


def _list_commas(text):
    """Only a comma bounded by two whole file literals can be a list join."""
    # Preserve the original offsets and never interpret punctuation inside
    # a title or between an action and an operand as a new source.
    if not (',' in text or '，' in text):return text
    spans=literals(text)
    chars=list(text)
    for left,right in zip(spans,spans[1:]):
        between=text[left.stop:right.start]
        if (between.strip() in (',','，') and '\n' not in between and '\r' not in between
                and re.fullmatch(_STEM,left.value,re.I) and re.fullmatch(_STEM,right.value,re.I)):
            clause=re.split(r'[，,。；;\r\n]',text[:left.stop])[-1].strip()
            if any(rule.search(clause) for rule in (_REQUEST_FILE,_CREATE_NAME,_NAMED,_DEST)):
                continue
            chars[left.stop+between.index(between.strip())]='、'
    return ''.join(chars)


def possible(goal):
    """Stop unclear conditional writes even when their phrasing cannot be executed."""
    if not isinstance(goal,str):
        return False
    # The portable evaluator includes attachment rules but no desktop planner.
    from attachments57 import _EXT
    if len(re.findall(_EXT,goal,re.I))<2:
        return False
    # Even an unsupported comparison or creation verb must not turn a
    # conditional transcription into a general writing request.
    check=_COMPARE+r'|核验项|核对项|校验字段'
    outside_files=re.sub(_QUOTED_FILE,'#',goal,flags=re.I)
    if (re.search(check,outside_files)
            and re.search(r'(?:只|仅)(?:能|需|要)?(?:写入?|抄录?|保留|放入?)\s*(?:'+_ONCE+r')?\s*(?:该|这个)?'+_VALUE,goal)):
        return True
    create=_CREATE+r'|保存|另存|覆盖|整理成|输出|导出|文件名|新文件|存到|写成|做成|交付|存入|写至|记到|放[到进]'
    if not re.search(create,goal):
        return False
    # The value can precede the copy verb. Neither an unresolved operand
    # nor an invalid copy count can turn that comparison into a plain write.
    if '值' in outside_files:
        words=re.sub(_LABEL,'\x00',outside_files)
        question=r'(?:是否|是不是)\s*'+_TEST.pattern.removesuffix('$')
        if re.search(create,words) and (re.search(_ASK_DIFFERENCE,words)
                or (_COPY_INTENT.search(words) and re.search(check+'|'+question,words))):
            return True
    # An incomplete comparison in a sectioned request is not a plain export.
    if (re.search(r'(?:核对|比对|检查)(?:字段|项目|项)\s*[：:]',goal)
            and re.search(r'(?:处理|条件|前提)\s*[：:]',goal) and re.search(_VALUE,goal)):
        return True
    if (re.search(r'否则|要不然|不(?:完全|逐字)?(?:相同|一致|一样|匹配)|不同|对不上|(?:有|发现)(?:任何|一处)?(?:冲突|差异|出入|差别)',goal)
            or _WAIT.search(goal) or _PENDING.search(goal)
            or re.search(r'(?:仅当|只有|仅在|只在|要是|前提是|条件是)[^。；;\n]{0,300}(?:才|则|方可|就)',goal)):
        return True
    if re.search(r'(?:差异|相差|误差|偏差|相近|差值|大致|大约|近似|为空|缺项|缺失|空白|只要|至少|至多|一旦|不少于|不超过|允许相差)'
                 r'[^。；;\n]{0,60}(?:即可|才|则|就|方可|可以|便|时)',goal):
        return True
    # All supported content expressions need the same positive gate. A
    # question and a request to transcribe a value cannot become free writing.
    hint,gap=correction(goal)
    if gap=='equality' or hint in (_RULE,_EQUAL):
        return True
    if re.search(r'(?:对得上|一样|相同|一致)吗[？?]',goal):
        return True
    equals=r'(?:相同|一致|一样|相符|相等|匹配|等同|吻合|一字不差|无差异|无误|无冲突|没差别|对得上|对不上|相似|近似|(?:无|没有|没)出入)'
    # Recognize a gated operation even when the requested comparison is
    # unsupported. A failed check must never fall through to plain creation.
    if re.search(equals+r'\s*(?:作|作为|为|是)(?:必要)?(?:条件|前提|基础|依据)',goal):
        return True
    if re.search(equals,goal) and re.search(r'原值|原样',goal) and re.search(r'条件|前提|才|之后|须|必须|若|如果',goal):
        return True
    return bool(re.search(equals+r'[\s，,。；;]*(?:时|则|才|再|方可|方能|可|后|就|为前提|的话|的情况下|的前提下|'+create+r')|'
                          +_IF.pattern.removeprefix('^')+r'[^。；;\n]{0,180}'+equals,goal)
                or (re.search(equals,goal) and (_RAW.search(goal)
                    or re.search(r'才可|否则|为前提|的前提下|先核对|条件(?:是|为)',goal))))


def _literal(token):
    if token and token[0] in _QUOTES and token[-1]==_QUOTES[token[0]]:
        return token[1:-1]
    return token


def _components(part):
    """Separate only fully bounded questions, section headers and output clauses."""
    from agreement_parts import body_clause
    if heading:=re.fullmatch(r'#{1,3}\s+('+_INSPECT+r'.+)',part):
        part=heading[1]
    if part.endswith(('？','?')):
        yield part
        return
    heading=re.fullmatch(r'(?:条件|处理|前提)\s*[：:]\s*(.+)',part)
    if heading:
        part=heading[1]
    body=None
    # Never split a quoted title on a conjunction. The left side must end
    # at a complete destination and the right side must be a raw copy.
    for sep in re.finditer(r'\s*并(?:且)?\s*',part):
        left,right=part[:sep.start()],part[sep.end():]
        if _DEST.fullmatch(left) and body_clause(right):
            part,body=left,right
            break
    if heading:
        # Validate the predicate before a joined destination, keeping the
        # original clause intact for full scope and action checks below.
        predicate=part
        if out:=_DEST.fullmatch(part):
            before=out['before'].strip()
            then=_THEN.search(before)
            if not then:raise Unclear(_EQUAL)
            predicate=before[:then.start()].strip()
        if not _TEST.search(predicate):raise Unclear(_EQUAL)
    yield part
    if body:yield body


def _clauses(goal):
    from agreement_parts import caption,source_blocks,join_veto,join_location
    # Adjacent names in a labelled list can be comma separated. Do not turn
    # an instruction that happens to end with a filename into a new input.
    parts=[]
    for chunk in re.split(r'[。；;\r\n]+|(?<=[？?])',_list_commas(source_blocks(goal.strip()))):
        chunk=chunk.rstrip().removesuffix('.')
        line=[]
        for raw in re.split('[，,]',chunk):
            part=raw.strip()
            if not part:
                if chunk.strip():raise Unclear(_HINT)
                continue
            if (line and (re.match(r'^(?:来源|输入文件|原件|材料|文件|(?:核对)?范围)(?:是|为|[：:])',line[-1])
                    or caption(line[-1]))
                    and re.search(r'\.(?:txt|md)[」”"》\x60]?$',line[-1],re.I)
                    and _FILE.fullmatch(part) and not _BLOCK.search(part)):
                line[-1]+='、'+part
            else:
                line.append(part)
        parts.extend(join_veto(join_location(line)))
    for part in parts:
        # Split a postcondition only at the end of an explicit destination.
        pair=re.split(r'(?<=\.txt)(?:的)?(?=前提是|条件是)|(?<=\.md)(?:的)?(?=前提是|条件是)|'
                      r'(?<=[」”"》\x60])(?:的)?(?=前提是|条件是)',part,maxsplit=1,flags=re.I)
        for item in pair:
            yield from _components(item)


_COLUMN = re.compile(r'(?:这|那)?(?:一)?(?:栏|列|项)$')
_REFERENCE = re.compile(r'(?:这|那|该|此)(?:个|一)?(?:项|栏|列|字段|值|原值)')
_PRECHECK = re.compile(r'(?:先别|先不要)(?:创建|新建|建)(?:新)?文件')
_POSTCHECK = re.compile(r'^确认.{0,120}(?:相同|一致|一样)后$')
_REQUIRE_ONE = re.compile(r'(?:每份|每个)(?:原件|文件|记录)?都?(?:得|要|必须)(?:有且只有|只有|恰好有)(?:一个值|一项|一条记录)')
_PENDING = re.compile(r'(?:再)?决定是否(?:新建|创建)\s*('+_QUOTED_FILE+r')',re.I)
_WAIT = re.compile(r'(?:还没|没|尚未)(?:核对|比较|比对|检查)完(?:前|之前)?(?:不要|别|不得)(?:写入|写|新建|创建)(?:文件)?')
_DECLARATION = re.compile(r'(?:要|需|需要)?(?:核对|检查|比对|比较|比|查)(?:的)?(?:字段名?|项目|一项|项)?(?:是(?!否|不是)|为|[:：])\s*(.+)')
_DECLARED_LIST = re.compile(r'(?:请)?(?:查看|看|读取|查阅|核对|检查|核对范围|来源|材料|原件)(?:如下)?\s*'
                            r'((?:这)?[二两三四五六2-6](?:个|份)(?:文件|记录|材料|原件|文档)?)?[：:]\s*(.+)')


@dataclass
class _Request:
    names: list = field(default_factory=list)
    target: str = ''
    label: str = ''
    veto_label: str = ''
    count: int = 0
    seen: set = field(default_factory=set)
    # Exact mentions bound to the source group in this request only.
    references: list = field(default_factory=list)

    def once(self,key):
        if key in self.seen:raise Unclear(_HINT)
        self.seen.add(key)

    def field_name(self,text,*,parsed=False,declared=False):
        token=text.strip()
        if not token:raise Unclear(_FIELD)
        # Bind a quoted label separately from an explicit extraction verb.
        if selected:=re.fullmatch(r'('+_LABEL+r')\s*(?:这?一?[栏列项])?(?:提取|取出|取)'+_VALUE,token):
            token=selected[1]
        if _REFERENCE.fullmatch(token):
            if self.label:return
            raise Unclear(_FIELD)
        if re.search(r'[」”’"》\x60]\s*(?:这|那)?一?[栏列项]$',token):
            token=_COLUMN.sub('',token).strip()
        if not declared:token=re.sub(r'^字段(?:名为|为|[:：]|\s+)\s*','',token)
        token=re.sub(r'^(?:字段名?|栏位|列名)\s*(?=[「“《"‘\x60])','',token)
        if token[:1] in _QUOTES:
            token=re.sub(r'\s*字段$','',token)
        else:
            from agreement_parts import column_name,contains_group
            if contains_group(token):raise Unclear(_SOURCES)
            if not parsed and not declared:token=column_name(token)
            # A single column suffix inside a declared name is data. Check
            # the stem for restrictions without changing the actual key.
            checked=re.sub(r'(?<=\w)[这那]一[栏项列]$','',token) if declared else token
            if (_COLLECTIVE.search(token) or _QUALIFIED_LABEL.search(checked)
                    or re.fullmatch(_NAME_REFERENCE,token) or re.search(_COMPARE+r'吧?$',token)
                    or re.search(r'(?:后|以后|之后|获准|大概|大约|完全|严格|逐字|疑似|可能|看起来|好像|看上去|似乎|约莫|仿佛)$',token)):
                raise Unclear(_FIELD)
        name=_literal(token)
        # A final 别 in a field such as 级别 is a noun suffix. Preserve it
        # in the actual lookup and still check the rest for restrictions.
        checked=re.sub(r'(?<=[\u3400-\u9fff])别$', '',name)
        # Inside a quoted label the initial comparison word can be part of
        # a noun. Never apply this exception to paths or nested instructions.
        if token[:1] in _QUOTES:
            checked=re.sub(r'^(?:核对|比较)(?=\w)','',checked)
        if (not re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}',name) or name!=name.strip()
                or _BLOCK.search(checked) or _AMBIGUOUS.search(name) or self.label and self.label!=name
                or name in ('字段','该字段','这个字段','此字段','原值','字段值')):
            raise Unclear(_FIELD)
        self.label=name

    def expect_count(self,word):
        count=_NUM.get(word) or int(word)
        if self.count and count!=self.count:raise Unclear(_COUNT_MISMATCH)
        self.count=count

    def quantity(self,text):
        """Every explicit cardinality must refer to the same set of sources."""
        if m:=_COUNT.match(text):
            self.expect_count(m[1])
            return text[m.end():].strip()
        return text

    def sources(self,group):
        self.once('inputs')
        names=_ENTRY.findall(group)
        if not 2<=len(names)<=6 or any(_PREFIX.search(n) for n in names):
            raise Unclear(_SOURCES)
        self.names=[_literal(n) for n in names]

    def numbered_source(self,number,name):
        """Accumulate only explicitly numbered operands, never picker indices."""
        if 'numbered' not in self.seen:
            self.once('inputs')
            self.once('numbered')
        if number!=len(self.names)+1:raise Unclear(_SOURCES)
        self.names.append(_literal(name))

    def input_list(self,m):
        self.sources(m['names'])
        return self.quantity(m['tail'].strip())

    def value_subject(self,text):
        """Bind a quantity and its value independently of the order of clauses.

        A reference never provides a missing field. A repeated literal is a
        constraint on that field, even if the comparison appears first.
        """
        if group:=_COUNT_REFERENCE.fullmatch(text):
            self.expect_count(group[1])
            return True
        count=_COUNT.match(text)
        scope=count or _COLLECTIVE_SCOPE.match(text) or _EACH.match(text)
        if scope:
            if count:self.expect_count(count[1])
            text=text[scope.end():].strip()
        if repeated:=_VALUE_LABEL.fullmatch(text):
            self.field_name(repeated['label'])
            return True
        if re.fullmatch(_NAME_REFERENCE,text):return True
        if scope and (not text or _VALUE_DESCRIPTION.fullmatch(text)):return True
        return False

    def subject(self,text,testing,*,question=False):
        # Bind either "files + property" or "property + in + files".
        # A repeated mention must agree with the earlier literal label.
        if not testing:
            if scope:=re.fullmatch(r'(?:核对)?范围(?:是|为|[:：])\s*(.+)',text):
                group=_LIST.fullmatch(scope[1])
                if not group or self.input_list(group):raise Unclear(_SOURCES)
                return
            for pattern in (_LABEL_FIRST,_VERB_LAST,_CHECK_GROUP,_READ_GROUP,_CHECK_LABEL):
                match=pattern.fullmatch(text)
                if not match:continue
                roles=match.groupdict()
                if 'names' in roles:self.sources(roles['names'])
                if 'label' in roles:self.field_name(roles['label'])
                return
        if m:=_DECLARED_LIST.fullmatch(text):
            if m[1] and self.quantity(m[1]):raise Unclear(_SOURCES)
            group=_LIST.fullmatch(m[2])
            if not group or self.input_list(group):raise Unclear(_SOURCES)
            return
        if decl:=_DECLARATION.fullmatch(text):
            self.field_name(decl[1],declared=True)
            return
        # A delimiter protects the first character of a bare filename.
        prefix=re.match(_READ+r'(?=\s|[「“《"\x60‘])\s*',text) or _SOURCE.match(text)
        body=text[prefix.end():] if prefix else text
        if (prefix and body[:1] not in _QUOTES and (group:=_LIST.fullmatch(body))
                and not prefix[0].endswith((' ','：',':'))):
            # "在职.txt" could lose its first character as a preposition.
            # Require the matching locative and an explicit extraction verb.
            if testing and not (question and re.fullmatch(_COMPARE,prefix[0])):
                raise Unclear(_SOURCES)
            if prefix[0] in ('在','从') and not re.match(r'^(?:中|里|内)'+_COMPARE,group['tail']):
                raise Unclear(_SOURCES)
            # These verbs also begin unquoted document titles. Do not infer
            # a shorter path, even when it happens to exist in the workspace.
            if prefix[0].endswith(('确认','参考','使用','核实')):
                raise Unclear(_SOURCES)
            self.seen.add('bare-intro')
            if (prefix[0] in ('检查','对照','比较') and
                    re.match(r'(?:单|资料|表|报告|件|材料|书|人|文件)(?:\d+)?\.',body)):
                raise Unclear(_SOURCES)
        # A preposed label can look like part of a bare filename. Require the
        # matching locative ending, and never split inside a quoted name.
        inverted=re.fullmatch(r'([^在以.]{1,42})(在|以)\s*(.+)',body)
        names=_LIST.fullmatch(inverted[3]) if inverted else None
        if names and not prefix and re.search(r'(?:中|里|上|内|中记录的值|为准)$',names['tail']):
            tail=self.input_list(names)
            permitted=('为准',) if inverted[2]=='以' else ('中','里','上','内','中记录的值')
            if tail not in permitted:raise Unclear(_SOURCES)
            text=inverted[1]
        elif m:=_LIST.fullmatch(body):
            tail=self.input_list(m)
            if not tail:
                if not prefix and not testing and not self.count:raise Unclear(_SOURCES)
                return
            link=re.fullmatch(_PLACE+r'?(?:所?(?:记录|填写|写|填|标注))?的\s*(.+)|'+_PLACE+r'\s*(.+)|'
                              r'(?:都|均|各自)(?:写了|记录了|有|列有|包含)\s*(.+)',tail)
            if not link:raise Unclear(_FIELD)
            text=link[1] or link[2] or link[3]
            # After a possessive, "确认日期" is the label, not a command.
            if link[2] and prefix and prefix[0].strip() in ('从','在'):
                text=re.sub('^'+_COMPARE+r'\s*','',text)
        elif command:=re.match(_COMPARE,text):
            remainder=text[command.end():].strip()
            if testing and not question and not (
                    _COUNT.match(remainder) or _EACH.match(remainder) or remainder[:1] in _QUOTES):
                if not self.label or self.label!=text:raise Unclear(_FIELD)
            else:
                text=re.sub(r'^的是\s*','',remainder)
        elif not testing:
            raise Unclear(_HINT)
        if testing:
            text=self.quantity(text)
            text=_EACH.sub('',text,count=1)
            # "在…中记录的值" describes an operand, never a field named 记录.
            if _VALUE_DESCRIPTION.fullmatch(text):return
            if self.label and text in ('填的','所填的','写的','写法','内容','取值','读数','所列的值'):
                return
            if text in ('','各份','所有原件','所有文件','所有来源','各自的值','每一份','每份','核对结果'):
                return
            if self.count and self.label and re.fullmatch(_COMPARE,text):return
            if re.fullmatch(_NAME_REFERENCE,text):return
        text=re.sub(r'的(?:原值|原始值|取值|值)$','',text)
        self.field_name(text)

    def value(self,text,only):
        """Connect a written value back to the same field, without substituting a literal."""
        text=text.strip()
        if self.label and re.fullmatch(r'(?:这个|那个|该)(?:号码|编号)',text) and self.label.endswith(('号','号码')):
            text='该值'
        if not re.fullmatch(_NAME_REFERENCE,text):
            if only and (reference:=_VALUE_LABEL.fullmatch(text)):
                self.field_name(reference['label'])
            elif m:=re.fullmatch(r'(.+?)(?:的)?'+_VALUE,text):
                self.field_name(m[1])
            elif not only:
                self.field_name(text)
            else:
                raise Unclear(_BODY)
        if only:self.seen.add('raw')

    def bind_target(self,match,group):
        token=match[group]
        # A failed naming phrase can backtrack into the bare filename arm,
        # masking an alias of a source. Never guess where that title starts.
        if re.match(r'^(?:[一二两三四五六七八九十百零\d]+(?:个|份)|个|名为|叫做|名称为|命名为|取名为|新文件)',token):
            raise Unclear(_OUTPUT)
        # 叫号.txt can be a complete noun. With a naming suffix, or if the
        # shorter reading aliases a source, require an explicit delimiter.
        if token.startswith('叫') and match.end(group)<len(match.string):
            raise Unclear(_OUTPUT)
        self.once('target')
        if token[0] in _QUOTES or match.string[:match.start(group)].endswith((' ','：',':')):
            self.seen.add('delimited')
        self.target=_literal(token)

    def destination(self,part):
        if m:=_PENDING.fullmatch(part):
            self.bind_target(m,1)
            self.once('pending')
            return ''
        if m:=_REQUEST_FILE.fullmatch(part) or _CREATE_NAME.fullmatch(part):
            self.bind_target(m,1)
            self.once('output')
            return ''
        if m:=_NAMED.fullmatch(part):
            self.bind_target(m,1)
            return ''
        if part.endswith(('里','中','内')) and (located:=_DEST.fullmatch(part[:-1])):
            if not _TRANSFER.fullmatch(located['before']):raise Unclear(_OUTPUT)
            part=part[:-1]
        if out:=_DEST.fullmatch(part):
            self.bind_target(out,'name')
        elif out:=_IMPLIED.fullmatch(part):
            # A final "only then create it" may qualify an earlier destination.
            # It cannot add a second imperative, target or alternative operation.
            if 'output' in self.seen:
                condition=_THEN.sub('',out['before']).strip()
                if not _TEST.search(condition):raise Unclear(_OUTPUT)
                return condition
        else:
            return part
        self.once('output')
        before=out['before'].strip()
        if move:=_TRANSFER.fullmatch(before):
            # "把 X 原样写到…" carries the same two roles as separate
            # "核对 X" and "只写原值" clauses. Keep the exact field name.
            if move['alone'] and not re.fullmatch(_NAME_REFERENCE,move['value']):
                self.value(move['value'],False)
                self.seen.add('raw')
            else:
                self.value(move['value'],bool(move['only'] or move['alone']))
            before=move['condition'].strip()
        then=_THEN.search(before)
        if then:
            before=before[:then.start()].strip()
            if 'equality' in self.seen or _TEST.search(before):
                self.seen.add('conditional-action')
        return before

    def compare(self,part,test,*,before_target=False):
        from agreement_parts import check_quantity,qualifier,unframe,operand
        prefix=part[:test.start()].strip()
        prefix=unframe(prefix,test)
        if prefix.startswith('必须') and _COUNT.match(prefix[2:]):
            prefix=prefix[2:]
        intro=_IF.match(prefix)
        if intro and intro[0]=='若' and re.match(r'[\w（）()\-]+\.(?:txt|md)',prefix[intro.end():],re.I):
            raise Unclear(_SOURCES)
        if intro and intro[0] in ('只有当','当'):
            # A bare 当 can be part of the field. Require a boundary or an
            # independently established reference before stripping it.
            rest=prefix[intro.end():]
            if (rest and not rest[0].isspace() and rest[0] not in _QUOTES
                    and not (_COUNT.match(rest) or _EACH.match(rest)
                             or self.label and (rest==self.label or re.fullmatch(_NAME_REFERENCE,rest)))):
                raise Unclear(_FIELD)
        if intro:prefix=prefix[intro.end():].strip()
        # A question about equality is never a sufficient condition to write.
        query=re.search(r'(?:是不是|是否)$',prefix)
        question=bool(query)
        if question:
            self.once('question')
            prefix=prefix[:query.start()].strip()
        else:
            self.once('equality')
        if 'defer' in self.seen:
            if not _POSTCHECK.fullmatch(part):raise Unclear(_HINT)
            self.once('verified')
        check_quantity(prefix)
        if operand(self,prefix,predicate=True,quantifier=test['quantifier']):return
        if self.value_subject(prefix):return
        if qualifier(self,prefix,before_target=before_target):return
        reference=_EACH.sub('',_COUNT.sub('',prefix,count=1),count=1)
        if (test['quantifier'] in ('都','均','全') and reference
                and not re.fullmatch(_NAME_REFERENCE,reference)
                and prefix[-1] not in _QUOTES.values()):
            raise Unclear(_FIELD)
        self.subject(prefix,True,question=question)

    def consume(self,part):
        from agreement_parts import detail,selection,declaration,veto,polite_selection
        if named:=re.fullmatch(r'我想要的(?:新)?文件(?:名)?(?:叫|是|为)\s*('+_QUOTED_FILE+r')',part,re.I):
            self.bind_target(named,1)
            return
        if polite:=polite_selection(part):
            self.subject(polite['selection'],False)
            return
        from agreement_parts import ask_operand,bind_operand
        if question:=ask_operand(part):
            self.once('question' if question.groupdict().get('label') else 'source-question')
            bind_operand(self,question)
            return
        if part.endswith(('？','?')):
            # Older bare-label questions require an explicit interrogative.
            test=_TEST.search(part[:-2])
            if not (part[-2:] in ('吗？','吗?') and test and part[:test.start()].endswith(('是不是','是否'))):
                raise Unclear(_HINT)
            part=re.sub(r'^能(?:帮忙|帮我)?(?='+_COMPARE+r')','',part[:-2])
        stripped=re.sub(r'^(?:请帮我|请|帮我|帮忙|麻烦(?:你)?帮我(?='+_INSPECT+r'\s*[「“"《‘\x60])|麻烦你|麻烦|我想|想要|想)\s*','',part)
        if stripped!=part and _LIST.fullmatch(stripped) and not _SOURCE.match(stripped):
            raise Unclear(_SOURCES)
        # A polite prefix may itself begin the sole bare field (请款单).
        ambiguous_prefix=(stripped!=part and not self.label and not _SOURCE.match(stripped)
                          and not re.match(_INSPECT,stripped) and stripped[:1] not in _QUOTES
                          and not part[:-len(stripped)].endswith(' '))
        part=stripped
        if focus:=re.fullmatch(r'(?:本次|这次)(?:只|仅)?核对(.+)',part):
            if re.search(r'上次|上轮|上回|之前|刚才|这次|本次|前次|上一个|前一|结果|结论|报告',focus[1]):
                raise Unclear(_FIELD)
            self.once('current')
            self.field_name(focus[1])
            return
        if veto(self,part) or declaration(self,part) or selection(self,part) or detail(self,part):
            return
        # In "把甲.txt …" the 把 may instead begin the first title.
        # Do not bind a shorter file or a spurious field ending in a verb.
        if part.startswith(('把','将')) and _LIST.fullmatch(part):
            raise Unclear(_SOURCES)
        if _PRECHECK.fullmatch(part):
            if self.names or self.label or self.seen:raise Unclear(_HINT)
            self.once('defer')
            return
        if 'defer' in self.seen and 'verified' in self.seen and re.match(r'^再'+_CREATE,part):
            self.once('after')
        if _WAIT.fullmatch(part):
            if 'output' in self.seen or 'equality' in self.seen:raise Unclear(_HINT)
            self.once('wait')
            return
        if _REQUIRE_ONE.fullmatch(part):
            self.once('unique')
            return
        if re.fullmatch(r'(?:少了|缺了|缺项)(?:一份)?也不行',part):
            self.once('required')
            return
        if re.fullmatch(r'(?:文件)?内容(?:就是|为|是)'+_NAME_REFERENCE,part):
            self.once('body-instruction')
            self.seen.add('raw')
            return
        if body:=re.fullmatch(r'(?:正文|内容|文件内容)(?:只|仅)(?:需|要)'+_ONCE+r'('+_VALUE+r')',part):
            self.once('body-instruction')
            self.value(body[1],True)
            return
        if 'output' in self.seen:
            prior=re.sub(r'才(?:能|可以)?(?:这么|这样)做$','',part)
            if prior!=part and not _TEST.search(prior):raise Unclear(_HINT)
            part=prior
        part=re.sub(r'^(?:动笔前|写入前|新建前|开始前)(?:先)?(?='+_COMPARE+r')','',part)
        part=re.sub(r'^(?:先)?(?:逐字)?('+_COMPARE+r')(?:其中的|里面的)',r'\1',part)
        if _FORMAT.fullmatch(part):
            self.once(part)
            return
        # A labelled creation rule can accompany a separately named output.
        # A bare condition, question or unparsed qualifier confers no action.
        if rule:=re.fullmatch(r'新建条件\s*[：:]\s*(.+)',part):
            condition=rule[1]
            # A labelled rule may supply the action while a different clause
            # supplies the filename. It must contain its own positive gate.
            if action:=_IMPLIED.fullmatch(condition):
                then=_THEN.search(action['before'])
                if not then:raise Unclear(_EQUAL)
                condition=action['before'][:then.start()].strip()
                test=_TEST.search(condition)
                if not test or re.search(r'是否|是不是',condition):raise Unclear(_EQUAL)
                self.compare(condition,test)
                self.once('output')
                self.seen.add('conditional-action')
                return
            test=_TEST.search(condition)
            if not test or not re.fullmatch(
                    r'(?:所有|全部|各份|每份)(?:原件|来源|文件|记录)的(?:原值|原始值)',
                    condition[:test.start()].strip()):
                raise Unclear(_EQUAL)
            self.once('output')
            self.compare(condition,test)
            return
        if _COUNT.match(part) and part.endswith(('一个都不能差','一份都不能少')):
            if self.quantity(part) not in ('一个都不能差','一份都不能少'):raise Unclear(_EQUAL)
            return
        before_target=not self.target and 'output' not in self.seen
        part=self.destination(part)
        if not part:return
        if test:=_TEST.search(part):
            if ambiguous_prefix:raise Unclear(_FIELD)
            self.compare(part,test,before_target=before_target)
        else:
            self.subject(part,False)

    def gaps(self):
        """Validate every supplied role before offering a missing one."""
        from attachments57 import _safe, _key
        if {'current','bare-intro'}.issubset(self.seen):
            raise Unclear(_SOURCES)
        if self.seen.intersection(('wait','pending')) and 'conditional-action' not in self.seen:
            raise Unclear(_OUTPUT)
        if self.veto_label and self.veto_label!=self.label:raise Unclear(_FIELD)
        if 'defer' in self.seen and not {'verified','after','output'}.issubset(self.seen):
            raise Unclear(_HINT)
        if not 2<=len(self.names)<=6:raise Unclear(_SOURCES)
        if self.count and self.count!=len(self.names):raise Unclear(_COUNT_MISMATCH)
        if 'other-columns' in self.seen and not self.label:raise Unclear(_FIELD)
        paths=self.names+([self.target] if self.target else [])
        # Only a separately delimited destination may use 核对 as a noun
        # suffix. Never shorten its path or relax the policy on inputs.
        def prohibited(name):
            if name==self.target and 'delimited' in self.seen:
                name=re.sub(r'(?<=\w)核对(?=\.(?:txt|md)$)','',name,flags=re.I)
                name=re.sub(r'^核对(?=(?:单|表|结果)\.(?:txt|md)$)','',name,flags=re.I)
            return _BLOCK.search(name)
        if any(not _safe(n) or prohibited(n) for n in paths):
            raise Unclear(_HINT)
        if len({_key(n) for n in paths})!=len(paths):
            raise Unclear(_SOURCES)
        if ('delimited' not in self.seen and self.target.startswith('叫')
                and _key(self.target[1:]) in {_key(n) for n in self.names}):
            raise Unclear(_OUTPUT)
        if 'output' not in self.seen:raise Unclear(_OUTPUT)
        supplied={'target':self.target,'field':self.label,
                  'equality':'equality' in self.seen,'body':'raw' in self.seen}
        return [key for key,value in supplied.items() if not value]

    def finish(self):
        missing=self.gaps()
        if missing:raise Unclear(_MESSAGES[missing[0]])
        return dict(sources=self.names,fields=[self.label],target=self.target,separator='|',agreement=True)


_MESSAGES={'target':_OUTPUT, 'field':_FIELD, 'body':_BODY, 'equality':_EQUAL}


def _sequential(goal):
    if (type(goal) is not str or not 1<=len(goal)<=1600
            or any(not x.isprintable() and x not in '\r\n\t' for x in goal)):
        raise Unclear(_HINT)
    from agreement_parts import linked
    parts=list(_clauses(goal))
    if consequence:=linked(parts):return consequence
    request=_Request()
    prior=''
    for part in parts:
        # A separate "only once" refers to a value only immediately after
        # an explicit transfer of that original value to the bound target.
        if (re.fullmatch(r'(?:只|仅)写入?'+_ONCE,part) and request.target
                and 'raw' not in request.seen and (dest:=_DEST.fullmatch(prior))
                and re.search(r'(?:把|将)'+_VALUE+r'$',dest['before'].strip())):
            request.once('body-instruction')
            request.seen.add('raw')
            prior=''
            continue
        request.consume(part)
        prior=part
    if (request.seen.intersection(('source-question','personal-use','focus-set','paired-fields'))
            and 'conditional-action' not in request.seen):
        raise Unclear(_EQUAL)
    return request


def _collect(goal):
    from agreement_parts import frame, delayed_access
    if type(goal) is str and 1<=len(goal)<=1600 and delayed_access(goal):
        raise Unclear(_HINT)
    try:
        return _sequential(goal)
    except Unclear:
        # Independent declarations have their own evidence requirements.
        # Do not complete a partly parsed request with a second reading.
        evidence=frame(goal)
        if evidence and not evidence.unresolved:
            return evidence.request
        raise


def parse(goal):
    return _collect(goal).finish()


def correction(goal):
    """Offer a single edit only for a fully consumed request with one missing role.

    The submitted revision is parsed again from scratch. No bindings, authority,
    or user text cross the bridge with this hint.
    """
    try:
        missing=_collect(goal).gaps()
    except Unclear as exc:
        return str(exc),None
    if len(missing)==1:
        return _MESSAGES[missing[0]],missing[0]
    if missing==['equality','body'] and re.search(_COMPARE,goal):
        # Do not route a comparison with no result policy to a free writer.
        return _RULE,None
    return _HINT,None


def explain(goal):
    # Keep the legacy, non-interactive source diagnostic stable.
    hint=correction(goal)[0]
    return _SOURCES if hint==_COUNT_MISMATCH else hint
