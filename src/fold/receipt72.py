"""Validate a one-file recheck request and recover only archived delivery metadata.

No file access. A trusted caller must independently bind the workflow to the
active chat and workspace, validate the approval, and safely inspect the file.
"""
from datetime import datetime
from hashlib import sha256
import re

import literal68


_INVALID = '请求或交付记录无效，无法核验。 / Invalid request or incomplete delivery evidence.'


def _check(condition):
    if not condition:
        raise ValueError(_INVALID)


def _record(row, *fields):
    _check(type(row) is dict and len(row) == len(fields)
           and all(type(k) is str and k in fields for k in row))


def _number(value):
    return type(value) is int and 0 < value < 2**53


def _text(value, expected):
    _check(type(value) is str and value == expected)


def _strings(row, **expected):
    _record(row, *expected)
    for key, value in expected.items():
        _text(row[key], value)


def request(m: dict) -> tuple[int, str, int]:
    """Accept a correlated check request, never a client-supplied path or digest."""
    _record(m, 'action', 'id', 'thread47', 'serial')
    _text(m['action'], 'verify72')
    _check(_number(m['id']) and _number(m['serial']))
    sid = m['thread47']
    _check(type(sid) is str and re.fullmatch('[0-9a-f]{32}', sid))
    return m['id'], sid, m['serial']


def _stamp(value):
    # journal.now() stores local wall time. Do not infer ordering across clock changes.
    _check(type(value) is str and len(value) == 19)
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(_INVALID) from None
    _check(stamp.isoformat(timespec='seconds') == value)


def literal(job: dict, marks: dict) -> tuple[str, str, int]:
    """Recover (basename, archived SHA-256, UTF-8 size) for one completed literal."""
    _record(job, 'id', 'goal', 'steps', 'sources', 'status', 'error', 'time', 'pause')
    _check(_number(job['id']) and job['pause'] is False and job['error'] is None)
    _text(job['status'], 'done')
    _stamp(job['time'])
    _check(type(job['sources']) is dict and not job['sources'])
    steps, goal = job['steps'], job['goal']
    _check(type(steps) is list and len(steps) == 2)
    _check(type(goal) is str and 0 < len(goal) <= 1600)
    try:
        parsed = literal68.parse(goal)
    except ValueError:
        raise ValueError(_INVALID) from None
    _check(parsed is not None)
    name, body = parsed
    # Match the exact inline68.plan schema. A different workflow type must not
    # inherit permission to recheck a path by adding a literal68 field.
    _strings(steps[0], op='create', path=name, purpose='按批准的正文新建并回读', literal68=body)
    _strings(steps[1], op='answer', path='', purpose='核对文件与原文')

    _check(type(marks) is dict and all(type(k) is int for k in marks) and marks.keys() == {1, 2})
    saved, answer = marks[1], marks[2]
    for row in (saved, answer):
        _record(row, 'state', 'result', 'hash', 'time')
        _text(row['state'], 'done')
        _stamp(row['time'])
    _strings(saved['result'], text=body)
    _check(answer['hash'] is None)
    _strings(answer['result'], answer='已生成并回读核验 ' + name)

    encoded = body.encode('utf-8')
    _check(0 < len(encoded) <= 16384)
    _text(saved['hash'], sha256(encoded).hexdigest())
    return name, saved['hash'], len(encoded)
