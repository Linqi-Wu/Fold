"""Small, typed local operators for complete, unambiguous tables only."""
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_CEILING
from pathlib import PurePath
from planning import dumps
from quality42 import NeedsInput

def need(ok,what='字段或规则'):
    if not ok:raise NeedsInput('请核对'+what+'。材料存在缺失或冲突，无法安全复算。')

def number(value):
    need(bool(re.fullmatch(r'\d{1,9}(?:\.\d{1,6})?',str(value))),'非负数值')
    return Decimal(str(value))

def count(value):
    n=number(value)
    need(n==int(n),'整数数量')
    return int(n)

def cell(n):
    return int(n) if n==int(n) else float(n)

def unique(rows,index=0):
    keys=[row[index] for row in rows]
    need(all(keys) and len(set(keys))==len(keys),'唯一编号')

def grid(header,rows):
    need(1<=len(rows)<=99 and len(set(header))==len(header) and all(header),'输出表头或明细条数')
    return dumps([header]+rows)

def unpivot(header,rows,out):
    need(len(header)>1 and header[0]==out[0] and len(set(header))==len(header) and all(header),'原始矩阵表头')
    items=[]
    for key,*values in rows:
        need(key,'行标识')
        for field,value in zip(header[1:],values,strict=True):
            n=number(value)
            if n:items.append([key,field,cell(n)])
    return grid(out,items)

def capacity(header,rows,out):
    units=[c[:-2] for c in header[1:] if c.endswith('额定')]
    labels=[u+k for u in units for k in ('额定','已占','空格锁定')]
    need(units and len(header)==1+len(labels) and set(header[1:])==set(labels) and header[0]==out[0],'每层额定、已占与空格锁定列')
    data=[]
    for row in rows:
        record=dict(zip(header,row,strict=True))
        total=used=locked=0
        for u in units:
            a,b,c=(count(record[u+k]) for k in ('额定','已占','空格锁定'))
            need(b+c<=a,'占用及锁定格数')
            total+=a
            used+=b
            locked+=c
        data.append([row[0],total,locked,total-used-locked])
    return grid(out,data)

def qualified(roster,entries,required):
    need(all(required) and len(required)==len(set(required)),'必修项目')
    passed=defaultdict(set)
    groups=defaultdict(set)
    for group,key in roster:
        need(group and key,'分组与编号')
        groups[group].add(key)
    for key,subject,mode,result in entries:
        need(key and subject and mode and result,'考核记录')
        if mode=='正式' and result=='合格':passed[key].add(subject)
    return [[group,sum(set(required)<=passed[k] for k in keys)] for group,keys in groups.items()]

def freight(rows,divisor,first,extra):
    need(divisor>0,'体积折算系数')
    data=[]
    for key,weight,x,y,z in rows:
        a,b,c,d=map(number,(weight,x,y,z))
        need(min(a,b,c,d)>0 and max(a,b,c,d)<100000,'重量和尺寸')
        billed=int(max(a,b*c*d/divisor).to_integral_value(rounding=ROUND_CEILING))
        need(billed<=10**9,'计费重量')
        data.append([key,billed,first+extra*(billed-1)])
    return data

def first_response(requests,events,limit,missing):
    def stamp(day,clock):
        try:return datetime.strptime('2000年'+day+' '+clock,'%Y年%m月%d日 %H:%M')
        except (TypeError,ValueError):raise NeedsInput('请提供有效的月日和时分。') from None
    unique(requests)
    responses=defaultdict(list)
    for key,date,time,kind in events:
        need(key and kind in ('自动','人工'),'回应类型')
        if kind=='人工':responses[key].append(stamp(date,time))
    result=[]
    for key,date,time in requests:
        start=stamp(date,time)
        times=responses[key]
        need(all(abs((dt-start).days)<180 and not (start.month<=2 and dt.month>=3) for dt in times),'跨年或闰年日期')
        mins=min((int((dt-start).total_seconds()//60) for dt in times if dt>start),default=None)
        result.append([key,missing if mins is None else mins,'达标' if mins is not None and mins<=limit else '未达标'])
    return result

def sample(records,start,stride,last):
    unique(records)
    need(start>0 and stride>0 and all(s in ('有效','作废') for _,s in records),'抽样位置、间距和状态')
    valid=[key for key,state in records if state=='有效']
    need(len(valid)>=start,'有效样本数')
    selected=valid[start-1::stride]
    if last and selected[-1]!=valid[-1]:selected.append(valid[-1])
    return selected

def prefix_map(records,dictionary,unknown):
    need(dictionary and all(dictionary),'前缀规则')
    order=sorted(dictionary,key=len,reverse=True)
    return [[key,next((dictionary[p] for p in order if value.startswith(p)),unknown)] for key,value in records]

def join_actions(records,actions):
    # Preserve order within a key, emit each action once.
    groups=defaultdict(dict)
    for key,what,status in records:
        need(key and what and status,'异常记录')
        if status=='待处理':
            need(what in actions,'待办对应的处理办法')
            groups[key][what]=actions[what]
    need(groups,'待处理事项')
    return '\n'.join(k+'｜'+'、'.join(a+'（'+cause+'）' for cause,a in groups[k].items()) for k in sorted(groups))

def exact(g,corpus,ext):
    """Schema + task + rule card dispatch. Unrecognized requests stay on the reviewed path."""
    from evidence40 import UNTRUSTED
    tables=[s['rows'] for b in corpus.tables for s in b]
    if not tables or len(tables)>2 or any(UNTRUSTED.search(dumps(r)) for t in tables for r in t):return
    if any(len(t)<2 for t in tables) or len(corpus.docs)>1:return
    if re.search('倒序|降序|小计行|合计行|排除编号|只取前|脱敏|隐去|打码|改用|改为|逆序|分工作表|不含首|只保留|跳过|去掉第|额外|另外加|附加列|四舍五入|小数位|保留.{1,3}位',g):return
    card=''.join(corpus.docs.values()).strip()
    headers=re.findall(r'[「“"]([^」”"\n]{1,28})[」”"]',re.sub(r'[「“"][^」”"]+\.(?:xlsx|txt|md)[」”"]','',g,flags=re.I))
    h,*rows=tables[0]
    if len(tables)==2:
        (h,*rows),(detail,*events)=sorted(tables,key=lambda t:len(t[0]))
        if ext=='.xlsx':
            if (len(h)==2 and len(detail)==4 and h[1]==detail[0] and detail[-2:]==['性质','结论']
                    and len(headers)==2 and headers[0]==h[0] and '达标' in headers[1] and '不同' in g
                    and '都合格' in g and '一次' in g and '正式' in card and '任何一次' in card):
                subjects=re.findall(r'(?:规定|必修)[^：:\n。]{1,10}[：:]([^\n；。]+)',card)
                need(len(subjects)==1 and '不认可' in card and '以最后' not in card,'必修范围与补做规则')
                return 'distinct-qualified',grid(headers,qualified(rows,events,subjects[0].split('、')))
            if (not card and h[1:]==['发出日期','发出时刻'] and detail==[h[0],'日期','时刻','类别']
                    and headers[:3]==[h[0],'首响分钟','是否达标'] and '人工' in g and '之后' in g and '自动' in g):
                rule=re.findall(r'(\d{1,5})分钟以内（含(\d{1,5})）达标',g)
                need(len(rule)==1 and rule[0][0]==rule[0][1] and len(headers)==5 and headers[4]=='未达标','首响时限和缺失值')
                return 'elapsed-first',grid(headers[:3],first_response(rows,events,int(rule[0][0]),headers[3]))
        if (not ext and not card and len(h)==len(detail)==3 and h[:2]==detail[:2] and '唯一' in g
                and '实收' in g and '实交' in g and '核销' in g and {h[2],detail[2]}=={'实收千克','实交千克'}):
            left,right=(rows,events) if h[2].startswith('实收') else (events,rows)
            unique(left);unique(right)
            a={k:number(n) for k,_,n in left}
            b={k:number(n) for k,_,n in right}
            lines=[k+' 实收'+str(a[k])+'千克，实交'+str(b[k])+'千克'+('，相符' if a[k]==b[k] else '，重量不符') for k in a if k in b]
            unmatched=[k+' 仅实收'+str(a[k])+'千克' for k in a if k not in b]+[k+' 仅实交'+str(b[k])+'千克' for k in b if k not in a]
            if unmatched:lines+=['、'.join(unmatched)+'。不能按品名或重量直接核销，需补原始'+h[0]+'、扫码记录或经确认的编号关联凭据。']
            return 'key-reconciliation','\n'.join(lines)
        return
    if ext=='.xlsx':
        if (not card and len(headers)==3 and headers[-1]=='数量' and '长表' in g
                and re.search('不为0|非零|不为零',g) and re.search('从左到右|原列顺序',g)):
            return 'unpivot',unpivot(h,rows,headers)
        if not card and headers[1:]==['额定格数','锁定格数','可安排格数'] and '锁定' in g and '空格' in g:
            return 'capacity',capacity(h,rows,headers)
        if (h[1:]==['实重千克','长厘米','宽厘米','高厘米'] and h[0]+'、计费千克、运费元' in g
                and '独立计费' in g and '取较大' in card and '向上取整' in card):
            rule=re.fullmatch(r'体积重(?:量)?为长×宽×高÷(\d{1,7})千克。实重与体积重取较大值，向上取整千克。每.{1,3}首千克(\d{1,6})元，之后每千克(\d{1,6})元，不收其他费。',card)
            if rule:return 'freight',grid([h[0],'计费千克','运费元'],freight(rows,*map(int,rule.groups())))
    if ext in ('.txt','.md'):
        if h[1:]==['状态'] and '有效' in g and '抽' in g and '顿号' in g and '合计' in g and '最后' in card:
            rule=re.search(r'从有效序列的第(\d+)(.)开始，每隔(\d+)个序号取一.（即第(\d+)、(\d+)、(\d+)',card)
            if rule and '补取最后' in card:
                start,unit,stride,*examples=rule.groups()
                need(list(map(int,examples))==[int(start)+i*int(stride) for i in range(3)],'示例和抽样间距')
                items=sample(rows,int(start),int(stride),True)
                return 'ordered-sample','、'.join(items)+'\n合计'+str(len(items))+unit
        if len(h)==3 and '异常' in h[1] and '状态' in h[2] and h[0]+'｜下一步' in g and '同一行' in g and '仍需处理' in g:
            rules=re.findall(r'([^：。；\n]+)：([^：。；\n]+)',card)
            need(len(dict(rules))==len(rules) and all(r[2] in ('已恢复','待处理','合格','已处理') for r in rows),'唯一处理规则与复检状态')
            return 'group-actions',join_actions(rows,dict(rules))
        if (len(h)==3 and h[0]=='现用文件名' and '｜' in g and '仅按原登记' in g and '保留原样' in g
                and '正式编号' in g and h[1]+'_两位'+h[2]+'.原扩展名' in card and '不改名' in card):
            pairs=[]
            for filename,code,n in rows:
                if code in ('','待定','未定','无'):continue
                suffix=PurePath(filename).suffix
                need(re.fullmatch('[A-Za-z]+[0-9]+',code) and suffix and count(n)<100,'正式编号与扩展名')
                pairs.append([filename,code+'_'+str(count(n)).zfill(2)+suffix])
            unique(pairs);unique(pairs,1)
            need(pairs,'有效命名记录')
            return 'name-preview','\n'.join('｜'.join(p) for p in pairs)
    if not ext and len(h)==2 and '开头' in g and '最长' in g and '最长' in card and '类别' in g and h[0] in g:
        pairs=re.findall(r'([A-Za-z0-9]+)为([^，。；、\n]+)',card)
        fallback=re.search(r'没有匹配报([^，。；\n]+)',card)
        if pairs and fallback:
            need(len(dict(pairs))==len(pairs),'无冲突的前缀')
            return 'longest-prefix','\n'.join('｜'.join(v) for v in prefix_map(rows,dict(pairs),fallback[1]))
