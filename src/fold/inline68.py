"""Create one explicitly supplied text body. No source lookup, drafting or UI automation."""
from hashlib import sha256
import re

import approvals
from agent import require, safe
from journal import SECRET
from planning import valid_goal
import literal68


class Occupied(ValueError):
    """The fully validated literal request targets an existing ordinary file."""


CHANGED = '正文、目标或审批已变化，请重新发起。 / Text, destination or approval changed. Start again.'
SCOPE = ('只提供正文和一个新文件名，请勿同时附加来源。 '
         '/ Provide text and one new filename without attaching any sources.')


def request(m):
    if m.get('mode', 'smart')!='smart':
        return
    # The caller validates length and control characters. Never trim a
    # literal body after a colon, even when the UI sends a trailing LF.
    try:
        literal = literal68.parse(m['text'])
    except ValueError:
        # A quoted field before the list of sources may resemble an inline
        # body. An unresolved condition can only produce an edit prompt.
        if 'attachments' not in m and type(m.get('text')) is str:
            import binding61,project56
            from agreement import literals, Unclear
            try:quoted=literals(m['text'])
            except Unclear:quoted=[]
            # A preposed field followed by an explicit comparison verb is
            # not the quoted body of a single-file literal. Keep the exact
            # literal parser first and do not reinterpret pasted material.
            if quoted and project56._field(quoted[0].value):
                import permissions32,language33
                if (permissions32.handles(m)
                        and language33.preposed_field(m['text'],quoted[0])):
                    return None
            if len(quoted)>=3 and (spec:=project56.agreement(m['text'].strip())):
                # A bare field is possible. Check the literal identities
                # instead of relying on a fourth pair of quotation marks.
                names=[item.value for item in quoted]
                if len(names)>=4 or sorted(names)==sorted([*spec['sources'],spec['target']]):
                    return None
            binding61.check_quoted(m['text'].strip())
        raise
    if not literal:
        return
    require(m.get('action')=='ask' and 'attachments' not in m and 'reuse59' not in m and
            m.get('once48') is None and not m.get('temporary47') and m.get('git47') is None, SCOPE)
    return literal


def plan(goal):
    valid_goal(goal)
    literal = literal68.parse(goal)
    require(literal and not SECRET.search(goal), '请检查正文和文件名，勿包含敏感信息。 / Check for sensitive content.')
    name, text = literal
    require(isinstance(text,str) and text.strip() and len(text.encode())<=16384
            and not re.search(r'[\x00-\x08\x0b-\x1f\ufeff]', text), SCOPE)
    return [dict(op='create', path=name, purpose='按批准的正文新建并回读', literal68=text),
            dict(op='answer', path='', purpose='核对文件与原文')]


def validate(w, job, marks, reviewing=False):
    """The goal is also covered by the ticket. Re-parse after restarts."""
    steps = plan(job['goal'])
    require(not job['sources'] and job['steps']==steps, CHANGED)
    review = w.db.execute('SELECT ticket,decision,decided FROM center_reviews WHERE job=?',
                          (job['id'],)).fetchone()
    require(review and review[0]==approvals.ticket(job) and
            (review[1]=='pending' if reviewing else review[1]=='approved' and review[2]), CHANGED)
    body = steps[0]['literal68']
    if 1 in marks:
        saved = marks[1]
        require(saved['hash']==sha256(body.encode()).hexdigest()
                and (saved['state']=='intent' or
                     saved['state']=='done' and saved['result']=={'text':body}), CHANGED)
    require(set(marks) in (set(),{1},{1,2}), CHANGED)


def commit(w, job, p, data):
    """Last check immediately before exclusive creation, including the persisted draft."""
    current = w.job(job['id'])
    require(current['status']=='running' and not current['pause']
            and all(current[k]==job[k] for k in ('goal','sources','steps')), CHANGED)
    marks = w.milestones(job['id'])
    validate(w,current,marks)
    step = current['steps'][0]
    require(set(marks)=={1} and marks[1]['state']=='intent'
            and data==step['literal68'].encode() and p==safe(w.root,step['path']) and not p.exists(),
            '目标已占用或暂存正文已变，未写入。 / Destination exists or staged text changed. No write.')
