"""A short, single-use request for the user to supply text, never an authorization."""
from dataclasses import dataclass
import re
import time

from agent import require
import allow70
import filename71
import missing82
import supply69


class NeedText(ValueError):
    """Execution stopped. The prompt has already been added to the conversation."""


class NeedName(ValueError):
    """Report the name collision after saving the follow-up in this chat."""


@dataclass(frozen=True)
class Pending:
    chat: str
    seq: int
    target: str
    ask: str
    reply: str
    until: float


@dataclass(frozen=True)
class PendingName(Pending):
    """The user supplied the text but the requested filename was occupied."""


@dataclass(frozen=True)
class PendingLiteral(PendingName):
    """Exact quoted text, with only the required filename suffix in target."""


@dataclass(frozen=True)
class PendingReport(PendingName):
    """The refused request refers to one already verified comparison."""
    binding: str


@dataclass(frozen=True)
class PendingSelection(PendingName):
    """A comparison with selected inputs and no destination yet."""
    inputs: tuple
    binding: str


NEW_REQUEST = ('本次没有保存。请把正文和新文件名一起发来，例如「新建“便签.txt”，内容为“灯塔 007”」。'
               ' / Nothing saved. Send a complete request, e.g. Create "Note.txt" containing "Beacon 007".')
NO_LINK = ('补正文时请勿附加来源、任务或代码。 / Send just the text without sources, tasks or code.')
CANCELLED = '已取消这次保存，没有新建文件。 / Save cancelled. No file was created.'
NEW_NAME = ('新文件名未生效。请重新提交原文和新文件名。'
            ' / No change made. Submit the original text and a new filename again.')


def _ask_literal_name(archive,c,m,updated,parsed):
    """Persist the question in the current chat, without submitting a workflow."""
    require(str(c.w.root)==archive.root and allow70.ask(m)=='askName',NO_LINK)
    raw=m['text']
    suffix,body=parsed
    # Check that the writer can reproduce the body before inviting a reply.
    supply69.compose('A'+suffix,body)
    if re.match('[a-z]',raw.strip(),re.I):
        reply=(f'What new {suffix} filename should I use? Within five minutes reply here with '
               f'New filename: "Note{suffix}". I will show the exact text for approval. '
               'To stop, reply “Cancel this save.”')
    else:
        reply=(f'请为这段原文指定新的 {suffix} 文件名。五分钟内在这里回复「新文件名是“便签{suffix}”。」。'
               '我会先预览原文，等你批准后再新建。也可回复「取消保存」。')
    archive.private=[]
    sid=archive.append(m['thread47'],raw,reply=reply)
    view=archive.view(c.w,sid)
    archive.pending69=PendingLiteral(sid,view['turns'][-1]['seq'],suffix,raw,reply,time.monotonic()+300)
    try:
        updated(dict(view,retry71=True,missing82=suffix))
    except Exception:
        archive.pending69=None
        raise
    return True


def offer_name(archive,c,m,updated):
    """Only after a validated literal creation failed on a regular file."""
    import inline68
    archive.pending69=None
    require(str(c.w.root)==archive.root and allow70.ask(m)=='literal',NO_LINK)
    raw=m['text']
    target,_=inline68.request(m)
    if re.match('[a-z]',raw.strip(),re.I):
        reply=(f'“{target}” already exists. I left it unchanged. Within five minutes, reply here with '
               'New filename: "Another.md". I will preview the same text for approval. '
               'To stop, reply “Cancel this save.”')
    else:
        reply=(f'「{target}」已存在，原文件没有改动。请在五分钟内回复新文件名，例如「新文件名是“另一个.txt”。」。'
               '我会保留这次提供的正文，重新预览，等你批准。也可回复「取消保存」。')
    archive.private=[]
    sid=archive.append(m['thread47'],raw,reply=reply)
    view=archive.view(c.w,sid)
    last=view['turns'][-1]
    archive.pending69=PendingName(sid,last['seq'],target,raw,reply,time.monotonic()+300)
    try:
        updated(dict(view,retry71=True))
    except Exception:
        archive.pending69=None
        raise
    raise NeedName('已有同名文件，未写入。请在当前对话提供新文件名。'
                   ' / File already exists. Nothing was written. Supply a new filename in this chat.')


def offer_report(archive, w, m, updated, target, turn, parent, marks, lineage=None):
    """Called only after replay67 verifies the comparison and the occupied path."""
    import replay67
    import report_retry75
    archive.pending69=None
    sid, raw=m['thread47'], m['text']
    reply=report_retry75.prompt(raw)
    archive.private=[]
    archive.append(sid,raw,reply=reply)
    original,_,conflict=replay67._pair(archive.db,w.root,sid,pending=True)
    require(dict(original)==dict(turn) and conflict['ask']==raw and conflict['reply']==reply,
            report_retry75.INVALID)
    binding=replay67._digest(parent,marks,turn,raw,conflict,lineage)
    archive.pending69=PendingReport(sid,conflict['seq'],target,raw,reply,time.monotonic()+300,binding)
    try:
        updated(dict(archive.view(w,sid),retry71=True,retry75=True))
    except Exception:
        archive.pending69=None
        raise
    raise NeedName('报告名已占用，未写入。请在原对话提供新文件名。'
                   ' / Report already exists. Nothing written. Supply a new filename in this chat.')


def _report_name(archive,c,m,prior,focus,updated):
    import replay67
    import report_retry75
    raw,sid=m['text'],m.get('thread47')
    require(str(c.w.root)==archive.root and time.monotonic()<prior.until and sid==prior.chat,
            report_retry75.INVALID)
    if supply69.cancel(raw.strip()):
        return _new_name(archive,c,m,prior,focus,updated)
    # Validate the actual envelope for both a complete save and a name-only reply.
    allow70.envelope(m)
    name=report_retry75.replacement(prior.ask,prior.reply,raw)
    archive.private=[]
    job,names=replay67.submit(archive,c.w,m,raw,name,retry=prior)
    archive.append(sid,raw,job=job,files=names)
    focus(job)
    updated(archive.view(c.w,sid))
    return True


def _new_name(archive,c,m,prior,focus,updated):
    import inline68
    sid=m.get('thread47')
    require(isinstance(prior,PendingName) and prior.chat==sid and str(c.w.root)==archive.root
            and time.monotonic()<prior.until,NEW_NAME)
    kind=allow70.ask(m,naming=True)
    require(kind in ('filename','cancel'),NEW_NAME)
    archive.chat(sid)
    row=archive.db.execute('SELECT seq,ask,reply,job,files FROM turns WHERE chat=? ORDER BY seq DESC LIMIT 1',
                           (sid,)).fetchone()
    require(row and tuple(row)==(prior.seq,prior.ask,prior.reply,None,'[]'),NEW_NAME)
    archive.private=[]
    raw=m['text']
    if kind=='cancel':
        archive.append(sid,raw,reply=CANCELLED)
    else:
        # The previous turn contains user data, never a reference to a file.
        # Check it against both the in-memory prompt and the literal parser.
        name=filename71.parse(raw)
        if isinstance(prior,PendingLiteral):
            parsed=missing82.parse(row['ask'])
            require(parsed and parsed[0]==prior.target and name and name.lower().endswith(prior.target),NEW_NAME)
            body=parsed[1]
        else:
            original=inline68.plan(prior.ask)[0]
            require(original['path']==prior.target and name and name.casefold()!=prior.target.casefold(),NEW_NAME)
            body=original['literal68']
        goal=supply69.compose(name,body)
        job=c.w.submit(goal,literal=True)
        archive.append(sid,raw,job=job)
        focus(job)
    updated(archive.view(c.w,sid))
    return True


def prompt(target, question):
    if re.match('[a-z]', question.strip(), re.I):
        return (f'What exact text should I save in “{target}”? Within five minutes, reply here with The text is "your text". '
                'I will show a preview for approval. I won’t copy earlier messages or open other files.')
    return (f'要在「{target}」里写入什么？请在五分钟内直接回复「正文是“要保存的文字”」，我会先展示全文供你确认。'
            '我不会自行复制上文或读取其他文件。')


def _filename_reply(m, prior):
    """Keep the reply marker unless a fresh, complete comparison owns the name."""
    raw=m.get('text')
    if not filename71.labelled(raw):
        return False
    if prior is not None or m.get('thread47')!='':
        return True
    try:
        allow70.envelope(m)
    except ValueError:
        return True
    # Test the original request, never an inferred body or a reordered draft.
    # Success only defers to the usual Smart preflight and approval path.
    from request61 import restricted
    from save67 import _HISTORY
    from project56 import agreement
    return bool(_HISTORY.search(raw) or restricted(raw) or not agreement(raw))


def route(m, archive):
    """Classify before visual and workspace routing. Never take a destination from the UI."""
    if m.get('action')!='ask' or m.get('mode','smart')!='smart':
        return False
    q=m['text']
    prior=archive.pending69 if archive is not None else None
    return bool(_filename_reply(m,prior) or supply69.labelled(q) or supply69.target(q) or missing82.parse(q) or
                (prior and prior.chat==m.get('thread47')))


def discard_name(archive):
    """Invalid or diverted requests must not leave a rename reply active."""
    if archive is not None:
        with archive.lock:
            if isinstance(archive.pending69,PendingName):
                archive.pending69=None


def _selection(archive,c,m,prior,focus,updated):
    import named_report78
    kind=allow70.ask(m,naming=True)
    require(kind in ('filename','cancel') and time.monotonic()<prior.until, named_report78.STALE)
    raw=m['text']
    job=named_report78.respond(archive,c.w,prior,raw,kind=='cancel')
    archive.private=[]
    if job is None:
        archive.append(prior.chat,raw,reply=CANCELLED)
    else:
        archive.append(prior.chat,raw,job=job,files=list(dict(prior.inputs)))
        focus(job)
    updated(archive.view(c.w,prior.chat))
    return True


def _offer_selection(archive,c,m,updated):
    import naming78
    names=m['attachments']
    if type(names) is not list or not 2<=len(names)<=6 or not all(type(n) is str for n in names):
        return False
    raw=m['text']
    offer=naming78.prompt(raw,names)
    if not offer:
        return False
    import named_report78
    allow70.envelope({k:v for k,v in m.items() if k!='attachments'})
    reply,table=offer
    sid,seq,inputs,binding=named_report78.offer(archive,c.w,m['thread47'],raw,names,reply)
    archive.pending69=PendingSelection(sid,seq,'',raw,reply,time.monotonic()+300,inputs,binding)
    try:
        updated(dict(archive.view(c.w,sid),retry71=True,naming78=dict(names=list(names),table=table)))
    except Exception:
        archive.pending69=None
        raise
    raise NeedName('请为核对报告提供新文件名。 / Supply a new filename for the comparison report.')


def dispatch(archive,c,m,focus,updated):
    """Called under the archive lock. Consume the slot even if validation later fails."""
    prior,archive.pending69=archive.pending69,None
    if m.get('mode','smart')=='smart':
        parsed=missing82.parse(m.get('text'))
        if parsed is not None:
            require(not prior or prior.chat!=m.get('thread47'),NEW_NAME)
            return _ask_literal_name(archive,c,m,updated,parsed)
    if isinstance(prior,PendingSelection) and prior.chat==m.get('thread47') and 'attachments' not in m:
        return _selection(archive,c,m,prior,focus,updated)
    if 'attachments' in m and m.get('mode')=='smart' and not filename71.labelled(m.get('text')):
        if _offer_selection(archive,c,m,updated):
            return True
    if isinstance(prior,PendingReport) and prior.chat==m.get('thread47') and m.get('mode','smart')=='smart':
        if 'attachments' in m:
            require(not filename71.labelled(m.get('text')),NEW_NAME)
            return False
        return _report_name(archive,c,m,prior,focus,updated)
    if _filename_reply(m,prior):
        return _new_name(archive,c,m,prior,focus,updated)
    if m.get('mode','smart')!='smart':
        return False
    sid=m.get('thread47','')
    raw=m['text']
    q=raw.strip()
    target=supply69.target(q)
    supplied=supply69.labelled(raw)
    here=prior is not None and prior.chat==sid
    if here and isinstance(prior,PendingName):
        if supply69.cancel(q):
            return _new_name(archive,c,m,prior,focus,updated)
        if not target:
            import inline68
            if inline68.request(m):
                return False
            raise ValueError(NEW_NAME)
    if not (target or supplied or here):
        return False
    if not target and not supplied and here and not supply69.cancel(q):
        # Pasted, unmarked prose is not a prompt for a model. Only an independently
        # complete literal command or an explicitly sourced task can replace the request.
        import inline68
        if 'attachments' in m or inline68.request(m):
            return False
        raise ValueError(NEW_REQUEST)
    require(str(c.w.root)==archive.root and m.get('action')=='ask' and 'attachments' not in m and
            'reuse59' not in m and m.get('once48') is None and not m.get('temporary47') and
            m.get('git47') is None and not m.get('origin47'),NO_LINK)
    archive.private=[]
    if target:
        reply=prompt(target,q)
        sid=archive.append(sid,raw,reply=reply)
        view=archive.view(c.w,sid)
        last=view['turns'][-1]
        archive.pending69=Pending(sid,last['seq'],target,raw,reply,time.monotonic()+300)
        try:
            updated(view)
        except Exception:
            archive.pending69=None
            raise
        raise NeedText(reply)
    if here and supply69.cancel(q):
        archive.append(sid,raw,reply=CANCELLED)
        updated(archive.view(c.w,sid))
        return True
    require(here and time.monotonic()<prior.until,NEW_REQUEST)
    archive.chat(sid)
    row=archive.db.execute('SELECT seq,ask,reply,job,files FROM turns WHERE chat=? ORDER BY seq DESC LIMIT 1',
                           (sid,)).fetchone()
    require(row and tuple(row)==(prior.seq,prior.ask,prior.reply,None,'[]')
            and supply69.target(row['ask'].strip())==prior.target,NEW_REQUEST)
    body=supply69.supply(raw)
    require(body is not None,NEW_REQUEST)
    # A fresh job contains the entire proposed text. The usual ticket, exclusive
    # creation and readback still apply, even when preview was disabled in the UI.
    goal=supply69.compose(prior.target,body)
    job=c.w.submit(goal,literal=True)
    archive.append(sid,raw,job=job)
    focus(job)
    updated(archive.view(c.w,sid))
    return True
