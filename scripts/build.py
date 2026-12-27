"""Shared local and CI build. Creates local artifacts only. Never publishes or launches the GUI."""
import argparse,subprocess,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*args):
    subprocess.run([sys.executable,'-X','utf8','-B','-u',*map(str,args)],check=True,cwd=ROOT)
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',required=True,type=Path)
    cli.add_argument('--sdk',type=Path)
    cli.add_argument('--engine',type=Path)
    cli.add_argument('--arm-engine',type=Path,help='Windows ARM64 backend directory for the combined installer')
    cli.add_argument('--cpu-engine',type=Path,help='Separate CPU-only Windows x64 build')
    cli.add_argument('--cpu-only',action='store_true')
    cli.add_argument('--split',action='store_true',help='Build separate Windows x64 and ARM64 installers')
    args=cli.parse_args()
    if args.cpu_only and not args.engine:cli.error('--cpu-only requires --engine and --sdk.')
    if args.split and (args.cpu_only or not args.arm_engine):cli.error('--split requires both architectures and CUDA.')
    if (args.arm_engine or args.cpu_engine) and not args.engine:cli.error('Supply --engine and --sdk.')
    target=args.out.resolve()
    if target.is_relative_to(ROOT) or target.exists():
        cli.error('Choose a new output directory outside the repository.')
    if bool(args.sdk)!=bool(args.engine):cli.error('Provide both --sdk and --engine for the optional Windows build.')
    if os.name!='nt' or sys.version_info[:2]!=(3,12) or sys.maxsize<2**32:cli.error('Use Windows CPython 3.12 x64')
    run('scripts/release.py')
    run('scripts/core54.py','--app','src/fold')
    run('scripts/dependencies.py')
    run('scripts/test.py')
    run('scripts/release.py','--out',target)
    if args.engine:
        run('src/fold/Deployment/package28.py','runtime','app','archive','setup','--build',target/'windows',
            '--sdk',args.sdk.resolve(),'--engine',args.engine.resolve(),*(['--cpu-only'] if args.cpu_only else []),
            *(['--arm-engine',args.arm_engine.resolve()] if args.arm_engine else []),
            *(['--cpu-engine',args.cpu_engine.resolve()] if args.cpu_engine else []),
            *(['--split'] if args.split else []))
if __name__=='__main__':main()
