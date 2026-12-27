"""Read Office documents and create new documents, checking bytes before committing."""
from pathlib import Path
import io, json, re, os, zipfile, math
from hashlib import sha256

FORMATS=('.xlsx','.docx','.pdf')
def check(ok,why):
    if not ok:raise ValueError(why)
def read_bytes(p):
    check(p.is_file() and 0<p.stat().st_size<=8*1024*1024,'文档不存在、为空或超过 8 MiB')
    return p.read_bytes()

def inspect_bytes(data,ext):
    if ext!='.pdf':
        with zipfile.ZipFile(io.BytesIO(data)) as pack:
            infos=pack.infolist()
            check(len(infos)<1500 and sum(v.file_size for v in infos)<32*1024*1024,'文档解压后过大')
            check(not any(x.filename.lower().endswith('vbaproject.bin') for x in infos),'拒绝含宏的文档')
    stream=io.BytesIO(data)
    if ext=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(stream,read_only=True,data_only=False,keep_links=False)
        try:
            tabs=[]
            for s in wb.worksheets[:5]:
                rows=[]
                clipped=(s.max_row or 0)>100 or (s.max_column or 0)>24
                for r in s.iter_rows(max_row=min(s.max_row or 100,100),max_col=min(s.max_column or 24,24),values_only=True):
                    clipped=clipped or any(len(str(v))>500 for v in r)
                    rows.append([str(v)[:500] if v is not None else '' for v in r])
                tabs.append(dict(sheet=s.title,rows=rows,clipped=clipped))
            return dict(sheets=tabs,more_sheets=len(wb.worksheets)>5)
        finally:wb.close()
    if ext=='.docx':
        from docx import Document
        doc=Document(stream)
        text='\n'.join(p.text for p in doc.paragraphs)
        clipped=len(doc.tables)>6
        for table in doc.tables[:6]:
            clipped=clipped or len(table.rows)>100
            for row in table.rows[:100]:
                cells=row.cells
                clipped=clipped or len(cells)>24 or any(len(c.text)>500 for c in cells)
                text+='\n'+'\t'.join(c.text[:500] for c in cells[:24])
        return dict(text=text[:12000],clipped=clipped or len(text)>12000)
    if ext=='.pdf':
        from pypdf import PdfReader
        pdf=PdfReader(stream)
        check(not pdf.is_encrypted,'无法读取加密 PDF')
        pages=[];clipped=False
        for i in range(min(12,len(pdf.pages))):
            text=pdf.pages[i].extract_text() or ''
            clipped=clipped or len(text)>6000
            pages.append(text[:6000])
            if sum(map(len,pages))>12000:break
        check(any(x.strip() for x in pages),'PDF 没有可提取的文字层')
        result=dict(text='\n'.join(pages)[:12000],pages=len(pdf.pages),read_pages=len(pages))
        if clipped or len(pages)<len(pdf.pages) or len('\n'.join(pages))>12000:result['clipped']=True
        return result
    raise ValueError('仅支持 XLSX、DOCX、PDF')
def inspect_document(p):
    value=inspect_bytes(read_bytes(p),p.suffix.lower())
    raw=json.dumps(value,ensure_ascii=False)
    return value if len(raw)<=8500 else {'excerpt':raw[:8300],'clipped':True}

def sheet_bytes(content):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    rows=json.loads(content)
    check(type(rows)==list and 1<=len(rows)<=100 and type(rows[0])==list and 1<=len(rows[0])<=24,'Excel 内容应为非空二维 JSON 数组')
    book=Workbook()
    ws=book.active
    ws.title='数据'
    widths=[12]*len(rows[0])
    display=[]
    for i,row in enumerate(rows,1):
        check(type(row)==list and len(row)==len(widths),'各行列数应相同')
        display.append([])
        for j,v in enumerate(row,1):
            check(type(v) in (str,int,float,bool) or v is None,'单元格格式错误')
            if type(v)==float:check(math.isfinite(v),'数字非法')
            if type(v)==str:
                check(len(v)<=500 and not v.lstrip().startswith(('=','+','-','@')),'不接受公式或带公式前缀的文本，负数请用数字类型')
            c=ws.cell(i,j,v)
            if type(v)==str:c.data_type='s'
            c.font=Font(name='Microsoft YaHei',size=11,bold=i==1,color='FFFFFF' if i==1 else '18314C')
            c.fill=PatternFill('solid',fgColor='145865' if i==1 else ('EAF4F4' if i%2==0 else 'FFFFFF'))
            c.alignment=Alignment(vertical='center',wrap_text=True)
            display[-1].append(str(v) if v is not None else '')
            widths[j-1]=min(55,max(widths[j-1],2+sum(2 if ord(ch)>127 else 1 for ch in str(v))))
        ws.row_dimensions[i].height=26 if i==1 else 23
    for i,w in enumerate(widths,1):ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes='A2'
    ws.auto_filter.ref=ws.dimensions
    ws.sheet_view.showGridLines=False
    result=io.BytesIO()
    book.save(result)
    return result.getvalue(),display

def word_bytes(content):
    from docx import Document
    from docx.shared import Pt,RGBColor,Cm
    from docx.oxml.ns import qn
    doc=Document()
    s=doc.sections[0]
    s.page_width=Cm(21);s.page_height=Cm(29.7)
    s.left_margin=s.right_margin=Cm(2.4)
    for i,line in enumerate(content.split('\n')):
        p=doc.add_paragraph()
        p.paragraph_format.space_after=Pt(14 if i==0 else 8)
        p.paragraph_format.line_spacing=1.35
        t=p.add_run(line)
        t.font.name='Microsoft YaHei'
        t._element.rPr.rFonts.set(qn('w:eastAsia'),'微软雅黑')
        t.font.size=Pt(19 if i==0 else 11)
        t.font.bold=i==0
        t.font.color.rgb=RGBColor.from_string('145865' if i==0 else '1B344A')
    out=io.BytesIO();doc.save(out)
    return out.getvalue()

def pdf_bytes(content):
    from fpdf import FPDF
    from fpdf.enums import XPos,YPos
    doc=FPDF(format='A4')
    doc.set_margins(20,22,20)
    doc.set_auto_page_break(True,22)
    doc.add_font('LocalCN',fname=str(Path(os.environ['WINDIR'])/'Fonts'/'simhei.ttf'))
    doc.add_page()
    for i,line in enumerate(content.split('\n')):
        doc.set_font('LocalCN',size=20 if i==0 else 12)
        doc.set_text_color(*((20,88,101) if i==0 else (27,52,74)))
        doc.multi_cell(0,11 if i==0 else 7,line.replace('\t','    '),new_x=XPos.LMARGIN,new_y=YPos.NEXT)
        doc.ln(4 if i==0 else 1)
    return bytes(doc.output())

def sheet_matches(data,expected):
    """Check the workbook cells, not a stringified preview. Never coerce IDs or booleans."""
    from openpyxl import load_workbook
    from quality42 import reconcile
    preview=inspect_bytes(data,'.xlsx')
    if len(preview['sheets'])!=1 or preview['sheets'][0]['clipped']:return False
    wb=load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
    try:
        if len(wb.sheetnames)!=1 or wb.worksheets[0].sheet_state!='visible':return False
        sheet=wb.worksheets[0]
        rows=[]
        for cells in sheet.iter_rows(max_row=sheet.max_row or 100,max_col=sheet.max_column or 24):
            if any(c.data_type in ('f','e') for c in cells):return False
            rows.append([c.value for c in cells])
        # Empty inline text has no value after OOXML decoding.
        return reconcile([[None if x=='' else x for x in row] for row in expected],rows)
    finally:wb.close()

def prepare_document(p,content):
    ext=p.suffix.lower()
    check(ext in FORMATS and not p.exists(),'文档类型错误或目标已存在')
    content=content.replace('\r\n','\n')
    check(0<len(content.strip()) and len(content)<=6000,'请输入 1 至 6000 字内容')
    if ext=='.xlsx':
        data,_=sheet_bytes(content)
        check(sheet_matches(data,json.loads(content)),'单元格回读不一致，未创建')
        return data
    elif ext=='.docx':data=word_bytes(content)
    else:data=pdf_bytes(content)
    preview=inspect_bytes(data,ext)
    if ext=='.docx':check(preview['text']==content,'Word 回读不一致，未创建')
    else:
        compact=lambda s:re.sub(r'\s+','',s)
        check(compact(preview['text'])==compact(content),'PDF 文字回读不一致，未创建')
    return data

def create_document(p,content):
    data=prepare_document(p,content)
    with p.open('xb') as f:f.write(data)
    check(p.read_bytes()==data,'文件回读不一致')
    return dict(created=True,verified=True,bytes=len(data),digest=sha256(data).hexdigest())
