"""Small, read-only worksheet checks. No execution of formulae or model code."""
import re
from decimal import Decimal
from collections import defaultdict
from planning import dumps
from evidence40 import UNTRUSTED
from quality42 import NeedsInput
from transfer51 import headers

STATUS=re.compile('状态|结果|结论|验收|是否|标志|标记|有效性|审核')
REJECT=re.compile('不通过|不合格|不计|未|已退|退回|待|取消|撤销|无效|作废|拒绝|终止|不确认|失败')
POSITIVE=re.compile('^通过$|^确认|^已|^签收$|^有效$|^合格$|^完成$|^是$|^接受$')
DISTINCT=re.compile('不同|去重|不重复|唯一|重复.{0,8}一次')
SCALAR=re.compile(r'^[\w\-（）() ]{1,30}$')
REDACT=re.compile('公开|脱敏|遮挡|隐去|匿名|打码|末.{0,2}位|后.{0,2}位')
def numeric(x):
    return type(x) in (int,float) and abs(x)<10**12 and Decimal(str(x)).is_finite()

def tables(goal,corpus):
    if REDACT.search(goal):return []
    result=[]
    for book in corpus.tables:
        for sheet in book:
            data=sheet['rows']
            if not 2<=len(data)<=81 or not 1<=len(data[0])<=20:return []
            h,*rows=data
            if not all(isinstance(k,str) and SCALAR.fullmatch(k) for k in h) or len(set(h))!=len(h):return []
            if any(len(r)!=len(h) for r in rows) or UNTRUSTED.search(dumps(data)):return []
            result.append((h,rows))
    return result if len(result)<=5 else []

def summaries(g,corpus):
    """Partition by observed key and status. Do not guess eligibility or combine units."""
    if not re.search('总|分组|各|每|合计|计数|不同|去重|汇总|累计|统计|数量|多少|金额|平均|单价',g):return []
    out=[]
    for ix,(h,rows) in enumerate(tables(g,corpus),1):
        key=next((i for i,x in enumerate(h) if not STATUS.search(x) and x in g and re.search('组|类|批|册|号|部门|区域|名称|项目|编号|代码',x)),0)
        if not all(SCALAR.fullmatch(str(r[key])) for r in rows):continue
        status=[i for i,k in enumerate(h) if STATUS.search(k) or k in ['口径','单位','类型','类别','币种'] or k.endswith('单位')]
        idx=list(dict.fromkeys([key]+status))
        if len(idx)>4:continue
        groups=defaultdict(list)
        for row in rows:groups[tuple(row[i] for i in idx)].append(row)
        if len(groups)>16:continue
        for j,k in enumerate(h):
            if j in idx:continue
            nums=all(numeric(r[j]) for r in rows)
            additive=nums and not re.search('率|比|序|号|编码|代码|时间|日期|分值|单价|均价|每|比例|百分|温度|排名|编号|优先|格式',k)
            if not additive and not DISTINCT.search(g):continue
            if not all(numeric(r[j]) or SCALAR.fullmatch(str(r[j] or '')) for r in rows):continue
            summary=[]
            for keys,part in groups.items():
                values=[r[j] for r in part]
                stats=[*keys,len(values),len(set(values))]
                if additive:stats.append(format(sum(Decimal(str(v)) for v in values),'f'))
                summary.append(stats)
            labels=[h[i] for i in idx]+['记录条数',k+'去重数']+([k+'原始和'] if additive else [])
            line='表'+str(ix)+' 分组原值（未筛选，不同单位不可相加）'+dumps([labels]+summary)
            if len(line)<500 and not UNTRUSTED.search(line):out.append(line)
    return out[:3]

def subset(goal,h,rows):
    """Only select a status literal with a unique, explicit match in the request."""
    states=[i for i,k in enumerate(h) if STATUS.search(k)]
    if not states:
        if re.search('只计|只有|仅|确认|筛选|排除|忽略|除外|不算|不计|有效',goal):return
        return rows
    if len(states)!=1 or not re.search('只统计|只计|仅计|只算|仅算|只纳入|仅统计',goal):return
    j=states[0]
    values=set(r[j] for r in rows)
    if not all(type(v)==str and v for v in values):return
    matches=[v for v in values if POSITIVE.search(v) and not REJECT.search(v)
             and (v in goal or (len(v)>=3 and v[0:2]+'要'+v[2:] in goal))]
    if len(matches)==1 and all(v in matches or REJECT.search(v) for v in values):
        return [r for r in rows if r[j]==matches[0]]

def distinct_ranges(g,corpus,ts,names):
    """Verify count-distinct and optional extrema against source cells, even if both drafts made the same mistake."""
    if not DISTINCT.search(g) or len(names) not in (2,4) or len(ts)!=1:return
    h,rows=ts[0]
    if h[0]!=names[0] or len(h) not in (2,3) or not re.search('不同|唯一|去重|不重复',names[-1]):return
    if len(h)==3 and not STATUS.search(h[-1]):return
    if re.search('按天|按月|分段|仅取|最大.{0,4}组|范围内|排除|除外|优先|排序|倒序|逆序|最后一次',g):return
    stem=re.sub('编号$|号码$|号$|编码$|代码$','',h[1])
    if not stem or stem not in names[-1] or len(names)==4 and not (
        re.search('最早|最小|最低|起始',names[1]) and re.search('最晚|最大|最高|结束',names[2])
        and all(stem in n for n in names[1:3])):return
    kept=subset(g,h,rows)
    if kept is None:return
    if not all(type(r[0])==str and SCALAR.fullmatch(r[0]) and (numeric(r[1]) or type(r[1])==str and SCALAR.fullmatch(r[1])) for r in rows):return
    if len(names)==4 and not all(numeric(r[1]) for r in kept):return
    groups=list(dict.fromkeys(r[0] for r in rows))
    if corpus.docs:
        if len(corpus.docs)!=1:return
        card=next(iter(corpus.docs.values())).strip()
        m=re.fullmatch(r'[^：:\n]{0,12}(?:顺序|次序|名单)[：:]([\w、，, -]+)[。.]?',card)
        if not m:return
        groups=[k.strip() for k in re.split(r'[、，,]',m[1])]
        if len(set(groups))!=len(groups) or not set(r[0] for r in rows)<=set(groups):return
    if not re.search('顺序|次序|原序|先后',g):return
    result=[names]
    for group in groups:
        values={r[1] for r in kept if r[0]==group}
        if not values and not re.search('0|零',g):return
        pair=[]
        if len(names)==4:
            if not values and not re.search('无',g):return
            pair=[min(values),max(values)] if values else ['无','无']
        result.append([group,*pair,len(values)])
    return result

def unit_amounts(g,corpus,ts,names):
    if corpus.docs or len(ts)!=1 or len(names)!=3:return
    h,rows=ts[0]
    if not (len(h) in (3,5) and h[0]==names[0] and re.fullmatch('总件数|件数|总数量|数量',names[1])
            and re.fullmatch('合计元|金额(?:元|（元）)?|总价(?:元|（元）)?|总金额(?:元|（元）)?',names[2])):return
    if re.search('税|运费|汇率|四舍五入|取整|排序|降序|折后|扣减|跳过|不计|去重|仅|只算|筛选|按组|千元',g):return
    if not re.search('原序|原顺序|原表顺序|原始顺序|逐行|按行',g) or re.search('折扣|其他费用',re.sub('没有折扣或其他费用|无折扣|没有折扣','',g)):return
    if len(h)==3:
        if h[1] not in ('数量','件数') or h[2] not in ('单价','单价元','单价（元）'):return
    elif (not re.fullmatch('包装数量|包数|箱数|套数',h[1]) or not re.fullmatch('每[包套箱]件数',h[2])
          or h[3] not in ('报价元','报价（元）','价格元','单价元') or h[4] not in ('计价口径','口径','计价单位')):return
    result=[names]
    for row in rows:
        if not isinstance(row[0],str) or not SCALAR.fullmatch(row[0]):return
        qty,scale,price,basis=(row[1],1,row[2],'每件') if len(h)==3 else row[1:]
        if basis not in ('每件',h[2][:2]) or type(qty)!=int or type(scale)!=int or not (0<=qty<10**7 and 0<scale<10**5 and numeric(price) and price>=0):return
        amount=Decimal(str(price))*qty*(scale if basis=='每件' else 1)
        if amount>10**12 or Decimal(str(float(amount)))!=amount:return
        result.append([row[0],qty*scale,int(amount) if amount==int(amount) else float(amount)])
    return result

def expected(req,corpus):
    if req.kind!='.xlsx':return
    names=headers(req.goal)
    ts=tables(req.goal,corpus)
    if not ts or not names:return
    for op in (distinct_ranges,unit_amounts):
        result=op(req.goal,corpus,ts,names)
        if result:return result

def verify(req,corpus,rows):
    from quality42 import reconcile
    reference=expected(req,corpus)
    if reference and not reconcile(reference,rows):
        raise NeedsInput('请核对分组、去重或计价规则。按原始明细复算的结果与草稿不同，未写入文件。')
    return bool(reference)

def checklist(g):
    rules=[]
    if re.search('不确定|未定|还没定|还差|补哪|补查|尚未确定|缺少',g):
        rules.append('列出已给的固定量与尚未确定的变量。先答能确认的部分，若要追问只问用户明确未定的量。')
    if re.search('合计|有效|组别|总计|状态|重复|去重|不同|每组|各组|分组',g):
        rules.append('以原始主表或名单逐组建行，含零组。先按状态筛选，按指定键去重，再逐行算小计。不得把记录条数当成不同值个数。')
    if re.search('每件|每包|每套|单价|总价|总额|金额',g):
        rules.append('数量与计价基数分别确定。整包价乘包数，单件价乘实际件数，逐项复核币种和单位。')
    return '\n'.join(rules)
