"""Role-aware views of first-turn text. Pure functions, no files or model calls.

The original is kept for model review, source binding, archive and approval.
A view can disambiguate a negative action, never give a new file permission.
"""
import re

# Preserve negation. Convert *only* a complete negative formatting constraint
# to a neutral marker. In particular "不要写文件" is not a format instruction.
_NEG=r'(?:禁止|严禁|不准|不许|不能|不得|不必|不用|不需要|无需|不要|切勿|勿|别|不)'
_STYLE=r'(?:说明|解释|标题|字段名|标签|前缀|后缀|原件名|文件名|来源名|行号|出处|冒号|引号|标点|表头|空白|空格|换行符?|回车|空行|行尾符|多余字符|其他内容|其它内容|其他字符|别的字符|额外字符|额外文字)'
_LIST=_STYLE+r'(?:(?:、|和|或|及|与|，|,|以及)'+_STYLE+r')*'
_EDGE=r'(?=[。！？!?；;，,、\n]|$)'
_DECOR=re.compile(
    _NEG+r'(?:再|额外|另|多)?(?:附加|附上|加上|加|添加|写入?|带上?|含有?|留下?|插入|出现|附带?|混入|有|添)?'
    r'(?:任何|其它|其他|额外的?|多余的?|末尾的?|前后的?|半个|一个)?'+_LIST+_EDGE+
    r'|'+_LIST+r'(?:一概|全都|一律|都|均|也)?'+_NEG+r'(?:附加|加|写|添加|带|留|有)?'+_EDGE)
_PROTECT=re.compile(r'(?<![不没非])'+_NEG+r'(?:再|去)?(?:改动?|修改|碰动)(?:任何|这几份|这[两三四五六2-6]份)?(?:来源文件|原始文件|原文件|原件|原文|源文件)'+_EDGE+
                    r'|(?:原件|来源文件|原文件|源文件|这?[两三四五六2-6]份)(?:都|均|一律)?(?:不可|不被|'+_NEG+r')(?:改动?|修改)'+_EDGE)
_SOURCE_PURPOSE=re.compile(r'(?:原件|来源文件|原文件|源文件)(?:均|都)?仅供(?:只读)?(?:核对|比对|查阅)'+_EDGE)
_PRESERVE=re.compile(r'(?:(?<!不)(?<!不再)(?<!无须)(?<!无需)保留(?:全部|原有)?前导零|(?:不要|不得|禁止|别|勿)改动?(?:原值|值))'+_EDGE)
_DENY_OUTPUT=re.compile(_NEG+r'(?=(?:再(?:去|另)?|去|另)?(?:新建|写入|写文件|写出|写任何|生成|创建|保存|建|落盘|写[，。；,;]|输出))')
# The scope is narrow. A control phrase on its own, a deferred read or a
# metadata-only permission must stay visible to every access guard.
_READ_ONLY_SOURCE=re.compile(
    r'(?:原件|原文件|原始文件|来源文件|输入文件|源文件|[两三四五六2-6]份文件|[两三四五六2-6]份原件|S)'
    r'(?:都|请|务必|均|一律|保持|设为|按|仅供|作为)*(?:只读|仅读取)(?:方式|模式)?(?:核对|查阅|比对|查看|就好|即可)?'+_EDGE)
_READ_MODIFIER=re.compile(r'只读(?=核对|核查|查看|比对|查阅|检查|比较|对照|访问|读取)')
_GUARD=re.compile(
    r'(?:只|仅)(?:是|会|能|许|准|可|给|向|供|让|允许|限于|展示给|开放给|提供给|同意|你|您|助手|本机|程序){0,6}'
    r'(?:查阅|看|查看|见|展示|开放|提供|读取|显示|访问|检查|列出|确认)?[^，。；,;\n]{0,12}'
    r'(?:文件名|名称|名字|元数据|文件属性|是否存在|目录名|首行|标题行|第一行)|'
    r'未经|未同意|未允许|未获|过期|不得擅自|先问过|晚点再|稍后再|别打开|禁止访问|不许访问|不准访问|'
    r'只核对文件名|只许看名字|只看名称|仅限文件名|只列文件名|先别读|未开放|无法授权|演示用|'
    r'(?:今天|现在|目前|暂时|还)?(?:不能|别|不许|不可|禁止|不准|不要|不允许)(?:随意|直接|私自)?(?:开(?:启|[，。；,;]|$)|查阅|翻看|接触|读(?:取)?|碰原件|去碰|动文件)|'
    r'不让你|没让你|别去碰|不可以(?:用|看|读|打开)|不予|别核|暂勿|只讨论|只解释|只审|只分析这句话|'
    r'只(?:可|能|许|准|允许)?(?:查看|读取|核对|看|检查)(?:名称|名字|标题|目录|文件名|元数据|首行|第一行)|'
    r'不要(?:按|照)(?:上面|这句|上述)|撤消|权限到期|未开放|不在范围|只限预览')

# Only a real request covering the whole source set can enter extraction.
# Read limits, instructions quoted for discussion and prior consent are
# evaluated on the original request, before either local model is called.
_OPEN=r'(?:打开|访问|读取?|查阅|查看|浏览|参考|使用|核对|检查|看|翻阅|接触)'
_SUBSET=r'(?:第[一二三四五六1-6]|首|最后一|前[一二两三四五1-5]|后[一二两三四五1-5]|其中一|任一)(?:份|个|项|篇|张|件|本|行|列)'
_LIMITED=re.compile(
    r'(?:只|仅)(?:有|限|限于|能|可|让你|允许|准许|同意|准|许|供){0,3}(?:你|您)?(?:'+_OPEN+r')?'+_SUBSET+
    r'|'+_SUBSET+r'(?:才|仅)?(?:可以?|能够|允许|获准|能)'+_OPEN+
    r'|不在(?:本次|你|允许|可读|读取|访问|查阅|核对|查看|操作|的){0,4}范围|不(?:向|对)(?:你|您|助手)?开放|无权查阅|不可读|禁止访问'
    r'|(?:未|没|没有|不)(?:曾|曾经)?(?:同意|准许|答应|希望|想让|愿意让|允许|准许你|让)(?:你|您|助手)?(?:再|去|先|直接|自行)?'+_OPEN+
    r'|(?:先|需|须|等|待)(?:行|要|得|等|得到|征得|取得|获得|收到|我|的|本人){0,6}(?:同意|许可|确认|允许|批准)'
    r'[^。；;！？!?]{0,12}'+_OPEN)
_DISCUSSION=re.compile(r'例句|举个例|假定|(?:判断|分析|评价|点评|解释|检查|评估|看看|修改|审核|翻译)'
                       r'[^。；;！？!?]{0,10}(?:这句话|这段话|句子|说法|措辞|以下指令|这条指令|请求的|任务描述|提示词)|'
                       r'(?:这句话|这条指令|以下指令|这个请求)[^。；;！？!?]{0,8}(?:语法|清楚|合理|严谨|准确|歧义)')
_ONE_NAME=r'["“「『《【]?[\w().（）-]{1,160}\.(?:txt|md)["”」』》】]?'
_SINGLE_SOURCE=re.compile(
    r'(?:只|仅)(?:同意|允许|准许|能|可)?(?:你|您)?'+_OPEN+_ONE_NAME+_EDGE+
    r'|(?:只有|只限|仅限|仅有|仅)'+_ONE_NAME+r'(?:才|能|可|可以|允许|准许){0,2}'+_OPEN,re.I)


def restricted_scope(compact,*,multi=True):
    return bool(_LIMITED.search(compact) or _DISCUSSION.search(compact)
                or (multi and _SINGLE_SOURCE.search(compact)))


def protect_originals(text):
    """Normalize only a complete prohibition on editing the source."""
    return _PROTECT.sub('保护原件',text)


_VETO_CREATE=re.compile(
    r'(?:不(?:允许|要|得|可|许|能|准|希望|想让|同意)?|无需|禁止|别|勿)'
    r'(?:你|您|助手|再|去|自行|进行|任何|文件|实际|自动|产生|有|留下|另外|额外|直接|继续|做){0,6}'
    r'(?:写入|写文件|生成|新建|创建|建文件|新文件|新文档|另存|保存|落盘|输出文件)')
_ALTER_OUTPUT=re.compile(
    r'(?:附加|附上|增添|添加|带上|加上|注明|标明|包含|要有|要带|补上|包括|另写|再写|写上)'
    r'(?:一[个行份段]|额外的?|原件的?|来源的?|文件的?|末尾的?){0,3}'
    r'(?:标题|列名|字段|标签|出处|文件名|来源|日期|行号|换行|回车|空格|说明|前缀|后缀)'
    r'|(?:另存|另做|再存|另留|再做|保留|多存|留)(?:一[个份]|新|个|份)?(?:副本|备份)'
    r'|(?:不计|略去|不算|忽视|不看|去除|去掉|剔除)(?:开头的?|前面的?)?(?:前导零|零|空格|空白|大小写|符号|格式)')
_EXPLICIT_SUMMARY=re.compile(r'(?:这次|这回|本次|仅限|只做|全程|只需|只能|坚决|任务)(?:都|是|做)?只读|'
                             r'(?:只读|仅读取)(?:即可|就好|为止|，?不要创建|模式下)|'
                             r'不写入任何|先(?:来)?问我|不拟|暂不|先不要|禁止写入|(?:等待|需经|另得|得等|等我|取决于)|'
                             r'无条件|一律不|本轮不|暂停|放下|搁置|另定|不落盘|权限|授权|审批|批准|取消|撤回|同意|'
                             r'只(?:需|能|要|用|在)?(?:回复|告诉|口头|报告|反馈|回答|展示|预览|聊天|对话)|'
                             r'不(?:允许|要|能|可|准|许|必|用|得)?(?:实际|真的|真正|做|自动|直接|帮我|准备|安排)?'
                             r'(?:建|生成|新建|创建|输出|写(?:入|出|文件)|保存|拟稿)')
_PROPOSAL=re.compile(
    r'(?:新建|建|生成|输出|创建|另存|保存|新开|新文件|新文本|另做|做个|做一份|想要|需要|交付|结果文件|'
    r'取名|命名|文件名|名字|叫做|名叫|起名|记到|落在|写到|写入|写进|存成|存于|存至|放到|放进|给我一份|导出|'
    r'目的地|目标|输出文件|结果)(?:一[个份张]|新|的|个|份|为|在|到|叫|名为|名叫|叫做|文件|结果|文本|文档|'
    r'叫作|工作区里?|工作区根目录|名称|是|叫做|[：:，,]){0,8}T'
    r'|(?:^|[，,。；;：:]|将|把|让|以|要|的)T(?:这个文件|这份文件|文件)?(?:作为|作|是|用作|做|当作|用来|当|为)'
    r'(?:本次|这次|我的|要|拟|新|要新建的|将要|唯一的?)*(?:目标|输出|结果|交付|新建|创建|存放|文件名)'
    r'|T(?:要|先|得|必须)?(?:等|只有|仅当|需等|待|得先|是要|可以等)[^。；，,;SFT]{0,18}(?:建|生成|写入|创建)'
    r'|T(?:是|叫|这个)?(?:本次|新的?|最终)?(?:结果文件|目标文件|输出文件|交付件)'
    r'|T(?:是|为|作为)?(?:将来|打算|准备|待|计划|拟|要|将|新|的){1,5}(?:新建|创建|生成|输出)'
    r'|(?:以|用)T(?:为|作)(?:名|文件名|输出|目标)')
_ACTION=re.compile(r'新建|创建|另建|建一|建个|生成|另存|新开|建立|新文件|新文本|新文档|建T|才建|就建|再建')
# Bare mentions need a complete linguistic boundary, not just a substring.
FILE_LEAD=re.compile(r'(?:[\n\s、；。，：？！,;:!?·+＋&【（(\[]|'
                     r'和|及|与|还有|跟|同|对照|用|把|文件|材料|来源|记录|原件|连同|来自|查阅|检查|'
                     r'对一对|看一看|看看|翻开|查下|去看|打开|核一下|核查|核验|比一下|核准|读出|'
                     r'叫作|取名|写进|写下|存为|保存为|保存到|另存为|新建的|创建的|放到|导出|'
                     r'叫做|名叫|新开|建一份|生成一份|做个|一份|一个|一张|新文本|新文档|以|拿出|再看|如)$')
FIELD_LEAD=re.compile(r'(?:[，。；：、,;:!?？！\s【（(\[]|'
                      r'(?:^|[，。；,;]|如果|要是|若|仅当|只有)(?:这)?[两二三四五六2-6]份|那栏|这一栏|那一栏|一项|这一项|栏位|那项|这项|字段名|核实一下|核实|核查|比一比|'
                      r'对照|盯住|关注|取出|里面|只认|看看|看一下|核验|关心|校验|校核|的是|那列|名为|比一下|认准|一个|只比|只看|取名)$')
FIELD_TAIL=re.compile(r'(?:[，。；：、,;:!?？！\s】）)\]]|是不是|能否|能不能|一项|一列|这个|那一|一格|相符|'
                      r'上|两|三|字面|吧(?=[，。；！？,;!?]|$)|正好|相不相同|相等|那栏|写法|对应|进行|有没有|到底|这项|这列|这个字段|原文|逐字|来|算|做|做个|做一次|如果|若)')


def access_guard(text):
    return bool(_GUARD.search(text))


def access_view(text):
    """Move only unambiguous formatting and negative write terms out of the read gate."""
    if restricted_scope(text) or _GUARD.search(text):return None
    view=_DECOR.sub('格式不变',text)
    view=_SOURCE_PURPOSE.sub('原件用于核对',protect_originals(view))
    view=_DENY_OUTPUT.sub('勿',view)
    return view.replace('仅供只读核对','仅读取核对').replace('只读','仅读取')


def destination(mask):
    return bool(_PROPOSAL.search(mask))


def source_is_target(mask):
    # Check independently of the sign or wording of the request. Neither a
    # planned output nor a vetoed output is allowed to become a third input.
    return destination(mask.replace('T','X').replace('S','T'))


def raw_copy(mask):
    """Build a write-policy view only. The second model still checks the unedited request."""
    view=re.sub(_NEG+r'(?:再|额外)(?:添加|加上|附加|加)任何东西'+_EDGE,'格式不变',mask)
    view=_DECOR.sub('格式不变',view)
    view=_PRESERVE.sub('原样',protect_originals(view))
    view=_SOURCE_PURPOSE.sub('保护原件',view)
    view=_READ_ONLY_SOURCE.sub('保护原件',view)
    view=re.sub(r'(原件(?:是|为|有|包括)?S(?:[、与和及跟,，]S)+)[，,]只读(?:就好|即可)?'+_EDGE,r'\1保护原件',view)
    if not re.search(r'(?:仅限|全程|这次|本次|一律|本轮|只能|仅做|仅作|必须|只能做|只做|限于|只许|只允许)(?:在这里)?只读',view):
        # A trailing "只读核对就好" can withdraw an earlier request.
        # Only a modifier that introduces a specific source is local.
        def step(m):
            clause=re.split('[。！？!?；;]',view[m.end():],1)[0]
            return '' if 'S' in clause and not re.search('就好|即可|为止|就够|就行|而已',clause) else m[0]
        view=_READ_MODIFIER.sub(step,view)
    view=re.sub(_NEG+r'(?:先|再|去|另|额外)?(?:换算|做任何整理|添东西|加任何内容|附加任何内容|加任何字符|加任何其他内容|附加任何文字|带任何东西|加)'+_EDGE,
                '格式不变',view)
    view=re.sub(r'(?:不能|不可|不得)(?:只)?(?:挑|取|选)[二两三四五六2-6]份(?:一样|相同|一致)的就用','',view)
    # Scope conflict diagnostics to the negative branch, including a no-write
    # clause across a comma. Never drop a whole clause or a global instruction.
    view=view.replace('一个字都不差','完全相同').replace('一个字也不差','完全相同')
    view=view.replace('能不能对上','是否相同')
    view=re.sub(r'是不是(?=一模一样|一样|相同|一致|相符|相等|完全相同|完全一致)','是否',view)
    view=re.sub(r'逐(?:字符|字|个字)(?:逐符)?(?:对得上|相符|吻合|没有差异)','完全相同',view)
    view=re.sub(r'(?:完全|全都|全部|都)(?:对上了?|没有区别|相吻合|无差别|没区别|相合)','完全相同',view)
    return view


_STOP=re.compile(
    r'(?:停止|暂停|放弃|停下|停手|停写|作罢|到此为止|打住|算了)(?:写入|写文件|创建|新建|生成|输出|落盘)?|'
    +_NEG+r'(?:再|去|往下|继续|另|做|有|实际|真的|产生|留下)?'
    r'(?:写入|写出|写(?!标题|字段名|标签|说明)|建|新建|另建|创建|生成|保存|输出|产出|出|动|落盘|留|产生|做|碰)'
    r'(?:任何|新的?|这个|一个|目标|输出)?(?:文档|文件|东西|结果|内容)?')
_REVERSE=re.compile(r'(?:相同|一致|一样|相符|相等|吻合|匹配|对上|对得上)(?:时|了|后|的话)?[，,]?'
                    r'(?:也|就|则|仍然|还是|都)?(?:别|停|不要|不建|不写|禁止|不能|不许|不得|不可)')
# Only a *complete* location request in the conflict branch is a diagnosis.
# A positive instruction to append the same items remains a format change.
_LOCATION=r'(?:原件名|文件名|来源名|来源文件|文件|原件|字段名|字段|物理行号|行号|所在行|位置)'
_CITATION=(r'(?:只需|只要|只用|仅需|只|仅)?(?:在对话里|在这里|在聊天里)?'
           r'(?:告诉我|说明|指出|回复|报出|标出|列出|告知|提示)(?:冲突|差异|不符|不同)?(?:的)?'
           +_LOCATION+r'(?:(?:、|以及|与|和|及|，|,)'+_LOCATION+r')*')
_NO_OUTPUT=r'(?:停止|禁止|不要|不得|别)(?:创建|新建|写入|写文件|生成)(?:新?文件)?'
_THEN=r'(?:[，,]|并|并且|同时)(?:请)?'
_DIAGNOSTIC_SENTENCE=re.compile(
    r'(?:(?:如果|若|如|要是)?(?:不一致|不相同|不同|不相等|不一样|有差异|有冲突|有出入)|否则)'
    r'(?:时|的话)?[，,]?(?:就|则)?(?:请)?(?:'
    +_NO_OUTPUT+_THEN+_CITATION+r'|'+_CITATION+_THEN+_NO_OUTPUT+r')[。！!]?$')


def diagnostic_prefix(text):
    """Consume one complete, terminal no-write-and-cite sentence.

    The prefix must independently satisfy the full agreement grammar. This
    cannot remove a veto, another operand, prose or an output requirement.
    """
    parts=re.fullmatch(r'(.+[。；;])\s*([^。；;]+[。]?)',text,re.S)
    if parts and _DIAGNOSTIC_SENTENCE.fullmatch(re.sub(r'\s+','',parts[2])):
        return parts[1]

# Match whole predicates from the left. In particular 有差异 inside 没有差异
# and 相符 inside 不相符 must never start a branch of the opposite polarity.
_NO_DIFFERENCE=r'(?:没有|毫无|无|没)(?:任何|一点|丝毫|一丝)?(?:差异|差别|出入|区别|偏差|分歧)'
_QUALIFIED=re.compile(r'(?:不|非|没|没有|无需|不必|不要求|不需要|不一定|不算|不是|并未|未必|未|未能|不够|不能算)(?:都|完全|全部|严格|逐字)?$')
_SOLE_CREATE=re.compile(
    r'(?:相同|一致|一样|相等|相符|吻合|对得上)(?:时|了|的话)?[，,]?(?:才|则|就|方可|才能|便|(?<=，)|(?<=,))'
    r'(?P<verb>另建|另新建|另创建|再建|再新建|再创建)(?:一份|一个)(?:新的?|新建的)?'
    r'(?:文件|文档|文本)?(?:名为|叫做?|命名为)?T')


def normalize_sole_creation(view):
    """Only a single equality-bound action can mean constructing a separate file.

    Preserve all names, vetoes and conditions. A prior creation, a second
    target or a request for another copy must not shed its extra-action marker.
    """
    if view.count('T')!=1:return view
    found=_SOLE_CREATE.search(view)
    if not found:return view
    other=view[:found.start()]+'。'+view[found.end():]
    if re.search(r'建|创建|生成|另存|保存|交付|另做|另给|新开|新文件|新文档|新文本|输出|导出|写到|写进|存入|存为|第二份|多一份|额外|还要',other):
        return view
    return view[:found.start('verb')]+'新建'+view[found.end('verb'):]


def condition_qualifier(before):
    return bool(_QUALIFIED.search(before))


def positive_absence(sentence):
    """Only an actual 'no difference' predicate means agreement."""
    for match in re.finditer(_NO_DIFFERENCE,sentence):
        prefix=sentence[:match.start()]
        if condition_qualifier(prefix) or prefix.endswith(('有','是否','会不会')):return ''
    return re.sub(_NO_DIFFERENCE,'完全相同',sentence)


def write_forbidden(view):
    return not view or bool(_EXPLICIT_SUMMARY.search(view) or _REVERSE.search(view)
                            or _VETO_CREATE.search(view) or _ALTER_OUTPUT.search(view)
                            or _STOP.search(view.replace('原封不动','原样')))


def has_output(view):
    return bool(_ACTION.search(view))


def compare_signal(text):
    return bool(re.search('比一下|校验|比一遍|对一遍|相合|对不对|差别|相差|没差|对上|对不上|'
                          '一个字都不差|差一个|对齐|一模一样|有区别|逐字|查验|查验一下|看齐|对不齐',text))


def preposed_field(text,first):
    intro=re.sub(r'\s+','',text[:first.start])
    rest=text[first.stop:].lstrip()
    return bool(re.fullmatch(r'(?:请|帮忙|帮我|请你|麻烦|先|替我|把|将|对|看|核对|比较|复核|比对|字段){0,8}',intro)
                and re.match(r'(?:这(?:个字段|一栏|一列|一项))?(?:核|比|对一|对照|校对|查验)',rest)
                and len(re.findall(r'\.(?:txt|md)',rest,re.I))>=3
                and re.search(r'一致|相同|相等|一样|一字不差',rest)
                and not re.search(r'字面|这句话|这段|以下|原样写入[：:]|正文[：:]|作为正文|请写下',text))
