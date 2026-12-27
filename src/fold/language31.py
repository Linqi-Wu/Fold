"""Display language is independent of planner prompts and user data."""
import ctypes
import json
from pathlib import Path
from model_config import ConfigError, _safe, _write

OPTIONS=('auto','zh','en')

def windows_ui():
    try:
        code=ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return 'zh' if code & 0x3ff == 4 else 'en'
    except (AttributeError,OSError):
        return 'en'

def preference(directory,choice=None):
    path=Path(directory)/'language.json'
    system=windows_ui()
    state=dict(system=system,choice='auto',error=False)
    try:
        for folder in reversed(path.parents):_safe(folder)
        _safe(path)
        if choice is not None:
            if choice not in OPTIONS:raise ConfigError('language')
            _write(path,{'choice':choice})
        elif path.exists():
            if path.stat().st_size>128:raise ValueError()
            obj=json.loads(path.read_text(encoding='utf8'))
            if type(obj) is not dict or obj.get('choice') not in OPTIONS:raise ValueError()
            choice=obj['choice']
        state['choice']=choice or 'auto'
    except (OSError,ValueError):
        state['error']=True
    return state
