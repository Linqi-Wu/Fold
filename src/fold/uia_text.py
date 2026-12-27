# Extracted from CursorTouch/Windows-MCP b4733e65edf49b401cb3dd507e6a8ef1daa4284d
# src/windows_mcp/desktop/utils.py. MIT, see Windows-MCP-LICENSE.md.
import re

_PRIVATE_USE_RE = re.compile(
    r'['
    r'\uE000-\uF8FF'          # BMP Private Use Area
    r'\U000F0000-\U000FFFFD'  # Supplementary Private Use Area-A
    r'\U00100000-\U0010FFFD'  # Supplementary Private Use Area-B
    r']+'
)


def remove_private_use_chars(text: str) -> str:
    """Remove Unicode Private Use Area characters that may cause rendering issues."""
    return _PRIVATE_USE_RE.sub('', text)


_SURROGATE_RE = re.compile(r'[\ud800-\udfff]')


def repair_surrogates(text: str) -> str:
    """Combine UTF-16 surrogate pairs into real characters, replacing unpaired ones."""
    if not _SURROGATE_RE.search(text):
        return text

    out: list[str] = []
    i = 0
    end = len(text)
    while i < end:
        code = ord(text[i])
        if 0xD800 <= code <= 0xDBFF and i + 1 < end:
            low = ord(text[i + 1])
            if 0xDC00 <= low <= 0xDFFF:
                out.append(chr(0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)))
                i += 2
                continue
        out.append('\ufffd' if 0xD800 <= code <= 0xDFFF else text[i])
        i += 1
    return ''.join(out)
