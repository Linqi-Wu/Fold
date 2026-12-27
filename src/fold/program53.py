"""Translate approved workbook evidence to two bounded, replayable projections."""
import json
import re
from decimal import Decimal
from hashlib import sha256

from evidence40 import UNTRUSTED
from planning import dumps
from quality42 import NeedsInput, reconcile
import ledger52
import sheet53


GUIDE = (
    '为用户指定的新表设计纯计算计划。需要数字的文本列用 num，编号原样引用。'
    '每个常量须有材料或任务依据。只在用户要求时四舍五入。先核对单位、筛选条件、空值与关联键。'
    '不能猜测缺项，不能改变来源、文件名或权限。' + sheet53.SPEC
)
FALLBACK = '\n仅当该语言无法表达任务时，改为以下纯文本计划，不要混用两种格式。\n'
REPAIRABLE = {'计划格式不完整。', '表格计划的字段或格式不正确。', '找不到指定列。',
              '列不存在或未列入分组。', '需要 group，且不能嵌套聚合。',
              '运算符未知或参数个数有误。', '请用 if 将条件转换为输出值。'}


def inputs(req, corpus):
    if (req.kind != '.xlsx' or not 1 <= len(corpus.tables) <= 5 or
            ledger52.REDACT.search(req.goal) or any(len(book) != 1 for book in corpus.tables)):
        return []
    tables = [book[0]['rows'] for book in corpus.tables]
    if any(not 2 <= len(t) <= 100 or not 1 <= len(t[0]) <= 24 or
           any(UNTRUSTED.search(dumps(row)) for row in t) for t in tables):
        return []
    return tables


def _pairs(pairs):
    if len(dict(pairs)) != len(pairs):
        raise NeedsInput('计划中同一规则出现多次，无法确定应采用哪一项。')
    return dict(pairs)


def _invalid(_):
    raise NeedsInput('无法确认非有限数值。')


def parse(text):
    if len(text) > 5000 or UNTRUSTED.search(text):
        raise NeedsInput('表格计划超出可核对的范围。')
    try:
        return json.loads(text, object_pairs_hook=_pairs, parse_constant=_invalid)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('计划格式不完整。') from exc


def _ground(plan, goal, corpus):
    # Inspect only operands of a successfully type-checked plan. Source values belong
    # in column references. A numeric factor cannot be copied from an arbitrary row.
    terms = goal + '\n' + '\n'.join(corpus.docs.values())
    numbers = {Decimal(x) for x in re.findall(r'(?<![\d.])-?\d+(?:\.\d+)?(?!\d)', terms)}
    numbers.update((0, 1))
    for places in re.findall(r'(?:保留|精确到|四舍五入到|小数点后)([零一二两三四五六七八])位', terms):
        numbers.add('零一二三四五六七八'.index(places.replace('两', '二')))
    if '%' in terms or '百分' in terms:
        numbers.add(100)
    source = {str(cell) for book in corpus.tables for tab in book for row in tab['rows'][1:] for cell in row}
    def check(expr):
        if isinstance(expr, list):
            for child in expr[1:]:
                check(child)
        elif isinstance(expr, str):
            if not expr.startswith('$') and expr not in terms and expr not in source:
                raise NeedsInput('表格规则包含没有依据的文字，请确认筛选条件。')
        elif expr is not None and Decimal(str(expr)) not in numbers:
            raise NeedsInput('请确认计算常量、单位或小数位数，当前规则缺少依据。')
    if 'where' in plan:
        check(plan['where'])
    for _, expr in plan['select']:
        check(expr)
    if len(corpus.tables) > 1 and 'join' not in plan and re.search('关联|联表|跨表|两表匹配', goal):
        raise NeedsInput('跨表计算缺少关联，请确认两张表使用的对应列。')
    _check_order(plan, goal)


def _check_order(plan, goal):
    # An explicit output-column ordering is independently checkable even if both
    # model calls make the same mistake. Ignore ambiguous or negated clauses.
    directions = {'升序':'asc', '降序':'desc', '从大到小':'desc', '从小到大':'asc',
                  '由高到低':'desc', '由低到高':'asc'}
    labels = sorted((label for label,_ in plan['select']), key=len, reverse=True)
    rule = re.compile(r'(?:^|[，,。；;])\s*(?:请|最后|首先|先|再|然后)?按[「“"]?(' +
                      '|'.join(map(re.escape, labels)) + r')[」”"]?(?:进行)?(' +
                      '|'.join(directions) + r')')
    expected = [[m[1], directions[m[2]]] for m in rule.finditer(goal)]
    if expected and plan.get('order', [])[:len(expected)] != expected:
        raise NeedsInput('计算计划与指定的列名或排序方向不符，未写入。')


def calculate(req, corpus, tables, plan):
    rows = sheet53.execute(plan, tables)
    _ground(plan, req.goal, corpus)
    check_sorted_values(req.goal, rows)
    ledger52.verify(req, corpus, rows)
    return rows


def check_sorted_values(goal, rows):
    """Check actual numbers independently of two plans agreeing on lexical order."""
    if len(rows)<2:return
    labels=rows[0]
    match=re.search(r'(?:^|[，,。；;\n])\s*(?:请|最后|首先|先|然后)?按(?:照)?\s*[「“"]?'
                    r'([\w（）() -]{1,48}?)[」”"]?\s*(?:进行)?'
                    r'(升序|降序|从小到大|从大到小|由低到高|由高到低)(?:排序|排列)?(?=[，,。；;\n]|$)',goal)
    if not match:return
    label=match[1].strip()
    if label not in labels and label.endswith('列'):label=label[:-1]
    if label not in labels or re.search(r'编号|代码|编码|号码|证件|序列号|账号|邮编|ID$',label,re.I):return
    values=[r[labels.index(label)] for r in rows[1:]]
    if not all(re.fullmatch(r'-?(?:0|[1-9]\d*)(?:\.\d+)?',str(v)) for v in values):return
    numbers=[Decimal(str(v)) for v in values]
    if numbers!=sorted(numbers,reverse=match[2] in ('降序','从大到小','由高到低')):
        raise NeedsInput('实际数值顺序与指定排序不符，未写入。')
    compared=re.search(r'(?:筛选出?|只保留|仅保留|只取|仅取)\s*[「“"]?'+re.escape(label)+
                       r'[」”"]?\s*(?:不?[大小]于(?:等于)?|>=?|<=?|≥|≤)\s*-?\d',goal)
    if ((compared or re.search(r'数|金额|单价|价格|合计|总计|重量|时长|成本|得分|分值|余额|库存',label))
            and any(type(v) is str for v in values)):
        raise NeedsInput('数值排序列含文本，请核对单元格类型。')


def propose(req, corpus, material, fallback, infer, strip, event):
    """One repair budget across both requests. Never repair a business disagreement."""
    tables = inputs(req, corpus)
    if not tables:
        return None, None
    body = material + '\n表索引按材料中表格出现的次序从0开始，跳过文本资料。'
    plans = []
    repaired = False
    for index in range(2):
        system = (GUIDE + FALLBACK + fallback if index == 0 else
                  '独立从原文逐列核算，特别检查排除项、排序、分组与重复值。' + GUIDE)
        raw = strip(infer(system, body, 1050))
        if not index and re.match(r'^(?:REF|NEED)(?:\s|$)', raw):
            return None, raw
        while True:
            event('workspace program proposal ' + sha256(raw.encode()).hexdigest())
            try:
                plan = parse(raw)
                rows = calculate(req, corpus, tables, plan)
                break
            except NeedsInput:
                raise
            except (ValueError, ArithmeticError, TypeError, RecursionError) as exc:
                if repaired or str(exc) not in REPAIRABLE:
                    reason = str(exc)[:80] if type(exc) is ValueError else '无法验证计划。'
                    raise NeedsInput('未写入表格。' + reason + '请核对列名及计算条件。') from exc
                repaired = True
                event('workspace program structure repair')
                raw = strip(infer(GUIDE + '\n仅修正计划结构，勿放松任何条件。', body +
                                  '\n结构检查未通过，请从原文重建计划。\n' + str(exc), 1050))
        plans.append(plan)
        if index == 0:
            first = rows
        elif not reconcile(first, rows):
            raise NeedsInput('两次表格计算不一致，未写入。请核对筛选、关联、分组及排序条件。')
    event('workspace program projections agreed')
    return (dumps(first), plans), None


def replay(req, corpus, plans, content):
    tables = inputs(req, corpus)
    if not tables or type(plans) is not list or len(plans) != 2:
        raise ValueError('缺少原始表格计划。')
    expected = json.loads(content)
    for plan in plans:
        if not reconcile(calculate(req, corpus, tables, plan), expected):
            raise ValueError('表格计划复算与成品不符。')
