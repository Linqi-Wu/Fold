"""Recognize one explicit reply naming a new TXT or Markdown file.

A name is not consent to rename or overwrite anything. The caller binds the
reply to a pending chat and checks availability before a fresh approval.
"""
import re
import unicodedata

import literal68


_ZH = r'新的?文件的?(?:名称|名字|名)'
_EN = r'(?ai:(?:the +)?(?:new +file *name|name +(?:for|of) +(?:the +)?new +file))'
_REPLY = re.compile(
    rf'(?:{_ZH} *(?:(?:是|为|如下|就?叫做?|就?用) *[:：]?|[:：])'
    rf'|{_EN}(?: +(?ai:is|should +be)(?= |[:：]|{literal68._OPEN}) *[:：]?| *[:：]))'
    rf' *{literal68._TARGET}{literal68._END}', re.I)

# Reserve the label even when the separator, quotes, or proposed name are
# incomplete. Do not intercept a complete task which mentions it later.
_LABEL = re.compile(rf'(?:{_ZH}|{_EN}(?![A-Za-z0-9_]))')
_HINT = re.compile(
    rf'^(?:是|为|如下|就?[叫用]|改[为成]|[:=]|{literal68._OPEN}|'
    r'(?ai:is|should|will)\b)|[\\/]|\.\w')
# Without quotes an apparent choice or instruction is not an exact basename.
_AMBIGUOUS = re.compile(
    r'或|还是|二选一|改名|重命名|改为|改成|^(?:不是|不要|不用|禁止|如果|假如)|'
    r'(?:先|再|并|然后|随后|顺便)(?:将|把|删除|发送|上传|覆盖|转发|提交|运行|打开|执行)')


def labelled(text: str) -> bool:
    """A leading filename reply marker, including malformed attempts."""
    if type(text) is not str:
        return False
    # Normalization is solely for reserving a malformed reply. The actual
    # filename is validated from the original, never this copy.
    visible = ''.join(c for c in text if c.isprintable() or c.isspace())
    view = ' '.join(unicodedata.normalize('NFKC', visible).split())
    match = _LABEL.match(view)
    if not match:
        return False
    rest = view[match.end():].lstrip()
    return not rest or bool(_HINT.search(rest))


def parse(text: str) -> str | None:
    """Return one unchanged safe basename, or None without guessing a name."""
    if type(text) is not str or not 0 < len(text) <= 1600 or not text.isprintable():
        return None
    match = _REPLY.fullmatch(text.strip(' '))
    if not match:
        return None
    raw = match['target']
    try:
        name = literal68._target(raw)
    except ValueError:
        return None
    stem = unicodedata.normalize('NFKC', name.rsplit('.', 1)[0])
    if literal68._INJECT.search(stem) or (name == raw and _AMBIGUOUS.search(stem)):
        return None
    return name
