"""Read a small, single-sheet data workbook from stdin. Never start Office."""
import io,json,sys,zipfile
from xml.etree import ElementTree as ET

def need(ok,why):
    if not ok:raise ValueError(why)

def extract(blob):
    need(0<len(blob)<=8*1024*1024,'工作簿超过 8 MiB 或为空')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        entries=z.infolist()
        need(len(entries)<800 and sum(i.file_size for i in entries)<24*1024*1024,'工作簿展开后过大')
        names=z.namelist()
        need(len(set(names))==len(names) and not any(any(x in n.lower() for x in
             ('vbaproject','externallinks','/embeddings/','/activex/','/connections.','/chartsheets/')) for n in names),
             '请提供无宏、无外部连接的普通工作簿')
        sheets=[n for n in names if n.startswith('xl/worksheets/') and n.endswith('.xml')]
        need(len(sheets)==1,'请提供一个工作表')
        xml=ET.fromstring(z.read(sheets[0]))
        need(not any(xml.find('.//{*}'+tag) is not None for tag in
             ['f','mergeCell','hyperlink','filterColumn','oleObject','drawing','sheetProtection']),'表中含公式、合并、链接、筛选或非明细内容')
        for tag in ('row','col'):
            need(not any(n.get('hidden') in ('1','true') for n in xml.iterfind('.//{*}'+tag)),'拒绝隐藏行列')
    from openpyxl import load_workbook
    w=load_workbook(io.BytesIO(blob),read_only=True,data_only=False,keep_links=False)
    try:
        need(len(w.sheetnames)==len(w.worksheets)==1 and w.active.sheet_state=='visible','需要一个可见工作表')
        ws=w.active
        ws.reset_dimensions()
        rows=[]
        for cells in ws.iter_rows(max_row=202,max_col=13):
            row=[str(c.value).strip() if c.value is not None else '' for c in cells]
            need(all(c.data_type not in ('e','f') for c in cells),'工作表包含错误或公式')
            while row and not row[-1]:row.pop()
            rows.append(row)
        while rows and not rows[-1]:rows.pop()
        need(2<=len(rows)<=201 and 2<=len(rows[0])<=12 and all(
            len(r)==len(rows[0]) and all(0<len(c)<=90 for c in r) for r in rows),'需提供 2–12 列、1–200 行没有空值的完整明细')
        from openpyxl.utils.cell import coordinate_to_tuple
        coords=[coordinate_to_tuple(c.get('r','')) for c in xml.iterfind('.//{*}c')]
        need(len(coords)==len(set(coords)) and set(coords)=={(i+1,j+1) for i in range(len(rows))
                for j in range(len(rows[0]))},'表格边界不一致或存在额外单元格')
        return rows
    finally:w.close()

if __name__=='__main__':
    try:out=dict(grid=extract(sys.stdin.buffer.read()))
    except Exception as exc:
        out=dict(error=str(exc)[:100] if type(exc)==ValueError and any(ord(c)>127 for c in str(exc)) else '工作簿不完整或格式不受支持')
    print(json.dumps(out))
