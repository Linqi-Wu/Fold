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
_COMPARE = r'(?:核对|核查|核验|比对|对比|比较|检查|校对)'
_SOURCE = re.compile(r'(?:(?:请|帮我)?(?:只|仅)?(?:读取|根据|依据|对照|查看|使用|从|在|参考|'
                     +_COMPARE+r')|(?:来源|输入文件|原件|材料|文件)(?:是|为|[：:]))\s*')
_CREATE = r'(?:新建|创建|另存为|保存为|写入|写到|生成|存为|输出到|写进|建立|输出为)'
_DEST = re.compile(r'(?P<before>.*?)(?P<verb>'+_CREATE+r')\s*'
                   r'(?:新文件(?=\s|[「“"《\x60]))?\s*(?P<name>'+_REF+r')$',re.I)
_RAW = re.compile(r'(?:(?:正文|文件内容|内容|文件中|文件里)(?:中|里|为|[：:])?)?'
                  r'(?:只|仅)(?:需)?(?:写入|写|保留|输出|包含|放|保存|含)'
                  r'(?:该|这个|一致的)?(?:字段的?)?(?:原值|原始值)(?:一次)?')
_STOP = re.compile(r'(?:否则|(?:若|如果|如)?(?:有冲突|不一致|不同|不相同|不匹配)(?:时)?(?:则|就)?)'
                   r'(?:停止(?:交付)?|(?:不要|不|别)(?:写入|写|保存|生成|创建|新建|输出|建)(?:文件|新文件)?)')
_IF = re.compile(r'^(?:只有当|仅当|仅在|只在|如果|只有|若|当|前提是|条件是|必须是)')
_TEST = re.compile(r'(?P<quantifier>全部|全都|都|均|全)?(?:完全|严格|一模)?(?:相同|一致|相等|一样|相符|吻合)'
                   r'(?:时|后|的情况下|的话|为前提|的前提下)?$')
_COUNT = re.compile(r'^(?:这|所有|各|每)?([二两三四五六2-6])(?:份|个)(?:文件|原件|来源|材料|记录|文档)?(?:中)?的?')
_NUM = dict(zip('二两三四五六',[2,2,3,4,5,6]))
_BLOCK = re.compile(
    r'禁|忽略|未授权|无权|限制|不|勿|别|无须|无需|排除|跳过|拒绝|仅用|只用|'
    r'只读|只允许|仅限|先问|等我|确认后|审批|同意|授权|如果|除非|否则|'
    r'删除|覆盖|另存|发送|上传|移动|执行|创建|新建|写入|生成|保存|输出|修改|读取|打开|访问|查看|比较|核对')
_AMBIGUOUS = re.compile(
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
    equals=r'(?:相同|一致|一样|相符|相等|匹配|等同|吻合|无差异|无误|无冲突|没差别|对得上|(?:无|没有|没)出入)'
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
        token=re.sub(r'字段$','',token) if token[0:1] in _QUOTES else token
        name=_literal(token)
        if (not re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}',name) or name!=name.strip()
                or _BLOCK.search(name) or _AMBIGUOUS.search(name) or self.label and self.label!=name):
            raise Unclear(_FIELD)
        self.label=name

    def subject(self,text,testing):
        prefix=_SOURCE.match(text)
        body=text[prefix.end():] if prefix else text
        if m:=_LIST.fullmatch(body):
            self.once('inputs')
            self.names=_ENTRY.findall(m['names'])
            if any(_PREFIX.search(n) for n in self.names):raise Unclear(_SOURCES)
            self.names=[_literal(n) for n in self.names]
            tail=m['tail'].strip()
            if not tail:
                if not prefix:raise Unclear(_SOURCES)
                return
            link=re.fullmatch(r'(?:中|里)?的\s*(.+)|(?:中|里)\s*(.+)',tail)
            if not link:raise Unclear(_FIELD)
            text=link[1] or link[2]
        elif re.match(_COMPARE,text):
            text=re.sub('^'+_COMPARE+r'\s*','',text)
        elif not testing:
            raise Unclear(_HINT)
        if testing:
            if m:=_COUNT.match(text):
                self.once('count')
                self.count=_NUM.get(m[1]) or int(m[1])
                text=text[m.end():].strip()
            if text in ('','原值','字段值','原始值','所有原件','所有文件','各份','各份文件'):
                return
            text=re.sub(r'的(?:原值|原始值|值)$','',text)
        self.field_name(text)

    def consume(self,part):
        part=re.sub(r'^(?:请帮我|请|帮我)\s*','',part)
        if _RAW.fullmatch(part):
            self.once('raw')
            return
        if _STOP.fullmatch(part):
            self.once('veto')
            return
        if out:=_DEST.fullmatch(part):
            self.once('output')
            if out['name'].startswith('新文件'):raise Unclear(_OUTPUT)
            self.target=_literal(out['name'])
            part=re.sub(r'(?:才可|才|则|就|方可|再)\s*$','',out['before']).strip()
            if match:=re.fullmatch(r'(仅|只)?(?:将|把)(.+)',part):
                if match[1] and match[2] in ('原值','该字段的原值'):self.once('raw')
                if match[2] not in ('原值','该值','该字段的原值','一致的值','这个值'):
                    self.field_name(match[2])
                part=''
            if not part:return
        if test:=_TEST.search(part):
            self.once('equality')
            prefix=part[:test.start()].strip()
            intro=_IF.match(prefix)
            if intro:prefix=prefix[intro.end():].strip()
            # A single modifier may be the last character of the label (首都,
            # 平均). Require a separate clause or a quoted label in that case.
            if (test['quantifier'] in ('都','均','全') and prefix and not _COUNT.fullmatch(prefix)
                    and prefix not in ('原值','字段值','原始值') and prefix[-1] not in _QUOTES.values()):
                raise Unclear(_FIELD)
            self.subject(prefix,True)
        else:
            self.subject(part,False)

    def finish(self):
        if not self.names:raise Unclear(_SOURCES)
        if not self.target:raise Unclear(_OUTPUT)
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
