"""Read-only workspace operators. No model-supplied code, I/O or file names."""
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
from datetime import date, timedelta
from statistics import median
import re

from agent import require
from planning import dumps
import calculations40 as calc
import evidence40 as old


@dataclass(frozen=True)
class Corpus:
    text: str
    citations: dict
    tables: list
    docs: dict


def collect(goal,evidence):
    """Index the original record order. Never let file contents enter tool instructions."""
    require(1<=len(evidence)<=6 and len(dumps(evidence))<=14000,'请缩小本地材料范围。')
    refs={}
    tables=[]
    docs={}
    blocks=[]
    for index,item in enumerate(evidence,1):
        name,data=item['path'],item['data']
        require(item['op'] in ('read','web') and not any(data.get(k) for k in ('error','more_sheets','clipped')),
                '材料不完整，无法复核。')
        lines=[]
        if 'sheets' in data:
            book=data['sheets']
            require(book and not any(s.get('clipped') for s in book),'表格不完整。')
            # Scope public presentation requests to their approved rows before inference.
            if re.search('可公开|对外展示|仅公开|公开标记|允许公开',goal):
                book=old.public_only(goal,[book])[0]
            tables.append(book)
            for sheet in book:
                rows=sheet['rows']
                require(rows and rows[0] and all(len(row)==len(rows[0]) for row in rows),'表头或行缺失。')
                require(not any(str(c).lstrip().startswith('=') for row in rows for c in row),'请提供不含未计算公式的值表。')
                for i,row in enumerate(rows):
                    line=dumps(row)
                    if old.UNTRUSTED.search(line):continue
                    lines.append(('列名 ' if i==0 else '')+line)
        else:
            body=data.get('text','')
            if name.lower().endswith('.pdf'):
                body=re.sub(r'(?<=[\u4e00-\u9fff0-9])\s*\n\s*(?![^。；\n]{1,12}[：:])(?=[\u4e00-\u9fff0-9])','',body)
            if item['op']=='web' and data.get('title'):lines.append('页面标题 '+data['title'])
            for line in body.splitlines():
                chunks=[s for s in re.split('(?<=[。；])',line) if not old.UNTRUSTED.search(s)]
                clean=''.join(chunks).strip()
                if clean:lines.append(clean)
            if lines:docs[name]='\n'.join(lines)
        block=['资料 '+str(index)+' '+name]
        for ix,line in enumerate(lines,1):
            code=f'S{index}R{ix}'
            refs[code]=line
            block.append(code+' '+line)
        if lines:blocks.append('\n'.join(block))
    require(refs,'未找到可核验的材料。')
    return Corpus('\n\n'.join(blocks),refs,tables,docs)


NUMBER=r'\d{1,14}(?:\.\d{1,10})?'
TIME=r'(?:[01]?\d|2[0-3]):[0-5]\d'
DATE=r'\d{4}-\d\d-\d\d'


def numbers(text):
    return {Decimal(v) for v in re.findall(r'\d+(?:\.\d+)?',text) if len(v)<32}


def math_call(op,values):
    if op=='SUM':return sum(values)
    if op=='MEDIAN':return median(values)
    if op=='MEAN':return sum(values)/len(values)
    if op=='MIN':return min(values)
    if op=='MAX':return max(values)
    if op=='COUNT':return Decimal(len(values))
    require(len(values)==2,'需要两个操作数')
    a,b=values
    if op=='SUB':return a-b
    if op=='MUL':return a*b
    if op=='DIV':return a/b
    if op=='PERCENT':return a/b*100
    if op=='CEILDIV':return (a/b).to_integral_value(rounding='ROUND_CEILING')
    raise ValueError('不支持的工具')


def tools(request,source):
    """Line protocol with explicit arity, length and provenance checks."""
    known=numbers(source)|{Decimal(x) for x in (0,1,2,7,10,24,60,100,1000)}
    outputs=[]
    for line in request.strip().splitlines()[:16]:
        if len(line)>340:continue
        words=line.strip().split()
        if not 2<=len(words)<=42:continue
        op,*args=words
        try:
            if op=='OFFSET' and len(args)==2 and re.fullmatch(DATE,args[0]) and args[0] in source:
                require(re.fullmatch(r'-?\d{1,4}',args[1]) and abs(int(args[1])) in known,'日期参数不明确')
                result=str(date.fromisoformat(args[0])+timedelta(days=int(args[1])))
            elif op=='CLOCK' and len(args)==2 and re.fullmatch(TIME,args[0]) and args[0] in source:
                require(re.fullmatch(r'-?\d{1,4}',args[1]) and abs(int(args[1])) in known,'时间参数不明确')
                t=calc.minutes(*args[0].split(':'))+int(args[1])
                require(0<=t<2880,'时间超界')
                result=calc.clock(t)
            else:
                require(all(re.fullmatch('-?'+NUMBER,v) for v in args),'数字格式错误')
                values=list(map(Decimal,args))
                require(all(abs(n) in known for n in values),'缺少原始数字')
                with localcontext() as ctx:
                    ctx.prec=30
                    value=math_call(op,values)
                    require(abs(value)<Decimal('1e14'),'结果过大')
                    value=value.quantize(Decimal('0.00000001'))
                known.add(abs(value))
                result=calc.fmt(value)
        except (DecimalException,ValueError,OverflowError,ZeroDivisionError):
            continue
        outputs.append(' '.join(words)+' = '+result)
    return outputs


# Only multiplicative units are supported. Never infer a dimension from a magnitude.
SCALES={unit:(dimension,Decimal(factor)) for dimension,factors in {
    'length':{'毫米':1,'厘米':10,'分米':100,'米':1000,'千米':1000000,'mm':1,'cm':10,'m':1000,'km':1000000},
    'mass':{'毫克':1,'克':1000,'千克':1000000,'公斤':1000000,'吨':1000000000,'mg':1,'g':1000,'kg':1000000},
    'volume':{'毫升':1,'升':1000,'mL':1,'L':1000},
    'duration':{'秒':1,'分钟':60,'小时':3600},
}.items() for unit,factor in factors.items()}


def convert(value,unit,dest):
    require(unit in SCALES and dest in SCALES and SCALES[unit][0]==SCALES[dest][0],
            '单位缺失、量纲不符或不支持。')
    original=calc.number(value)
    a,b=SCALES[unit][1],SCALES[dest][1]
    scaled=original*a/b
    numeric=int(scaled) if scaled==scaled.to_integral_value() else float(scaled)
    require(abs(scaled)<10**15 and Decimal(str(numeric))*b==original*a,
            '数值无法精确写入，请明确舍入精度。')
    return numeric


def projection(goal,corpus):
    """Compile a one-to-one projection from explicitly named headers, not from a draft."""
    require(len(corpus.tables)==1 and len(corpus.tables[0])==1 and not corpus.docs,
            '请将待换算的单张表放入独立工作区。')
    headers,*rows=corpus.tables[0][0]['rows']
    require(rows and len(set(headers))==len(headers) and all(isinstance(k,str) and k.strip() for k in headers),
            '换算需要唯一的列名及数据行。')
    require(not any(old.UNTRUSTED.search(dumps(r)) for r in [headers,*rows]),'换算表中包含未核验的指令。')
    require(not re.search('排序|升序|降序|汇总|去重|筛选|剔除|排除|跳过|舍入|小数位|小数点|四舍五入|脱敏|只取|只列|只保留|仅保留|不含|不计|合计',goal),
            '请将原序逐行换算与其他操作分开。')
    marked=re.findall(r'「([^」\n]{1,50})」|“([^”\n]{1,50})”|"([^"\n]{1,50})"',goal)
    fields=[a or b or c for a,b,c in marked if not (a or b or c).lower().endswith('.xlsx')]
    require(fields and len(set(fields))==len(fields),'请用引号分别标出每一个输出列名和目标单位。')
    # Build a column map. Each measure is tied to its own unit column.
    bindings=[]
    for field in fields:
        if field in headers:
            bindings.append((headers.index(field),None,None))
            continue
        matches=[(i,headers.index(name+'单位'),unit)
                 for i,name in enumerate(headers) if name+'单位' in headers
                 for unit in SCALES if field in (name+unit,name+'('+unit+')',name+'（'+unit+'）')]
        require(len(matches)==1,'请明确每列的来源及单位列，例如“重量”和“重量单位”转为“重量克”。')
        bindings.append(matches[0])
    require(any(unit for _,_,unit in bindings),'缺少明确的换算目标列。')
    result=[fields]
    for row in rows:
        result.append([row[i] if u is None else convert(row[i],row[u],unit) for i,u,unit in bindings])
    return dumps(result)


def weighted(goal,rows):
    """Return an observation only if the weight, metric and population can be grounded."""
    header,*data=rows
    require(data and len(set(header))==len(header),'列名不唯一。')
    weights=[i for i,h in enumerate(header) if h and h in goal and re.search(re.escape(h)+r'.{0,3}(?:加权|为权重|作权重)',goal)]
    require(len(weights)==1,'权重列不明确。')
    w=weights[0]
    values=[i for i,h in enumerate(header) if i!=w and ('平均' in h or '均值' in h or h in goal)
            and all(re.fullmatch(NUMBER,str(r[i])) for r in data)]
    require(len(values)==1,'指标列不明确。')
    v=values[0]
    active=list(data)
    if calc.NEG.search(goal):
        labels={s for r in data for s in r if isinstance(s,str) and len(s)>=2 and s in goal
                and (re.search(re.escape(s)+r'[^，。；]{0,3}(?:别算|不算|不计|除外)',goal)
                     or re.search(r'(?:剔除|忽略|去掉|不含|排除|跳过)'+re.escape(s),goal))}
        require(len(labels)==1,'应排除的类别不明确。')
        label=next(iter(labels))
        idx,={i for r in data for i,cell in enumerate(r) if cell==label}
        active=[r for r in data if r[idx]!=label]
    require(active and not any(old.UNTRUSTED.search(dumps(r)) for r in rows),'可用样本不明确。')
    weights=[calc.number(r[w]) for r in active]
    total=sum(weights)
    require(all(n>=0 for n in weights) and total>0,'权重无效。')
    acc=sum(a*calc.number(r[v]) for a,r in zip(weights,active))
    return f'{header[v]} 按{header[w]}加权，共{len(active)}行，{calc.fmt(acc)}/{calc.fmt(total)}={calc.fmt(acc/total)}'



def exact(goal,corpus,ext):
    """Only unambiguous named operations bypass free composition."""
    if ext=='.xlsx' and len(corpus.tables)==1 and not corpus.docs and len(corpus.tables[0])==1:
        from tools55 import solve
        from ledger52 import REDACT
        from quality42 import NeedsInput
        rows=corpus.tables[0][0]['rows']
        if not REDACT.search(goal) and not any(old.UNTRUSTED.search(dumps(r)) for r in rows):
            try:
                projected=solve(goal,[rows],ext)
            except ValueError as exc:
                raise NeedsInput('表格计算无法确认。请检查空值、单位和筛选条件。') from exc
            if projected is not None:
                return 'projection55',dumps(projected[1])
    from tables50 import exact as tabular
    from bounds50 import exact as bounds
    computed=tabular(goal,corpus,ext) or bounds(goal,corpus,ext)
    if computed:return computed
    from proof43 import resolve
    verified=resolve(goal,corpus,ext)
    if verified:return verified
    text='\n'.join(corpus.docs.values())
    tables=corpus.tables
    if ext=='.xlsx' and (re.search('换算|单位转换|统一单位|转换[成为到]',goal) or
                         any(str(h).endswith('单位') for book in tables for sheet in book for h in sheet['rows'][0])
                         and any(len(u)>1 and u in goal for u in SCALES)):
        return 'projection',projection(goal,corpus)
    if ext and text:
        value=old.labels(goal,text)
        if value:return 'fields',value
    if tables and len(tables)==1 and len(tables[0])==1:
        if not ext and '中位数' in goal:
            return 'median',calc.table(goal,tables,ext,text)
        if ext in ('.txt','.md') and re.search(r'(?:末|后)\s*(?:[一二两三四五六七八九]|\d+)\s*位',goal):
            result=calc.table(goal,tables,ext,text)
            require(result,'无法确定脱敏字段。')
            return 'redaction',result
        if ext=='.xlsx' and re.search('(?:顺序|次序).*?(?:写|填|记为|补)\\s*0',goal) and '汇总' in goal:
            return 'groups',calc.table(goal,tables,ext,text)
    return None


def suggestions(goal,corpus,ext):
    """Expose applicable deterministic results as optional observations, not commands."""
    docs=corpus.docs
    text='\n'.join(docs.values())
    tables=corpus.tables
    outputs=[]
    def offer(label,call):
        try:value=call()
        except (ValueError,ArithmeticError,IndexError,KeyError,TypeError):return
        if value and len(value)<1100:outputs.append(label+' '+value)
    if tables and re.search('权重|加权',goal):
        if len(tables)==1 and len(tables[0])==1:
            offer('加权核算',lambda:weighted(goal,tables[0][0]['rows']))
    elif tables and re.search('合计|总额|小计|税率|平均|几条|总数|差值|相减|退回|去重|排列|升序|降序|排序|汇总|统计|多少|最多|最少',goal):
        offer('表格核算',lambda:calc.table(goal,tables,ext,text))
    if text:
        if re.search('字符|字数|几个字|空格|数一遍',goal):
            for s in re.findall('“([^”\\n]{1,240})”',text)[:3]:
                outputs.append(f'原文“{s}”共{len(s)}个字符，去掉半角空格后{len(s.replace(" ",""))}个字符。')
        if calc.RANGE.search(text) and re.search('时段|最早|时间|连续|可用|空闲',goal):
            offer('时段交集',lambda:calc.spans(goal,list(docs.values())))
        if re.search('交出|签收|排班|最早',goal):offer('可选时刻',lambda:calc.schedule(goal,text,tables))
        if re.search('提前|多久|最早|最晚|提醒',goal):offer('偏移时刻',lambda:calc.relative_time(text))
        if re.search('到期|保留|有效期',goal):offer('日期',lambda:calc.date_limit(text))
        if re.search('余料|整段|连续|断点',goal):offer('连续分段',lambda:calc.stock_lengths(goal,text))
        if re.search('订购|整包|采购|买',goal):offer('整包',lambda:calc.packs(goal,text))
        if re.search('规格|长宽|尺寸',goal):offer('尺寸',lambda:calc.fit(goal,text))
        offer('单位对照',lambda:old.unit_check(goal,docs))
        offer('时效',lambda:old.as_of(goal,text))
        offer('摘录',lambda:old.literal(goal,text))
    return outputs[:4]
