"""Deterministic operators for workbooks, intervals and measurements. No file authority."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING
from datetime import date, timedelta
import json
import re

from agent import require

NUM = r'\d+(?:\.\d+)?'
TIME = r'(?<!\d)([01]?\d|2[0-3])[:：]([0-5]\d)'
RANGE = re.compile(TIME+r'\s*[~～—–至到-]\s*'+TIME)
ACTIVE = re.compile(r'有效|可用|可领|可发|已核销|已完成|已确认|已签收|在用|通过|已入库|已付款|已付|已批准|在库|已生效|已到|合格|正常|已交付')
VOID = re.compile(r'作废|取消|退回|撤销|无效|已废|冲销')
STATUS = re.compile(r'状态|进度|是否|审核|标记|有效性|结果')
IDENTITY = re.compile(r'编号|标识|编码|单号|票号|序号|ID$|代码|凭证号|^号$|批次号',re.I)
COUNT = re.compile(r'数量|件数|箱数|人数|分钟数|金额|库存|余额|合计|张数|重量|总价|可用量|工时|份数|时长|用量|销量')
NEG = re.compile(r'不算|别算|剔掉|排除|除外|剔除|不计|不要|不想|不含|不包括|忽略|去掉|扣掉|扣除|跳过|不收|别把|排掉|不要算')
UNIT = re.compile(r'^(.)数$')


def number(value):
    text = str(value).strip()
    require(bool(re.fullmatch(r'[+-]?\d{1,14}(?:\.\d{1,8})?',text)),'数值含格式、空白或公式，无法核算。')
    return Decimal(text)


def fmt(value):
    return format(value.normalize(),'f') if isinstance(value,Decimal) else str(value)


def col_match(goal, headers):
    return [key for key in sorted(headers,key=lambda x:goal.find(x)) if key in goal]



def difference(goal,fields,data,numeric,output):
    """Two endpoints or two measured fields, never add readings by default."""
    if not re.search('相减|之差|差额|差值|相差|净增|增加了|减去|减掉|减退|差了|用掉|消耗|余量|剩余|增长了',goal):
        return
    times=[clock(minutes(a,b)) for a,b in re.findall(TIME,goal)]
    if len(times)==2 and len(numeric)==1 and not output:
        k=numeric[0]
        timecols=[f for f in fields if all(re.fullmatch(TIME,r[f]) for r in data)]
        if len(timecols)!=1:return
        def lookup(t):
            values=[number(r[k]) for r in data if clock(minutes(*re.fullmatch(TIME,r[timecols[0]]).groups()))==t]
            require(len(values)==1,'端点缺失或重复，请确定 '+t+' 的记录。')
            return values[0]
        a,b=map(lookup,times)
        change=abs(b-a) if re.search('相差|差了',goal) else b-a
        return f'{k}，{times[0]} 为 {fmt(a)}，{times[1]} 为 {fmt(b)}，差值 {fmt(change)}。'
    if len(numeric)!=2:return
    keys=col_match(goal,numeric)
    if len(keys)!=2:
        negative=[k for k in numeric if re.search('退回|已还|已用|消耗|扣除|支出|已付|已发|已领|损耗|退货',k)]
        if len(negative)!=1:return
        keys=[k for k in numeric if k not in negative]+negative
    a,b=keys
    label=next((k for k in fields if k not in numeric and k in goal),fields[0])
    title=re.findall(r'[「“"]([^」”"]{1,16})[」”"]',goal)
    values=[number(r[a])-number(r[b]) for r in data]
    if output=='.xlsx':
        require(len(title)==2 and title[0]==label and title[1] not in fields,'请指定明细列和差额列名称。')
        return json.dumps([title]+[[r[label],int(v) if v==int(v) else float(v)] for r,v in zip(data,values)],ensure_ascii=False)
    if re.search('合计|总额|总共',goal):return f'{a}减{b}合计 {fmt(sum(values))}'
    return '\n'.join(f'{r[label]} {fmt(v)}' for r,v in zip(data,values))


def subtotal(goal,numeric,data):
    qty=[k for k in numeric if re.search('数量|件数|个数|份数|用量|工时',k)]
    price=[k for k in numeric if re.search('单价|每件价格|每件费用|时薪',k)]
    if len(qty)!=1 or len(price)!=1 or not re.search('预算|金额|总额|合计|费用|小计|总价|总共|总计|多少钱',goal):return
    total=sum(number(r[qty[0]])*number(r[price[0]]) for r in data)
    net=bool(re.search('未税|不含税|税前',price[0]))
    response=('未税' if net else '')+'小计 '+fmt(total)
    if net and re.search('(?<!不)含税|税后',goal):
        rates=re.findall(r'税率(?:为|是|按|[：:])?\s*('+NUM+r')\s*[%％]',goal)
        if not rates:return response+'。本次适用税率未确认，无法确定含税总额。请提供本期税率。'
        require(len(rates)==1 and number(rates[0])<=100,'请提供唯一有效税率')
        response+='，含税总额 '+fmt(total*(1+number(rates[0])/100))
    return response


def categorical_order(goal,values):
    pairs=[]
    for v in values:
        if not v:continue
        m=re.search(r'(先|再|然后|最后|后)\s*'+re.escape(v),goal)
        if m:pairs.append((m.start(),v))
    if len(pairs)>1 and len(pairs)==len(values):
        return min(pairs)[0],{v:n for n,(_,v) in enumerate(sorted(pairs))}


def row_summary(row):
    return '，'.join(k+' '+v+(m[1] if (m:=UNIT.fullmatch(k)) else '') for k,v in row.items() if v)


def ordered_groups(goal,fields,numeric,original,data):
    """Sum one measure for each explicitly enumerated group, including empty groups."""
    if not re.search('汇总|合计|求和|总计',goal):return
    header=re.split('(?:列名|两列|表头)(?:用|是|为)?',goal)[-1]
    labels=re.findall(r'[「“"]([^」”"]{1,20})[」”"]',re.split('[。；]',header,1)[0])
    if len(labels)!=2 or labels[0] not in fields:return
    key,title=labels
    measures=[k for k in numeric if k in title]
    if len(measures)!=1:return
    measure=measures[0]
    mark=re.search(r'按([^。；，,]{2,120}?)(?:这个|的)?顺序',goal)
    if not mark:return
    names=[s.strip() for s in re.split('[、/]',mark[1])]
    require(len(names)==len(set(names)) and set(names)<={r[key] for r in original},'未能核对分组范围。')
    totals=defaultdict(Decimal)
    for row in data:totals[row[key]]+=number(row[measure])
    require(not set(names)-set(totals) or bool(re.search(r'写\s*0|填\s*0|补\s*0|记为\s*0',goal)),'请明确空组的处理方式。')
    rows=[[name,int(totals[name]) if totals[name]==int(totals[name]) else float(totals[name])] for name in names]
    return json.dumps([labels]+rows,ensure_ascii=False)


def median_result(goal,numeric,data):
    from statistics import median
    metrics=col_match(goal,numeric) or numeric
    require(len(metrics)==1,'请指定用于计算中位数的列。')
    key=metrics[0]
    value=median(number(row[key]) for row in data)
    answer=f'有效记录 {len(data)} 条，{key}的中位数为 {fmt(value)}。'
    thresholds=re.findall(r'(不超过|不低于|小于|大于|低于|高于|至少|至多|>=|<=|>|<)\s*('+NUM+r')',goal)
    if thresholds:
        require(len(thresholds)==1,'需确认唯一阈值。')
        op,raw=thresholds[0]
        limit=number(raw)
        if op in ('>=','至少','不低于'):passed=value>=limit
        elif op in ('<=','至多','不超过'):passed=value<=limit
        elif op in ('>','大于','高于'):passed=value>limit
        else:passed=value<limit
        answer+='达标。' if passed else '未达标。'
    return answer


def masked_lines(goal,fields,data):
    """Only literal column selections. A suffix request must never fall back to full IDs."""
    request=re.search(r'(?:末|后|最后)\s*([一二两三四五六七八九]|\d{1,2})\s*位',goal)
    if not request:return
    num=request[1].replace('两','二')
    n=int(num) if num.isdigit() else '零一二三四五六七八九'.index(num)
    pattern=re.search(r'[「“"]([^」”"]*[|｜][^」”"]*)[」”"]',goal)
    require(0<n<=12 and pattern,'请给出脱敏后每行的字段和分隔符。')
    parts=re.split(r'[|｜]',pattern[1])
    sep='｜' if '｜' in pattern[1] else '|'
    require(len(parts)==2,'请指定两个字段。')
    keys=[]
    for p in parts:
        label=re.sub(r'(?:最后|末|后)\s*(?:[一二两三四五六七八九]|\d+)\s*位','',p).strip()
        matches=[f for f in fields if label and f.endswith(label)]
        require(len(matches)==1,'请明确脱敏输出字段。')
        keys.append(matches[0])
    def cell(k,p,row):
        v=row[k]
        require(v and '\n' not in v and sep not in v,'输出字段不完整。')
        if request[0] in p:
            require(len(v)>n,'标识太短，已停止。')
            return v[-n:]
        return v
    require(len(set(keys))==2 and sum(request[0] in p for p in parts)==1,'请明确脱敏字段。')
    return '\n'.join(sep.join(cell(k,p,row) for k,p in zip(keys,parts)) for row in data)


def table(goal,tables,output,notes=""):
    """One relation across equal-schema workbooks. Filter, group, order and project actual rows."""
    fields=None
    data=[]
    for t in tables:
        require(len(t)==1 and not t[0].get('clipped'),'需要单表完整记录')
        raw=t[0]['rows']
        require(len(raw)>1 and 0<len(raw[0])==len(set(raw[0])) and all(raw[0]),'需要完整且唯一的表头')
        fields=fields or raw[0]
        require(set(fields)==set(raw[0]),'表头不同，请确认关联字段')
        for row in raw[1:]:
            require(len(row)==len(fields) and not any(x.lstrip().startswith('=') for x in row),'不能使用公式或缺列')
            data.append(dict(zip(raw[0],row)))
    original=data[:]
    statuses=[k for k in fields if STATUS.search(k)]
    ids=[k for k in fields if IDENTITY.search(k)]
    unique=bool(re.search('去重|重复|别算两次|只算一次|不重复|同一.{0,8}一次|不重计',goal))
    void_ids=set()
    primary=next((key for key in ids if key in goal),ids[0] if len(ids)==1 else None)
    if unique and primary:
        void_ids={row[primary] for row in data if any(VOID.search(row[key]) for key in statuses)}
    numeric=[]
    categorical=[]
    for k in fields:
        if k in ids:continue
        if all(re.fullmatch(r'[+-]?\d+(?:\.\d+)?',r[k]) for r in data):
            numeric.append(k)
        else:categorical.append(k)
    ranks={}
    dimension=[]
    for key in categorical:
        values={row[key] for row in data}
        ranking=categorical_order(goal,values)
        if ranking:ranks[key]=ranking
        keep=set()
        exclude=set()
        for value in values:
            if not value:continue
            if value in goal:
                # A mention of an unfinished state does not also select its finished suffix.
                context=goal
                for longer in sorted(values,key=len,reverse=True):
                    if longer!=value and value in longer:context=context.replace(longer,' ')
                relevant=[c for c in re.split(r'[，。；？！,;]',context) if value in c]
                if not relevant or ranking:continue
                if all(NEG.search(c) for c in relevant):exclude.add(value)
                else:keep.add(value)
        if key in statuses:
            active={v for v in values if ACTIVE.fullmatch(v)}
            if not keep and active.isdisjoint(exclude) and len(active)==1 and re.search('有效|可|能领|已|正常|实|冻结|不算|合格|在库',goal):
                keep=active
            if not keep:
                exclude.update(v for v in values if VOID.search(v))
        if re.search(r'(?:未|还没|没有|没分|待分|空着|尚未).{0,6}'+re.escape(key),goal):
            keep={x for x in values if x in ('','无','-','空','待定') or re.match('未|待分|空缺',x)}
            require(keep,'没有符合缺项条件的记录')
        if keep:
            data=[r for r in data if r[key] in keep]
        if exclude:
            data=[r for r in data if r[key] not in exclude]
        if key not in statuses and (len(keep)>1 or key in goal and re.search('分别|各|按|每个|每种|分组',goal)):
            dimension.append(key)
    if unique:
        require(primary,'请明确去重依据的编号列')
        data=[r for r in data if r[primary] not in void_ids]
        counts=Counter(r[primary] for r in data)
        require('' not in counts,'编号为空，不能去重')
        repeated=[n for n,times in counts.items() if times>1]
        data=list({r[primary]:r for r in data}.values())
        if not output and (not numeric or not col_match(goal,numeric)):
            unit='张' if re.search('张数|票|卡片|张',goal) else '条'
            return '去重后共 '+str(len(data))+' '+unit+'。重复的'+primary+'为 '+('、'.join(repeated) or '无')+'。'
    if not output and '中位数' in goal:
        require(data,'没有可计算中位数的记录。')
        return median_result(goal,numeric,data)
    for key in numeric:
        expr=re.search(re.escape(key)+r'\s*(?:为)?(不少于|不低于|不超过|低于|超过|大于|小于|至少|至多|达到|>=|<=|>|<)\s*(-?\d+(?:\.\d+)?)',goal)
        if expr:
            op,v=expr[1],number(expr[2])
            def accept(n):
                if op in ('不少于','不低于','至少','达到','>='):return n>=v
                if op in ('不超过','至多','<='):return n<=v
                if op in ('大于','超过','>'):return n>v
                return n<v
            data=[r for r in data if accept(number(r[key]))]
    require(data,'未发现匹配记录，请核对条件')
    if output=='.xlsx':
        grouped=ordered_groups(goal,fields,numeric,original,data)
        if grouped:return grouped
    delta=difference(goal,fields,data,numeric,output)
    if delta:return delta
    if not output:
        amount=subtotal(goal,numeric,data)
        if amount:return amount
    order=[(pos,k,False) for k,(pos,_) in ranks.items()]
    for key in fields:
        sort=re.search(re.escape(key)+r'\s*(?:按|由|从)?(多到少|高到低|大到小|晚到早|降序|倒序|早到晚|小到大|升序|少到多|低到高)',goal)
        if sort:order.append((sort.start(),key,sort[1] in ('多到少','高到低','大到小','晚到早','降序','倒序')))
    for _,key,desc in sorted(order,reverse=True):
        def sortkey(r):
            if key in ranks:return ranks[key][1][r[key]]
            t=re.fullmatch(TIME,r[key])
            if t:return minutes(t[1],t[2])
            return number(r[key]) if key in numeric else r[key]
        data.sort(key=sortkey,reverse=desc)
    if output in ('.txt','.md'):
        masked=masked_lines(goal,fields,data)
        if masked:return masked
    if output=='.xlsx' or re.search('只留|只列|只保留|列出|清单|名单|一条一行|每行一',goal):
        require(not re.search('相减|相差|减去|差额|之差|乘以|折算|换算|汇总|合计|总计|求和|小计|余量|平均|剩余',goal),'请明确运算及结果列，未复制原表。')
        target=re.split('只留|只保留|只列|只要|列出|输出列|表头为',goal)[-1]
        target=re.split('[，。；：:,;]',target,1)[0]
        projection=col_match(target,fields) or fields
        rows=[projection]+[[float(number(r[k])) if k in numeric and '.' in r[k] else int(r[k]) if k in numeric else r[k] for k in projection] for r in data]
        if output=='.xlsx':return json.dumps(rows,ensure_ascii=False)
        return '\n'.join('、'.join(map(str,r)) for r in rows[1:])
    metric=col_match(goal,numeric) or [k for k in numeric if COUNT.search(k)] or numeric
    if re.search('多少条|几条|多少笔|几笔|记录数|有几行',goal):
        return '符合条件的记录共 '+str(len(data))+' 条。'
    if len(data)==1 and not re.search('合计|总共|平均|汇总|一共|最高|最低|加起来|总数',goal):
        row=data[0]
        if notes and re.search('对上|交叉|同时|核对|放行|对得上',goal):
            links=[r for k,r in row.items() if k not in numeric and re.search(r'\d',r)]
            require(any(re.search(r'(?<![A-Za-z0-9])'+re.escape(v)+r'(?![A-Za-z0-9])',notes) for v in links),'缺少一致的关联编号，请核对依据。')
        return row_summary(row)
    if not metric:return
    if not re.search('合计|共|累计|汇总|总[数额价量计]|求和|合起来|平均|均值|最[高低大小]|加起来|一共|各有多少|一共多少',goal):
        return
    require(len(metric)==1,'请明确统计列')
    k=metric[0]
    unit=UNIT.fullmatch(k)
    unit=unit[1] if unit else ''
    values=[number(r[k]) for r in data]
    if re.search('平均|均值',goal):return k+'平均值 '+fmt(sum(values)/len(values))+unit
    if re.search('最高|最低|最大|最小',goal):
        best=(max if re.search('最高|最大',goal) else min)(values)
        return '\n'.join(' '.join(k+'='+v for k,v in r.items()) for r in data if number(r[k])==best)
    groups=defaultdict(Decimal)
    if dimension:
        for r in data:groups['/'.join(r[key] for key in dimension)]+=number(r[k])
    require(not re.search('相减|差额|相差|增长|税率|余量|相乘|占比',goal),'不能对差额、比例或含税金额直接求和。')
    return '，'.join([f'{g} {fmt(n)}{unit}' for g,n in groups.items()]+['合计 '+fmt(sum(values))+unit])


def minutes(hour,minute):
    return int(hour)*60+int(minute)


def clock(n):
    return ('次日 ' if n>=1440 else '')+f'{n//60%24:02}:{n%60:02}'


def spans(goal,texts):
    """Intersect interval unions, without joining across interruptions."""
    request=re.search(r'(\d{1,2})\s*点(?:(\d+)分)?\s*(?:到|至|—|-)\s*(\d{1,2})\s*点(?:(\d+)分)?',goal)
    slots=[(minutes(a,b),minutes(c,d)) for a,b,c,d in RANGE.findall(goal)]
    if request:
        a,b,c,d=request.groups()
        slots=[(minutes(a,b or 0),minutes(c,d or 0))]
    if not slots:slots=[(0,1440)]
    duration=re.search(r'(\d+)\s*分钟',goal)
    duration=int(duration[1]) if duration else 1
    day=re.search('周[一二三四五六日天]',goal)
    used=0
    for text in texts:
        options=[]
        for clause in re.split('[。\\n]',text):
            if re.search('不办理|暂停|不开放|停止服务',clause):continue
            if day and re.search('周[一二三四五六日天]',clause) and day[0] not in clause:continue
            for piece in re.split('[、；，]',clause):
                if re.search('闭|休息|中断|停办|占用',piece):continue
                options.extend((minutes(a,b),minutes(c,d)) for a,b,c,d in RANGE.findall(piece))
        if options:
            used+=1
            slots=[(max(a,c),min(b,d)) for a,b in slots for c,d in options if min(b,d)-max(a,c)>=duration]
    if not used:return
    if not slots:return '没有连续满足要求的时间段。'
    a,b=min(slots)
    return f'最早 {clock(a)}，连续可用 {clock(a)}–{clock(b)}，共 {b-a} 分钟。'


def relative_time(text):
    base=re.search(r'(?:实际|本次|当天|开始|完成|到达|到场|签收|结束|起算|起始)[^；。\n]{0,12}?'+TIME,text)
    if not base:return
    origin=minutes(base[1],base[2])
    lines=[]
    for c in re.split('[。；\n]',text):
        delta=re.search(r'(\d{1,3})\s*(小时|分钟)',c)
        if not delta:continue
        wait=int(delta[1])*(60 if delta[2]=='小时' else 1)
        if re.search('提前|之前',c):wait=-wait
        label=re.split('可|能|才能|允许',c[delta.end():])[-1].strip(' 后才方，') or '执行'
        lines.append(label+'最早 '+clock(origin+wait))
    if lines:return '\n'.join(lines)


def date_limit(text):
    period=re.search(r'(?:保留|保存|有效期|存档)\s*(\d+)\s*年',text)
    start=re.search(r'(?:验收|登记|入库|签收|办结|生效)(?:日期|时间|日)?[：: ]+(\d{4}-\d{2}-\d{2})',text)
    if not period or not start:return
    d=date.fromisoformat(start[1])
    if re.search(r'(?:次月|下月)(?:1|一|首)日',text):
        d=date(d.year+(d.month==12),d.month%12+1,1)
    elif '次日' in text:d+=timedelta(days=1)
    end=d.replace(year=d.year+int(period[1]))
    return f'保留 {period[1]} 年，{d.isoformat()} 起算，{end.isoformat()} 到期。'


def packs(goal,text):
    batch=re.search(r'(\d+)\s*([\u4e00-\u9fff])[^。]{0,12}?每\2\s*(\d+|[一二三四五六七八九十])',goal)
    pack=re.search(r'每([袋包盒箱捆组卷])\s*(\d+)',text)
    margin=re.search(r'(\d+(?:\.\d+)?)\s*[%％]',goal)
    stock=re.search(r'(?:可用|能用|库存|剩余|还剩|在库|有)\s*(\d+)',goal)
    if not all((batch,pack,stock)):return
    qty=batch[3]
    n=int(qty) if qty.isdigit() else '零一二三四五六七八九十'.index(qty)
    total=int(batch[1])*n
    reserve=int((total*number(margin[1])/100).to_integral_value(rounding=ROUND_CEILING)) if margin else 0
    gap=max(0,total+reserve-int(stock[1]))
    size=int(pack[2])
    require(size>0,'包装规格无效')
    return (f'{batch[1]}×{n}={total}，另留 {reserve}，共 {total+reserve}。扣除可用 {stock[1]}，还差 {gap}。'
            f'每{pack[1]} {size}，向上取整需 {(gap+size-1)//size} {pack[1]}。')


def fit(goal,text):
    size=re.search(r'长\s*('+NUM+r')[，、 ]*宽\s*('+NUM+r')[，、 ]*高\s*('+NUM+r')',text)
    pad=re.search(r'(?:留|增加|加上|加)(?:总共|共)?\s*('+NUM+r')\s*(厘米|毫米|cm|mm)',goal)
    if not size or not pad or re.search(r'每边|允许旋转|可旋转|允许转向',goal):return
    if 'kg' not in text.lower() or pad[2] not in ('厘米','cm') or not re.search('厘米|cm',text,re.I):return
    extra=number(pad[1])*(2 if '每侧' in goal else 1)
    need=[number(x)+extra for x in size.groups()]
    choices=[]
    for line in text.splitlines():
        m=re.fullmatch(r'(\S+)\s+([\d.]+)[xX×*]([\d.]+)[xX×*]([\d.]+)\s+([\d.]+)',line.strip())
        if m and all(number(a)>=b for a,b in zip(m.groups()[1:4],need)):
            choices.append((number(m[5]),m[1],m.groups()[1:4]))
    if choices and '轻' in goal:
        weight,name,dims=min(choices)
        return f'{name}，内尺寸 {"×".join(dims)} {pad[2]}，空重 {fmt(weight)} kg。'


def stock_lengths(goal,text):
    """Uniform cut lengths from independent short pieces plus one contiguous reserve."""
    if not re.search('连续|整段|整块|拼接',goal):return
    request=re.search(r'(\d+)\s*(.)[^，。；]{0,15}[，、 ]*每\2(?:要|用|需要|长)?\s*('+NUM+r')\s*(厘米|毫米|米)',goal)
    if not request:return
    unit=request[4]
    reserve=re.search(r'(?:留|余量|备足)\s*('+NUM+r')\s*'+unit,goal)
    stock=re.search(r'每([卷根条张段])(?:连续|总长|长度|长|为)?\s*('+NUM+r')\s*'+unit,text)
    scraps=re.search(r'(?:分别|剩余|余料|余段)(?:长|为)?\s*([^。\n]+)',text)
    if not reserve or not stock or not scraps:return
    pieces=[number(v) for v in re.findall('('+NUM+r')\s*'+unit,scraps[1])]
    length=number(request[3])
    size=number(stock[2])
    hold=number(reserve[1])
    require(pieces and length>0 and 0<hold<=size and length<=size,'请核实原料长度和预留要求。')
    capacity=[int(v//length) for v in pieces]
    first=int((size-hold)//length)
    rest=int(size//length)
    need=max(0,int(request[1])-sum(capacity)-first)
    total=1+(need+rest-1)//rest
    left=max(0,int(request[1])-sum(capacity))
    return (f'余料分别可裁 {"、".join(map(str,capacity))} {request[2]}，共 {sum(capacity)} {request[2]}，还需 {left} {request[2]}。'
            f'一{stock[1]}预留 {hold} {unit} 后可裁 {first}，其余每{stock[1]}可裁 {rest}。总容量 {first+(total-1)*rest}，最少开 {total} {stock[1]}。')


def schedule(goal,text,tables):
    """Join a uniquely named resource's ready time to confirmed requests."""
    if len(tables)!=1 or len(tables[0])!=1 or '最早' not in goal:return
    raw=tables[0][0]['rows']
    if not raw or len(raw[0])!=2:return
    delay=re.findall(r'(\d{1,3})\s*分钟',text)
    if len(delay)!=1:return
    day=re.search(r'周[一二三四五六日天]',goal)
    ready=[]
    for name,available in raw[1:]:
        if day and re.search('周.',available) and day[0] not in available:continue
        identifier=name.split()[-1] if name.strip() else ''
        start=re.search(TIME,available)
        if identifier and start and re.search(r'(?<![A-Za-z0-9])'+re.escape(identifier)+r'(?![A-Za-z0-9])',text):
            ready.append((identifier,minutes(*start.groups())+int(delay[0])))
    if len(ready)!=1:return
    resource,t=ready[0]
    choices=[]
    for line in text.splitlines():
        if day and re.search('周.',line) and day[0] not in line:continue
        if not re.search('已确认|已批准|已核准|已预约',line):continue
        slot=re.search(TIME,line)
        ids=re.findall(r'[A-Za-z]{1,8}-?\d+',line)
        if slot and ids and minutes(*slot.groups())>=t:choices.append((minutes(*slot.groups()),ids[-1]))
    if choices:
        at=min(x for x,_ in choices)
        names=[name for x,name in choices if x==at]
        require(len(names)==1,'同一时刻有多个预约，请确认优先顺序')
        return f'{resource} 最早可交出 {clock(t)}，可接 {names[0]}，预约 {clock(at)}。'
