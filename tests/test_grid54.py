"""The public evaluation can be rerun offline on either supported runner OS."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import grid54 as grid


class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.names=['test_'+str(i) for i in range(9)]
        self.job=grid.job_spec('v0.54','a'*64,'b'*64,'test-run',self.names,3,True)
        self.pin=grid.digest(grid.encode(self.job))
        self.rows=[grid.receipt(self.job,i,'P'*len(names),'Linux','x86_64','3.12.16')
                   for i,names in enumerate(self.job['shards'])]

    def test_complete_out_of_order(self):
        result=grid.aggregate(self.job,reversed(self.rows))
        self.assertEqual(result['total'],9)
        self.assertTrue(result['ok'])
        self.assertEqual(set(result['outcomes']),set(self.names))
        grid.verify(self.job,self.pin,self.names)

    def test_release_and_alpha_versions(self):
        for version in ('v0.54', 'v2.3.4', 'v2.3.4-alpha.1', 'v2.3.4-alpha.9999'):
            with self.subTest(version=version):
                job = grid.job_spec(version, 'a'*64, 'b'*64, 'test-run', self.names, 3, True)
                self.assertEqual(job['version'], version)
                grid.verify(job, grid.digest(grid.encode(job)), self.names)

    def test_invalid_versions_even_with_recomputed_commitment(self):
        for version in (None, 1, 'v2', 'v2.3-alpha.1', 'v2.3.4.5', 'v2.3.4-alpha',
                        'v2.3.4-alpha.0', 'v2.3.4-alpha.01', 'v2.3.4-alpha.10000',
                        'v2.3.4-Alpha.1', 'v2.3.4-beta.1', 'v2.3.4-alpha.1+dev',
                        'v２.3.4', 'v2.3.4-alpha.１', 'v2.3.4-alpha.1\n'):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'Invalid version'):
                job = dict(self.job, version=version)
                grid.verify(job, grid.digest(grid.encode(job)), self.names)

    def test_prepare_and_run_reserved_case_without_coordinator_files(self):
        import core54
        manifest = core54.make_manifest()
        source = set(grid.PUBLIC) | {'src/fold/' + name for name in manifest['files']}
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            with zipfile.ZipFile(folder/'source.zip', 'x') as archive:
                for name in sorted(source):
                    archive.write(ROOT/name, 'Fold-OSS/' + name)

            def run(script, *args):
                result = subprocess.run([sys.executable, '-I', '-S', '-B', '-X', 'utf8',
                                         str(script), *args], cwd=folder, capture_output=True,
                                        timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            prepared = run(ROOT/'scripts/grid54.py', 'prepare', 'source.zip', 'public.zip',
                           'test-run', '--workers', '2', '--reserve')
            self.assertEqual(prepared['core'], manifest['sha256'])
            self.assertEqual(grid.digest((folder/'public.zip').read_bytes()), prepared['zip'])
            with zipfile.ZipFile(folder/'public.zip') as archive:
                self.assertCountEqual(archive.namelist(), (*grid.PUBLIC, 'job.json'))
                archive.extractall(folder)
            job = grid.read(folder/'job.json')
            self.assertEqual(job['version'], manifest['version'])
            policy_cases = [name for shard in job['shards'] for name in shard
                            if name.startswith('test_conditional_policy.')]
            self.assertGreaterEqual(len(policy_cases), 12)
            row = run(folder/'scripts/grid54.py', 'worker', prepared['job'], '2', 'reserve')
            self.assertEqual(row, grid.read(folder/'reserve/shard-02.json'))
            self.assertEqual(row['results'], 'P')

    def test_absent_stays_in_denominator(self):
        summary=grid.aggregate(self.job,self.rows[1:])
        self.assertFalse(summary['ok'])
        self.assertEqual((summary['total'],summary['absent'],summary['passed']),(9,3,6))

    def test_failed_skipped_error(self):
        receipt=grid.receipt(self.job,0,'FES','Windows','AMD64','3.12.16')
        result=grid.aggregate(self.job,[receipt,*self.rows[1:]])
        self.assertFalse(result['ok'])
        self.assertEqual((result['failed'],result['errors'],result['skipped']),(1,1,1))

    def test_duplicate_or_malformed_reports(self):
        self.assertRaises(ValueError,grid.aggregate,self.job,self.rows+self.rows[:1])
        for delta in (dict(shard=True),dict(shard=-1),dict(shard=4),dict(results='P'),
                      dict(results='PEX'),dict(checksum='0'*64),dict(extra=3),dict(os='other')):
            self.assertRaises(ValueError,grid.aggregate,self.job,[dict(self.rows[0],**delta)])

    def test_replay_under_new_job(self):
        for key,value in [('run','other-run'),('version','v0.55'),('source','4'*64),('core','5'*64)]:
            other={**self.job,key:value}
            self.assertRaises(ValueError,grid.aggregate,other,self.rows)
            self.assertRaises(ValueError,grid.verify,other,self.pin,self.names)

    def test_payload_or_partition_drift(self):
        for bad in ({'files':{}},{'shards':self.job['shards'][::-1]}):
            job={**self.job,**bad}
            self.assertRaises(ValueError,grid.verify,job,grid.digest(grid.encode(job)),self.names)
        self.assertRaises(ValueError,grid.partitions,self.names,12,True)

    def test_receipt_first_attempt_and_ambiguous_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'one.json'
            grid.write(p,self.rows[0])
            self.assertRaises(FileExistsError,grid.write,p,{})
            self.assertEqual(grid.read(p),self.rows[0])
            q=Path(d)/'duplicate.json'
            q.write_bytes(b'{"results":"F","results":"P"}')
            self.assertRaises(ValueError,grid.read,q)

    def test_fixed_public_inventory(self):
        self.assertEqual(set(grid.fingerprint()),{'LICENSE','scripts/grid54.py','src/fold/sheet53.py',
                                                 'src/fold/assist.py',
                                                 'src/fold/agreement.py',
                                                 'src/fold/agreement_parts.py',
                                                 'src/fold/text_policy.py','src/fold/document_records.py',
                                                 'src/fold/language33.py','src/fold/conditional_policy.py',
                                                 'tests/test_conditional_policy.py',
                                                 'tests/test_document_records.py',
                                                 'src/fold/project56.py','tests/test_project56.py',
                                                 'src/fold/attachments57.py','tests/test_attachments57.py',
                                                 'src/fold/lookup58.py','tests/test_lookup58.py',
                                                 'src/fold/followup59.py','tests/test_followup59.py',
                                                 'src/fold/record60.py','tests/test_record60.py',
                                                 'src/fold/request61.py','tests/test_request61.py',
                                                 'src/fold/binding61.py','tests/test_binding61.py',
                                                 'src/fold/field62.py','tests/test_field62.py',
                                                 'src/fold/named63.py','tests/test_named63.py',
                                                 'src/fold/comparison64.py','tests/test_comparison64.py',
                                                 'tests/test_compare_records64.py',
                                                 'src/fold/comparison65.py','tests/test_comparison65.py',
                                                 'src/fold/report66.py','tests/test_report66.py',
                                                 'src/fold/save67.py','tests/test_save67.py',
                                                 'src/fold/output68.py','tests/test_output68.py',
                                                 'src/fold/literal68.py','tests/test_literal68.py',
                                                 'src/fold/supply69.py','tests/test_supply69.py',
                                                 'src/fold/allow70.py','tests/test_allow70.py',
                                                 'src/fold/missing82.py','tests/test_missing82.py',
                                                 'src/fold/listing83.py','tests/test_listing83.py',
                                                 'src/fold/files84.py','tests/test_files84.py','tests/test_file_questions85.py','tests/test_smart86.py',
                                                 'tests/test_format87.py',
                                                 'src/fold/filename71.py','tests/test_filename71.py',
                                                 'src/fold/receipt72.py','tests/test_receipt72.py',
                                                 'src/fold/report_receipt73.py','tests/test_report_receipt73.py',
                                                 'src/fold/report74.py','tests/test_report74.py',
                                                 'src/fold/report_retry75.py','tests/test_report_retry75.py',
                                                 'src/fold/reuse76.py','tests/test_reuse76.py',
                                                 'src/fold/table77.py','tests/test_table77.py',
                                                 'src/fold/naming78.py','tests/test_naming78.py',
                                                 'src/fold/compare79.py','tests/test_compare79.py',
                                                 'src/fold/diff80.py','tests/test_diff80.py','tests/test_summary81.py',
                                                 'src/fold/tools55.py','src/fold/intent55.py','src/fold/loop55.py',
                                                 'tests/test_intent55.py','tests/test_tools55.py','tests/test_loop55.py',
                                                 'tests/test_sheet53.py','tests/test_portable54.py'})
        self.assertRaises(ValueError,grid.source_bytes,'../private')
        self.assertRaises(ValueError,grid.source_bytes,'src/fold/qwen.py')

    def test_grid_discovers_cases_without_preloaded_application_modules(self):
        # Full-suite discovery has already imported most of the application.
        # The portable worker must also work with only its ordered inventory.
        command = "import runpy,sys; print(len(runpy.run_path(sys.argv[1])['load_cases']()))"
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-X', 'utf8', '-c',
                                 command, str(ROOT/'scripts/grid54.py')],
                                capture_output=True, encoding='utf8', timeout=30,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreaterEqual(int(result.stdout), grid.MIN_CASES)

    def test_independent_case_result_flags(self):
        class Fail(unittest.TestCase):
            def runTest(self): self.fail('synthetic')
        class Error(unittest.TestCase):
            def runTest(self): raise RuntimeError('synthetic')
        class Skip(unittest.TestCase):
            def runTest(self): self.skipTest('synthetic')
        keys=self.job['shards'][0]
        with patch.object(grid.platform,'python_version',return_value='3.12.16'):
            self.assertEqual(grid.execute(self.job,0,dict(zip(keys,[Fail(),Error(),Skip()])))['results'],'FES')


if __name__=='__main__':
    synthetic=grid.load_cases()
    assert len(synthetic)>=grid.MIN_CASES
    suite=unittest.TestSuite(synthetic.values())
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestReceipts))
    result=unittest.TextTestRunner().run(suite)
    sys.exit(int(not result.wasSuccessful() or bool(result.skipped)))
