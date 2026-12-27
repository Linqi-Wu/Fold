"""Verified, bounded recovery for reviewed manual and natural-language compositions."""
import errno,io,secrets,sqlite3,subprocess,time,zipfile
import qwen
from agent import require
from planning import completion
from orchestration import Conductor,browser,QUOTES
from pipeline import digest,materialize,pack,OfficeUnavailable,TYPES,SHEET,REPORT,PACK
from web_tools import BrowserUnavailable,local_page
from recovery_memory import Ledger,APPS,STAGES,ACTIONS,CAUSES,diagnose,entry
import re

PROMPT='''你是本机故障诊断器。只看故障类别和已核准的候选处置。只能返回 JSON {"action":"候选代码或 halt"}。
浏览器未启动且已允许备用浏览器时选 switch。Office 未完成生成且允许独立核验的本地库时选 local。
压缩临时失败且输入已校验时选 repeat。无法确定时选 halt。不要编造文件、应用或操作。'''

class Occupied(ValueError):pass
class Stopped(ValueError):pass
class RetryExhausted(ValueError):pass

def transient(e):
    return isinstance(e,(TimeoutError,BlockingIOError)) or (isinstance(e,OSError) and
           (e.errno in (errno.EAGAIN,errno.EBUSY,errno.EINTR,errno.ETIMEDOUT) or getattr(e,'winerror',0) in (32,33)))

def check_archive(blob,files):
    import json
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        require(len(z.infolist())==3 and set(z.namelist())=={SHEET,REPORT,'SHA256.json'} and not z.testzip(),'归档结果不一致')
        checks={name:digest(files[name]) for name in (SHEET,REPORT)}
        require(json.loads(z.read('SHA256.json'))==checks and
                all(z.read(k)==files[k] for k in checks),'归档内容与已核验文件不一致')

class RecoveryConductor(Conductor):
    def __init__(self,root,db,secondary=False):
        self.ledger=Ledger(db)
        super().__init__(root,db,secondary)
    def reset(self):
        super().reset()
        self.observations={}
        self.repairs=[]
        self.seals={}
        self.stage='plan'
        self.allow_switch=False
        self.data.update(diagnostics=[])
    def view(self):
        return {**super().view(),'recovery':self.ledger.view()}
    def trace(self,stage,cause,action,outcome='pending',via='规则'):
        item=entry(stage,cause,action,outcome,via)
        self.data['diagnostics'].append(item)
        if outcome in ('pending','ask'):self.repairs.append((stage,cause,action,via,item))
        else:self.record(stage,cause,action,outcome,via)
        self.data['events'].append(f"{item['stage']} · {item['cause']} · {item['action']}")
        return item
    def record(self,*args):
        try:self.ledger.event(*args)
        except sqlite3.Error:self.data['events'].append('经验记录暂不可用')
    def conclude(self,status):
        for stage,cause,action,via,item in self.repairs:
            result='approved' if status=='ok' and action in ('rename','resume') else status
            item['status']=entry(stage,cause,action,result,via)['status']
            self.record(stage,cause,action,result,via)
        self.repairs=[]
        if status=='ok' and self.data['state']=='done':
            try:self.ledger.commit(self.observations)
            except sqlite3.Error:self.data['events'].append('交付成功，本次未更新经验')
        self.observations={}
    def guard(self):
        self.live()
        require(not self.deadline or time.monotonic()<self.deadline,'授权过期，请重新编排')
    def decide(self,cause,action):
        self.guard()
        evidence=dict(步骤=STAGES[self.stage],故障=CAUSES[cause],可用处置={action:ACTIONS[action],'halt':ACTIONS['halt']})
        if action=='repeat':
            self.verify()
            require(self.stage=='zip' and set(self.cache)=={SHEET,REPORT},'归档输入核验不一致')
            evidence['已核验条件']='两份输入文档都已独立回读，尚未发布，这是首次压缩失败，允许仅重试一次压缩'
        self.note('规划模型正在核对'+STAGES[self.stage]+'故障和允许的处置')
        try:
            choice=completion(PROMPT,evidence,120,True)
        except Exception:choice=None
        self.guard()
        if choice!={'action':action}:
            self.trace(self.stage,cause,'halt','blocked')
            raise Stopped('没有取得有效的恢复决策，本次已停止')
        self.trace(self.stage,cause,action,via='Qwen4' if qwen.profile['mode']=='builtin' else '规划模型')
        self.progress()
    def plan(self,goal):
        super().plan(goal)
        self.data['switchable']=not (self.origin or self.intent['route'] or self.data['only'] or
            browser(re.sub(QUOTES,'',goal))) and any(s.lower().endswith(('.html','.htm')) for s in self.intent['files'])
    def authorize(self,m):
        flag=m.get('allowSwitch',False)
        require(type(flag)==bool and (not flag or (self.data.get('switchable') and
            not m.get('source',self.data['source']).lower().endswith('.xlsx'))),'切换浏览器超出授权范围')
        self.allow_switch=flag
        self.stage='source'
        super().authorize(m)
    def start_browser(self,loader,source,link,channel):
        return super().read_web(loader,source,link,channel)
    def read_web(self,loader,source,link,channel):
        self.stage='browser'
        # Pin the approved landing page before starting a browser. Never replay a click.
        before=digest(local_page(self.root,source)[1].encode())
        try:return self.start_browser(loader,source,link,channel)
        except BrowserUnavailable:
            if not self.allow_switch or self.origin or not self.data.get('switchable'):
                self.trace('browser','browser_offline','halt','blocked')
                raise Stopped('浏览器尚未启动，本次未授权其他浏览器') from None
        self.decide('browser_offline','switch')
        self.guard()
        require(before==digest(local_page(self.root,source)[1].encode()),'来源网页已变化')
        alt='msedge' if channel=='chrome' else 'chrome'
        self.note('改用 '+TYPES[alt]+'，仍只读取原来源及原链接')
        self.guard()
        self.intent['app']=alt
        self.data.update(channel=alt,engine=TYPES[alt])
        self.data['planSteps'][0]=TYPES[alt]+' 读取明细'
        try:
            page=self.start_browser(loader,source,link,alt)
        except BrowserUnavailable:
            self.trace('browser','browser_offline','halt','blocked')
            raise Stopped('备用浏览器也未能启动，已停止') from None
        require(before==digest(local_page(self.root,source)[1].encode()),'来源网页已变化')
        return page
    def read_metrics(self,k,signature,title):
        self.stage='window'
        self.guard()
        # Once dispatched a navigation step is never re-issued by this recovery layer.
        return super().read_metrics(k,signature,title)
    def target(self,name):
        try:return super().target(name)
        except ValueError as e:
            if '目录名已占用' in str(e):raise Occupied('目标目录已被占用') from None
            raise
    def validate_snapshot(self):
        self.guard()
        self.check(self.recipe)
        if self.origin:require(self.load(self.origin)==self.recipe,'组合已变化，请重新授权')
        self.verify_sources()
        require(set(self.cache)==set(self.seals) and all(digest(v)==self.seals[k] for k,v in self.cache.items()),
                '缓存校验不一致，本次已停止')
    def verify(self):
        self.validate_snapshot()
        return self.target(self.data['dest'])
    def native_document(self,kind):
        return materialize(kind,self.spec,strict_native=True)
    def local_document(self,kind):
        return materialize(kind,self.spec,force_library=True)
    def generate(self,kind):
        self.stage=kind
        self.verify()
        policy=self.ledger.policy(kind)
        native,lib=APPS[kind]
        if policy['mode']=='learned':
            self.trace(kind,'learned','reuse',via='经验')
            self.note('使用已验证方法 '+lib)
            self.verify()
            data,info=self.local_document(kind)
            route='reuse'
        else:
            if policy['mode']=='probe':
                self.trace(kind,'probe','probe',via='经验')
                self.note('重新核验原生 '+native)
            self.verify()
            try:
                data,info=self.native_document(kind)
                route='native'
            except (OfficeUnavailable,subprocess.TimeoutExpired,TimeoutError) as exc:
                cause=('busy' if str(exc)=='busy' else 'unavailable') if isinstance(exc,OfficeUnavailable) else 'timeout'
                if cause=='busy':self.trace(kind,cause,'local')
                else:self.decide(cause,'local')
                self.verify()
                data,info=self.local_document(kind)
                route='busy' if cause=='busy' else 'fallback'
                info['reason']=CAUSES[cause]
        require(info.get('engine')==(native if route=='native' else lib) and data,'文档生成方式与回读结果不一致')
        self.observations[kind]=(policy['generation'],route)
        self.seals[SHEET if kind=='xlsx' else REPORT]=digest(data)
        return data,info
    def compress(self):
        return pack(self.cache)
    def archive(self):
        self.stage='zip'
        self.verify()
        try:blob=self.compress()
        except OSError as exc:
            if not transient(exc):raise
            self.decide('timeout' if isinstance(exc,TimeoutError) else 'temporary','repeat')
            self.verify()
            try:blob=self.compress()
            except OSError as second:
                if transient(second):
                    stage,cause,action,via,item=self.repairs.pop()
                    item['status']='未恢复'
                    self.record(stage,cause,action,'failed',via)
                    raise RetryExhausted('压缩重试后仍未完成') from None
                raise
        try:check_archive(blob,self.cache)
        except (zipfile.BadZipFile,KeyError,TypeError,ValueError) as exc:
            raise ValueError('归档结果核验不一致') from exc
        self.seals[PACK]=digest(blob)
        return blob
    def publish(self):
        self.stage='publish'
        self.verify()
        try:super().publish()
        except FileExistsError:
            self.target(self.data['dest'])
            raise
    def pause_with_files(self,exc):
        self.validate_snapshot()
        if isinstance(exc,Occupied):
            original=self.data['dest']
            for n in range(2,12):
                alternative=original[:40].strip()+'-'+str(n)
                try:self.target(alternative)
                except Occupied:continue
                break
            else:raise ValueError('目标目录已被占用，请重新编排')
            self.trace('publish','occupied','rename','ask')
            self.data.update(state='rename17',alternative=alternative)
        else:
            self.verify()
            self.trace(self.stage,'temporary','resume','ask')
            self.data.update(state='preview')
        self.data.update(ticket=secrets.token_urlsafe(20),kept=list(self.cache))
        self.data['events'].append('不延长原确认时限，已核验的文件留在内存中')
    def write_failure(self,exc):
        if isinstance(exc,(Occupied,RetryExhausted)) or (self.stage=='publish' and transient(exc)):
            try:
                self.pause_with_files(exc)
                return
            except Exception as underlying:exc=underlying
        self.data.update(state='failed',ticket='')
        self.cache.clear();self.seals.clear()
        raise exc
    def rename(self,m):
        self.consume(m,'rename17')
        self.validate_snapshot()
        name=self.data['alternative']
        require(name==m.get('dest'),'目录不在本次确认范围，已停止')
        self.target(name)
        if self.repairs and self.repairs[-1][2]=='rename':
            self.repairs[-1][-1]['status']='已确认'
        self.data.update(dest=name,state='preview',ticket=secrets.token_urlsafe(20))
        self.data['events'].append('已选择新目录，仍需确认本次新建')
    def act(self,m):
        cmd=m.get('cmd')
        if cmd=='policy17':
            self.ledger.setting(m.get('kind'),m.get('active'))
            return
        if self.data['state']=='rename17':
            require(cmd in ('rename17','clear'),'请先处理目录冲突或取消本次任务')
        if self.data['state']=='preview' and cmd in ('sample','read','plan16'):
            raise ValueError('请先确认或取消当前预览')
        if cmd=='clear':self.conclude('cancel')
        # A forged or stale request must neither consume another challenge nor
        # mark an earlier successful action as failed.
        expected={'write':'preview','rename17':'rename17','authorize16':'plan16','columns16':'columns16'}
        if cmd in expected:
            require(self.data['state']==expected[cmd] and self.data['ticket'] and
                self.data['ticket']==m.get('ticket'),'确认已失效')
        if cmd=='write':self.stage='approval'
        try:
            if cmd=='rename17':self.rename(m)
            else:super().act(m)
        except Exception as exc:
            if cmd not in ('read','plan16','authorize16','columns16','write','rename17') or self.data['state']=='done':raise
            if self.data.get('ticket') and self.data['state'] in ('plan16','preview','columns16','rename17'):raise
            if not isinstance(exc,Stopped):
                cause,action=diagnose(self.stage,exc)
                self.trace(self.stage,cause,action,'blocked')
            self.conclude('failed')
            self.data.update(state='failed',ticket='')
            self.cache.clear();self.seals.clear();self.grid=None
            if isinstance(exc,ValueError):raise
            raise ValueError('执行中断，已停止。请查看故障诊断') from exc
        if cmd in ('write','authorize16','columns16') and self.data['state'] in ('done','answer16'):
            self.conclude('ok')
