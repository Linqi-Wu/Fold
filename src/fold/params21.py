"""Reviewed variables and local reports for demonstrated workflows."""
from datetime import date,timedelta
from pathlib import Path
import json,os,re,tempfile
from agent import require,safe,validate
from action_engine import allowed
from route_skills import label
from pipeline import compute,headings,pack,short,SHEET,REPORT,PACK
from office_tools import read_bytes,inspect_bytes,sheet_bytes,word_bytes
from office_flow import read_sheet
from server import RUN

OUTPUT=[SHEET,REPORT,PACK]
TABLE={'pattern','datecol','filtercol','group','measure'}

def day(s,today=None):
    today=today or date.today()
    if s in ('今天','今日'):return today.isoformat()
    if s in ('昨天','昨日'):return (today-timedelta(days=1)).isoformat()
    try:
        assert_day=date.fromisoformat(s).isoformat()
        if assert_day==s:return s
    except (TypeError,ValueError):pass
    raise ValueError('日期请填写今天、昨天或 YYYY-MM-DD')

def folder(s):
    require(type(s)==str and re.fullmatch(r'[\w（）() -]{1,48}',s) and s==s.strip() and not Path(s).is_reserved(),
            '请填写工作区下新的一级目录名，最长 48 字')
    return s

def source_name(s):
    require(type(s)==str and short(s,160) and re.fullmatch(r'[\w（）() .-]+(?:/[\w（）() .-]+)*\.[xX][lL][sS][xX]',s) and
            all(p.strip(' .')==p and not Path(p).is_reserved() for p in s.split('/')),'请填写工作区内的 .xlsx 文件相对路径')
    return s

def expand(pattern,when,word):
    require(type(pattern)==str and len(pattern)<=160,'模板过长')
    s=pattern.replace('{日期}',when).replace('{关键词}',word)
    require('{' not in s and '}' not in s and ('{关键词}' not in pattern or word),'模板仅支持可用的 {日期} 和 {关键词}')
    return s

def schema(t,output):
    require(type(t)==dict and type(output)==str and output,'请填写新目录模板')
    require(not t or set(t)==TABLE and all(type(v)==str for v in t.values()),'表格规则不完整')
    if t:
        require(label(t['group']) and label(t['measure']) and t['group']!=t['measure'],'请填写两个不同的分组列和求和列')
        require(all(not t[c] or label(t[c]) for c in ('datecol','filtercol')),'日期列或筛选列不符合要求')
        require(not t['datecol'] or t['datecol']!=t['filtercol'],'日期列与筛选列必须分开')
    word='示例' if t.get('filtercol') else ''
    if t.get('pattern'):source_name(expand(t['pattern'],'2026-01-01',word))
    folder(expand(output,'2026-01-01',word))

def parameters(root,plan,p,today=None):
    t=plan['table']
    schema(t,plan['output'])
    require(type(p)==dict and set(p)=={'date','word','source','dest'} and all(type(s)==str for s in p.values()),'参数格式不符合要求')
    when=day(p['date'],today)
    word=p['word']
    require(bool(t.get('filtercol'))==bool(word) and (not word or
        allowed(word,32) and short(word) and re.fullmatch(r'[\w（）() .-]+',word)),'请为筛选列提供一个普通关键词')
    require(t or not p['source'],'当前技能不读取表格')
    src=''
    if t:
        src=source_name(p['source'] or expand(t['pattern'],when,word))
        require(safe(root,src,True).is_file(),'未找到本次明细表，请核对文件名和日期')
    dest=folder(p['dest'] or expand(plan['output'],when,word))
    vacant(root,dest)
    return dict(date=when,word=word,source=src,dest=dest)

def vacant(root,name):
    validate(root)
    path=safe(root,folder(name),True)
    require(path.parent==root and not path.exists(),'交付目录已占用，请改用新目录')
    return path

def selection(raw,t,p):
    grid=read_sheet(inspect_bytes(raw,'.xlsx'))
    header=headings(grid)
    require(all(k in header for k in (t['group'],t['measure'],t['datecol'],t['filtercol']) if k),
            '有指定的列不在工作表中，请核对原始表头')
    rows=[header]
    for row in grid[1:]:
        if not any(c.strip() for c in row):continue
        require(len(row)==len(header) and not any(v.lstrip().startswith('=') for v in row),'明细表含公式或缺列')
        if t['datecol']:
            stamp=row[header.index(t['datecol'])].strip()
            require(re.fullmatch(r'\d{4}-\d{2}-\d{2}(?: \d\d:\d\d:\d\d(?:\.\d+)?)?',stamp),'请将日期列整理成 YYYY-MM-DD 或 Excel 日期')
            if day(stamp[:10])!=p['date']:continue
        if t['filtercol'] and row[header.index(t['filtercol'])].strip()!=p['word']:continue
        rows.append(row)
    require(len(rows)>1,'没有同时符合日期和关键词的明细，未操作窗口')
    result,_=compute(rows,t['group'],t['measure'])
    return result

def report(plan,p,table,observations):
    rows=[['日报日期',p['date']]]
    if table:
        t=plan['table']
        rows.extend([['来源文件',p['source']],['日期列',t['datecol'] or '未筛选日期']])
        if t['filtercol']:rows.append([t['filtercol']+'（精确匹配）',p['word']])
        rows.extend([['匹配行数',table['count']],[table['group'],table['measure']]])
        for k,v in table['rows']+[['总计',table['total']]]:
            rows.append([k,float(v) if '.' in v else int(v)])
    rows.append(['窗口字段','独立读数'])
    for r in observations:
        rows.extend([[r['role']+' · '+r['app']+' · '+v['name'],v['value']] for v in r['values']])
    body='\n'.join(['工作日报']+['　'.join(map(str,row)) for row in rows])
    book,expected=sheet_bytes(json.dumps(rows,ensure_ascii=False))
    doc=word_bytes(body)
    require(inspect_bytes(book,'.xlsx')['sheets'][0]['rows']==expected and
            inspect_bytes(doc,'.docx')['text']==body,'工作簿或正文回读不符')
    data={SHEET:book,REPORT:doc}
    data[PACK]=pack(data)
    return data

def publish(root,name,data,guard):
    require(set(data)==set(OUTPUT),'交付文件不完整')
    dest=vacant(root,name)
    RUN.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RUN) as temp:
        box=Path(temp)/'deliver';box.mkdir()
        for k,v in data.items():
            with (box/k).open('xb') as f:f.write(v)
        validate(box)
        require({p.name for p in box.iterdir()}==set(data) and
                all(safe(box,k,True).read_bytes()==v for k,v in data.items()),'交付前回读失败')
        require(os.name=='nt' and box.resolve().parent.parent==RUN.resolve() and box.drive==dest.drive,'暂存区不匹配')
        guard()
        require(vacant(root,name)==dest and dest.resolve().parent==root.resolve(),'交付路径已改变')
        os.rename(box,dest)
