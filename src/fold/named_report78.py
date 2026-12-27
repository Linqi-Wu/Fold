"""Reserve no filename and no permissions while a comparison lacks a destination."""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
import stat

from agent import require, safe, validate
from journal import SECRET
from planning import digest
import binding61
import naming78

STALE = ('本次没有保存。请重新选择原件，说明核对要求和新文件名。'
         ' / Nothing saved. Select the originals again and specify the comparison and a new filename.')


def _link(first, hashes, answer=None):
    data = json.dumps([dict(first), hashes, answer], sort_keys=True, separators=(',', ':'))
    return sha256(data.encode('utf-8')).hexdigest()


def _turns(db, root, sid, job=None, through=None):
    rows = db.execute("""SELECT t.* FROM turns t JOIN chats c ON c.id=t.chat
        WHERE c.root=? AND t.chat=? AND (? IS NULL OR t.seq<=?)
        ORDER BY t.seq DESC LIMIT 2""", (str(root), sid, through, through)).fetchall()
    if through is None:
        require(not db.execute('SELECT 1 FROM pause48 WHERE chat=?', (sid,)).fetchone(), STALE)
    saved = rows.pop(0) if job and rows else None
    require(rows and rows[0]['job'] is None, STALE)
    first = rows[0]
    if job:
        require(saved and saved['job']==job and not saved['reply'] and saved['files']==first['files']
                and (through is None or saved['seq']==through)
                and db.execute('SELECT count(*) FROM turns WHERE job=?', (job,)).fetchone()[0]==1, STALE)
    for row in (first, saved):
        if row:
            require(not db.execute('SELECT 1 FROM omit48 WHERE seq=?', (row['seq'],)).fetchone(), STALE)
    return first, saved


def _root(a, w):
    require(w.center and str(w.root)==a.root and
            a.path.resolve()==(w.journal.directory/'conversations47.sqlite3').resolve(), STALE)


def offer(a, w, sid, raw, names, reply):
    """Only fingerprint the selected sources. No folder enumeration or workflow."""
    _root(a, w)
    require(not binding61.restricted(raw), STALE)
    if sid:
        a.chat(sid)
        require(not a.db.execute('SELECT 1 FROM pause48 WHERE chat=?', (sid,)).fetchone(), STALE)
    validate(w.root)
    paths = {}
    for name in names:
        path = safe(w.root, name)
        require(path.parent==w.root and path.is_file() and not name.startswith(('.', '~'))
                and not SECRET.search(name) and path.stat().st_size<=16384
                and not path.lstat().st_file_attributes & (stat.FILE_ATTRIBUTE_HIDDEN|stat.FILE_ATTRIBUTE_SYSTEM),
                STALE)
        paths[name] = path
    hashes = {n:digest(p) for n,p in paths.items()}
    a.private = []
    sid = a.append(sid, raw, reply=reply, files=names)
    first, _ = _turns(a.db, w.root, sid)
    require(first['ask']==raw and first['reply']==reply and json.loads(first['files'])==names, STALE)
    return sid, first['seq'], tuple(hashes.items()), _link(first, hashes)


def respond(a, w, prior, raw, cancel):
    _root(a, w)
    a.chat(prior.chat)
    first, _ = _turns(a.db, w.root, prior.chat)
    hashes = dict(prior.inputs)
    names = list(hashes)
    require(first['seq']==prior.seq and _link(first, hashes)==prior.binding
            and first['ask']==prior.ask and first['reply']==prior.reply
            and json.loads(first['files'])==names, STALE)
    if cancel:
        return None
    goal, target = naming78.complete(first['ask'], names, raw)
    require(not safe(w.root, target).exists(), STALE)
    return w.submit(goal, workspace=(sorted(names),target), naming=(_link(first, hashes, raw), hashes))


def verify_pair(w, db, job, stage, turn=None):
    """No access to live source files. For history, stop at the exact delivery."""
    from semantic43 import MARK
    rows = db.execute('SELECT chat FROM turns WHERE job=?', (job['id'],)).fetchall()
    require(len(rows)==1, STALE)
    first, saved = _turns(db, w.root, rows[0][0], job['id'], turn['seq'] if turn else None)
    if turn:
        require(dict(saved)==dict(turn), STALE)
    names = stage['project56']['sources']
    require(json.loads(first['files'])==names and sorted(names)==stage['sources']
            and _link(first, job['sources'], saved['ask'])==stage['nameReceipt78'], STALE)
    prompt = naming78.prompt(first['ask'], names)
    require(prompt and first['reply']==prompt[0] and
            naming78.complete(first['ask'], names, saved['ask'])==
            (job['goal'].split(MARK,1)[0], stage['output']), STALE)


def verify(w, job, stage):
    path = w.journal.directory/'conversations47.sqlite3'
    for suffix in ('', '-journal', '-wal', '-shm'):
        validate(path.with_name(path.name+suffix))
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute('BEGIN')
            verify_pair(w, db, job, stage)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, sqlite3.Error):
        raise ValueError(STALE) from None
