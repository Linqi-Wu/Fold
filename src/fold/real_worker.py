"""Single-use STA worker for the dedicated test folder only."""
import sys,json,random,traceback,re
from pathlib import Path
from real_bench import RUN,PORT,WORKER_LIMIT,SUITE,validate,cases,qwen

def main(key):
    folder=Path.cwd()
    if key not in WORKER_LIMIT or folder.name!=key or folder.parent.name!='suite':return 2
    name=folder.parents[1].name
    allowed=re.fullmatch(r'(stage|probe|replay)13-\d{8}-\d{6}',name) or (
        key=='folder' and re.fullmatch(r'stage34-\d{8}-\d{6}',name))
    if folder.parents[2]!=RUN or not allowed:return 2
    for path in [RUN,folder.parents[1],folder.parent,folder]:validate(path)
    if any(folder.iterdir()):return 2
    from model_config import role_spec,endpoint
    from holo import vision
    url,session,seed,planner,visual=json.loads(sys.stdin.buffer.read(16384))
    planner=role_spec('planner',planner)
    if endpoint(url)!=url+'/v1':return 2
    if planner['mode']=='builtin' and url not in ('http://127.0.0.1:8080',f'http://127.0.0.1:{PORT}'):return 2
    if planner['mode']=='api' and planner['url']!=url+'/v1':return 2
    qwen.configure(planner)
    vision.configure(role_spec('vision',visual))
    qwen.BASE,qwen.local_session=url,session
    evidence={}
    runner=next(x[-1] for x in SUITE if x[0]==key)
    try:detail=runner(folder,random.Random(seed),evidence);status='pass'
    except cases.Skip as exc:status='skip';detail=str(exc)
    except Exception as exc:
        status='fail'
        detail=str(exc)[:120] if isinstance(exc,ValueError) else type(exc).__name__+' · 请检查独立日志'
        with (folder/'worker-error.txt').open('x',encoding='utf8') as f:traceback.print_exc(file=f)
    print(json.dumps(dict(evidence=evidence,status=status,detail=detail),ensure_ascii=True))
    return 0

if __name__=='__main__':sys.exit(main(sys.argv[1]))
