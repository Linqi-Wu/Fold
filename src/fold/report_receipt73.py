"""Recover one archived comparison report receipt without opening any path.

The caller must verify the active chat, original approval, prior-job link and
source-line replay independently. This module never trusts a client filename.
"""
from hashlib import sha256
import json
import re

import attachments57
import intent55
import loop55
import project56
from receipt72 import _check, _record, _number, _stamp, _text


def _same(value, expected):
    """Compare small expected JSON structures without accepting True for 1."""
    _check(type(value) is type(expected))
    if type(expected) is dict:
        _record(value, *expected)
        for key, v in expected.items():
            _same(value[key], v)
    elif type(expected) is list:
        _check(len(value) == len(expected))
        for a, b in zip(value, expected):
            _same(a, b)
    else:
        _check(value == expected)


def _digest(value):
    _check(type(value) is str and re.fullmatch('[0-9a-f]{64}', value))


def _binding(data, limit=None):
    # planning.dumps, including insertion order, is the historical encoding.
    encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    _check(limit is None or len(encoded) <= limit)
    return sha256(encoded.encode('utf-8')).hexdigest()


def _file(name):
    _check(type(name) is str and 1 <= len(name) <= 68 and attachments57._safe(name)
           and name.lower().endswith(('.txt', '.md')))


def _inputs(job, marks, *, before_reason=False):
    sources, steps = job['sources'], job['steps']
    _check(type(sources) is dict and 2 <= len(sources) <= 6)
    _check(type(steps) is list and len(steps) == len(sources) + 3)
    count = len(sources) if before_reason else len(steps)
    _check(type(marks) is dict and len(marks) == count and all(type(i) is int for i in marks)
           and marks.keys() == set(range(1, count + 1)))
    for row in marks.values():
        _record(row, 'state', 'result', 'hash', 'time')
        _text(row['state'], 'done')
        _stamp(row['time'])
    for name in sources:
        _file(name)
        _digest(sources[name])
    docs, evidence = {}, []
    # Disk digests cover original bytes, possibly BOM and CRLF. Archived read
    # results are decoded text. Bind each separately, without reopening inputs.
    for i, name in enumerate(sorted(sources), 1):
        _same(steps[i-1], dict(op='read', path=name, purpose='核验工作区材料'))
        _text(marks[i]['hash'], sources[name])
        result = marks[i]['result']
        _record(result, 'text')
        text = result['text']
        _check(type(text) is str and 0 < len(text) <= 16384 and text.strip()
               and '\r' not in text and len(text.encode('utf-8')) <= 16384)
        docs[name] = text
        evidence.append(dict(path=name, op='read', data=result))
    return docs, _binding(evidence, 14000)


def _plan(job, names):
    step, create, answer = job['steps'][-3:]
    _check(type(step) is dict)
    name = step['output']
    _file(name)
    base, *replies = job['goal'].split('\n【用户补充】')
    _check(len(replies) <= 3 and all(0 < len(r) <= 360 and r.isprintable() for r in replies))
    spec = project56.compile_request(base, names, name)
    _check(spec and spec.get('report66') is True)
    expected = dict(op='reason', path='', purpose='梳理要求、计算和复核结果', workspace=True,
                    sources=names, output=name, visual=False,
                    intent55=intent55.analyze(base, names, name), project56=spec)
    if 'fromJob67' in step:
        parent = step['fromJob67']
        _check(_number(parent) and parent < job['id'])
        _digest(step['receipt67'])
        expected.update(fromJob67=parent, receipt67=step['receipt67'])
    if 'nameReceipt78' in step:
        _check('fromJob67' not in step)
        _digest(step['nameReceipt78'])
        expected['nameReceipt78']=step['nameReceipt78']
    _same(step, expected)
    _same(create, dict(op='create', path=name, purpose='创建并回读已授权的结果',
                       workspace=True, visual=False, verified41=True))
    scope = dict(sources=names, source_mode='named', target=name, approval='create_only',
                 prohibited=[], field_rules=[])
    _same(answer, dict(op='answer', path='', purpose='按原始材料核对结论', workspace=True,
                       scope53=scope, verified41=True))
    return name, spec


def _lines(trace, docs, spec, content):
    rows = content.split('\n')
    table = spec.get('table77') is True
    if table:
        import table77
        table77.validate(spec, content)
        data = rows[2:-1]
    else:
        data = rows[1:]
    _check(type(trace) is list and len(trace) == len(docs) == len(data) and rows[0])
    confirmed = False
    for row, proof, name in zip(data, trace, spec['sources']):
        if not table:
            cells = row.split(spec['separator'])
            _check(cells[0] == name and len(cells) == 1 + len(spec['fields']) and all(cells))
        _check(type(proof) is dict)
        lines = proof['lines']
        limit = len(docs[name].splitlines())
        _check(type(lines) is list and len(lines) == len(spec['fields'])
               and all(type(i) is int and 1 <= i <= limit for i in lines)
               and len(set(lines)) == len(lines))
        if 'record60' in proof:
            _record(proof, 'source', 'lines', 'record60')
            record = proof['record60']
            _record(record, 'field', 'lines')
            pair = record['lines']
            _check(not confirmed and type(record['field']) is str and record['field'].strip()
                   and type(pair) is list and len(pair) == 2 and all(type(i) is int for i in pair)
                   and 1 <= pair[0] < pair[1] <= limit and not set(pair).intersection(lines))
            confirmed = True
        else:
            _record(proof, 'source', 'lines')
        _text(proof['source'], name)


def _report(job, marks):
    _record(job, 'id', 'goal', 'steps', 'sources', 'status', 'error', 'time', 'pause')
    _check(_number(job['id']) and job['pause'] is False and job['error'] is None)
    _text(job['status'], 'done')
    _stamp(job['time'])
    goal = job['goal']
    _check(type(goal) is str and 0 < len(goal) <= 1600)
    docs, evidence = _inputs(job, marks)
    name, spec = _plan(job, list(docs))
    reason, saved, answer = (marks[i] for i in range(len(docs)+1, len(docs)+4))
    _check(reason['hash'] is None and answer['hash'] is None)
    result = reason['result']
    _record(result, 'content', 'kind', 'refs', 'output', 'plan', 'ledger52', 'proof55', 'proof56',
            'evidence44', 'calculated44', 'digest')
    _text(result['kind'], 'project56')
    _text(result['output'], name)
    _check(result['ledger52'] is False and result['calculated44'] is True)
    _same(result['refs'], [])
    _text(result['evidence44'], evidence)
    _text(result['plan'], _binding([goal, job['sources'], job['steps']]))
    body = result['content']
    _check(type(body) is str and 0 < len(body) <= 5500 and all(c.isprintable() or c == '\n' for c in body))
    data = body.encode('utf-8')
    _check(len(data) <= 16384)
    _lines(result['proof56'], docs, spec, body)
    intent = intent55.analyze(goal, list(docs), name)
    _same(result['proof55'], loop55.proof(intent, goal, docs, body, 'project56', []))
    _text(result['digest'], sha256(data).hexdigest())
    _text(saved['hash'], result['digest'])
    _same(saved['result'], dict(text=body))
    _same(answer['result'], dict(answer='已生成并回读核验 ' + name + '。已核对写入内容，请复核业务结论。'))
    return name, saved['hash'], len(data)


def report(job: dict, marks: dict) -> tuple[str, str, int]:
    """Return (report basename, archived SHA-256, delivered UTF-8 size), never text."""
    try:
        return _report(job, marks)
    except (KeyError, IndexError, ValueError, TypeError, AttributeError, OverflowError, RecursionError):
        raise ValueError('核对报告交付记录不完整。 / Incomplete comparison report receipt.') from None
