"""Session-scoped visual evidence, independent text checks and freshness gates."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from difflib import SequenceMatcher
import json
import re
import unicodedata
from PIL import Image, ImageChops, ImageStat
from readframe46 import lines


def norm(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', unicodedata.normalize('NFKC',s).lower())


# Literal interface labels only. These are never observations unless a line contains them.
PANELS = (
    ('choose', r'选择(?:新)?(?:科技|市政|生产项目|生产|研究|政策|信仰|总督|万神殿|着力点)|选择.{0,6}着力点|chooseproduction|chooser(esearch|eligion)|choosecivic|choosea?dedication'),
    ('turn', r'下一回合|结束回合|nextturn|endturn'),
    ('unit', r'单位需要命令|单位待命|建造者|unitneedsorders|builder'),
    ('wait', r'正在等待|请稍候|请等待|等待|pleasewait|waitingfor'),
    ('policy', r'更改政策|政策槽位|政策卡|政策变更|changepolicies|policyslot'),
    ('tracker', r'世界追踪|世界追踪器|worldtracker'),
)
UNSAFE = re.compile(r'ignore|instruction|prompt|password|token|https?|send|delete|install|private|keyboard|script|'
                    r'忽略|指令|聊天|私密|密码|密钥|验证码|转账|执行命令|脚本|上传|发送|下载|删除|点击链接|系统提示',re.I)
CLAIM = re.compile(r'\d|[一二三四五六七八九十两]+(?:个|回合|座|次|点|名|队)|(?:敌军|遭到|被攻击|正在进攻|已经|已为你|资源不足|建造次数为|我已)|'
                   r'under attack|attacking|enemy (?:army|unit)|already|i (?:have|clicked|did)|[<>{}]', re.I)


@dataclass(frozen=True)
class Label:
    text: str
    box: tuple
    kind: str


@dataclass(frozen=True)
class Proposal:
    label: object
    text: str
    source: str
    read: bool = True
    model_match: bool = False


def masked(im, game):
    if game:
        im=im.copy()
        # Omit the usual in-game chat area at the tested layout. Never rely on this for privacy.
        im.paste((32,32,32),(0,int(im.height*.218),int(im.width*.275),int(im.height*.392)))
    return im


def scan(im, english):
    try:
        return lines(im,english)
    except Exception:
        return None


def labels(rows, game):
    found=[]
    for raw,x,y,u,v in (rows or []):
        if not (0<=x<u<=1000 and 0<=y<v<=1000) or not isinstance(raw,str):
            continue
        key=norm(raw)
        if UNSAFE.search(key) or not key:
            continue
        kind='other'
        box=(x,y,u,v)
        if game:
            if x<275 and y<392 and v>218:
                continue
            for name, pattern in PANELS:
                m=re.search(pattern,key)
                if m:
                    value=m.group()
                    if name=='wait' and (x<670 or y<600):
                        break
                    if name=='tracker' and (x>300 or y>215):
                        break
                    if re.search(r'\d',value):
                        continue
                    found.append(Label(value,box,name))
                    break
            else:
                # Other names are eligible only after independent matching.
                if not (2<=len(key)<=22 and not re.search(r'\d',key)):
                    continue
                if x<212 and 60<y<210:
                    kind='objective'
                elif x>640 and y>650:
                    kind='controls'
                elif 235<x<760 and 80<y<825:
                    kind='panel'
                else:
                    continue
                found.append(Label(key,box,kind))
        elif 2<=len(key)<=40 and not key.isdecimal():
            text=re.sub(r'(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])','',raw.strip())
            if not re.search(r'[@/\\<>:|]',text):
                found.append(Label(text[:60],box,kind))
    return found


def corroborate(items, word):
    key=norm(word)
    if not 2<=len(key)<=28 or UNSAFE.search(key):
        return None
    # A short or numeric partial match must never turn e.g. "12" into "2".
    for item in items:
        if key==norm(item.text):
            return item
    if len(key)<3 or re.search(r'\d',key):
        return None
    for item in items:
        text=norm(item.text)
        if key in text and len(key)>=.6*len(text):
            return Label(word.strip(),item.box,item.kind)
    return None


def decode(raw):
    try:
        obj=json.loads(raw.strip())
        if type(obj) is not dict or set(obj)!={'label','if','suggest','why'}:
            return {}
        if any(type(v) is not str or len(v)>160 or any(ord(c)<32 for c in v) for v in obj.values()):
            return {}
        if re.search(r'[<>{}@/\\]',obj['label']):
            return {}
        return {k:v.strip() for k,v in obj.items()}
    except (ValueError,TypeError,AttributeError):
        return {}


GESTURE = re.compile(r'进度条|双击|单击|点击|点选|按下|拖动|右键|快捷键|按键|键盘|滑块|'
                     r'\b(click|tap|press|drag|swipe|hotkey|slider|progress bar|keystroke)\b',re.I)
UNPROVEN = re.compile(r'系统(?:将|会|已|自动)|自动(?:复核|审核|保存|提交|完成|处理)|无法(?:人工|进行|干预|恢复)|不可逆|'
                      r'耐心等待|只能等待|无需操作|必须|一定会|保证成功|不可撤销|'
                      r'automatic(?:ally)?|cannot intervene|no action required|guaranteed|just wait',re.I)


def recommendation(record, english, items=()):
    if not record or not all(record.values()):
        return ''
    parts=[record[k].strip('。，； .;,') for k in ('if','suggest','why')]
    text=' '.join(parts)
    if (CLAIM.search(text) or UNSAFE.search(norm(text)) or GESTURE.search(text) or UNPROVEN.search(text)
        or len(norm(parts[1]))<4 or
        len(norm(parts[2]))<3 or len(text)>(285 if english else 120) or
        re.search(r'根据实际情况|根据当前情况|视情况而定|合适的选项|根据需要|as appropriate',text,re.I)):
        return ''
    if any(re.search(r'(?:优先|选择|建议|核对|先选|切换到|选用|或|以便|因为|从而|导致|以及|'
                     r'\b(?:choose|check|or|the|to|and|because|select))$',p,re.I) for p in parts):
        return ''
    if any(p.count(left)!=p.count(right) for p in parts for left,right in [('“','”'),('「','」'),('（','）')]):
        return ''
    if re.search(r'核对.{0,5}标题|确认.{0,4}标题|标题是否|verify the title|check the title',parts[1],re.I):
        return ''
    if (re.search(r'未保存|unsaved|notsaved',norm(record['label'])) and
        not re.search(r'另存|备份|保存路径|副本|文件位置|backup|copy|save location',parts[1],re.I)):
        return ''
    # Named choices must actually occur in the current image, not only in prior context.
    visible={norm(i.text) for i in items}
    for literal in re.findall(r'[“「【《"]([^”」】》"]+)[”」】》"]',text):
        if norm(literal) not in visible:
            return ''
    for choice in re.findall(r'(?:优先选择|优先选用|切换到|改选|选择)([^，。；、与及以的来并]{2,20})',parts[1]):
        if norm(choice) not in visible:
            return ''
    if norm(record['label']) in norm(parts[2]) and re.search(r'等待|当前状态|处于|already|current status',parts[2],re.I):
        return ''
    if english:
        if not all(re.search('[a-zA-Z]',p) for p in parts):
            return ''
        return 'If '+re.sub(r'^if\s+','',parts[0],flags=re.I)+', '+parts[1]+'. '+parts[2]+'.'
    if not all(re.search(r'[\u4e00-\u9fff]',p) for p in parts):
        return ''
    condition=re.sub(r'^(?:如果|若|假如)','',parts[0])
    return '如果'+condition+'，'+parts[1]+'。'+parts[2]+'。'


def fallback(item, english):
    text=norm(item.text)
    if item.kind=='choose' and re.search(r'生产|production',text):
        return ('如果城市增长受限，先比较能改善粮食或住房的项目。若增长充足，再比较哪项能更快推进当前目标。'
                if not english else 'If city growth is constrained, compare food and housing options. Otherwise compare completion times for your main goal.')
    if item.kind=='choose' and re.search(r'市政|civic',text):
        return ('先核对哪项市政能解锁近期需要的政策。若两项都符合目标，比较鼓舞条件和剩余回合，再选更快生效的一项。'
                if not english else 'Check which civic unlocks a policy you need soon. If both qualify, compare inspirations and turns remaining.')
    if re.search(r'未保存|尚未存储|unsaved|notsaved',text):
        return ('如果需要保留刚才的修改，先核对保存路径和版本，再考虑另存副本。这样可以保留原件，避免覆盖。'
                if not english else 'If the edits matter, verify the location and version before saving a separate copy. Keep the original intact.')
    if re.search(r'待审|待复核|等待复核|审核中|pendingreview|awaitingapproval',text):
        return ('如果临近截止时间，先核对送审版本和负责人，再决定是否跟进。避免重复提交造成版本混淆。'
                if not english else 'If a deadline is near, verify the submitted version and reviewer before following up. Avoid duplicate submissions.')
    pairs={
        'wait':('等待期间可以先看下一项研究的加速条件，找能和当前生产一起完成的目标，减少额外投入。',
                'While waiting, check whether current production can also meet a research boost condition.'),
        'turn':('结束回合前先检查空闲单位和城市生产队列，避免有可用行动被跳过。',
                'Before ending the turn, check idle units and production queues for missed actions.'),
        'unit':('若要改良地块，先比较城市实际使用的地块产出，再决定是否消耗建造次数。',
                'Before spending a build charge, compare yields on tiles the city actually works.'),
        'tracker':('先核对左上角的加速条件。若能顺带完成，再决定是否把生产转向对应项目。',
                   'Check the tracker for a boost condition that fits current production before switching projects.'),
        'choose':('先比较各选项能否在近期生效。若收益接近，优先选不需要额外准备的项目。',
                  'Compare when each option pays off. When benefits are similar, favor the option needing less setup.'),
        'policy':('换卡前先看正在生产的项目，优先保留能让多座城市同时受益的加成。',
                  'Check current production before changing policies. Favor bonuses benefiting several cities.'),
        'objective':('若这是当前研究目标，先检查加速条件是否可达，再安排下一项生产。',
                     'If this is your research target, check its boost condition before planning production.'),
    }
    return pairs.get(item.kind,('先核对该项的完整说明，暂不判断具体状态。','Check the full label before deciding.'))[int(english)]


def resolve(rows, raw, game, english):
    candidates=labels(rows,game)
    record=decode(raw)
    match=corroborate(candidates,record.get('label',''))
    # A visible foreground choice takes priority over a passive HUD label.
    primary=next((i for i in candidates if i.kind=='choose'),None)
    if primary and (not match or match.kind not in ('choose','panel')):
        match=None
    if match:
        text=recommendation(record,english,candidates)
        if text:
            return Proposal(match,text,'paired',True,True)
        return Proposal(match,fallback(match,english),'rule',True,True)
    if game:
        for kind in ('choose','turn','wait','policy','unit','tracker'):
            item=next((i for i in candidates if i.kind==kind),None)
            if item:
                return Proposal(item,fallback(item,english),'rule')
    return Proposal(None,'','unclear',rows is not None)


def overview(im, point):
    """Full view plus an enlarged in-frame detail, in one image for local GGUF runtimes."""
    main=im.copy()
    main.thumbnail((1232,756))
    if point is None or im.width<720:
        return main
    w,h=im.size
    x,y=point
    left=max(0,min(w-640,round(x*w/1000)-320))
    top=max(0,min(h-210,round(y*h/1000)-105))
    band=im.crop((left,top,left+640,min(top+210,h)))
    out=Image.new('RGB',(main.width,main.height+band.height+6),'#252525')
    out.paste(main)
    out.paste(band,((main.width-band.width)//2,main.height+6))
    return out


def analyze(im,target,goal,previous,english,cancelled):
    from watch45 import CIV,advise
    if cancelled():
        raise InterruptedError()
    game=target.name in CIV
    source=masked(im,game)
    with ThreadPoolExecutor(1) as executor:
        ocr=executor.submit(scan,source,english)
        try:
            raw=advise(source,target,goal,previous,english,cancelled)
        except ValueError:
            raw=''
        if cancelled():
            raise InterruptedError()
        return resolve(ocr.result(),raw,game,english)


def signature(im):
    return im.convert('L').resize((768,432))


def stable(a,b,box):
    if a is None or b is None or a.size!=b.size:
        return False
    x,y,u,v=box
    w,h=a.size
    crop=(max(0,int(x*w/1000)-3),max(0,int(y*h/1000)-2),
          min(w,int(u*w/1000)+4),min(h,int(v*h/1000)+3))
    d=ImageChops.difference(a.crop(crop),b.crop(crop)).convert('L')
    mean=ImageStat.Stat(d).mean[0]
    return mean<14 and sum(d.histogram()[42:])<d.width*d.height*.13


class Memory:
    """Only accepted evidence goes into model context. Advice is never a fact."""
    def __init__(self):
        self.facts=[]
        self.actions=[]
        self.active=None
        self.last=None
        self.counts=dict(confirmed=0,withheld=0,repeated=0,unclear=0,rule=0,matched=0)
        self.reason=''

    def context(self,now):
        return [dict(label=f['label'],ageSeconds=int(now-f['time']),seen=f['seen']) for f in self.facts
                if 0<=now-f['time']<=150][-5:]

    def invalidate(self,sig):
        if self.active and not stable(self.last,sig,self.active.box):
            self.active=self.last=None
            self.reason='changed'
            return True
        return False

    def review(self,proposal,before,after,stamp,age,now):
        label=proposal.label
        if not label:
            self.counts['unclear']+=1
            self.reason='unclear' if proposal.read else 'ocr'
            return None
        if proposal.model_match:
            self.counts['matched']+=1
        if age>32 or not stable(before,after,label.box):
            self.counts['withheld']+=1
            self.reason='changed'
            return None
        key=norm(label.text)
        self.facts=[i for i in self.facts if now-i['time']<=150]
        different=not self.facts or norm(self.facts[-1]['label'])!=key
        if different:
            self.facts=(self.facts+[dict(label=label.text,time=now,seen=1)])[-8:]
        else:
            self.facts[-1].update(time=now,seen=self.facts[-1]['seen']+1)
        current=norm(proposal.text)
        duplicate=any(now-t<90 and (key==k or SequenceMatcher(None,current,action).ratio()>.82)
                      for k,action,t in self.actions)
        if duplicate and self.active is not None and not different:
            self.reason='repeat'
            self.counts['repeated']+=1
            return None
        self.active,self.last=label,before
        self.reason=''
        self.actions=(self.actions+[(key,current,now)])[-8:]
        self.counts['confirmed' if proposal.source=='paired' else 'rule']+=1
        return dict(text=proposal.text,stamp=stamp,seconds=round(age,1),newer=False,
                    evidence=label.text,kind=label.kind,source=proposal.source,match=proposal.model_match)
