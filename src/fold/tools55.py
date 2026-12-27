"""Compile a complete, explicit, single-sheet request to a replayable sheet53 plan.

The caller binds source and destination files and handles approval. Unrecognized
clauses deliberately leave the request to the normal reasoning path.
"""
from decimal import Decimal
import re

import sheet53


# Labels are delimited. Punctuation inside a label cannot create a new clause.
_NAME = r"[\w（）() -]{1,48}"
_COL = rf"「({_NAME})」"
_LIST = rf"「{_NAME}」(?:(?:、|和|及)?「{_NAME}」){{0,23}}"
_FILE = rf"(?:「{_NAME}\.xlsx」|[\w（）()\-]{{1,48}}\.xlsx)"
_SOURCE = re.compile(rf"(?:仅|只)?(?:根据|参照|依据|从|使用|读取)({_FILE})(?:中|里)?", re.I)
_TARGET = re.compile(rf"(?:生成|新建|创建|输出为|另存为|保存为|整理成|交付物为)(?:一张|一份)?({_FILE})", re.I)
_NUMBER = r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,12})?"
_CMP = {"为": "eq", "等于": "eq", "=": "eq", "不等于": "ne", "大于": "gt", ">": "gt",
        "小于": "lt", "<": "lt", "不小于": "ge", "大于等于": "ge", ">=": "ge", "≥": "ge",
        "不大于": "le", "小于等于": "le", "<=": "le", "≤": "le"}
_PRED = rf"{_COL}\s*({'|'.join(_CMP)})\s*(「{_NAME}」|{_NUMBER})"
_FILTER = re.compile(rf"(?:只保留|仅保留|筛选出?|只取|仅取){_PRED}(?:并?且{_PRED})?(?:的(?:记录|行|数据))?")
_WINNER = r"保留第一条|保留首条|保留首次出现的记录"
_DISTINCT = re.compile(rf"按({_LIST})去重({_WINNER})?")
_OP = {"+": "add", "加上": "add", "-": "sub", "减去": "sub", "*": "mul", "×": "mul",
       "乘以": "mul", "/": "div", "÷": "div", "除以": "div"}
_ROUND = r"(?:（四舍五入保留([0-8])位小数）)?"
_DERIVE = re.compile(rf"(?:计算|新增列?)?{_COL}\s*(?:=|＝|等于)\s*{_COL}\s*"
                     rf"({'|'.join(map(re.escape, _OP))})\s*(「{_NAME}」|{_NUMBER}){_ROUND}")
_GROUP = re.compile(rf"按({_LIST})分组")
_AGG = {"合计": "sum", "总和": "sum", "求和": "sum", "平均值": "avg", "均值": "avg",
        "最大值": "max", "最小值": "min", "去重数": "unique", "非空数": "count"}
_REDUCE = re.compile(rf"(?:求|计算|统计)?{_COL}的?({'|'.join(_AGG)})(?:为|记为|命名为){_COL}{_ROUND}")
_COUNT = re.compile(rf"(?:统计)?(?:行数|记录数)(?:为|记为|命名为){_COL}")
_PROJECT = re.compile(rf"(?:输出列|输出字段|列顺序|表头|保留列|列名|输出|从左到右)(?:依次)?(?:为|是|：|:)?({_LIST})")
_DIR = {"升序": "asc", "降序": "desc", "从小到大": "asc", "从大到小": "desc",
        "由低到高": "asc", "由高到低": "desc"}
_ORDER = re.compile(rf"(再)?按{_COL}(?:进行)?({'|'.join(_DIR)})(?:排列|排序)?")


class _Unsupported(Exception):
    """A valid request may have semantics outside this grammar."""


def _need(ok):
    if not ok:
        raise _Unsupported


def _literal(text):
    if "." not in text:
        return int(text)
    value = float(text)
    _need(Decimal(str(value)) == Decimal(text))
    return value


def _round(expr, places):
    return ["round", expr, int(places)] if places is not None else expr


def _labels(text):
    names = re.findall(_COL, text)
    _need(len(names) == len(set(names)))
    return names


def _clauses(goal):
    text = goal.strip().removesuffix("。")
    text = re.sub(r'“([^“”「」"\n]+)”|"([^“”「」"\n]+)"',
                  lambda m: "「" + (m[1] or m[2]) + "」", text)
    parts = re.split(r"[，,。；;\n]", text)
    _need(1 <= len(parts) <= 32)
    complete = []
    for raw in parts:
        part = raw.strip().removeprefix("请").strip()
        _need(part)
        if complete and re.fullmatch(_WINNER, part) and _DISTINCT.fullmatch(complete[-1]):
            complete[-1] += part
        else:
            complete.append(part)
    return complete


def _check_keys(plan, columns, numeric):
    for key in set(plan.get("distinct", [])) | set(plan.get("group", [])):
        values = columns[key]
        _need(all(type(x) in (int, float) for x in values) or
              all(type(x) is str and x and x.strip() == x and not x.startswith("-") for x in values))
        if key in numeric and type(values[0]) is str:
            # Numeric projection must not merge distinct textual identities such as 1 and 1.0.
            _need(len(set(values)) == len(set(map(Decimal, values))))


def _compile(goal, table):
    names = table[0]
    _need(all(type(k) is str for k in names) and len(set(names)) == len(names))
    columns = {name: [row[i] for row in table[1:]] for i, name in enumerate(names)}
    numeric = set()

    def number(name):
        _need(name in columns and all(type(x) in (int, float)
              or (type(x) is str and re.fullmatch(_NUMBER, x)) for x in columns[name]))
        numeric.add(name)
        return "$" + name

    def predicate(name, op, raw):
        _need(name in columns)
        if raw.startswith("「"):
            value = raw[1:-1]
            _need(_CMP[op] in ("eq", "ne") and value in columns[name]
                  and all(type(v) is str and v and v.strip() == v for v in columns[name]))
            return [_CMP[op], "$" + name, value]
        return [_CMP[op], ["num", number(name)], _literal(raw)]

    plan, derived, aggregates = {}, {}, {}
    consumed = set()
    output = source = target = None
    order = []
    rank = 0
    first = False
    for part in _clauses(goal):
        if m := _SOURCE.fullmatch(part):
            _need(source is None and rank == 0)
            source = m[1].strip("「」").casefold()
            continue
        if m := _TARGET.fullmatch(part):
            _need(target is None)
            target = m[1].strip("「」").casefold()
            continue
        if m := _FILTER.fullmatch(part):
            _need(rank == 0)
            rank = 1
            condition = predicate(*m.groups()[:3])
            if m[4]:
                condition = ["and", condition, predicate(*m.groups()[3:])]
            plan["where"] = condition
        elif m := _DISTINCT.fullmatch(part):
            _need(rank < 2)
            rank = 2
            plan["distinct"] = _labels(m[1])
            _need(set(plan["distinct"]) <= columns.keys())
            first = bool(m[2])
        elif m := _DERIVE.fullmatch(part):
            label, left, op, right, digits = m.groups()
            _need(rank <= 3 and label not in columns and label not in derived)
            rank = 3
            rhs = number(right[1:-1]) if right.startswith("「") else _literal(right)
            derived[label] = _round([_OP[op], number(left), rhs], digits)
        elif m := _GROUP.fullmatch(part):
            _need(rank < 4)
            rank = 4
            plan["group"] = _labels(m[1])
            _need(set(plan["group"]) <= columns.keys())
        elif m := _REDUCE.fullmatch(part):
            key, fn, label, digits = m.groups()
            _need(rank <= 5 and label not in columns and label not in derived and label not in aggregates)
            rank = 5
            op = _AGG[fn]
            if key in derived:
                expr = derived[key]
                consumed.add(key)
            elif op in ("unique", "count"):
                _need(key in columns)
                expr = "$" + key
            else:
                expr = number(key)
            aggregates[label] = _round([op, expr], digits)
        elif m := _COUNT.fullmatch(part):
            _need(rank <= 5 and m[1] not in columns and m[1] not in derived and m[1] not in aggregates)
            rank = 5
            aggregates[m[1]] = ["count"]
        elif m := _PROJECT.fullmatch(part):
            _need(output is None)
            rank = 6
            output = _labels(m[1])
        elif m := _ORDER.fullmatch(part):
            _need(bool(order) == bool(m[1]) and not any(k == m[2] for k, _ in order))
            rank = 6
            order.append([m[2], _DIR[m[3]]])
        else:
            raise _Unsupported

    _need(output and not (source and source == target))
    if "distinct" in plan and not first:
        # Without a winner rule, picking a representative could silently change values.
        _need(not aggregates and set(output) == set(plan["distinct"]))
    if aggregates:
        keys = set(plan.setdefault("group", []))
        _need(set(output) == keys | aggregates.keys() and consumed == derived.keys())
        expressions = aggregates
    else:
        _need("group" not in plan and derived.keys() <= set(output) <= columns.keys() | derived.keys())
        expressions = derived
    if order:
        for key, _ in order:
            _need(key in output)
            if key not in expressions:
                # Never guess a locale, natural sort order or date format.
                number(key)
        plan["order"] = order
    _check_keys(plan, columns, numeric)

    def project(key):
        if key in expressions:
            return expressions[key]
        if key in numeric:
            return ["num", "$" + key]
        return "$" + key

    plan["select"] = [[k, project(k)] for k in output]
    return plan


def solve(goal: str, tables: list, kind: str):
    """Return (plan, rows) for an exact match, None for all unsupported requests."""
    if (kind != ".xlsx" or type(goal) is not str or not 0 < len(goal) <= 1600
            or type(tables) is not list or len(tables) != 1):
        return None
    table = tables[0]
    if (type(table) is not list or not 2 <= len(table) <= 100 or type(table[0]) is not list
            or not 1 <= len(table[0]) <= 24 or any(type(row) is not list or len(row) != len(table[0])
                                                 for row in table)):
        return None
    try:
        plan = _compile(goal, table)
    except _Unsupported:
        return None
    return plan, sheet53.execute(plan, tables)
