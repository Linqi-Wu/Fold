"""Bounded integer inference for ranges, rates, unions and missing intersections."""
from decimal import Decimal,ROUND_CEILING
import re
from tables50 import need,count

def intersection(total,a,b,both=None):
    need(0<=a<=total and 0<=b<=total,'分类总数')
    lo,hi=max(0,a+b-total),min(a,b)
    if both is None:return lo,hi
    need(lo<=both<=hi,'交叉统计')
    return a+b-both,total-a-b+both,a-both,b-both

def interval(first,last,blocked,width):
    need(first<=last and width>0 and all(first<=n<=last for n in blocked),'可用编号范围与排除项')
    cursor=first
    for edge in sorted(set(blocked)) + [last+1]:
        if edge-cursor>=width:return cursor,cursor+width-1
        cursor=edge+1
    return None

def rate(rows,percent):
    need(0<=percent<=100,'百分比')
    unknown=[]
    total=known=0
    for label,size,ok in rows:
        n=count(size)
        total+=n
        if ok in ('','待报','缺失','未报','未知'):
            unknown.append((label,n))
        else:
            good=count(ok)
            need(good<=n,'通过数量')
            known+=good
    need(len(unknown)==1 and total>0,'缺失分组与总数')
    target=int((Decimal(total)*percent/100).to_integral_value(rounding=ROUND_CEILING))
    label,size=unknown[0]
    gap=max(0,target-known)
    status=('已达到最低要求' if gap==0 else '即使全部通过也不够' if gap>size else
            '目前不能断定，'+label+'至少还需通过'+str(gap)+'件')
    return (f'合计{total}件，已确认通过{known}件。要达到{percent}%至少需通过{target}件。'
            f'{status}。请补充{label}的{size}件中实际通过的件数。')

def enrichment(mass,current,target):
    """Two components, no loss, only the enriched pure component is added."""
    from fractions import Fraction
    need(mass>0 and 0<=current<=target<100,'初始与目标百分比')
    before=Fraction(mass)*current/100
    added=Fraction(mass)*(target-current)/(100-target)
    total=mass+added
    need((before+added)*100==target*total,'终值比例')
    return before,mass-before,added,before+added,total

def blend(goal,card):
    if not ('只能加纯' in goal and '最少加' in goal and '最终' in goal and '无损耗' in card):return
    record=re.fullmatch(r'当前[^，。\d]{1,16}共(\d{1,8})(克|千克|毫升|升)，其中([\u4e00-\u9fff]{1,8})占(\d{1,3})[%％]，'
                        r'([\u4e00-\u9fff]{1,8})占(\d{1,3})[%％]。目标是([\u4e00-\u9fff]{1,8})占(\d{1,3})[%％]，'
                        r'[^，。；]{1,18}直接相加；无损耗。?',card)
    if not record:return
    mass,unit,a,p,b,q,component,target=record.groups()
    if component not in (a,b) or '只能加纯'+component not in goal or unit not in goal:return
    if component==b:a,b,p,q=b,a,q,p
    need(a!=b and int(p)+int(q)==100,'混合物初始占比')
    rates=[int(s) for s in re.findall(r'占(\d{1,3})[%％]',goal)]
    rates+=[10*'零一二三四五六七八九十'.index(s) for s in re.findall(r'占([一二三四五六七八九十])成',goal)]
    need(rates==[int(target)],'目标占比')
    before,other,add,after,total=enrichment(int(mass),int(p),int(target))
    return (f'初始{a}{before}{unit}、{b}{other}{unit}。最少加入纯{a}{add}{unit}。'
            f'最终{a}{after}{unit}、{b}{other}{unit}，共{total}{unit}，{a}占{target}%。')

def exact(goal,corpus,ext):
    if ext:return
    if not corpus.docs and len(corpus.tables)==1 and len(corpus.tables[0])==1:
        from evidence40 import UNTRUSTED
        from planning import dumps
        if UNTRUSTED.search(dumps(corpus.tables)):return
        h,*rows=corpus.tables[0][0]['rows']
        target=re.findall(r'(?:不低于|至少达到|达到)(\d{1,3}(?:\.\d+)?%|[一二三四五六七八九十]成)',goal)
        if (len(target)==1 and len(h)==3 and h[1] in ('送验件','送检件','总件数') and h[2] in ('通过件','一次通过件','合格件')
                and '缺' in goal and '至少' in goal and '几件' in goal and not re.search('各组|按组|加权|排除|剔除',goal)):
            p=target[0]
            percent=Decimal(p[:-1]) if p.endswith('%') else Decimal('零一二三四五六七八九十'.index(p[0])*10)
            return 'missing-rate',rate(rows,percent)
    if corpus.tables or len(corpus.docs)!=1:return
    card=next(iter(corpus.docs.values()))
    value=blend(goal,card)
    if value:return 'enrichment',value
    if '连续' in goal and '最小' in goal and re.search('起号|起始|起点',goal):
        amount=re.findall(r'连续的?\s*(\d{1,7})\s*(?:张|个|号|件)',goal)
        serial=re.fullmatch(r'[^。\d]*编号\s*(\d{1,10})\s*(?:至|到|~|-)\s*(\d{1,10})[，,]每号一.。((?:(?:作废|已?预留|禁用|已占用|停用)\s*[\d、，, ]+[。；])+)(?:只能从一段连续编号中选。)?',card)
        if len(amount)==1 and serial and not re.search('偶数|奇数|尾号|间隔|跳过|开头',goal):
            excluded=list(map(int,re.findall(r'\d+',serial[3])))
            value=interval(int(serial[1]),int(serial[2]),excluded,int(amount[0]))
            return 'available-range',(f'最小起号为{value[0]}，末号为{value[1]}，共{amount[0]}个连续编号。此前没有足够长的可用区间。'
                                      if value else '排除不可用编号后，没有足够长的连续区间。')
    if not re.search('交叉|交集|至少有其中一种|至少一种',goal):return
    figures=re.findall(r'\d{1,9}',card)
    if len(figures) not in (3,4) or re.search(r'[\d][.%]|[-负]\d|约\d|另有|更正',card):return
    pair=re.search(r'(?:。|；)([\u4e00-\u9fff]{1,15})(\d+)(?:份|个|件|人)?[，,]([\u4e00-\u9fff]{1,15})(\d+)',card)
    if not pair or not re.search(r'(?:总数|共|总计)\s*'+figures[0]+r'(?!\d)',card) or [pair[2],pair[4]]!=figures[1:3]:return
    a,b=pair[1],pair[3]
    if a not in goal or b not in goal:return
    if len(figures)==3 and '最小' in goal and '最大' in goal and re.search('可同时|可以重叠',card):
        lo,hi=intersection(*map(int,figures))
        state='无法唯一确定' if lo!=hi else '可以唯一确定'
        return 'intersection-bounds',f'{a}与{b}的交叉数最小为{lo}，最大为{hi}，{state}。可补充同时满足这两项的实际交叉统计或逐条配对记录。'
    if len(figures)==4 and re.search('两项都有|两者都有|两种都有|交集',card) and '都没有' in goal:
        union,none,onlya,onlyb=intersection(*map(int,figures))
        return 'inclusion-exclusion',f'至少一种共{union}，两种都没有的有{none}。仅{a}有{onlya}，仅{b}有{onlyb}。'
