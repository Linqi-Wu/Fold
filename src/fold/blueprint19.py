"""Compile names and user instructions only. Nothing here opens a source file."""
from pathlib import Path
import json,re
from agent import listing,require,safe,validate
from journal import SECRET
from planning import valid_goal,completion
from orchestration import browser,quoted,QUOTES,delivery,UNSUPPORTED,JUST_READ,source_options_from_names
from pipeline import OUTPUTS,TYPES,heading,digest,encoded
from route_skills import key_ok

TABLE=('.xlsx','.htm','.html')
NOTES=('.md','.txt','.docx','.pdf')
TEXT='摘录.txt'
SUMMARY='总览.txt'
SYSTEM='''你是离线工作流规划员。根据材料名称、分段需求和已有组合，按原顺序为每段安排一个工具链。只返回 JSON：
{"items":[{"source":1,"group":"渠道","measure":"金额","out":"sheet","browser":"chrome","recipe":0}]}
source 是来源编号，存在歧义或未说明填 0。group 和 measure 逐字复制要求的分组和求和列，未指定填空字符串。
out 只允许 sheet（Excel），word（表格加日报），pack（表格和报告并归档），extract（文档摘录）。浏览器只用 chrome 或 msedge。
recipe 是可复用的组合编号，没有填 0。落地页不是新任务。总览由系统最后统一生成。每个分段只输出一项，禁止生成命令、文件路径和其他字段。'''
def names(plan):
    paths=[]
    for n,item in enumerate(plan['items'],1):
        for fn in ([TEXT] if item['out']=='extract' else OUTPUTS[item['out']]):
            paths.append(f'{n:02}-{fn}')
    return paths+([SUMMARY] if plan['summary'] else [])

def label_list(x):
    if x['out']=='extract':return ['读取文档','Qwen4 选句','核对原文']
    tools=['工作簿' if x['source'].lower().endswith('.xlsx') else TYPES[x['channel']]]
    if x['link']:tools.append('Holo3.1 核验链接')
    tools+=['分组求和','Excel']
    if x['out']!='sheet':tools.append('Word')
    if x['out']=='pack':tools.append('ZIP')
    return tools

def files(root):
    validate(root)
    return [s for s in listing(root) if s.lower().endswith(TABLE+NOTES) and not SECRET.search(s)]

def check_path(root,path,suffixes):
    require(type(path)==str and not SECRET.search(path) and path.lower().endswith(suffixes)
            and '\\' not in path and safe(root,path,True).is_file(),'来源缺失或路径不在工作区，请检查文件')
def recipe(db,k):
    key_ok(k)
    row=db.execute('SELECT name,spec FROM compositions WHERE id=? AND active=1',(k,)).fetchone()
    require(row,'依赖的组合已停用或不存在')
    r=json.loads(row[1])
    require(r['skill']==0 and not r['signature'] and not SECRET.search(row[0]),'不允许在工作流中自动调用窗口技能')
    return row[0],r
def validate_plan(root,db,plan,complete=True):
    validate(root)
    require(type(plan)==dict and set(plan)=={'items','summary'} and type(plan['summary'])==bool
            and type(plan['items'])==list and 1<=len(plan['items'])<=4,'工作流结构无效')
    for x in plan['items']:
        require(type(x)==dict and set(x)=={'source','follow','link','out','channel','group','measure','recipe','ref','title'}
                and type(x['recipe'])==int and all(type(v)==str for k,v in x.items() if k!='recipe'),'步骤字段无效')
        note=x['out']=='extract'
        require(note or x['out'] in OUTPUTS,'不支持此交付类型')
        require(x['channel'] in TYPES,'浏览器不在清单中')
        if x['source'] or complete:check_path(root,x['source'],NOTES if note else TABLE)
        if note:
            require(not any(x[k] for k in ('recipe','ref','title','group','measure','link','follow')),'摘录步骤不允许额外操作')
            continue
        for k in ('group','measure'):
            if x[k] or complete:require(heading(x[k]) and not SECRET.search(x[k]),'请补充分组列和求和列')
        require(not x['group'] or x['group']!=x['measure'],'两列不能相同')
        if x['link']:
            require(re.fullmatch(r'[\w（）() \-]{1,60}',x['link']) and not SECRET.search(x['link'])
                    and not x['source'].lower().endswith('.xlsx'),'只支持具名的本地网页链接')
            if x['follow'] or complete:check_path(root,x['follow'],('.htm','.html'))
            require(not x['follow'] or x['follow']!=x['source'],'落地页不能是入口页')
        else:require(not x['follow'],'未指定链接时不允许额外页面')
        if x['recipe']:
            name,r=recipe(db,x['recipe'])
            require(x['title']==name and digest(encoded(r))==x['ref'] and not x['source'].lower().endswith('.xlsx')
                and r==dict(channel=x['channel'],group=x['group'],measure=x['measure'],skill=0,
                    signature='',delivery=x['out'],linked=bool(x['link'])),'原组合已改变，请重新生成工作流')
        else:require(not x['ref'] and not x['title'],'组合引用无效')
    return plan

def split(goal):
    valid_goal(goal)
    require(len(goal)<=900 and not SECRET.search(goal) and not re.search(r'://|[a-zA-Z]:[\\/]|\\\\|\.\.[\\/]',goal),'只支持非敏感的工作区相对路径')
    plain=re.sub(QUOTES,'',goal)
    require(not UNSUPPORTED.search(plain) and not JUST_READ.search(plain) and not re.search(
        r'不要|不得|禁止|无需|不准|不许|排除|不生成|不写|不保存|不创建|只返回|仅返回|改写|窗口|桌面技能|运行程序|合并表|关联表|重命名|仅预览|只预览|不允许|不授权|只看|合并到|保存到|另存|指定目录|新建目录|文件夹',plain),
        '工作流只支持新建标准交付目录。只读、指定目标或其他操作请另行处理')
    summary=bool(re.search(r'总览|综合概览',plain))
    require(not re.search(r'总览表|总览.{0,5}(?:Excel|Word|xlsx|docx|pdf)',plain,re.I),'总览支持纯文本，请移除指定格式后重新核对')
    text=re.sub(r'^(?:请)?(?:帮我)?(?:生成|创建|新建|设计)?(?:一个)?工作流\s*[，,：:]?\s*','',goal.strip())
    chunks=re.split(r'[;；\n]+|[。](?=\s*(?:再|接着|然后|最后|并且|读取|提取|从))|[，,](?=\s*(?:再|然后|接着|最后)(?:把|将|用|从|读|提|打开|处理|对|复用|整理|查看))',text)
    parts=[]
    for p in chunks:
        p=p.strip(' 。,，\t')
        if not p:continue
        if re.fullmatch(r'(?:最后|再|并|统一|一起|另外|然后)*(?:生成|输出|给我|做|创建|制作|写|附上|附加|加上|加)?(?:一份|一个)?(?:总览|综合概览)(?:文件)?',p):continue
        parts.append(p)
    require(1<=len(parts)<=4,'每个工作流支持 1 到 4 份材料，请用分号分开')
    return parts,summary

def proposals(parts,choices,recipes):
    data=dict(分段需求=parts,来源=[dict(id=i,name=v) for i,v in enumerate(choices,1)],组合=recipes)
    for _ in range(2):
        obj=completion(SYSTEM,data,900,True)
        if type(obj)==dict and set(obj)=={'items'} and type(obj['items'])==list and len(obj['items'])==len(parts) and all(
            type(x)==dict and set(x)=={'source','group','measure','out','browser','recipe'}
            and type(x['source'])==int and 0<=x['source']<=len(choices)
            and type(x['recipe'])==int and x['recipe'] in [0]+[r['id'] for r in recipes]
            and all(type(x[k])==str and len(x[k])<=32 for k in ('group','measure','out','browser'))
            and x['out'] in (*OUTPUTS,'extract') and x['browser'] in TYPES for x in obj['items']):return obj['items']
        data['提示']='仅用约定字段与有效编号，每段一项，不要拆分链接、落地页和总览。'
    raise ValueError('模型没有给出可验证的步骤，请按一份材料一段描述需求')

def resolve_path(name,choices):
    hits=[s for s in choices if name.casefold() in (s.casefold(),Path(s).name.casefold())]
    require(hits,'找不到指定来源，请检查工作区、文件名与扩展名')
    return hits[0] if len(hits)==1 else ''

def compile_goal(root,db,goal):
    parts,summary=split(goal)
    choices=files(root)
    require(choices,'工作区没有可用的本地材料')
    recipes=[]
    for k, in db.execute('SELECT id FROM compositions WHERE active=1 ORDER BY id'):
        try:name,r=recipe(db,k)
        except (ValueError,KeyError,TypeError):continue
        recipes.append(dict(id=k,name=name,**r))
    require(len(recipes)<=60,'启用的组合过多，请精简组合清单')
    plans=proposals(parts,choices,recipes)
    items=[]
    for i,(part,p) in enumerate(zip(parts,plans),1):
        text=re.sub(QUOTES,'',part)
        names_in_part=[v.replace('\\','/') for v in re.findall(QUOTES,part) if v.lower().endswith(TABLE+NOTES)]
        link=quoted(part,'点击|链接|点开|跟随')
        require(not re.search(r'点击|点开|跟随',text) or link,'请用引号指定准确的链接文字')
        if not names_in_part:
            # A short filename cannot silently match the tail of a different path.
            mentions=[v for v in choices if re.search(r'(?<![A-Za-z0-9_./\\-])'+re.escape(v)+r'(?![A-Za-z0-9_./\\-])',part,re.I)]
            names_in_part=sorted(mentions,key=lambda v:part.casefold().index(v.casefold()))
        require(len(names_in_part)<=(2 if link else 1),'一段只处理一份材料，多个来源请用分号分开')
        source=resolve_path(names_in_part[0],choices) if names_in_part else ''
        follow=resolve_path(names_in_part[1],choices) if len(names_in_part)>1 else ''
        if not names_in_part:
            require(not re.search(r'\.(?:xlsx|html?|docx|pdf|md|txt)\b',part,re.I),'找不到指定文件，请给出带引号的完整工作区路径')
            match=source_options_from_names(choices,part)
            if len(match)==1 and p['source'] and choices[p['source']-1]==match[0]:source=match[0]
        note=bool(re.search('摘录|摘取|要点|摘要|提炼|提取原文|概括',text))
        if note:
            require(not link and not re.search('汇总|求和|合计|组合|归档|打包|生成.*(?:Excel|Word)',text,re.I),'摘录只交付原文要点，请将统计任务分开')
            items.append(dict(source=source,link='',follow='',out='extract',channel='chrome',group='',measure='',recipe=0,ref='',title=''))
            continue
        channel=browser(text)
        out=delivery(text)
        if out=='read' and re.search(r'日报|报告|简报',text):out='word'
        if out=='read' and re.search(r'Excel|汇总表',text,re.I):out='sheet'
        m=re.search(r'按(?:照)?\s*[“「"]?([\w（）() \-]{1,32}?)[”」"]?\s*(?:分组)?[，, ]*(?:合计|汇总|求和|加总|统计)\s*[“「"]?([\w（）() \-]{1,32}?)(?=[”」"，,。；;]|$|并|然后|生成|做成|输出)',part)
        g,v=(a.strip() for a in m.groups()) if m else ('','')
        if not m:
            g,v=[p[k] if p[k] and p[k] in text and heading(p[k]) else '' for k in ('group','measure')]
        title=quoted(part,'组合|技能')
        if re.search('组合|技能',text):require(title,'请用引号注明要复用的组合名')
        selected=next((r for r in recipes if r['name']==title),None) if title else None
        if title:require(selected,'没有同名的已启用组合，含窗口操作的组合请在跨应用组合页运行')
        if not title and source.lower().endswith(('.htm','.html')):
            candidates=[r for r in recipes if r['group']==g and r['measure']==v and r['delivery']==out
                        and r['linked']==bool(link) and (not channel or r['channel']==channel)]
            if len(candidates)==1 and candidates[0]['id']==p['recipe']:selected=candidates[0]
        if selected:
            require((not g or g==selected['group']) and (not v or v==selected['measure']) and
                (out=='read' or selected['delivery']==out) and (not channel or selected['channel']==channel)
                and selected['linked']==bool(link),'组合和本段指定的链接、浏览器、交付或列名冲突')
            g,v,out,channel=map(selected.get,('group','measure','delivery','channel'))
        require(out in OUTPUTS,f'第 {i} 段未注明交付内容，请说明生成 Excel、日报或归档')
        require(not (channel and source.lower().endswith('.xlsx')),'工作簿来源不使用浏览器')
        k=selected['id'] if selected else 0
        items.append(dict(source=source,link=link,follow=follow,out=out,channel=channel or p['browser'],group=g,measure=v,
            recipe=k,ref=digest(encoded(recipe(db,k)[1])) if k else '',title=selected['name'] if k else ''))
    return validate_plan(root,db,dict(items=items,summary=summary),False)

def missing(plan):
    result=[]
    for i,x in enumerate(plan['items']):
        for k in ['source']+(['follow'] if x['link'] else [])+([] if x['out']=='extract' else ['group','measure']):
            if not x[k]:result.append((i,k))
    return result

def load_saved(db,k):
    key_ok(k)
    row=db.execute('SELECT name,body,epoch FROM blueprints19 WHERE id=? AND active=1',(k,)).fetchone()
    require(row,'工作流已停用或不存在')
    return row[0],json.loads(row[1]),row[2]
def scheduled(root,db,s,m):
    k=m.get('workflow')
    title,plan,epoch=load_saved(db,k)
    validate_plan(root,db,plan)
    require(m.get('epoch')==epoch and m.get('fingerprint')==digest(encoded(plan)),'工作流已变化，请重新核对')
    s.update(workflow=k,plan=plan,epoch=epoch,fingerprint=digest(encoded(plan)),prefix='工作流',title=title)
    return s
