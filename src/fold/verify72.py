"""One explicit, read-only comparison with a completed local delivery.

No filenames or digests come from the UI. Nothing here refreshes a historical
result, reads input documents, schedules work, or calls a model.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import stat

import win32file as win
import inline68
import receipt72


_LIMIT = 16384
# Reject links, junctions, cloud placeholders and data requiring recall.
_UNSAFE = (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE |
           0x00040000 | 0x00400000)  # RECALL_ON_OPEN, RECALL_ON_DATA_ACCESS
_UNAVAILABLE = 'unavailable'


def _check(ok):
    if not ok:
        raise ValueError('Unverified delivery')


def _identity(path, directory=False):
    info = path.lstat()
    _check(info.st_ino and not info.st_file_attributes & _UNSAFE)
    if directory:
        _check(stat.S_ISDIR(info.st_mode))
    else:
        _check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= _LIMIT)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _bound(handle, path, identity, directory=False):
    _check(win.GetFileType(handle) == win.FILE_TYPE_DISK)
    attrs, _, _, _, _, hi, lo, links, upper, lower = win.GetFileInformationByHandle(handle)
    _check(not attrs & _UNSAFE and bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) == directory)
    _check((upper << 32 | lower) == identity[1])
    if not directory:
        _check(links == 1 and (hi << 32 | lo) == identity[2])
    final = win.GetFinalPathNameByHandle(handle, 0)
    _check(os.path.normcase(final.removeprefix('\\\\?\\')) == os.path.normcase(str(path)))


@contextmanager
def bound_input(path, identity):
    # Deny writes and replacement until the read and the final checks finish.
    # Use Python's audited open with a non-following Windows opener.
    def opener(name, flags):
        h = win.CreateFile(name, win.GENERIC_READ, win.FILE_SHARE_READ, None,
                           win.OPEN_EXISTING, win.FILE_FLAG_OPEN_REPARSE_POINT, None)
        try:
            _bound(h, path, identity)
            fd = msvcrt.open_osfhandle(int(h), os.O_RDONLY | os.O_BINARY | os.O_NOINHERIT)
        except BaseException:
            h.Close()
            raise
        h.Detach()
        return fd

    with open(path, 'rb', buffering=0, opener=opener) as stream:
        _check(_identity(path) == identity)
        yield stream
        _check(_identity(path) == identity)
        _bound(msvcrt.get_osfhandle(stream.fileno()), path, identity)


def read_exact(stream, identity):
    data = stream.read(_LIMIT+1)
    _check(len(data) == identity[2])
    return data


def _read(path, identity):
    with bound_input(path, identity) as stream:
        data = read_exact(stream, identity)
    return sha256(data).hexdigest(), len(data)


@contextmanager
def bound_folder(root):
    """Pin the local workspace while checking one delivery or a selected pair."""
    _check(root.is_absolute() and len(root.drive) == 2 and root.drive.endswith(':')
           and win.GetDriveType(root.anchor) == win.DRIVE_FIXED)
    parent = _identity(root, True)
    # Keep a non-deletable directory handle open while checking its child.
    handle = win.CreateFile(str(root), 0, win.FILE_SHARE_READ | win.FILE_SHARE_WRITE, None,
                            win.OPEN_EXISTING, win.FILE_FLAG_OPEN_REPARSE_POINT |
                            win.FILE_FLAG_BACKUP_SEMANTICS, None)
    try:
        _bound(handle, root, parent, True)
        yield
        _bound(handle, root, parent, True)
        _check(_identity(root, True)[:2] == parent[:2])
    finally:
        handle.Close()


def _inspect(root, name, digest, length):
    _check(Path(name).name == name and not Path(name).is_reserved()
           and Path(name).suffix.lower() in ('.txt', '.md') and ':' not in name)
    with bound_folder(root):
        path = root / name
        try:
            identity = _identity(path)
        except FileNotFoundError:
            status = 'missing'
        else:
            current = _read(path, identity)
            status = 'match' if current == (digest, length) else 'changed'
    return status


def _linked_turn(archive, sid, job_id):
    # Select exactly the turn columns. A saved comparison binds their digest.
    links = archive.db.execute(
        'SELECT * FROM turns WHERE job=? LIMIT 2',
        (job_id,)).fetchall()
    _check(len(links) == 1 and links[0]['chat'] == sid and links[0]['reply'] == '')
    return links[0]


def _report(w, archive, job, marks, turn):
    import attachments57
    import panels47
    import replay67
    import report_receipt73
    from semantic43 import MARK

    info = report_receipt73.report(job, marks)
    stage = job['steps'][-3]
    names = stage['project56']['sources']
    _check(json.loads(turn['files']) == names)
    if 'fromJob67' in stage:
        # The receipt names the immediately preceding comparison. Later
        # messages must neither invalidate nor replace that historical pair.
        parent_turn, saved, conflict = replay67._pair(archive.db, w.root, turn['chat'],
                                                       job['id'], through=turn['seq'])
        _check(dict(saved)==dict(turn))
        parent, previous, _ = replay67.verify_pair(w, job, stage, marks, parent_turn, saved, conflict, db=archive.db)
        _check(list(panels47._project56(parent, previous, w)) == names)
    elif 'nameReceipt78' in stage:
        import named_report78
        named_report78.verify_pair(w,archive.db,job,stage,turn)
    else:
        # The chat keeps the initial request. A subsequent choice of a
        # source line is covered by the new ticket and replayed below.
        _check(attachments57.bind(turn['ask'], names) == (job['goal'].split(MARK,1)[0], info[0]))
    # Rebuild the approved plan, output and line citations from the journal.
    # Workflow.check would re-open today's sources and is intentionally absent.
    _check(list(panels47._project56(job, marks, w)) == names)
    return info


def _receipt(w, archive, job_id, sid):
    _check(w.center and str(w.root) == archive.root)
    archive.chat(sid)
    turn = _linked_turn(archive, sid, job_id)
    job, marks = w.job(job_id), w.milestones(job_id)
    if 'literal68' in job['steps'][0]:
        _check(turn['files'] == '[]')
        info = receipt72.literal(job, marks)
        inline68.validate(w, job, marks)
    else:
        info = _report(w, archive, job, marks, turn)
    return info, job, marks, dict(turn)


def result(w, archive, message, *, selected, chat, available):
    """Authenticate the receipt twice. Never return content, hashes or an OS error."""
    job_id, sid, serial = receipt72.request(message)
    try:
        _check(available and type(selected) is int and selected == job_id and chat == sid)
        with archive.lock:
            before = _receipt(w, archive, job_id, sid)
            status = _inspect(w.root, *before[0])
            _check(before == _receipt(w, archive, job_id, sid))
    except Exception:
        status = _UNAVAILABLE
    return dict(id=job_id, thread47=sid, serial=serial, status=status,
                checkedAt=datetime.now(timezone.utc).isoformat(timespec='seconds'))
