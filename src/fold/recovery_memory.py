"""Only bounded labels and counters in SQLite. No captured content, paths or permissions."""
from agent import require
from journal import now

STAGES={'plan':'规划','browser':'网页读取','window':'窗口技能','source':'来源检查','xlsx':'Excel',
        'docx':'Word','zip':'ZIP','publish':'目录交付','approval':'授权','task':'任务'}
CAUSES={
 'browser_offline':'浏览器启动失败','busy':'Office 已有实例','unavailable':'Office 原生调用不可用',
 'timeout':'调用超时','temporary':'临时读写中断','occupied':'目标目录被占用',
 'drift':'来源已变化或缺失','invalid':'数据格式或计算列不符合要求','approval':'确认已失效或范围不匹配',
 'skill':'技能或窗口状态发生变化','visual':'视觉核验未通过','scope':'操作超出范围',
 'mismatch':'结果核验失败','pause':'已请求停止','learned':'两次已验证的备用路径','probe':'复用后重新检查原生应用',
 'unknown':'未能确认故障类型','declined':'模型没有选中安全的恢复动作'}
ACTIONS={'halt':'停止，不自动重试','switch':'改用已授权的备用浏览器','local':'改用本地文档库并回读',
         'repeat':'仅重试压缩一次','rename':'请确认新的交付目录','probe':'重新尝试原生应用',
         'reuse':'优先使用验证过的本地库','replan':'重新编排并核对来源','review':'重新核对并授权',
         'fix':'核对材料或列名后重试','window':'恢复窗口起始页并重新授权','resume':'保留已核验文件，等待再次确认'}
OUTCOMES={'pending':'待核验','ok':'已验证','blocked':'已停止','ask':'等你确认','failed':'未恢复','cancel':'已取消','approved':'已确认'}
APPS={'xlsx':('Excel','openpyxl'),'docx':('Word','python-docx')}

def diagnose(stage,e):
    msg=str(e)
    if '已停止后续' in msg or '暂停' in msg:return 'pause','halt'
    if any(k in msg for k in ('目录名已占用','目标目录已被占用')):return 'occupied','replan'
    if any(k in msg for k in ('已失效','已超过','授权过期','超出授权','不在编排范围','确认已过期')):return 'approval','review'
    if any(k in msg for k in ('内容核验','回读','不一致','工作簿生成的报告','文件校验','缓存校验')):return 'mismatch','halt'
    if any(k in msg for k in ('禁止','超出安全','拒绝链接','硬链接','路径','不能自动','不允许','目录不符')):return 'scope','halt'
    if any(k in msg for k in ('技能','窗口状态','窗口标题','起始','身份','窗口发生','窗口不','组合已')):return 'skill','window'
    if any(k in msg for k in ('视觉','定位','图像','截图','命中')):return 'visual','window' if stage=='window' else 'replan'
    if isinstance(e,FileNotFoundError) or any(k in msg for k in ('来源','工作区内小于','找不到','不存在','网页已变化','工作簿已变化')):return 'drift','replan'
    if any(k in msg for k in ('列','表格','表头','明细','金额','公式','单元格','纯数字','工作簿','空值')):return 'invalid','fix'
    if isinstance(e,TimeoutError):return 'timeout','halt'
    return 'unknown','halt'

def entry(stage,cause,action,outcome,via):
    require(stage in STAGES and cause in CAUSES and action in ACTIONS and outcome in OUTCOMES and via in ('规则','Qwen4','规划模型','经验'),'诊断代码无效')
    return dict(stage=STAGES[stage],cause=CAUSES[cause],action=ACTIONS[action],status=OUTCOMES[outcome],via=via)

class Ledger:
    def __init__(self,db):
        self.db=db
        with db:
            db.execute('''CREATE TABLE IF NOT EXISTS repair_policy17(
              kind TEXT PRIMARY KEY, active INTEGER NOT NULL DEFAULT 1,
              evidence INTEGER NOT NULL DEFAULT 0, uses INTEGER NOT NULL DEFAULT 0,
              verified INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0,
              probes INTEGER NOT NULL DEFAULT 0, generation INTEGER NOT NULL DEFAULT 0)''')
            db.executemany('INSERT OR IGNORE INTO repair_policy17(kind) VALUES(?)',[(k,) for k in APPS])
            db.execute('''CREATE TABLE IF NOT EXISTS repair_events17(
              id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, stage TEXT NOT NULL, cause TEXT NOT NULL,
              action TEXT NOT NULL, outcome TEXT NOT NULL, via TEXT NOT NULL)''')

    def event(self,stage,cause,action,outcome,via):
        entry(stage,cause,action,outcome,via)
        with self.db:
            self.db.execute('INSERT INTO repair_events17(stamp,stage,cause,action,outcome,via) VALUES(?,?,?,?,?,?)',
                            (now(),stage,cause,action,outcome,via))

    def policy(self,kind):
        require(kind in APPS,'不支持该应用')
        active,n,uses,verified,total,probes,gen=self.db.execute(
            'SELECT active,evidence,uses,verified,total,probes,generation FROM repair_policy17 WHERE kind=?',(kind,)).fetchone()
        mode='paused' if not active else 'normal' if n<2 else 'learned' if uses<2 else 'probe'
        return dict(kind=kind,app=APPS[kind][0],library=APPS[kind][1],active=bool(active),
                    mode=mode,count=n,uses=uses,verified=verified,total=total,probes=probes,generation=gen)

    def setting(self,kind,active):
        require(type(kind)==str and kind in APPS and type(active)==bool,'无效的经验设置')
        with self.db:
            self.db.execute('UPDATE repair_policy17 SET active=?,evidence=0,uses=0,generation=generation+1 WHERE kind=?',
                             (int(active),kind))

    def commit(self,observations):
        # A validated document counts only once, and only after publication succeeds.
        with self.db:
            for kind,(generation,route) in observations.items():
                require(route in ('native','fallback','reuse','busy'),'不支持的经验')
                s=self.policy(kind)
                if generation!=s['generation'] or not s['active'] or route=='busy':continue
                probe=int(s['mode']=='probe')
                n=0 if route=='native' else min(2,s['count']+int(route=='fallback'))
                uses=min(2,s['uses']+1) if route=='reuse' else 0
                self.db.execute('''UPDATE repair_policy17 SET evidence=?,uses=?,verified=verified+?,
                      total=total+?,probes=probes+? WHERE kind=? AND generation=? AND active=1''',
                    (n,uses,int(route=='fallback'),int(route=='reuse'),probe,kind,generation))

    def view(self):
        history=[]
        for stamp,stage,cause,action,outcome,via in self.db.execute(
            'SELECT stamp,stage,cause,action,outcome,via FROM repair_events17 ORDER BY id DESC LIMIT 16'):
            try:history.append(dict(stamp=stamp,**entry(stage,cause,action,outcome,via)))
            except ValueError:continue
        return dict(policies=[self.policy(k) for k in APPS],history=history)
