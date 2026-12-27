"""Recognize a direct, read-only question about literal local text records.

Never search a directory, change the user goal or grant file access. The caller
must independently resolve names inside its permitted workspace and recompile
the request against that exact selection before use.
"""
import re
from attachments57 import _QUOTE, _EXT, _safe, _key
from binding61 import _BARE, NeedSources
from field62 import parse
from request61 import classify, restricted

_END={'“':'”','「':'」','《':'》','"':'"'}
_JOIN=re.compile(r'\s*(?:、|和|与|及|以及|还有|[，,](?:\s*(?:and|和|以及))?|and)\s*',re.I)
_BLOCK=re.compile(
    r'[/\\\n\r]|\.\.|【用户补充】|覆盖|删除|另存|创建|新建|写入|修改|发送|提交|运行|上传|导出|'
    r'例子|例如|只是|假如|假设|例句|示例|如果|不要|勿|禁止|先问|等我|排除|除了|以外|除外|'
    r"\b(?:example|imagine|suppose|illustration|placeholder|wait|permission|except|unless|if|exclude|skip|not|never|instead|don't|do not)\b",re.I)


def _mentions(text):
    """Validate the positions of all file tokens before assigning them roles."""
    spans=[]
    def hide(m):
        if m[0][-1]!=_END[m[0][0]]:
            raise NeedSources()
        spans.append((m.start(),m.end(),m[1]))
        return ' '*(m.end()-m.start())
    masked=_QUOTE.sub(hide,text)
    for m in _BARE.finditer(masked):
        spans.append((m.start(),m.end(),m['name']))
    spans.sort()
    if not spans or len(spans)!=len(re.findall(_EXT,text,re.I)):
        return
    names=[s[2] for s in spans]
    if not all(n.lower().endswith(('.txt','.md')) for n in names):
        return
    if (len(names)>6 or not all(map(_safe,names))
            or len({_key(n) for n in names})!=len(names)):
        raise NeedSources()
    return spans


def _names(text):
    """Get one contiguous list. Never guess the final portion of a spaced name."""
    spans=_mentions(text)
    if not spans or any(not _JOIN.fullmatch(text[a[1]:b[0]]) for a,b in zip(spans,spans[1:])):
        return
    return [s[2] for s in spans],text[:spans[0][0]],text[spans[-1][1]:]


def _question(goal, *, comparing=False):
    """Substitute a file-list reference for parsing only, never for execution."""
    if (type(goal) is not str or not 1<=len(goal)<=480 or not goal.isprintable()
            or _BLOCK.search(goal) or not re.search(_EXT,goal,re.I)
            or classify(goal)!='auto' or restricted(goal)):
        return
    group=_names(goal)
    if not group:
        return
    names,left,right=group
    count=len(names)
    # Keep the filename replacement inside the grammar. It is never submitted.
    # Determine the language from the surrounding clause, not a field name.
    if not re.match(r'[A-Za-z]',left.lstrip()) and re.search(r'[\u3400-\u9fff]',left+right):
        if re.search(r'[a-zA-Z0-9_-]\s*$',left):
            return
        ref='这份文件' if count==1 else '这些文件'
        text=left+ref+right
    else:
        ref='this document' if count==1 else 'these documents'
        if re.search(r'\b(?:the|my|a|an|selected|attached)\s*$',left,re.I):
            return
        if comparing and (re.search(r'\b(?:in|of|for|from|on|across|between)\s+$',left,re.I)
                          or re.fullmatch(r'\s*(?:please )?(?:do|are|check (?:if|whether)|compare)\s+',left,re.I)):
            text=left+'these files'+right
        elif re.search(r'\b(?:in|of|for|from|on)\s+$',left,re.I):
            text=left+ref+right
        elif re.search(r"\b(?:what|who|which) (?:is|are) $",left,re.I) and re.match(r"['’]s\s+",right):
            text=left+ref+right
        else:
            return
    return names,text


def named_fields(goal):
    """Return (ordered literal names, labels) only for a fully parsed question."""
    question=_question(goal)
    if not question:
        return
    names,text=question
    fields=parse(text,len(names))
    if fields:
        return names,fields


def named_comparison(goal):
    question=_question(goal,comparing=True)
    if question:
        from comparison64 import parse as compare, guard
        import comparison65
        names,text=question
        query=compare(text,len(names)) or comparison65.parse(text,len(names))
        if query:
            return names,query
        if len(names)>1:
            comparison65.guard(text)
            guard(text)
    elif (type(goal) is str and len(goal)<=480 and goal.isprintable()
          and not _BLOCK.search(goal) and re.search(_EXT,goal,re.I)
          and classify(goal)=='auto' and not restricted(goal)):
        # Repeated clauses can assign two different labels to different
        # records. Do not collapse those into a one-label lookup.
        spans=_mentions(goal)
        if not spans or len(spans)!=2:
            return
        a,b=spans
        prefix,between,tail=goal[:a[0]],goal[a[1]:b[0]],goal[b[1]:]
        from comparison64 import parse as compare
        first=re.fullmatch(r'(?:do|does) (?:the )?(.+?) (?:in|on|from) ',prefix,re.I)
        second=re.fullmatch(r' match (?:the )?(.+?) (?:in|on|from) ',between,re.I)
        if first and second and re.fullmatch(r'[.?]?',tail):
            left=compare('Does '+first[1]+' match?',2)
            right=compare('Does '+second[1]+' match?',2)
        elif re.fullmatch(r'(?:请)?(?:核对|比较|检查|判断|对比)?',prefix):
            first=re.fullmatch(r'(?:里|中|内)?的(.+?)(?:和|与|及)',between)
            second=re.fullmatch(r'(?:里|中|内)?的(.+?)((?:是否)?(?:相同|一致|一样|相符)吗?[?？。]?)',tail)
            if not first or not second:
                return
            left=compare(first[1]+second[2],2)
            right=compare(second[1]+second[2],2)
        else:
            return
        if (not left or not right or left[1]!=right[1] or
                (left[0]!=right[0] and not (left[0].isascii() and right[0].isascii()
                                           and left[0].lower()==right[0].lower()))):
            raise NeedSources('请确认两个文件中要比较的同一个字段。 / Specify the same field in both records.')
        return [a[2],b[2]],left


def resolve(goal, sources):
    """Bind to an already approved workspace selection, preserving mention order."""
    if not sources or type(goal) is not str or len(goal)>480 or not goal.isprintable() or _BLOCK.search(goal):
        return
    pair=named_fields(goal)
    if pair:
        if sorted(pair[0])!=sorted(sources):
            raise NeedSources()
        return pair
    if not re.search(_EXT,goal,re.I) and classify(goal)=='single':
        if len(sources)!=1:
            raise NeedSources()
        fields=parse(goal,1)
        if fields:
            return list(sources),fields
