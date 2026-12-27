"""Deterministic picker protocol and display cadence tests. No live clock or I/O."""
from unittest import TestCase

import listing83


def request(value=31):
    return dict(action='refreshFiles83', serial=value)


class PickerRequest(TestCase):
    def test_accepts_only_positive_signed_32_bit_serials(self):
        for n in (1, 83, 2147483647):
            with self.subTest(serial=n):
                value = listing83.serial(request(n))
                self.assertIs(type(value), int)
                self.assertEqual(value, n)

    def test_no_serial_coercion_or_wrapping(self):
        for value in (False, True, 1.0, '1', [1], {}, None, 0, -1, 2147483648, 2**53):
            with self.subTest(value=value):
                serial = listing83.serial(request(value))
                self.assertIs(type(serial), int)
                self.assertEqual(serial, 0)

    def test_rejects_nonmessages_missing_keys_and_wrong_actions(self):
        for m in (None, 'refreshFiles83', [request()], {}, dict(serial=31), dict(action='refreshFiles83'),
                  dict(request(), action='refresh'), dict(request(), action='RefreshFiles83'),
                  dict(request(), action=['refreshFiles83'])):
            with self.subTest(message=m):
                self.assertEqual(listing83.serial(m), 0)

    def test_cannot_smuggle_workspace_selector_file_list_or_authorization(self):
        for key, value in (('folder', 'Other'), ('thread47', ''), ('files', []), ('attachments', []),
                           ('ticket', 'none'), ('kind', 'sum'), ('type', 'files83'), ('force', True)):
            with self.subTest(key=key):
                self.assertEqual(listing83.serial(dict(request(), **{key: value})), 0)

    def test_read_only_worker_completions_do_not_force_scans(self):
        for m in (dict(action='reject'), dict(action='cancel'),
                  dict(action='ask', mode='smart', preview=True),
                  dict(action='ask', mode='chat', preview=False)):
            with self.subTest(message=m):
                self.assertIs(listing83.may_change(m), False)

    def test_preview_or_chat_flags_on_other_jobs_do_not_hide_possible_writes(self):
        for op in ('approve', 'resume', 'step', 'pipeline', 'tick', 'other'):
            with self.subTest(action=op):
                self.assertIs(listing83.may_change(dict(action=op, mode='chat', preview=True)), True)

    def test_unknown_messages_and_nonboolean_previews_default_to_refresh(self):
        for m in (None, {}, [], dict(action=[]), dict(action='ask'), dict(action='ask', preview=False),
                  dict(action='ask', preview=1), dict(action='ask', preview='true')):
            with self.subTest(message=m):
                self.assertIs(listing83.may_change(m), True)


class DisplayList(TestCase):
    def test_polling_never_consumes_or_delays_the_deadline(self):
        view = listing83.View(['Guide.md'], 10)
        for tick in range(200):
            now = 10 + tick / 100
            self.assertIs(view.due(now), False)
            self.assertEqual(view.read(now, self.fail), ['Guide.md'])
        self.assertIs(view.due(12), True)
        self.assertIs(view.due(12), True)
        self.assertIs(view.due(12.25), True)
        self.assertEqual(view.read(12.25, lambda: ['New.txt']), ['New.txt'])
        self.assertFalse(view.due(14.249))
        self.assertTrue(view.due(14.25))

    def test_periodic_refresh_continues_under_preview_traffic(self):
        view = listing83.View([], 0)
        requests = []
        for tick in range(1, 26):
            stamp = tick / 4

            def load():
                requests.append(stamp)
                return [f'{tick}.txt']

            preview = dict(action='ask', mode='smart', preview=True)
            view.read(stamp, load, force=listing83.may_change(preview))
        self.assertEqual(requests, [2, 4, 6])

    def test_force_reads_now_even_when_unchanged_and_returns_a_new_list(self):
        view = listing83.View(['Same.txt'], 0)
        calls = []

        def load():
            calls.append(1)
            return ['Same.txt']

        first = view.read(0.1, load, force=True)
        second = view.read(0.1, load, force=True)
        self.assertEqual(len(calls), 2)
        self.assertEqual(first, second)
        self.assertIsNot(first, second)
        self.assertEqual(view.read(2, self.fail), ['Same.txt'])
        self.assertTrue(view.due(2.1))

    def test_approval_after_preview_invalidates_stale_list_immediately(self):
        view = listing83.View(['Before.md'], 4)
        self.assertEqual(view.read(4.1, self.fail), ['Before.md'])
        files = ['Before.md', 'After.md']
        self.assertEqual(view.read(4.2, lambda: files, force=listing83.may_change({'action': 'approve'})), files)
        self.assertEqual(view.read(4.3, self.fail), files)

    def test_due_and_forced_at_same_time_load_once(self):
        calls = []
        view = listing83.View(['Old.txt'], 0)

        def empty():
            calls.append('call')
            return []

        self.assertEqual(view.read(270, empty, force=True), [])
        self.assertEqual(view.read(270, self.fail), [])
        self.assertEqual(calls, ['call'])
        self.assertFalse(view.due(271.5))

    def test_construction_and_return_values_are_defensive_copies(self):
        initial = ['资料/', '资料/Review 07.md', 'Book.xlsx']
        expected = initial.copy()
        view = listing83.View(initial, 0)
        initial.clear()
        received = view.read(1, self.fail)
        self.assertEqual(received, expected)
        received.reverse()
        received.append('Forged.txt')
        self.assertEqual(view.read(1.5, self.fail), expected)

    def test_reload_does_not_retain_the_producers_mutable_list(self):
        files = ['A.txt', 'B.pdf']
        view = listing83.View([], 0)
        first = view.read(2, lambda: files)
        self.assertIsNot(first, files)
        files[0] = 'Other.txt'
        first.clear()
        self.assertEqual(view.read(3, self.fail), ['A.txt', 'B.pdf'])

    def test_lists_are_private_to_one_monitor_instance(self):
        a = listing83.View(['A.txt'], 1)
        b = listing83.View(['B.txt'], 2)
        a.read(2.5, lambda: [], force=True)
        self.assertEqual(b.read(3, self.fail), ['B.txt'])
        self.assertTrue(b.due(4))
        self.assertFalse(a.due(4))

    def test_exact_list_capacity_and_empty_directory(self):
        names = [f'Item-{i}.txt' for i in range(100)]
        view = listing83.View(names, 1)
        self.assertEqual(view.read(1, self.fail), names)
        self.assertEqual(view.read(3, lambda: []), [])
        self.assertEqual(view.read(5, lambda: names), names)
        with self.assertRaises(ValueError):
            listing83.View(names + ['Extra.txt'], 0)

    def test_invalid_initial_shape_is_not_cached(self):
        for names in (None, (), ('A.md',), 'A.md', {'A.md': 1}, [None], [True], [3], [['A.md']]):
            with self.subTest(files=names), self.assertRaises(ValueError):
                listing83.View(names, 0)

    def test_unicode_spaces_joiners_and_decomposed_names_are_preserved(self):
        names = ['Notes\u00a0A.md', '👩\u200d💻.txt', 'Cafe\u0301/', 'Café/']
        view = listing83.View(names, 0)
        self.assertEqual(view.read(0.5, self.fail), names)
        self.assertEqual(view.read(2, lambda: names[::-1]), names[::-1])

    def test_failed_automatic_scan_propagates_and_retries_next_poll(self):
        view = listing83.View(['Before.txt'], 0)
        failure = OSError('synthetic listing error')

        def fail():
            raise failure

        with self.assertRaises(OSError) as caught:
            view.read(2.0, fail)
        self.assertIs(caught.exception, failure)
        self.assertTrue(view.due(2.0))
        self.assertEqual(view.read(2.1, lambda: ['After.txt']), ['After.txt'])
        self.assertFalse(view.due(2.2))

    def test_failed_early_manual_scan_is_not_hidden_by_the_old_deadline(self):
        view = listing83.View(['Old.txt'], 10)

        def fail():
            raise RuntimeError('synthetic refresh error')

        with self.assertRaises(RuntimeError):
            view.read(10.1, fail, force=True)
        self.assertTrue(view.due(10.2))
        self.assertEqual(view.read(10.2, lambda: []), [])
        self.assertFalse(view.due(10.3))

    def test_repeated_malformed_responses_leave_refresh_due_until_recovery(self):
        view = listing83.View(['Before.md'], 0)
        for invalid in (['First.txt', None], 'not a list', ['A.md', b'A.md'],
                        [f'{i}.txt' for i in range(101)]):
            with self.subTest(kind=type(invalid).__name__):
                with self.assertRaises(ValueError):
                    view.read(2, lambda: invalid)
                self.assertTrue(view.due(2))
        self.assertEqual(view.read(2, lambda: ['Valid.md']), ['Valid.md'])
        self.assertFalse(view.due(2))

    def test_invalid_clock_or_refresh_flag_cannot_poison_schedule(self):
        view = listing83.View([], 1)
        for now in (None, False, float('inf'), float('nan')):
            with self.subTest(now=now), self.assertRaises(ValueError):
                view.read(now, self.fail)
        with self.assertRaises(ValueError):
            view.read(1.5, self.fail, force=1)
        self.assertTrue(view.due(3))
