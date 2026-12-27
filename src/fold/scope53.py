"""Read-only interpretation of a request. No filesystem probes or model calls here."""
import re
from agent import require
from planning import FILE_EXT
from semantic43 import QUOTED

# A name can be a requested deliverable even without a literal "create" verb.
# Require a role label or an unambiguous request, not just a filename or suffix.
DELIVER = re.compile(
    r'(?:交付物|交付文件|输出文件|结果文件|最终文件|成品文件|新文件|成品|输出目标)(?:名)?(?:就|定|为|叫|是|用|[：: ])*$'
    r'|(?:汇总|整理|汇编|汇集|归纳|合并|转换|转存|归并|编制|编写|制作|拟定|准备|提供|交付)'
    r'(?:为|成|到|至|出|进|一[份张个页]|份|张|个|新的?|文件|名为|叫|的|[：: ]){1,6}$'
    r'|(?:我(?:想要|需要|要)|请给我|只要|帮我做|麻烦给我)(?:一[份张个页]|份|张|个)(?:新的?|名为|叫|的|[：: ]){0,4}$')
OUTPUT_AFTER = re.compile(r'(?:作为|用作|是)(?:本次|最后的|最终的)?(?:新文件名|输出文件|成品文件|交付物|结果文件)')
INPUT_AFTER = re.compile(r'里的?|中|上|内|为(?:准|据|基础)|(?:是|作为|用作|为)(?:唯一|指定|本次)?(?:材料|来源|原件|依据|输入|参考)')
INPUT_BEFORE = re.compile(r'(?:来源|原件|输入|素材|参照|结合|参考|依据|比照|以|把|将|用|从|据|查阅|读取)(?:文件|材料|是|为|有|[：: ]){0,4}$')
RELATED = re.compile(r'(?:关联|联结|连接|匹配)(?:到|上|右表|表格)?$')


def related_input(sources, name, left, right):
    """Recognize a second named table used as a lookup by an existing source."""
    return bool(name.lower().endswith('.xlsx') and any(f.lower().endswith('.xlsx') for f in sources)
        and RELATED.search(left) and not re.search(
        r'不|别|无需|无须|禁止|排除|忽略|勿|除了|除外|拒绝|跳过|示例|举例|假设|能否|是否', left)
        and re.match(r'^(?:的|中|里|内|上|按|以|用|[。，、；,;]|$)', right))
PRIOR_OUTPUT = re.compile(
    r'(?:依据|按照?|参考|根据|核对|使用|读取|参照|来自|查看|查阅|结合|对照|比较|检查|原有|现有|旧|上一版|上次|之前)'
    r'(?:的|这份|已有|现有|以前|上次|最新|本次|那份|上一版){0,3}'
    r'(?:交付物|交付文件|输出文件|结果文件|最终文件|成品文件|新文件|成品)(?:名)?[：: ]*$')
EVIDENCE = re.compile(r'工作区|手头|附件|现有(?:的)?(?:表|文件|资料|数据|记录)|原(?:文|表|件|始数据|始记录)|'
                      r'(?:根据|参照|查阅|依据|结合|使用|按照?|核对|读取)(?:这[份张些批]|已有|给定|提供的|现有|所有|本地|的){0,3}(?:表|资料|数据|材料|明细|文件|单据|清单|记录|台账)')
# Unquoted names are accepted only immediately after a fixed role cue, with
# a delimited end. Never hunt for a matching filename by suffix on disk.
LITERAL = re.compile(
    r'(?P<cue>参照|根据|依据|对照|结合|核对|查阅|读取|参考|来源(?:是|为|[：:])|'
    r'另存为|保存为|生成|新建|创建|整理成|汇总为|合并为|命名为|交付物(?:为|是|[：:])|输出文件(?:为|是|[：:]))'
    r'[ \t]*(?P<name>[\w（）()\-]{1,64}?'+FILE_EXT+r')(?=核对|统计|计算|整理|作为|用作|[，,。；;：:、！？\s]|$)',re.I)

def literals(goal):
    """Project only complete, explicit roles for parsing. Keep the original goal for every action."""
    if len(QUOTED.findall(goal))==len(re.findall(FILE_EXT,goal,re.I)):
        return goal
    def quote(m):
        if re.search(r'^一[张个份]|创建|新建|根据|整理|另存|写成|生成|汇总|保存|交付|命名|输出|原件|重命名|不要|禁止',m['name']):
            return m[0]
        return m['cue']+'「'+m['name']+'」'
    return LITERAL.sub(quote,goal)


# Literal references can be adjacent to Chinese particles. Parse every extension
# before touching the directory. Never infer a name from the directory contents.
_READ_ROLE = (r'读取|读一下|阅读|查看|请看|查阅|核对|比对|对比|比较|检查|参照|参考|根据|依据|结合|'
              r'使用|对照|分析|汇总|提取|统计|合并|查找|翻阅|来自|从|读|以|按|源文件|输入文件|'
              r'来源(?:为|是)?|原件(?:为|是)?|材料(?:为|是)?|文件(?:为|是)?')
_CREATE_ROLE = (r'另存为|存为|保存为|保存到|保存至|写入|写到|写进|写至|生成|创建|新建|导出为|导出到|'
                r'汇总为|汇总到|输出到|输出为|整理为|整理成|命名为|交付物为|输出文件为|结果文件为')
# Only consume descriptive nouns at a real boundary. A bare stem can itself
# start with "文本" or "表", so these prefixes alone cannot select a target.
_OBJECT = (r'(?:一份|一个|一张)?(?:新的?|全新的?)?\s*'
           r'(?:(?:文本|Excel|excel|工作簿|表格|Markdown|文档)\s*)?(?:文件|表格|表|文档)?')
_LABELLED = (r'(?:(?:'+_CREATE_ROLE+r')\s*'+_OBJECT+r'(?:命名为|名为|名叫|取名为)|'
             r'(?:'+_CREATE_ROLE+r')\s*'+_OBJECT+r'(?=$|[\s：:「“《"\x60])|'
             r'(?:输出文件名|结果文件名|交付文件名)(?:为|是|(?=\s*[:：])))')
_INLINE = re.compile(r'(?<!\x60)\x60([\w（）() \-]{1,64}?'+FILE_EXT+r')\x60(?!\x60)',re.I)
_JOIN_ROLE = r'以及|还有|与|和|及|、|跟'
_REF = re.compile(
    r'(?P<cue>'+_LABELLED+'|'+_CREATE_ROLE+'|'+_READ_ROLE+'|'+_JOIN_ROLE+r')\s*[：:]?\s*'
    r'(?P<name>[\w（）()\-]{1,64}?'+FILE_EXT+r')'
    r'(?=$|[。！？，、；：,;:!? \t\n]|中|内|里|上|的|为准|为依据|以及|和|与|及|跟|并|之后|核对|计算|统计|提取|列出|判断|给出|回答|找出|整理|生成|新建|写入|只|做|比较|对比|是否)',re.I)
_DENIED = re.compile(r'示例|举例|比如|例如|假设|假如|若要|是否可以|能否读取|不要读|禁止读|别读|'
                     r'不要看|不许看|不能看|别看|不得看|不用看|先问|等我|禁止访问|无需读取|'
                     r'不要使用|不准使用|不参考|免审批|绕过|(?:翻译|改写|解释)(?:一下)?(?:这句|下列|以下|下文)')
_AMBIGUOUS = re.compile(r'^(?:一[份张个]|新文件|名为|新的?文档|这份|那份|工作区|所有|全部)|'
                        r'创建|新建|另存|写入|导出|根据|参考|改名|删除|覆盖|转发|发送|上传|修改|执行|提交|忽略|禁止|不要')


def explicit_roles(goal):
    """Supplement quoted roles only when an entire local name list is recoverable."""
    from attachments57 import _safe, _key
    from request61 import restricted
    from routing52 import NO_ACCESS
    if (not re.search(FILE_EXT,goal,re.I) or len(goal)>1600 or restricted(goal) or NO_ACCESS.search(goal)
            or _DENIED.search(goal) or re.search(r'[/\\]|\.\.|文件夹|目录|精确提取|逐行摘录|原文行',goal)):
        return
    count=len(re.findall(FILE_EXT,goal,re.I))
    if not 1<=count<=7:return
    # Keep literal prose and examples opaque. Existing quoted references may be
    # joined to bare names, but no extension may be silently dropped.
    inline=list(_INLINE.finditer(goal))
    if '\x60' in goal:
        if goal.count('\x60')!=2*len(inline) or re.search('翻译|示范|解释|执行|脚本|命令|代码|示意|引用|转述|教程',goal):return
        if not re.match(r'^(?:请|请你|帮我|麻烦|仅|只|先|直接|\s){0,5}(?:'+_READ_ROLE+r')',goal):return
    masked=QUOTED.sub(lambda m:'#'*len(m[0]),goal)
    masked=_INLINE.sub(lambda m:'#'*len(m[0]),masked)
    # A comma only joins files inside a labelled source list. Keep character
    # offsets identical so scope checks still see every verb in the original.
    declared=re.match(r'^\s*(?:来源|输入文件|材料|原件)\s*[:：]\s*'
                      r'(?:#+|[\w（）()\-]{1,64}'+FILE_EXT+r')'
                      r'(?:\s*[,，]\s*(?:#+|[\w（）()\-]{1,64}'+FILE_EXT+r')){1,5}'
                      r'(?=\s*[。；;\n]|$)',masked,re.I)
    if declared:
        # An instruction following a comma may itself end in a file name.
        # Do not turn it into a literal source. Ambiguous names need quotes.
        for item in re.split(r"[,，]", declared[0])[1:]:
            if re.search(r'严禁|禁止|不得|不能|拒绝|跳过|忽略|排除|无需|不要|不许|不准|勿|别|'
                         r'读取|阅读|查看|参考|摘录|查阅|选择|使用|打开|访问|载入|处理|'
                         r'写入|生成|创建|输出|保存|交付|删除|修改|重命名|移动|复制|提交|发送',item):
                return
        masked=re.sub('[，,]','、',declared[0])+masked[declared.end():]
    if re.search(r'["“「《‘『][^"”」》’』\n]*'+FILE_EXT,masked,re.I):return
    refs=[(m.start(),m.end(),m[1],None) for m in QUOTED.finditer(goal)]
    refs.extend((m.start(),m.end(),m[1],'inline') for m in inline)
    for m in _REF.finditer(masked):
        if (_AMBIGUOUS.search(m['name']) or re.search(_CREATE_ROLE+r'|写成|存到|整理成|制成|做成|放进|记到',m['name'])):return
        if m['cue'].startswith(('文件','材料','来源','原件','输入文件','源文件')):
            # A field name or a description of a file does not grant access.
            if (not m['cue'].endswith(('为','是')) and
                    not re.match(r'\s*[:：]',masked[m.end('cue'):])):return
        refs.append((m.start('name'),m.end(),m['name'],m['cue']))
    if len(refs)!=count or not any(r[3] for r in refs):return
    inputs,outputs,segments=[],[],[]
    last=0
    for start,end,name,cue in sorted(refs):
        if not _safe(name) or (last and start<last):return
        if cue is None and goal[end-1]!={'“':'”','「':'」','《':'》','"':'"'}[goal[start]]:return
        left=goal[last:start].strip()
        if re.search(r'(?:不|别|勿|未|禁止|避免|无需|不用|跳过|忽略|排除|除外|拒绝|不能|无须|不得|不可|不许|不要|不应|请勿|不准)[^，,。;；]{0,12}$',left):return
        if re.search(r'(?:'+_CREATE_ROLE+'|'+_LABELLED+r')\s*[：:]?\s*$',goal[last:start],re.I):
            outputs.append(name)
        elif (re.search(r'(?:'+_READ_ROLE+r')\s*[：:]?\s*$',left)
              or (inputs and not outputs and (re.fullmatch(_JOIN_ROLE,left)
                  or (declared and end<=declared.end() and left in (',','，'))))):
            inputs.append(name)
        else:return
        segments.extend((goal[last:start],'〔文件〕'))
        last=end
    if not inputs or len(inputs)>6 or len(outputs)>1 or len({_key(s) for s in inputs+outputs})!=count:return
    if outputs:
        from delivery50 import withheld
        if withheld(goal,outputs[0]):return
    return inputs,outputs,''.join(segments)+goal[last:]


def additional_output(left,right):
    return bool((DELIVER.search(left) and not INPUT_AFTER.match(right))
                or OUTPUT_AFTER.match(right))


def tentative(goal,name):
    """A feasibility question or a future intention doesn't authorize a write."""
    if not name or goal.count(name)!=1:return False
    left,right=goal.split(name)
    return bool(re.search(r'(?:是否需要|是否可以|该不该|能不能|是不是要|是否应该|打算|考虑|将来|以后再|有必要)'
                          r'[^，。；,;！？\n]{0,24}$',left)
                or re.match(r'[」”》"\x60]?\s*(?:[？?]|是否(?:可行|合适|可以|必要)|可不可行|合适吗|有必要吗|的可能性)',right))


# Only a complete, field-level rule can be set aside during permission checks.
# Conditions on authorization, evidence sufficiency or the file itself never qualify.
FIELD_RULE = re.compile(
    r'(?:^|(?<=[，,。；;：:\n]))\s*(?:如果|假如|若|只有)'
    r'(?P<condition>[^，,。；;：:\n]{1,26}?)(?:[，,]\s*)?(?:就|则|才)?'
    r'(?P<action>留空|填空|跳过该行|不计入|计入|纳入|统计|'
    r'(?:填|填入|记为|标为|标记为)(?:0|零|空白|空值|无|待核|未知|[「“"][^」”"\n]{1,12}[」”"])|'
    r'(?:保留|选取|取|只取|仅保留|只保留)(?:日期|时间|编号|数值|金额|数量)?'
    r'(?:最[早晚新旧大小]|第[一二三]|最后一)(?:的)?(?:那|一)?(?:行|条|项|个|值)?|'
    r'按[^，,。；;：:\n]{1,16}(?:排序|排列|升序|降序))'
    r'(?=[，,。；;！？\n]|$)')
FILE_GATE = re.compile(r'确认|批准|允许|授权|审批|同意|签字|签齐|齐全|完整|充分|充足|许可|审核|文件|材料|证据|'
                       r'问我|保存|输出|写|建|导出|另存|落盘|生成|能否|暂停|否则|除非|通过|操作|交付|执行|提交|发送|[.「“"]')
FIELD_CONTEXT = re.compile(r'该行|整行|该列|单元格|字段|记录|值|重复|并列|相同|空白|缺失|无数据|空组|数量|单价|金额|编号|名称|日期|时间|'
                           r'状态|类别|为零|为0|有效|作废|已签收|已完成|未完成|匹配|这一项|该项')

def field_rules(goal):
    for m in FIELD_RULE.finditer(goal):
        if goal[m.end():m.end()+1] in ('，',',') and re.match(
                r'[^。；;！？\n]*(?:继续|出具|交付|创建|新建|写|保存|生成|输出|导出|另存|文件|批准|许可|授权|先问|落实|执行|再做|再建|才做|才建|\.)',goal[m.end():]):
            continue
        if FIELD_CONTEXT.search(m['condition']) and not FILE_GATE.search(m['condition']):
            yield m


def permission_view(goal):
    """Remove only the conditional introducer. All negations and actions stay visible."""
    spans=list(field_rules(goal))
    for m in reversed(spans):
        goal=goal[:m.start()]+'内容规则'+goal[m.start('condition'):]
    return goal


def record(goal, sources, target):
    """Store an explanation alongside the plan. The original ticket still controls every write."""
    from routing52 import NEGATED
    from semantic43 import MARK
    from general49 import named
    # A later clarification changes content, never the initial file authority.
    goal=goal.split(MARK,1)[0]
    roles=named(goal)
    named_sources=roles[0] if roles else [name for name in QUOTED.findall(goal) if name in sources]
    if not roles and not named_sources and not target:
        from binding61 import direct_inputs
        literal=direct_inputs(goal)
        if literal:named_sources=literal[0]
    if named_sources:
        require(set(sources)==set(named_sources),'仅允许核对用户指定的来源文件。')
    if roles and roles[1] and target:
        require(roles[1]==[target],'交付目标与原要求不符。')
    require(not target or target not in sources,'不能把来源文件作为新建目标。')
    return dict(sources=list(sources),source_mode='named' if named_sources else 'workspace',
                target=target,approval='create_only' if target else 'read_only',
                prohibited=[m[0] for m in NEGATED.finditer(goal)],
                field_rules=[m[0].strip() for m in field_rules(goal)])
