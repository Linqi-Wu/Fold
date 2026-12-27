"""Stored pre-write scope only. Matching the actual conflict is a second gate."""
from copy import deepcopy
from unittest import TestCase

from report74 import waiting
from report_receipt73 import report
from test_report_receipt73 import _fixture


def snapshot(**options):
    job, marks = _fixture(**options)
    job.update(status='paused',error='待澄清。问题',goal=job['goal'].split('\n【用户补充】')[0])
    return job, {i:marks[i] for i in (1,2)}


class PreWrite(TestCase):
    def setUp(self):
        self.job, self.reads = snapshot(confirm=True)

    def test_read_only_inputs_remain_unchanged(self):
        original = deepcopy((self.job,self.reads))
        self.assertTrue(waiting(self.job,self.reads))
        self.assertEqual((self.job,self.reads),original)

    def test_chinese_scope(self):
        self.assertTrue(waiting(*snapshot(chinese=True,confirm=True)))

    def test_pending_is_not_a_receipt(self):
        with self.assertRaises(ValueError):
            report(self.job,self.reads)

    def test_completed_is_not_pending(self):
        self.assertFalse(waiting(*_fixture(confirm=True)))

    def test_cannot_amend_save_followup(self):
        self.assertFalse(waiting(*snapshot(follow=True)))

    def test_other_pause(self):
        for error in (None,'Manual pause','Stopped','未交付。'):
            self.assertFalse(waiting(dict(self.job,error=error),self.reads))

    def test_running_or_cancelled(self):
        for value in ('planned','running','cancelled','failed','done'):
            self.assertFalse(waiting(dict(self.job,status=value),self.reads))

    def test_cannot_add_second_answer(self):
        self.job['goal'] += '\n【用户补充】File 1 confirm one record'
        self.assertFalse(waiting(self.job,self.reads))

    def test_missing_input(self):
        self.assertFalse(waiting(self.job,{1:self.reads[1]}))

    def test_no_additional_milestones(self):
        _, all_steps = _fixture(confirm=True)
        for seq in (3,4,5):
            self.assertFalse(waiting(self.job,{**self.reads,seq:all_steps[seq]}))

    def test_marker_must_be_done(self):
        self.reads[1]['state']='intent'
        self.assertFalse(waiting(self.job,self.reads))

    def test_marker_hash_must_be_bound(self):
        self.reads[2]['hash']='0'*64
        self.assertFalse(waiting(self.job,self.reads))

    def test_output_not_exchangeable(self):
        self.job['steps'][-2]['path']='Other.txt'
        self.assertFalse(waiting(self.job,self.reads))

    def test_changed_source_order(self):
        self.job['steps'][-3]['project56']['sources'].reverse()
        self.assertFalse(waiting(self.job,self.reads))

    def test_other_operation(self):
        self.job['steps'][0]['op']='web'
        self.assertFalse(waiting(self.job,self.reads))

    def test_no_extra_action(self):
        self.job['steps'][-3]['run']=True
        self.assertFalse(waiting(self.job,self.reads))

    def test_no_extra_approval(self):
        self.job['steps'][-1]['scope53']['approval']='overwrite'
        self.assertFalse(waiting(self.job,self.reads))

    def test_oversize_or_incomplete_read(self):
        for value in ('x'*16385,'',None,'\n'):
            self.reads[1]['result']['text']=value
            self.assertFalse(waiting(self.job,self.reads))
