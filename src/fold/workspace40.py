"""Bind ordinary requests to a small local working set, separate from explicit file plans."""
from pathlib import Path
import json
import re
import stat
import routing52
import scope53
from agent import require, safe, validate
from planning import valid_goal, FILE_EXT, digest, HTML, TEXT, FORMATS
from journal import SECRET

# These are local, create-only destination verbs. Don't manufacture a name or a path.
TARGET = re.compile(r'(?:另存(?:成|为)?|存成|做成(?:一份|一张)?|写成|保存(?:为|成)|生成(?:一份|一个)?|新建(?:一份|一个)?|创建(?:一份|一个)?|导出(?:成|为)?|输出为|写(?:入新|成|到|入)|建一个|起名|取名|做个|新建一份|给我一份|整理为|命名为|文件名(?:为|是|叫)|叫做?|整理成一份|制成|另做一份|做一份|整理成|放进|写进|记到|存到|写到|放到)\s*[「“《"]?([\w\-（）() ]{1,64}?'+FILE_EXT+r')(?=[」”》"\s，。？！、,;；:：]|$)',re.I)
ACTION = re.compile('修改|改写|改动|删掉|移除|替换|移动|重命名|改名|转发|发给(?!.{1,8}的(?:量|数量|份数|件数))|发邮件|发到|发出(?!数|量|件|的)|上网|联网|下载|登录|付款|购买|安装|运行|执行脚本|外部|插入|追加|粘贴|打开链接|提交|系统命令|密码|密钥')
NEGATIVE = re.compile(r'只读|仅回答|只回答|只回复|仅查看|(?:先别|不必|不要|不用|无需|禁止|不许|不得|别|勿|不|拒绝)[^，；。！？,;]{0,10}?(?:另存|创建|新建|建档|做成|存为|写入|写成|(?<!当成)(?<!当作)保存|导出|生成|输出|写到|放进|做一份|建一个)')
REQUEST = re.compile(r"按|已生效|现行|只抄|照抄|原样|核准|更正|本批|这单|本期|先.{1,8}再|最[早晚少多]|[几哪][\u4e00-\u9fff]|给我|报给|告诉|找出|算出|选出|只列|需要确认|列一下|对得上|查查|帮我看|对一下|根据")
GATE = re.compile('如果|除非|假如|要是|只有|否则|若|才(?:能|可|允许)?(?:建|做|写|存|生成|保存|新建)|签齐')
CONTEXT = re.compile('工作区|手头|手上|材料|文件|附件|这批|这几|这[两三四五]份|这[张些两三四五]张?|这次|这台|本次|表格|表里|表中|表上|原文|公告|页面|资料|对照|清单|记录|交接|明细|报表|排班|核对|统计|合计|结算|算式|按.*(?:列|排序|从|时间)|提取|汇总|核算|查一下|实际|单据|登记|清点|盘点|凭证|清册|补登|凭这|结合|复核|通知|那份|两份|两张|这份|这笔|这类|这组|凭单|汇款单|按单|按表|对账|运单|报价|登记|订单|哪批|几张|几个|多少|余量|批次|这单|可选|名单|确认单|当天|根据|哪家|选哪|合并|现有|日报|周报|备忘|便签|排期|回执|值班|班次|收据|申请单|凭条|仓库|库存|安排|批复|查看|查阅|比对|账单|到货|核实|工单|附件|指引|候选|方案|这趟|折扣|归档|审核|报销|签收|排除|去重')
VISUAL = re.compile('视觉|看一眼保存|看清保存|确认保存按钮|认准.{0,4}保存|双模型')


def select(root, goal, *, natural=False):
    """Return None for chat or explicit routes. No content access while deciding scope."""
    import qwen
    if qwen.profile.get('mode')=='api' or re.search(r'[:][/][/]|[/\\]|(?:\.\.)|^精确提取|文件夹',goal):
        return None
    from request61 import access_view,limited_list
    wording=access_view(goal)
    if routing52.NO_ACCESS.search(wording) or re.search('(?:不|勿|别|禁止|不要|无需|不用)(?:再|去)?(?:读取|读文件|使用工作区|看材料)',wording):
        return None
    if limited_list(wording.casefold()):
        from binding61 import NeedSources
        raise NeedSources()
    from general49 import named
    from project56 import agreement, conditional_copy
    agreement_spec=agreement(goal)
    if not agreement_spec and conditional_copy(goal):
        from agreement import correction
        from binding61 import EditAgreement
        raise EditAgreement(*correction(goal))
    roles=named(goal)
    explicit_scope=False
    if natural and not roles:
        from binding61 import direct_inputs
        from request61 import classify
        roles=direct_inputs(goal)
        explicit_scope=classify(goal) in ('single','all')
    if not roles and goal.startswith(('新建','创建','请新建','请创建')):
        # Preserve free composition unless this explicitly refers to local records.
        if not (re.match(r'^(?:请)?(?:新建|创建)[「“《"]',goal)
                and re.search(r'按工作区|依据材料|根据材料|(?:按照?|照)(?:原表|各组|各行|分组|原单|清单)(?:顺序|次序)?|根据原单',goal)):
            return None
    from scope41 import destinations
    from semantic43 import file_roles
    from delivery50 import withheld
    sources,targets,intent = roles or file_roles(goal,lambda s:destinations(s,TARGET))
    if intent is None:return None
    if agreement_spec and intent==goal:
        # A quoted, fully bound filename may itself be an action noun.
        # Keep the original request for every policy and execution check.
        from agreement import literals
        for span in reversed(literals(goal)):
            if (span.value in sources+targets and
                    re.fullmatch(r'(?:安装|运行|下载|购买)\.(?:txt|md)',span.value,re.I)):
                intent=intent[:span.start]+'""'+intent[span.stop:]
    intent=re.sub(r'发出(?=之后|之前|日期|时刻|时间)','发生',intent)
    if not targets and re.search('多少|哪段|最小|最大',intent) and re.search('不用真的取|只计算|只核算',intent):
        intent=re.sub('发出(?=一叠|一段|一组|一批)','取出',intent)
    if ACTION.search(intent) and routing52.contextual(goal):
        intent=routing52.policy(intent)
    if ACTION.search(intent):
        return None
    if not sources:
        import output68
        if ((targets and (natural or not withheld(goal,targets[0])) and not output68.records(goal,targets[0]))
                or (natural and not targets and not explicit_scope and output68.unnamed_write(goal))):
            from binding61 import NeedSources
            raise NeedSources(output68.HELP)
    if not targets and not explicit_scope and (not (sources or CONTEXT.search(goal) or REQUEST.search(goal) or len(goal)>=24) or re.match('^(?:请)?(?:什么是|如何|解释一下|科普|聊聊|教我|为什么|能否介绍|不要读|别读|不读|不使用工作区|不用读|不要用文件)',goal)):
        return None
    routing52.check(goal)
    validate(root)
    target = targets[0].strip() if targets else None
    if target:
        p = safe(root,target,True)
        require(p.suffix.lower() in TEXT+FORMATS and not p.exists(),'同名文件已存在或目标格式不支持，请确认新的文件名。')
        if agreement_spec:
            require(sources==agreement_spec['sources'] and targets==[agreement_spec['target']],
                    '一致性核对的来源或输出范围不符。')
        elif withheld(goal,target):
            target = None
    from request61 import PAGE_REFERENCE
    if not (targets or sources or explicit_scope or CONTEXT.search(goal) or PAGE_REFERENCE.search(goal)):
        return None
    names=[]
    for p in root.iterdir():
        if sources and p.name not in sources:continue
        if p.name.startswith(('.','~')) or p.suffix.lower() not in TEXT+HTML+FORMATS:
            continue
        if p.lstat().st_file_attributes & (stat.FILE_ATTRIBUTE_HIDDEN|stat.FILE_ATTRIBUTE_SYSTEM):
            continue
        if not safe(root,p.name,True).is_file():
            continue
        require(not SECRET.search(p.name),'请明确指定非敏感材料')
        names.append(p.name)
        require(len(names)<=6,'工作区材料较多，请明确指定要读取的文件。')
    require(not sources or set(names)==set(sources),'指定来源不在工作区或不可安全读取。')
    if not names:return None
    return sorted(names),target


def plan(root,goal,selection):
    routing52.check(goal)
    require(selection==select(root,goal,natural=True),'工作区已变化，请重新确认来源。')
    sources,dest = selection
    steps,stamps=[],{}
    for name in sources:
        p = safe(root,name,True)
        stamps[name] = digest(p)
        method = 'web' if p.suffix.lower() in HTML else 'read'
        steps.append(dict(op=method,path=name,purpose='核验工作区材料'))
    if dest:
        steps.append(dict(op='create',path=dest,purpose='创建并回读已授权的结果',workspace=True,
                          visual=bool(VISUAL.search(goal))))
    steps.append(dict(op='answer',path='',purpose='按原始材料核对结论',workspace=True,
                      scope53=scope53.record(goal,sources,dest)))
    return steps,stamps


def render(goal,step,evidence):
    from evidence40 import solve
    import qwen
    require(qwen.profile.get('mode')!='api','当前配置不能自动读取工作区材料。')
    require(1<=len(evidence)<=6,'请指定少量来源。')
    require(len(json.dumps(evidence,ensure_ascii=False))<=14000,'材料过长，请缩小范围。')
    value=solve(goal,evidence,step['op']=='create',Path(step['path']).suffix.lower())
    require(isinstance(value,str) and 0<len(value.strip())<=5500,'没有得到可核验结果')
    return value
