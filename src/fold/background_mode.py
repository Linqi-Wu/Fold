"""Process-local focus policy. Only the desktop host enables it, before workers start."""
from threading import Event

_enabled=Event()

class ForegroundRequired(ValueError):
    """An approved task must wait for the user before it can take focus."""

def enabled():
    return _enabled.is_set()

def configure(value):
    if type(value) is not bool:raise ValueError('后台模式参数无效')
    if value:_enabled.set()
    else:_enabled.clear()

def interactive_only(operation):
    if enabled():
        raise ForegroundRequired('纯后台已阻止'+operation+'。需要前台操作时，请关闭右上角的「纯后台」再试。')

def protect_target(hwnd):
    if not enabled():return
    import win32gui
    front=win32gui.GetForegroundWindow()
    if not front or front==hwnd or win32gui.GetAncestor(front,3)==hwnd:
        raise ForegroundRequired('纯后台不会操作你正在使用的窗口。请先切回其他页面，再继续任务。')
