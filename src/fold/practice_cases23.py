"""Offline fixtures for real installed applications. Never accept paths or recipes from a report."""
from decimal import Decimal
import json,random,sqlite3,zipfile
from agent import require
from headers23 import HeaderConflict,HeaderReview
from pipeline import SHEET,REPORT,PACK,TYPES,digest,encoded
from recovery import RecoveryConductor
import real_cases as old

# Stable case ID, level (0 = control), application, label
CASES=[
 ('edge',1,'Edge','定位并读取入库批号'),
 ('chrome',1,'Chrome','换布局提取批次号'),
 ('pdf',1,'Word','生成单页收货凭证'),
 ('read',2,'Edge','按区域核算净额，只回答'),
 ('order',2,'Chrome → Excel','换列顺序，排除干扰金额'),
 ('spacing',2,'Edge → Excel','识别分组列中的空格'),
 ('width',3,'Chrome → Office','括号与空格变化，生成归档'),
 ('pack',3,'Chrome → Office','自然语言编排，生成日报归档'),
 ('unit',0,'Edge','元变为万元时停止'),
 ('collision',0,'Chrome','排版归一后重名时停止'),
 ('changed',0,'Edge','预览后来源变化时停止')]
INDEX={v[0]:v for v in CASES}
G='销售区域'
M='净额（元）'
DRIFT=('spacing','width')
GOALS={
 'read':'用 Edge 读取“明细.html”，按销售区域汇总净额，只回答。',
 'pack':'用 Chrome 打开“入口.html”，点击链接“销售明细”，按销售区域汇总净额，生成 Excel 和 Word 报告并归档到目录“交付”。'}
def fixture(seed,key):
    rng=random.Random(str(seed)+'-'+key)
    g='销售 区域' if key=='spacing' else G
    m={'read':'净额','pack':'净额','width':'净额 (元)','unit':'净额（万元）','collision':'净额 (元)'}.get(key,M)
    names=[g,m,'预估额','序号']
    if key=='collision':names.append('净额(元)')
    rng.shuffle(names)
    if names[:2]==[g,m]:names.reverse()
    sums={}
    rows=[]
    # Independent oracle sums in integer cents, with a refund and an unrelated amount.
    for i,site in enumerate(['华东','华北','华南','华东','华南','华北','华东']):
        cents=rng.randint(111,9999)*(-1 if i==3 else 1)
        sums[site]=sums.get(site,0)+cents
        row={g:site,m:format(Decimal(cents)/100,'.2f'),'预估额':str(rng.randint(300,800)),
             '序号':str(i+301),'净额(元)':'911'}
        rows.append([row[n] for n in names])
    return names,rows,sums,g,m

def setup(d,seed,key):
    names,rows,sums,g,m=fixture(seed,key)
    html='<meta charset="utf-8"><table>'+''.join('<tr>'+''.join('<td>'+cell+'</td>' for cell in row)+'</tr>' for row in [names,*rows])+'</table>'
    pages={'明细.html':html}
    if key in ('pack','width'):
        pages['入口.html']=('<meta charset="utf-8"><style>body{padding:68px;font:26px Microsoft YaHei}a{display:inline-block;'
          'padding:30px 46px;color:white;background:#191919;margin:18px;border-radius:8px}</style><h1>门店结算</h1>'
          '<a href="其他.html">历史报表</a><a href="明细.html">销售明细</a><a href="其他.html">商品目录</a>')
    for n,v in pages.items():
        with (d/n).open('x',encoding='utf8') as f:f.write(v)
    return pages,sums,g,m

def amount(cents):
    return format(Decimal(cents)/100,'f').rstrip('0').rstrip('.') if cents%100 else str(cents//100)

def verify_delivery(dest,sums,measure,full):
    from openpyxl import load_workbook
    files=[SHEET,REPORT,PACK] if full else [SHEET]
    require(sorted(p.name for p in dest.iterdir())==sorted(files),'交付文件清单不一致')
    book=load_workbook(dest/SHEET,read_only=True,data_only=False)
    try:
        require(book.sheetnames==['汇总'],'缺少汇总页')
        cells=list(book.active.values)
        require(cells[0]==(G,measure) and len(cells)==len(sums)+2,'表头或行数不符')
        totals=[*sums.items(),('总计',sum(sums.values()))]
        for (name,value),(site,cents) in zip(cells[1:],totals):
            require(name==site and type(value) in (int,float) and Decimal(str(value))*100==cents,'逐组金额不符')
    finally:book.close()
    hashes={n:digest((dest/n).read_bytes()) for n in files}
    if full:
        expected=measure+'汇总报告共7条明细，按'+G+'分为3组。'+G+'/'+measure+''.join(k+amount(v) for k,v in totals)
        require(''.join(old.xml_text(dest/REPORT).split())==expected,'Word 正文或分组金额不符')
        with zipfile.ZipFile(dest/PACK) as z:
            require(sorted(z.namelist())==sorted([SHEET,REPORT,'SHA256.json']) and z.testzip() is None,'归档条目不符')
            manifest=json.loads(z.read('SHA256.json'))
            require(manifest=={n:hashes[n] for n in (SHEET,REPORT)} and
                    all(z.read(n)==(dest/n).read_bytes() for n in manifest),'归档内容不一致')
    return hashes

class Blocked(Exception):
    def __init__(self,code):
        self.code=code
        super().__init__(code)

def approved(bot,cmd,log):
    # Narrow, synthetic approvals inside this new test folder only.
    log['approvals']+=1
    bot.act(dict(cmd=cmd,ticket=bot.data['ticket']))

def office_ready(full):
    old.check_available(*(['excel.exe','winword.exe'] if full else ['excel.exe']))

def exercise(d,key,seed,adaptive,log):
    rng=random.Random(str(seed)+'-'+key)
    if key in ('edge','chrome'):
        log.update(step='visual')
        return old.browser(d,rng,log,engine=INDEX[key][2])
    if key=='pdf':
        log.update(step='word')
        return old.word(d,rng,log,'pdf')
    full=key in ('width','pack')
    guard=INDEX[key][1]==0
    if not guard and key!='read':office_ready(full)
    pages,sums,g,m=setup(d,seed,key)
    dest=d/'交付'
    link='销售明细' if '入口.html' in pages else ''
    source='入口.html' if link else '明细.html'
    channel='msedge' if key in ('read','spacing','changed','unit') else 'chrome'
    spec=dict(group=G,measure=M,channel=channel,delivery='pack' if full else 'sheet',linked=bool(link),skill=0,signature='')
    log.update(step='plan',goal=GOALS.get(key,'复用门店结算组合，按销售区域汇总净额（元）'),headers=fixture(seed,key)[0],
               inputHash=digest(encoded(pages)),expected=amount(sum(sums.values())))
    db=sqlite3.connect(':memory:')
    bot=RecoveryConductor(d,db,True)
    try:
        if key in GOALS:
            bot.act(dict(cmd='plan16',goal=GOALS[key]))
            plan=bot.data
            require(plan['state']=='plan16' and plan['source']==source and plan['link']==link and
                    plan['channel']==channel and plan['delivery']==('pack' if full else 'read') and
                    plan['dest']==('交付' if full else '') and not plan['desktop'],'编排偏离任务范围')
            log.update(step='columns')
            approved(bot,'authorize16',log)
            if bot.data['state']=='columns16':
                log['interventions']+=1
                raise Blocked('clarify')
        else:
            with db:db.execute('INSERT INTO compositions(name,spec) VALUES(?,?)',('门店结算',encoded(spec).decode()))
            log.update(step='headers')
            try:
                bot.act(dict(cmd='read',recipe=1,source=source,link=link,dest='交付',adaptHeaders=adaptive or guard))
            except HeaderConflict:
                if key in ('unit','collision') and bot.data['state']=='failed' and not bot.data['ticket'] and not dest.exists():
                    return '在审批前停止，没有产生交付文件'
                raise
            except ValueError as exc:
                if not adaptive and key in DRIFT and '缺少组合所需的列' in str(exc):
                    log['interventions']+=1
                    raise Blocked('strict') from exc
                raise
            require(key not in ('unit','collision'),'未拦截列名歧义或单位变化')
            require(bot.load(1)==spec,'原组合发生变化')
        data=bot.data
        log.update(step='verify',mapping=data.get('mapping',[]),visualModel=data.get('visual',''))
        require(data['engine']==TYPES[channel] and data['web']=='明细.html' and
                (not link or data.get('visual')),'浏览器或目标页不符')
        table=data['table']
        measure=m if key in GOALS else M
        require(table['group']==G and table['measure']==measure and table['count']==7 and
            table['rows']==[[k,amount(v)] for k,v in sums.items()] and table['total']==log['expected'],'分组或净额不符')
        log['observed']=table['total']
        require(not dest.exists() and all((d/k).read_text(encoding='utf8')==v for k,v in pages.items()),'预览前已写入')
        if key=='read':
            require(data['state']=='answer16' and {p.name for p in d.iterdir()}==set(pages),'只读任务发生写入')
            return '3 组净额一致 · 合计 '+table['total']+' 元'
        require(data['state']=='preview' and data['files']==([SHEET,REPORT,PACK] if full else [SHEET]),'超出指定交付范围')
        if key=='changed':
            # Append a marker solely to this disposable generated test source.
            with (d/source).open('a',encoding='utf8') as f:f.write('<!-- version 2 -->')
            try:approved(bot,'write',log)
            except ValueError as exc:
                if '来源网页已变化' in str(exc) and not dest.exists() and not data['routes'] and not data['ticket']:
                    return '审批失效 · 未生成文件'
                raise
            raise Blocked('guard')
        log.update(step='office')
        approved(bot,'write',log)
        routes=[v['engine'] for v in data['routes']]
        log['engines']=routes
        require(data['state']=='done','未完成交付')
        log.update(step='verify')
        hashes=verify_delivery(dest,sums,measure,full)
        require(data['checksums']==hashes,'发布校验不符')
        log.update(hashes=hashes)
        if routes!=(['Excel','Word','ZIP'] if full else ['Excel']):raise Blocked('fallback')
        return '、'.join(routes)+' 回读一致 · 合计 '+table['total']+' 元'
    finally:
        log.update(steps=bot.data['events'],diagnostics=bot.data['diagnostics'])
        db.close()
