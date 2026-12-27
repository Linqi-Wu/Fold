"""Fold's local policy gate. The WebView can administer rules, never execute them."""
from pathlib import Path, PureWindowsPath
import json
import math
import os
import re
import secrets
import threading
import time

from agents91 import METHODS, _LOCK, _object, _safe, _write

MEMORY_OPS = ('memory_read','memory_write')
OPS = ('read', 'create', 'app', 'https', 'share', 'review') + MEMORY_OPS
LIFETIMES = {'once': 0, '15m': 900, '1h': 3600, 'always': None}
EVENTS = ('grant', 'revoke', 'expire', 'detach', 'stop', 'resume', 'deny', 'use', 'done', 'fail',
          'check_yes', 'check_no')
_LIMIT = 2147483647
_MAX_BYTES = 1024*1024
_SUFFIX = ('.txt', '.md', '.csv', '.json')
_MESSAGES = {
    'view': set(), 'stop': set(), 'resume': {'revision', 'confirm'},
    'prepare': {'revision', 'registry', 'id', 'op', 'scope', 'duration'},
    'grant': {'revision', 'registry', 'ticket'}, 'revoke': {'revision', 'rule'},
    'check': {'revision', 'registry', 'id', 'op', 'scope'},
}


def _int(n, low=0):
    return type(n) is int and low <= n <= _LIMIT


def _agent(key):
    return type(key) is str and key in METHODS


def scope_for(agent, op, raw, *, rule=False):
    """Normalize only separators and DNS case. No shell, URL or glob syntax."""
    if (not _agent(agent) or op not in OPS or type(raw) is not str or not 1 <= len(raw) <= 180
            or not raw.isprintable() or raw != raw.strip()):
        raise ValueError('scope')
    if op in MEMORY_OPS:
        from layers93 import group
        if group(raw)!=raw or not any(c.isalnum() for c in raw):
            raise ValueError('named project')
        return raw
    if op == 'review':
        if (agent, raw) != ('codex','cursor'):
            raise ValueError('review direction')
        return raw
    if op == 'share':
        if not _agent(raw) or agent == raw:
            raise ValueError('recipient')
        return raw
    if op == 'app':
        if raw not in ('notepad', 'explorer'):
            raise ValueError('application')
        return raw
    if op == 'https':
        labels = raw.lower().split('.')
        if (not raw.isascii() or len(labels) < 2 or labels[-1] in
                ('local', 'localhost', 'lan', 'internal', 'home', 'arpa', 'onion')
                or not re.fullmatch('[a-z]{2,63}', labels[-1])
                or any(not re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', s) for s in labels)):
            raise ValueError('hostname')
        return '.'.join(labels)
    text = raw.replace('\\', '/')
    folder = text.endswith('/')
    parts = (text[:-1] if folder else text).split('/')
    if len(parts) > 8 or any(not p or p != p.strip() or p.startswith('.') or p.endswith(('.', ' '))
                             or re.search(r'[:*?"<>|~]', p) or PureWindowsPath(p).is_reserved()
                             for p in parts):
        raise ValueError('workspace path')
    if (folder and not rule) or (not folder and not text.lower().endswith(_SUFFIX)):
        raise ValueError('file type')
    return text


def _valid(msg):
    if (type(msg) is not dict or msg.get('action') != 'permissions92' or not _int(msg.get('serial'), 1)
            or type(msg.get('cmd')) is not str or msg['cmd'] not in _MESSAGES):
        return False
    keys = _MESSAGES[msg['cmd']]
    if msg.keys() != keys | {'action', 'cmd', 'serial'}:
        return False
    return (all(_int(msg[k], int(k == 'rule')) for k in ('revision', 'registry', 'rule') if k in keys)
            and ('confirm' not in keys or msg['confirm'] is True)
            and ('ticket' not in keys or type(msg['ticket']) is str and re.fullmatch('[a-f0-9]{32}', msg['ticket']))
            and ('id' not in keys or _agent(msg['id']) and msg['op'] in OPS and type(msg['scope']) is str)
            and ('duration' not in keys or type(msg['duration']) is str and msg['duration'] in LIFETIMES))


def _empty():
    return dict(schema=1, revision=0, stopped=False, rules=[], audit=[])


def _validate(data):
    if (type(data) is not dict or data.keys() != _empty().keys() or type(data['schema']) is not int
            or data['schema'] != 1 or not _int(data['revision']) or type(data['stopped']) is not bool
            or type(data['rules']) is not list or len(data['rules']) > 64
            or type(data['audit']) is not list or len(data['audit']) > 100
            or data['stopped'] and data['rules']):
        raise ValueError('policy file')
    seen = set()
    for i,r in enumerate(data['rules']):
        fields={'rule','id','op','scope','method','peer','duration'}
        if type(r) is dict and r.get('op') in MEMORY_OPS:
            fields.add('generation')
            if type(r.get('generation')) is not str or not re.fullmatch('[0-9a-f]{32}',r['generation']):
                raise ValueError('memory grant')
        if (type(r) is not dict or r.keys() != fields
                or not _int(r['rule'], 1) or r['rule'] > data['revision'] or r['rule'] in seen
                or not _agent(r['id']) or r['method'] not in METHODS[r['id']] or r['duration'] != 'always'
                or scope_for(r['id'], r['op'], r['scope'], rule=True) != r['scope']
                or (r['peer'] not in METHODS[r['scope']] if r['op'] in ('share','review') else r['peer'] is not None)
                or any(_overlap(r, prior) for prior in data['rules'][:i])):
            raise ValueError('rule')
        seen.add(r['rule'])
    for a in data['audit']:
        if (type(a) is not dict or a.keys() != {'ts','event','id','op','rule'}
                or type(a['ts']) is not int or not 0 <= a['ts'] <= 253402300799
                or a['event'] not in EVENTS or a['id'] not in (*METHODS, '') or a['op'] not in (*OPS, '')
                or not _int(a['rule'])):
            raise ValueError('audit')


def _overlap(x, y):
    if (x['id'],x['op']) != (y['id'],y['op']):
        return False
    a, b = x['scope'], y['scope']
    if a == b:
        return True
    if x['op'] not in ('read', 'create'):
        return False
    return any(folder.endswith('/') and path.startswith(folder) and '/' not in path[len(folder):]
               for folder,path in ((a,b),(b,a)))


class Gate:
    """One instance per running profile. Only trusted host code can supply adapters."""
    def __init__(self, center, workspace, *, clock=time.time, ticks=time.monotonic, adapters=None):
        self.center, self.root = center, Path(workspace)
        self.path = center.path.with_name('permissions92.json')
        self.clock, self.ticks = clock, ticks
        self._session, self._offer = {}, None
        self._adapters = dict(adapters or {})
        self.halted = threading.Event()
        self.fault = False
        center.before_change = self.detach
        try:
            state = self._read()
            if state['stopped']:
                self.halted.set()
        except (OSError, ValueError, RecursionError):
            self._fault()

    def _fault(self):
        self.fault = True
        self.halted.set()
        self._offer = None
        self._session.clear()

    def _read(self):
        for parent in reversed(self.path.parents):
            _safe(parent)
        _safe(self.path)
        if not self.path.exists():
            return _empty()
        if not self.path.is_file():
            raise ValueError('storage')
        with self.path.open('rb') as f:
            raw = f.read(131073)
        if len(raw) > 131072:
            raise ValueError('storage')
        obj = json.loads(raw.decode('utf-8'), object_pairs_hook=_object)
        _validate(obj)
        return obj

    def _event(self, data, event, spec=None):
        r = spec or {}
        data['audit'].append(dict(ts=int(self.clock()), event=event, id=r.get('id',''),
                                  op=r.get('op',''), rule=r.get('rule',0)))
        data['audit'] = data['audit'][-100:]

    def _commit(self, data):
        current = self._read()
        if current['revision'] != data['revision']:
            raise ValueError('changed')
        data['revision'] += 1
        _validate(data)
        _write(self.path,data)
        if self._read() != data:
            raise ValueError('readback')

    def _rules(self, data):
        return data['rules'] + [r for r, _ in self._session.values()]

    def _remove(self, data, rule):
        self._session.pop(rule, None)
        data['rules'] = [r for r in data['rules'] if r['rule'] != rule]

    def _sweep(self, data, entries):
        changed = False
        for r in self._rules(data):
            deadline = self._session.get(r['rule'], (None, None))[1]
            expired = deadline is not None and self.ticks() >= deadline
            if (expired or entries.get(r['id']) != r['method'] or
                    r['op'] in ('share','review') and entries.get(r['scope']) != r['peer']):
                self._remove(data, r['rule'])
                self._event(data, 'expire' if expired else 'detach', r)
                changed = True
        if changed:
            self._commit(data)

    def detach(self, key):
        """Before a change in the v0.91 registry, invalidate both directions."""
        with _LOCK:
            self._offer = None
            try:
                data = self._read()
                affected = [r for r in self._rules(data) if r['id']==key or
                            r['op'] in ('share','review') and r['scope']==key]
                for r in affected:
                    self._remove(data, r['rule'])
                    self._event(data, 'detach', r)
                if affected:
                    self._commit(data)
            except (OSError, ValueError, RecursionError):
                self._fault()
                raise

    def handle(self, msg, *, available=True):
        if not _valid(msg):
            return dict(serial=0,status='invalid')
        serial, cmd = msg['serial'], msg['cmd']
        if cmd=='stop':
            self.halted.set()
        with _LOCK:
            try:
                return self._command(msg, available)
            except (OSError, ValueError, RecursionError):
                self._fault()
                return dict(serial=serial,status='storage',stopped=True)

    def _command(self, msg, available):
        cmd = msg['cmd']
        data = self._read()
        if cmd=='stop':
            self._offer = None
            data['stopped'] = True
            data['rules'].clear()
            self._session.clear()
            self._event(data, 'stop')
            self._commit(data)
        if data['stopped']:
            self.halted.set()
        reg, entries = self.center._load()
        self._sweep(data, entries)

        def reply(status='ok', **extra):
            rules = []
            for r in self._rules(data):
                expiry = self._session.get(r['rule'], (None, None))[1]
                rules.append(dict(r, seconds=None if expiry is None else max(0, math.ceil(expiry-self.ticks()))))
            return dict(serial=msg['serial'],status=status,revision=data['revision'],registry=reg,
                        entries=entries,stopped=self.halted.is_set(),rules=rules,audit=data['audit'][::-1],**extra)

        if cmd in ('view','stop'):
            return reply()
        if data['revision'] != msg['revision'] or reg != msg.get('registry',reg):
            return reply('conflict')
        if cmd=='revoke':
            rule = next((r for r in self._rules(data) if r['rule']==msg['rule']),None)
            if not rule:
                return reply('conflict')
            self._remove(data, rule['rule'])
            self._event(data, 'revoke', rule)
            self._offer = None
            self._commit(data)
            return reply()
        if not available:
            return reply('busy')
        if cmd=='resume':
            if not self.halted.is_set():
                return reply('conflict')
            self._session.clear()
            self._offer = None
            data.update(stopped=False, rules=[])
            self._event(data, 'resume')
            self._commit(data)
            self.fault = False
            self.halted.clear()
            return reply()
        if self.halted.is_set():
            return reply('stopped')
        if cmd=='grant':
            offer, self._offer = self._offer, None
            if (not offer or offer[:3] != (msg['ticket'],reg,data['revision'])
                    or self.ticks() >= offer[3]):
                return reply('expired')
            r = dict(offer[4], rule=data['revision']+1)
            if r['op'] in MEMORY_OPS:
                r['generation']=secrets.token_hex(16)
            if entries.get(r['id']) != r['method'] or r['op'] in ('share','review') and entries.get(r['scope']) != r['peer']:
                return reply('conflict')
            if r['duration']=='always':
                data['rules'].append(r)
            else:
                seconds = LIFETIMES[r['duration']]
                self._session[r['rule']] = (r,self.ticks()+seconds if seconds else None)
            self._event(data, 'grant', r)
            self._commit(data)
            return reply()
        self._offer = None
        key, op = msg['id'], msg['op']
        try:
            scope = scope_for(key,op,msg['scope'],rule=cmd=='prepare')
        except ValueError:
            return reply('scope')
        if key not in entries or op in ('share','review') and scope not in entries:
            return reply('unregistered')
        if op=='review' and (entries[key]!='cli' or entries[scope]!='cli'):
            return reply('scope')
        spec = dict(id=key,op=op,scope=scope,method=entries[key],peer=entries[scope] if op in ('share','review') else None)
        matches = [r for r in self._rules(data) if _overlap(r,spec)]
        if cmd=='check':
            allowed = len(matches)==1
            self._event(data,'check_yes' if allowed else 'check_no',matches[0] if allowed else spec)
            self._commit(data)
            return reply(allowed=allowed)
        if matches:
            return reply('overlap')
        if len(self._rules(data))>=64:
            return reply('limit')
        spec['duration'] = msg['duration']
        ticket = secrets.token_hex(16)
        self._offer = (ticket,reg,data['revision'],self.ticks()+90,spec)
        return reply(ticket=ticket,preview=dict(spec))

    def _file(self, op, scope, content):
        p = self.root.joinpath(*scope.split('/'))
        for parent in reversed(p.parents):
            _safe(parent)
        _safe(p)
        if not p.resolve().is_relative_to(self.root.resolve()):
            raise PermissionError('outside workspace')
        if op=='create':
            if type(content) is not bytes or len(content)>_MAX_BYTES:
                raise ValueError('content')
            content.decode('utf-8')
            with p.open('xb') as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
        if not p.is_file():
            raise ValueError('not a file')
        _safe(p)
        with p.open('rb') as f:
            stat = os.fstat(f.fileno())
            value = f.read(_MAX_BYTES+1)
        _safe(p)
        if (not os.path.samestat(stat,p.lstat()) or len(value)>_MAX_BYTES or
                op=='create' and content!=value):
            raise OSError('unverified file')
        value.decode('utf-8')
        return value

    def dispatch(self, agent, method, op, resource, *, content=None, approved=False):
        """Internal only. The host must identify the caller and supply trusted implementations.
        No CLI, network, app interaction or data transfer adapter is installed by default.
        An adapter handles one operation and must check cancellation before side effects.
        """
        scope = scope_for(agent,op,resource)
        spec = dict(id=agent,op=op,scope=scope)
        with _LOCK:
            try:
                data = self._read()
                _, entries = self.center._load()
                self._sweep(data,entries)
                matches = [r for r in self._rules(data) if _overlap(r,spec)]
                adapter = self._adapters.get(op)
                denied = (self.halted.is_set() or data['stopped'] or len(matches)!=1
                        or entries.get(agent)!=method or type(method) is not str
                        or op not in ('read','create') and adapter is None
                        or op in ('share','review') and approved is not True
                        or op not in ('share','review','create',*MEMORY_OPS) and content is not None)
                if denied:
                    self._event(data,'deny',spec)
                else:
                    grant = matches[0]
                    if grant['duration']=='once':
                        self._remove(data,grant['rule'])
                    self._event(data,'use',grant)
                self._commit(data)
            except (OSError,ValueError,RecursionError) as exc:
                self._fault()
                raise PermissionError('policy unavailable') from exc
            if denied:
                raise PermissionError('not permitted')
            try:
                if self.halted.is_set():
                    raise PermissionError('paused')
                if op in MEMORY_OPS:
                    result = adapter(agent,scope,content,self.halted.is_set,grant['rule'],grant['generation'])
                elif op in ('read','create'):
                    result = self._file(op,scope,content)
                else:
                    result = adapter(agent,scope,content,self.halted.is_set)
            except Exception:
                self._finish(data,'fail',grant)
                raise
            self._finish(data,'done',grant)
            return result

    def _finish(self, data, event, rule):
        try:
            self._event(data,event,rule)
            self._commit(data)
        except (OSError,ValueError,RecursionError) as exc:
            self._fault()
            raise PermissionError('audit unavailable') from exc
