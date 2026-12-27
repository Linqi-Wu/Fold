"""Bind one create-only report to a verified comparison in the same chat.

Keep the transcript in Archive. Only the prior job ID and a digest of the
evidence and instructions travel with the new approval ticket. A name
collision permits exactly one additional, authenticated prompt.
"""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from agent import require, safe, validate
from attachments57 import bind
from panels47 import _project56, sources
from project56 import compile_request
import filename71
import save67
import report_retry75
import reuse76

STALE = ('上轮核对记录已变化或不可用。请在当前对话重新选择原件并核对。 '
         '/ Select the originals and compare them again in this chat.')
INVALID = ('请在原对话核对后直接说明新文件名，不要另选附件。 '
           '/ After comparing in this chat, name a new report without attaching files.')


def _digest(parent, marks, turn, instruction, conflict=None, lineage=None):
    data = [parent, marks, dict(turn), instruction]
    if conflict is not None:
        data.append(dict(conflict))
    if lineage is not None:
        data.append({'reuse76': lineage})
    return sha256(json.dumps(data, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=False).encode()).hexdigest()


def _pair(db, root, sid, report=None, *, pending=False, through=None):
    # A pending write must be the latest request. A historical check stops
    # at the exact saved turn. Only one bound conflict may sit in between.
    rows = db.execute("""SELECT t.* FROM turns t JOIN chats c ON c.id=t.chat
        WHERE c.root=? AND t.chat=? AND (? IS NULL OR t.seq<=?)
        ORDER BY t.seq DESC LIMIT 3""", (str(root), sid, through, through)).fetchall()
    if through is None:
        require(not db.execute('SELECT 1 FROM pause48 WHERE chat=?', (sid,)).fetchone(), STALE)
    else:
        require(report and rows and rows[0]['seq']==through, STALE)
    save = rows.pop(0) if report is not None and rows else None
    require(rows and (report is None or save and save['job']==report), STALE)
    conflict = None
    if pending or (save and rows[0]['job'] is None):
        conflict = rows.pop(0)
        require(rows and conflict['job'] is None and conflict['files']=='[]'
                and conflict['reply']==report_retry75.prompt(conflict['ask']), STALE)
    for row in (rows[0], conflict, save):
        if row is None:
            continue
        if through is None or conflict is not None:
            require(not db.execute('SELECT 1 FROM omit48 WHERE seq=?', (row['seq'],)).fetchone(), STALE)
        if row is not conflict:
            require(row['job'] and not row['reply']
                    and db.execute('SELECT count(*) FROM turns WHERE job=?', (row['job'],)).fetchone()[0]==1,
                    STALE)
    return rows[0], save, conflict


def _lineage(db, w, parent, marks, turn):
    """Replay the original selection from stored evidence, never reopen removed files."""
    stage = parent['steps'][-2]
    if 'reuse59' not in stage:
        return None
    row = db.execute("""SELECT * FROM turns WHERE chat=? AND seq<?
                       ORDER BY seq DESC LIMIT 1""", (turn['chat'], turn['seq'])).fetchone()
    require(row and row['job'] == stage['reuse59']
            and db.execute('SELECT count(*) FROM turns WHERE job=?', (row['job'],)).fetchone()[0] == 1
            and not db.execute('SELECT 1 FROM omit48 WHERE seq IN (?,?)',
                               (row['seq'], turn['seq'])).fetchone(), STALE)
    first = w.job(row['job'])
    original = w.milestones(first['id'])
    info = reuse76.link(first, row, parent, turn)
    require(list(_project56(first, original, w)) == json.loads(row['files'])
            and list(_project56(parent, marks, w)) == json.loads(turn['files']), STALE)
    snapshots = {s['path']: original[i]['result'] for i, s in enumerate(first['steps'][:-2], 1)}
    require(all(snapshots[s['path']] == marks[i]['result']
                for i, s in enumerate(parent['steps'][:-2], 1)), STALE)
    return dict(info=info, turn=dict(row), job=first, marks=original)


def _plan(turn, parent, target):
    steps = parent['steps']
    require(parent['id']==turn['job'] and parent['status']=='done' and len(steps)>=4
            and steps[-2]['op']=='reason' and steps[-2]['output']==''
            and not any('fromJob67' in s or 'receipt67' in s or
                        ('reuse59' in s and i != len(steps)-2) for i,s in enumerate(steps)), STALE)
    spec = steps[-2].get('project56') or {}
    require(spec.get('compare64') or spec.get('compare65'), STALE)
    names = spec['sources']
    require(json.loads(turn['files'])==names and set(names)==set(parent['sources'])
            and bind(turn['ask'], names)==(parent['goal'], ''), STALE)
    # Compose only from the approved literal comparison. Its parser must
    # reproduce the exact projection, including language, fields and row order.
    question = turn['ask'].rstrip('。.!！ ')
    if (spec.get('compare64') or spec.get('compare65'))=='en':
        instruction = question + ('' if question.endswith('?') else ',') + ' Save the result as “'+target+'”.'
    else:
        instruction = question + ('' if question.endswith(('?', '？')) else '，') + '将结果保存为“'+target+'”。'
    goal, dest = bind(instruction, names)
    require(dest==target and compile_request(goal, sorted(names), target)==dict(spec, report66=True), STALE)
    return goal, names


def submit(a, w, m, instruction, target, *, updated=None, retry=None):
    """Called under the archive lock. Never use client-supplied history or text as report content."""
    sid = m.get('thread47')
    origin = m.get('origin47', 0)
    require(w.center and str(w.root)==a.root and sid and m.get('action')=='ask'
            and m.get('mode', 'smart')=='smart' and not m.get('temporary47')
            and m.get('once48') is None and m.get('git47') is None and type(origin) is int
            and 'attachments' not in m and 'reuse59' not in m and 'fromJob67' not in m
            and a.path.resolve()==(w.journal.directory/'conversations47.sqlite3').resolve(), INVALID)
    a.chat(sid)
    try:
        turn, _, conflict = _pair(a.db, w.root, sid, pending=retry is not None)
        require(origin in (0, turn['job']), STALE)
        parent = w.job(turn['job'])
        goal, names = _plan(turn, parent, target)
        marks = w.milestones(parent['id'])
        lineage = _lineage(a.db, w, parent, marks, turn)
        if retry is not None:
            require(retry.seq==conflict['seq'] and retry.chat==sid
                    and retry.binding==_digest(parent, marks, turn, retry.ask, conflict, lineage)
                    and report_retry75.replacement(conflict['ask'],conflict['reply'],instruction)==target, STALE)
        refs = sources(parent['steps'], marks, parent, w)
        require(a._reuse59(sid, turn, turn['files'], parent, refs), STALE)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, sqlite3.Error):
        raise ValueError(STALE) from None
    # Recheck the literal bytes and cached read payloads only after proving
    # which previous selection and which response are being requested.
    w.check(parent, marks)
    path = safe(w.root, target)
    if path.exists():
        require(retry is None and updated is not None and path.is_file()
                and all(report_retry75.distinct(name, target) for name in names), report_retry75.INVALID)
        import pending69
        pending69.offer_report(a, w, m, updated, target, turn, parent, marks, lineage)
    link = (parent['id'], _digest(parent, marks, turn, instruction, conflict, lineage), parent['sources'])
    job = w.submit(goal, workspace=(sorted(names), target), comparison=link)
    return job, names


def verify(w, job, stage, marks, *, historical=False):
    """At decision, resume and commit, replay the same binding after any restart."""
    path = w.journal.directory/'conversations47.sqlite3'
    for suffix in ('', '-journal', '-wal', '-shm'):
        validate(path.with_name(path.name+suffix))
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute('BEGIN')
            row = db.execute('SELECT chat,seq FROM turns WHERE job=?', (job['id'],)).fetchone()
            require(row, STALE)
            turn, save, conflict = _pair(db, w.root, row[0], job['id'], through=row[1] if historical else None)
            return verify_pair(w, job, stage, marks, turn, save, conflict, db=db)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, sqlite3.Error):
        raise ValueError(STALE) from None


def verify_pair(w, job, stage, marks, turn, save, conflict=None, *, db):
    """Replay a comparison and its save request from stored evidence only.

    For a pending write the caller must require the latest turns. For a
    read-only recheck it must locate the original sequence in that chat.
    """
    parent = w.job(stage['fromJob67'])
    previous = w.milestones(parent['id'])
    lineage = _lineage(db, w, parent, previous, turn)
    require(turn['job']==parent['id'] < job['id'] and parent['sources']==job['sources']
            and stage['receipt67']==_digest(parent, previous, turn, save['ask'], conflict, lineage), STALE)
    target = (save67.parse(save['ask']) if conflict is None else
              report_retry75.replacement(conflict['ask'],conflict['reply'],save['ask']))
    require(target==stage['output'], STALE)
    goal, names = _plan(turn, parent, stage['output'])
    require(goal==job['goal'] and json.loads(save['files'])==names, STALE)
    # Compare both the exact text and the original physical line numbers.
    reviewed = marks.get(len(names)+1)
    if reviewed:
        original = previous[len(names)+1]['result']
        current = reviewed['result']
        require(current['content']==original['content']==previous[len(names)+2]['result']['answer']
                and current['proof56']==original['proof56'], STALE)
    return parent, previous, lineage['info'] if lineage else None


def reuse_card(w, job, stage, marks):
    """Only display verified counts. A missing card never permits writing."""
    try:
        if 'reuse59' in w.job(stage['fromJob67'])['steps'][-2]:
            return verify(w, job, stage, marks, historical=True)[2]
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, sqlite3.Error, OSError):
        return None


def retry_sequence(w, db, sid, item):
    """Non-authorizing display hint. Replay the journal without opening any source."""
    try:
        if not (filename71.labelled(item['ask']) or save67.parse(item['ask'])):
            return
        turn, save, conflict = _pair(db, w.root, sid, item['job'], through=item['seq'])
        if conflict is None:
            return
        job = w.job(item['job'])
        stage = job['steps'][-3]
        if 'fromJob67' not in stage:
            return
        verify_pair(w, job, stage, w.milestones(job['id']), turn, save, conflict, db=db)
        return conflict['seq']
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, sqlite3.Error):
        return
