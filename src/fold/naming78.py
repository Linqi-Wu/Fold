"""Recognize a missing report name without selecting files or authorizing a write."""
import re

import attachments57
import filename71
import project56
import report66

_ZH = re.compile(
    r'(?P<query>.+?)(?P<sep>[，,。；;！？?]|然后|并且|并)\s*(?:请)?'
    r'(?:保存(?:这次的?|本次的?)?(?:核对|比较|比对|对比)?(?:结果|报告)'
    r'|(?P<table>(?:(?:把|将)?(?:核对|比较|比对|对比)?(?:结果|报告))?'
    r'(?:保存为|保存成|另存为)\s*Markdown\s*表格))\s*[。！!]?', re.I)
_EN = re.compile(
    r'(?P<query>.+?)(?P<sep>[.?!;,]| and(?: then)? | then )\s*(?:please )?'
    r'save (?:the )?(?:comparison results?|comparison|results?|report)'
    r'(?P<table> as (?:a )?Markdown table)?[.!]?', re.I)
_INVALID = ('请重新选择原件，说明核对要求和一个新文件名。'
            ' / Select the originals again and specify the comparison and a new filename.')


def _match(text, names):
    if type(text) is not str or not 1 <= len(text) <= 600 or not text.isprintable():
        return None
    raw = text.strip()
    match = _ZH.fullmatch(raw) or _EN.fullmatch(raw)
    if not match or report66.restricted(raw):
        return None
    query = match['query'].rstrip() + (match['sep'] if match['sep'] in '?？' else '')
    try:
        goal, output = attachments57.bind(query, names)
        if output or not 2 <= len(names) <= 6:
            return None
        spec = project56.compile_request(goal, sorted(names), '')
    except ValueError:
        return None
    lang = 'zh' if match.re is _ZH else 'en'
    if not spec or (spec.get('compare64') or spec.get('compare65')) != lang or spec['sources'] != names:
        return None
    return query, lang, bool(match['table']), spec


def prompt(text, names):
    """An explicit compare-and-save request is required, even for a temporary offer."""
    parsed = _match(text, names)
    if not parsed:
        return None
    _, lang, table, _ = parsed
    if lang == 'en':
        kind = 'Markdown table (.md)' if table else 'comparison report (.txt or .md)'
        reply = (f'What new filename should I use for the {kind}? Within five minutes, reply here with '
                 'New filename: "Review.md". I will show the plan for approval. To stop, reply “Cancel this save.”')
    else:
        kind = 'Markdown 表格（.md）' if table else '核对报告（.txt 或 .md）'
        reply = (f'这份{kind}要用什么新文件名？请在五分钟内回复「新文件名是“核对报告.md”」。'
                 '我会先展示计划，等你批准后再新建。也可回复「取消保存」。')
    return reply, table


def complete(text, names, answer):
    """Recompile the two explicit instructions and compare the complete projection."""
    parsed = _match(text, names)
    target = filename71.parse(answer)
    if not parsed or not target:
        raise ValueError(_INVALID)
    query, lang, table, spec = parsed
    if table and not target.lower().endswith('.md'):
        raise ValueError(_INVALID)
    if lang == 'en':
        action = 'Save the result as ' + ('a Markdown table in ' if table else '')
        task = query + (' ' if query.endswith('?') else '. ') + action + '"' + target + '".'
    else:
        action = '将结果' + ('以 Markdown 表格' if table else '') + '保存为'
        task = query + ('' if query.endswith(('?', '？')) else '，') + action + '“' + target + '”。'
    goal, dest = attachments57.bind(task, names)
    expected = dict(spec, report66=True)
    if table:
        expected['table77'] = True
    if dest != target or project56.compile_request(goal, sorted(names), target) != expected:
        raise ValueError(_INVALID)
    return goal, target
