"""Local llama.cpp settings and process ownership for the desktop app."""
from pathlib import Path
import sys, subprocess, time, socket, os, secrets
from model_config import CONTEXTS,DEFAULT_IDS,KEY_ENV,builtin
from deployment import HOME as HERE,STATE as RUN,ENGINE
BASE=ENGINE.parent
PORT=18081
QWEN_CONTEXT=CONTEXTS['planner']

class PrivateServer:
    """A job handle owns only the child created here. Never stop a service by port."""
    def __init__(self):
        self.job=None
        self.process=None
    def running(self):
        return self.process is not None and self.process.poll() is None
    def spawn(self,args,key,log_path):
        import win32job,win32api,win32con
        if self.job is not None or self.running():raise RuntimeError('该模型已启动')
        log_path.parent.mkdir(parents=True,exist_ok=True)
        try:
            self.job=win32job.CreateJobObject(None,'Fold.Model.'+secrets.token_hex(16))
            cls=win32job.JobObjectExtendedLimitInformation
            info=win32job.QueryInformationJobObject(self.job,cls)
            info['BasicLimitInformation']['LimitFlags']|=win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(self.job,cls,info)
            child_env={k:v for k,v in os.environ.items() if k.upper() not in KEY_ENV.values()}
            with log_path.open('ab') as log:
                self.process=subprocess.Popen(args,creationflags=subprocess.CREATE_NO_WINDOW,
                    env=dict(child_env,LLAMA_API_KEY=key),stdout=log,stderr=log,stdin=subprocess.DEVNULL)
            proc=win32api.OpenProcess(win32con.PROCESS_SET_QUOTA|win32con.PROCESS_TERMINATE,False,self.process.pid)
            try:win32job.AssignProcessToJobObject(self.job,proc)
            finally:proc.Close()
        except BaseException:
            self.close()
            raise
    def close(self):
        if self.job is not None:
            self.job.Close()
            self.job=None
        if self.running():
            try:self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait(timeout=10)
        self.process=None

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

def model_args(role,spec,port):
    original=spec['mode']=='builtin'
    conf=builtin(role) if original else spec
    # Keep the tested inference settings when the same weights are moved to a new PC.
    calibrated=original or Path(conf['file']).name.casefold()==Path(builtin(role)['file']).name.casefold()
    args=[ENGINE/'llama-server.exe','-m',Path(conf['file'])]
    if conf['projector']:args+=['--mmproj',Path(conf['projector'])]
    from pair_core import server_options
    return args+server_options(role,conf,port,calibrated)

def planner_args():
    return model_args('planner',{'mode':'builtin'},PORT)
def serve():
    RUN.mkdir(parents=True,exist_ok=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',PORT))
    args=planner_args()
    stop=RUN/'stop.request'
    born=time.time_ns()
    print('Starting local Qwen4 on 127.0.0.1:18081. Ctrl+C to stop.')
    with (RUN/'server.log').open('ab') as log:
        proc=subprocess.Popen(args,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            while proc.poll() is None:
                if stop.exists() and stop.stat().st_mtime_ns>=born:
                    break
                time.sleep(1)
            if proc.poll() not in (None,0):
                raise SystemExit('llama-server exited: '+str(proc.returncode)+' see '+str(log.name))
        except KeyboardInterrupt:
            pass
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=30)
if __name__=='__main__':
    if '--stop' in sys.argv:
        RUN.mkdir(parents=True,exist_ok=True)
        (RUN/'stop.request').touch()
    else:
        serve()
