"""Portable offline check. No package installation or model access."""
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    paths = {'sheet53': ROOT / 'src/fold/sheet53.py',
             'test_sheet53': ROOT / 'tests/test_sheet53.py'}
    if not sys.flags.isolated or not sys.flags.no_site:
        raise SystemExit('Use python -I -S -B -X utf8 scripts/cloud53.py')
    hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}
    load('sheet53',paths['sheet53'])
    tests = load('test_sheet53',paths['test_sheet53'])
    suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = result.wasSuccessful() and result.testsRun >= 14 and not result.skipped
    print(json.dumps(dict(scope='synthetic workbook operations only',version='v0.53',
                          system=platform.system(),machine=platform.machine(),
                          python=platform.python_version(),sha256=hashes,
                          tests=result.testsRun,failures=len(result.failures),
                          errors=len(result.errors),skipped=len(result.skipped),passed=passed)))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
