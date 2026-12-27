"""Narrow one-record clarification helpers for an already reviewed read-only job.

No authority is carried by the file number. The caller must revalidate the ticket,
source hashes, raw lines and matched conflict before using a confirmation.
"""
import re


_CONFIRM = re.compile(r"(?:第([1-6])份确认单条记录|File ([1-6]) confirm one record)[。.!！]?")
_LABEL = re.compile(r"[A-Za-z\u3400-\u9fff][A-Za-z0-9\u3400-\u9fff _-]{0,39}")


def parse(reply: str) -> int:
    """Return the one-based selection position, never a line number or replacement."""
    if type(reply) is not str:
        return 0
    match = _CONFIRM.fullmatch(reply)
    return int(match[1] or match[2]) if match else 0


def _identity(name):
    # This key is for detecting collisions only. It is never used to silently
    # equate a hyphen, underscore, space or non-ASCII case change during lookup.
    if type(name) is not str or not _LABEL.fullmatch(name) or name.strip() != name:
        return None
    return re.sub(r"[-_ ]", "", name).lower()


def eligible(lines: dict[str, list[int]], fields: list[str]) -> tuple[str, list[int]] | None:
    """Find exactly one repeated, unrequested label in original line coordinates.

    Inputs must preserve spelling and each physical occurrence. A document that
    cannot be interpreted unambiguously stays blocked.
    """
    if (type(lines) is not dict or type(fields) is not list or not 1 <= len(fields) <= 12
            or not len(fields) < len(lines) <= 16384):
        return None
    wanted = {}
    for field in fields:
        key = _identity(field)
        if not key or key in wanted:
            return None
        wanted[key] = field

    labels, used = set(), set()
    conflict = None
    for name, positions in lines.items():
        key = _identity(name)
        if not key or key in labels or type(positions) is not list or len(positions) not in (1, 2):
            return None
        labels.add(key)
        # project56 accepts at most 16,384 characters, including blank lines.
        last = 0
        for pos in positions:
            if type(pos) is not int or not last < pos <= 16384 or pos in used:
                return None
            used.add(pos)
            last = pos
        if key in wanted:
            expected = wanted[key]
            if len(positions) != 1:
                return None
            if name != expected and not (name.isascii() and expected.isascii() and name.lower() == expected.lower()):
                return None
        elif len(positions) == 2:
            if conflict is not None:
                return None
            conflict = (name, positions.copy())
    return conflict if wanted.keys() <= labels else None
