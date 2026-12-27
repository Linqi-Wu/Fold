"""Small-model structured extraction. Model proposals have no file or browser authority."""
import json
import operator
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from agent import require
from amount34 import column, MONEY

COMPARE = {'达到':operator.ge,'至少':operator.ge,'不低于':operator.ge,'大于等于':operator.ge,
           '超过':operator.gt,'大于':operator.gt,'小于':operator.lt,'低于':operator.lt,
           '不超过':operator.le,'至多':operator.le,'等于':operator.eq}
SUFFIXES = {'Markdown':('.md',),'文本':('.txt',),'网页':('.html','.htm'),'Python':('.py',),'CSV':('.csv',)}
LABEL = re.compile(r'^[ \t]*([\w \-]{1,30}?)(?:[ \t]*[：:][ \t]*|[ \t]+)([^；;\n]+)$')


def money(n):
    return str(n.quantize(Decimal('.01'),rounding=ROUND_HALF_UP))


def sheet(goal, data):
    sheets = data['sheets']
    require(len(sheets)==1 and not sheets[0].get('clipped'), '请选择一个完整的工作表')
    rows = sheets[0]['rows']
    require(len(rows)>1 and all(len(r)==len(rows[0]) for r in rows), '需要完整的数据行')
    cols = [i for i,key in enumerate(rows[0]) if MONEY.search(key)]
    require(len(cols)==1, '需要唯一金额列')
    j, = cols
    source = column(rows,j)
    require(source, '金额列格式不一致或包含公式')
    values = [Decimal(s) for s in source]
    total = sum(values)
    options = {'合计':money(total),'平均':money(total/len(values)),'最高':money(max(values)),
               '最低':money(min(values)),'记录数':str(len(values))}
    hints = {'合计':'合计|总和|净收入|总计','平均':'平均|均值','最高':'最高|最大',
             '最低':'最低|最小','记录数':'多少条|记录数|几条|行数'}
    comparisons = re.findall('('+'|'.join(sorted(COMPARE,key=len,reverse=True))+r')\s*(-?\d+(?:\.\d+)?)',goal)
    if comparisons:
        require(len(comparisons)==1, '一次只支持一个金额条件')
        word, threshold = comparisons[0]
        idx = [i for i,v in enumerate(values) if COMPARE[word](v,Decimal(threshold))]
        options['筛选金额'] = ','.join(money(values[i]) for i in idx)
        if rows[0].count('项目')==1:
            options['筛选项目'] = ','.join(rows[i+1][rows[0].index('项目')] for i in idx)
        require(not any(re.search(p,goal) for p in hints.values()),'不支持在筛选后合计')
        return options,['筛选项目' if '项目' in goal else '筛选金额']
    return options,[k for k,p in hints.items() if re.search(p,goal)]


def choices(goal,data):
    require(not data.get('clipped') and not data.get('more_sheets') and not data.get('error'),'材料不完整')
    # File names and values in quotes do not determine the arithmetic operation.
    query = re.sub('[「“《"][^」”》"]+[」”》"]','',goal)
    if 'sheets' in data:
        return sheet(query,data)
    if 'literal' in data or 'directory' in data:
        return {'保留原文':data.get('literal'),'新建目录':data.get('directory')},[
            '新建目录' if 'directory' in data else '保留原文']
    if 'files' in data:
        files = sorted(data['files'])
        keys = [k for k in SUFFIXES if k.lower() in query.lower()]
        require(len(keys)<=1,'请只选择一个文件类型')
        if keys:
            files = [x for x in files if Path(x).suffix.lower() in SUFFIXES[keys[0]]]
        options = {'文件名':','.join(files),'文件数':str(len(files))}
        if 'folders' in data:
            options['目录数'] = str(len(data['folders']))
        key = ('目录数' if re.search('几个子目录|多少个?目录',query) else
               '文件数' if re.search('几个|多少|数量|总数',query) else '文件名')
        return options,[key]
    lines = data['text'].splitlines()
    require(lines,'正文为空')
    options = {'首行':lines[0],'末行':lines[-1],'行数':str(len(lines))}
    hints = {'首行':'第一行|首行','末行':'最后一行|末行','行数':'行数|多少行|几行'}
    if 'pages' in data:
        options['页数'] = str(data['pages'])
        hints['页数'] = '几页|页数|多少页'
    if 'title' in data:
        options['标题'] = data['title']
        hints['标题'] = '标题'
    if 'links' in data:
        options['链接数'] = str(len(data['links']))
        options['链接名'] = ','.join(data['links'])
        hints.update(链接数='几个链接|链接数|多少个?链接',链接名='链接名|列出.*链接')
    matches = [k for k,p in hints.items() if re.search(p,query)]
    for line in lines:
        match = LABEL.fullmatch(line)
        if not match and re.match(r'^\s*[\w\-]{1,20}号[ ：:\t]+[A-Za-z0-9_.\-]+[；;]',line):
            match = LABEL.fullmatch(re.split('[；;]',line,1)[0])
        if match and match[1] in query:
            key = '字段'+match[1]
            require(key not in options,'发现同名字段，请指定范围')
            options[key] = match[2].strip()
            matches.append(key)
    return options,matches


def propose(goal, keys):
    import qwen
    schema = dict(type='object',properties={'op':dict(type='string',enum=keys)},
                  required=['op'],additionalProperties=False)
    payload = dict(model=qwen.MODEL,temperature=0,seed=39,stream=False,max_tokens=40,
                   messages=[dict(role='system',content='只选择一个与用户目标相符的取值操作。返回 JSON {"op":"操作名"}，不执行命令。'),
                             dict(role='user',content=json.dumps(dict(请求=goal,可选操作=keys),ensure_ascii=False))],
                   chat_template_kwargs={'enable_thinking':False},
                   response_format=dict(type='json_object',schema=schema))
    reply = qwen.api('/v1/chat/completions',payload)['choices'][0]
    require(reply.get('finish_reason')!='length','模型回复被截断')
    obj = json.loads(reply['message']['content'])
    require(type(obj)==dict and set(obj)=={'op'} and obj['op'] in keys,'模型没有选择可用操作')
    return obj['op']


def resolve(goal,data,trace):
    options, matches = choices(goal,data)
    require(len(matches)==1 and matches[0] in options, '操作不唯一或没有指定字段，请澄清')
    selection = propose(goal,list(options))
    trace.append('model:'+selection)
    if selection != matches[0]:
        # A unique, explicit instruction outranks a mismatched proposal.
        selection = matches[0]
        trace.append('corrected:'+selection)
    result = options[selection]
    require(isinstance(result,str) and result.strip(),'该操作没有可用结果')
    return result


def workflow_steps(goal):
    """Opt-in grammar. Only literal, local, single-source tasks, with one optional new output."""
    expr = re.fullmatch(r'精确提取\s*「([^「」]+)」\s*(?:的)?([^「」，,。]+?)(?:[，,]\s*保存为「([^「」]+)」)?[。]?',goal.strip())
    require(expr,'请使用 精确提取「文件名」字段名，可加 ，保存为「新文件名」')
    source,metric,dest = expr.groups()
    metric = metric.strip()
    require('://' not in source and (not dest or '://' not in dest),'精确提取只读取本地文件')
    ext = Path(source).suffix.lower()
    if ext=='.xlsx':
        require(re.fullmatch(r'(?:金额)?(?:合计|总计|平均值?|最高|最低|最大值|最小值|记录数)|金额(?:达到|超过|小于|不低于|不超过)-?\d+(?:\.\d+)?的?(?:项目名|金额)',metric),
                '请指定单列金额统计或一个明确的金额筛选条件')
    else:
        require(re.fullmatch(r'[\w\-]{1,30}',metric),'一次只支持一个字段或行号')
    steps = [dict(op='web' if ext in ('.htm','.html') else 'read',path=source,purpose=metric)]
    if dest:
        steps.append(dict(op='create',path=dest,purpose='写入已核验的值'))
    return steps


def workflow_result(goal,step,evidence):
    steps = workflow_steps(goal)
    require(len(evidence)==1 and evidence[0]['path']==steps[0]['path'],'请只指定一个来源')
    require((len(steps)==1 and step['op']=='answer') or
            (len(steps)==2 and step['op']=='create' and step['path']==steps[1]['path']),'输出与预览不符')
    value = resolve(goal,evidence[0]['data'],[])
    if Path(step['path']).suffix.lower()=='.xlsx':
        return json.dumps([[value]],ensure_ascii=False)
    return value
