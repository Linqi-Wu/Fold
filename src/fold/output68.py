"""An output name never grants access to inputs. Pure checks before folder discovery."""
import re

HELP = ('请直接给出要保存的正文，或选择允许读取的原件。 '
        '/ Provide the exact text to save or select the files to read.')
_EXT = re.compile(r'\.(?:txt|md|docx|pdf|xlsx|html?)(?![a-z0-9_])',re.I)
_QUOTE = re.compile(r'“[^“”]*”|「[^「」]*」|《[^《》]*》|"[^"]*"|‘[^‘’]*’|『[^『』]*』')
_WRITE = re.compile(
    r'另存|新建|创建|保存|存为|存成|存到|写到|写成|写入|写进|写至|整理成|导出|做成|输出为|'
    r'生成文件|文件名为|交付物为|放进|输出到|记到|制成|建一个|起名|命名为|取名|'
    r'\b(?:save|create|write|store|export|output to|put into|put in|make a file)\b',re.I)
_CONTEXT = re.compile(
    r'上文|上面|上一[条段轮次]|以上|刚才|刚刚|刚说|之前|前面|那段话|这段话|这句话|这段文字|'
    r'\b(?:above|earlier|previous|last (?:response|answer|paragraph)|just (?:said|wrote))\b',re.I)
# Retain the existing workflow for explicit local data operations. Classify
# only unquoted instructions, never a file stem or text to be copied.
_RECORD = (r'(?:材料|资料|原件|原表|原单|原始数据|表格|表中|现有数据|明细|台账|清单|单据|'
           r'记录|账单|工作区|库存表|数据表|登记表|本地文件|已有文件)')
_GROUNDED = re.compile(
    r'(?:根据|依据|按照?|基于|结合|参照|参看|参考|读取|查阅|查看|使用|对照|核对|比对|汇总|清点|分析|统计|整理|'
    r'汇集|合并|检查|提取|依照|请从|从|以)(?:这些|这批|这份|本批|当前|现有|已有|手头|手上|本地|全部|所有|指定|里的?|中的?|的|各份|各组|各行|各张|\s){0,5}'
    +_RECORD+r'(?!科学|学|工程|技术|设计|研究)|'
    +_RECORD+r'(?:里|中|上|内|显示|记载|列出|写着|记着|记的|所示)|工作区(?:内|中|里|下|的)?(?:材料|资料|文件|数据|明细|原件)|'
    r'(?:按|照)(?:原表|各组|各行|分组|原单|清单)(?:顺序|次序)|'
    r'\b(?:from|read|use|using|in|according to|based on) (?:the |my |this )?(?:local )?workspace\b',
    re.I)


def records(text, target=''):
    if target:
        text=text.replace(target,' ')
    clean = _QUOTE.sub(' ',text)
    # Bare output names must not grant scope through words in their stem.
    clean = re.sub(r'(?:命名为|另存为|新建|创建|输出为|生成|写入|导出|保存为|存到|写到|写成|整理成)\s*'
                   r'[\w ()（）-]{1,64}'+_EXT.pattern, ' ', clean, flags=re.I)
    return bool(_GROUNDED.search(clean) and not _CONTEXT.search(clean))


def unnamed_write(text):
    clean=_QUOTE.sub(' ',text)
    return (_WRITE.search(clean) or re.search(r'写一[份篇条则封]|写个|起草|帮我写|生成一份|拟一份',clean)) and not records(text)


def unbound(text):
    """Reject unclear writing before fallback to a planner that expects inputs."""
    count = len(_EXT.findall(text))
    clean = _QUOTE.sub(' ',text)
    if not _WRITE.search(clean):
        return False
    if not count:
        return bool(_CONTEXT.search(clean))
    # Inputs named alongside an output undergo independent role checking.
    if count!=1 or records(text):
        return False
    if re.search(r'文件夹|目录|精确提取|逐行摘录|原文行|包含.*的行',clean):
        return False
    # Preserve the original explicit, source-free composition route. Never
    # infer that its single output name should be an input.
    if re.match(r'^(?:请)?(?:新建|创建)',text) and not _CONTEXT.search(clean):
        return False
    return True
