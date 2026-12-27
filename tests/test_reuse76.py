"""Public synthetic examples for one explicitly reused comparison."""
import json
import unittest
from hashlib import sha256

from attachments57 import bind
from reuse76 import link


class ReuseHistory(unittest.TestCase):
    names = ['Zulu.md', 'Oak.txt', 'Brook.txt']

    def row(self, job, names, question, **extra):
        spec = dict(sources=names, lookup58=True)
        if job != 7:
            spec['compare64'] = 'en'
        stage = dict(op='reason', output='', project56=spec, **extra)
        steps = [dict(op='read', path=n) for n in sorted(names)] + [stage, dict(op='answer')]
        data = dict(id=job, steps=steps, sources={n: sha256(n.encode()).hexdigest() for n in names},
                    goal=bind(question, names)[0], status='done', pause=False, error='')
        return data, dict(chat='work', job=job, seq=job+3, ask=question, reply='', files=json.dumps(names))

    def setUp(self):
        self.a, self.t = self.row(7, self.names, 'What is the reference in each file?')
        self.select(self.names[::2])

    def select(self, kept):
        self.b, self.u = self.row(10, kept, 'Does Badge match across the files?', reuse59=7)

    def check(self):
        return link(self.a, self.t, self.b, self.u)

    def refuse(self):
        self.assertRaises(ValueError, self.check)

    def test_remove_middle(self):
        self.assertEqual(self.check(), dict(job=7, original=3, retained=2))

    def test_keep_order(self):
        self.select(self.names)
        self.assertEqual(self.check(), dict(job=7, original=3, retained=3))

    def test_original_comparison(self):
        self.a['steps'][-2]['project56']['compare64'] = 'en'
        self.assertEqual(self.check()['retained'], 2)

    def test_multi_field_read(self):
        stage = self.b['steps'][-2]['project56']
        del stage['compare64']
        stage['compare65'] = 'zh'
        self.assertEqual(self.check()['retained'], 2)

    def test_reorder(self):
        self.select(self.names[::-1])
        self.refuse()

    def test_inject_source(self):
        self.select(['Zulu.md', 'Park.txt'])
        self.refuse()

    def test_too_few(self):
        self.select(self.names[:1])
        self.refuse()

    def test_modified_history(self):
        self.t['files'] = json.dumps(self.names[::-1])
        self.refuse()

    def test_replaced_question(self):
        self.u['ask'] = self.t['ask']
        self.refuse()

    def test_no_reply_permitted(self):
        self.t['reply'] = 'Quoted'
        self.refuse()

    def test_other_chat(self):
        self.u['chat'] = 'another'
        self.refuse()

    def test_clock_reversal(self):
        self.u['seq'] = self.t['seq'] - 1
        self.refuse()

    def test_implicit_reuse(self):
        del self.b['steps'][-2]['reuse59']
        self.refuse()

    def test_link_forgery(self):
        self.b['steps'][-2]['reuse59'] = 7.0
        self.refuse()

    def test_recursive_reuse(self):
        self.a['steps'][-2]['reuse59'] = 1
        self.refuse()

    def test_injected_stage(self):
        self.b['steps'][0]['fromJob67'] = 1
        self.refuse()

    def test_previous_write(self):
        self.a['steps'][-2]['output'] = 'Summary.md'
        self.refuse()

    def test_missing_verdict(self):
        del self.b['steps'][-2]['project56']['compare64']
        self.refuse()

    def test_changed_source(self):
        self.b['sources']['Zulu.md'] = '2' * 64
        self.refuse()

    def test_digest_of_omitted_source(self):
        self.a['sources']['Oak.txt'] = 'missing'
        self.refuse()

    def test_extra_source(self):
        self.a['sources']['Secret.txt'] = '3' * 64
        self.refuse()

    def test_job_mismatch(self):
        self.t['job'] = 8
        self.refuse()

    def test_paused(self):
        self.a['pause'] = True
        self.refuse()

    def test_unfinished(self):
        self.b['status'] = 'planned'
        self.refuse()
