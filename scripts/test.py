"""Run the offline Windows suite. No GUI, inference, model downloads or credentials."""
from pathlib import Path
import sys,os,unittest,tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    sys.dont_write_bytecode=True
    os.chdir(ROOT)
    sys.path[:0]=[str(ROOT/'src'/'fold'),str(ROOT/'tests')]
    for key in ('FOLD_PLANNER_API_KEY','FOLD_VISION_API_KEY','LLAMA_API_KEY'):
        os.environ.pop(key,None)
    import deployment
    with tempfile.TemporaryDirectory(prefix='fold-test-') as tmp:
        deployment.STATE=Path(tmp)/'state'
        deployment.STATE.mkdir()
        deployment.DATA=Path(tmp)/'data'
        deployment.DATA.mkdir()
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py')
        result=unittest.TextTestRunner(verbosity=1).run(suite)
    print('SUMMARY',result.testsRun,'failures',len(result.failures),'errors',len(result.errors),'skipped',len(result.skipped))
    return int(not result.wasSuccessful() or result.testsRun<1201 or bool(result.skipped))
if __name__=='__main__':sys.exit(main())
