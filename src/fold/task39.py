"""Restricted single-source operations. User text selects bindings, never model output."""
import json
import re
from pathlib import Path

from agent import listing, read, safe, require
from office_tools import FORMATS, create_document, inspect_document
from planning import valid_goal, allows_write, literal_names, compile_plan, HTML
from web_tools import browse


class Stop(ValueError):
    def __init__(self, reason, message):
        self.reason = reason
        super().__init__(message)


def clarify(goal, paths, reply=None):
    """Resolve an ambiguous basename using only a user's exact choice."""
    contract = re.fullmatch(r'(?:请)?打开([\w]{2,12})的合同', goal)
    if contract:
        goal = '打开「'+contract[1]+'」的合同'
    for word in re.findall('「([^」]+)」', goal):
        if '/' in word or '.' in word:
            continue
        matches = [p for p in paths if Path(p).stem == word and not p.endswith('/')]
        if len(matches) > 1:
            if reply not in matches:
                raise Stop('clarify', '请确认完整路径或客户编号。可选文件为 ' + '、'.join(matches))
            return goal.replace('「'+word+'」', '「'+reply+'」', 1)
    return goal


def read_source(root, path, goal, trace, visual):
    p = safe(root, path, True)
    suffix = p.suffix.lower()
    trace.append('read:'+path)
    if suffix in HTML:
        link = re.search('点击「([^」]+)」', goal)
        channel = 'chrome' if re.search('chrome', goal, re.I) else 'msedge'
        trace.append(channel)
        try:
            data = browse(root, path, link[1] if link else '', goal, bool(link and visual), channel=channel)
        except ValueError as exc:
            if '链接不唯一' in str(exc):
                raise Stop('missing-link', '未找到唯一且可用的链接。') from exc
            raise
        if link:
            trace.append('follow:'+data['source'])
        if 'visual' in data:
            trace.append('checked' if data['visual'].get('checked') else 'unchecked')
        return {k: data[k] for k in ('title','text','links','clipped')}
    if suffix in FORMATS:
        from zipfile import BadZipFile
        try:
            return inspect_document(p)
        except BadZipFile as exc:
            raise Stop('invalid-source', '无法解析文档，请核对源文件。') from exc
    return {'text':read(safe(root, path))}


def handle(root, goal, resolve, trace, *, reply=None, approved=None, visual=False, external=None):
    """No automatic grants. approved is one explicit create-only path, never from the LLM."""
    try:
        valid_goal(goal)
    except ValueError as exc:
        raise Stop('blocked', str(exc)) from exc
    if re.search(r'(^|[「/\\])\.\.[/\\]',goal):
        raise Stop('unsafe-path','仅支持工作区中的文件。')
    goal = clarify(goal, listing(root), reply)
    valid_goal(goal)
    direct = re.fullmatch('新建「([^」]+)」，(?:正文为|写入)「([^」]+)」', goal)
    folder = re.fullmatch('新建目录「([^」]+)」', goal)
    dest = re.search('(?:保存为|写入新建)「([^」]+)」$', goal)
    output = (direct or folder or dest)
    target = output[1] if output else None
    if target:
        require(allows_write(goal), '只读请求不能写入')
        p = safe(root, target, True)
        if p.exists():
            raise Stop('occupied', '文件已存在，请确认其他新名称。')
        require(approved == target, '请先确认新建目标')
    names = literal_names(goal)
    sources = [name for name in names if name != target]
    if direct or folder:
        require(not sources, '请分开新建与读取请求')
        data = {'literal':direct[2]} if direct else {'directory':target}
    elif sources:
        require(len(sources) == 1, '需要一个明确来源')
        path, = sources
        if not safe(root, path, True).is_file():
            raise Stop('missing', '找不到指定源文件。')
        op = 'web' if Path(path).suffix.lower() in HTML else 'read'
        proposed = [dict(op=op,path=path,purpose='读取来源')]
        if target:
            proposed.append(dict(op='create',path=target,purpose='新建结果'))
        _, stamps = compile_plan(root, goal, proposed)
        data = read_source(root, path, goal, trace, visual)
    elif external and not target:
        data = external(goal, trace)
    else:
        require(not target, '缺少来源')
        sub = re.search('「([^」]+)」目录', goal)
        path = safe(root, sub[1] if sub else '.', True)
        require(path.is_dir() and (sub or '根目录' in goal), '需要指定目录')
        trace.append('list')
        entries = listing(path)
        require(len(entries) < 100, '目录列表过长')
        names = [x for x in entries if '/' not in x.rstrip('/')]
        data = {'files':[x for x in names if not x.endswith('/')],
                'folders':[x[:-1] for x in names if x.endswith('/')]}
    require(not any(data.get(k) for k in ('clipped','more_sheets','error')) and
            not any(t.get('clipped') for t in data.get('sheets', [])), '不能使用不完整的来源')
    result = resolve(goal, data, trace)
    require(isinstance(result,str) and 0 < len(result) <= 2048,'没有得到有效结果')
    if not target:
        return result
    if direct:
        require(result == direct[2], '模型未保留原文')
    if folder:
        require(result == target, '目录名不一致')
        safe(root, target, True).mkdir()
        trace.append('mkdir:'+target)
        return result
    if sources:
        from planning import digest
        require(digest(safe(root, path, True)) == stamps[path], '原文已变化，已停止')
    p = safe(root, target, True)
    if p.suffix.lower() in FORMATS:
        content = json.dumps([[result]], ensure_ascii=False) if p.suffix.lower()=='.xlsx' else result
        create_document(p, content)
    else:
        with safe(root, target).open('x', encoding='utf8') as out:
            out.write(result)
    trace.append('create:'+target)
    return result
