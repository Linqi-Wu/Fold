"""Interpret an explicit replacement for an occupied comparison report.

These pure checks bind two user messages to one prompt. They never authorize
creation or infer a report from the prompt text. The caller must separately
authenticate the chat, earlier comparison and unexpired pending request.
"""
import re
import unicodedata

import filename71
import save67


INVALID = ('这次没有保存。请重新选择原件并核对，再指定未占用的文件名。'
           ' / Nothing saved. Compare the originals again and choose an unused name.')


def prompt(request):
    target = save67.parse(request)
    if target is None:
        raise ValueError(INVALID)
    if re.match('[a-z]', request.strip(), re.I):
        return (f'“{target}” already exists. The original is unchanged. To save this comparison, '
                'reply within five minutes with New filename: "Another.md". '
                'Review the new report before approving it, or reply “Cancel this save.”')
    return (f'「{target}」已存在，原件未改动。要另存这次核对结果，请在五分钟内回复「新文件名是“另一份.txt”」。'
            '我会先展示新报告，等你批准后再新建。也可回复「取消保存」。')


def distinct(first, second):
    return unicodedata.normalize('NFKC', first).casefold() != unicodedata.normalize('NFKC', second).casefold()


def replacement(request, response, answer):
    """Validate both old and new destinations using the report name policy."""
    if response != prompt(request):
        raise ValueError(INVALID)
    if filename71.labelled(answer):
        name = filename71.parse(answer)
        # A literal note filename is not necessarily a valid report filename.
        if not name or save67.parse(f'Save the last comparison as "{name}".') != name:
            raise ValueError(INVALID)
    else:
        name = save67.parse(answer)
    if not name or not distinct(save67.parse(request), name):
        raise ValueError(INVALID)
    return name
