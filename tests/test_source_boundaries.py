"""Synthetic Smart requests with two different files at a connector boundary."""
from hashlib import sha256
from unittest import TestCase

import permissions32
import test_language33 as fixtures
import test_permissions32 as gates
import test_understand31 as planner
from center_core import row_state


SOURCES = ['入库.txt', '拣货.md']
OTHER = ['入库.txt', '及拣货.md']
READ = dict(sources=SOURCES, field='货号', target='', rule='compare')
WRITE = dict(READ, target='复核.txt', rule='equal_raw_once')
QUESTION = '核对入库.txt以及拣货.md的「货号」是否一致？'
COPY = '两份原值完全一致才新建“复核.txt”，正文只写一次原值。'
REQUEST = '请用入库.txt以及拣货.md核对「货号」。' + COPY
JOINERS = ('以及', ' 以及', '以及 ', ' 以及 ', '，以及', '、以及', ',以及',
           '\n以及', '\r\n以及', '　以及', '， 以及 ')


class SourceBoundaries(TestCase):
    # Use the real Controller and Archive with an intentionally permissive review.
    send = gates.Permissions.send
    no_task = gates.Permissions.no_task
    forbid_open = gates.Permissions.forbid_open
    refuse = gates.Permissions.refuse

    def setUp(self):
        fixtures.NaturalLanguage.setUp(self)
        self.target = self.root / WRITE['target']
        for name, code in [('入库.txt','Q-190'), ('拣货.md','Q-190'), ('及拣货.md','Q-191')]:
            (self.root / name).write_bytes(('货号：' + code).encode())

    def check_sources(self, question, names=SOURCES, *, consistent=True):
        self.api.return_value = planner.response(dict(READ, sources=names))
        excluded = set(SOURCES + OTHER).difference(names)
        with self.forbid_open(*excluded):
            view = self.send(question)
        self.no_task()
        self.review.assert_not_called()
        self.assertEqual([item['path'] for item in view['files']], names)
        receipt = self.c.last_read32
        self.assertEqual(receipt['field'], '货号')
        self.assertIs(receipt['consistent'], consistent)
        self.assertEqual(receipt['proof56'], [dict(source=n, lines=[1]) for n in names])
        self.assertEqual(receipt['sources'], {n:sha256((self.root/n).read_bytes()).hexdigest() for n in names})

    def test_connector_is_consumed_whole_in_decode_and_binding(self):
        for joiner in JOINERS:
            question = QUESTION.replace('以及', joiner)
            with self.subTest(joiner=joiner), self.forbid_open():
                props = permissions32._extraction_schema(question)['schema']['properties']
                self.assertEqual(props['sources']['items'].get('enum'), SOURCES + [''])
                self.assertEqual(props['target'].get('enum'), SOURCES + [''])
                self.assertNotIn('enum', props['field'])
                self.assertIsNotNone(permissions32._bind(question, READ))
                # Preserve any intervening spaces when attempting the wrong split.
                for prefix in (joiner.lstrip(), joiner[joiner.index('及'):]):
                    wrong = dict(READ, sources=['入库.txt', prefix + '拣货.md'])
                    self.assertIsNone(permissions32._bind(question, wrong), wrong)
        self.api.assert_not_called()

    def test_comparison_reads_only_the_two_named_records(self):
        for joiner in JOINERS:
            with self.subTest(joiner=joiner):
                self.check_sources(QUESTION.replace('以及', joiner))

    def test_wrong_but_existing_file_cannot_supply_a_conflict(self):
        self.api.return_value = planner.response(dict(READ, sources=OTHER))
        with self.forbid_open('及拣货.md'):
            try:
                self.send(QUESTION)
            except ValueError:
                pass
        self.assertIsNone(self.c.last_read32)
        self.no_task()
        self.api.assert_called_once()
        self.review.assert_not_called()

    def test_wrong_input_stops_before_reads_or_review(self):
        self.api.return_value = planner.response(dict(WRITE, sources=OTHER))
        self.refuse(REQUEST)
        self.api.assert_called_once()
        self.review.assert_not_called()

    def test_wrong_matching_file_cannot_create_a_pending_plan(self):
        # The named pair disagrees. The other pair would yield an erroneous plan.
        # Allow the real read path to run here so the workflow check is independent
        # of the file-open guard in the preceding test.
        (self.root/'拣货.md').write_bytes('货号：Q-191'.encode())
        (self.root/'及拣货.md').write_bytes('货号：Q-190'.encode())
        self.api.return_value = planner.response(dict(WRITE, sources=OTHER))
        try:
            self.send(REQUEST)
        except ValueError:
            pass
        self.no_task()
        self.assertIsNone(self.c.last_read32)
        self.review.assert_not_called()

    def test_correct_pending_plan_excludes_the_other_existing_file(self):
        self.api.return_value = planner.response(WRITE)
        with self.forbid_open('及拣货.md'):
            self.send(REQUEST)
        job, = self.jobs
        self.assertEqual(row_state(self.c.w,job)['review'], 'pending')
        entry = self.c.w.job(job)
        self.assertEqual(entry['sources'], {n:sha256((self.root/n).read_bytes()).hexdigest() for n in SOURCES})
        self.assertEqual([s['path'] for s in entry['steps'] if s['op']=='create'], [self.target.name])
        self.assertFalse(self.target.exists())

    def test_explicitly_quoted_name_keeps_its_initial_character(self):
        question = QUESTION.replace('以及拣货.md', '和《及拣货.md》')
        self.assertEqual(permissions32._names_in_message(question), tuple(OTHER))
        self.check_sources(question, OTHER, consistent=False)
        self.api.return_value = planner.response(READ)
        self.refuse(question)

    def test_source_naming_is_not_an_output_request(self):
        for intro in ('两份原件的文件名是', '原件名为'):
            with self.subTest(intro=intro):
                self.check_sources(intro + '《入库.txt》和「拣货.md」，请核对「货号」是否一致？')

    def test_explicit_target_must_never_be_read_as_an_original(self):
        question = ('两份原件的文件名是《入库.txt》和「拣货.md」，请核对「货号」。'
                    '两份原值完全一致才新建文件名为《及拣货.md》的文件，正文只写一次原值。')
        self.api.return_value = planner.response(dict(WRITE, sources=OTHER, target='拣货.md'))
        self.refuse(question)
        self.api.assert_called_once()
        self.review.assert_not_called()

    def test_metadata_only_still_blocks_planning_and_reads(self):
        self.refuse(QUESTION + '只允许查看文件名。')
        self.api.assert_not_called()
        self.review.assert_not_called()

    def test_names_with_leading_verbs_in_a_list(self):
        for full,short in (('跟单.md','单.md'),('以往.md','往.md'),('对照.md','照.md')):
            for sep in ('、','，','\n','\n2）'):
                question = '核对入库.txt' + sep + full + '的「货号」是否一致？'
                with self.subTest(question=question):
                    names = permissions32._names_in_message(question)
                    self.assertIn(names, ((), ('入库.txt', full)))
                    proposal = dict(READ, sources=['入库.txt', short])
                    self.assertIsNone(permissions32._bind(question, proposal))

    def test_first_name_after_an_explicit_heading_is_not_a_verb(self):
        for heading in ('原件：','原件如下：\n','这两份原件：\n','来源文件：'):
            for full,short in (('跟单.txt','单.txt'),('以往.txt','往.txt'),('对照表.txt','表.txt')):
                question = heading + full + '和拣货.md，核对「货号」是否一致？'
                with self.subTest(question=question):
                    self.assertEqual(permissions32._names_in_message(question), (full, '拣货.md'))
                    self.assertIsNone(permissions32._bind(question, dict(READ, sources=[short, '拣货.md'])))

    def test_condition_is_a_whole_word_only_at_a_clause_boundary(self):
        from agreement_parts import delayed_access
        for word in ('如果','假如','倘若','只有','仅当','若是','要是','前提是','只要'):
            question = word+'入库.txt和拣货.md的货号完全一致才新建「复核.txt」，只写一次原值。'
            with self.subTest(word=word):
                self.assertEqual(permissions32._names_in_message(question), (*SOURCES, WRITE['target']))
                self.assertIsNotNone(permissions32._bind(question, WRITE))
                self.assertEqual(permissions32._agreement(question)['sources'],SOURCES)
                for prefix in (word,word[-1]):
                    wrong = dict(WRITE,sources=[prefix+'入库.txt','拣货.md'])
                    self.assertIsNone(permissions32._bind(question,wrong))
                explicit = question.replace(word+'入库.txt','原件：'+word+'入库.txt')
                self.assertIsNone(permissions32._bind(explicit,WRITE))
                rule = word+'两份原值完全相同。读取「入库.txt」和「拣货.md」。'
                if word=='前提是':
                    self.assertFalse(delayed_access('新建「复核.txt」。'+rule))
                else:
                    self.assertTrue(delayed_access(rule+'就新建「复核.txt」。'))

    def test_initial_connector_in_a_field_is_part_of_the_field(self):
        for label in ('跟踪号','及时率','与会人','跟单员'):
            question = f'核对入库.txt中的{label}和拣货.md中的{label}是否一致？'
            with self.subTest(question=question):
                self.assertEqual(permissions32._names_in_message(question), tuple(SOURCES))
                self.assertIsNotNone(permissions32._bind(question, dict(READ, field=label)))
                wrong = dict(READ, field=label, sources=['入库.txt', label[1:]+'和拣货.md'])
                self.assertIsNone(permissions32._bind(question, wrong))

    def test_wrong_overlapping_span_is_rejected_before_open(self):
        for question,names,field in (
                ('原件：跟单.txt和拣货.md，核对「货号」是否一致？',['单.txt','拣货.md'],'货号'),
                ('核对入库.txt中的跟踪号和拣货.md中的跟踪号是否一致？',['入库.txt','踪号和拣货.md'],'跟踪号')):
            for name in names:
                if not (self.root/name).exists():
                    (self.root/name).write_text(field+'：Q-190',encoding='utf8')
            self.api.return_value = planner.response(dict(READ, field=field, sources=names))
            with self.subTest(question=question), self.forbid_open(*names):
                self.refuse(question)
        self.review.assert_not_called()
