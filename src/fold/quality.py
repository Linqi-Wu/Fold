"""Local SFT trace checks. The score measures evidence, not semantic correctness."""
import json,re,unicodedata
from pathlib import PureWindowsPath
from hashlib import sha256
from journal import SECRET
from agent import TOOLS
from skills_local import SPEC

ALLOWED={'doc_read','doc_create','note_new','note_read','inspect_file','explorer','mkdir'}
EXPECTED={x['function']['name']:x['function'] for x in TOOLS+list(SPEC.values())}
CHECKS=('消息结构','工具与参数','调用和返回配对','写入证据','隐私与权限')
def red(text):
    return (SECRET.search(text) or re.search(r'(?i)(?:data:image|[a-z]:[\\/]|\\\\[^\\]+\\|[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})',text))
def normalized(value):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',value)).strip().casefold()
def relative(s):
    p=PureWindowsPath(s)
    return bool(s and len(s)<=180 and not p.drive and not p.root and '..' not in p.parts and ':' not in s and not p.is_reserved())
def inspect_sample(sample):
    problems={}
    warnings=[]
    actions=[]
    user=''
    seen=set()
    verified=0
    def issue(index,why):problems.setdefault(CHECKS[index],why)
    try:
        tools=sample['tools'];msgs=sample['messages']
        if not isinstance(tools,list) or not isinstance(msgs,list):raise ValueError()
        schema={t['function']['name']:t['function'] for t in tools if t.get('type')=='function'}
        if (set(sample)!={'messages','tools'} or len(schema)!=len(tools) or
            any(set(t)!={'type','function'} for t in tools) or
            any(name not in EXPECTED or t!=EXPECTED[name] for name,t in schema.items())):
            issue(1,'工具声明不匹配')
        for message in msgs:
            fields={'role','content'}
            if message['role']=='assistant':fields.add('tool_calls')
            if message['role']=='tool':fields.add('tool_call_id')
            if set(message)-fields:issue(0,'含额外消息字段')
        if msgs and msgs[0]['role']=='system':
            if not isinstance(msgs[0]['content'],str) or red(msgs[0]['content']):issue(4,'系统消息含敏感模式')
            msgs=msgs[1:]
        if len(msgs)<4 or len(msgs)%2 or msgs[0]['role']!='user' or msgs[-1]['role']!='assistant' or msgs[-1].get('tool_calls'):
            issue(0,'缺少完整的指令、调用、回传或最终答复')
        user=msgs[0]['content'];final=msgs[-1]['content']
        if not user.strip() or not final.strip():issue(0,'指令或最终答复为空')
        if red(user) or red(final):issue(4,'指令或答复出现敏感模式')
        if len(json.dumps(msgs,ensure_ascii=False))>25000:issue(0,'示教内容过长')
        for k in range(1,len(msgs)-1,2):
            a,b=msgs[k:k+2]
            calls=a.get('tool_calls',[])
            if a['role']!='assistant' or len(calls)!=1 or b['role']!='tool':
                issue(2,'每一步必须为一次调用紧跟一条工具返回')
                continue
            call=calls[0];identifier=call.get('id')
            if not isinstance(identifier,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,128}',identifier) or identifier in seen or b.get('tool_call_id')!=identifier:
                issue(2,'调用标识缺失、重复或错配')
            seen.add(identifier)
            fn=call['function'];name=fn['name'];args=fn['arguments']
            if set(call)!={'type','id','function'} or set(fn)!={'name','arguments'}:issue(1,'调用中含额外字段')
            if call.get('type')!='function' or name not in ALLOWED:issue(4,'调用了不支持进入训练集的工具')
            if name not in EXPECTED or name not in schema or type(args)!=dict or set(args)!=set(EXPECTED[name]['parameters']['required']) or not all(type(v)==str for v in args.values()):
                issue(1,'工具参数类型或字段不正确')
                continue
            if not relative(args.get('path','')):issue(4,'参数包含工作区外路径')
            data=json.loads(b['content'])
            clean={key:v for key,v in data.items() if key!='digest' or name!='doc_create'}
            if red(json.dumps([args,clean,a.get('content')],ensure_ascii=False)):issue(4,'参数或返回含敏感模式')
            actions.append([name,args])
            if 'error' in data or data.get('clipped') or data.get('more_sheets') or data.get('normalization'):
                issue(3,'存在错误、截断或程序修正')
            if name in ('note_new','doc_create','mkdir'):
                ok=data.get('created')==args['path'].replace('\\','/')
                if name!='mkdir':ok=ok and data.get('verified') is True
                if name=='doc_create':
                    ok=ok and type(data.get('bytes')) is int and data['bytes']>0 and re.fullmatch('[a-f0-9]{64}',data.get('digest',''))
                if name=='note_new':ok=ok and data.get('text')==args.get('content')
                if ok:verified+=1
                else:issue(3,'目标路径或回读证据不一致')
                if args['path'] not in user:warnings.append('目标名称未在指令中逐字出现，请核对意图')
            elif name in ('note_read','inspect_file') and 'text' not in data:
                issue(3,'缺少读取内容')
            elif name=='doc_read' and (not ('text' in data or 'sheets' in data) or any(s.get('clipped') for s in data.get('sheets',[]))):
                issue(3,'文档读取不完整')
            elif name=='explorer' and 'entries' not in data:issue(3,'缺少目录证据')
        if len(actions)>20:issue(1,'工具调用超过 20 次')
    except (ValueError,KeyError,IndexError,TypeError,AttributeError):
        issue(0,'无法解析消息或工具记录')
        issue(2,'无法验证调用关系')
    if not actions:issue(1,'没有可验证的工具调用')
    if not verified:issue(3,'无可验证的新文件或目录')
    canonical=json.dumps([normalized(user) if isinstance(user,str) else '',actions],sort_keys=True,ensure_ascii=False)
    return {'score':100-20*len(problems),'eligible':not problems,'issues':problems,'warnings':sorted(set(warnings)),
            'calls':len(actions),'tools':[x[0] for x in actions],'verified':verified,
            'signature':sha256(canonical.encode()).hexdigest()}

def audit(db):
    results=[]
    owners={}
    # Already approved rows take precedence over later, unreviewed copies.
    for i,body,approved in db.execute('select id,body,approved from examples order by approved desc,id'):
        try:obj=json.loads(body)
        except ValueError:obj={}
        r=inspect_sample(obj)
        sig=r.pop('signature')
        if r['eligible']:
            if sig in owners:
                r['eligible']=False
                r['duplicate_of']=owners[sig]
                r['issues']['去重']='相同指令与调用参数已存在'
            else:owners[sig]=i
        r.update(id=i,approved=bool(approved))
        results.append(r)
    return sorted(results,key=lambda x:x['id'])
def show(db,idx=None):
    from collections import Counter
    report=audit(db)
    if idx is not None:
        r=next((row for row in report if row['id']==idx),None)
        if not r:raise ValueError('样本不存在')
        return {'编号':idx,'结构分':r['score'],'可进入人工审核':r['eligible'],'已人工通过':r['approved'],
                '问题':r['issues'],'复核提示':r['warnings'],'调用次数':r['calls'],'回读证据数':r['verified'],'工具':r['tools']}
    return {'样本数':len(report),'满足自动检查':sum(r['eligible'] for r in report),
            '待人工审核':sum(r['eligible'] and not r['approved'] for r in report),
            '可导出':sum(r['eligible'] and r['approved'] for r in report),
            '重复数':sum('duplicate_of' in r for r in report),
            '问题编号':[r['id'] for r in report if not r['eligible']],
            '调用分布':dict(Counter(t for r in report for t in r['tools'])),
            '说明':'5 项各 20 分，只有全部通过且不重复的样本可审核。还须人工核对内容和隐私。'}
