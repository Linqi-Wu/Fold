"""Recognize a comparison followed by an explicit, unconditional new report.

This is a grammar, not file authority. The caller binds the single, separately
validated target and replays this grammar before every approved write.
"""
import re

import comparison64
import comparison65
from lookup58 import Unclear

# Consume only the last clause, immediately before the one literal destination.
# A question may end the comparison, but never the instruction to create a file.
_ZH = re.compile(
    r'(?:[，,。；;！？?]\s*(?:并且|然后|再|并)?|并且|并|然后)'
    r'\s*(?:请)?(?:(?:把|将)?(?:核对|比较|比对|对比)?(?:的)?(?:结果|结论|报告|结果报告))?'
    r'(?:另存为|保存为|保存成|存为|输出到|输出为|写入新文件|写入|写到|生成|创建|新建|生成报告|新建报告|创建报告)'
    r'(?:一份|一个|新文件|新报告|文件|命名为|名为|[：: ])*$')
_EN = re.compile(
    r'(?:[.?!;,]\s*(?:(?:and )?then |and )?| (?:and then|then|and) )'
    r'(?:please )?(?:(?:save|write|output|export)'
    r'(?: (?:the )?(?:comparison results?|results?|comparison|report|them|it))? (?:as|to|to a new file named)'
    r'|create(?: a)?(?: new)?(?: report| file)?(?: named)?)\s*$',re.I)
_COMPARE = re.compile(
    r'一致|一不一样|相不相同|相同|相符|一样|差异|匹配|(?:逐项|逐字段|分别|按字段)(?:核对|检查|判断|比对|比较|对比)|比较|比对|'
    r'\b(?:compa(?:re|rison)|match(?:es)?|identical|equal|the same|differ|mismatch(?:es)?|field by field)\b',re.I)
_DENIED = re.compile(
    r'能否|能不能|可以|只是|仅限|只读|先问|能不|是否(?:可|需要|应该)|如果|要是|除非|假如|假设|若|暂缓|有条件|'
    r'禁止|不许|不要|不能|先别|先不|别写|别存|仅(?:回答|查看)|只(?:回答|看)|改写|覆盖|更新|删除|移除|提交|'
    r'发给|发送|上传|转发|追加|运行|执行|示例|举例|例如|样例|忽略|换算|汇总|合计|'
    r"\b(?:don['’]t|not|only|unless|if|when|until|maybe|never|instead|example|suppose|hypothetically|"
    r'should|could|would|can|read[- ]only|overwrite|replace|modify|change|append|update|remove|delete|'
    r'send|email|submit|upload|share|publish|forward|run|execute|ignore|ignoring|convert|without)\b',re.I)
_HELP = ('请单独说明要核对的原文字段，再明确指定一个新的 TXT 或 Markdown 报告。 '
         '/ Compare exact fields, then name one new TXT or Markdown report.')


def restricted(body):
    """Apply the same permission boundary before and after a filename is supplied."""
    return bool(_DENIED.search(body))


def requested(body):
    """A destination is never evidence that inputs were selected."""
    from attachments57 import _QUOTE, _EXT, _BARE
    # A rule such as "if IDs match, keep the last row" following a
    # workbook destination describes its contents, not a comparison report.
    target=re.search(_EXT,body,re.I)
    if target and target[0].lower() not in ('.txt','.md'):
        return False
    quoted=_QUOTE.search(body)
    bare=_BARE.search(body)
    clean=(body[:quoted.start()] if quoted else body[:bare.start('name')] if bare
           else body[:target.start()] if target else body)
    return bool(_COMPARE.search(clean) and re.search(
            r'写入|写成|写到|存到|保存|存为|输出到|生成报告|导出|另存|新建|创建|'
            r'\b(?:save|write|export|create|output to)\b',clean,re.I))


def require_destination(body):
    """Do not treat a request for an unnamed report as an answer-only question."""
    if requested(body):
        raise Unclear(_HELP)


def parse(body, names, target, *, with_layout=False):
    """Return the validated comparison query, or None for other file requests."""
    from attachments57 import _QUOTE, _key, _safe, _EXT
    if type(body) is not str or not target:
        return
    refs=list(_QUOTE.finditer(body))
    # Literal file names are not actions or comparison instructions.
    if not _COMPARE.search(body[:refs[0].start()] if refs else body):
        return
    if (not 1<=len(body)<=700 or len(refs)!=1 or len(re.findall(_EXT,body,re.I))!=1
            or refs[0][1]!=target or not _safe(target) or not target.lower().endswith(('.txt','.md'))
            or type(names) is not list or not 2<=len(names)<=6
            or not all(_safe(n) and n.lower().endswith(('.txt','.md')) for n in names)
            or len({_key(n) for n in names+[target]})!=len(names)+1):
        raise Unclear(_HELP)
    item=refs[0]
    if item[0][-1]!={'“':'”','「':'」','《':'》','"':'"'}[item[0][0]]:
        raise Unclear(_HELP)
    prefix=body[:item.start()].rstrip()
    tail=body[item.end():].strip()
    import table77
    plain=table77.layout(prefix,tail)
    table=plain is not None
    if table:
        if not target.lower().endswith('.md') or restricted(prefix):
            raise Unclear(_HELP)
        prefix=plain
    elif tail not in ('','。','.','!','！'):
        raise Unclear(_HELP)
    action=_ZH.search(prefix) or _EN.search(prefix)
    if not action or restricted(prefix):
        raise Unclear(_HELP)
    question=prefix[:action.start()].strip()
    if action[0][0] in '?？':
        question+=action[0][0]
    query=comparison64.parse(question,len(names)) or comparison65.parse(question,len(names))
    if not query:
        raise Unclear(_HELP)
    return (query,table) if with_layout else query
