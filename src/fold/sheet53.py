"""A small, closed worksheet algebra. Only in-memory values enter or leave it."""
from fractions import Fraction
import math
import operator
import re
from unicodedata import normalize


SPEC = """仅输出 JSON 表格计划，例如
{"table":0,"join":{"table":1,"on":["料号","编号"],"how":"inner"},"where":["eq","$状态","有效"],"distinct":["单号"],"group":["组"],"select":[["组","$组"],["金额",["round",["sum",["mul","$数量","$right.单价"]],2]]],"order":[["金额","desc"]]}
按示例顺序执行，仅 select 必填，每项为[输出列名,表达式]。table 从0起默认0。join 用[左键,右键]精确匹配唯一右键，inner 默认，left 未匹配补 null。distinct 按指定列保留首行。order 按输出列 asc/desc。
表达式用 "$列名"、"$right.右列名"、常量或前缀数组。二元 add/sub/mul/div、round(值,0至8位四舍五入)、eq/ne/gt/ge/lt/le、and/or，一元 not、num(文本转数值)，["if",条件,真值,假值]。算术和大小比较接收十进制数字文本。编号直接引用，数值列请用 num 转换后排序。
有 group 才能聚合，[] 表全表。聚合外仅引用分组列。sum/avg/min/max 用一个数值表达式，unique 计非空不同值，count 计非空值，["count"] 计行。勿写公式、代码、文件或网址。"""


def _require(ok, message="表格计划的字段或格式不正确。"):
    if not ok:
        raise ValueError(message)


def _object(obj, allowed, required):
    _require(type(obj) is dict and len(obj) <= len(allowed))
    _require(all(type(k) is str and k in allowed for k in obj) and required <= obj.keys())


def _array(items, least=1, most=24):
    _require(type(items) is list and least <= len(items) <= most)
    return items


def _bounded(n):
    _require(abs(n) < 10**15 and n.denominator.bit_length() <= 512,
             "数值超出精度或范围，请先缩小数值或明确舍入位数。")
    return n


_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,16})?")


def _num(x):
    if type(x) is Fraction:
        return x
    _require(type(x) is str and _DECIMAL.fullmatch(x), "数值为空、格式不确定或不是十进制数。")
    return _bounded(Fraction(x))


def _scalar(x):
    if x is None:
        return x
    if type(x) in (int, float):
        _require(abs(x) < 10**15 and math.isfinite(x), "需要有限数值，长编号应为文本。")
        return _bounded(Fraction(str(x)))
    _require(type(x) is str and len(x) <= 500, "单元格类型不支持或文本过长。")
    if x.startswith("-") and _DECIMAL.fullmatch(x):
        return _num(x)  # Office readers may stringify signed numbers.
    _require(all(c.isprintable() or c in "\r\n\t" for c in x)
             and not normalize("NFKC", x).lstrip().startswith(("=", "+", "-", "@")),
             "拒绝公式或不可见控制字符。")
    return x


def _cell(x):
    _require(type(x) is not bool, "请用 if 将条件转换为输出值。")
    if type(x) is not Fraction:
        return x
    if x.denominator == 1:
        return x.numerator
    result = float(x)
    _require(abs(result) < 10**15 and abs(Fraction(str(result)) - x) <= Fraction(1, 10**12),
             "结果精度不足，请指定舍入位数。")
    return result


def _names(names, available=None):
    limit = 80 if available is None else 80 + len("right.")
    _require(all(type(k) is str and 0 < len(k) <= limit and k.strip() == k for k in names))
    if available is None:
        _require(all(_scalar(k) == k and not k.startswith(("$", "right.")) for k in names),
                 "请使用无公式且不带保留前缀的表头。")
    else:
        _require(all(k in available for k in names), "找不到指定列。")
    _require(len({normalize("NFKC", k).casefold() for k in names}) == len(names), "列名重复或含义不清。")
    return names


def _table(table):
    _array(table, 2, 100)
    header = _names(_array(table[0]))
    rows = []
    for row in table[1:]:
        _array(row, len(header), len(header))
        rows.append(dict(zip(header, map(_scalar, row))))
    return header, rows


def _uniform(values):
    _require(all(v is not None and (type(v) is not str or (v and v.strip() == v)) for v in values)
             and len({type(v) for v in values}) <= 1, "键列为空、首尾含空白或类型不一致。")


def _join(spec, tables, index, header, rows):
    _object(spec, {"table", "on", "how"}, {"table", "on"})
    j, how = spec["table"], spec.get("how", "inner")
    _require(type(j) is int and 0 <= j < len(tables) and j != index)
    _require(type(how) is str and how in ("inner", "left"))
    other, data = tables[j]
    a, b = _array(spec["on"], 2, 2)
    _names([a], header)
    _names([b], other)
    _uniform([r[a] for r in rows] + [r[b] for r in data])
    lookup = {r[b]: r for r in data}
    _require(len(lookup) == len(data), "右表关联键不唯一，不能确定匹配行。")
    joined = []
    for row in rows:
        match = lookup.get(row[a])
        if match is not None or how == "left":
            extra = {"right." + k: match[k] if match is not None else None for k in other}
            joined.append({**row, **extra})
    return header + ["right." + k for k in other], joined


def _buckets(rows, keys):
    for k in keys:
        _uniform([row[k] for row in rows])
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), []).append(row)
    return groups.values()


_MATH = {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "div": operator.truediv}
_COMPARE = {"eq": operator.eq, "ne": operator.ne, "gt": operator.gt, "lt": operator.lt,
            "ge": operator.ge, "le": operator.le}
_AGG = {"count", "unique", "sum", "min", "max", "avg"}
_ARITY = {**dict.fromkeys([*_MATH, *_COMPARE, "round", "and", "or"], 2),
          "not": 1, "num": 1, "if": 3}


def _aggregate(op, values):
    if op in ("count", "unique"):
        items = [v for v in values if v not in (None, "")]
        if op == "unique":
            _uniform(items)
            items = set(items)
        return Fraction(len(items))
    nums = list(map(_num, values))
    if op in ("min", "max"):
        return (min if op == "min" else max)(nums)
    total = Fraction(0)
    for n in nums:
        total = _bounded(total + n)
    return _bounded(total / len(nums)) if op == "avg" else total


def _predicate(value):
    _require(type(value) is bool, "筛选和条件必须使用逻辑表达式。")
    return value


def _operation(op, args):
    x = args[0]
    if op == "num":
        return _num(x)
    if op == "not":
        return not _predicate(x)
    y = args[1]
    if op in _COMPARE:
        if x is None or y is None:
            _require(op in ("eq", "ne"), "空值不能比较大小。")
        elif type(x) is not type(y) or (op not in ("eq", "ne") and type(x) is str
                                       and (_DECIMAL.fullmatch(x) or _DECIMAL.fullmatch(y))):
            # Office readers may deliver both quantities as text. Keep text IDs exact for equality.
            x, y = _num(x), _num(y)
        return _COMPARE[op](x, y)
    x, y = _num(x), _num(y)
    if op == "round":
        _require(y.denominator == 1 and 0 <= y <= 8, "舍入位数必须是 0 到 8 的整数。")
        scale = 10 ** int(y)
        units = math.floor(abs(x) * scale + Fraction(1, 2))
        return _bounded(Fraction(-units if x < 0 else units, scale))
    _require(op != "div" or y != 0, "不能除以零。")
    return _bounded(_MATH[op](x, y))


class _Expressions:
    """Validate all branches once, including unused branches. No parsed source code."""

    def __init__(self, header):
        self.header = header
        self.nodes = 0
        self.references = 0

    def build(self, expr, group=None, depth=0):
        self.nodes += 1
        _require(depth <= 12 and self.nodes <= 256, "表达式层数或总长度超限。")
        if type(expr) is str and expr.startswith("$"):
            _require(len(expr) <= 1 + len("right.") + 80)
            k = expr[1:]
            _require(k in self.header and (group is None or k in group), "列不存在或未列入分组。")
            self.references += 1
            return lambda row, batch: row[k]
        if type(expr) is not list:
            value = _scalar(expr)
            if type(value) is str:
                _require(not re.search(r"(?i)://|^[a-z]:[\\/]|^[/\\]", value), "不能引用外部资源。")
            return lambda row, batch: value
        _array(expr, 1, 4)
        op, *params = expr
        _require(type(op) is str and len(op) <= 8)
        if op in _AGG:
            _require(group is not None, "需要 group，且不能嵌套聚合。")
            if op == "count" and not params:
                self.references += 1
                return lambda row, batch: Fraction(len(batch))
            _require(len(params) == 1)
            inner = self.build(params[0], None, depth + 1)
            return lambda row, batch: _aggregate(op, [inner(r, None) for r in batch])
        _require(_ARITY.get(op) == len(params), "运算符未知或参数个数有误。")
        children = [self.build(p, group, depth + 1) for p in params]
        # Short-circuiting allows explicit guards around missing values and zero divisors.
        if op == "if":
            cond, yes, no = children
            return lambda r, b: (yes if _predicate(cond(r, b)) else no)(r, b)
        if op == "and":
            return lambda r, b: all(_predicate(f(r, b)) for f in children)
        if op == "or":
            return lambda r, b: any(_predicate(f(r, b)) for f in children)
        return lambda r, b: _operation(op, [f(r, b) for f in children])


def execute(plan: dict, tables: list) -> list:
    """Run a bounded JSON plan against complete source tables. Never mutate inputs."""
    _object(plan, {"table", "join", "where", "distinct", "group", "select", "order"}, {"select"})
    sources = [_table(t) for t in _array(tables, 1, 5)]
    index = plan.get("table", 0)
    _require(type(index) is int and 0 <= index < len(sources))
    header, rows = sources[index]
    if "join" in plan:
        header, rows = _join(plan["join"], sources, index, header, rows)
    compiler = _Expressions(header)
    if "where" in plan:
        test = compiler.build(plan["where"])
        rows = [r for r in rows if _predicate(test(r, None))]
    _require(rows, "关联或筛选后没有匹配行，请确认条件。")
    if "distinct" in plan:
        keys = _names(_array(plan["distinct"]), header)
        rows = [batch[0] for batch in _buckets(rows, keys)]
    group = _names(_array(plan["group"], 0), header) if "group" in plan else None
    batches = _buckets(rows, group) if group is not None else ([r] for r in rows)
    fields = [_array(pair, 2, 2) for pair in _array(plan["select"])]
    labels = _names([k for k, _ in fields])
    before = compiler.references
    project = [compiler.build(expr, group) for _, expr in fields]
    _require(compiler.references > before, "输出必须使用来源列或行数。")
    data = [[f(batch[0], batch) for f in project] for batch in batches]
    if "order" in plan:
        order = [_array(pair, 2, 2) for pair in _array(plan["order"])]
        _names([k for k, _ in order], labels)
        for k, direction in reversed(order):
            _require(type(direction) is str and direction in ("asc", "desc"))
            col = labels.index(k)
            _uniform([r[col] for r in data])
            data.sort(key=operator.itemgetter(col), reverse=direction == "desc")
    return [labels] + [[_cell(x) for x in row] for row in data]
