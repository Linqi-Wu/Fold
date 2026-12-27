"""Compile explicit delivery requirements to JSON. No access to evidence or tools."""
import json
import re
from decimal import Decimal, InvalidOperation


# Quoted text is data. A token can supply a literal or column name, never a rule.
_QUOTE = re.compile(r'「([^」\n]+)」|“([^”\n]+)”|《([^》\n]+)》|"([^"\n]+)"|‘([^’\n]+)’')
_TOKEN = r'§[0-9]+§'
_CONDITIONAL = re.compile(r'如果|假如|假设|若|除非|例如|举例|比如|示例|样例|尽量|建议|最好|争取|视情况|可能|酌情|[?？]')
_SOURCE = re.compile(r'^(?:原文|材料|资料|来源|原表|源文件|输入|文件|附件|◇)(?:里|中|的|上|内容|如下|显示|标明|要求|注明|写|记载|说|[：:])')
_PREFIX = re.compile(r'^(?:请|并且|同时|还要|另外|并|且|再|然后|最后|要求[：:]|格式要求[：:]){0,3}')
_NUMBER = r'(?:[0-9]{1,5}|[零〇一二两三四五六七八九十百千]{1,8})'
_MAX = r'不得超过|不能超过|不超过|不多于|最多|至多|上限为?|控制在|限'
_MIN = r'不得少于|不少于|最少|至少'
_EQ = r'必须恰好|必须为|恰好为?|正好|严格为|共计|总共|一共|只写|仅写|只用|只要|只留|仅保留|只保留|应有|写成|分成|分为|共|为|只输出|仅输出'
_BOUND = rf'(?P<op>{_MAX}|{_MIN}|{_EQ})?'
_TEXT = re.compile(
    rf'(?P<label>每行|每一行|每行字数|全文|正文|成品|回复|答案|字数|总字数|行数|正文行数|正文字数)?'
    rf'{_BOUND}(?P<n>{_NUMBER})(?:个)?(?P<unit>行|字|字符)?(?P<suffix>以内|之内|内|以上)?')
_ROWS = re.compile(
    rf'(?P<label>不含表头|除表头外|表头外|含表头|包括表头|数据行数?|数据条数|数据记录|记录数|数据)?'
    rf'(?:保留|输出|写入|限制为)?{_BOUND}'
    rf'(?:保留|输出|写入)?(?P<n>{_NUMBER})(?P<unit>行数据|条数据|条记录|行记录|行|条)?'
    rf'(?P<suffix>以内|之内|内|以上)?')
_HEADER = re.compile(r'(?:输出|结果|新表|最终)?(?:表头|列名|各列|列顺序|字段顺序)'
                     r'(?:依次|分别|固定|顺序|严格|必须|按|用|设为|为|是|叫|[：:]){1,8}(.+)')
_PHRASE = re.compile(r'(?:正文|全文|答案|回复|成品|内容|文中|结果|输出|表中)?'
                     r'(?P<verb>必须|务必|需要|须|要|不能|不得|不许|不要|禁止|不允许|不应|不可)'
                     r'(?:同时)?(?:包含|含有|出现|写出|提及|带有|包括)(?:短语|文字|字样|[：:])?'
                     rf'(?P<items>{_TOKEN}(?:(?:、|和|及|与|，|,|以及)?{_TOKEN})*)(?:字样|这几个字)?')
_DIRECTION = {'升序':'asc','从小到大':'asc','由小到大':'asc','从低到高':'asc','从早到晚':'asc',
              '降序':'desc','从大到小':'desc','由大到小':'desc','从高到低':'desc','从晚到早':'desc'}
_ORDER = re.compile(r'(?:先|再|然后|其次|最后)?(?:按照|按|以)?(.+?)'
                    r'('+'|'.join(_DIRECTION)+r')(?:排列|排序|排|列出)?')
_DISTINCT = re.compile(r'(?:按照|按|以)(.+?)(?:联合|组合|进行)?去重|(.+?)(?:不得重复|不能重复|必须唯一)')
_TIE = re.compile(r'^(?:同分|并列|同值|(?:[\w（）-]{0,20}|§\d+§)(?:相同|相等|一致))时?(?:再)?(?=按)')


def _number(raw):
    if raw.isdecimal():
        return int(raw)
    raw = raw.replace('两','二').replace('〇','零')
    digits = '零一二三四五六七八九'
    if len(raw)==1 and raw in digits:
        return digits.index(raw)
    # Reject shorthand like 一百二 rather than guessing 102 or 120.
    m = re.fullmatch(r'(?:(.?)千)?零?(?:(.?)百)?零?(?:(.?)十)?([一二三四五六七八九]?)',raw)
    if not m or not raw.strip('零') or re.search(r'[百千][一二三四五六七八九]$',raw):
        return None
    total = 0
    for digit, scale in zip(m.groups(),(1000,100,10,1)):
        if digit is None or (scale==1 and not digit):
            continue
        if not digit and scale==10 and raw.startswith('十'):
            digit = '一'
        if not digit or digit not in digits[1:]:
            return None
        total += digits.index(digit)*scale
    return total


def _parts(goal, known, literals):
    def quoted(m):
        value = next(v for v in m.groups() if v is not None)
        if value in known:
            return '◇'
        key = f'§{len(literals)}§'
        literals[key] = value
        return key

    text = _QUOTE.sub(quoted,goal.replace('§',' ').replace('◇',' '))
    for name in sorted(known,key=len,reverse=True):
        if name and '.' in name:
            text = text.replace(name,'◇')
    text = re.sub(r'[ \t]+','',text)
    for sentence in re.split(r'[。！!；;\n]+',text):
        # A conditional tie-breaker qualifies only an already declared order.
        sentence = re.sub(r'(?:若|如果)(相同|并列|同分|同值)[，,]?(?:则)?(?=(?:再)?按)',r'\1',sentence)
        if _SOURCE.match(sentence) or _CONDITIONAL.search(sentence):
            continue
        sentence = re.sub(r'(不含表头|除表头外|表头外|含表头)[，,]',r'\1',sentence)
        sentence = re.sub(r'(?<=§)[，,](?=§)','、',sentence)
        sentence = re.sub(r'(?<=序)再(?=按)|(?<=去重)后(?=按)','，',sentence)
        header = _HEADER.fullmatch(sentence)
        if header and re.fullmatch(r'[\w（）_-]+(?:[，,][\w（）_-]+)+',header[1]) and not re.search(
                r'升序|降序|去重|排序|最多|至少|数据行|不超过|共\d|记录|只保留|合并|每组',header[1]):
            sentence = re.sub('[，,]','、',sentence)
        for part in re.split(r'[，,]|(?:并且|且|同时)(?=每行|正文|总字数|必须|不得|不能|禁止|按|不超过)',sentence):
            part = _PREFIX.sub('',part)
            if part and not _SOURCE.match(part):
                yield part


def _columns(text, literals):
    if '§' in text:
        if not re.fullmatch(rf'{_TOKEN}(?:(?:、|和|及|与|以及|[|｜])?{_TOKEN})*',text):
            return []
        names = [literals[k] for k in re.findall(_TOKEN,text)]
        if len(names)>1:
            return names
        text = names[0]
    elif not re.fullmatch(r'[\w（）()_-]+(?:[、|｜][\w（）()_-]+)*',text):
        return []
    names = [s.strip() for s in re.split(r'[、|｜,，\t]',text)]
    return names if all(names) else []


def _count(part, sheet):
    m = (_ROWS if sheet else _TEXT).fullmatch(part)
    if not m:
        return
    n = _number(m['n'])
    label, unit, op, suffix = (m[k] or '' for k in ('label','unit','op','suffix'))
    if n is None or not (op or label or suffix) or (op and suffix and op not in ('控制在','限','为')):
        return
    if sheet:
        if not label and unit not in ('行数据','条数据','条记录','行记录'):
            return  # "三行" alone does not say whether to count the header.
        if not unit and not label.endswith(('数','行')):
            return
        kind = 'sheet_rows' if label in ('含表头','包括表头') else 'data_rows'
    elif unit=='行' or (not unit and label.endswith('行数')):
        if label.startswith('每'):
            return
        kind = 'lines'
    elif unit in ('字','字符') or (not unit and label.endswith('字数')):
        kind = 'line_characters' if label.startswith('每') else 'characters'
    else:
        return
    operator = ('min' if suffix=='以上' or re.fullmatch(_MIN,op) else
                'max' if suffix or re.fullmatch(_MAX,op) else 'eq')
    return dict(kind=kind,op=operator,value=n)


def _key(text, literals, headers):
    if text.endswith('列') and (text[:-1] in headers or text[:-1] in literals):
        text = text[:-1]
    cols = _columns(text,literals)
    if headers:
        return cols if set(cols)<=set(headers) else []
    # An expression or an instruction about a source/group is not a result key.
    if re.search('来源|原表|输入|材料|各组|每组|组内|分组|根据|之后|先按|再按|后按|对于|然后|统计|计算|记录中|规则|要求|上文|上述|指定字段',text):
        return []
    return cols


def analyze(goal: str, sources: list[str], target: str) -> dict:
    """Extract only unambiguous, observable output constraints from the original request."""
    suffix = (target or '').lower()
    strategy = ('answer' if not target else 'sheet' if suffix.endswith('.xlsx')
                else 'document' if suffix.endswith(('.docx','.pdf')) else 'text')
    sheet = strategy=='sheet'
    literals, checks, order = {}, [], []
    parts = list(_parts(goal,set(sources)|{target or ''},literals))
    headers = []
    if sheet:
        for part in parts:
            header = _HEADER.fullmatch(part)
            if header:
                cols = _columns(header[1],literals)
                if cols and (len(cols)>1 or '§' in header[1]):
                    headers = cols
                    checks.append(dict(kind='headers',value=cols))
    for part in parts:
        count = _count(part,sheet)
        phrase = _PHRASE.fullmatch(part)
        if count:
            checks.append(count)
        elif phrase:
            kind = 'contains' if phrase['verb'] in ('必须','务必','需要','须','要') else 'excludes'
            checks.extend(dict(kind=kind,value=literals[k]) for k in re.findall(_TOKEN,phrase['items']))
        elif not sheet:
            if part in ('不留空行','不要空行','不得有空行','无空行'):
                checks.append(dict(kind='no_blank_lines'))
        else:
            distinct = _DISTINCT.fullmatch(part)
            if part in ('整行去重','按整行去重','不得有重复行'):
                checks.append(dict(kind='unique',columns=[]))
            elif distinct:
                cols = _key(distinct[1] or distinct[2],literals,headers)
                if cols:
                    checks.append(dict(kind='unique',columns=cols))
            elif not _HEADER.fullmatch(part):
                for item in re.split(r'(?<=序)、|(?<=排列)、',part):
                    if _TIE.match(item):
                        if not order:
                            continue
                        item = _TIE.sub('',item)
                    m = _ORDER.fullmatch(item)
                    if m and (headers or order or item.startswith(('按','先按','以','§'))):
                        cols = _key(m[1],literals,headers)
                        if len(cols)==1:
                            order.append([cols[0],_DIRECTION[m[2]]])
    if order:
        checks.append(dict(kind='order',by=order))
    return dict(strategy=strategy,checks=checks)


def _table(content):
    def invalid(_):
        raise ValueError('表格中存在非有限数字。')
    try:
        grid = json.loads(content,parse_constant=invalid,parse_int=Decimal,parse_float=Decimal)
    except (json.JSONDecodeError,InvalidOperation,RecursionError) as exc:
        raise ValueError('需要带表头的二维 JSON 表格。') from exc
    if not isinstance(grid,list) or not grid or not isinstance(grid[0],list) or not grid[0]:
        raise ValueError('需要带表头的二维 JSON 表格。')
    head = grid[0]
    if not all(isinstance(v,str) and v.strip() for v in head) or len(set(head))!=len(head):
        raise ValueError('表头为空或重复。')
    if not all(isinstance(row,list) and len(row)==len(head)
               and all(v is None or isinstance(v,(str,Decimal)) for v in row) for row in grid):
        raise ValueError('各行应等宽，单元格须为文本、数值或空值。')
    return grid


def _indices(header,columns):
    if not all(col in header for col in columns):
        raise ValueError('缺少排序或去重要求的列。')
    return [header.index(col) for col in columns]


def _ordered(grid,by):
    indices = _indices(grid[0],[name for name,_ in by])
    data = grid[1:]
    for i in indices:
        if any(row[i] is None or row[i]=='' for row in data) or len({type(row[i]) for row in data})>1:
            raise ValueError('排序列含空值或混合类型，无法确认顺序。')
    for left,right in zip(data,data[1:]):
        for i,(name,direction) in zip(indices,by):
            if left[i]!=right[i]:
                if (left[i]<right[i])!=(direction=='asc'):
                    raise ValueError(f'列「{name}」未按指定顺序排列。')
                break


def validate(intent: dict, content: str) -> None:
    """Verify a proposed final body. Do not repair, execute, or reinterpret content."""
    if not isinstance(content,str):
        raise ValueError('待校验内容必须是字符串。')
    grid = _table(content) if intent['strategy']=='sheet' else None
    lines = content.splitlines()
    body = content if grid is None else '\n'.join(str(v) for row in grid for v in row if v is not None)
    labels = dict(lines='行数',characters='字数',line_characters='每行字数',
                  data_rows='数据行数',sheet_rows='含表头行数')
    for rule in intent['checks']:
        kind = rule['kind']
        expected = rule.get('value')
        if kind in labels:
            if kind=='line_characters':
                values = [len(line) for line in lines] or [0]
            elif kind in ('data_rows','sheet_rows'):
                values = [len(grid)-int(kind=='data_rows')]
            else:
                values = [len(lines) if kind=='lines' else len(content)]
            for actual in values:
                op = rule['op']
                if not {'eq': actual==expected, 'max': actual<=expected, 'min': actual>=expected}[op]:
                    label = {'eq':'应为','max':'最多','min':'至少'}[op]
                    raise ValueError(f'{labels[kind]}{label}{expected}，实际为{actual}。')
        elif kind=='no_blank_lines':
            if any(not line.strip() for line in lines):
                raise ValueError('正文不得有空行。')
        elif kind in ('contains','excludes'):
            if (expected in body)!=(kind=='contains'):
                raise ValueError('未包含指定短语。' if kind=='contains' else '出现了明确排除的短语。')
        elif kind=='headers':
            if grid[0]!=expected:
                raise ValueError('表头或列顺序与要求不符。')
        elif kind=='unique':
            indices = _indices(grid[0],rule['columns'] or grid[0])
            if len({tuple(row[i] for i in indices) for row in grid[1:]})!=len(grid)-1:
                raise ValueError('指定去重键仍有重复。')
        elif kind=='order':
            _ordered(grid,rule['by'])
        else:
            raise ValueError('无法识别交付检查项。')
