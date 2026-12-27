"""In-memory public comparison receipts, including selection vs read order."""
from copy import deepcopy
from hashlib import sha256
import json
from unittest import TestCase

import attachments57
import intent55
import loop55
import project56
from report_receipt73 import report


_TIME = '2026-03-10T07:08:09'


def _sum(value):
    return sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def _row(result, digest=None):
    return dict(state='done', result=result, hash=digest, time=_TIME)


def _bind(job, marks):
    marks[3]['result']['plan'] = _sum([job['goal'], job['sources'], job['steps']])


def _fixture(*, follow=False, chinese=False, confirm=False, choose=False):
    docs = {'West.md': 'Order ID: 007\nBatch: X\n', 'East.txt': 'Order ID: 007\nBatch: Y\n'}
    query = ('Is the Batch the same in both files? Save the result as “Check.md”.' if follow else
             'Compare Order ID and Batch field by field in both files. Save as "Comparison.txt".')
    if chinese:
        query = '请逐项核对两份附件的订单号和批次是否一致，将结果保存为“核对结果.txt”。'
        docs = {n: v.replace('Order ID:', '订单号：').replace('Batch:', '批次：') for n, v in docs.items()}
    base, output = attachments57.bind(query, list(docs))
    goal = base
    if confirm:
        docs['West.md'] += 'Team: Z\nTeam: Y\n'
        goal += '\n【用户补充】File 1 confirm one record'
    if choose:
        docs['West.md'] += 'Batch: Y\n'
        goal += '\n【用户补充】File 1 column 2 line 3.'
    names = sorted(docs)
    spec = project56.compile_request(base, names, output)
    intent = intent55.analyze(base, names, output)
    steps, marks, sources, evidence = [], {}, {}, []
    for i, n in enumerate(names, 1):
        steps.append(dict(op='read', path=n, purpose='核验工作区材料'))
        raw = docs[n].replace('\n', '\r\n').encode('utf-8-sig')
        sources[n] = sha256(raw).hexdigest()
        marks[i] = _row(dict(text=docs[n]), sources[n])
        evidence.append(dict(path=n, op='read', data=dict(text=docs[n])))
    stage = dict(op='reason', path='', purpose='梳理要求、计算和复核结果',
                 workspace=True, sources=names[:], output=output, visual=False)
    if follow:
        stage.update(fromJob67=11, receipt67='ab'*32)
    stage.update(intent55=intent, project56=spec)
    scope = dict(sources=names[:], source_mode='named', target=output, approval='create_only',
                 prohibited=[], field_rules=[])
    steps.extend([stage, dict(op='create', path=output, purpose='创建并回读已授权的结果',
                              workspace=True, visual=False, verified41=True),
                  dict(op='answer', path='', purpose='按原始材料核对结论', workspace=True,
                       scope53=scope, verified41=True)])
    job = dict(id=12, goal=goal, sources=sources, steps=steps, status='done', time=_TIME, error=None, pause=False)
    body, trace = project56.render(spec, docs, lambda line: False, choices={(1, 2): 3} if choose else None,
                                   confirmed=1 if confirm else None)
    digest = sha256(body.encode()).hexdigest()
    receipt = loop55.proof(intent55.analyze(goal, names, output), goal, docs, body, 'project56', [])
    marks[3] = _row(dict(content=body, kind='project56', refs=[], output=output, ledger52=False,
                         proof55=receipt, proof56=trace, evidence44=_sum(evidence), calculated44=True,
                         digest=digest))
    _bind(job, marks)
    marks[4] = _row(dict(text=body), digest)
    marks[5] = _row(dict(answer='已生成并回读核验 ' + output + '。已核对写入内容，请复核业务结论。'))
    return job, marks


class ReportReceipt(TestCase):
    def invalid(self, job, marks):
        with self.assertRaises(ValueError) as error:
            report(job, marks)
        self.assertNotIn('West.md', str(error.exception))
        self.assertNotIn('007', str(error.exception))

    def test_direct_report_and_repeated_read_are_pure(self):
        job, marks = _fixture()
        old = deepcopy((job, marks))
        body = 'Order ID: Match｜Batch: Mismatch\nWest.md｜007｜X\nEast.txt｜007｜Y'
        self.assertEqual(marks[4]['result']['text'], body)
        expected = ('Comparison.txt', sha256(body.encode()).hexdigest(), len(body.encode()))
        self.assertEqual(report(job, marks), expected)
        self.assertEqual(report(job, marks), expected)
        self.assertEqual((job, marks), old)

    def test_chinese_report_returns_byte_count_only(self):
        job, marks = _fixture(chinese=True)
        self.assertEqual(report(job, marks), ('核对结果.txt', marks[4]['hash'], 76))

    def test_prior_comparison_link(self):
        job, marks = _fixture(follow=True)
        self.assertEqual(report(job, marks), ('Check.md', marks[4]['hash'], 33))

    def test_selected_line_or_confirmation(self):
        for mode in ('confirm', 'choose'):
            job, marks = _fixture(**{mode: True})
            self.assertEqual(report(job, marks)[1], marks[4]['hash'])

    def test_raw_bom_crlf_digest_is_distinct_from_cached_text(self):
        job, marks = _fixture()
        self.assertNotEqual(marks[1]['hash'], sha256(marks[1]['result']['text'].encode()).hexdigest())
        self.assertEqual(report(job, dict(reversed(list(marks.items()))))[1], marks[4]['hash'])

    def test_no_open_jobs_or_foreign_envelopes(self):
        job, marks = _fixture()
        for extra in ({'status': 'paused'}, {'status': 'running'}, {'status': 'cancelled'}, {'pause': True},
                      {'error': 'failed'}, {'id': True}, {'id': 2**53}, {'time': ''}, {'output': 'fake.txt'}):
            self.invalid(dict(job, **extra), marks)
        for bad in (None, {}, [], True, 'text'):
            self.invalid(bad, marks)
            self.invalid(job, bad)

    def test_all_steps_and_exact_integer_milestones_required(self):
        job, marks = _fixture()
        for index in marks:
            shorter = dict(marks)
            del shorter[index]
            self.invalid(job, shorter)
            self.invalid(job, {**shorter, float(index): marks[index]})
            self.invalid(job, {**shorter, index: dict(marks[index], state='intent')})
            self.invalid(job, {**shorter, index: dict(marks[index], time='yesterday')})
        self.invalid(job, {**marks, 6: marks[5]})
        self.invalid(dict(job, steps=job['steps'][:-1]), marks)

    def test_exact_operation_order_even_when_plan_rebound(self):
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
            job, marks = _fixture()
            plan = job['steps']
            plan[a], plan[b] = plan[b], plan[a]
            _bind(job, marks)
            self.invalid(job, marks)

    def test_no_extra_operation_or_authority(self):
        for i, changes in ((0, {'op': 'web'}), (1, {'path': 'East.txt'}), (2, {'visual': True}),
                           (2, {'sources': ['West.md', 'East.txt']}), (2, {'reuse59': 1}),
                           (3, {'verified41': 1}), (3, {'literal68': 'Body'}),
                           (4, {'workspace': False}), (4, {'op': 'read'})):
            job, marks = _fixture()
            job['steps'][i].update(changes)
            _bind(job, marks)
            self.invalid(job, marks)

    def test_exactly_one_bounded_report_target(self):
        for target in ('../outside.txt', 'NUL.txt', 'Report.pdf', 'East.txt', 'other.md', 'X'*80 + '.md', ''):
            job, marks = _fixture()
            job['steps'][2]['output'] = job['steps'][3]['path'] = target
            job['steps'][4]['scope53']['target'] = target
            marks[3]['result']['output'] = target
            _bind(job, marks)
            self.invalid(job, marks)

    def test_read_hash_is_bound_to_its_own_source(self):
        job, marks = _fixture()
        marks[1]['hash'], marks[2]['hash'] = marks[2]['hash'], marks[1]['hash']
        self.invalid(job, marks)

    def test_bad_source_map_or_link(self):
        for changed in ({}, {'East.txt': '0'*64}, {'East.txt': 'a'*64, '../West.md': 'b'*64},
                        {'West.md': None, 'East.txt': 'c'*64}):
            job, marks = _fixture()
            job['sources'] = changed
            self.invalid(job, marks)

    def test_changed_cached_evidence_including_same_length_text(self):
        for text in ('Order ID: 007\nBatch: Q\n', '', 'x'*16385, 'x'*14500, 4):
            job, marks = _fixture()
            marks[1]['result']['text'] = text
            self.invalid(job, marks)

    def test_goal_must_bind_an_actual_comparison_report(self):
        for goal in ('', 'Read “West.md”, “East.txt”.\nCreate “Comparison.txt”.',
                     '请把上文保存为核对结果.txt。', 'New document', 'x'*1601):
            job, marks = _fixture()
            job['goal'] = goal
            _bind(job, marks)
            self.invalid(job, marks)

    def test_report_markers_and_field_order_are_bound(self):
        for change in ({'report66': False}, {'report66': 1}, {'lookup58': 1}, {'compare64': 'zh'},
                       {'fields': ['Batch', 'Order ID']}, {'sources': ['East.txt', 'West.md']}):
            job, marks = _fixture()
            job['steps'][2]['project56'].update(change)
            _bind(job, marks)
            self.invalid(job, marks)

    def test_scope_cannot_swallow_a_different_source_or_destination(self):
        for change in ({'source_mode': 'workspace'}, {'approval': 'read_only'}, {'target': 'Other.md'},
                       {'sources': ['East.txt']}, {'hidden': True}):
            job, marks = _fixture()
            job['steps'][4]['scope53'].update(change)
            _bind(job, marks)
            self.invalid(job, marks)

    def test_prior_link_must_be_a_complete_earlier_reference(self):
        for key, bad in (('fromJob67', 0), ('fromJob67', True), ('fromJob67', 12), ('fromJob67', 13),
                         ('receipt67', 'a'*63), ('receipt67', 'A'*64), ('receipt67', None)):
            job, marks = _fixture(follow=True)
            job['steps'][2][key] = bad
            _bind(job, marks)
            self.invalid(job, marks)
        for key in ('fromJob67', 'receipt67'):
            job, marks = _fixture(follow=True)
            del job['steps'][2][key]
            _bind(job, marks)
            self.invalid(job, marks)

    def test_reason_result_must_be_complete(self):
        job, marks = _fixture()
        for key in marks[3]['result']:
            damaged = deepcopy(marks)
            del damaged[3]['result'][key]
            self.invalid(job, damaged)

    def test_reason_result_cannot_switch_methods_or_hashes(self):
        for changes in ({'kind': 'reviewed'}, {'calculated44': 1}, {'ledger52': 0}, {'refs': ['extra']},
                        {'plan': '0'*64}, {'evidence44': '0'*64}, {'digest': 'f'*64}, {'output': 'output.md'}):
            job, marks = _fixture()
            marks[3]['result'].update(changes)
            self.invalid(job, marks)

    def test_field_evidence_is_bounded_and_ordered_by_selection(self):
        for change in ({'source': 'East.txt'}, {'lines': []}, {'lines': [2, 2]}, {'lines': [0, 2]},
                       {'lines': [1, 99]}, {'lines': [True, 2]}, {'extra': 'text'}):
            job, marks = _fixture()
            marks[3]['result']['proof56'][0].update(change)
            self.invalid(job, marks)

    def test_malformed_record_confirmation(self):
        job, marks = _fixture(confirm=True)
        marks[3]['result']['proof56'][0]['record60']['lines'] = [2, 4]
        self.invalid(job, marks)

    def test_wrong_quality_receipt(self):
        for key, value in (('accepted', '0'*64), ('contract', 'd'*64), ('rules', False), ('route', 'other')):
            job, marks = _fixture()
            marks[3]['result']['proof55'][key] = value
            self.invalid(job, marks)

    def test_readback_must_equal_review_even_when_rehashed(self):
        job, marks = _fixture()
        altered = marks[4]['result']['text'].replace('007', '008')
        marks[4] = _row({'text': altered}, sha256(altered.encode()).hexdigest())
        self.invalid(job, marks)
        marks[3]['result'].update(content=altered, digest=marks[4]['hash'])
        self.invalid(job, marks)

    def test_only_output_row_has_output_hash(self):
        for index in (3, 4, 5):
            job, marks = _fixture()
            marks[index]['hash'] = 'c'*64
            self.invalid(job, marks)

    def test_no_empty_controls_or_oversized_body(self):
        for text in (None, '', 'A\x00B', 'X'*5501, '🌱'*4500):
            job, marks = _fixture()
            marks[3]['result']['content'] = text
            self.invalid(job, marks)

    def test_final_answer_names_only_this_delivered_report(self):
        job, marks = _fixture()
        for answer in ('', '任务完成', marks[5]['result']['answer'].replace('Comparison.txt', 'Other.txt')):
            marks[5]['result']['answer'] = answer
            self.invalid(job, marks)
