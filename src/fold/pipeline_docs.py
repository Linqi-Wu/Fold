"""One disposable, path-free job. No user Office file is opened."""
import io,json,sys,zipfile
from decimal import Decimal
from pathlib import Path
import psutil
from agent import require

def busy(name):
    return any((p.info['name'] or '').lower()==name for p in psutil.process_iter(['name']))

def excel(spec,out):
    import win32process,win32com.client
    old=set(win32process.EnumProcesses())
    app=win32com.client.DispatchEx('Excel.Application')
    require(win32process.GetWindowThreadProcessId(app.Hwnd)[1] not in old and
            not app.Visible and not app.Workbooks.Count,'未获得独立实例')
    book=None
    try:
        app.EnableEvents=False
        app.AutomationSecurity=3
        app.DisplayAlerts=False
        book=app.Workbooks.Add(-4167)
        s=book.Sheets(1)
        s.Name='汇总'
        rows=spec['rows']
        region=s.Range('A1:B'+str(len(rows)))
        region.NumberFormat='@'
        region.Value2=tuple(tuple(str(v) for v in r) for r in rows)
        for i,values in enumerate(spec['groups'],2):
            tmp=s.Range('D1:D'+str(len(values)))
            tmp.Value2=tuple((float(n),) for n in values)
            cell=s.Cells(i,2)
            cell.ClearFormats()
            cell.Value2=round(float(app.WorksheetFunction.Sum(tmp)),4)
            tmp.ClearContents()
        s.Columns('A:B').ColumnWidth=32
        for idx in spec['bars']:
            bar=s.Range('A%d:B%d'%(idx,idx))
            bar.Interior.Color=0x232323
            bar.Font.Color=0xffffff
            bar.Font.Bold=True
        s.Rows('1:'+str(len(rows))).RowHeight=23
        s.Range('A1:B'+str(len(rows))).VerticalAlignment=-4108
        book.RemovePersonalInformation=True
        book.SaveAs(str(out),51,AddToMru=False)
    finally:
        if book is not None:book.Close(False)
        if not app.Workbooks.Count and not app.Visible:app.Quit()

def library(spec,out):
    if out.suffix=='.docx':
        import docx
        d=docx.Document()
        for i,line in enumerate(spec['body'].splitlines()):
            if i==0:d.add_heading(line,0)
            else:d.add_paragraph(line)
        d.core_properties.author=''
        d.save(out)
    else:
        import openpyxl as xl
        from openpyxl.styles import Font,PatternFill
        w=xl.Workbook()
        s=w.active
        s.title='汇总'
        for i,row in enumerate(spec['rows'],1):
            s.append(row)
            s.row_dimensions[i].height=23
            if i in spec['bars']:
                for c in s[i]:
                    c.font=Font(b=True,color='FFFFFF')
                    c.fill=PatternFill('solid',fgColor='232323')
        for k in 'AB':s.column_dimensions[k].width=32
        w.save(out)
        w.close()

def verify(spec,data,kind):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(not z.testzip() and not any('vbaProject' in n or 'externalLinks/' in n or 'embeddings/' in n
                for n in z.namelist()),'文档内容异常')
        require(all(b'TargetMode="External"' not in z.read(n) for n in z.namelist() if n.endswith('.rels')),'文档包含外部引用')
    if kind=='docx':
        import docx
        d=docx.Document(io.BytesIO(data))
        require(not d.tables and [p.text for p in d.paragraphs]==spec['body'].split('\n'),'Word 文本不一致')
    else:
        from openpyxl import load_workbook
        w=load_workbook(io.BytesIO(data),data_only=False)
        try:
            require(w.sheetnames==['汇总'],'工作表不一致')
            values={}
            for row in w.active:
                for c in row:
                    require(c.data_type not in ('f','e') and not c.hyperlink,'公式或链接')
                    if c.value is not None:values[c.row,c.column]=c.value
            matrix=[]
            for i,row in enumerate(spec['rows'],1):
                matrix.append([])
                for j,v in enumerate(row,1):
                    actual=values.pop((i,j),None)
                    if isinstance(v,str):require(actual==v,'表格文本不一致')
                    else:require(type(actual) in (int,float) and Decimal(str(actual))==Decimal(str(v)),'Excel 与独立合计不一致')
                    matrix[-1].append(actual)
            require(not values,'存在额外数据')
            return matrix
        finally:w.close()

def build(spec,kind,directory,force_library=False,strict_native=False):
    name='excel.exe' if kind=='xlsx' else 'winword.exe'
    out=directory/('data.'+kind)
    reason='仅使用本地库' if force_library else '已有 Office 进程' if busy(name) else ''
    if not reason:
        try:
            if kind=='xlsx':excel(spec,out)
            else:
                from office_worker import word_bytes
                word_bytes(spec['body'],kind,directory)
        except Exception as e:
            if strict_native:
                if isinstance(e,(ValueError,PermissionError)):raise
                return dict(error='unavailable')
            reason='原生调用或回读失败 · '+type(e).__name__
        else:
            sheet=verify(spec,out.read_bytes(),kind)
            return dict(file=out.name,engine='Excel' if kind=='xlsx' else 'Word',reason='',sheet=sheet)
    elif strict_native and not force_library:
        return dict(error='busy')
    alt=directory/('local.'+kind)
    library(spec,alt)
    sheet=verify(spec,alt.read_bytes(),kind)
    return dict(file=alt.name,engine='openpyxl' if kind=='xlsx' else 'python-docx',reason=reason,sheet=sheet)

if __name__=='__main__':
    print(json.dumps(build(**json.loads(sys.stdin.buffer.read()),directory=Path.cwd())))
