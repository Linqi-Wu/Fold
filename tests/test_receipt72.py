"""Synthetic control messages and persisted workflow shapes. No stored files."""
from copy import deepcopy
from hashlib import sha256
from unittest import TestCase

from receipt72 import literal, request


_SID = '2f9a0001' * 4
_STAMP = '2024-02-29T23:59:59'
_BODY = '  计划 007\n\tNext line\n'
_NAME = 'Brief  02.Md'


def _message(**changes):
    return {'action': 'verify72', 'id': 11, 'thread47': _SID, 'serial': 9, **changes}


def _saved(name=_NAME, body=_BODY, goal=None):
    """Reproduce the two evidence rows written by the literal writer."""
    if goal is None:
        goal = f'新建「{name}」，内容为「{body}」。'
    job = dict(id=11, goal=goal, sources={}, status='done', pause=False, time=_STAMP, error=None,
               steps=[dict(op='create', path=name, purpose='按批准的正文新建并回读', literal68=body),
                      dict(op='answer', path='', purpose='核对文件与原文')])
    marks = {
        1: dict(state='done', time=_STAMP, hash=sha256(body.encode('utf-8')).hexdigest(),
                result={'text': body}),
        2: dict(state='done', time=_STAMP, hash=None, result={'answer': '已生成并回读核验 ' + name}),
    }
    return job, marks


class Number(int):
    pass


class Text(str):
    pass


class Mapping(dict):
    pass


class VerifyMessage(TestCase):
    def refuse(self, m):
        with self.assertRaises(ValueError):
            request(m)

    def test_round_trip_and_safe_integer_limits(self):
        for n, serial in ((1, 2**53 - 1), (2**53 - 1, 1), (6, 6)):
            m = _message(id=n, serial=serial)
            original = m.copy()
            self.assertEqual(request(m), (n, _SID, serial))
            self.assertEqual(m, original)

    def test_no_caller_supplied_path_content_or_evidence(self):
        for key in ('path', 'file', 'name', 'text', 'body', 'digest', 'sha256', 'ticket', 'root',
                    'hash', 'mode', 'attachments', 'preview', 'approve', 'temporary47', 'request61'):
            with self.subTest(key=key):
                self.refuse(_message(**{key: None}))

    def test_all_correlation_fields_are_required(self):
        for key in _message():
            m = _message()
            del m[key]
            self.refuse(m)

    def test_exact_action_and_thread(self):
        for op in ('ask', 'approve', 'verify', 'Verify72', 'verify72 ', Text('verify72'), False, None):
            self.refuse(_message(action=op))
        for sid in ('', _SID[:-1], _SID + '0', _SID.upper(), 'x'*32, '０'*32, _SID + '\n',
                    _SID.encode(), None, False, Text(_SID)):
            self.refuse(_message(thread47=sid))

    def test_numbers_are_not_coerced_or_rounded(self):
        for field in ('id', 'serial'):
            for bad in (None, True, False, 0, -1, 2**53, 1.0, '1', [], {}, Number(2)):
                with self.subTest(field=field, bad=bad):
                    self.refuse(_message(**{field: bad}))

    def test_only_plain_json_objects_and_keys(self):
        for bad in (None, [], True, 'verify72', Mapping(_message()), {Text(k): v for k, v in _message().items()}):
            self.refuse(bad)


class LiteralReceipt(TestCase):
    def refuse(self, job, marks):
        with self.assertRaises(ValueError) as error:
            literal(job, marks)
        self.assertNotIn(_BODY, str(error.exception))
        self.assertNotIn(_NAME, str(error.exception))

    def test_exact_three_fields_and_no_mutation(self):
        job, marks = _saved()
        original = deepcopy((job, marks))
        expected = (_NAME, marks[1]['hash'], len(_BODY.encode('utf-8')))
        self.assertNotEqual(expected[2], len(_BODY))
        self.assertEqual(literal(job, marks), expected)
        self.assertEqual(literal(job, marks), expected)
        self.assertEqual((job, marks), original)

    def test_known_digest_and_english_goal(self):
        receipt = literal(*_saved('A.txt', 'abc', 'Create "A.txt" with the text "abc".'))
        self.assertEqual(receipt, ('A.txt', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad', 3))

    def test_utf8_and_original_whitespace_after_colon(self):
        text = '  行 09\n\n\t🌱\n'
        job, marks = _saved('信封.txt', text, '新建信封.txt，正文为：' + text)
        self.assertEqual(literal(job, marks), ('信封.txt', sha256(text.encode()).hexdigest(), len(text.encode())))

    def test_crlf_in_goal_is_normalized_only_by_literal_parser(self):
        job, marks = _saved()
        job['goal'] = job['goal'].replace('\n', '\r\n')
        self.assertEqual(literal(job, marks)[2], len(_BODY.encode()))
        marks[1]['result']['text'] = _BODY.replace('\n', '\r\n')
        self.refuse(job, marks)

    def test_clock_changes_do_not_invalidate_completed_data(self):
        job, marks = _saved()
        job['time'] = '2024-02-29T23:00:00'
        self.assertEqual(literal(job, {2: marks[2], 1: marks[1]})[0], _NAME)

    def test_required_job_shape_and_no_additional_fields(self):
        job, marks = _saved()
        for key in job:
            with self.subTest(key=key):
                self.refuse({k: v for k, v in job.items() if k != key}, marks)
        self.refuse(dict(job, target='A.md'), marks)

    def test_invalid_job_ids(self):
        job, marks = _saved()
        for bad in (0, -1, True, 2**53, '11', 11.0, Number(11)):
            self.refuse(dict(job, id=bad), marks)

    def test_not_a_completed_clean_workflow(self):
        job, marks = _saved()
        for status in ('cancelled', 'paused', 'failed', 'planned', 'running', 'Done', Text('done'), True):
            self.refuse(dict(job, status=status), marks)
        for flag in (True, 0, None, []):
            self.refuse(dict(job, pause=flag), marks)
        for error in ('cancelled', '', False, {}):
            self.refuse(dict(job, error=error), marks)

    def test_no_sources_even_if_empty_collection_is_wrong_type(self):
        job, marks = _saved()
        for sources in ({'Notes.txt': 'a'*64}, None, False, [], (), Mapping()):
            self.refuse(dict(job, sources=sources), marks)

    def test_unbound_or_unparseable_goal(self):
        job, marks = _saved()
        for goal in (None, True, [], '', 'Create a document.', '保存上一次的核对结果为“报告.md”。',
                     '请把上文存为“便签.txt”。', '新建“草稿.md”，内容为“损坏。', 'A'*1601, Text(job['goal'])):
            self.refuse(dict(job, goal=goal), marks)

    def test_exact_goal_binds_the_original_name_and_text(self):
        job, marks = _saved()
        self.refuse(dict(job, goal=job['goal'].replace('02', '03')), marks)
        self.refuse(dict(job, goal=job['goal'].replace('007', '008')), marks)

    def test_invalid_name_rejected_even_when_copied_everywhere(self):
        for name in ('../Note.md', 'docs/Note.txt', 'A.txt:input.md', 'NUL.txt', 'ＣＯＭ１.txt', 'Note.pdf',
                     'name.exe.txt', 'unsafe\u202e.md', 'B'*65 + '.md'):
            with self.subTest(name=name):
                self.refuse(*_saved(name=name))

    def test_invalid_body_rejected_even_with_matching_digest(self):
        for body in ('', '   ', 'A\x00B', 'A\ufeffB', '【用户补充】', 'A'*1600):
            self.refuse(*_saved(body=body))

    def test_exact_create_answer_sequence(self):
        job, marks = _saved()
        first, second = job['steps']
        for steps in ([], [first], [second, first], [first, first], [first, second, second], (first, second),
                      [None, second], [first, []], [dict(first, op='read'), second], [first, dict(second, op='create')]):
            self.refuse(dict(job, steps=steps), marks)

    def test_no_hidden_operation_or_stale_plan(self):
        for index, changes in ((0, dict(path='Other.md')), (0, dict(path=_NAME.lower())),
                               (0, dict(literal68=_BODY.strip())), (0, dict(workspace=True)),
                               (0, dict(purpose='other')), (1, dict(path=_NAME)), (1, dict(visual=True)),
                               (1, dict(purpose='other')), (1, dict(op=Text('answer')))):
            job, marks = _saved()
            job['steps'][index].update(changes)
            self.refuse(job, marks)
        job, marks = _saved()
        del job['steps'][0]['literal68']
        self.refuse(job, marks)

    def test_milestone_numbers_are_exact_and_complete(self):
        job, marks = _saved()
        for rows in ({}, {1: marks[1]}, {2: marks[2]}, {1: marks[1], 2: marks[2], 3: marks[1]},
                     {True: marks[1], 2: marks[2]}, {1: marks[1], 2.0: marks[2]},
                     {'1': marks[1], '2': marks[2]}, {1: marks[2], 2: marks[1]}):
            self.refuse(job, rows)

    def test_both_steps_must_be_done(self):
        for index in (1, 2):
            for state in ('intent', 'failed', None, True, 'done ', Text('done')):
                job, marks = _saved()
                marks[index]['state'] = state
                self.refuse(job, marks)

    def test_missing_and_extra_evidence_fields(self):
        for index in (1, 2):
            for key in ('hash', 'state', 'time', 'result'):
                job, marks = _saved()
                del marks[index][key]
                self.refuse(job, marks)
            job, marks = _saved()
            marks[index]['source'] = 'Note.md'
            self.refuse(job, marks)

    def test_exact_readback_required(self):
        for result in (None, {}, {'text': _BODY.replace('007', '008')}, {'text': _BODY.strip()},
                       {'text': Text(_BODY)}, {'text': _BODY, 'clipped': False}, {'body': _BODY}):
            job, marks = _saved()
            marks[1]['result'] = result
            self.refuse(job, marks)

    def test_matching_forged_readback_and_digest_still_disagree_with_goal(self):
        job, marks = _saved()
        changed = _BODY.replace('007', '008')
        marks[1].update(result={'text': changed}, hash=sha256(changed.encode()).hexdigest())
        self.refuse(job, marks)
        job['steps'][0]['literal68'] = changed
        self.refuse(job, marks)

    def test_only_archived_exact_utf8_digest(self):
        job, marks = _saved()
        digest = marks[1]['hash']
        for wrong in (None, '', '0'*64, digest[:-1], digest.upper(), Text(digest), digest.encode(),
                      sha256(_BODY.strip().encode()).hexdigest(), sha256(_BODY.encode('utf-16')).hexdigest()):
            marks[1]['hash'] = wrong
            self.refuse(job, marks)

    def test_answer_must_confirm_this_name_and_no_other_output(self):
        for result in (None, {}, {'answer': '已生成并回读核验 Another.md'},
                       {'answer': '已生成并回读核验 ' + _NAME + '、Extra.txt'},
                       {'answer': '已生成并回读核验 ' + _NAME, 'text': _BODY}):
            job, marks = _saved()
            marks[2]['result'] = result
            self.refuse(job, marks)
        job, marks = _saved()
        marks[2]['hash'] = marks[1]['hash']
        self.refuse(job, marks)

    def test_all_time_fields_have_journal_format(self):
        for stamp in (None, True, '', '2025-02-29T20:00:00', '2026-12-31 23:59:59', '2026-01-01T25:00:00',
                      '2026-01-01T12:00:00Z', Text(_STAMP)):
            for index in (0, 1, 2):
                job, marks = _saved()
                (marks[index] if index else job)['time'] = stamp
                self.refuse(job, marks)

    def test_plain_records_only(self):
        job, marks = _saved()
        for bad in (None, False, [], 'bad', Mapping(job)):
            self.refuse(bad, marks)
        for bad in (None, False, [], 'bad', Mapping(marks)):
            self.refuse(job, bad)
        self.refuse(job, {1: Mapping(marks[1]), 2: marks[2]})
