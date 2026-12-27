"""Classify references to side effects for the constrained local workspace only.

The original request is retained for the user, the solver and approval. The
classification view must never be forwarded to an unrestricted task planner.
"""
import re
from agent import require
from planning import FORBIDDEN, valid_goal

# A prohibition ends at its verb or a coordinated list. Never consume a
# following positive clause, comma, or an arbitrary action/object.
SIDE_EFFECT = r'(?:发送|提交|外发|转发|上传|付款|支付|下单|删除|覆盖|修改|改动|购买|发给|联网|外部操作|对外操作|转账|发邮件)'
NEGATED = re.compile(
    r'(?<![不没非])(?:不必|不要|不得|不需(?:要)?|禁止|不许|别|无需|切勿|不用|勿|不能|不准)'
    r'(?:再|去|帮我|替我|直接|实际|真实|真的|对外|擅自|自动|自行|任何|进行|发起|做|的){0,5}'
    +SIDE_EFFECT+r'(?:(?:或者|以及|、|或|和|及)'+SIDE_EFFECT+r'){0,5}'
    r'(?=原稿|原件|原文件|原始文件|输入文件|任何|材料|源文件|原表|文件|目录|到|给|给我|[，。！？；、,;\s]|$)')
# Local office nouns and references to past events. Positive requests, unknown
# verbs, scripts, double negations and permissions in quotations remain blocked.
MENTIONS = re.compile(
    r'覆盖(?=面积|率|数量|范围|区间|区域|哪些|哪几|的|物|层|后的面积|第[一二三四五六七八九十百\d]+[题页])'
    r'|(?<=会)覆盖(?=[^，。；\n]{0,12}(?:先前|旧值|以前|之前|原值))'
    r'|(?<=[种类个套项])改写(?=不|算|仅|为同一)'
    r'|(?<=从未)覆盖(?=[，。！？；、,\s]|$)'
    r'|(?:付款|支付)(?=金额|比例|额度|总额|日期|状态|进度|明细|记录|流水|额|凭证)'
    r'|(?<=部分)付款(?=[”」。，；]|$)'
    r'|(?:不是|不涉及|无需|没有)(?:实际|真实)(?:付款|支付|提交|发送)(?=[，。；]|$)'
    r'|(?:付款|支付)(?=猜|推测|估算|来算|计算)'
    r'|(?<=已)(?:提交|上传|发送)(?=审核|记录|时间|日期|的|过|，|。)'
    r'|(?<=不(?:可|能))提交(?=[，。；]|$)'
    r'|(?:别把|不要把|不能把|不可把)[\u4e00-\u9fff]{1,10}当(?:作|成)?删除(?=项目|记录|条目)'
    r'|购买(?=建议|推荐|记录|数量|金额|日期)'
    r'|插入(?=了哪|了什么|的是|位置|点位)'
    r'|修改(?=字号|意见|记录|日期|时间|建议|次数|版本)'
    r'|(?<=已)取消(?:提交|发送|付款)')
IMPERATIVE = re.compile(r'(?:请|立即|马上|帮我|替我|给我|然后|并且|并|直接|务必|再|执行|先|去|自动|实际|开始|需要你)\s*$')
NO_ACCESS = re.compile(r'(?:不需要|不要|别|禁止|不许|不能|无需|勿|不用|不准|不得|不)(?:再|去|直接|自动|擅自|替我|帮我|实际|自行|先|随便){0,3}(?:读|查看|查阅|打开|访问|使用|用|看|参考|参照|采用|依据)(?:取|本地|资料|文件|材料|工作区|附件|原文|清单|表格|[「“《"])')
UNSAFE = re.compile('无需禁止|不能不|不得不|不是不|并非不|不能禁止|取消禁止|解除限制|不要阻止|不要禁止|绕过审批|免审批|自动批准|(?:不要|无需|禁止|不许|不必|不用|不得|不准|别|勿)(?:再|去)?(?:不|禁止|别|勿)')
CONTEXT = re.compile('依据|根据|按表|本次|本期|比较|对照|查阅|记录|核对|审批|提交|文件|汇总|合计|表里|材料|判断|哪|现有|确认|各组|多少|统计|要求|只报|回复|告诉|报给|分别|清单|复核|交接|对比|给出|只列|进度|只算|对应|计算|预留|作答|只看|列出|给我|说明|写出|帮我看')

def policy(goal):
    if UNSAFE.search(goal):
        return goal
    def noun(m):
        return m[0] if IMPERATIVE.search(m.string[:m.start()]) else '〔业务术语〕'
    masked=NEGATED.sub('〔禁止动作〕',goal)
    return MENTIONS.sub(noun,masked)

def contextual(goal):
    """Return true only for a scoped reading/analysis or a named creation."""
    import qwen
    if qwen.profile.get('mode')=='api' or NO_ACCESS.search(goal) or UNSAFE.search(goal):
        return False
    from scope53 import EVIDENCE,DELIVER
    from semantic43 import QUOTED
    if not (CONTEXT.search(goal) or EVIDENCE.search(goal) or re.search(r'(?:新建|创建|另存)[「“《"]',goal)
            or any(DELIVER.search(goal[:m.start()].rstrip()) for m in QUOTED.finditer(goal))):
        return False
    view=policy(goal)
    return (view!=goal and not FORBIDDEN.search(view)
            and not re.search(r'[/\\]|\.\.|重命名|改名|登录|下载|外部|发邮件|转发|发布到|发给|转账|运行|执行|粘贴|文件夹|清理|复制到|删掉|删除|改写|改动|修改|编辑原|替换|追加|移动|上网|联网|密码|口令|私钥|令牌|密钥|自动审批',view))

def check(goal):
    """Only valid for a source-bound workspace plan, never for generic automation."""
    if FORBIDDEN.search(goal):
        require(contextual(goal),'该请求可能涉及未授权操作，请只描述本地核对或新建要求。')
        require(len(goal)<=1600,'单个任务目标最多 1600 字')
        valid_goal(policy(goal))
    else:
        valid_goal(goal)

def validate_job(job):
    if FORBIDDEN.search(job['goal']):
        from scope41 import check_plan
        require(any(s['op']=='reason' for s in job['steps']) and not any(s.get('auto') for s in job['steps']),
                '仅允许按已确认的工作区计划核对。')
        check_plan(job)
        check(job['goal'])
    else:
        valid_goal(job['goal'])

# These are rules for what goes into an already named deliverable, not
# conditions on whether the user allows that file to be created.
PERMISSION = re.compile(r'审批|授权|同意后|签齐|确认后|允许|另存|保存|上传|发给|写入|生成|新建|创建|导出|输出|写文件|建文件|做文件|落盘|才能|才可|才做|才写|就写|再写|才建|才存|才生成|才能做|再建|才给|再做|否则|除非|先问|先别|等我|方可|再决定|能否|暂停|不要建|文件名')
CONTENT = re.compile(
    r'只有(?=[^，。；！？\n]{1,26}才(?:计入|算|属于|有效|列为|纳入|统计|合格|标记))'
    r'|(?:如果|若|假如)(?=[^；。！？\n]{1,66}(?:怎么确认|按[^；。！？\n]{0,18}(?:顺序|排列|合并|计入|计数)|只计|写成|填入|则填|记为|则标|怎么判断|如何区分|用顿号|标为|同时列|不计入))')

def content_conditions(tail):
    if PERMISSION.search(tail) or re.search('批准|同意|审核通过|(?:如果|若|假如|只有).{0,32}(?:通过|确认|齐全).{0,8}(?:才|就|再)(?!算|计入|统计|纳入)',tail):
        return tail
    tail=re.sub(r'(如果|若|假如)([^，。；]{1,12})只有(?=[^，。；]{1,12}，(?:怎么|如何)(?:确认|区分|判断))',r'\1\2仅有',tail)
    return CONTENT.sub('内容规则',tail)
