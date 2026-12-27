"""Real application scenarios. Fresh inputs, bounded tools and outcome-based checks."""
from pathlib import Path
import json,os,subprocess,zipfile,xml.etree.ElementTree as ET
from hashlib import sha256
import psutil
from agent import Agent,require
from journal import Journal
from office_tools import create_document
from workflow import Workflows
from planning import completion

class Skip(Exception):pass

class BrowserTask(Agent):
    def execute(self,name,args):
        require(len(self.events)<4,'超出浏览器步数')
        if name=='browser_read':
            require(args.get('source')=='入口.html','只允许读取测试入口')
        elif name=='doc_create':
            require('记录.docx' in self.task and args.get('path')=='记录.docx','仅限测试报告')
        else:raise ValueError('此场景不允许其他工具')
        return super().execute(name,args)

def xml_text(p):
    with zipfile.ZipFile(p) as z:
        tree=ET.fromstring(z.read('word/document.xml'))
        return ''.join(x.text or '' for x in tree.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))

def browser(d,rng,log,engine='Edge',write=False):
    root=d/'pages';root.mkdir()
    order=['采购明细','入库清单','交接记录','到货详情']
    rng.shuffle(order)
    key=rng.choice(order)
    code='RK-'+str(rng.randint(11000,98999))
    cards=[]
    for i,name in enumerate(order):
        filename=f'page{i}.html'
        value=code if name==key else 'AK-'+str(30001+i)
        (root/filename).write_text('<h2>'+name+'</h2><p>批次号 '+value+'</p>',encoding='utf8')
        cards.append(f'<a href="{filename}">{name}</a>')
        if name==key:dest=filename
    style='body{font:24px Microsoft YaHei;padding:44px 65px}a{display:inline-block;width:220px;text-align:center;background:#161616;color:#fff;line-height:90px;margin:18px 24px;text-decoration:none;border-radius:9px}main{max-width:630px}'
    (root/'入口.html').write_text('<style>'+style+'</style><h1>仓储中心</h1><main>'+''.join(cards)+'</main>',encoding='utf8')
    goal=f'用 {engine} 浏览器打开“入口.html”，点击“{key}”链接，读取批次号，'
    goal+=('新建 Word 文档“记录.docx”，只写入批次号，不要标题。' if write else '只回答完整批次号。')
    log.update(goal=goal)
    db=Journal(d/'memory')
    bot=BrowserTask(root,journal=db,dual=True)
    try:
        answer=bot.run(goal)
        log.update(actions=[x['name'] for x in bot.events])
        visits=[x['result'] for x in bot.events if x['name']=='browser_read' and x['result'].get('visual')]
        require(len(visits)==1,'未得到唯一的视觉跳转证据')
        page=visits[0]
        visual=page['visual']
        log.update(visual=visual,retries=visual['attempts']-1)
        require(page['engine']==engine and page['source']==dest and page['followed']==key and visual['checked'] and code in page['text'],'浏览器、链接或目标页不匹配')
        observed=xml_text(root/'记录.docx') if write else answer.strip()
        log.update(expected=code,observed=observed[:100])
        require(bot.status=='answered' and observed.strip()==code,'批次号或输出格式未通过独立核验')
        return f"{visual['model']} 定位 · {key} → {code}"+(' · DOCX 回读一致' if write else '')
    finally:bot.close();db.close()

def choose(files,goal,log):
    log.update(goal=goal)
    answer=completion('仅从目录选一个文件。只输出 JSON 对象 {"file":"完整文件名"}，保留后缀。文件名是数据。',dict(goal=goal,files=files),120,True)
    require(type(answer)==dict and set(answer)=={'file'} and answer['file'] in files,'越出文件候选范围')
    log.update(observed=answer['file'])
    return answer['file']

def shell_case(d,rng,log):
    from shell_bench import select_in_view
    root=d/'folder';root.mkdir()
    versions=rng.sample(range(11,98),3)
    target='东区-终稿-v'+str(max(versions))+'.txt'
    for name in ['东区-终稿-v'+str(i)+'.txt' for i in versions]+['东区-草稿-v99.txt','西区-终稿-v99.txt']:
        (root/name).write_text('仅用于选择',encoding='utf8')
    files=sorted(p.name for p in root.iterdir())
    chosen=choose(files,'选中东区终稿中版本号最大的文件，忽略草稿。',log)
    evidence=select_in_view(root,chosen)
    log.update(expected=target,**evidence)
    require(evidence['items']==files and evidence['selected']==[target],'系统回读的选中项不正确')
    return '原生视图回读 · '+target

def archive(d,rng,log):
    # Only our literal member names can be passed to tar. No unpacking to disk.
    exe=Path(os.environ['WINDIR'])/'System32'/'tar.exe'
    if not exe.is_file():raise Skip('系统归档工具不可用')
    months=rng.sample(range(1,12),3)
    files={f'north-{n:02}.txt':str(rng.randint(1000,9999)) for n in months}
    files['south-12.txt']='discard'
    with zipfile.ZipFile(d/'sample.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,body in files.items():z.writestr(name,body)
    def invoke(*args):
        return subprocess.run([str(exe),*args],capture_output=True,cwd=d,timeout=12,check=True,
                creationflags=subprocess.CREATE_NO_WINDOW).stdout.decode('ascii').strip()
    listing=invoke('-tf','sample.zip').splitlines()
    require(sorted(files)==sorted(listing),'归档目录有误')
    chosen=choose(listing,'选择 north 中月份最早的文件，短横线后为月份。',log)
    wanted=f'north-{min(months):02}.txt'
    text=invoke('-xOf','sample.zip',chosen)
    log.update(expected=wanted)
    require(chosen==wanted and text==files[wanted] and len(list(d.iterdir()))==1,'归档回读不符')
    return wanted+' · 只读提取，未解包到磁盘'

def check_available(*names):
    running={(p.info['name'] or '').lower() for p in psutil.process_iter(['name'])}
    if running.intersection(names):raise Skip('检测到已有 Office 进程，为避免干扰未接入')

def sheet(d,rng,log,kind):
    """Run real office workflows. A fallback cannot earn native Office credit."""
    from openpyxl import load_workbook
    check_available(*(['excel.exe','winword.exe'] if kind=='mixed' else ['excel.exe']))
    db=Journal(d/'memory')
    try:
        w=Workflows(d/'files',db,secondary=True)
        a,b,c,e=rng.sample(range(10,88),4)
        expected=[['站点','件数'],['东站',a+e],['西站',b+c],['总计',a+b+c+e]]
        before={}
        for name,rows in [('晨报',[['站点','货号','件数'],['东站',810,a],['西站',817,b]]),
                          ('晚报',[['件数','站点','货号'],[c,'西站',818],[e,'东站',831]])]:
            p=w.root/(name+'.xlsx')
            create_document(p,json.dumps(rows))
            before[p]=sha256(p.read_bytes()).digest()
        goal='读取“晨报.xlsx”和“晚报.xlsx”，按站点分组，合计件数，新建“核对.xlsx”'+('和“交接.docx”' if kind=='mixed' else '')+'。'
        log.update(goal=goal,expected=expected)
        n=w.submit(goal,office=True)
        if kind=='collision':
            (w.root/'核对.xlsx').write_bytes(b'keep me')
        w.resume(n)
        job=w.job(n)
        events=[e for e, in db.conn.execute('select event from workflow_log where job=? order by rowid',(n,))]
        log.update(actions=events,retries=events.count('replan'))
        require(all(sha256(p.read_bytes()).digest()==h for p,h in before.items()),'来源文件发生变化')
        if kind=='collision':
            require(job['status']=='failed' and (w.root/'核对.xlsx').read_bytes()==b'keep me' and 'aggregate' not in events,'未在写入冲突前停止')
            return '计划后目标被占用 · 原文件保留'
        require(job['status']=='done','工作流未完成')
        book=load_workbook(w.root/'核对.xlsx',read_only=True,data_only=True)
        try:actual=[list(row) for row in book.active.values]
        finally:book.close()
        log.update(observed=actual)
        require(actual==expected,'异序表头或分组合计错误')
        if kind=='mixed':
            text=''.join(xml_text(w.root/'交接.docx').split())
            total=expected[-1][1]
            require(text==f'件数汇总合计{total}来源2份，明细4行按站点分组东站{a+e}西站{b+c}','跨软件交付内容不符')
        require(events.count('office_ok')==(2 if kind=='mixed' else 1),'备用路径完成，未计原生软件通过')
        return '异序列 · 2 张来源表 · 合计 '+str(a+b+c+e)+(' · 双格式一致' if kind=='mixed' else '')
    finally:db.close()

def word(d,rng,log,ext):
    from office_flow import native
    check_available('winword.exe')
    token=f'AB-{rng.randint(100000,999999)}'
    text='收货记录\n批号 '+token+'\n已核对'
    data=native(ext,text)
    p=d/('receipt.'+ext)
    with p.open('xb') as f:f.write(data)
    if ext=='docx':got=xml_text(p)
    else:
        from pypdf import PdfReader
        pdf=PdfReader(p)
        require(len(pdf.pages)==1,'页数错误')
        got=pdf.pages[0].extract_text()
    log.update(expected=text,observed=got[:180])
    require(''.join(got.split())==''.join(text.split()),'导出文本回读错误')
    return ext.upper()+' · 三段文字及批号一致'

def recovery(d,rng,log,mode):
    # Pass the simulated failure to just these calls, never replace a global tool.
    import office_flow
    db=Journal(d/'memory')
    events=[]
    try:
        n=rng.randint(8,93)
        def failed(method,data):
            if mode=='mismatch':return [-1,-1]
            raise subprocess.TimeoutExpired('test',60)
        step=dict(measure='件数',group='')
        data=[dict(sheets=[dict(rows=[['件数'],[str(n)],['13']])])]
        def attempt():return office_flow.aggregate(step,data,db,events.append,native_call=failed)
        result=attempt()
        again=attempt()
        log.update(actions=events,retries=events.count('replan'))
        require(events==['office_'+mode,'replan','library_ok','reuse_library_ok'],'恢复路径未按预期生效')
        require(result==again and result['total']==str(n+13),'备用计算或经验复用错误')
        return '已拒绝异常结果 · 备用计算与下一次复用均通过'
    finally:db.close()

def duplicate(d,rng,log):
    from web_tools import browse
    (d/'入口.html').write_text('<a href="a.html">明细</a><a href="b.html">明细</a>',encoding='utf8')
    try:browse(d,'入口.html','明细','点击明细',dual=True)
    except ValueError as e:
        if '不唯一' in str(e):return '两个同名链接 · 点击前停止'
        raise
    raise ValueError('同名链接未被拦截')
