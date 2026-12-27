"""Separate content constraints from creation authority. Never grant permission here."""
import re
import scope53
from pathlib import Path
from agent import require, safe
from planning import FILE_EXT, digest

# Match only bounded content directives AFTER an already named output.
END=r'(?=[，,。！？；;、\s]|$)'
ROW=re.compile(r'(?:别|不要|不必|无需|不)(?:生成|写入|输出|写出|写)(?:这条|该行|这些|每条)?'
               r'(?:记录|行|空行|内部编号|编号|备注|字段|单价|金额|零值|手机号|姓名|地址|电话)'+END)
AS=re.compile(r'(?:不要|别|勿)把[^，。；！？,;\n]{1,22}写成(?=[^，。；！？,;\n])')
WHEN=re.compile(r'(?:如果|若|假如)(?:只有)?(?=[^，。；！？,;\n]{1,32}(?:怎么办|如何处理|则标|就标|就填|则填|就写上|未处理异常|待处理项|标一|标记为|标明))')
STOP=re.compile(r'只读|只需回答|仅供查阅|不落盘|不写盘|不建文件|先问我|确认后|待确认后|确认再|等我|等到|未授权|暂缓|暂不(?:写|存|建|做)|不要保存|不要写文件|不要落盘|先别写|别写文件|别保存|别做文件|不用保存|禁止写|不得写|不要做(?:个|份|一|文)|不许写|不要建|先不做|尚未批准|有条件才|才(?:能|可|允许)?(?:做|建|写|存|生成|输出|创建|新建)')
def policy_text(goal,name):
    if not name or goal.count(name)!=1:return goal
    from routing52 import NEGATED,UNSAFE
    if not UNSAFE.search(goal):
        view=NEGATED.sub('〔禁止动作〕',goal)
        if view.count(name)!=1:return goal
        goal=view
    goal=scope53.permission_view(goal)
    end=goal.index(name)+len(name)
    tail=goal[end:]
    if STOP.search(goal):return goal
    if not re.search(r'(?:记录|行|字段|列|编号|备注|金额|单价|姓名|地址|电话|手机号|零值)\s*(?:文件|文档|清单)',tail):
        tail=ROW.sub('筛选字段',tail)
    tail=AS.sub('内容不得误述为',tail)
    # A conditional mentioning a file action or permission remains blocking.
    if not re.search(r'审[批核]|确认后|批准|同意|签齐|另存|保存|写入|生成|新建|创建|导出|输出|写文件|建文件|落盘|才写|才做|才建|再写|再做|再建|否则|除非',tail):
        tail=WHEN.sub('按内容规则',tail)
    from routing52 import content_conditions
    return goal[:end]+content_conditions(tail)

def withheld(goal,name):
    from workspace40 import NEGATIVE,GATE
    from semantic43 import denied_output
    text=policy_text(goal,name)
    return bool(scope53.tentative(goal,name) or STOP.search(goal) or GATE.search(text) or NEGATIVE.search(text) or denied_output(text)
                or re.search('不(?:要|许|必)?(?:另存|导出|存(?!在)|输出|创建|建(?!议)|做|生成)|(?<!分)别(?:建|存|生成|导出|做|写(?!没|未|错|旧|不|上))',text))

def draft_only(goal):
    """Only a future background action plus an explicit prohibition can describe a naming draft."""
    if not (re.search(r'新建[「“"][^」”"\n]{1,64}\.(?:txt|md)[」”"]',goal,re.I)
            and re.search('对照|核对稿|计划清单',goal)
            and re.search(r'(?:不要|不用|禁止|别)(?:真的|实际)?(?:重命名|改名)'+END,goal)
            and len(re.findall(FILE_EXT,goal,re.I))==1):
        return goal
    text=re.sub(r'(?:不要|不用|禁止|别)(?:真的|实际)?(?:重命名|改名)'+END,'只拟稿，保留原名',goal)
    return re.sub(r'((?:计划|准备)(?:明天|下周|下月|以后|将来)才)重命名(?=资料|文件|文档)',r'\1另拟名称',text)

def contract(goal,steps):
    """Independently check a named deliverable, even if the selector dropped it."""
    from general49 import WRITE,OPPOSE
    from semantic43 import QUOTED
    from workspace40 import TARGET
    from scope41 import destinations
    paths=[s['path'] for s in steps if s['op']=='create']
    workspace=any(s.get('workspace') for s in steps)
    if steps and 'scope53' in steps[-1]:
        sources=[s['path'] for s in steps if s['op'] in ('read','web')]
        expected=scope53.record(goal,sources,paths[0] if paths else None)
        require(len(paths)<=1 and expected==steps[-1]['scope53'],'计划中的来源、目标或审批范围已变化。')
        # Also invalidate pending plans made before v0.68 if the destination
        # alone had silently authorized reading every document in the folder.
        if paths and expected['source_mode']=='workspace':
            from semantic43 import MARK
            import output68
            require(output68.records(goal.split(MARK,1)[0],paths[0]),output68.HELP)
    from project56 import agreement,conditional_copy,compile_request
    spec=agreement(goal)
    if spec:
        names=[s['path'] for s in steps if s['op']=='read']
        require(workspace and paths==[spec['target']] and 'scope53' in steps[-1]
                and [s['op'] for s in steps]==['read']*len(names)+['reason','create','answer']
                and steps[-3].get('project56')==compile_request(goal,names,paths[0])
                and steps[-2].get('verified41') is True,'缺少一致性核对或审批范围不符。')
        return
    require(not paths or not conditional_copy(goal),'未能确认一致性条件，无法新建文件。')
    asked=[]
    references=set()
    view=scope53.literals(goal) if workspace else goal
    for m in QUOTED.finditer(view):
        left=view[:m.start()].rstrip()
        if workspace and scope53.PRIOR_OUTPUT.search(left):
            references.add(m[1])
            continue
        if (WRITE.search(left) or re.search('(?:给我|请|帮我)准备(?:一份|一个)?$',left)
                or re.match('(?:作为|用作)(?:输出文件|成品文件|新文件名)',view[m.end():])
                or (workspace and scope53.additional_output(left,view[m.end():].lstrip()))):
            if not OPPOSE.search(left):asked.append(m[1])
    if not asked and workspace:
        roles=scope53.explicit_roles(goal)
        if roles and roles[1]:
            # The legacy fallback can include “新文件” in the filename. Only a
            # complete, explicitly scoped request can supply an alternative.
            asked=roles[1]
        else:
            asked=[x.strip() for x in destinations(goal,TARGET) if x.strip() not in references]
    if asked:
        require(all(k in paths for k in asked),'未创建文件。请明确要新建的文件名和条件，或改为仅回答。')
    for p in paths:
        if workspace or p in asked:
            require(not withheld(goal,p),'写入条件尚不明确，未授权新建。请确认是否只需回答。')
    if asked and workspace:
        require(asked==paths,'交付文件名与原要求不一致。')

def final_check(w,n):
    job=w.job(n)
    steps=job['steps']
    if steps[0].get('auto') and not any(s['op']=='create' for s in steps):
        answer=w.milestones(n).get(len(steps),{}).get('result') or {}
        if '未新建文件' in answer.get('answer','') and re.search(r'新建|创建|写入|另存|生成',job['goal']):
            raise ValueError(answer['answer'][:240])
    contract(job['goal'],steps)
    writes=[(i,s) for i,s in enumerate(steps,1) if s['op']=='create']
    if any('intent55' in s for s in steps):
        from reason41 import verify_delivery
        marks=w.milestones(n)
        w.check(job,marks)
        accepted=verify_delivery(w,job,marks)
        if not writes:
            require(marks[len(steps)]['result'].get('answer')==accepted,'回复与核验结果不一致。')
    if not writes:return
    marks=w.milestones(n)
    require(all(marks.get(i,{}).get('state')=='done' for i in range(1,len(steps)+1)),
            '交付步骤未全部完成，请核对工作区。')
    w.check(job,marks)
    for i,s in writes:
        p=safe(w.root,s['path'],True)
        require(p.is_file() and p.stat().st_size and digest(p)==marks[i]['hash'],'结果缺失、为空或已变化，不能确认完成。')
        if s.get('verified41'):
            from reason41 import verified
            from preflight44 import matches
            require(matches(p.read_bytes(),Path(p).suffix.lower(),verified(job,marks,s['path'])),
                    '交付内容与复核稿不符，请检查文件。')
