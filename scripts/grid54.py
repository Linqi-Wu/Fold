"""Offline file-based dispatch. The coordinator chooses the code, case set and partitions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MODULES = {'sheet53': 'src/fold/sheet53.py',
           'intent55': 'src/fold/intent55.py',
           'tools55': 'src/fold/tools55.py',
           'loop55': 'src/fold/loop55.py',
           'agreement': 'src/fold/agreement.py',
           'agreement_parts': 'src/fold/agreement_parts.py',
           'text_policy': 'src/fold/text_policy.py',
           'language33': 'src/fold/language33.py',
           'conditional_policy': 'src/fold/conditional_policy.py',
           'test_conditional_policy': 'tests/test_conditional_policy.py',
           'document_records': 'src/fold/document_records.py',
           'project56': 'src/fold/project56.py',
           'attachments57': 'src/fold/attachments57.py',
           'lookup58': 'src/fold/lookup58.py',
           'followup59': 'src/fold/followup59.py',
           'record60': 'src/fold/record60.py',
           'request61': 'src/fold/request61.py',
           'assist': 'src/fold/assist.py',
           'binding61': 'src/fold/binding61.py',
           'field62': 'src/fold/field62.py',
           'named63': 'src/fold/named63.py',
           'comparison64': 'src/fold/comparison64.py',
           'test_comparison64': 'tests/test_comparison64.py',
           'test_compare_records64': 'tests/test_compare_records64.py',
           'comparison65': 'src/fold/comparison65.py',
           'table77': 'src/fold/table77.py',
           'test_comparison65': 'tests/test_comparison65.py',
           'report66': 'src/fold/report66.py',
           'test_report66': 'tests/test_report66.py',
           'test_table77': 'tests/test_table77.py',
           'save67': 'src/fold/save67.py',
           'test_save67': 'tests/test_save67.py',
           'output68': 'src/fold/output68.py',
           'test_output68': 'tests/test_output68.py',
           'literal68': 'src/fold/literal68.py',
           'test_literal68': 'tests/test_literal68.py',
           'supply69': 'src/fold/supply69.py',
           'test_supply69': 'tests/test_supply69.py',
           'filename71': 'src/fold/filename71.py',
           'naming78': 'src/fold/naming78.py',
           'test_naming78': 'tests/test_naming78.py',
           'compare79': 'src/fold/compare79.py',
           'diff80': 'src/fold/diff80.py',
           'test_summary81': 'tests/test_summary81.py',
           'test_diff80': 'tests/test_diff80.py',
           'test_compare79': 'tests/test_compare79.py',
           'receipt72': 'src/fold/receipt72.py',
           'test_receipt72': 'tests/test_receipt72.py',
           'report_receipt73': 'src/fold/report_receipt73.py',
           'test_report_receipt73': 'tests/test_report_receipt73.py',
           'report74': 'src/fold/report74.py',
           'report_retry75': 'src/fold/report_retry75.py',
           'reuse76': 'src/fold/reuse76.py',
           'test_reuse76': 'tests/test_reuse76.py',
           'test_report74': 'tests/test_report74.py',
           'test_filename71': 'tests/test_filename71.py',
           'missing82': 'src/fold/missing82.py',
           'test_missing82': 'tests/test_missing82.py',
           'listing83': 'src/fold/listing83.py',
           'test_listing83': 'tests/test_listing83.py',
           'files84': 'src/fold/files84.py',
           'test_files84': 'tests/test_files84.py',
           'test_file_questions85': 'tests/test_file_questions85.py',
           'test_smart86': 'tests/test_smart86.py',
           'test_format87': 'tests/test_format87.py',
           'allow70': 'src/fold/allow70.py',
           'test_report_retry75': 'tests/test_report_retry75.py',
           'test_allow70': 'tests/test_allow70.py',
           'test_named63': 'tests/test_named63.py',
           'test_field62': 'tests/test_field62.py',
           'test_request61': 'tests/test_request61.py',
           'test_binding61': 'tests/test_binding61.py',
           'test_record60': 'tests/test_record60.py',
           'test_followup59': 'tests/test_followup59.py',
           'test_lookup58': 'tests/test_lookup58.py',
           'test_attachments57': 'tests/test_attachments57.py',
           'test_project56': 'tests/test_project56.py',
           'test_document_records': 'tests/test_document_records.py',
           'test_intent55': 'tests/test_intent55.py',
           'test_tools55': 'tests/test_tools55.py',
           'test_loop55': 'tests/test_loop55.py',
           'test_sheet53': 'tests/test_sheet53.py',
           'test_portable54': 'tests/test_portable54.py'}
PUBLIC = ('LICENSE', 'scripts/grid54.py', *MODULES.values())
PROTOCOL = 'fold-grid-1'
MAX_BYTES = 131072
MIN_CASES = 1079


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode('ascii')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def is_digest(s):
    return type(s) is str and re.fullmatch('[0-9a-f]{64}', s) is not None


def _object(pairs):
    require(len(dict(pairs)) == len(pairs), 'Duplicate JSON member')
    return dict(pairs)


def read(path):
    require(path.is_file() and not path.is_symlink(), 'Expected a regular report')
    with path.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, 'Oversized report')
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=_object)


def write(path, data):
    raw = encode(data) + b'\n'
    require(len(raw) <= MAX_BYTES, 'Oversized report')
    with path.open('xb') as f:
        f.write(raw)


def source_bytes(name):
    # The input manifest cannot add an executable path.
    require(name in PUBLIC, 'Undeclared input')
    p = ROOT
    for part in name.split('/'):
        p = p/part
        require(not p.is_symlink() and not getattr(p, 'is_junction', lambda:False)(), 'Linked input')
    require(p.is_file() and p.stat().st_size <= 262144, 'Invalid input')
    return p.read_bytes()


def fingerprint():
    return {n:digest(source_bytes(n)) for n in PUBLIC}


def load_cases():
    cases = {}
    for name, file in MODULES.items():
        spec = importlib.util.spec_from_file_location(name, ROOT/file)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        if name.startswith('test_'):
            for group in unittest.defaultTestLoader.loadTestsFromModule(mod):
                for case in group:
                    require(case.id() not in cases, 'Duplicate case identifier')
                    cases[case.id()] = case
    require(len(cases) >= MIN_CASES, 'Portable suite incomplete')
    return dict(sorted(cases.items()))


def partitions(names, workers, reserve):
    """Optionally reserve one portable case for a second platform."""
    require(type(workers) is int and 1 <= workers <= 16 and type(reserve) is bool, 'Invalid pool')
    main = names[:-1] if reserve else names
    require(len(main) >= workers, 'Empty shard')
    result = [main[k::workers] for k in range(workers)]
    if reserve:
        result.append(names[-1:])
    return result


def job_spec(version, archive, core, nonce, names, workers, reserve):
    # Match core54._inventory on isolated workers, which do not receive core54.
    pattern = r'v[0-9]+\.[0-9]+(?:\.[0-9]+(?:-alpha\.[1-9][0-9]{0,3})?)?'
    require(type(version) is str and re.fullmatch(pattern, version), 'Invalid version')
    require(is_digest(archive) and is_digest(core), 'Missing build reference')
    require(type(nonce) is str and re.fullmatch('[a-zA-Z0-9_-]{8,64}', nonce), 'Invalid run id')
    require(names == sorted(set(names)) and all(type(i) is str for i in names), 'Invalid test IDs')
    return dict(protocol=PROTOCOL, version=version, source=archive, core=core, run=nonce,
                files=fingerprint(), workers=workers, reserve=reserve,
                shards=partitions(names, workers, reserve))


def prepare(archive, destination, nonce, workers, reserve):
    """Coordinator only, from a reviewed checkout. Never ship weights or user state."""
    sys.path.insert(0, str(ROOT/'scripts'))
    from core54 import make_manifest
    manifest = make_manifest()
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(set(z.namelist())) == len(z.namelist()), 'Invalid source ZIP')
        for n in PUBLIC:
            require(z.read('Fold-OSS/'+n) == source_bytes(n), 'Source differs from release')
        for n,h in manifest['files'].items():
            require(digest(z.read('Fold-OSS/src/fold/'+n)) == h, 'Core differs from release')
    job = job_spec(manifest['version'], digest(archive.read_bytes()), manifest['sha256'],
                   nonce, list(load_cases()), workers, reserve)
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for name, payload in [(n, source_bytes(n)) for n in PUBLIC] + [('job.json', encode(job)+b'\n')]:
            item = zipfile.ZipInfo(name, (2026,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, payload, compress_type=zipfile.ZIP_DEFLATED)
    return dict(job=digest(encode(job)), zip=digest(destination.read_bytes()),
                counts=list(map(len,job['shards'])), core=job['core'], source=job['source'])


def verify(job, expected, names):
    require(is_digest(expected) and digest(encode(job)) == expected, 'Wrong job commitment')
    rebuilt = job_spec(job['version'], job['source'], job['core'], job['run'],
                       names, job['workers'], job['reserve'])
    require(encode(job) == encode(rebuilt), 'Incorrect code or assignment')


def receipt(job, index, states, system, machine, python):
    require(type(index) is int and 0 <= index < len(job['shards']), 'Unknown shard')
    require(type(states) is str and len(states) == len(job['shards'][index]) and
            set(states) <= set('PFES'), 'Missing or invalid outcomes')
    require(system in ('Windows','Linux','Darwin') and type(machine) is str and
            re.fullmatch('[A-Za-z0-9_.-]{1,32}',machine) and type(python) is str and
            re.fullmatch(r'3\.12\.\d{1,3}',python), 'Unsupported worker')
    data = dict(job=digest(encode(job)), shard=index, results=states, os=system,
                arch=machine, python=python)
    return dict(**data, checksum=digest(encode(data)))


def execute(job, index, cases):
    require(type(index) is int and 0 <= index < len(job['shards']), 'Unknown shard')
    outcomes = []
    for name in job['shards'][index]:
        result = unittest.TestResult()
        cases[name].run(result)
        outcomes.append('E' if result.errors or result.testsRun != 1 else
                        'S' if result.skipped else 'P' if result.wasSuccessful()
                        and not result.expectedFailures else 'F')
    return receipt(job, index, ''.join(outcomes), platform.system(), platform.machine(),
                   platform.python_version())


def aggregate(job, receipts):
    seen = {}
    for r in receipts:
        require(type(r) is dict, 'Bad receipt')
        expected = receipt(job,r['shard'],r['results'],r['os'],r['arch'],r['python'])
        require(encode(expected) == encode(r), 'Modified or unrelated receipt')
        require(r['shard'] not in seen, 'Duplicate shard')
        seen[r['shard']] = r
    rows = {}
    missing = []
    for i, names in enumerate(job['shards']):
        if i not in seen:
            missing.append(i)
        for name, state in zip(names, seen[i]['results'] if i in seen else '?'*len(names)):
            require(name not in rows, 'Case repeated')
            rows[name] = state
    count = {s:list(rows.values()).count(s) for s in 'PFES?'}
    return dict(job=digest(encode(job)), version=job['version'], scope='synthetic intent, selection, verification and calculations',
                total=len(rows), passed=count['P'], failed=count['F'], errors=count['E'],
                skipped=count['S'], absent=count['?'], missingShards=missing, ok=count['P']==len(rows),
                workers=[seen[k] for k in sorted(seen)], outcomes=rows)


def worker_process(args, index):
    cmd = [sys.executable,'-I','-S','-B','-X','utf8',str(Path(__file__).resolve()),
           'worker',args.commitment,str(index),str(args.directory)]
    run = subprocess.run(cmd,capture_output=True,timeout=60,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    require(run.returncode in (0,1) and not run.stderr and run.stdout, 'Worker did not return evidence')
    return read(args.directory/('shard-%02d.json' % index))


def main():
    require(sys.flags.isolated and sys.flags.no_site and sys.version_info[:2] == (3,12),
            'Use Python 3.12 with -I -S -B -X utf8')
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action',required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('archive',type=Path)
    prep.add_argument('target',type=Path)
    prep.add_argument('run_id')
    prep.add_argument('--workers',type=int,default=3)
    prep.add_argument('--reserve',action='store_true')
    for name in ['worker','pool','merge']:
        command = sub.add_parser(name)
        command.add_argument('commitment')
        if name == 'worker':
            command.add_argument('index',type=int)
        if name == 'merge':
            command.add_argument('report',type=Path)
            command.add_argument('receipts',type=Path,nargs='+')
        else:
            command.add_argument('directory',type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        print(encode(prepare(args.archive,args.target,args.run_id,args.workers,args.reserve)).decode())
        return 0
    job = read(ROOT/'job.json')
    # The worker archive must first be checked against an out-of-band digest.
    require(digest(encode(job)) == args.commitment and job['files'] == fingerprint(),
            'Wrong job or modified payload')
    cases = load_cases()
    verify(job,args.commitment,list(cases))
    if args.action == 'merge':
        rows = []
        for path in args.receipts:
            data = read(path)
            rows.extend(data if type(data) is list else [data])
        outcome = aggregate(job,rows)
        write(args.report,outcome)
        print(encode({k:v for k,v in outcome.items() if k not in ['outcomes','workers']}).decode())
        return 0 if outcome['ok'] else 1
    if args.action == 'pool':
        args.directory.mkdir()
        with ThreadPoolExecutor(max_workers=job['workers']) as pool:
            batch = list(pool.map(lambda i:worker_process(args,i),range(job['workers'])))
        print(encode(batch).decode())
        return int(any(set(r['results']) != {'P'} for r in batch))
    args.directory.mkdir(exist_ok=True)
    target = args.directory/('shard-%02d.json' % args.index)
    # Reserve before running. An interrupted attempt leaves an occupied slot.
    with target.open('xb') as f:
        result = execute(job,args.index,cases)
        f.write(encode(result)+b'\n')
    print(encode(result).decode())
    return int(set(result['results']) != {'P'})


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired) as exc:
        print('Invalid or incomplete evaluation:',type(exc).__name__,file=sys.stderr)
        sys.exit(2)
