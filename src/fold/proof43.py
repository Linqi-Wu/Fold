"""Verified, narrowly scoped workspace operators. Pure data in, result or clarification out."""
from decimal import Decimal
import re

from agent import require
from planning import dumps
from quality42 import NeedsInput
from semantic43 import field, integer


def fewest(target, values, available):
    """Bounded minimum-cardinality sum. Split multiplicities into 0/1 lots."""
    require(type(target) is int and 0<target<=25000 and 1<=len(values)==len(available)<=24,
            '请缩小整数目标值或种类数。')
    require(all(type(v) is int and 0<v<=10**9 for v in values)
            and all(type(n) is int and 0<=n<=10**9 for n in available),'面值和库存需要有效整数。')
    require(len(set(values))==len(values),'请先合并重复面值。')
    # Binary lots cover every allowed count, including an incomplete last lot.
    lots=[]
    for i,(v,n) in enumerate(zip(values,available)):
        n=min(n,target//v)
        width=1
        while n:
            k=min(n,width)
            lots.append((i,k,v*k))
            n-=k
            width*=2
    require(len(lots)*target<=2000000,'整数目标与库存组合过大。')
    cost=[target+1]*(target+1)
    cost[0]=0
    history=[]
    for _,k,amount in lots:
        choices=bytearray(target+1)
        for x in range(target,amount-1,-1):
            alt=cost[x-amount]+k
            if alt<cost[x]:
                cost[x]=alt
                choices[x]=1
        history.append(choices)
    if cost[target]>target:return None
    result=[0]*len(values)
    remaining=target
    for (i,k,amount),choices in zip(reversed(lots),reversed(history)):
        if choices[remaining]:
            result[i]+=k
            remaining-=amount
    require(remaining==0 and all(0<=n<=a for n,a in zip(result,available)) and sum(result)==cost[target]
            and sum(a*b for a,b in zip(values,result))==target,'组合库存与目标核对失败。')
    return result


def fit_percent(width,height,limit_w,limit_h):
    """Use integer dimensions in the same base unit. No rounding before the fit check."""
    require(all(type(n) is int and 0<n<=10**10 for n in (width,height,limit_w,limit_h)),'请输入正整数尺寸。')
    pct=min(limit_w*100//width,limit_h*100//height)
    require(pct>0,'没有可用的正整数缩放比例。')
    require(width*pct<=limit_w*100 and height*pct<=limit_h*100
            and (width*(pct+1)>limit_w*100 or height*(pct+1)>limit_h*100),'边界复核失败。')
    return pct,Decimal(width*pct)/100,Decimal(height*pct)/100


def increment(before,after,modulus):
    require(all(type(x) is int for x in (before,after,modulus)) and 2<=modulus<=10**9
            and 0<=before<modulus and 0<=after<modulus,'起止读数超出计数器范围。')
    difference=after-before if after>=before else modulus-before+after
    require(0<=difference<modulus and (before+difference)%modulus==after,'计数器回算不一致。')
    return difference


def table(corpus):
    require(len(corpus.tables)==len(corpus.tables[0])==1,'需要一个完整的工作表。')
    rows=corpus.tables[0][0]['rows']
    require(2<=len(rows)<=81 and len(set(rows[0]))==len(rows[0]) and
            '列名 '+dumps(rows[0]) in corpus.citations.values()
            and all(dumps(r) in corpus.citations.values() for r in rows[1:]),'请确认表格行、列完整且没有可疑指令。')
    return rows[0],rows[1:]


def bounded(goal,corpus):
    if corpus.docs or not re.search('最少|最小张数|尽量少',goal):return
    if re.search('至少[一二三四五六七八九十0-9]|必须用|优先|指定面|所有组合|每种|最多用|只用|扣除|保留|只报|只答|分别|不同方案|证明|列出全部|其中|但|除外|排除|只能用',goal):return
    targets=re.findall(r'(?:刚好|正好|恰好|凑足|凑齐|凑出|凑成|凑到|恰为|等于)\s*(\d{1,5})\s*(点|元|分|积分)',goal)
    if len(targets)!=1 or len(re.findall(r'\d+',goal))!=1:return
    amount,unit=targets[0]
    headers,rows=table(corpus)
    price=field(headers,'面值 券面点数 券面金额 点数 面额 每张点数 单张面值')
    supply=field(headers,'可用 可用数 可用张数 可用数量 可兑换数量 可用库存 剩余张数')
    if len(set(headers)-{headers[price],headers[supply],'冻结张数','冻结数量','冻结','已用张数','已用数量'}):return
    v=[integer(r[price]) for r in rows]
    a=[integer(r[supply]) for r in rows]
    counts=fewest(int(amount),v,a)
    if counts is None:return '当前可用库存无法恰好凑出'+amount+unit+'。'
    parts=[f'{d}{unit}×{n}张' for d,n in zip(v,counts) if n]
    return '、'.join(parts)+f'，共{amount}{unit}，最少{sum(counts)}张。'


def scale(goal,corpus):
    if corpus.tables or len(corpus.docs)!=1 or not re.search('最大|尽可能大',goal):return
    if not re.search('整数百分比|整数比例|百分比为整数',goal) or not re.search('不(?:得|准|允许|可|能)?旋转|禁止旋转',goal):return
    if not re.search('宽.{0,6}高',goal) or not re.search('比例|等比',goal):return
    data=next(iter(corpus.docs.values()))
    if re.search(r'边距|留白|出血|偏移|至少留|裁去|步长|倍数|只给|只能缩小|不得放大|不放大|上限|\d+\s*[%％]|英寸|厘米|像素|只报|多页|解释|列式|证明|公式',goal+data):return
    pairs=re.findall(r'宽(?:度)?\s*[为是：:]?\s*(\d{1,6})\s*(毫米|mm)?[，,、\s]*高(?:度)?\s*[为是：:]?\s*(\d{1,6})\s*(毫米|mm)',data,re.I)
    if len(pairs)!=2 or len(re.findall(r'\d+',data))!=4 or re.search(r'\d[.．]\d',data):return
    if not re.search(r'(?:原|图案|图片|样张|图像)[^。；\n]{0,14}宽.*?(?:有效|区域|可用|版面|纸张|容器|画布|边框)[^。；\n]{0,14}宽',data,re.S):return
    w,h,x,y=[int(row[i]) for row in pairs for i in (0,2)]
    p,a,b=fit_percent(w,h,x,y)
    if p>100:return
    return f'最大整数缩放比例为{p}%，宽{a}毫米，高{b}毫米。'


def counters(goal,corpus):
    """Synthesize a two-column table only with an explicit wrap rule and unique eligible readings."""
    if len(corpus.docs)!=1 or not re.search('读数|抄表|计数器|表计',goal):return
    policy=next(iter(corpus.docs.values()))
    if not re.search('最多(?:回绕|回卷|回零|归零|翻转|溢出)(?:一|1)次',policy):return
    if re.search('倒转|反向|重置|倍率|换表|校正|修正系数|排除|只列|不含|去掉|仅列|降序|升序|另加|合计|汇总|不计|平均|按时间|倒序',policy+goal):return
    limit=re.findall(r'(?:从|达到|到)?(\d{1,9})(?:下[一1](?:次|转|格)|再加[一1]|后|之后)?(?:回到|返回|转到|变为|归)\s*0(?!\d)',policy)
    heading=re.search(r'(?:列名|表头)(?:为|用|依次为|是|按|分别是|[：:\s])*[「“"]([\w（）()]{1,20})[」”"][、，,和\s]*[「“"]([\w（）()]{1,20})[」”"](?![、，,和\s]*[「“"])',goal)
    if len(limit)!=1 or not heading or not re.search('净|差|增量|用量|消耗|变化',heading[2]):return
    if not re.search('(?:小于|低于|更小|变小|较小).{0,15}(?:回绕|回卷|回零|归零|翻转|溢出)',policy):return
    headers,rows=table(corpus)
    ident=field(headers,heading[1])
    first=field(headers,'上次 上次读数 起始读数 起始 前次有效 起数 期初读数 前次读数 起点')
    last=field(headers,'本次 本次读数 本次抄数 终止读数 结束读数 期末读数 本期读数 终点')
    if len(headers)>4 or len({ident,first,last})!=3:return
    labels=list(dict.fromkeys(str(r[ident]).strip() for r in rows))
    require(all(re.fullmatch(r'[\w\-]{1,30}',v) and not v.startswith('-') for v in labels),'标识列有空值或异常文本。')
    if len(headers)==4:
        state=field(headers,'状态 有效性 标记')
        eligible=list(dict.fromkeys(re.findall(r'(?:只取|仅取|只用|仅用|仅采用|只采用|仅计算)[^。；，]{0,12}?(已核实|已确认|确认|通过|有效)',policy)))
        if len(eligible)!=1 or re.search('未确认|非有效|未通过|非确认|不通过',policy):return
        rows=[r for r in rows if r[state]==eligible[0]]
    if len(labels)!=len(rows) or len(set(r[ident] for r in rows))!=len(rows):
        raise NeedsInput('每个对象必须恰有一条有效读数。请确认遗漏或重复的记录。')
    sequence={name:goal.find(name) for name in labels}
    if all(i>=0 for i in sequence.values()) and len(set(sequence.values()))==len(labels):
        labels.sort(key=sequence.get)
        if not re.search(r'[、，,及和\s]+'.join(map(re.escape,labels)),goal):return
    elif not re.search('原表顺序|原行序|原顺序',goal):return
    modulus=int(limit[0])+1
    try:
        totals={str(r[ident]).strip():increment(integer(r[first]),integer(r[last]),modulus) for r in rows}
    except ValueError as err:
        raise NeedsInput('请核实计数器有效读数和回绕上限。') from err
    return dumps([list(heading.groups())]+[[name,totals[name]] for name in labels])


def resolve(goal,corpus,ext):
    if re.search('【用户补充】|先问|若|假如|除非|才允许|分别考虑|保密|脱敏|匿名|字数|不超过.{0,3}字|只写.{0,2}句',goal):return
    operators=[]
    if ext=='.xlsx' and corpus.tables:
        operators=[('counter-delta',counters)]
    elif not ext:
        if corpus.tables:operators=[('bounded-sum',bounded)]
        elif corpus.docs:operators=[('uniform-scale',scale)]
    for method,compute in operators:
        try:result=compute(goal,corpus)
        except NeedsInput:raise
        except (ArithmeticError,ValueError,IndexError,TypeError):continue
        if result:return method,result
