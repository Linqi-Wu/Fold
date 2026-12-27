"""Persistent display preferences for Fold's agent center. No client invocation."""
import json
import os
from pathlib import Path
import stat
import tempfile
from threading import RLock
from types import MappingProxyType

# These are preferences for a future connection, not verified capabilities.
METHODS = MappingProxyType({
    'chatgpt': ('desktop', 'web'),
    'codex': ('desktop', 'cli'),
    'cursor': ('desktop', 'cli'),
    'dot': ('cloud',),
    'grok': ('web', 'cli', 'api'),
})
USES = MappingProxyType({
    'chatgpt': ('draft', 'review'),
    'codex': ('code', 'test'),
    'cursor': ('edit', 'code'),
    'dot': ('research', 'follow'),
    'grok': ('research', 'review'),
})
_LOCK = RLock()
_MAX = 2147483647


def _safe(path):
    # Keep this module independent of model_config and deployment. Importing
    # the latter in standalone mode can run a device probe before any scan.
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError('unsafe registry location')


def _write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    _safe(path.parent)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            json.dump(obj, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        _safe(path)
        os.replace(tmp, path)
        tmp = None
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def grants(agent_id):
    """Fail closed for every external agent. Preferences never grant authority."""
    return ()


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate field')
    return result


def _valid_pair(key, method):
    return type(key) is str and key in METHODS and type(method) is str and method in METHODS[key]


def _valid_command(msg):
    if type(msg) is not dict or msg.get('action') != 'agents91':
        return False
    if type(msg.get('serial')) is not int or not 1 <= msg['serial'] <= _MAX:
        return False
    cmd = msg.get('cmd')
    keys = {'action', 'cmd', 'serial'}
    if cmd in ('view', 'scan'):
        return msg.keys() == keys
    if (cmd not in ('add', 'change', 'remove') or type(msg.get('revision')) is not int
            or not 0 <= msg['revision'] < _MAX or type(msg.get('id')) is not str
            or msg['id'] not in METHODS):
        return False
    keys.update(('revision', 'id'))
    if cmd == 'remove':
        return msg.keys() == keys | {'confirm'} and msg['confirm'] is True
    return msg.keys() == keys | {'method'} and _valid_pair(msg['id'], msg['method'])


class AgentCenter:
    """The host supplies the data directory and its v0.90 discovery instance."""
    def __init__(self, directory, inventory):
        self.path = Path(directory)/'agents91.json'
        self.inventory = inventory
        self._detected = {}
        self.before_change = None

    def _load(self):
        for parent in reversed(self.path.parents):
            _safe(parent)
        _safe(self.path)
        if not self.path.exists():
            return 0, {}
        if not self.path.is_file() or self.path.stat().st_size > 2048:
            raise ValueError('invalid registry')
        with self.path.open('rb') as stream:
            data = stream.read(2049)
        if len(data) > 2048:
            raise ValueError('oversize registry')
        obj = json.loads(data.decode('utf-8'), object_pairs_hook=_object)
        if (type(obj) is not dict or obj.keys() != {'schema', 'revision', 'entries'}
                or type(obj['schema']) is not int or obj['schema'] != 1
                or type(obj['revision']) is not int or not 1 <= obj['revision'] <= _MAX
                or type(obj['entries']) is not dict
                or not all(_valid_pair(k, v) for k, v in obj['entries'].items())):
            raise ValueError('unsupported registry')
        return obj['revision'], obj['entries']

    def _snapshot(self, serial, status, revision, entries):
        items = []
        for key, methods in METHODS.items():
            row = self._detected.get(key)
            state = row['status'] if row else ('cloud' if key == 'dot' else 'unchecked')
            items.append(dict(id=key, method=entries.get(key), methods=list(methods),
                              uses=list(USES[key]), status=state, version=row['version'] if row else '',
                              connected=False, permissions=list(grants(key))))
        return dict(serial=serial, status=status, revision=revision, items=items)

    def handle(self, msg, *, available):
        if not _valid_command(msg):
            return dict(serial=0, status='invalid')
        serial, cmd = msg['serial'], msg['cmd']
        if cmd != 'view' and not available:
            return dict(serial=serial, status='busy')
        with _LOCK:
            try:
                rev, entries = self._load()
                if cmd == 'scan':
                    self._detected = {}
                    result = self.inventory.handle(dict(action='agents90', serial=serial), available=True)
                    if result['status'] != 'ok':
                        return self._snapshot(serial, 'unavailable', rev, entries)
                    self._detected = {r['id']: r for r in result['items']}
                elif cmd != 'view':
                    key = msg['id']
                    if rev != msg['revision'] or (key in entries) != (cmd != 'add'):
                        return self._snapshot(serial, 'conflict', rev, entries)
                    updated = dict(entries)
                    if cmd == 'remove':
                        del updated[key]
                    else:
                        updated[key] = msg['method']
                    if updated != entries:
                        # Recheck after constructing the update. The desktop host
                        # serializes requests and permits one instance per profile.
                        current = self._load()
                        if current != (rev, entries):
                            return self._snapshot(serial, 'conflict', *current)
                        if self.before_change is not None:
                            self.before_change(key)
                        _write(self.path, dict(schema=1, revision=rev+1, entries=updated))
                        if self._load() != (rev+1, updated):
                            return dict(serial=serial, status='storage')
                        rev, entries = rev+1, updated
                return self._snapshot(serial, 'ok', rev, entries)
            except (OSError, ValueError, RecursionError):
                # Retain an unreadable file. Do not return a path or native error.
                return dict(serial=serial, status='storage')
