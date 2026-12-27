"""Local completion checks. No desktop permissions, paths, dynamic execution or model tools."""
from decimal import Decimal, DecimalException, localcontext
import re
import json

from agent import require
from calculations40 import fmt


class NeedsInput(ValueError):
    """An unresolved choice. The caller must not prepare or write an artifact."""


# Recursive descent over a tiny decimal grammar. Both operands and cost are capped.
NUMBER=r'[0-9]{1,14}(?:\.[0-9]{1,10})?'
CLOCK=r'(?:[01]?\d|2[0-3]):[0-5]\d'


def calculate(expr,known=None):
    require(0<len(expr)<=200 and re.fullmatch(r'[0-9. \t()+*/×÷−-]+',expr),'只支持十进制四则运算。')
    src=expr.replace('×','*').replace('÷','/').replace('−','-')
    tokens=re.findall(NUMBER+r'|\S',src)
    require(0<len(tokens)<=60,'算式过长。')
    it=iter(tokens)
    tok=next(it)
    def take():
        nonlocal tok
        value=tok
        tok=next(it,None)
        return value
    def parse(depth=0,minimum=0):
        require(depth<12,'算式嵌套过深。')
        negative=tok=='-'
        if negative:take()
        if tok=='(':
            take()
            x=parse(depth+1)
            require(take()==')','括号不匹配。')
        else:
            require(tok and re.fullmatch(NUMBER,tok),'数字格式错误。')
            x=Decimal(take())
            require(known is None or x in known,'数字缺少来源。')
        if negative:x=-x
        while tok in ('+','-','*','/'):
            precedence=2 if tok in ('*','/') else 1
            if precedence<minimum:break
            op=take()
            y=parse(depth+1,precedence+1)
            if op=='*':x*=y
            elif op=='/':
                require(y,'除数为零。')
                x/=y
            elif op=='+':x+=y
            else:x-=y
            require(abs(x)<Decimal('1e20'),'计算结果过大。')
        return x
    with localcontext() as ctx:
        ctx.prec=38
        result=parse()
        require(tok is None,'算式无效。')
        return result


def formula_hints(plan,source):
    known={Decimal(x) for x in re.findall(r'\d+(?:\.\d+)?',source) if len(x)<=26}
    known.update([0,1,2,7,10,24,60,100,1000])
    results=[]
    for line in plan.splitlines()[:14]:
        if not line.startswith('CALC '):continue
        expr=line[5:].strip()
        try:
            value=calculate(expr,known)
        except (ValueError,DecimalException):continue
        results.append(expr+' = '+fmt(value))
        known.add(abs(value))
    return results[:6]


def check_equations(text):
    # Check a complete arithmetic ratio displayed as a percentage. Round at
    # the precision actually shown. A trailing x100 already scales the ratio.
    for m in re.finditer(r'([0-9.()+*/×÷−\- \t]{1,200})[=＝]\s*(-?'+NUMBER+r')\s*[%％]',text):
        expr=m[1].strip()
        if not re.search(r'[/÷]',expr) or re.search(r'\d+\s+\d+',expr):continue
        if m.start() and text[m.start()-1] in '0123456789.%％*/÷×+-−':continue
        try:actual=calculate(expr)
        except (DecimalException,ValueError):
            if re.search(r'[/÷]\s*0(?:\.0+)?(?![\d.])',expr):raise ValueError('不能除以零。')
            continue
        if not re.search(r'[×*]\s*100\s*$',expr):actual*=100
        tolerance=Decimal('0.5').scaleb(-len(m[2].partition('.')[2]))
        require(abs(actual-Decimal(m[2]))<=tolerance,'百分比与分子、分母不一致。')
    # Match an entire expression instead of incorrectly evaluating the last two operands.
    for match in re.finditer(r'([0-9.()+*/×÷−\- \t]+)[=＝]\s*(-?'+NUMBER+r')(?![\d.%％])',text):
        expr=match[1].strip()
        if not re.search(r'[+×*/÷−-]',expr) or re.search(r'\d+\s+\d+',expr):continue
        if match.start(1) and text[match.start(1)-1] in ':%：％':continue
        try:actual=calculate(expr)
        except (DecimalException,ValueError):
            if re.search(r'[/÷]\s*0(?:\.0+)?(?:\D|$)',expr):raise ValueError('不能除以零。')
            continue
        require(abs(actual-Decimal(match[2]))<=Decimal('0.000001'),'显式算式的结果错误。')


def minutes(clock):
    require(re.fullmatch(CLOCK,clock),'时间格式无效。')
    h,m=map(int,clock.split(':'))
    return h*60+m


def clock(n):
    days,t=divmod(n,1440)
    return ({-1:'前日 ',0:'',1:'次日 '}.get(days,f'{days:+d}日 ')+f'{t//60:02d}:{t%60:02d}')


def intervals(window,segments):
    """Clip to a reporting window and measure the union, counting overlaps once."""
    start,end=map(minutes,window)
    require(start<end and len(segments)<=100,'请指定同日有效统计区间。')
    pairs=[]
    for a,b in segments:
        a,b=minutes(a),minutes(b)
        require(a<b,'区间跨日或结束不晚于开始。')
        if a<end and b>start:pairs.append((max(start,a),min(end,b)))
    merged=[]
    for a,b in sorted(pairs):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    return sum(b-a for a,b in merged),[(clock(a),clock(b)) for a,b in merged]


def temporal(goal,corpus):
    """Generate scoped observations. Keep alternative populations separate."""
    hints=[]
    times=re.findall(r'(?<!\d)'+CLOCK,goal)
    if len(times)==2 and re.search('重叠|合并|时段|去重|时长|分钟',goal):
        for book in corpus.tables:
            for tab in book:
                head,*rows=tab['rows']
                if not rows:continue
                cols=[i for i in range(len(head)) if all(re.fullmatch(CLOCK,str(r[i])) for r in rows)]
                if len(cols)!=2:continue
                cats=[i for i,h in enumerate(head) if re.fullmatch('类型|状态|类别|性质|分类|用途',h)]
                k=cats[0] if len(cats)==1 else None
                groups={}
                for row in rows:
                    label=str(row[k]) if k is not None else '全部'
                    if not re.fullmatch(r'[\w-]{1,16}',label):continue
                    groups.setdefault(label,[]).append([str(row[i]) for i in cols])
                for label,pairs in list(groups.items())[:6]:
                    try:total,spans=intervals(times,pairs)
                    except ValueError:continue
                    hints.append(label+' 区间并集 '+str(total)+'分钟 '+'、'.join(a+'–'+b for a,b in spans))
    text='\n'.join(corpus.docs.values())
    offsets=list(dict.fromkeys(re.findall(r'UTC\s*([+\-−])([01]?\d|2[0-3]):([0-5]\d)',text)))
    if len(offsets)==2 and re.search('时间|时区|本地|当地',goal):
        def offset(v):return (-1 if v[0]!='+' else 1)*(int(v[1])*60+int(v[2]))
        def label(v):return 'UTC'+v[0]+v[1]+':'+v[2]
        plain=re.sub(r'UTC\s*[+\-−]\d+:\d+','',text)
        durations=re.findall(r'(\d{1,3})\s*分钟',plain)
        for a,b in [offsets,offsets[::-1]]:
            diff=offset(b)-offset(a)
            for t in list(dict.fromkeys(re.findall(r'(?<!\d)'+CLOCK,plain)))[:4]:
                stamp=minutes(t)+diff
                result=f'{label(a)} {t} → {label(b)} {clock(stamp)}'
                if len(durations)==1:result+=f'，再过{durations[0]}分钟为{clock(stamp+int(durations[0]))}'
                hints.append(result)
    return [x[:260] for x in hints[:8]]


def unit_count(s):
    return int(s) if s.isdecimal() else '零一二三四五六七八九十'.index(s.replace('两','二'))


def check_delivery(req,value):
    """Hard requirements come from the user only. A reviewer cannot waive them."""
    goal=req.goal
    ask=bool(re.search(r'(?:再|先|需要|并|请|接着|然后)(?:向我确认|问我|询问我|跟我确认|追问我)',goal)
             and not re.search('如果|若|除非|不必|必要时|无需|不用|不要|不需要|才问',goal))
    if not req.output and ask:
        require(re.search(r'[?？]|请(?:您)?确认|请问',value),'需要向用户追问，不能自行选定。')
    if req.kind=='.xlsx':
        rows=json.loads(value)
        if len(rows)<2 and not re.search('空表|只.*表头|模板|无数据|仅.*列名',goal):
            raise NeedsInput('没有可核对的明细。请确认是否只需要表头？')
        m=re.search(r'(?:表头|列名|列叫|列为|列依次为)(?:依次|分别|用|为|是|叫|按|设为|\s|[：:])*((?:[「“"][^」”"\n]{1,40}[」”"][、和，, ]*){2,24})',goal)
        if m:
            names=re.findall(r'[「“"]([^」”"\n]+)[」”"]',m[1])
            require(rows[0]==names,'实际表头或列顺序与用户指定的不符。')
        return
    if not req.output:return
    if re.search(r'请问|无法判断|无法确认|资料不足|信息不足|证据不足|无法得出|尚不明确|还需提供|待用户确认',value):
        raise NeedsInput('材料无法确定最终内容。请补充缺失的依据或说明选择标准？')
    m=re.search(r'(?:合成|只写|仅写|只要|写成|限|用|压成|不超过|控制在|恰好|一共|共)([一二两三四五六七八九十]|\d{1,2})句',goal)
    if m:
        count=len([part for part in re.split(r'[。！？!?]+|(?<!\d)\.(?!\d)|\n+',value) if part.strip()])
        cap=unit_count(m[1])
        require(0<count<=cap if m[0].startswith(('不超过','控制在')) else count==cap,'成品句数不符合要求。')
    limit=re.search(r'(?:最多|不超过|限|控制在)\s*(\d{1,4})\s*(?:个)?(?:字|字符)',goal)
    if limit:require(len(value)<=int(limit[1]),'成品超过指定字数。')
    if re.search('每行|逐行|每条一行',goal):
        separators=[s for s in ('｜','|','→','\\t') if s in goal]
        if len(separators)==1:
            sep=separators[0]
            require(all(sep in line and all(c.strip() for c in line.split(sep)) for line in value.splitlines()),'逐行字段不完整。')
        if len(separators)>1 and '格式' in goal:
            fmt=re.search('格式[为是用按：: ]*[「“"]([^」”"]+)[」”"]',goal)
            if fmt:
                pattern='['+re.escape(''.join(separators))+']'
                layout=re.findall(pattern,fmt[1])
                if layout:
                    require(all(re.findall(pattern,line)==layout and all(x.strip() for x in re.split(pattern,line))
                                for line in value.splitlines()),'逐行分隔符或字段不完整。')


def needs_recount(req,sheet):
    if req.kind!='.xlsx' or len(sheet)<2:return False
    return any(type(v) in (float,int) or (isinstance(v,str) and re.search(r'\d',v)) for r in sheet[1:] for v in r)


def reconcile(left,right):
    """Require independent agreement on row identity, column labels, cell types and amounts."""
    if len(left)!=len(right):return False
    for a,b in zip(left,right):
        if len(a)!=len(b):return False
        for x,y in zip(a,b):
            if type(x) in (int,float) and type(y) in (int,float):
                if Decimal(str(x))!=Decimal(str(y)):return False
            elif type(x)!=type(y) or x!=y:return False
    return True
