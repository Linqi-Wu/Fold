"""Display-only snapshots for the file picker. Never evidence or file authority."""
from math import isfinite
from collections.abc import Callable


_INTERVAL = 2.0


def serial(message) -> int:
    """Accept only the picker's exact two-key request; zero is never a request ID."""
    if (type(message) is not dict or message.keys() != {'action', 'serial'}
            or any(type(k) is not str for k in message)
            or type(message['action']) is not str or message['action'] != 'refreshFiles83'):
        return 0
    value = message['serial']
    return value if type(value) is int and 1 <= value <= 2147483647 else 0


def may_change(message) -> bool:
    """Hint for completed worker tasks. Unknown actions may have changed files."""
    if type(message) is not dict or type(message.get('action')) is not str:
        return True
    action = message['action']
    if action in ('reject', 'cancel', 'reviewAgreement'):
        return False
    return not (action == 'ask' and (message.get('preview') is True or message.get('mode') == 'chat'))


def _snapshot(files) -> tuple[str, ...]:
    # The workspace listing function owns path validation and ordering.
    if type(files) is not list or len(files) > 100:
        raise ValueError('Invalid workspace list')
    if any(type(n) is not str for n in files):
        raise ValueError('Invalid workspace names')
    return tuple(files)


def _time(now):
    if type(now) not in (float, int) or not isfinite(now):
        raise ValueError('Expected a finite monotonic timestamp')
    return now


class View:
    """One monitor's latest display list; the caller supplies a monotonic clock."""
    __slots__ = ('_names', '_due')

    def __init__(self, initial_files: list[str], now: float):
        self._names = _snapshot(initial_files)
        self._due = _time(now) + _INTERVAL

    def due(self, now: float) -> bool:
        """Polling the deadline consumes no refresh and never moves it forward."""
        now = _time(now)
        return self._due is None or now >= self._due

    def read(self, now: float, load: Callable[[], list[str]], *, force: bool = False) -> list[str]:
        """Refresh on demand or after two seconds, never on a state-only cache hit."""
        due = self.due(now)
        if type(force) is not bool:
            raise ValueError('Expected a boolean refresh flag')
        if force or due:
            # Even a failed *early* manual refresh must be retried next poll.
            self._due = None
            self._names = _snapshot(load())
            self._due = now + _INTERVAL
        return list(self._names)
