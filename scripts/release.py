"""Fail closed on unreviewed source paths and generate a deterministic local source bundle."""
import argparse,hashlib,json,os,re,stat,sys,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
try:from core54 import release_version
finally:sys.path.pop(0)
LIST='release-files.txt'
SCREENSHOT='docs/assets/approval.png'
SCREENSHOT_SHA256='9328fb61e5b08f992f562d35b6646af0fedcab8770e5f55d8d19fe1750fc230c'
ALLOWED={'.md','.py','.js','.cs','.css','.html','.svg','.ico','.lock','.manifest','.json','.txt','.yml'}
SPECIAL={'.gitignore','.gitattributes','.editorconfig','LICENSE'}
METADATA={'src/fold/cases.json','docs/DEPENDENCIES.json',
          'src/fold/MCPPlugins/lines/plugin.json','src/fold/MCPPlugins/numbers/plugin.json'}
FORBIDDEN={'localdata','data','models','downloads30','state','runtime','engine','webview2',
           'workspace','.git','work','outputs','target','dist','build','node_modules','__pycache__'}
RULES={
 'home path':r"(?i)(?:[a-z]:[/\\]+(?:users|documents and settings)[/\\]+[^/\\\s]+|/(?:users|home)/[a-z0-9_.-]+/)",
 'private key':r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----",
 'access token':r"(?<!\w)(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[a-zA-Z0-9_]{40,}|hf_[a-zA-Z0-9]{25,}|sk-[a-zA-Z0-9_-]{25,})\b",
 'embedded credential':r"(?i)https?://[a-z0-9_.-]+:[^\s/@]{4,}@",
 'credential assignment':r'''(?i)(?:api_key|password|secret_key|access_token)\s*[:=]\s*["'][^\s"']{16,}["']''',
 'signed URL':r'(?i)[?&](?:x-amz-signature|x-amz-credential|signature)=[a-z0-9%]{12,}',
}
def require(ok,message):
    if not ok:raise ValueError(message)
def name_check(name):
    p=PurePosixPath(name)
    require(name and not p.is_absolute() and p.as_posix()==name and not any(c in name for c in '\\:\0\n\r'),'Invalid relative path')
    require(all(x not in ('.','..') and x.casefold() not in FORBIDDEN and not x.lower().startswith('.env')
            and not x.endswith((' ','.')) for x in p.parts),'Private path '+name)
    require(name in SPECIAL or p.suffix in ALLOWED or name in ('macos/launcher.c',SCREENSHOT),'Unexpected format '+name)
    if p.suffix=='.json':require(name in METADATA,'Unreviewed JSON '+name)
    if p.suffix=='.ico':require(name=='src/fold/Fold.ico','Unreviewed icon')
def content_check(name,data):
    require(0<len(data)<=2000000,'Unexpected file size '+name)
    if name==SCREENSHOT:
        require(hashlib.sha256(data).hexdigest()==SCREENSHOT_SHA256,'Unreviewed screenshot')
        return
    if name.endswith('.ico'):
        require(data.startswith(b'\0\0\1\0'),'Invalid icon')
        return
    value=data.decode('utf-8-sig')
    require('\0' not in value,'Binary content '+name)
    for kind,pattern in RULES.items():
        require(not re.search(pattern,value),name+' failed '+kind+' review')
    if name.endswith('.json'):json.loads(value)
    if name.endswith('.py'):compile(value,name,'exec')
def reviewed():
    index=ROOT/LIST
    require(not index.is_symlink() and index.is_file(),'Missing source manifest')
    names=index.read_text(encoding='utf8').splitlines()
    require(names==sorted(set(names)) and len(set(x.casefold() for x in names))==len(names),'Duplicate or unsorted manifest')
    required={LIST,'LICENSE','README.md','README.zh-CN.md','SECURITY.md','THIRD_PARTY_NOTICES.md',
              'src/fold/Windows-MCP-LICENSE.md','src/fold/Deployment/runtime.lock','src/fold/uia_text.py',
              'src/fold/CenterHost.cs','src/fold/Deployment/FoldSetup.cs','src/fold/Deployment/setup.manifest',
              'src/fold/Deployment/package28.py','tests/test_version26.py',
              'src/fold/language31.py','src/fold/first_run32.py','src/fold/compat33.py','src/fold/modelhub30.py','scripts/test.py','docs/checks.example.yml',
              'src/fold/acceptance34.py','src/fold/amount34.py','tests/test_stage34.py','docs/CONFORMANCE.md',
              'src/fold/autopair35.py','tests/test_stage35.py','tests/test_stage36.py','src/fold/pair_core.py',
              'src/fold/portable_agent.py','src/fold/mac_window.py','macos/launcher.c','macos/artifacts.lock',
              'scripts/mac_bundle.py','scripts/mac_prepare.py','scripts/check_mac_image.py','docs/MACOS.md',
              'src/fold/win_pair38.py','tests/test_stage38.py',
              'scripts/bench39.py','scripts/control39.py','scripts/cases39.py','scripts/stale39.py',
              'src/fold/precise39.py','src/fold/task39.py','tests/test_stage39.py','docs/EVALUATION39.md',
              'scripts/blind40.py','docs/BLIND40.md','tests/test_stage40.py','src/fold/workspace40.py',
              'src/fold/calculations40.py','src/fold/evidence40.py',
              'src/fold/reason41.py','src/fold/operations41.py','src/fold/scope41.py',
              'docs/REASONING41.md','tests/test_stage41.py',
              'docs/RELIABILITY42.md','tests/test_stage42.py','src/fold/quality42.py',
              'docs/SEMANTICS43.md','tests/test_stage43.py','src/fold/semantic43.py','src/fold/proof43.py','tests/test_proof43.py',
              'docs/CONSTRAINTS44.md','tests/test_stage44.py','src/fold/constraints44.py','src/fold/preflight44.py',
              'docs/WATCH45.md','tests/test_stage45.py','src/fold/watch45.py','src/fold/capture45.py',
              'docs/HISTORY47.md','tests/test_conversations47.py','src/fold/conversations47.py',
              'src/fold/delivery50.py','src/fold/tables50.py','src/fold/bounds50.py','tests/test_delivery50.py','src/fold/transfer51.py','tests/test_transfer51.py','docs/TRANSFER51.md',
              'src/fold/routing52.py','src/fold/ledger52.py','tests/test_routing52.py','docs/ROUTING52.md',
              'src/fold/program53.py','src/fold/sheet53.py','src/fold/scope53.py','tests/test_program53.py','tests/test_sheet53.py','tests/test_scope53.py','docs/WORKBOOK53.md','scripts/cloud53.py',
              'scripts/core54.py','scripts/grid54.py','scripts/sync54.py','tests/test_core54.py','tests/test_grid54.py','tests/test_sync54.py','tests/test_portable54.py','docs/GRID54.md',
              'src/fold/intent55.py','src/fold/tools55.py','src/fold/loop55.py','tests/test_intent55.py','tests/test_tools55.py','tests/test_loop55.py','tests/test_execution55.py','docs/EXECUTION55.md',
              'src/fold/project56.py','tests/test_project56.py','tests/test_panels56.py','tests/test_execution56.py','docs/PROJECT56.md',
              'src/fold/attachments57.py','tests/test_attachments57.py','tests/test_execution57.py','docs/ATTACHMENTS57.md',
              'src/fold/lookup58.py','tests/test_lookup58.py','tests/test_execution58.py','docs/LOOKUP58.md',
              'src/fold/followup59.py','tests/test_followup59.py','tests/test_execution59.py','docs/FOLLOWUP59.md',
              'src/fold/record60.py','tests/test_record60.py','tests/test_execution60.py','docs/RECORD60.md',
              'src/fold/request61.py','src/fold/binding61.py','tests/test_request61.py','tests/test_binding61.py','tests/test_execution61.py','docs/ROUTING61.md',
              'src/fold/field62.py','tests/test_field62.py','tests/test_execution62.py','docs/FIELDS62.md',
              'src/fold/named63.py','tests/test_named63.py','tests/test_execution63.py','docs/NAMED63.md',
              'src/fold/comparison64.py','tests/test_comparison64.py','tests/test_compare_records64.py','tests/test_execution64.py','docs/COMPARE64.md',
              'src/fold/comparison65.py','tests/test_comparison65.py','tests/test_execution65.py','docs/MULTI65.md',
              'src/fold/report66.py','tests/test_report66.py','tests/test_execution66.py','docs/REPORT66.md',
              'src/fold/save67.py','src/fold/replay67.py','tests/test_save67.py','tests/test_execution67.py','docs/SAVE67.md',
              'src/fold/inline68.py','src/fold/literal68.py','src/fold/output68.py','tests/test_literal68.py','tests/test_output68.py','tests/test_execution68.py','docs/TEXT68.md',
              'src/fold/pending69.py','src/fold/supply69.py','tests/test_supply69.py','tests/test_execution69.py','docs/SUPPLY69.md',
              'src/fold/local70.py','src/fold/allow70.py','tests/test_allow70.py','tests/test_local70.py','docs/LOCAL70.md',
              'src/fold/filename71.py','tests/test_filename71.py','tests/test_retry71.py','docs/FILENAME71.md',
              'src/fold/receipt72.py','src/fold/verify72.py','tests/test_receipt72.py','tests/test_verify72.py','docs/RECHECK72.md',
              'src/fold/report_receipt73.py','tests/test_report_receipt73.py','tests/test_report_check73.py','docs/REPORTCHECK73.md',
              'src/fold/report74.py','tests/test_report74.py','tests/test_execution74.py','docs/RECORD74.md',
              'src/fold/report_retry75.py','tests/test_report_retry75.py','tests/test_execution75.py','docs/RENAME75.md',
              'src/fold/reuse76.py','tests/test_reuse76.py','tests/test_execution76.py','docs/REUSE76.md',
              'src/fold/table77.py','tests/test_table77.py','tests/test_execution77.py','docs/TABLE77.md',
              'src/fold/naming78.py','src/fold/named_report78.py','tests/test_naming78.py','tests/test_execution78.py','docs/NAMING78.md',
              'src/fold/compare79.py','tests/test_compare79.py','docs/COMPARE79.md',
              'src/fold/diff80.py','tests/test_diff80.py','docs/DIFF80.md',
              'tests/test_summary81.py','docs/COMPARE81.md',
              'src/fold/missing82.py','tests/test_missing82.py','docs/MISSING82.md',
              'src/fold/listing83.py','tests/test_listing83.py','docs/PICKER83.md',
              'src/fold/files84.py','src/fold/local84.py','tests/test_files84.py','tests/test_local84.py','docs/FILES84.md',
              'tests/test_file_questions85.py',
              'tests/test_smart86.py',
              'tests/test_format87.py','tests/test_guides89.py',
              'src/fold/agents90.py','tests/test_agents90.py','docs/AGENTS90.md',
              'src/fold/agents91.py','src/fold/agents91.js','tests/test_agents91.py','docs/AGENTS91.md',
              'src/fold/permissions92.py','src/fold/permissions92.js','tests/test_permissions92.py','docs/PERMISSIONS92.md',
              'src/fold/layers93.py','src/fold/layers93.js','tests/test_layers93.py','docs/LAYERS93.md',
              'src/fold/sharing94.py','src/fold/sharing94.js','tests/test_sharing94.py','docs/SHARING94.md',
              'src/fold/collab95.py','src/fold/collab95.js','tests/test_collab95.py','docs/COLLAB95.md',
              'src/fold/project96.py','src/fold/checks96.py','src/fold/project96.js','tests/test_project96.py','tests/test_bundle98.py','src/fold/context99.py','src/fold/git99.py','tests/test_context99.py','docs/PROJECT99.md','src/fold/bundle98.py','docs/PROJECT96.md',
              'docs/DELIVERY50.md',
              'docs/GENERAL49.md','src/fold/general49.py','tests/test_general49.py','docs/MEMORY48.md','src/fold/memory48.py','tests/test_memory48.py',
              'scripts/check_core48.py','scripts/recall48.py',
              'docs/PANELS47.md','tests/test_panels47.py','src/fold/panels47.py',
              'docs/SCENE46.md','tests/test_stage46.py','src/fold/ReadFrame46.cs','src/fold/readframe46.py','src/fold/scene46.py',
              'scripts/mac_release.py','tests/test_stage37.py','tests/test_mac_release37.py','docs/MAC_BUILD.md'}
    required.update({SCREENSHOT,'docs/assets/fold.svg','docs/EVALUATION.md','docs/EXAMPLES.md',
                     'docs/ROADMAP.md','tests/test_community35.py'})
    required.update({'src/fold/document_records.py','src/fold/text_policy.py',
                     'tests/test_document_records.py','tests/test_record_execution.py','tests/test_paths36.py'})
    required.update({'src/fold/language33.py','src/fold/conditional_policy.py',
                     'tests/test_conditional_policy.py','tests/test_conditional_scope.py'})
    require(required.issubset(names),'Missing required source')
    for name in names:
        name_check(name)
        path=ROOT
        for part in PurePosixPath(name).parts:
            path=path/part
            st=path.lstat()
            require(not path.is_symlink() and not getattr(st,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,'Linked path '+name)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=2000000,'Unexpected file '+name)
        data=path.read_bytes()
        content_check(name,data)
        yield name,data
def check_repo(names):
    if (ROOT/'.git').exists():
        import subprocess
        files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT)
        listed={f.decode('utf8') for f in files.split(b'\0') if f}
        require(listed==set(names),'Review Git paths in release-files.txt: '+str(sorted(listed.symmetric_difference(names))[:6]))
    for md in (ROOT/x for x in names if x.endswith('.md')):
        for target in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf8')):
            if target.startswith(('https://','http://','#')):continue
            path=(md.parent/target.split('#')[0]).resolve()
            require(path.is_relative_to(ROOT) and path.relative_to(ROOT).as_posix() in names,'Missing document link '+md.name+' '+target)
def source_name(files):
    return 'Fold-'+release_version(files)+'-source.zip'
def bundle(files,directory):
    directory=Path(directory).resolve()
    require(not directory.is_relative_to(ROOT),'Choose an output folder outside this repository')
    # The archive writer is also used with small non-application reproducibility fixtures.
    dest=directory/source_name(files if any(n.startswith('src/fold/') for n in files) else None)
    directory.mkdir(exist_ok=True,parents=True)
    digest=dest.with_suffix('.sha256')
    require(not dest.exists() and not digest.exists(),'Use a fresh output folder')
    with zipfile.ZipFile(dest,'x') as z:
        for name,data in files.items():
            info=zipfile.ZipInfo('Fold-OSS/'+name,(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(dest) as z:
        require(z.testzip() is None and len(z.namelist())==len(files),'Archive check failed')
        for name,data in files.items():require(z.read('Fold-OSS/'+name)==data,'Archive mismatch '+name)
    sha=hashlib.sha256(dest.read_bytes()).hexdigest()
    with digest.open('x',encoding='utf8',newline='\n') as f:f.write(sha+'  '+dest.name+'\n')
    return sha
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    files=dict(reviewed())
    check_repo(files)
    print('Reviewed',len(files),'source files for',source_name(files))
    if args.out:print('Source SHA-256',bundle(files,args.out))
if __name__=='__main__':main()
