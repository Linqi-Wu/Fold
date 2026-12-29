"""Deterministic scope binding. Language models have no authority to add actions."""
from pathlib import Path
import re
import qwen
from agent import require
from planning import FILE_EXT, FORBIDDEN, valid_goal

# A negated action is only interpreted in the Smart read-only branch. Never
# sanitize an imperative and pass it on to the automation or writing paths.
DENIED = re.compile(
    r'(?:请)?(?:千万|暂时|先)?(?:不需要|不要|不许|不得|无需|不用|禁止|切勿|不能|别|勿)'
    r'\s*(?:再|去|替我|帮我|实际|直接|对外)?'
    r'(?:上传|发送|提交|外发|覆盖|删除|转发|改动|修改|更改|发给|发布)'
    r'(?:[、或和及](?:上传|发送|提交|外发|覆盖|删除|转发|改动|修改|更改|发布))*')
QUESTION = re.compile('核对|核实|查一下|查查|查明|请查|读一下|只读|只需|只想|只用|只看|看下|查看|查阅|只要|告诉|指出|哪|是否|能否|许可|能不能|判断|检查|想知道|请问|回答')
INTENT = re.compile('新建|另存|建文件|生成|做成|写入|写成|存为|创建|导出|建立|保存到|保存为|放进|写到')
DEST = re.compile(
    r'(?:整理进|填入|写至|抄进|存进|列入|记在|记入|写在|记进|放入|汇入|汇总到|制作为|拟成|单列成|存一份|做一份|做一张|新建一份|另起|整理出|保存一份|整理到|留一份|存入|另存成|另存为|保存为|放在|写进|另存到|存为|输出到|写入|制作一份|新文件(?:名)?(?:叫|为|是)?|文件名(?:就)?(?:叫|为|是|用)?|起名为|命名为|取名为|叫做|单独存成|生成一个|建个|给我一个|建一份|拟一份)'
    r'\s*[「“《"]?([\w（）() \-]{1,64}?'+FILE_EXT+r')(?=[」”》"\s，。？！、,;；:：]|$)',re.I)


def read_guard(goal):
    """Return a read-only request or None. A mixed or ambiguous command stays blocked."""
    if qwen.profile.get('mode')=='api':return
    from general49 import safe_negative
    text=safe_negative(DENIED.sub('（仅查阅）',goal))
    if re.search('选哪|哪份|是否|比较',text) and re.search('材料|讲稿|主题|内容|讲解',text):
        text=re.sub('覆盖(?=展品|主题|要点|话题|知识点|课程|内容)','涵盖',text)
    # Physical coverage and explicitly negated ordering can only become read-only questions.
    if re.search('尺寸|宽度|厚度|毫米|厘米',text) and re.search('只选|仅选|只比较|仅比较|哪种|哪张',text):
        text=re.sub('覆盖(?=全幅|整个表面|整面|整个平面)','遮住',text)
    if re.search('只比价|只比价格|仅比价格|仅比价|只比较价格',text):
        text=re.sub(r'(?:不用|不要|不必|无需|不|别|勿)下单(?=[。？！、，,；;\s]|$)','仅核价',text)
    if text==goal:return
    text=re.sub(r'^清理(?:空间|库存|材料|档案|记录)?(?:之)?前(?=先|请|[，,])','处理前',text)
    text=re.sub(r'（仅查阅）(?:或|和|、)(?:新建单|建单|另建单|另存一份)(?=[，。！？、\s]|$)','（仅查阅）',text)
    if (not (QUESTION.search(text) or re.search('只选|仅选|只比价|仅比价|只比较价格|仅比价格',text))
            or FORBIDDEN.search(text) or INTENT.search(text)
            or re.search(FILE_EXT+r'|[/\\]|改动|修改|清理|转发|发给|发出|发布|移动|执行|安装|登录|购买|打开|运行|上传|提交|系统|文件夹|目录|建单',text,re.I)):
        return
    clean='只读核对工作区资料。'+text
    valid_goal(clean)
    return clean


def destinations(goal,legacy):
    if len(re.findall(FILE_EXT,goal,re.I))!=1:
        return legacy.findall(goal)
    if re.search('保存|另存|写入',goal):
        note=re.search(r'(?:留|写|拟|做)(?:一条|一则|一份)(?:能|可以)?(?:直接)?(?:贴|用|张贴|使用)?的?[「“《"]([\w（）() \-]{1,64}?'+FILE_EXT+r')[」”》"]',goal,re.I)
        if note:return [note[1]]
    # Prefer the full marker when the older short form matched part of it.
    match=DEST.search(goal)
    pri=legacy.search(goal)
    if match and (not pri or match.start()<=pri.start()):
        return [match[1].strip()]
    return [pri[1].strip()] if pri else []


def compile_steps(steps):
    """Add a resumable, side-effect-free milestone before the single output."""
    sources=[s for s in steps if s['op'] in ('web','read')]
    writes=[s for s in steps if s['op']=='create']
    require(len(sources)>0 and len(writes)<=1 and steps[-1]['op']=='answer','工作区计划不完整。')
    destination=writes[0]['path'] if writes else ''
    stage=dict(op='reason',path='',purpose='梳理要求、计算和复核结果',workspace=True,
               sources=[s['path'] for s in sources],output=destination,visual=bool(writes and writes[0].get('visual')))
    return sources+[stage]+[dict(s,verified41=True) for s in writes+[steps[-1]]]


def binding(job):
    """Bind approved sources, output type, visual request and task to the same workflow."""
    from hashlib import sha256
    from planning import dumps
    return sha256(dumps([job['goal'],job['sources'],job['steps']]).encode()).hexdigest()


def check_plan(job):
    plan=job['steps']
    from project56 import agreement,conditional_copy,RECORD_SCHEMA
    for step in plan:
        if 'recordSchema' in step:
            require(step['op']=='reason' and step['recordSchema']==RECORD_SCHEMA
                    and step.get('project56',{}).get('agreement') is True,
                    '核对规则已变化，请重新核准。')
    if conditional_copy(job.get('goal','')) and any(s['op']=='create' for s in plan):
        require(agreement(job['goal']) and len(plan)>=5 and plan[-3].get('project56',{}).get('agreement') is True,
                '一致性核对条件缺失，请重新核准。')
    stages=[s for s in plan if s['op']=='reason']
    if not stages:
        require(not any(s.get('verified41') for s in plan),'缺少结果复核步骤。')
        return
    stage=stages[0]
    dest=stage['output']
    names=stage['sources']
    if 'nameReceipt78' in stage:
        require(isinstance(stage['nameReceipt78'],str) and re.fullmatch('[0-9a-f]{64}',stage['nameReceipt78'])
                and dest and stage.get('project56',{}).get('report66') is True
                and not {'fromJob67','receipt67','reuse59'}.intersection(stage),
                '补名依据不完整。 / Incomplete naming evidence.')
    if 'fromJob67' in stage or 'receipt67' in stage:
        require(type(stage.get('fromJob67')) is int and stage['fromJob67']>0
                and isinstance(stage.get('receipt67'),str) and re.fullmatch('[0-9a-f]{64}',stage['receipt67'])
                and dest and stage.get('project56',{}).get('report66') is True and 'reuse59' not in stage,
                '上轮核对依据不完整。 / Previous comparison evidence is incomplete.')
    if 'reuse59' in stage:
        require(type(stage['reuse59']) is int and stage['reuse59']>0 and not dest
                and 'project56' in stage,'沿用来源仅限本地只读核对。')
    if 'project56' in stage:
        from semantic43 import MARK
        from project56 import compile_request
        require('intent55' in stage and stage['project56'] and
                compile_request(job['goal'].split(MARK,1)[0],names,dest,followup='reuse59' in stage)==stage['project56']
                and (not stage['project56'].get('lookup58')
                     or bool(dest)==(stage['project56'].get('report66') is True))
                and not stage['visual'] and all(s['op']=='read' for s in plan[:len(names)]),
                '原文提取条件或来源顺序已变化，请重新核准。')
    if 'intent55' in stage:
        from semantic43 import MARK
        from intent55 import analyze
        require(analyze(job['goal'].split(MARK,1)[0],names,dest)==stage['intent55'],
                '初始交付条件已变化，请重新核准。')
    ops=[s['op'] for s in plan]
    require(len(stages)==1 and 0<len(names)<=6 and len(set(names))==len(names)
            and set(names)==set(job['sources']) and plan[len(names)]==stage
            and all(s['op'] in ('read','web') for s in plan[:len(names)])
            and names==[s['path'] for s in plan[:len(names)]]
            and ops[len(names):]==(['reason','create','answer'] if dest else ['reason','answer'])
            and all(s.get('verified41') and s.get('workspace') for s in plan[len(names)+1:]),
            '步骤或来源与已核对的范围不符。')
    if dest:
        require(dest in job['goal'] and Path(dest).name==dest and plan[-2]['path']==dest and
                bool(plan[-2].get('visual'))==stage['visual'] and not job['goal'].startswith('只读核对工作区资料。'),
                '输出路径或视觉要求发生变化。')
