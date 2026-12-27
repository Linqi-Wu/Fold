"""Bounded independent observations for unfamiliar Smart requests. No tools or I/O."""
from collections import Counter
from decimal import Decimal
import json
import re

from agent import require
from evidence40 import UNTRUSTED
from planning import dumps

LIMIT=900
NUM=r'-?\d{1,10}(?:\.\d{1,6})?'
VALUE=re.compile(NUM+r'\Z')
KEY=re.compile(r'[\w-]{1,32}\Z')
IDENTITY=re.compile(r'(?:编号|序号|批号|单号|代号|编码|代码|名称|工位|姓名|货号|品名|ID|号)$',re.I)
OLD=re.compile('原定|计划|预定|应有|目标|标准|预计|初测|上期|之前|原值|预算|应收|应交|账面|理论')
NEW=re.compile('实际|实测|现有|完成量|复测|本期|之后|现值|实收|实交|实盘|实付')
UNIT=re.compile(r'(?:千克|公斤|毫升|毫米|厘米|小时|分钟|件|人|个|元|米|升|克|秒|次|张|台|份|套|支|箱|分|%|％)$')

def display(x):
    return format(x.normalize(),'f') if x else '0'

def reference_time(clock,direction,offset):
    """Clock correction is independent of the order in which events were observed."""
    from quality42 import minutes,clock as render
    require(direction in ('快','慢') and type(offset) is int and 0<=offset<1440,'请核实钟差方向和分钟数。')
    return render(minutes(clock)+(-offset if direction=='快' else offset))

def clocks(goal,corpus):
    if not re.search('时刻|时间|先后|发生|校时|时钟|分钟|时差',goal):return []
    pairs=re.findall(r'(?<!\d)((?:[01]\d|2[0-3]):[0-5]\d)[，,（( ]*(?:该钟|此钟|时钟)?比(?:标准|基准|实际)时间(快|慢)(?:了)?\s*(\d{1,3})分钟',
                     '\n'.join([goal,*corpus.docs.values()]))
    return [f'读数{t}，{d}{v}分钟，换算为基准时间{reference_time(t,d,int(v))}' for t,d,v in pairs[:6]]

def instructions(g):
    items=[]
    if re.search('时钟|校时|时差|先发生|先后顺序|快了|慢了|提前了',g):
        items.append('对齐时基。快钟读数减快的分钟，慢钟读数加慢的分钟。无偏差证据时勿假定同步或推断因果，不编造举例。')
    if re.search('差异|偏差|计划与|变化|相差|差额|多了|少了|缺口|增减',g):
        items.append('逐对象给出基准、实测、差多少及方向，写明单位和未完成的后续动作。如指定字段、字数或行数，只在规定格式内表达。')
    if re.search('条件|例外|指引|异常|须|说明|何时|注意事项',g):
        items.append('分清每个条件下的触发、动作和记录要求。资料内让操作人员核对、上报等属于正文，勿当成向用户提问。不得自行补规定。')
    if re.search('先后|同时|恰好|唯一|可行|至少|最多|最少|不能确定|能否|可否|未给|缺少',g):
        items.append('检查可行性和唯一性。解不唯一时只断言所有可行情况都成立的部分，必要时给出反例和决定结论的最小缺项。')
    if re.search('不同|同一|唯一|有效|重复|状态|版本|更正|撤销',g):
        items.append('先确认主键和生效记录，再聚合。分清原始条数、去重对象数和计入数量。无关的统计和内部计算提示一律不写入。')
    return '\n'.join(items)

def signed(a,b):
    return display(Decimal(str(b))-Decimal(str(a)))

def comparisons(header,rows):
    old=[i for i,k in enumerate(header) if OLD.search(k)]
    new=[i for i,k in enumerate(header) if NEW.search(k)]
    if len(old)!=1 or len(new)!=1 or old==new:return []
    i,j=old[0],new[0]
    units=[UNIT.search(header[k]) for k in (i,j)]
    if len({m[0] if m else '' for m in units})!=1:return []
    if any(not VALUE.fullmatch(str(r[k])) for r in rows for k in (i,j)):return []
    return ['按材料的原始行序，未筛选，列「'+header[j]+'」减「'+header[i]+'」依次为 '+
            '、'.join(signed(r[i],r[j]) for r in rows)]

def align(tables):
    if len(tables)!=2:return []
    first,second=tables
    a,b=first[0],second[0]
    fields=[k for k in a if k in b and IDENTITY.search(k)]
    if len(fields)!=1:return []
    name=fields[0]
    def index(table):
        idx=table[0].index(name)
        values=[str(row[idx]) for row in table[1:]]
        if not all(KEY.fullmatch(k) for k in values):return {}
        return Counter(values)
    x,y=index(first),index(second)
    if not x or not y:return []
    common=[k for k in x if x[k]==y[k]==1]
    repeated=list(dict.fromkeys(k for k in [*x,*y] if max(x[k],y[k])>1))
    facts={'两表均唯一':common,'只在前表':[k for k in x if k not in y],
           '只在后表':[k for k in y if k not in x],'存在重复须另审':repeated}
    return ['按「'+name+'」原值对照（未执行筛选，顺序按所列材料）'+dumps(facts)]

def observations(goal,corpus):
    """Observed data may never introduce operations, filters, output paths or new facts."""
    if re.search('公开|脱敏|遮挡|隐去|匿名|打码',goal):return []
    time_hints=clocks(goal,corpus)
    tables=[s['rows'] for book in corpus.tables for s in book]
    if not 1<=len(tables)<=3:return time_hints
    for t in tables:
        if not 2<=len(t)<=42 or not 1<=len(t[0])<=24:return []
        if any(len(row)!=len(t[0]) for row in t):return []
        if not all(isinstance(k,str) and KEY.fullmatch(k) for k in t[0]) or len(set(t[0]))!=len(t[0]):return []
        if UNTRUSTED.search(dumps(t)):return []
    hints=time_hints
    if re.search('同|配对|对照|关联|缺|两表|差|匹配|核|不同|唯一',goal):
        hints.extend(align(tables))
    if re.search('变化|差|多|少|偏|增减|减少|增加|改进|改善',goal):
        for i,t in enumerate(tables,1):
            hints.extend('表'+str(i)+' '+s for s in comparisons(t[0],t[1:]))
    return [s for s in hints if len(s)<=LIMIT and not UNTRUSTED.search(s)][:3]

def headers(g):
    # Only an explicit list of separately quoted columns can be binding.
    found=re.findall(r'(?:表头|列名|字段|[一二两三四五六七八九十\d]?列)(?:分别|依次|为|是|用|按|设为|固定|[：: ])*'
                     r'((?:[「“"][^」”"\n]{1,36}[」”"][、,，和 ]*){2,24})',g)
    if len(found)!=1 or re.search('例如|比如|可选列|等列|自行增加|不限于|至少包含',g):return []
    names=re.findall(r'[「“"]([^」”"\n]+)[」”"]',found[0])
    if len(names)!=len(set(names)) or any('.' in k or '｜' in k or '、' in k for k in names):return []
    return names

def verify(req,text):
    if req.kind!='.xlsx':return
    wanted=headers(req.goal)
    if wanted:
        require(json.loads(text)[0]==wanted,'表头与用户指定列不符，请核对列名和顺序。')

def disagreement(left,right):
    """Describe the first disagreement without disclosing cell contents."""
    if not right:return '第二次核算没有得到完整单表。'
    if left[0]!=right[0]:return '两次核算的表头或列序不同。'
    if len(left)!=len(right):return f'两次核算分别得到 {len(left)-1} 行和 {len(right)-1} 行明细。'
    for i,(a,b) in enumerate(zip(left,right),1):
        for j,(x,y) in enumerate(zip(a,b),1):
            if x!=y:return f'第 {i} 行第 {j} 列的数值或类型无法核对。'
    return '表格内容未通过复核。'

def question(g):
    if re.search('差额|差异|偏差|基准',g):return '尚未生成文件。比较时以哪一列或哪份记录为基准？'
    if re.search('去重|重复|同一|匹配|关联',g):return '尚未生成文件。请确认按哪个字段对应记录，以及遇到重复项时保留哪一条？'
    if re.search('时间|时刻|时长|分钟|截止|日期',g):return '尚未生成文件。请确认采用哪条时间记录及适用的起止条件？'
    if re.search('说明|规则|条件|指引|例外|异常',g):return '尚未生成文件。请确认哪条规定适用于例外情况，未规定的部分是否留空？'
    return '尚未生成文件。请确认应使用哪些数据或判断标准？'
