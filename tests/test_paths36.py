"""Windows path checks with temporary synthetic files and no client processes."""
from contextlib import chdir, closing
from pathlib import Path
import _winapi
import json
import tempfile
import unittest
from unittest.mock import patch

import agent
import collab95
from center_core import Controller
from conversations47 import Archive
from desktop import Desktop
from journal import Journal
from workflow import Workflows


class WorkspacePaths(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='Fold long temporary directory ')
        self.addCleanup(folder.cleanup)
        self.long = Path(folder.name).resolve(strict=True)
        # Volumes with 8.3 generation disabled can return the long path unchanged.
        self.short = Path(_winapi.GetShortPathName(str(self.long)))
        self.assertTrue(self.short.samefile(self.long))
        self.assertEqual(self.short.resolve(strict=True), self.long)

    def junction(self, path, target):
        _winapi.CreateJunction(str(target), str(path))
        self.addCleanup(path.rmdir)
        self.assertTrue(path.is_junction())

    def scratch(self, parent):
        root = parent/'fold-review-example'
        settings = root/'.cursor'
        settings.mkdir(parents=True)
        (settings/'cli.json').write_bytes(json.dumps(collab95.CURSOR_POLICY).encode('ascii'))
        return root

    def test_existing_and_new_paths_keep_workspace_spelling(self):
        (self.long/'资料').mkdir()
        (self.long/'资料/来源.txt').write_text('example', encoding='utf8')
        for root in (self.short, self.long):
            with self.subTest(short=root != self.long):
                self.assertEqual(agent.safe(root, '.', True), root)
                path = agent.safe(root, '资料/来源.txt')
                self.assertEqual(path.relative_to(root).as_posix(), '资料/来源.txt')
                self.assertEqual(agent.read(path), 'example')
                dest = agent.safe(root, '资料/新建.md')
                self.assertEqual(dest, root/'资料/新建.md')
                self.assertFalse(dest.exists())
                self.assertEqual(agent.listing(root), ['资料/', '资料/来源.txt'])

    def test_short_root_still_rejects_links_and_invalid_names(self):
        root = self.short/'workspace'
        root.mkdir()
        source = self.long/'outside.txt'
        source.write_bytes(b'keep')
        (root/'hard.txt').hardlink_to(source)
        self.junction(root/'other', self.long)
        (root/'missing').mkdir()
        self.junction(root/'broken', root/'missing')
        (root/'missing').rmdir()
        for name in ('hard.txt', 'other/outside.txt', 'other/new.txt', '../outside.txt',
                     'missing/new.txt', 'NEW~1.TXT', 'bad.txt:stream', 'NUL.txt'):
            with self.subTest(name=name):
                self.assertRaises(ValueError, agent.safe, root, name)
        self.assertRaises(ValueError, agent.safe, root, 'broken', True)
        self.assertEqual(agent.listing(root), [])
        self.assertEqual(source.read_bytes(), b'keep')

    def test_dangling_junction_checked_before_target_resolution(self):
        # Resolving a dangling short-name target can spuriously look like a
        # containment failure. Use both target spellings and check the entry
        # directly so rejecting it never depends on the path comparison.
        long_root = self.long/'storage'
        short_root = self.short/'storage'
        long_root.mkdir()
        for i, root in enumerate((long_root, short_root)):
            target = root/'temporary'
            target.mkdir()
            leaf = f'junction-{i}.txt'
            self.junction(long_root/leaf, target)
            target.rmdir()
            for parent in (short_root, long_root):
                with self.subTest(target=i, short=parent!=long_root):
                    self.assertTrue((parent/leaf).is_junction())
                    self.assertRaises(ValueError, agent.validate, parent/leaf)
                    self.assertRaises(ValueError, agent.safe, parent, leaf)
                    self.assertRaises(ValueError, agent.safe, parent, leaf, True)
                    self.assertRaises(ValueError, agent.safe, parent, leaf+'/nested.md')
                    self.assertEqual(agent.listing(parent), [])
                    self.assertFalse(target.exists())
                    self.assertEqual(agent.safe(parent,'ordinary.txt'),parent/'ordinary.txt')

    def test_linked_workspace_or_ancestor_cannot_be_resolved_away(self):
        linked = self.short/'linked'
        target = self.long/'target'
        (target/'workspace').mkdir(parents=True)
        self.junction(linked, target)
        with closing(Journal(self.short/'state')) as db:
            for root in (linked, linked/'workspace'):
                self.assertRaises(ValueError, agent.safe, root, 'new.txt')
                self.assertRaises(ValueError, agent.safe, root, '.', True)
                self.assertRaises(ValueError, Desktop, root)
                self.assertRaises(ValueError, Workflows, root, db)
            self.assertRaises(ValueError, Workflows, linked/'new', db)
        self.assertRaises(ValueError, agent.Agent, linked/'new')
        self.assertFalse((target/'new').exists())

    def test_relative_workspace_and_separate_state(self):
        state = Path('other')/'state'
        with chdir(self.short), closing(Controller(Path('workspace'), state, test=True)) as app:
            self.assertEqual(app.w.root, self.long/'workspace')
            self.assertEqual(Desktop(Path('workspace')).root, app.w.root)
            self.assertTrue(app.db.directory.samefile(self.long/state))
            with closing(Archive(self.short/'workspace', state)) as archive:
                self.assertEqual(archive.root, str(app.w.root))
                archive.append('', 'question', 'answer')
            with closing(Archive(Path('uncreated')/'other', state)) as archive:
                self.assertEqual(archive.index()['items'], [])
                self.assertFalse(Path('uncreated').exists())
            self.assertEqual(list(app.w.root.iterdir()), [])

    def test_reject_linked_workspace_before_initializing_storage(self):
        target = self.long/'actual'
        target.mkdir()
        link = self.short/'link'
        self.junction(link, target)
        for constructor in (Archive, Controller):
            with self.subTest(constructor=constructor):
                self.assertRaises(ValueError, constructor, link/'workspace', self.short/'unused')
                self.assertFalse((self.long/'unused').exists())
                self.assertEqual(list(target.iterdir()), [])

    def test_reject_linked_state_before_creating_directories(self):
        target = self.long/'actual'
        target.mkdir()
        link = self.short/'link'
        self.junction(link, target)
        for state in (link, link/'sub'):
            self.assertRaises(ValueError, Journal, state)
            self.assertRaises(ValueError, Archive, self.short, state)
            self.assertRaises(ValueError, Controller, self.short, state)
            self.assertEqual(list(target.iterdir()), [])

    def test_sqlite_sidecars_cannot_be_hardlinks(self):
        original = self.long/'original'
        original.write_bytes(b'keep')
        for db in ('journal.sqlite3', 'conversations47.sqlite3'):
            state = self.short/db.split('.')[0]
            state.mkdir()
            (state/(db+'-wal')).hardlink_to(original)
            with self.subTest(db=db):
                if db == 'journal.sqlite3':
                    self.assertRaises(ValueError, Journal, state)
                else:
                    self.assertRaises(ValueError, Archive, self.short, state)
                self.assertFalse((state/db).exists())
                self.assertEqual(original.read_bytes(), b'keep')

    def test_scratch_under_short_temp(self):
        root = self.scratch(self.short)
        with patch.object(tempfile, 'gettempdir', return_value=str(self.short)):
            collab95.check_scratch(root)
            collab95.check_scratch(root.resolve(strict=True))
            extra = root/'extra.txt'
            extra.write_bytes(b'blocked')
            self.assertRaises(collab95.Denied, collab95.check_scratch, root)
            extra.unlink()
            (self.long/'copy.json').hardlink_to(root/'.cursor/cli.json')
            self.assertRaises(collab95.Denied, collab95.check_scratch, root)

    def test_scratch_requires_direct_child_and_unlinked_components(self):
        nested = self.scratch(self.long/'other')
        linked = self.short/'fold-review-link'
        self.junction(linked, nested)
        with patch.object(tempfile, 'gettempdir', return_value=str(self.short)):
            self.assertRaises(collab95.Denied, collab95.check_scratch, nested)
            self.assertRaises(collab95.Denied, collab95.check_scratch, linked)
        alias = self.short/'temp-link'
        self.junction(alias, nested.parent)
        with patch.object(tempfile, 'gettempdir', return_value=str(alias)):
            self.assertRaises(collab95.Denied, collab95.check_scratch, alias/nested.name)
            client = ('synthetic',)
            with patch.object(collab95, 'locate', return_value=client), patch.object(collab95, 'execute') as run:
                self.assertRaises(collab95.Denied, collab95.invoke, 'codex', client, 'test', lambda: False)
                run.assert_not_called()


class ConfigurationAndExportPaths(unittest.TestCase):
    def setUp(self):
        import first_run32
        import model_config
        self.config = model_config
        self.guide = first_run32
        folder = tempfile.TemporaryDirectory(prefix='Fold configuration paths ')
        self.addCleanup(folder.cleanup)
        self.long = Path(folder.name).resolve(strict=True)
        self.short = Path(_winapi.GetShortPathName(str(self.long)))
        self.assertTrue(self.short.samefile(self.long))

    def junction(self, path, *, broken=True):
        target = self.long/('target-' + path.name)
        target.mkdir()
        _winapi.CreateJunction(str(target), str(path))
        self.addCleanup(path.rmdir)
        if broken:
            target.rmdir()
        self.assertTrue(path.is_junction())
        return target

    def candidate(self):
        # Only a configuration record. No model or server is opened.
        return dict(self.config.defaults(), planner=dict(mode='gguf', id='example',
                    file=str(self.long/'example.gguf'), context=4096, layers=0, projector=''))

    def test_broken_config_is_not_a_missing_config(self):
        main = self.short/'models.json'
        self.junction(main)
        store = self.config.ModelStore(self.short)
        self.assertTrue(store.problem)
        with self.assertRaises(self.config.ConfigError):
            store.commit(self.config.defaults())
        self.assertTrue(main.is_junction())
        self.assertFalse(store.backup.exists())

    def test_config_rechecks_target_before_writing_a_backup(self):
        store = self.config.ModelStore(self.short)
        self.junction(store.path)
        with self.assertRaises(self.config.ConfigError):
            store.commit(self.candidate())
        self.assertFalse(store.backup.exists())
        self.assertTrue(store.path.is_junction())

    def test_bad_backup_does_not_hide_or_replace_primary(self):
        main = self.short/'models.json'
        original = json.dumps(self.candidate()).encode()
        main.write_bytes(original)
        self.junction(self.short/'models.previous.json')
        store = self.config.ModelStore(self.short)
        self.assertFalse(store.problem)
        self.assertEqual(store.saved, self.candidate())
        self.assertIsNone(store.previous)
        with self.assertRaises(self.config.ConfigError):
            store.commit(self.config.defaults())
        self.assertEqual(main.read_bytes(), original)
        self.assertTrue(store.backup.is_junction())

    def test_config_rejects_linked_parent_before_directory_creation(self):
        link = self.short/'link'
        target = self.junction(link, broken=False)
        store = self.config.ModelStore(link/'state')
        self.assertTrue(store.problem)
        with self.assertRaises(self.config.ConfigError):
            store.commit(self.candidate())
        self.assertEqual(list(target.iterdir()), [])

    def test_config_and_backup_round_trip_across_spellings(self):
        store = self.config.ModelStore(self.short/'state')
        store.commit(self.candidate())
        loaded = self.config.ModelStore(self.long/'state')
        self.assertEqual(loaded.saved, self.candidate())
        loaded.commit(self.config.defaults())
        restored = self.config.ModelStore(self.short/'state')
        self.assertEqual(restored.previous, self.candidate())
        self.assertEqual(restored.saved, self.config.defaults())

    def test_export_preview_rejects_broken_junctions(self):
        guide = self.guide.FirstRun(self.short)
        for kind, name in (('demo', 'Fold-sample-1234abcd.xlsx'), ('feedback', 'Fold-feedback-1234abcd.txt')):
            self.junction(self.short/name)
            with self.subTest(kind=kind), patch('first_run32.secrets.token_hex', return_value='1234abcd'):
                with self.assertRaisesRegex(self.guide.GuideError, 'exists'):
                    guide.preview(kind, 'en', {})
                self.assertIsNone(guide.pending)

    def test_export_confirm_rechecks_an_approved_name(self):
        guide = self.guide.FirstRun(self.short)
        for kind in ('demo', 'feedback'):
            preview = guide.preview(kind, 'en', {})
            path = self.short/preview['name']
            self.junction(path)
            with self.subTest(kind=kind), patch('first_run32.create_document', side_effect=AssertionError):
                with self.assertRaisesRegex(self.guide.GuideError, 'exists'):
                    guide.confirm(preview['ticket'])
                self.assertTrue(path.is_junction())
                self.assertIsNone(guide.pending)
