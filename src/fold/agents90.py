"""Read-only Windows client inventory. No execution or account access.

Each refresh replaces one session's registry. A record is a display hint,
never an executable path, an authorization token, or evidence of sign-in.
"""
import ctypes
from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType

_SHARED = 'OpenAI.Codex_2p2nqsd0c76g0'
_CHAT = 'OpenAI.ChatGPT-Desktop_2p2nqsd0c76g0'
_VERSION = re.compile(r'[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}')
_TARGETS = (
    ('cursor', 'LOCALAPPDATA', 'Programs/Cursor/Cursor.exe'),
    ('cursor', 'ProgramFiles', 'Cursor/Cursor.exe'),
    ('grok', 'LOCALAPPDATA', 'Programs/Grok/Grok.exe'),
    ('grok', 'ProgramFiles', 'Grok/Grok.exe'),
    ('grok', 'LOCALAPPDATA', 'Programs/Grok Build/Grok Build.exe'),
    ('grok', 'ProgramFiles', 'Grok Build/Grok Build.exe'),
    ('grok', 'USERPROFILE', '.local/bin/grok.exe'),
)
_PRODUCTS = {
    'cursor': ({'cursor'}, {'anysphere', 'anysphere, inc.', 'anysphere inc.'}),
    'grok': ({'grok', 'grok build'}, {'xai', 'x.ai', 'x.ai corp.', 'spacexsi'}),
}


def _family_version(family):
    """Ask Windows for current-user main packages in one exact family."""
    query = ctypes.WinDLL('kernel32').GetPackagesByPackageFamily
    uint = ctypes.c_uint32
    query.argtypes = (ctypes.c_wchar_p, ctypes.POINTER(uint), ctypes.POINTER(ctypes.c_wchar_p),
                      ctypes.POINTER(uint), ctypes.POINTER(ctypes.c_wchar))
    query.restype = ctypes.c_long
    count, size = uint(), uint()
    code = query(family, ctypes.byref(count), None, ctypes.byref(size), None)
    if code == 0 and not count.value:
        return None
    if code != 122 or not 0 < count.value <= 64 or not 0 < size.value <= 32768:
        raise OSError('Package list unavailable')
    names = (ctypes.c_wchar_p * count.value)()
    buf = ctypes.create_unicode_buffer(size.value)
    if query(family, ctypes.byref(count), names, ctypes.byref(size), buf):
        raise OSError('Package list changed')
    product, publisher = family.rsplit('_', 1)
    versions = []
    for full in names:
        if not full:
            continue
        parts = full.split('_')
        if (len(parts) == 5 and parts[0] == product and parts[2] in ('x64', 'arm64', 'x86', 'neutral')
                and not parts[3] and parts[4] == publisher and _VERSION.fullmatch(parts[1])):
            versions.append(parts[1])
    return max(versions, key=_numbers, default=None)


def _file_version(kind, variable, relative):
    """Allow only fixed local paths. Never search PATH, follow links or load the target."""
    import win32api
    import pywintypes
    root = Path(os.environ.get(variable, ''))
    if not root.is_absolute() or not re.fullmatch(r'[A-Za-z]:', root.drive) or '..' in root.parts:
        raise OSError('Non-local root')
    drive = ctypes.WinDLL('kernel32').GetDriveTypeW
    drive.argtypes = (ctypes.c_wchar_p,)
    drive.restype = ctypes.c_uint
    if drive(root.anchor) != 3:
        raise OSError('Not a fixed disk')
    path = root/relative
    node = Path(path.anchor)
    try:
        for part in path.parts[1:]:
            if ':' in part:
                raise OSError('Invalid component')
            node /= part
            info = node.lstat()
            if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise OSError('Linked component')
    except (FileNotFoundError, NotADirectoryError):
        return None
    if not stat.S_ISREG(info.st_mode):
        raise OSError('Unexpected file type')
    products, vendors = _PRODUCTS[kind]
    try:
        for lang, page in win32api.GetFileVersionInfo(str(path), r'\VarFileInfo\Translation')[:8]:
            prefix = f'\\StringFileInfo\\{lang:04x}{page:04x}\\'
            def field(name):
                return (win32api.GetFileVersionInfo(str(path), prefix+name) or '').strip()
            if field('ProductName').casefold() in products and field('CompanyName').casefold() in vendors:
                version = field('ProductVersion')
                if _VERSION.fullmatch(version):
                    return version
    except pywintypes.error as exc:
        raise OSError('Version metadata unavailable') from exc
    raise OSError('Unconfirmed product')


def _numbers(version):
    return tuple(map(int, version.split('.')))


@dataclass(frozen=True)
class Record:
    key: str
    status: str
    version: str = ''

    def public(self):
        return dict(id=self.key, status=self.status, version=self.version,
                    connected=False, permissions=[])


def _detect(key, probes, present='found'):
    versions = []
    incomplete = False
    for probe, args in probes:
        try:
            value = probe(*args)
            if value is None:
                continue
            if type(value) is str and _VERSION.fullmatch(value):
                versions.append(value)
            else:
                incomplete = True
        except (OSError, ImportError, ValueError, AttributeError, TypeError):
            incomplete = True
    if versions:
        return Record(key, present, max(versions, key=_numbers))
    return Record(key, 'unknown' if incomplete else 'missing')


def scan(package=_family_version, binary=_file_version):
    shared = _detect('codex', [(package, (_SHARED,))], 'shared')
    chat = _detect('chatgpt', [(package, (_CHAT,))])
    if shared.status == 'shared' and chat.status != 'found':
        chat = Record('chatgpt', 'shared', shared.version)
    elif shared.status == 'unknown' and chat.status == 'missing':
        chat = Record('chatgpt', 'unknown')

    def desktop(key):
        return _detect(key, [(binary, t) for t in _TARGETS if t[0] == key])
    return (chat, shared, desktop('cursor'), Record('dot', 'cloud'), desktop('grok'))


def codex_status(find, center):
    """Use Collaboration's own path check. Do not launch a client or return its path."""
    try:
        if not find('codex'):
            return 'missing'
        prefs = center.handle(dict(action='agents91', serial=1, cmd='view'), available=True)
        if prefs['status'] == 'ok':
            for row in prefs['items']:
                if row['id'] == 'codex':
                    return {None:'found', 'desktop':'desktop', 'cli':'registered'}.get(row['method'], 'unknown')
    except (OSError, ValueError, TypeError, KeyError, ImportError, AttributeError):
        pass
    return 'unknown'


class Registry:
    """Private to the Fold backend session. Never read from disk at startup."""
    def __init__(self):
        self.registered = MappingProxyType({})

    def handle(self, message, *, available, discover=scan):
        if (type(message) is not dict or set(message) != {'action', 'serial'}
                or message['action'] != 'agents90' or type(message['serial']) is not int
                or not 1 <= message['serial'] <= 2147483647):
            return dict(serial=0, status='invalid')
        serial = message['serial']
        if not available:
            return dict(serial=serial, status='busy')
        self.registered = MappingProxyType({})
        try:
            rows = discover()
            if tuple(r.key for r in rows) != ('chatgpt', 'codex', 'cursor', 'dot', 'grok'):
                raise ValueError('Unexpected inventory')
            self.registered = MappingProxyType({r.key: r for r in rows if r.status in ('found', 'shared')})
            return dict(serial=serial, status='ok', items=[r.public() for r in rows])
        except Exception:
            # Do not expose native errors, file paths or a previous inventory.
            self.registered = MappingProxyType({})
            return dict(serial=serial, status='unavailable')
