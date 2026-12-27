"""Parse only a whole, consistently formatted numeric column. Preserve labels and the original sheet."""
import re

NUMBER=re.compile(r'(?P<currency>￥)?(?P<minus>-)?(?P<number>(?:0|[1-9][0-9]{0,8}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,2})(?:\.[0-9]{1,4})?)')
MONEY=re.compile(r'金额|净额|总额|销售额|实收|支出|收入|余额|费用|成本|利润|应收|应付|收款|付款|货款|退款|营收|(?:amount|revenue|cost|price)\b',re.I)


def parse(value,heading):
    if type(value)!=str or not 0<len(value)<=32:return None
    brackets=value.startswith('(') and value.endswith(')')
    m=NUMBER.fullmatch(value[1:-1] if brackets else value)
    if not m or (brackets and m['minus']):return None
    if (brackets or m['currency'] or ',' in value) and not MONEY.search(heading):return None
    sign='-' if brackets or m['minus'] else ''
    return m['currency'] or '',sign+m['number'].replace(',','')


def column(grid,index):
    name=grid[0][index]
    result=[]
    unit=None
    for row in grid[1:]:
        if index>=len(row):return None
        pair=parse(row[index],name)
        if not pair or unit is not None and unit!=pair[0]:return None
        unit=pair[0]
        result.append(pair[1])
    return result or None


def numeric(grid):
    return [n for i,n in enumerate(grid[0]) if column(grid,i) is not None]


def normalize(grid,measure):
    """Convert the selected measure only after the whole column passes the same grammar."""
    j=grid[0].index(measure)
    values=column(grid,j)
    if values is None:raise ValueError('合计列需要一致的数值格式，请检查千位分隔符、金额单位和负数。')
    return [list(grid[0])]+[[*row[:j],number,*row[j+1:]] for row,number in zip(grid[1:],values)]
