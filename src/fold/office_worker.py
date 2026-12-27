"""Isolated Office COM worker. Only blank in-memory documents and numeric input.
No user paths are passed to Office. Return bytes via the parent-owned private directory.
"""
import sys,json
from pathlib import Path
import win32com.client,win32process

def calculate(groups):
    previous=set(win32process.EnumProcesses())
    excel=win32com.client.DispatchEx('Excel.Application')
    if win32process.GetWindowThreadProcessId(excel.Hwnd)[1] in previous or excel.Workbooks.Count or excel.Visible:
        raise ValueError('not isolated')
    book=None
    try:
        excel.AutomationSecurity=3
        excel.EnableEvents=False
        excel.DisplayAlerts=False
        book=excel.Workbooks.Add(-4167)
        sheet=book.Sheets(1)
        def total(values):
            region=sheet.Range('A1:A'+str(len(values)))
            region.Value2=tuple((float(x),) for x in values)
            return float(excel.WorksheetFunction.Sum(region))
        return [total(g) for g in groups]
    finally:
        if book is not None:book.Close(False)
        if excel.Workbooks.Count==0 and not excel.Visible:excel.Quit()

def word_bytes(text,kind,folder):
    word=win32com.client.DispatchEx('Word.Application')
    if word.Documents.Count or word.Visible:raise ValueError('not isolated')
    doc=None
    try:
        word.AutomationSecurity=3
        word.DisplayAlerts=0
        doc=word.Documents.Add(Visible=False)
        doc.Content.Text=text.replace('\n','\r')
        doc.Content.Font.Size=11
        doc.Content.ParagraphFormat.SpaceAfter=7
        title=doc.Paragraphs(1).Range
        title.Font.Size=19
        title.Font.Bold=True
        title.Font.Color=0x665415
        doc.RemovePersonalInformation=True
        if kind=='docx':
            doc.SaveAs2(str(folder/'data.docx'),16,AddToRecentFiles=False)
        elif kind=='pdf':
            doc.ExportAsFixedFormat(str(folder/'data.pdf'),17,OpenAfterExport=False,IncludeDocProps=False)
        else:raise ValueError()
    finally:
        if doc is not None:doc.Close(0)
        if word.Documents.Count==0 and not word.Visible:word.Quit()
if __name__=='__main__':
    try:
        req=json.loads(sys.stdin.buffer.read().decode('utf8'))
        method=req['method']
        if method=='sum':result=calculate(req['data'])
        elif method in ('docx','pdf'):result=word_bytes(req['data'],method,Path.cwd())
        else:raise ValueError()
        print(json.dumps({'ok':True,'result':result}))
    except Exception as exc:
        print(json.dumps({'ok':False,'kind':type(exc).__name__}))
        sys.exit(1)
