"""Closed grammar for a create-only copy conditional on exact field agreement.

No directory lookup, fuzzy matching or model inference. The parser consumes
every clause and returns a proposal, never permission to read or create.
"""
import re
from dataclasses import dataclass, field

_QUOTES = {'「':'」','“':'”','"':'"','《':'》','\x60':'\x60'}
_STEM = r'[\w（）() \-]{1,64}\.(?:txt|md)'
_REF = '(?:'+'|'.join(a+_STEM+b for a,b in _QUOTES.items())+r'|[\w（）()\-]{1,64}\.(?:txt|md))'
_JOIN = r'\s*(?:、|以及|和|与|及|跟)\s*'
_LIST = re.compile(r'(?P<names>'+_REF+'(?:'+_JOIN+_REF+r'){1,5})(?P<tail>.*)',re.I)
_ENTRY = re.compile(r'(?:^|'+_JOIN+')('+_REF+')',re.I)
_FILE = re.compile(_REF,re.I)
_COMPARE = r'(?:核对|核查|核验|核实|确认|比对|对比|比较|检查|校对|对一下|比一比|对一对|看看)(?:一下)?'
_SOURCE = re.compile(r'(?:(?:请|帮我)?(?:先|分别)?(?:只|仅)?(?:读取|根据|依据|对照|查看|使用|从|在|参考|'
                     +_COMPARE+r')|(?:来源|输入文件|原件|材料|文件)(?:是|为|用|[：:]))\s*')
_CREATE = r'(?:新建|创建|另存为|保存为|写入|写到|生成|存为|输出到|写进|建立|输出为|填入|存入|写至|保存到|写(?:一次|一遍)到)'
_NAMING = r'(?:一份|一个)?(?:名为|叫做?|名称为|命名为|取名为)'
_DEST = re.compile(r'(?P<before>.*?)(?P<verb>'+_CREATE+r')\s*(?:'+_NAMING+r'|'
                   r'(?:新建的|新的)?新文件(?=\s|[「“"《\x60])|新建的|新的(?=[「“"《\x60]))?'
                   r'\s*(?P<name>'+_REF+r')(?:的(?:新)?文件)?$',re.I)
_NAMED = re.compile(r'(?:新文件(?:名)?|输出文件(?:名)?|目标文件(?:名)?)(?:[：:]|是|为|叫做?|名为)\s*('+_REF+')',re.I)
_IMPLIED = re.compile(r'(?P<before>.*?)(?:新建|创建|生成|建)(?:这个文件|该文件|文件|新文件)?$')
_THEN = re.compile(r'(?:才(?:允许|可以|可|能)?|则|就|方可|方能|再)\s*(?:请)?$')
_TRANSFER = re.compile(r'(?P<condition>.*?)(?P<only>仅|只)?(?:将|把)\s*(?P<value>.+?)(?P<alone>单独|原样|原封不动)?$')
_VALUE = r'(?:原值|原始值|原始字段值|字段原值)'
_ONCE = r'(?:一次|一遍|一回)'
_RAW = re.compile(r'(?:(?:正文|文件内容|内容|文件中|文件里|里面|其中|在其中|在文件中|在里面)(?:中|里|为|是|[：:])?)?'
                  r'(?:只|仅)(?:需|能|要)?(?:写入|写|填|保留|输出|包含|放|保存|含|是|为|放入)'
                  r'\s*(?:'+_ONCE+r')?\s*(?P<value>.+?)\s*(?:'+_ONCE+r')?(?:即可|就好)?')
_ONCE_ONLY = re.compile(r'(?:把|将)(.+?)写(?:入)?'+_ONCE+r'(?:就好|即可)')
_FORMAT = re.compile(r'(?:(?:只)?写'+_ONCE+r'|(?:别|不要|不)(?:写别的|写其他内容|加标题|加引号|加字段名|加换行|换行|添加其他内容))')
_STOP = re.compile(r'(?:否则|要不然|(?:若|如果|如)?(?:有冲突|不一致|不同|不相同|不匹配|对不上|有(?:任何|一处)?(?:不同|差异|不一致))(?:时)?(?:则|就)?)'
                   r'(?:停止(?:交付)?|(?:不要|不|别)(?:写入|写|保存|生成|创建|新建|输出|建)(?:文件|新文件)?)')
_IF = re.compile(r'^(?:只有当|仅当|仅在|只在|如果|只有|若|当|前提是|条件是|必须是|要是)')
_TEST = re.compile(r'(?P<quantifier>全部|全都|都|均|全)?(?:完全|严格|逐字|一模)?(?:相同|一致|相等|一样|相符|吻合|一字不差|毫无差异)'
                   r'(?:时|后|的情况下|的话|为前提|的前提下)?$')
_COUNT = re.compile(r'^(?:这|所有|各|每)?([二两三四五六2-6])(?:份|个|边|处)(?:文件|原件|来源|材料|记录|文档)?(?:中|里)?的?')
_NUM = dict(zip('二两三四五六',[2,2,3,4,5,6]))
_EACH = re.compile(r'^(?:每份|每个|所有|各份|各个|各|全部)(?:文件|记录|原件|材料|文档|来源)(?:里|中)?的?|^(?:每份|各份)(?:写的|的)')
_NAME_REFERENCE = r'(?:该|这个|此|同一|一致的|相同的)?(?:字段的?)?(?:原值|原始值|值|字段值)'
_BLOCK = re.compile(
    r'禁|忽略|未授权|无权|限制|不|勿|别|无须|无需|排除|跳过|拒绝|仅用|只用|'
    r'只读|只允许|仅限|先问|等我|确认后|审批|同意|授权|如果|除非|否则|'
    r'删除|覆盖|另存|发送|上传|移动|执行|创建|新建|写入|生成|保存|输出|修改|读取|打开|访问|查看|比较|核对')
_AMBIGUOUS = re.compile(
    r'的(?:最后|前|后|第)|(?:加|减|乘|除以)[零一二两三四五六七八九十\d]|[前后末][零一二两三四五六七八九十\d]+[位字]|'
    r'差异|误差|之内|以内|百分之|至多|四舍五入|截取|拼接|归一|绝对值|换算|相差|排序|之一|'
    r'和|与|及|或|还是|然后|按|并|去重|转换|只取|合计|不|未|无论|无关|即使|无需|不同|'
    r'多数|大部分|其中|任意|任一|至少|至多|任两|前[一二两三四五六\d]|部分|大致|近似|差不多|'
    r'是否|能否|几乎|基本|近乎|大体|非|格式|小写|大写|前导|去掉|去除|忽略|再|才|就|仅|只|存在|为准|满足|通过|除外|之一|相同|一致')
_PREFIX = re.compile(r'^(?:以及|或者|只|仅|若|并|再|也|另外|读|写|使用|对照|根据|核验|核查|比对|检查|参考|不要)')
_HINT = '条件不完整或有其他要求。请分开说明来源、核对字段、一致条件和新文件名。 / Review sources, field, condition and destination.'
_SOURCES = '请明确列出 2 至 6 份不同的 TXT 或 Markdown 原件。 / Name two to six distinct TXT or Markdown sources.'
_FIELD = '请明确指定要核对的一个字段。 / Specify one field to compare.'
_OUTPUT = '请明确指定一个不同于原件的新文件名。 / Specify one new filename distinct from the sources.'
_BODY = '请明确新文件是否只写原值。 / Confirm whether to write only the original value.'
_EQUAL = '请明确所有原件的字段原值完全一致时才新建。 / Require exact agreement across all sources.'


class Unclear(ValueError):
    """A fixed diagnostic containing no source text or paths."""


def possible(goal):
    """Stop unclear conditional writes even when their phrasing cannot be executed."""
    if not isinstance(goal,str):
        return False
    # The portable evaluator includes attachment rules but no desktop planner.
    from attachments57 import _EXT
    if len(re.findall(_EXT,goal,re.I))<2:
        return False
    create=_CREATE+r'|保存|另存|整理成|输出|导出|文件名|存到|写成|做成|交付|存入|写至|记到|放[到进]'
    if not re.search(create,goal):
        return False
    if (_STOP.search(goal)
            or re.search(r'(?:仅当|只有|仅在|只在|要是|前提是|条件是)[^。；;\n]{0,300}(?:才|则|方可|就)',goal)):
        return True
    if re.search(r'(?:差异|相差|误差|只要|至少|至多|一旦|不少于|不超过|允许相差)[^。；;\n]{0,60}(?:即可|才|则|就|方可|可以)',goal):
        return True
    equals=r'(?:相同|一致|一样|相符|相等|匹配|等同|吻合|一字不差|无差异|无误|无冲突|没差别|对得上|对不上|相似|近似|(?:无|没有|没)出入)'
    return bool(re.search(equals+r'[\s，,。；;]*(?:时|则|才|再|方可|方能|可|后|就|为前提|的话|的情况下|的前提下|'+create+r')|'
                          +_IF.pattern.removeprefix('^')+r'[^。；;\n]{0,180}'+equals,goal)
                or (re.search(equals,goal) and (_RAW.search(goal)
                    or re.search(r'才可|否则|为前提|的前提下|先核对|条件(?:是|为)',goal))))


def _literal(token):
    if token and token[0] in _QUOTES and token[-1]==_QUOTES[token[0]]:
        return token[1:-1]
    return token


def _clauses(goal):
    # Adjacent names in a labelled list can be comma separated. Do not turn
    # an instruction that happens to end with a filename into a new input.
    parts=[]
    for chunk in re.split(r'[。；;\r\n]+',goal.strip().removesuffix('.')):
        line=[]
        for raw in re.split('[，,]',chunk):
            part=raw.strip()
            if not part:
                if chunk.strip():raise Unclear(_HINT)
                continue
            if (line and re.match(r'^(?:来源|输入文件|原件|材料|文件)(?:是|为|[：:])',line[-1])
                    and re.search(r'\.(?:txt|md)[」”"》\x60]?$',line[-1],re.I)
                    and _FILE.fullmatch(part) and not _BLOCK.search(part)):
                line[-1]+='、'+part
            else:
                line.append(part)
        parts.extend(line)
    for part in parts:
        # Split a postcondition only at the end of an explicit destination.
        pair=re.split(r'(?<=\.txt)(?:的)?(?=前提是|条件是)|(?<=\.md)(?:的)?(?=前提是|条件是)|'
                      r'(?<=[」”"》\x60])(?:的)?(?=前提是|条件是)',part,maxsplit=1,flags=re.I)
        yield from pair


@dataclass
class _Request:
    names: list = field(default_factory=list)
    target: str = ''
    label: str = ''
    count: int = 0
    seen: set = field(default_factory=set)

    def once(self,key):
        if key in self.seen:raise Unclear(_HINT)
        self.seen.add(key)

    def field_name(self,text):
        token=text.strip()
        if not token:raise Unclear(_FIELD)
        token=re.sub(r'^字段(?:名为|为|[:：]|\s+)\s*','',token)
        if token[:1] in _QUOTES:
            token=re.sub(r'\s*字段$','',token)
        name=_literal(token)
        if (not re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}',name) or name!=name.strip()
                or _BLOCK.search(name) or _AMBIGUOUS.search(name) or self.label and self.label!=name
                or name in ('字段','该字段','这个字段','此字段','原值','字段值')):
            raise Unclear(_FIELD)
        self.label=name

    def quantity(self,text):
        """Every explicit cardinality must refer to the same set of sources."""
        if m:=_COUNT.match(text):
            count=_NUM.get(m[1]) or int(m[1])
            if self.count and count!=self.count:raise Unclear(_SOURCES)
            self.count=count
            return text[m.end():].strip()
        return text

    def input_list(self,m):
        self.once('inputs')
        names=_ENTRY.findall(m['names'])
        if not 2<=len(names)<=6 or any(_PREFIX.search(n) for n in names):
            raise Unclear(_SOURCES)
        self.names=[_literal(n) for n in names]
        return self.quantity(m['tail'].strip())

    def subject(self,text,testing,*,question=False):
        # Bind either "files + property" or "property + in + files".
        # A repeated mention must agree with the earlier literal label.
        prefix=_SOURCE.match(text)
        body=text[prefix.end():] if prefix else text
        if (testing and prefix and body[:1] not in _QUOTES and _LIST.fullmatch(body)
                and not (question and re.fullmatch(_COMPARE,prefix[0].strip()))
                and not prefix[0].endswith((' ','：',':'))):
            # "在职.txt" could otherwise lose its first character as a preposition.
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
                if not prefix and not testing:raise Unclear(_SOURCES)
                return
            link=re.fullmatch(r'(?:中|里|上|内)?的\s*(.+)|(?:中|里|上|内)\s*(.+)',tail)
            if not link:raise Unclear(_FIELD)
            text=link[1] or link[2]
            text=re.sub('^'+_COMPARE+r'\s*','',text)
        elif re.match(_COMPARE,text):
            text=re.sub('^'+_COMPARE+r'(?:的是|的是字段)?\s*','',text)
        elif not testing:
            raise Unclear(_HINT)
        if testing:
            text=self.quantity(text)
            text=_EACH.sub('',text,count=1)
            if text in ('','各份','所有原件','所有文件','所有来源','各自的值','每一份','每份','核对结果'):
                return
            if self.count and self.label and re.fullmatch(_COMPARE,text):return
            if re.fullmatch(_NAME_REFERENCE,text):return
        text=re.sub(r'的(?:原值|原始值|取值|值)$','',text)
        self.field_name(text)

    def value(self,text,only):
        """Connect a written value back to the same field, without substituting a literal."""
        text=text.strip()
        if not re.fullmatch(_NAME_REFERENCE,text):
            if m:=re.fullmatch(r'(.+?)(?:的)?'+_VALUE,text):
                self.field_name(m[1])
            elif not only:
                self.field_name(text)
            else:
                raise Unclear(_BODY)
        if only:self.seen.add('raw')

    def destination(self,part):
        if m:=_NAMED.fullmatch(part):
            self.once('target')
            self.target=_literal(m[1])
            return ''
        if out:=_DEST.fullmatch(part):
            self.once('target')
            if out['name'].startswith('新文件'):raise Unclear(_OUTPUT)
            self.target=_literal(out['name'])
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
            self.value(move['value'],bool(move['only'] or move['alone']))
            before=move['condition'].strip()
        return _THEN.sub('',before).strip()

    def compare(self,part,test):
        prefix=part[:test.start()].strip()
        if part.endswith('为前提') and prefix.startswith('以'):
            prefix=prefix[1:].strip()
        intro=_IF.match(prefix)
        if (intro and intro[0] in ('只有当','当') and
                re.match(r'当(?:前|日|月|年|时|天|地|班|事|期|季|晚)',prefix.removeprefix('只有'))):
            raise Unclear(_FIELD)
        if intro:prefix=prefix[intro.end():].strip()
        # A question about equality is never a sufficient condition to write.
        question=prefix.endswith('是不是')
        if question:
            self.once('question')
            prefix=prefix[:-3].strip()
        else:
            self.once('equality')
        prefix=re.sub(r'(?:必须|需要)$','',prefix).strip()
        # Retain the last character of labels such as "摘要". A standalone
        # modal is unambiguous only when the field is already specified.
        if self.label and prefix==self.label+'要':prefix=self.label
        reference=_EACH.sub('',_COUNT.sub('',prefix,count=1),count=1)
        if (test['quantifier'] in ('都','均','全') and reference
                and not re.fullmatch(_NAME_REFERENCE,reference)
                and prefix[-1] not in _QUOTES.values()):
            raise Unclear(_FIELD)
        self.subject(prefix,True,question=question)

    def consume(self,part):
        part=re.sub(r'^(?:请帮我|请|帮我|我想|想要|想)\s*','',part)
        if _STOP.fullmatch(part):
            self.once('veto')
            return
        if _FORMAT.fullmatch(part):
            self.once(part)
            return
        if m:=_RAW.fullmatch(part):
            self.value(m['value'],True)
            return
        if m:=_ONCE_ONLY.fullmatch(part):
            self.value(m[1],True)
            return
        if _COUNT.match(part) and part.endswith(('一个都不能差','一份都不能少')):
            if self.quantity(part) not in ('一个都不能差','一份都不能少'):raise Unclear(_EQUAL)
            return
        part=self.destination(part)
        if not part:return
        if test:=_TEST.search(part):
            self.compare(part,test)
        else:
            self.subject(part,False)

    def finish(self):
        if not self.names:raise Unclear(_SOURCES)
        if not self.target or 'output' not in self.seen:raise Unclear(_OUTPUT)
        if not self.label:raise Unclear(_FIELD)
        if self.count and self.count!=len(self.names):raise Unclear(_SOURCES)
        if 'equality' not in self.seen:raise Unclear(_EQUAL)
        if 'raw' not in self.seen:raise Unclear(_BODY)
        from attachments57 import _safe, _key
        if any(not _safe(n) or _BLOCK.search(n) for n in self.names+[self.target]):
            raise Unclear(_HINT)
        if len({_key(n) for n in self.names+[self.target]})!=len(self.names)+1:
            raise Unclear(_SOURCES)
        return dict(sources=self.names,fields=[self.label],target=self.target,separator='|',agreement=True)


def parse(goal):
    if (type(goal) is not str or not 1<=len(goal)<=1600
            or any(not x.isprintable() and x not in '\r\n\t' for x in goal)):
        raise Unclear(_HINT)
    request=_Request()
    for part in _clauses(goal):
        request.consume(part)
    return request.finish()


def explain(goal):
    try:
        parse(goal)
    except Unclear as error:
        return str(error)
    return _HINT
