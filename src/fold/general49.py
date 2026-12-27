"""Bind explicit user instructions and cross-check deliverables without granting tool calls."""
import json
import re
import scope53
from pathlib import Path
from agent import require
from planning import FILE_EXT
from quality42 import unit_count
from semantic43 import QUOTED, BOOK, denied_output

# A quoted extension in a prompt is not enough to infer a destination.
WRITE=re.compile(r'(?:新建|创建|另存|生成|另写|写出|输出|导出|另做|制成|做成|整理成|汇成|写成|保存|存成|落成|写入|写到|写进|放进|填入|另起|留|制作|交付|出具|形成|交给我|给我|建|做|写|拟|存)(?:为|到|成|至|一份|一个|一张|一页|一则|一条|个|份|张|新的?|文件|表格|文档|结果|名为|名叫|叫|命名为|取名|题为|请用|只含正文的|的|[：: ]){0,8}$')
READ=re.compile(r'读取|查阅|参考|材料|文件|清单|工作区|核对|比对|对照|合并|依据|根据|用|见|从|看|按|据|表中|读')
OPPOSE=re.compile(r'(?:不要|不许|不得|别|勿|不用|不必|禁止|无需|不能|不想|先不|不需要|未获准|暂不)[^，。！？；,;\n]{0,25}$')
DIRECT=re.compile(r'^(?:请)?(?:新建|创建)')
def named(goal):
    from project56 import agreement
    exact=agreement(goal)
    if exact:
        return exact['sources'],[exact['target']],goal
    # Resolve a complete bare name before a shorter cue inside its stem.
    return scope53.explicit_roles(goal) or _traditional(goal)

def _traditional(goal):
    """Resolve quoted source lists and one literal target; leave ambiguous cases on the original route."""
    from attachments57 import roles
    attached=roles(goal)
    if attached:return attached
    original=goal
    goal=scope53.literals(goal)
    matches=list(QUOTED.finditer(goal))
    if (not matches or len(matches)!=len(re.findall(FILE_EXT,goal,re.I)) or
            re.search(r'提取.*(?:原文行|包含.*的行)|逐行摘录|文件夹|目录|[/\\]|://',QUOTED.sub('〔文件〕',goal))):
        return
    names=[m[1] for m in matches]
    if len(set(k.casefold() for k in names))!=len(names):return
    # Resolve English or mixed-language projections only when every clause and
    # every quoted name is consumed. No directory search to infer a file role.
    if 2<=len(names)<=7 and re.search(r'\b(?:row|line|format|order)\b',original,re.I):
        from project56 import compile_request
        roles=[]
        for dest in ['']+names:
            spec=compile_request(original,[name for name in names if name!=dest],dest)
            if spec:roles.append((spec['sources'],[dest] if dest else []))
        if len(roles)==1:
            return *roles[0],BOOK.sub('书目',QUOTED.sub('〔文件〕',goal))
    sources=[]
    dest=[]
    inferred=False
    for i,m in enumerate(matches):
        left=goal[matches[i-1].end() if i else 0:m.start()].rstrip()
        right=goal[m.end():matches[i+1].start() if i+1<len(matches) else None].lstrip()
        if scope53.PRIOR_OUTPUT.search(left):
            sources.append(m[1])
            continue
        explicit=(WRITE.search(left) or re.search('(?:给我|请|帮我)准备(?:一份|一个)?$',left)
                  or re.search(r'(?:文件名|命名|取名|文件叫|输出文件|成品名)(?:就|定|为|叫|是|用|[：: ])*$',left))
        if explicit or scope53.additional_output(left,right):
            from delivery50 import policy_text
            if OPPOSE.search(left) or denied_output(policy_text(goal,m[1])):return
            inferred=not explicit
            dest.append(m[1])
        elif READ.search(left) or scope53.INPUT_BEFORE.search(left) or scope53.INPUT_AFTER.match(right) or (
                sources and (scope53.related_input(sources,m[1],left,right) or re.fullmatch(r'[与和及、，,以及跟并同 ]+',left))):
            sources.append(m[1])
        else:return
    if len(dest)>1:return
    if not dest and (len(sources)<2 and not re.search(r'只读|只回|只答|只报|合计|求和|计算|统计|分别|核对|对照|汇总|判断|比较|说明|哪些',goal)):return
    context=QUOTED.sub('',goal)
    if (DIRECT.match(goal) or inferred) and not sources and not (scope53.EVIDENCE.search(context) or
            re.search('材料|工作区|清单|明细|按表|根据|依据|参照|原表|各组|分组|台账|记录',context)):return
    return sources,dest,BOOK.sub('书目',QUOTED.sub('〔文件〕',goal))

def safe_negative(goal):
    # A negated side effect can never be interpreted as permission to write.
    return re.sub(r'(?:不必|不要|不用|不需要|无需|不许|不能|别|勿|禁止|不)(?:实际|真的|直接|替我|帮我)?(?:下单|付款|支付|上传|提交|发送|外发|删除|覆盖)(?=原件|原文件|文件|任何|[，、。！？；,\s]|$)','（仅查阅）',goal)

def focus(goal):
    """Build a short checklist from the user's clauses; no new paths, model calls or executable instructions."""
    rules=[]
    if re.search('时钟|先发生|导致|因果|静音|归因',goal):
        rules.append('区分观察时刻、实际发生时刻和因果。先核对共同对象、时间基准与时钟偏差，再说明证据能否排除其他原因以及需补查的记录。')
    if re.search('差异|待处理|复核|排查|交接|异常|未关闭',goal):
        rules.append('按对象逐条保留原始状态、计划值和实测值、尚未做的检验与原文规定的后续动作。分清已确认、待复测与猜测，不要省略下一步。')
    if re.search('仅|除了|不计|排除|作废|撤销|退|重复|状态|有效|只算|例外|不含|按.*计',goal):
        rules.append('先逐条判定纳入资格与版本，再去重计算。不要把异名、同名或多次更新当成独立对象。')
    if re.search('时段|时间段|时差|时长|时刻|截止|分钟|小时|起止|休息|间隔|重叠|跨日|等待|空闲|持续',goal):
        rules.append('将每段起止时间放到同一时间轴，区分时间点和用时、含端点和不含端点，检查跨日、等待和停用区间。')
    if re.search('排序|顺序|从高|从低|从大|从小|从早|依次|逐一|并列',goal):
        rules.append('过滤后按要求排列，显式处理平局和次级条件，逐一对照结果与原对象。')
    if re.search('合计|剩|总|数量|差|共|每|金额|单价|可用|平均|比例|折|率',goal):
        rules.append('按对象、批次和单位分别复算，检查每个加减项及余额。不得把数字标识当数量，最终一步按用户规则舍入。')
    if re.search('不足|缺|不确定|没给|未给|不明|不够|追问|问我|还需|还要|能否',goal):
        rules.append('信息不足时先明确可以确定的结论与边界，再针对确实缺失的对应关系或数值提问。')
    if re.search('字|行|段|列|句|格式|表头|标题|正文|原样|原文',goal):
        rules.append('逐项检查行、段、表头、限定字数、分隔符和必填字段，保留标识内的符号和前导零。')
    return '\n'.join(rules)

def shape(req,text):
    """Check explicit structure before both the write intent and commit."""
    g=req.goal
    if not req.output:return
    if req.kind=='.xlsx':
        rows=json.loads(text)
        # Only parse an explicitly quoted list following a header declaration.
        match=re.search(r'(?:表头|列名|各列|列顺序|字段)(?:依次|分别|固定|严格|顺序|必须|按|用|设为|为|是|叫|[：: ])*[「“"]([^」”"\n]{2,140})[」”"]',g)
        if match:
            headers=[x.strip() for x in re.split(r'[、|｜,，\t]',match[1])]
            if len(headers)>1 and all(headers):
                require(rows[0]==headers,'工作表的列名和顺序必须与明确给定的表头一致。')
        return
    lines=[s.strip() for s in text.splitlines() if s.strip()]
    for m in re.finditer(r'(?:正文|共|只要|只写|仅写|就写|写成|分为|分成|恰好|严格为|一共|限)(?:为|是|要|设为|写)?\s*([一二两三四五六七八九十]|\d{1,2})(段|行)(?!内|以内|以下|以上|左右|到|至)',g):
        if re.search('不超过|至多|最多|上限|限制在',g[max(m.start()-4,0):m.start()+1]):continue
        require(len(lines)==unit_count(m[1]),'实际正文段落或行数不符合要求。')
    if re.search('不要空行|不留空行|不得有空行|无空行',g):
        require(len(lines)==len(text.splitlines()),'正文含多余空行。')
    for v in re.findall(r'(?:结尾写|末行写|最后一行(?:是|为|固定为)|末尾写)[「“"]([^」”"\n]{1,80})[」”"]',g):
        require(lines and lines[-1]==v,'最后一行与指定内容不一致。')
    for phrase in re.findall(r'(?:不要出现|不能出现|不得出现|不要写出|禁止出现)[「“"]([^」”"\n]{1,60})[」”"]',g):
        require(phrase not in text,'正文包含用户明确要求排除的文字。')
    if re.search(r'每行|一行一个|一条一行',g):
        m=re.search(r'格式(?:固定|严格|为|用|是|按|[：: ])*[「“"]([^」”"\n]{1,120})[」”"]',g)
        if m:
            marks=re.findall('[｜|→\t]',m[1])
            if marks:
                require(all(re.findall('[｜|→\t]',s)==marks and all(c.strip() for c in re.split('[｜|→\t]',s)) for s in lines),
                        '每行的字段数量或分隔符与要求不符。')
