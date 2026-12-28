"""Resolve Smart requests before listing a workspace or invoking other tools.

This module never sees a directory. Literal names come from the instruction.
The workflow still has to validate file type, scope, freshness and approvals.
"""
import re

import attachments57
from request61 import classify, restricted


class NeedSources(ValueError):
    def __init__(self, message='请先选择允许读取的原件，再核对问题并发送。 / Select the files you want to use, then review and send.'):
        super().__init__(message)


class EditAgreement(ValueError):
    """A fixable conditional-copy request. No files or permissions are retained."""
    def __init__(self,message,gap=None,*,review_text=None,clarify_span=None):
        self.gap=gap
        self.review_text=review_text
        self.clarify_span=clarify_span
        super().__init__(message)


def picker_event(exc, request):
    """Return only correlation data. No question, local paths or model input."""
    if (not isinstance(exc, (NeedSources,EditAgreement)) or not isinstance(request, dict)
            or request.get('action')!='ask' or request.get('mode','smart')!='smart'
            or 'attachments' in request or request.get('temporary47') or request.get('once48') is not None):
        return {}
    serial=request.get('request61')
    thread=request.get('thread47','')
    if (type(serial) is not int or not 0<serial<2**53 or type(thread) is not str
            or (thread and not re.fullmatch('[a-f0-9]{32}',thread))):
        return {}
    if isinstance(exc,EditAgreement):
        if request.get('reuse59') is not None or request.get('origin47'):return {}
        event=dict(editAgreement=True,request61=serial,thread47=thread)
        if exc.gap in ('target','field','body','equality'):
            event['agreementGap']=exc.gap
        elif (exc.clarify_span and type(request.get('text')) is str
              and request['text'].strip()==getattr(exc,'original_text',None)):
            event['clarifySpan']=exc.clarify_span
        return event
    return dict(pick61=True,request61=serial,thread47=thread)


# A generic question, a long text or two characters matching a file name
# cannot authorize an implicit read. Retain established local data requests.
_LOCAL=re.compile(
    r'工作区|材料|资料|附件|文档|文件|手头|手上|原文|原件|原表|表中|表里|按表|表格|'
    r'本批|这批|这单|这笔|这次|本期|现有数据|实际数据|单据|清单|凭证|流水|台账|明细|'
    r'工单|清册|回执|交接|登记表|对账|账单|订单|排班|报表|日报|周报|便签|库存|'
    r'核对|核算|复核|查阅|据此|^组合核算 |\b(?:workspace|local files?|attached documents?)\b',re.I)
_DIRECT=re.compile(
    r'自主|文件夹|目录|新建|创建|另存|导出|写入|生成文件|精确提取|'
    r'覆盖|删除|清空|发送|外发|上传|提交|下单|付款|支付|运行|执行|下载|替换原|重命名|移除文件|修改原|'
    r'\b(?:run|execute|delete|overwrite|upload|send|submit|rename|create|save|export)\b',re.I)
_READ=re.compile(
    r'读一下|读取|读读|查看|核对|查阅|只看|只读|提取|根据|依据|参考|对比|比较|比对|'
    r'\b(?:read|inspect|check|review|compare|summari[sz]e|extract|according to|based on|from|inside)\b|'
    r'\b(?:what|when|which|where|who|how many|how much)\b[^.!?]{0,100}\b(?:in|of|on|for)\b',re.I)
_NONREAD=re.compile(
    r'另存|生成文件|创建|写入|写成|做成|新建|另建|存成|保存在?|导出|命名|改名|示例|例子|假设|'
    r'文件夹|目录|精确提取|逐行摘录|提取.*(?:原文行|包含.*的行)|(?:打开|使用)(?:记事本|浏览器)|'
    r'\b(?:save|create|write|export|example|sample|suppose|imagine|except|exclude|instead|skip|without)\b',re.I)
_UNCLEAR=re.compile(
    r'(?:不要|不许|勿|别|不能|不用|不必|禁止|无需|不得|先不)(?:再|去|直接|擅自|自动|替我|帮我){0,3}'
    r'(?:读|看|查|打开|用|使用|访问|参考|处理)|排除|跳过|忽略|等我|问我|先确认|'
    r"\b(?:don['’]t|do not|never|not yet|leave out|ignore|ask me|permission|wait for)\b",re.I)
# Unquoted names with spaces are intentionally not guessed from the last word.
_BARE=re.compile(r'(?<![\w./\\-])(?P<name>[A-Za-z0-9_()-][A-Za-z0-9_()-]{0,63}'+
                 attachments57._EXT+r')(?![\w/\\-]|\.\w)',re.I|re.ASCII)
_INTRO=re.compile(r'(?:\b(?:in|of|on|for|from|inside|read|inspect|check|review|compare|summari[sz]e|and|with|versus|vs)'
                  r'(?:\s+(?:the|file|document))?|\b(?:according|refer) to|'
                  r'读取|读一下|查阅|核对|对比|根据|与|和|及|、|,)\s*$',re.I)
_COMPOSE=re.compile(
    r'(?:写|创作|编)(?:一首|一篇|一段|一则|一个|几句)|'
    r'\b(?:write|compose|invent|draft) (?:me )?(?:a |an |some )',re.I)
_GROUND=re.compile(
    r'工作区|依据|根据|参考|结合|从.{0,15}(?:中|里)|读取|查看|原文|核对|'
    r'\b(?:based on|using|with data|according to|from|workspace|local)\b',re.I)


def shortcut_text(text):
    """Hide quoted comparison operands from desktop shortcut detection only.

    The original request still goes to the controller, including every
    unrecognised clause. Apply this to a re-sent suggestion as well.
    """
    if (not isinstance(text,str) or len(text)>1600 or
            text.lower().count('.txt')+text.lower().count('.md')<3):
        return text
    import agreement
    try:spans=agreement.literals(text)
    except agreement.Unclear:return text
    if not 4<=len(spans)<=8:return text
    view=list(text)
    fields=0
    for q in spans:
        ext=re.search(r'\.(?:txt|md)$',q.value,re.I)
        if ext:
            if not re.fullmatch(agreement._STEM,q.value,re.I):return text
        elif re.fullmatch(r'[A-Za-z\u3400-\u9fff][\w -]{0,39}',q.value):fields+=1
        else:return text
        n=ext.start() if ext else len(q.value)
        view[q.start+1:q.start+1+n]='_'*n
    masked=''.join(view)
    return masked if fields==1 and re.search(r'一致|相同|一样|相等|相符|吻合',masked) else text


def check_quoted(text):
    # A complete list of quoted names can look like a picker suffix. Keep
    # unresolved conditions out of both the picker and the ordinary writer.
    if isinstance(text,str) and len(text)<=1600 and text.lower().count('.txt')+text.lower().count('.md')>=2:
        import agreement,assist
        try:agreement.literals(text)
        except agreement.Unclear as exc:
            if not restricted(text) and agreement.possible(text):
                raise EditAgreement(str(exc)) from None
            return
        if assist.candidate(text):
            try:agreement.parse(text)
            except agreement.Unclear:
                hint,gap=agreement.correction(text)
                raise EditAgreement(hint,gap,review_text=text) from None


def _locate_unclear(text):
    """Highlight only a uniquely located, unconsumed clause. Never omit it."""
    if (len(text)>600 or restricted(text) or
            text.lower().count('.txt')+text.lower().count('.md')<2):return
    import agreement
    from journal import SECRET
    from planning import FORBIDDEN
    text=text.strip()
    if SECRET.search(text) or FORBIDDEN.search(text) or not agreement.possible(text):return
    # Some operands bind across adjacent clauses. Do not flag the second
    # half of an already validated pair as a separate missing instruction.
    from project56 import agreement as complete
    if complete(text):return
    from agreement_parts import diagnostic
    evidence=diagnostic(text)
    if evidence:
        gap,unresolved=evidence
        if gap:raise EditAgreement(agreement._MESSAGES[gap],gap)
        if len(unresolved)>1:
            raise EditAgreement(
                '已找到原件、字段、一致条件、新文件名和正文要求。还有多处说明不明确，请检查附加要求。'
                ' / I found the sources, field, condition, new filename and content. Please check the additional requirements.')
        start,end=unresolved[0]
        if text[end-1] in '！？!?':end-=1
        if end-start<=200:
            from assist import inspection
            units=lambda n:len(text[:n].encode('utf-16-le','surrogatepass'))//2
            error=EditAgreement(
                '已找到原件、字段、一致条件、新文件名和正文要求。请只说明标出的这句对任务有什么影响。'
                ' / I found the sources, field, condition, new filename and content. How does the highlighted part affect the task?',
                review_text=text if inspection(text) else None,clarify_span=[units(start),units(end)])
            error.original_text=text
            raise error
    if text.lower().count('.txt')+text.lower().count('.md')<3:return
    try:
        request=agreement._Request()
        for part in agreement._clauses(text):
            try:request.consume(part)
            except agreement.Unclear as exc:
                # The parser normalizes some lists and headings. If there
                # is no exact original span, keep the existing clarification.
                found=[m for m in re.finditer(r'[^，。！？,；;?!\r\n]+',text) if m[0].strip()==part]
                if len(found)!=1 or not 1<=len(part)<=200:return
                start=found[0].start()+found[0][0].index(part)
                units=lambda s:len(s.encode('utf-16-le','surrogatepass'))//2
                a=units(text[:start])
                from assist import inspection
                error=EditAgreement(str(exc),review_text=text if inspection(text) else None,
                                    clarify_span=[a,a+units(part)])
                error.original_text=text
                raise error from None
    except agreement.Unclear:
        return


def _counted_edit(text):
    """A complete source list with a missing role is not a missing attachment.

    This diagnostic can only stop the current turn. Never turn a failed
    selection into an authorization, a model request or a retained binding.
    """
    if not isinstance(text,str) or not 1<=len(text)<=600 or restricted(text):return
    from request61 import _PRIOR, _EXAMPLE, _QUOTED_NAME
    from agreement import correction, _COUNT_MISMATCH, literals, Unclear
    view=_QUOTED_NAME.sub('""',' '.join(text.casefold().split()))
    if _EXAMPLE.search(view) or re.search(r'附件|附档|\b(?:attachment|attached)\b',view):return
    markers=_PRIOR.findall(view)
    if not markers:return
    try:literals(text)
    except Unclear:return
    if not all(re.fullmatch(r'这(?:[两二三四五六2-6](?:份|个文件|个文档)|些文件|些材料)',m)
               for m in markers):
        # Keep the picker for genuine history and ambiguous selections.
        # A proven reference plus one missing detail can only open the
        # original editor. This branch never creates a model review offer.
        from agreement import _collect
        from request61 import local_markers
        try:
            bound=_collect(text)
            if not bound.references or len(bound.gaps())!=1:return
        except Unclear:return
        rest=local_markers(text,bound)
        if rest is None or not all(re.fullmatch(r'这[两二三四五六2-6](?:份|个文件|个文档)',m) for m in rest):
            return
        hint,gap=correction(text)
        if gap:raise EditAgreement(hint,gap)
        return
    hint,gap=correction(text)
    if gap or hint==_COUNT_MISMATCH:raise EditAgreement(hint,gap)
    from agreement_parts import diagnostic
    if evidence:=diagnostic(text):
        # A local explanation can replace a redundant picker, never a
        # refusal to use the assistant or a restriction on processing.
        from agreement import _BLOCK
        if not any(_BLOCK.search(text[i:j]) for i,j in evidence[1]):
            _locate_unclear(text)
    if any(m.startswith('这些') for m in markers):
        from agreement_parts import frame
        evidence=frame(text)
        if evidence and evidence.unresolved and 'same-inputs' in evidence.request.seen:
            _locate_unclear(text)
        return
    # A fully quoted set plus a count can have an unrelated unresolved
    # clause. Point to that clause instead of asking for the same files.
    # inspection() supplies evidence only. This branch cannot return a plan.
    from assist import inspection
    evidence=inspection(text)
    if evidence and all(int(m[1].translate(str.maketrans('两二三四五六','223456')))
                        ==len(evidence['sources']) for m in markers):
        _locate_unclear(text)


DEFAULT_BODY = '\n正文只写一次原值。'
BODY_NOTE = 'auto 正文未指定，计划默认只写一次原值'


def smart_plan(text, request):
    """Resolve a presentation choice, never a missing operand or permission.

    The desktop dispatcher, history preflight and controller see the same
    plan. Keep the submitted text in history and bind the expanded plan to
    the normal approval ticket. Preview and contextual turns stay literal.
    """
    if (not isinstance(text,str) or len(text)>600 or request.get('action')!='ask'
            or request.get('mode','smart')!='smart' or request.get('preview',False) is not False
            or 'attachments' in request or 'reuse59' in request or request.get('temporary47')
            or request.get('once48') is not None or request.get('origin47')
            or '新建' not in text or len(re.findall(r'\.(?:txt|md)',text,re.I))<3
            or restricted(text)):
        return text
    import agreement,project56,qwen
    from journal import SECRET
    from planning import FORBIDDEN
    if (qwen.profile.get('mode') not in ('gguf','builtin') or SECRET.search(text) or FORBIDDEN.search(text)
            or re.search(r'正文|内容|格式|换行|标题|空格|引号|字段名|写|审批|许可|等我|先别|只读|示例|例如|假设',text)):
        return text
    from agreement_parts import creation_view
    # Check the ordinary one-line grammar too. Only the original message
    # plus the disclosed body choice can become a plan below.
    view=creation_view(text)
    if view!=text and (request.get('git47') is not None or 'queued97' in request or 'after97' in request):
        return text
    try:
        parsed=agreement._collect(view)
        # A bare noun can include a second requirement ("编号加上日期").
        # Default the format only for independently delimited operands.
        quoted=[span.value for span in agreement.literals(text)]
        if (parsed.gaps()!=['body'] or 'conditional-action' not in parsed.seen
                or sorted(quoted)!=sorted([*parsed.names,parsed.label,parsed.target])
                or parsed.seen.intersection(('wait','pending','defer','body-instruction'))
                or 'linked-create' not in parsed.seen and not any((m:=agreement._DEST.fullmatch(part)) and m['verb']=='新建'
                           and agreement._THEN.search(m['before'].strip())
                           for part in agreement._clauses(view))):
            return text
    except agreement.Unclear:
        return text
    plan=text+DEFAULT_BODY
    spec=project56.agreement(plan)
    if (spec and spec['sources']==parsed.names and spec['target']==parsed.target
            and spec['fields']==[parsed.label] and classify(plan)=='auto'):
        return plan
    return text


def initial(text, *, dispatch=False, clarify=False):
    """Return the route and any original picker payload, before device dispatch."""
    if isinstance(text,str) and re.search(r'〔填写(?:字段名|新文件名)〕',text):
        raise EditAgreement('请先替换草稿里的占位文字。 / Replace the draft placeholders first.')
    check_quoted(text)
    route=classify(text)
    if route=='chat':
        return route,None
    if route=='pick':
        # The desktop preflight can stop a request before Controller.perform.
        # Preserve the same no-access edit event at both entry points.
        if dispatch or clarify:_counted_edit(text)
        raise NeedSources()
    # The interactive controller opts into the local privacy checks and
    # model review. Text-only routing has no desktop dependencies.
    if clarify and route=='auto' and isinstance(text,str):
        _locate_unclear(text)
    if route=='auto' and len(re.findall(attachments57._EXT,text,re.I))==1:
        from report66 import requested
        if requested(text):
            raise NeedSources()
    if route=='auto' and not re.search(attachments57._EXT,text,re.I):
        from comparison64 import parse as compare
        import comparison65
        from lookup58 import Unclear
        try:
            if compare(text,1) or comparison65.parse(text,1):
                raise NeedSources()
        except Unclear as exc:
            raise NeedSources() from exc
    # A quoted attachment suffix is the older version of an explicit selection.
    try:
        recovered=attachments57.from_picker_text(text)
        if recovered:
            return 'attached',recovered
        from request61 import access_view
        attachments57.guard_legacy(access_view(text))
    except NeedSources:
        raise
    except ValueError as exc:
        raise NeedSources(str(exc)) from exc
    if route=='auto' and not (_DIRECT.search(text) or re.search(attachments57._EXT,text,re.I)):
        if _COMPOSE.search(text) and not _GROUND.search(text):
            return 'chat',None
        if not dispatch and not _LOCAL.search(text):
            return 'chat',None
    return route,None


def direct_inputs(text):
    """Parse only positive, literal read references without any creation request."""
    if not re.search(attachments57._EXT,text,re.I) or re.search(r'[/\\]|\.\.',text):
        return None
    if _NONREAD.search(text) or _UNCLEAR.search(text) or restricted(text):
        return None
    from named63 import named_fields, named_comparison
    request=named_comparison(text) or named_fields(text)
    if request:
        return request[0],[],_BARE.sub('〔指定来源〕',attachments57._QUOTE.sub('〔指定来源〕',text))
    found=[]
    def quoted(match):
        name=match[1]
        if match[0][-1]!={'“':'”','「':'」','《':'》','"':'"'}[match[0][0]]:
            raise NeedSources()
        found.append((match.start(),name))
        return '〔'+' '*(len(match[0])-2)+'〕'
    masked=attachments57._QUOTE.sub(quoted,text)
    if not _READ.search(masked) and not re.search(r'〔\s*〕(?:中|里|内|上)(?:的|有|记录|写)',masked):
        return None
    for match in _BARE.finditer(masked):
        prefix=masked[:match.start()].rstrip()
        if prefix and not _INTRO.search(prefix):
            raise NeedSources()
        found.append((match.start(),match['name']))
    if not found or len(found)!=len(re.findall(attachments57._EXT,text,re.I)):
        return None
    names=[name for _,name in sorted(found)]
    if (len(names)>6 or not all(map(attachments57._safe,names))
            or len(set(map(attachments57._key,names)))!=len(names)):
        raise NeedSources()
    return names,[],_BARE.sub('〔指定来源〕',masked)
