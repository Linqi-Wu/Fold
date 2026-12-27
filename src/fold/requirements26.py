"""Extract only user-grounded requirements. No model text is executed or used as a file choice."""
import re
from copy import deepcopy
from pathlib import Path
from agent import require,safe
from journal import SECRET
from planning import valid_goal
from pipeline import heading,short
from orchestration import QUOTES,quoted,browser
from mission_plan24 import KINDS,rule

OUTPUT={'read':'只回答','sheet':'仅生成 Excel','report':'仅生成 Word 报告','word':'生成 Excel 和 Word 报告','pack':'生成 Excel 和 Word 报告并归档'}
OP={'>':'超过','>=':'达到','<':'低于','<=':'不超过'}
PROMPT='''你负责理解一次中文任务补充，只提取用户这句话中明确表达的内容。仅返回 JSON
{"kind":"","group":"","measure":"","folder":"","source":""}。
kind 只可为 table（整表求和）、doc（原文摘录）、desktop（读取窗口）或空。其余字段必须逐字复制用户输入，不能猜测。
group 为用来分组的列名，measure 为要求求和的列名。folder 只指新建目录名，source 仅可为用户指定的完整文件名。
例如“各销售区域的净额加起来”中 group 为销售区域，measure 为净额。缺失的字段填空串。不生成指令或权限。'''
EXT=r'\.(?:xlsx|html?|txt|md|docx|pdf)'
READ=r'只回答|仅回答|直接回答|只读|只看结果|告诉我就好|只要结果|不要文件|不(?:要|用|需|必)?(?:再)?(?:生成|新建|保存|输出|导出)(?:任何)?文件'
BLOCK=r'://|[a-zA-Z]:[\\/]|\\|\.\.[\\/]|发给|发到|邮件|下载|付款|登录|转账|安装|脚本|命令|打印|编辑|写回|修改原|移动文件|粘贴|清空|剪贴板|关机|下单|同步到|调用插件|定时|每天|筛选|平均|排序|去重|过滤|合并多|中位|最大值|最小值|占比|只统计|只保留(?!\s*(?:Excel|Word|报告|汇总表))|前[一二三四五六七八九十\d]+名|\.(?:exe|bat|csv|pptx?|ps1|js|zip|xls|doc)(?![a-z])'
VAGUE=r'整理|汇总|统计|处理|分析|数据|明细|日报|周报|报表|要点|摘录|简报|文档|表格|报[告表]|算一下|帮我看看|巡检|读数'

def validate_text(text):
    require(type(text)==str and 0<len(text.strip())<=600,'请用 1 到 600 字说明需求')
    valid_goal(text)
    require(not SECRET.search(text) and not re.search(BLOCK,text,re.I),
            '请限定为本地整表分组求和、原句摘录、只读窗口或新建报告，不包含敏感信息')
    return text.strip()

def guided(goal):
    if type(goal)!=str:return False
    if re.search(r'先问我|边聊边定|帮我理清|一步步问',goal):return True
    if not re.search(EXT+'|窗口|技能',goal,re.I):return bool(re.search(VAGUE,goal))
    if re.search(EXT,goal,re.I) and not re.search('合计|汇总|摘录|原句|求和|只回答|只读|报告|生成|归档|窗口|技能',goal):return True
    return bool(re.search(r'整理|处理|帮我看看|分析一下',goal) and not re.search(r'按.+(?:汇总|合计)|只回答|摘录|生成|归档|窗口',goal))

def initial():
    return dict(table=False,source='',exact=False,docs=[],exactDocs=[],document=False,desktop=False,skill='',group='',measure='',
                later=False,channel='',link='',gate=[],out='',dest='')

def smart_summary(brief,*,picked_columns=False):
    """Only default the delivery choice after an explicit workbook and two columns."""
    if not brief.get('smartTable') or 'before' in brief:return False
    f=brief['facts']
    if (not f['table'] or not f['source'].lower().endswith('.xlsx') or not f['group'] or not f['measure']
            or f['out'] not in ('','read')
            or any(f[k] for k in ('dest','gate','desktop','document','channel','link','later'))):
        return False
    # Check whole turns, not just extracted facts. Never drop a qualifier,
    # a requested output, a correction, or an unrecognized clause.
    turns=brief['turns']
    if not 2<=len(turns)<=3 or turns[0]['reply']!=brief['first']:return False
    if not re.fullmatch(r'(?:请)?(?:帮我|给我|麻烦你)?(?:汇总|整理|统计|处理)(?:一下)?'
                        r'(?:销售|订单|库存|费用|交易)?(?:数据|明细|表格)[吧啊呢。！!？?]*',brief['first']):
        return False
    name=re.escape(f['source'])
    source=rf'(?:就用|用|选择|读取|选)?\s*(?:{name}|“{name}”|「{name}」|"{name}")'
    # Only a validated picker choice (including an ordinal) can set exact.
    if len(turns)==3 and not f['exact'] and not re.fullmatch(source+r'[。！!]?',turns[1]['reply']):return False
    if picked_columns:return len(turns)==3
    group,measure=f['group'],f['measure']
    if any(re.search(r'或|以及|和|并|再|只|仅|先|问|确认|等我|保存|另存|存为|写|归档|导出|生成|输出|报告|排除|条件|如果|若|不要|不含|除外|跳过|按|汇总|合计|求和|加总',v)
           for v in (group,measure)):return False
    columns=rf'按(?:照)?\s*{re.escape(group)}\s*(?:分组[，,]?\s*)?(?:汇总|合计|求和|加总)\s*{re.escape(measure)}'
    prefix=source+r'\s*[，,]\s*' if len(turns)==2 else ''
    suffix=r'\s*[，,]\s*(?:只回答|仅回答|只读)' if f['out']=='read' else ''
    return bool(re.fullmatch(prefix+columns+suffix+r'[。！!]?',turns[-1]['reply']))

def summary(f):
    pairs=[]
    if f['table']:
        pairs.append(['明细',f['source'] or '待选'])
        if f['source'].lower().endswith(('.html','.htm')) or f['channel']:
            pairs.append(['浏览器','Chrome' if f['channel']=='chrome' else 'Edge'])
        if f['link']:pairs.append(['链接',f['link']])
        calc='按'+(f['group'] or '待定列')+'汇总'+(f['measure'] or '待定列')
        pairs.append(['核算','授权后选列' if f['later'] else (calc if f['group'] or f['measure'] else '待确认')])
    if f['gate']:pairs.append(['条件','合计'+OP[f['gate'][0]]+f['gate'][1]+'，否则只回答'])
    if f['document']:pairs.append(['摘录','、'.join(f['docs']) or '待选'])
    if f['desktop']:pairs.append(['窗口技能',f['skill'] or '待选'])
    pairs.append(['交付',OUTPUT.get(f['out'],'待定')])
    if f['dest']:pairs.append(['新目录',f['dest']])
    return pairs

def outputs(f):
    return [k for k in OUTPUT if k in ('read','report') or f['table'] and (k!='sheet' or not f['document'])]

def update(f,patch):
    a=deepcopy(f)
    if 'source' in patch and patch['source']!=a['source'] and a['source']:
        a.update(link='',channel='',exact=False)
    a.update(patch)
    if a['out']=='read':a['dest']=''
    if a['out'] not in outputs(a):a['out']=''
    if a['later']:a.update(group='',measure='')
    if a['group'] and a['measure']:require(a['group']!=a['measure'],'分组和合计请指定不同的列')
    if a['source'].lower().endswith('.xlsx'):
        require(not a['channel'] and not a['link'],'链接和浏览器仅适用于工作区网页')
    require(len(set(a['docs']))==len(a['docs'])<=3,'最多选三份不同的摘录材料')
    return a

def grounded(text,field,model):
    proposed=model(PROMPT,dict(本轮用户原话=text,正待补充=field),220,True)
    if not isinstance(proposed,dict) or set(proposed)-{'kind','group','measure','folder','source'}:return {}
    return {k:v for k,v in proposed.items() if type(v)==str and v and
            ((k=='kind' and v in ('table','doc','desktop')) or (k!='kind' and v in text))}

def material(root,text,files,hint):
    explicit=[n for n in re.findall(QUOTES,text) if Path(n).suffix.lower() in KINDS]
    plain=re.sub(QUOTES,'',text)
    for path in sorted(files,key=len,reverse=True):
        if path in plain and not re.search(r'[/\w.-]'+re.escape(path),plain,re.ASCII):
            explicit.append(path)
            plain=plain.replace(path,' ')
    if re.search(EXT,plain,re.I):
        name=hint.get('source','')
        if not (name and name in plain and Path(name).suffix.lower() in KINDS):
            match=re.fullmatch(r'(?:请|改成|改用|换成|换用|用|读取|选择|就用|选)?([\w./（）\-]+?'+EXT+r')[。]?',plain,re.I)
            name=match[1] if match else ''
        require(name and plain.count(name)==1 and not re.search(EXT,plain.replace(name,''),re.I),
                '请用中文引号标出每份材料的完整文件名')
        explicit.append(name)
    names=[]
    for name in explicit:
        safe(root,name,True)
        options=[s for s in files if name.casefold() in (s.casefold(),Path(s).name.casefold())]
        names.append(options[0] if len(options)==1 else name)
    return names

def extract(root,f,text,field,files,skills,model):
    text=validate_text(text)
    hint=grounded(text,field,model)
    names=material(root,text,files,hint)
    if not names and field in ('source','docs','edit','ready'):
        shortname=re.fullmatch(r'(?:改用|换用|选|用|换成|就用)?(?:那份)?([\w-]+?)(?:那一?份|这份|那个|的)?[。]?',text)
        if shortname:
            match=[x for x in files if Path(x).stem==shortname[1] and
                   (field not in ('source','docs') or (KINDS[Path(x).suffix.lower()]=='doc')==(field=='docs'))]
            require(len(match)<=1,'有多份同名材料，请写出完整路径或从候选中选择')
            names=match
    tables=[n for n in names if KINDS[Path(n).suffix.lower()]!='doc']
    docs=[n for n in names if n not in tables]
    require(len(tables)<=1,'请只选一份明细，或明确要换成哪一份')
    plain=re.sub(QUOTES,'',text)
    for n in names:plain=plain.replace(n,' ')
    p={}
    if tables:p.update(table=True,source=tables[0],exact=False)
    if docs:
        add=bool(re.search(r'追加|再加|加上|另外|补充',plain))
        p.update(document=True,docs=(f['docs'] if add else [])+docs,exactDocs=f['exactDocs'] if add else [])
    if re.search('不用文档|不再摘录|不要摘录|取消摘录|去掉摘录',plain):p.update(document=False,docs=[],exactDocs=[])
    elif re.search('摘录|原句|要点|摘要|交接文档|文档内容',plain):p['document']=True
    if re.search('(?:不要|不再|不用|去掉|取消|跳过|无需)(?:再)?(?:查|读|读取|追加)?(?:窗口|巡检|监控|桌面)',plain):
        p.update(desktop=False,skill='')
    else:
        named=quoted(text,'技能|使用技能|调用技能')
        matched=[s['name'] for s in skills if s['name'] in plain]
        if named or matched or re.search('窗口|监控|巡检|实时读数|桌面技能',plain):
            require(named or len(matched)<=1,'请只选一个窗口技能')
            p.update(desktop=True,skill=named or (matched[0] if matched else f['skill']))
    app=browser(plain)
    if app:p.update(table=True,channel=app)
    link=quoted(text,'链接|点击|点开|跟随')
    require(link or not re.search(r'点击|点开|跟随链接',plain),'请在中文引号中写出链接原文')
    if link:
        require(short(link,80),'链接原文过长或含特殊字符')
        p.update(table=True,link=link)
    if re.search('不要链接|去掉链接|不用链接',plain):p['link']=''
    if re.search('取消条件|去掉条件|无条件|不设门槛|取消门槛',plain):p['gate']=[]
    elif re.search('超过|达到|低于|大于|小于|至少|如果|否则|门槛|阈值|才|高于|等于|[<>≥≤]',plain):
        s=re.sub(r'(?:门槛|阈值)(?:改为|改成|调为|调到|设为|是)?','合计',plain)
        if re.search(r'(?:超过|达到|至少|低于|不足|大于|小于|>=|<=|>|<|≥|≤)\s*\d+(?:\.\d+)?\s*[元件单台]?[。]?\s*$',s):
            s=s.rstrip('。')+'才继续'
        s=re.sub(r'^(?:改成|改为)?(?=超过|达到|至少|低于|大于|小于|[<>≥≤])','合计',s)
        p.update(table=True,gate=rule(s))
    if re.search(r'授权后选列|先看表头|先读表头|稍后选列|看完再选|不知道列名',plain):p.update(table=True,later=True)
    else:
        raw=re.sub(r'[“”「」"]','',text)
        g=re.search(r'按(?:照)?\s*([\w ]{1,32}?)\s*(?:分组|汇总|统计|合计|求和|加总|[，,。]|$)',raw)
        m=re.search(r'(?:合计|求和|加总|汇总|统计)\s*([\w ]{1,32}?)(?=[，,。！、]|$)',raw)
        group=g[1].strip() if g else hint.get('group','')
        measure=m[1].strip() if m else hint.get('measure','')
        if re.search(r'^(?:为|达到|超过|至少|高于|低于|不超过|不低于|大于|小于|总计|数据|一下|今天|明细|表格|结果)',measure):measure=''
        if not re.search(r'按|分组|各|每个|汇总|合计|加总|加起来|统计|求和|改为|换成|改成|改用|改按|改到',raw) and field!='columns':
            group=measure=''
        for k in ('group','measure'):
            if not f[k]:continue
            swap=re.search(r'(?:把|将)?'+re.escape(f[k])+r'\s*(?:改成|改为|换为|换成)\s*([\w ]{1,32})(?=[，,。]|$)',raw)
            if swap:
                if k=='group':
                    group=swap[1].strip()
                    if not m:measure=''
                else:
                    measure=swap[1].strip()
                    if not g:group=''
        for key,value in [('group',group),('measure',measure)]:
            if value:
                require(heading(value) and not SECRET.search(value),'请使用简短明确的表头原文')
                p.update(table=True,later=False)
                p[key]=value
    if re.search('明细|表格|工作簿|按.+分组|网页|整表|销售数据|汇总数据',plain):p['table']=True
    if not (f['table'] or f['document'] or f['desktop'] or p.get('document') or p.get('desktop') or p.get('table')):
        if re.search('数据|金额|销售|汇总|统计|报表|台账',plain) or hint.get('kind')=='table':p['table']=True
        elif hint.get('kind')=='doc':p['document']=True
        elif hint.get('kind')=='desktop':p['desktop']=True
    command=plain.split('否则')[0]
    # Remove explicitly declined formats before considering positive output signals.
    negative=r'(?:不要|不用|无需|不再|不想|不需要|不|取消|去掉)\s*(?:再)?(?:生成|新建|导出|输出|创建|保存|做)?\s*'
    no_word=negative+r'(?:Word\s*(?:简报|报告)?|简报|报告|周报|日报)'
    no_sheet=negative+r'(?:Excel\s*(?:表格|汇总表)?|汇总表|工作簿)'
    deny_word,deny_sheet=(bool(re.search(exp,command,re.I)) for exp in (no_word,no_sheet))
    command=re.sub(no_word+'|'+no_sheet,'',command,flags=re.I)
    remove_pack=re.search('不(?:用|要|再)?(?:归档|打包)|取消(?:归档|打包)|去掉(?:归档|打包)',command)
    read=bool(re.search(READ,command))
    pack=bool(re.search(r'打包|归档|压缩包|zip',command,re.I)) and not remove_pack
    sheet=bool(re.search(r'Excel|汇总表|工作簿',command,re.I))
    word=bool(re.search(r'Word|简报|报告|日报|周报',command,re.I))
    if '或' in command and sum([sheet,word,pack,read])>1:
        p['out']=''
    elif read:
        require(not (pack or re.search(r'(?<!不)(?:生成|输出|导出|新建)\s*(?:Word|报告|Excel|简报|日报)',command,re.I)),'只回答与文件交付冲突，请明确选择其中一种')
        p['out']='read'
    elif pack:
        require(not (deny_word or deny_sheet),'归档包含 Excel 和 Word，请选择一种交付方式')
        p['out']='pack'
    elif sheet and word:p['out']='word'
    elif word:p['out']='report'
    elif sheet and (field=='output' or re.search('生成|输出|交付|改成|只要|仅要|导出|保存|做成|给我|保留',command)):
        p['out']='sheet'
    elif deny_word or deny_sheet:
        if deny_word and not deny_sheet and f['out'] in ('word','sheet','pack'):p['out']='sheet'
        elif deny_sheet and not deny_word and f['out'] in ('word','report','pack'):p['out']='report'
        else:p['out']='read'
    elif remove_pack and f['out']=='pack':p['out']='word'
    folder=quoted(text,'目录|文件夹')
    if not folder and re.search('目录|文件夹',plain):folder=hint.get('folder','')
    if re.search('目录|文件夹',plain):
        require(folder and re.fullmatch(r'[\w（）() \-]{1,48}',folder) and not SECRET.search(folder),'请用引号写出一个简短的新目录名')
        safe(root,folder,True)
        require(not read,'只回答时不创建目录')
        p['dest']=folder
    return p

def question(f,files,skills,examples):
    def q(field,text,items=()):return dict(field=field,text=text,items=list(items))
    if not (f['table'] or f['document'] or f['desktop']):
        return q('kind','你想让我先做哪类工作？',[
          ('明细分组求和',dict(table=True)),('摘录文档原句',dict(document=True)),('查看窗口读数',dict(desktop=True))])
    if f['table']:
        name=f['source']
        opts=[x for x in files if KINDS[Path(x).suffix.lower()] in ('web','sheet') and
              (not (f['channel'] or f['link']) or KINDS[Path(x).suffix.lower()]=='web')]
        similar=[x for x in opts if Path(x).name.casefold()==name.casefold()]
        if not name or name not in opts or len(similar)>1 and '/' not in name and not f.get('exact'):
            if name and len(similar)>1:opts=similar
            text='哪份明细对应这次任务？会对整张表分组求和。'
            if name:text='有同名的明细，请指定完整路径。' if len(similar)>1 else '没有找到指定明细，请补齐文件或明确改选。'
            if not opts:text+=' 请先在工作区放入本地网页或 Excel 明细，再刷新候选。'
            return q('source',text,[(x,dict(source=x,table=True,exact=True)) for x in opts])
        if not f['later'] and not (f['group'] and f['measure']):
            opts=[(label+' · 按'+g+'汇总'+v,dict(group=g,measure=v,later=False)) for label,g,v in examples]
            opts.append(('授权后选列',dict(later=True)))
            return q('columns','按哪一列分组，合计哪一列？可以说「按门店汇总金额」，也可以授权后看表头再选。',opts)
    if f['document']:
        docs=[x for x in files if KINDS[Path(x).suffix.lower()]=='doc']
        for i,name in enumerate(f['docs'] or ['']):
            similar=[x for x in docs if Path(x).name.casefold()==name.casefold()]
            if name in docs and (len(similar)<2 or name in f['exactDocs']):continue
            opts=similar if len(similar)>1 else docs
            title='请核对第 '+str(i+1)+' 份摘录材料的完整路径。' if name else '从哪份文档摘录原句？可以一次写出最多三份完整文件名。'
            return q('docs',title,[(x,dict(docs=f['docs'][:i]+[x]+f['docs'][i+1:],exactDocs=f['exactDocs']+[x])) for x in opts])
    if f['desktop'] and f['skill'] not in [s['name'] for s in skills]:
        return q('window','使用哪个已保存的只读窗口技能？' if skills else '尚无可用的只读窗口技能。请先完成示教，或说明「去掉窗口」。',
                 [(s['name']+' · '+s['app'],dict(skill=s['name'])) for s in skills])
    if not f['out']:return q('output','结果怎么交付？新建文件前还会单独确认。',[(OUTPUT[x],dict(out=x)) for x in outputs(f)])
    if f['gate'] and f['out']=='read' and not (f['document'] or f['desktop']):
        return q('gate','目前只需计算，条件之后没有其他动作。要去掉条件，还是补充交付要求？',[('去掉条件',dict(gate=[])),('重新选择交付',dict(out=''))])
    return q('ready','需求已齐。请核对当前要求，或继续补充。')

def canonical(f):
    lines=[]
    if f['table']:
        channel={'chrome':'用 Chrome ','msedge':'用 Edge ','':''}[f['channel']]
        lines.append(channel+'读取“'+f['source']+'”')
        if f['link']:lines.append('点击链接“'+f['link']+'”')
        if not f['later']:lines.append('按'+f['group']+'汇总'+f['measure'])
    tail=[]
    if f['document']:tail.append('从'+'、'.join('“'+n+'”' for n in f['docs'])+'摘录原句')
    if f['desktop']:tail.append('追加技能“'+f['skill']+'”的窗口读数')
    tail.append(OUTPUT[f['out']]+('到目录“'+f['dest']+'”' if f['dest'] else ''))
    condition='合计'+OP[f['gate'][0]]+f['gate'][1]+'才' if f['gate'] else ''
    return '，'.join(lines+[condition+'，'.join(tail)])+('，否则只回答' if condition else '')+'。'
