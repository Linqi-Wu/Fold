"""Conservative file roles, deterministic evidence and bounded clarification for Smart tasks."""
import re
import json
from hashlib import sha256
from agent import require
from planning import FILE_EXT, valid_goal, dumps
from quality42 import clock, minutes, NeedsInput
from journal import now, SECRET
import approvals

QUOTED = re.compile(r'[「“《"]([\w（）() \-]{1,64}?'+FILE_EXT+r')[」”》"]',re.I)
READ = re.compile(r'(?:读取|查阅|查看|根据|参照|来自|对照|参考|材料|来源|结合|读|从|按|依据|核对)\s*$')
BOOK = re.compile(r'(?:书中|书内|章节|手册|印刷|正文|书籍|书本|书的|图书|页码|索引|内页)的?目录|目录(?=页|中.{0,20}页码|.{0,10}页码)')
NEG = re.compile(r'(?:不要|不必|不用|无需|禁止|不许|不得|别|勿|不)[^，；。！？,;]{0,16}(?:整理进|填入|写至|抄进|存进|列入|记在|记入|写在|记进|放入|汇入|汇总到|制作为|拟成|建|保存|另存|写入|写到|写进|输出到|存到|放到|整理到|文件名)')


def denied_output(goal):
    return NEG.search(goal) or re.search('只看不写|只需回答|仅供查阅|无需落盘|不落盘|不生成文件|先问我|等我确认|经我确认',goal)


def file_roles(goal,parse):
    """When input and output names coexist, bind only the named inputs. Never infer a missing path."""
    sources=[]
    def mask(m):
        left=goal[:m.start()].rstrip()
        if READ.search(left) or (sources and re.search(r'[、和与及]\s*$',left)):
            sources.append(m[1])
            return '〔指定来源〕'
        return m[0]
    # Preserve the established extraction/skill route for verbatim row filters.
    if re.search('提取.*(?:原文行|包含.*的行)|逐行摘录',goal):
        return [],[],None
    rest=QUOTED.sub(mask,goal)
    targets=parse(rest)
    # A plain explicit read is already handled by the existing explicit plan path.
    if (sources and not targets or len(re.findall(FILE_EXT,rest,re.I))!=len(targets)
            or len(targets)>1 or any(t.casefold()==s.casefold() for t in targets for s in sources)):
        return [],[],None
    def unname(m):
        return '〔新文件〕' if m[1] in targets else m[0]
    intent=BOOK.sub('书目',QUOTED.sub(unname,rest))
    if not targets and re.search('页码|第[一二三四五六七八九十0-9]+页',goal) and re.search('告诉我|回答|只报|只读|只需说',goal):
        # Only allow past-tense page losses in questions with no file operation.
        intent=re.sub(r'(?<=页)删掉了|(?<=说)删掉了|(?<=页被)删掉了','已缺页',intent)
    if not targets and re.search('题|页码|章节|册|索引|书目',goal) and re.search('只报|只回|只查|告诉|只读|判断',goal):
        intent=re.sub(r'(?<=根据)目录(?=的)|(?<=[别勿])修改目录(?=[。！？]|$)','书目',intent)
    if '目录' in intent:return [],[],None
    return sources,targets,intent


def peak(segments):
    """Sweep same-day [start,end) bookings. Coalesce adjacent maxima, preserve disjoint ties."""
    delta={}
    for start,end,quantity in segments:
        a,b=minutes(start),minutes(end)
        require(a<b and type(quantity)==int and 0<quantity<=10**9,'时段或用量无效。')
        delta[a]=delta.get(a,0)+quantity
        delta[b]=delta.get(b,0)-quantity
    require(delta,'没有有效时段。')
    times=sorted(delta)
    active=high=0
    spans=[]
    for a,b in zip(times,times[1:]):
        active+=delta[a]
        if active>high:
            high=active
            spans=[]
        if active==high:
            if spans and spans[-1][1]==a:spans[-1][1]=b
            else:spans.append([a,b])
    require(active+delta[times[-1]]==0,'时段不闭合。')
    return high,[(clock(a),clock(b)) for a,b in spans]


def stock(opening,changes):
    require(type(opening)==int and opening>=0 and changes,'缺少期初数量或流水。')
    balances=[]
    value=opening
    for change in changes:
        require(type(change)==int and abs(change)<=10**9,'数量无效。')
        value+=change
        balances.append(value)
    return dict(balances=balances,first=next((i for i,x in enumerate(balances,1) if x<0),None),
                shortage=max(0,-min(balances)),end=value)


def shares(total,weights,*,stable=False):
    """Largest remainder with exact integer arithmetic. Fail closed at an unresolved tie."""
    require(type(total)==int and 0<=total<=10**9 and all(type(w)==int and 0<=w<=10**9 for w in weights)
            and sum(weights)>0,'分配条件不完整。')
    denom=sum(weights)
    pairs=[divmod(total*w,denom) for w in weights]
    result=[p[0] for p in pairs]
    left=total-sum(result)
    order=sorted(range(len(pairs)),key=lambda i:-pairs[i][1])
    if left and not stable and pairs[order[left-1]][1]==pairs[order[left]][1]:
        raise NeedsInput('剩余名额遇到并列余数，应按什么顺序分配？')
    for i in order[:left]:result[i]+=1
    require(sum(result)==total,'分配合计未闭合。')
    return result


def field(headers,names):
    cols=[i for i,h in enumerate(headers) if h in names.split()]
    require(len(cols)==1,'字段不唯一。')
    return cols[0]


def integer(s,signed=False):
    require(re.fullmatch(r'[+-]?\d{1,9}' if signed else r'\d{1,9}',str(s)),'需要整数。')
    return int(s)


def confirmed(headers,rows,policy):
    """Require positive status membership. Do not silently discard unknown classes."""
    if not any(h in ('状态','有效性') for h in headers):return rows,''
    s=field(headers,'状态 有效性')
    yes={'有效','确认','已确认','已生效','生效'}
    no={'取消','已取消','作废','无效'}
    for label in ('候补','预告','待确认','草案','待定','意向'):
        if re.search(label+r'[^，。；\n]{0,5}(?:不计|不算|不占|不留|不纳入|不参与|不含|排除)|(?:排除|不计|不含|不算|忽略)'+label,policy):
            no.add(label)
    require(all(r[s] in yes|no for r in rows),'状态口径不明。')
    require(not re.search('取消也算|含已取消|含取消|作废也算|含作废|包括无效',policy),'状态范围特殊。')
    excluded=sorted({r[s] for r in rows if r[s] in no})
    return [r for r in rows if r[s] in yes],('排除'+'、'.join(excluded)+'，' if excluded else '')


def ledger(headers,rows,policy):
    """Normalize a signed ledger or explicit in/out column. Sort unique same-day times."""
    origins=re.findall(r'(?:期初|起初|初始|开盘|开库|开工前|开班前|开始时)(?:库存量|库存|结余|存量|余量|可用)?(?:是|有|为|[：:]|\s)*(\d{1,9})(?![\d.])',policy)
    require(len(set(origins))==1,'期初数量不唯一。')
    rows,filtered=confirmed(headers,rows,policy)
    labels=[]
    if any(h in ('时刻','时间','发生时间','交易时间') for h in headers):
        t=field(headers,'时刻 时间 发生时间 交易时间')
        rows=sorted(rows,key=lambda r:minutes(str(r[t])))
        labels=[minutes(str(r[t])) for r in rows]
        require(len(labels)==len(set(labels)),'同时发生的次序尚未确定。')
    signed='变动 增减 出入库 变动量 净变动 增减量 数量变化'
    if any(h in signed.split() for h in headers):
        q=field(headers,signed)
        changes=[integer(r[q],True) for r in rows]
    else:
        q=field(headers,'数量 数目 件数 个数')
        k=field(headers,'记录 动作 方向 业务 类型 收发 事项')
        plus={'入库','收入','进货','到货','到件','收料','补货','归还','入','收'}
        minus={'出库','支出','发货','领用','借出','发料','领料','出','发'}
        require(all(r[k] in plus|minus for r in rows),'收发方向不明。')
        changes=[integer(r[q])*(1 if r[k] in plus else -1) for r in rows]
    values=stock(int(origins[0]),changes)
    first=values['first']
    first_desc='无'
    if first:
        first_desc=(clock(labels[first-1]) if labels else f'第{first}笔')+'，当时缺'+str(-values['balances'][first-1])
    return (filtered+('按时刻' if labels else '按原表行序')+'、不提前补货且负值延续，逐笔余额 '+dumps(values['balances'])+
            '。首次不足 '+first_desc+'。最大缺口 '+str(values['shortage'])+'。期末 '+str(values['end']))


def allocation(headers,rows,policy):
    totals=re.findall(r'(?:一共|合计|总共|共有|共|分配|公摊|分摊|总额|总数)(?:为|有|是|[：:]|\s)*(\d{1,9})(?![\d.])',policy)
    require(len(set(totals))==1 and not any(h in headers for h in ('状态','有效性')),'分配总数或口径不唯一。')
    selected=[h for h in headers if h and ('按'+str(h)) in policy]
    q=field(headers,'权重 人数 需求量 需求 数量 份额 用量 页数 面积 使用页数') if len(selected)!=1 else field(headers,selected[0])
    stable=bool(re.search('原表顺序|行序|原顺序|靠前优先|原表.{0,6}前.{0,4}优先',policy))
    if re.search('倒序|靠后优先|最后一行优先',policy):stable=False
    result=shares(int(totals[0]),[integer(r[q]) for r in rows],stable=stable)
    return f'按全表「{headers[q]}」分配 {totals[0]}，最大余数法按原行序结果 '+dumps(result)


def evidence(goal,corpus):
    """Derivations are observations. They do not select files, change permissions or invoke tools."""
    if len(corpus.tables)!=1 or len(corpus.tables[0])!=1:return []
    headers,*rows=corpus.tables[0][0]['rows']
    if not 1<=len(rows)<=80 or len(set(headers))!=len(headers):return []
    if any(dumps(row) not in corpus.citations.values() for row in rows):return []
    try:
        policy=goal+'\n'+'\n'.join(corpus.docs.values())
        if re.search('峰值|高峰|同时|并发|占用|高峰期|最多需要|够不够',goal):
            a=field(headers,'开始 起始 开始时间 借出 领出 领出时间 借出时间 起用 领用时间 起 始')
            b=field(headers,'结束 归还 截止 归还时间 结束时间 退还 到 止')
            q=field(headers,'数量 份数 台数 件数 用量 占用 需求量 人数')
            rows,filtered=confirmed(headers,rows,policy)
            high,periods=peak([(str(r[a]),str(r[b]),integer(r[q])) for r in rows])
            return [filtered+'按同日含开始不含结束、结束即释放，全部记录合计峰值为'+str(high)+'，峰值时段'+
                    '、'.join(a+'–'+b for a,b in periods)]
        if re.search('缺货|库存|期末|结余|断货|短缺|缺口|余量|透支|发料|先补|不够|入库|出库',goal):
            return [ledger(headers,rows,policy)]
        if re.search('最大余数|余数从大到小|余数降序|余数由大到小|(?:向下取整|先取整).{0,60}(?:尾数|余数|小数).{0,6}(?:大|高)',policy):
            return [allocation(headers,rows,policy)]
    except (ValueError,TypeError,ArithmeticError,IndexError):
        return []
    return []


def delivery(req,value,hints):
    """Check objective constraints from the user. Leave free-text judgments to the reviewer."""
    goal=req.goal
    if req.kind=='.xlsx':
        rows=json.loads(value)
        m=re.search(r'(?:表头|列名|列依次为)(?:依次|分别|用|为|是|叫|按|设为|[：:\s])*[「“"]?([\w（）()]{1,24}(?:[、|｜,，][\w（）()]{1,24}){1,15})(?=[」”"。；;\n]|$)',goal)
        if m and not re.search('然后|按|再|其中|只|不要|需要|排序|保留',m[1]):
            require(rows[0]==re.split('[、|｜,，]',m[1]),'请按指定顺序逐列核对表头。')
        n=re.search(r'(?:表头外|不含表头|除表头外|数据行数)[，,：:\s]*(?:只写|共|应有|为)?(\d{1,2})行',goal)
        if n:require(len(rows)-1==int(n[1]),'数据行数不符。')
        return
    if req.output:
        m=re.search(r'(?:正文|一共|总共|只写|仅写|恰好|严格为|分成|分为|共)\s*(\d{1,2})行',goal)
        if m:require(len(value.splitlines())==int(m[1]) and all(x.strip() for x in value.splitlines()),'请逐行核对正文行数。')
        for prefix in re.findall(r'(?:必须以|开头用|首行以|开头写)[「“"]([^」”"]{1,60})[」”"](?:开头|开始|起头|为首)?',goal):
            require(value.startswith(prefix),'正文开头不符。')
        if re.search('不加标题|不要标题|不要加标题|不要用标题',goal):
            require(not re.match(r'^#{1,6}\s',value),'正文带有多余标题。')
    if not re.search('分组|各组|仅计|只算|仅算|只统计|排除|除去|扣除|不计|忽略|限于|次日|跨日|次天',goal) and len(hints)==1 and re.search('只(?:答|给|回|写|需回答)(?:一个)?(?:峰值|最大同时占用量|最大缺口|期末库存)(?:数字|数值)?[。？！\\s]*$',goal):
        k='峰值为' if '峰值' in goal or '最大同时占用量' in goal else '最大缺口 ' if '最大缺口' in goal else '期末 '
        x=re.search(k+r'(-?\d+)',hints[0])
        if x:require(re.findall(r'-?\d+(?:\.\d+)?',value)==[x[1]],'结果与流水复算不符。')


def checklist(goal):
    parts=[s.strip() for s in re.split(r'[。！!？?；;\n]+',goal) if s.strip()]
    return '\n'.join(f'{i}. {s}' for i,s in enumerate(parts,1))[:1600]


MARK='\n【用户补充】'
BLOCK=re.compile(r'[/\\]|\.\.|://|文件夹|目录|打开|点击|视觉|读取|写入|生成|保存|新建|另存|创建|导出|改名|改为|修改|执行|操作电脑|换文件|撤销|不要做|停止|取消|不写|别写|拒绝|不(?:要|用|必|许|得|需)(?:再|继续|给我)?(?:写|存|做|建|创建|生成|进行|执行|输出|处理)|不要存|无需写|不再|放弃|ignore|cancel|stop|create|write|save|read\b|run\b|https?[:：]|[【】]|'+FILE_EXT,re.I)


def challenge(job):
    if job['status']!='paused' or not (job['error'] or '').startswith('待澄清。'):return ''
    if not any(s['op']=='reason' for s in job['steps']) or job['goal'].count(MARK)>=3 or len(job['goal'])>=1590:return ''
    return sha256(dumps([job['id'],approvals.ticket(job),job['error'],job['time']]).encode()).hexdigest()


def clarify(w,n,token,reply):
    """Reopen only a pre-write checkpoint. No new tools or model calls during amendment."""
    from scope41 import check_plan
    from workspace40 import ACTION
    with w.lock(n):
        job=w.job(n)
        require(w.center and token and challenge(job)==token,'澄清请求已变化或已处理，请刷新。')
        require(type(reply)==str and 0<len(reply.strip())<=360 and not any(ord(c)<32 for c in reply)
                and not (BLOCK.search(reply) or SECRET.search(reply) or ACTION.search(reply) or denied_output(reply)),
                '请只补充缺失的事实或判断条件。需要更换操作或文件时请取消后新建任务。')
        amended=job['goal']+MARK+reply.strip()
        from routing52 import validate_job
        validate_job(dict(job,goal=amended))
        marks=w.milestones(n)
        w.check(job,marks)
        inputs=[s for s in job['steps'] if s['op'] in ('web','read')]
        require(set(marks)==set(range(1,len(inputs)+1)) and
                all(marks[i]['state']=='done' and marks[i]['hash']==job['sources'][s['path']]
                    for i,s in enumerate(inputs,1)),'只能在材料读取完毕、尚未产生写入时补充。')
        check_plan(dict(job,goal=amended))
        stage=job['steps'][len(inputs)]
        if 'project56' in stage:
            from reason41 import pending_record,validate_choice
            from record60 import parse
            evidence=w.evidence(job,marks)
            if parse(reply.strip()):
                conflict=pending_record(job,evidence,w=w,marks=marks)
                require(conflict and parse(reply.strip())==conflict['row'],
                        '未找到匹配的记录确认请求。 / This confirmation does not match the outstanding question.')
            validate_choice(stage,job['goal'],evidence,reply.strip())
        with w.db:
            row=w.db.execute("update workflows set goal=?,status='planned',last_error=NULL,modified=?,pause=0 "
                             "where id=? and status='paused' and goal=? and last_error=?",
                             (amended,now(),n,job['goal'],job['error']))
            require(row.rowcount==1,'任务已变化。')
            if approvals.scope(job)['outputs']:
                r=w.db.execute("update center_reviews set ticket=?,decision='pending',created=?,decided=NULL "
                               "where job=? and ticket=? and decision='approved'",
                               (approvals.ticket(w.job(n)),now(),n,approvals.ticket(job)))
                require(r.rowcount==1,'缺少原审批记录。')
            w.log(n,0,'workspace amended '+str(amended.count(MARK)))
