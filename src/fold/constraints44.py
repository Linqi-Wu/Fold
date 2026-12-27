"""Bounded, exact subset optimization over a single small sheet. No file or model access."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations
from math import comb
import json
import re

from agent import require
from planning import dumps
from quality42 import NeedsInput, minutes
from proof43 import table


@dataclass(frozen=True)
class Result:
    checked: int
    feasible: int
    winners: int
    sample: tuple
    totals: tuple


def numeric(v):
    s=str(v).strip()
    require(re.fullmatch(r'-?\d{1,10}(?:\.\d{1,6})?',s),'核算列应为有限数值，最多六位小数。')
    return Decimal(s)


def check_bound(v,op,limit):
    return {'<':v<limit,'<=':v<=limit,'=':v==limit,'>=':v>=limit,'>':v>limit}[op]


def solve(rows,spec):
    """Enumerate every k-subset. Never declare an optimum after an incomplete search."""
    require(type(rows)==list and 2<=len(rows)<=41 and type(rows[0])==list,'只支持 1 到 40 个候选。')
    headings=rows[0]
    data=rows[1:]
    require(2<=len(headings)<=24 and all(type(v)==str and v.strip()==v and v for v in headings)
            and len(set(headings))==len(headings)
            and all(type(r)==list and len(r)==len(headings) for r in data),'表格需有唯一表头和完整行。')
    require(type(spec)==dict and {'id','take'}<=spec.keys() and
            not spec.keys()-{'id','take','bounds','order','different','must','skip','conflict','window','where'},'组合条件字段无效。')
    def col(name):
        require(type(name)==str and name in headings,'指定列名不唯一或缺失。')
        return headings.index(name)
    def items(field,width=None,cap=8):
        values=spec.get(field,[])
        require(type(values)==list and len(values)<=cap and
                (width is None or all(type(r)==list and len(r)==width for r in values)),'约束格式或数量不符。')
        return values
    ident=col(spec['id'])
    require(all(type(r[ident]) in (str,int) for r in data),'缺少有效标识。')
    names=[str(r[ident]) for r in data]
    require(len(set(names))==len(names) and all(re.fullmatch(r'[\w（）()\-]{1,40}',x) for x in names),'每个候选必须有唯一的简短标识。')
    k=spec['take']
    require(type(k)==int and 1<=k<=len(data) and comb(len(data),k)<=40000,'组合过多或选择数量不合理，请缩小范围。')
    def ids(seq):
        require(all(type(v)==str and v in names for v in seq) and len(set(seq))==len(seq),'候选编号无效或重复。')
        return frozenset(names.index(s) for s in seq)
    must,skip=ids(items('must')),ids(items('skip'))
    conflicts=[ids(pair) for pair in items('conflict',2,24)]
    require(not must&skip,'同一候选既必须入选又必须排除。')
    bounds=[]
    for name,op,value in items('bounds',3):
        require(op in ('<','<=','=','>=','>'),'比较符无效。')
        bounds.append((col(name),op,numeric(value)))
    order=[]
    for name,direction in items('order',2,4):
        require(direction in ('min','max'),'最优方向必须是 min 或 max。')
        order.append((col(name),1 if direction=='min' else -1))
    distinct=[col(key) for key in items('different')]
    where=[]
    for name,v in items('where',2):
        j=col(name)
        require(type(v)==str and v and any(str(r[j])==v for r in data),'筛选值未见于原表。')
        where.append((j,v))
    numeric_cols=sorted({j for j,_,_ in bounds}|{j for j,_ in order})
    values={j:[numeric(r[j]) for r in data] for j in numeric_cols}
    require(all(str(r[j]).strip() and r[j] is not None for r in data for j in distinct),'互异列有空值。')
    windows=[]
    if 'window' in spec:
        window=items('window')
        require(len(window)==3,'时间约束需要起止列名和缓冲分钟。')
        begin,end,gap=col(window[0]),col(window[1]),window[2]
        require(type(gap)==int and 0<=gap<1440,'缓冲时间无效。')
        windows=[(minutes(str(r[begin])),minutes(str(r[end]))) for r in data]
        require(all(a<b for a,b in windows),'只支持同日非空时段。')
    checked=feasible=winners=0
    best=None
    sample=[]
    observations=[]
    for option in combinations(range(len(data)),k):
        checked+=1
        group=frozenset(option)
        if not must<=group or group&skip or any(pair<=group for pair in conflicts):continue
        if any(str(data[i][j])!=v for j,v in where for i in option):continue
        if any(len({data[i][j] for i in option})<k for j in distinct):continue
        if windows:
            slots=sorted(windows[i] for i in option)
            if any(a[1]+gap>b[0] for a,b in zip(slots,slots[1:])):continue
        sums={j:sum(values[j][i] for i in option) for j in numeric_cols}
        if not all(check_bound(sums[j],op,b) for j,op,b in bounds):continue
        feasible+=1
        rank=tuple(sums[j]*factor for j,factor in order)
        if best is None or rank<best:
            best,winners,sample,observations=rank,0,[],[]
        if rank==best:
            winners+=1
            if len(sample)<6:
                sample.append(tuple(names[i] for i in option))
                observations.append({headings[j]:format(v,'f') for j,v in sums.items()})
    require(checked==comb(len(data),k),'尚未检查全部组合。')
    return Result(checked,feasible,winners,tuple(sample),tuple(observations))


def summary(result):
    if not result.feasible:return f'已核对{result.checked}种组合，满足全部所列约束的组合为0。'
    lines=[f'已核对{result.checked}种，符合{result.feasible}种，最优{result.winners}种。']
    for names,sums in zip(result.sample,result.totals):
        lines.append('、'.join(names)+'　'+'，'.join(k+'合计'+v for k,v in sums.items()))
    if result.winners>len(result.sample):lines.append('只展示前六种。')
    return '\n'.join(lines)


def proposal(goal,corpus):
    """Ask for an optional, data-only proposal. Never turn it into an execution grant."""
    if len(corpus.tables)!=1 or not re.search('选择|选出|挑|选.{0,4}[个家项组台名份场条段]|搭配|任选|选哪|组合|最多|最少|最佳|最优|最低|最高|合适|可行|哪两|哪三|安排',goal):
        return ''
    return ('若用户要求从一张候选表挑固定数量的不同记录，可在末行输出 PICK 和一个紧凑JSON对象。'
            '只填原表列名、原始标识、任务与材料明确给出的约束。id为候选标识列，take为选取条数。'
            'bounds为合计约束列表，每项[列名,比较符,数值]，比较符为<、<=、=、>=、>。'
            'order按优先级列[列名,"min"或"max"]，按合计比较。different是要求各不相同的列名列表。'
            'must和skip为必选和禁选标识列表，conflict为不能同选的标识对列表。where为逐行相等筛选[列名,原值]的列表。'
            '同日不可重叠可填window为[开始列,结束列,相邻缓冲分钟数]，没有间隔要求填0。不可表达的条件写在NEED，切勿臆造。')


def unique(pairs):
    require(len(pairs)==len(dict(pairs)),'组合约束字段不能重复。')
    return dict(pairs)


def suggestion(goal,corpus,plan):
    lines=[line[5:].strip() for line in plan.splitlines() if line.startswith('PICK ')]
    if len(lines)!=1 or len(lines[0])>1300 or not proposal(goal,corpus):return ''
    try:
        headers,rows=table(corpus)
        spec=json.loads(lines[0],object_pairs_hook=unique,parse_float=str)
        if type(spec)!=dict:return ''
        source=goal+'\n'+'\n'.join(corpus.docs.values())
        source_numbers={numeric(s) for s in re.findall(r'(?<!\d)\d{1,10}(?:\.\d{1,6})?(?!\d)',source)}
        source_numbers.update(Decimal(i) for i,c in enumerate('零一二三四五六七八九十') if c in source)
        if '两' in source:source_numbers.add(Decimal(2))
        if spec.get('take') not in source_numbers:return ''
        for _,_,v in spec.get('bounds',[]):
            if numeric(v) not in source_numbers:return ''
        if spec.get('window') and spec['window'][2] and spec['window'][2] not in source_numbers:return ''
        if any(s not in source for key in ('must','skip') for s in spec.get(key,[])):return ''
        if any(s not in source for pair in spec.get('conflict',[]) for s in pair):return ''
        if any(v not in source for _,v in spec.get('where',[])):return ''
        result=solve([headers]+rows,spec)
        return ('按候选条件穷举，须核对原文中遗漏的条件和优先级。条件 '+dumps(spec)+'\n'+summary(result))[:920]
    except (TypeError,KeyError,ValueError,IndexError,ArithmeticError,RecursionError):
        return ''


def inferred(goal,corpus):
    """Extract literal subset constraints independently. Never grants write authority."""
    if not proposal(goal,corpus):return ''
    try:
        head,rows=table(corpus)
        label,=[h for h in head if h in ('编号','名称','项目','代号','场次','货号','姓名')]
        token,=re.findall(r'(?:选出?|挑出?|挑选|安排|任选)([一二两三四五六七八九十]|\d{1,2})(?=[项个名场家条份段组])',goal)
        n=int(token) if token.isdigit() else '零一二三四五六七八九十'.index(token.replace('两','二'))
        spec=dict(id=label,take=n,bounds=[],order=[],different=[])
        scores=[]
        for name in head:
            h=re.escape(name)
            if re.search(h+'(?:必须|要求|要|需)?(?:不同|互异|各不相同)',goal):spec['different'].append(name)
            for op,limit in re.findall(h+r'(?:的)?(?:合计|总和|之和)(?:必须)?(不超过|不低于|不少于|至少|至多|小于|大于|等于)(\d+(?:\.\d+)?)',goal):
                spec['bounds'].append([name,{'不超过':'<=','不低于':'>=','不少于':'>=','至少':'>=','至多':'<=','小于':'<','大于':'>','等于':'='}[op],limit])
            for m in re.finditer(h+'(?:合计|之和|总和)?(?:为)?(最高|最低|最大|最小)',goal):
                scores.append((m.start(),[name,'max' if m[1] in ('最高','最大') else 'min']))
        spec['order']=[v for _,v in sorted(scores)]
        if not scores or not (spec['bounds'] or spec['different']):return ''
        gap=re.findall(r'(?:至少间隔|最少间隔|至少隔|间隔至少|至少相隔|至少留出)(\d{1,3})分钟',goal)
        if gap:
            begin,=[h for h in head if h in ('开始','开始时间','开始时刻','起始')]
            end,=[h for h in head if h in ('结束','结束时间','结束时刻','终止')]
            minutes_gap,=gap
            spec['window']=[begin,end,int(minutes_gap)]
        return suggestion(goal,corpus,'PICK '+dumps(spec))
    except (TypeError,ValueError,IndexError):return ''


def arithmetic(goal,corpus):
    """Surface quantitative consequences, never authorization or final prose."""
    raw='\n'.join(corpus.docs.values())
    hints=[]
    if re.search('剩|结余|余额|库存',goal):
        for a,u,op,b in re.findall(r'(?:原有|原来有|期初|起初有)(\d{1,8})([个包件卷份本箱张支台套元])，(用去|消耗|领走|发出|补入|入库|新增|购入)(\d{1,8})\2',raw):
            sign='+' if op in ('补入','入库','新增','购入') else '-'
            outcome=int(a)+(1 if sign=='+' else -1)*int(b)
            hints.append(f'{a}{u}，{op}{b}{u}后，{a}{sign}{b}={outcome}')
    if '双面' in raw and re.search('纸|页|排版',goal) and not re.search('不可双面|禁止双面|不能双面|必须单面',raw):
        per=re.findall(r'每一?面(?:恰有|有|能放|可放|能排|可排)?(\d{1,4})个?(?:独立)?(?:版位|位置|格子|格)',raw)
        pages=re.findall(r'(\d{1,7})页(?:正式|待印|需印|正文)',raw)
        if len(per)==len(pages)==1 and int(per[0]):
            size=int(per[0])*2
            total=int(pages[0])
            count=(total+size-1)//size
            hints.append(f'按每页占一个位置且双面均可用，每张容量{size}，{total}页需要{count}张，余{count*size-total}个位置。')
    if len(corpus.tables)==1 and re.search('并排|宽度相加|合计|上限',raw):
        try:
            headers,rows=table(corpus)
            for idx,h in enumerate(headers):
                match=re.fullmatch('(宽|长度|长|宽度|深度|高|高度|重|重量)(厘米|毫米|米|千克|公斤|克)',h)
                if not match:continue
                dim,unit=match.groups()
                bounds=re.findall(dim+r'(?:度)?(?:为|共|是|上限)?(\d{1,8})'+unit,raw)
                known=[r[idx] for r in rows if str(r[idx]) not in ('待量','未知','待测','待定','未测','')]
                if len(bounds)!=1 or not known or len(known)!=len(rows)-1:continue
                cap=int(bounds[0])
                amount=sum(map(numeric,known))
                hints.append(f'若{h}列需相加且上限为{cap}，已知合计{amount}，余下一个未知值最多{cap-amount}{unit}。')
        except (ValueError,IndexError,TypeError):pass
    return hints[:8]


def natural(goal,corpus):
    """Only accept a fully consumed, unambiguous Chinese subset query."""
    if not re.fullmatch(r'从表中选出?[^。！？\n]+[。？]?',goal):return
    parts=re.split('[，,；;]',goal.rstrip('。？'))
    count=re.fullmatch(r'从表中选出?([1-9]\d?|[一二三四五六七八九两十])(?:项|个|名|条|家|场)',parts[0])
    if not count or len(parts)<2:return
    k=int(count[1]) if count[1].isdigit() else '零一二三四五六七八九十'.index(count[1].replace('两','二'))
    headers,rows=table(corpus)
    if headers[0] not in ('编号','代号','方案','项目','名称','姓名','场次'):return
    spec=dict(id=headers[0],take=k,bounds=[],different=[],order=[])
    ops={'不超过':'<=','不少于':'>=','至少':'>=','至多':'<=','小于':'<','超过':'>','等于':'='}
    for part in parts[1:]:
        matches=[]
        for col in headers:
            rest=part.removeprefix(col) if part.startswith(col) else None
            if rest in ('互异','不同','各不相同'):matches.append(('different',col))
            if rest:
                bound=re.fullmatch(r'合计(不超过|不少于|至少|至多|小于|超过|等于)(\d+(?:\.\d+)?)',rest)
                if bound:matches.append(('bounds',[col,ops[bound[1]],bound[2]]))
            obj=re.fullmatch(r'(先求|优先|再选|再按|其次)?'+re.escape(col)+r'(?:合计)?(最高|最低|最小|最大)',part)
            if obj and ((not spec['order'] and obj[1] in (None,'先求','优先')) or
                        (spec['order'] and obj[1] in ('其次','再选','再按'))):
                matches.append(('order',[col,'max' if obj[2] in ('最高','最大') else 'min']))
        if len(matches)!=1:return
        key,value=matches[0]
        spec[key].append(value)
    return spec


def exact(goal,corpus,ext):
    """Optional user-authored contract in Smart mode, parsed without a model."""
    if not goal.startswith('组合核算 '):
        if ext or len(corpus.tables)!=1 or corpus.docs:return
        try:spec=natural(goal,corpus)
        except (ValueError,IndexError,TypeError):return
        if not spec:return
        try:
            headers,rows=table(corpus)
            return 'constraints',summary(solve([headers]+rows,spec))
        except ValueError as err:raise NeedsInput(str(err)) from err
    if ext or len(corpus.tables)!=1 or corpus.docs:raise NeedsInput('组合核算只读，请只保留一个候选工作表。')
    try:
        headers,rows=table(corpus)
        spec=json.loads(goal.split(' ',1)[1],object_pairs_hook=unique,parse_float=str)
        return 'constraints',summary(solve([headers]+rows,spec))
    except (TypeError,ValueError,KeyError,ArithmeticError,RecursionError) as err:
        raise NeedsInput('请核对候选表、列名、组合数量和比较条件。') from err
