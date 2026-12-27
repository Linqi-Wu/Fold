"""Non-executable, reviewed UIA skills. No screenshots, coordinates, values or permissions."""
import hashlib,json,re
from agent import require
from journal import now
from action_engine import allowed
from visual_pilot import safe,NAV
from planning import completion

READ=('read','metric','caption')
INTENT='''只返回 JSON 对象 {"mode":"read","fields":["字段原名"]}。用户要查找并摘读同页 1 至 3 个数值或短文字字段时用 read。
如果仅要求选中或切换到单个页面，则用 navigate 并在 fields 给一个最终页面原名。
名称必须从用户原句按顺序原样抄写，不含引号、字段、的数值等修饰词。不要加入中间路径。
要求输入、编辑、按钮操作、隐私信息、外部通信、不确定的目标一律返回 {}。'''
EXCLUDE=re.compile(r'输入|写入|填写|勾选|按钮|切换账号|转账|打印|格式化|剪贴板|启动|共享|粘贴|身份证|银行卡|数量改|导入|导出|修改|创建|新建|忽略|指令|密保|账号|口令|私钥|账户|手机号|email|password|ignore|instruction|private|account|logout|login|install|signout|click|button|create|paste|print|edit\b|write\b',re.I)

def label(s):
    return safe(s) and allowed(s) and not EXCLUDE.search(s) and bool(re.search(r'[^\W\d_]',s))

def goal_check(mode,fields):
    require(mode in ('read','navigate') and type(fields)==list and 1<=len(fields)<=(3 if mode=='read' else 1)
            and all(label(x) for x in fields) and len(set(fields))==len(fields),'需提供 1 至 3 个唯一字段名，或一个页面名称')

def parse_goal(goal):
    require(allowed(goal,220) and not EXCLUDE.search(goal),'仅支持查找、读取和导航，请避开敏感信息和编辑操作')
    ans=completion(INTENT,dict(请求=goal),190,True)
    require(type(ans)==dict and set(ans)=={'mode','fields'},'请写明要读取的字段或要选中的页面')
    mode,fields=ans['mode'],ans['fields']
    goal_check(mode,fields)
    pos=0
    for name in fields:
        i=goal.find(name,pos)
        require(i>=0,'目标与原文不符，请使用完整控件名称')
        pos=i+len(name)
    quoted=re.findall(r'[“「"]([^“”「」"]+)[”」"]',goal)
    require(not quoted or quoted==fields,'请只用引号标注所有最终目标，并核对顺序')
    return mode,fields

def signature(items):
    # Ignore pixels, runtime IDs, item order and changing values. Bind selected navigation and field labels.
    rows=sorted((i['op'],i['name'],bool(i['active']),bool(i['enabled'])) for i in items
                if i['op'] in (*NAV,*READ) and label(i['name']))
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()

def validate_spec(s):
    require(type(s)==dict and set(s)=={'version','identity','mode','fields','start','path'} and
        type(s['version'])==int and s['version']==1,'技能格式不支持')
    goal_check(s['mode'],s['fields'])
    digest=lambda x:type(x)==str and re.fullmatch('[0-9a-f]{64}',x)
    require(digest(s['identity']) and digest(s['start']) and type(s['path'])==list and len(s['path'])<=8,'技能范围或步数无效')
    states={s['start']}
    for row in s['path']:
        require(type(row)==dict and set(row)=={'op','name','after'} and type(row['op'])==str and
                row['op'] in NAV and label(row['name']) and digest(row['after']) and row['after'] not in states,'技能包含不支持的步骤或循环')
        states.add(row['after'])
    return s

def path_names(steps):
    return [NAV[q['op']]+' · '+q['name'] for q in steps]

def key_ok(key):
    require(type(key)==int and 0<key<2**53,'无效的技能编号')

class Library:
    def __init__(self,db):
        self.db=db
        db.execute('''CREATE TABLE IF NOT EXISTS ui_skills(
         id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,app TEXT NOT NULL,spec TEXT NOT NULL,
         active INTEGER NOT NULL DEFAULT 1,stamp TEXT NOT NULL,uses INTEGER NOT NULL DEFAULT 0)''')
    def save(self,name,app,spec):
        require(label(name) and len(name)<=24,'请输入非敏感、唯一的技能名称，最长 24 字')
        validate_spec(spec)
        with self.db:
            c=self.db.execute('INSERT OR IGNORE INTO ui_skills(name,app,spec,stamp) VALUES(?,?,?,?)',
                       (name,app,json.dumps(spec,ensure_ascii=False),now()))
            require(c.rowcount==1,'已有同名技能，未覆盖')
            return c.lastrowid
    def view(self):
        out=[]
        for k,name,app,active,stamp,uses,raw in self.db.execute('SELECT id,name,app,active,stamp,uses,spec FROM ui_skills ORDER BY id DESC'):
            try:s=validate_spec(json.loads(raw))
            except (ValueError,TypeError):continue
            out.append(dict(id=k,name=name,app=app,active=bool(active),stamp=stamp,uses=uses,mode=s['mode'],
                            fields=s['fields'],path=path_names(s['path'])))
        return out
    def load(self,key,identity):
        key_ok(key)
        row=self.db.execute('SELECT spec FROM ui_skills WHERE id=? AND active=1',(key,)).fetchone()
        require(row,'技能已停用或不存在')
        spec=validate_spec(json.loads(row[0]))
        require(spec['identity']==identity,'应用身份不匹配，请连接保存技能时使用的软件')
        return spec
    def toggle(self,key,active):
        key_ok(key)
        require(type(active)==bool,'启用状态无效')
        with self.db:
            require(self.db.execute('UPDATE ui_skills SET active=? WHERE id=?',(active,key)).rowcount==1,'找不到技能')
    def used(self,key,spec):
        with self.db:
            require(self.load(key,spec['identity'])==spec,'技能已变化，请重新核对')
            self.db.execute('UPDATE ui_skills SET uses=uses+1 WHERE id=?',(key,))
