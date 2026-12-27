'use strict'
const $ = id => document.getElementById(id)
const zh = document.documentElement.lang === 'zh'
const t = (a,b) => zh ? a : b
const labels = {
  step1:t('1　设备检测','1　Device check'),step2:t('2　准备模型','2　Prepare models'),step3:t('3　新建便笺','3　Create note'),
  apiTitle:t('连接已有本机服务','Use local APIs'),connect:t('连接并自检','Connect and test'),
  apiInfo:t('仅支持无需密钥的本机接口。仅连接你信任的服务，地址和模型名不保存。','Only trusted, keyless loopback services. Settings last for this session.'),
  pLabel:t('规划模型接口','Planner endpoint'),vLabel:t('视觉模型接口','Vision endpoint'),
  checkTitle:t('查看兼容性报告','Compatibility report'),
  checkNote:t('可手动复制以下内容反馈。报告不含便笺、路径或序列号，不会自动发送。','Copy this report manually if needed. No notes, paths, serial numbers or automatic upload.'),
  brand:t('折页','Fold'),device:t('这台 Mac','This Mac'),inspect:t('重新检测','Check again'),
  models:t('本机双模型','Local models'),planner:t('规划 · 4,096 上下文','Planner · 4,096 context'),
  vision:t('视觉 · 4,096 上下文','Vision · 4,096 context'),
  terms:t('首次下载连接 Hugging Face。可暂停续传，启动前校验完整性。','First download connects to Hugging Face. Downloads resume and are verified before launch.'),
  local:t('只在本机推理 · Mac 预览版','On-device inference · Mac preview'),
  space:t('便笺工作区','Notes workspace'),welcome:t('今天想记下什么？','What would you like to remember?'),
  hint:t('描述你想写的便笺。折页会先给出草稿，在你确认后新建文本文件。','Describe a note. Review the draft and confirm before Fold creates a new text file.'),
  draft:t('生成草稿','Draft note'),stop:t('停止并释放内存','Stop and free memory'),
  save:t('确认新建','Create file'),locate:t('检查预览','Check preview'),
  expand:t('查看完整正文','Show full text'),finder:t('在访达中显示','Show in Finder'),
  edit:t('用文本编辑打开','Open in TextEdit'),verify:t('核对文本编辑内容','Verify in TextEdit')
}
const words = {
  inspect:t('正在检查设备和引擎…','Checking device and engine…'),
  start:t('正在检查本机文件…','Checking local files…'),
  planner:t('正在加载规划模型并测试工具调用…','Loading planner and testing tool calls…'),
  vision:t('正在加载视觉模型并检查图片定位，CPU 可能需要几分钟。','Loading vision model and testing grounding. CPU inference can take a few minutes.'),
  draft:t('规划模型正在生成便笺…','The planner is drafting your note…'),
  ready:t('两个模型已通过自检，可以生成草稿。','Both checks passed. Ready to draft.'),
  locate:t('视觉模型正在定位预览卡片的黑色按钮，只读取这张卡片。','Locating the black button using only this preview card.'),
  save:t('正在新建并回读…','Creating file and checking contents…'),
  stopped:t('已停止。已下载的部分可以续传。','Stopped. Partial downloads can resume.'),
  stop:t('正在停止当前步骤…','Stopping the current step…'),
  opened:t('已请求系统打开文件。','Open request sent to macOS.'),
  matched:t('已通过辅助功能核对文本编辑中的正文。','TextEdit contents verified using Accessibility.'),
  unavailable:t('未找到内容一致的文档。请检查文本编辑中的文件。','No matching document found. Check TextEdit.'),
  failed:t('操作未完成。请检查连接、存储和本机模型后重试。','Could not finish. Check connectivity, storage and local models.'),
  exists:t('同名文件已存在，未覆盖。请换个标题生成草稿。','File already exists. Choose another title. Nothing was overwritten.'),
  changed:t('本机状态或文件发生变化，请重新检测。','Local state or file changed. Check again.'),
  ram:t('轮换模式建议至少 8 GiB 总内存和 4.50 GiB 可用内存。可关闭闲置应用后重新检测，或连接已有本机服务。','Serial mode needs 8 GiB total and 4.50 GiB available. Free memory and retry, or use existing local APIs.'),
  download:t('下载中断。请检查网络后重试，已有进度会保留。','Download interrupted. Check your connection and retry to resume.'),
  image:t('视觉结果格式异常。未新建文件，请重试。','Unexpected vision response. Nothing was created. Try again.'),
  connect:t('正在验证本机双模型接口…','Checking both local endpoints…'),
  api:t('请检查两个本机接口的地址、模型 ID、工具与图片支持。','Check both loopback URLs, model IDs, tool calls and image support.'),
  connected:t('两个本机接口已通过自检。停止时仅断开连接。','Both local services passed. Stop disconnects without closing the services.'),
  serialReady:t('两个模型自检通过。将按需轮换加载，空闲时不占用模型内存。','Both checks passed. Models load one at a time and unload between steps.'),
  disk:t('可用磁盘空间不足，需要额外保留 1 GiB。','Insufficient disk space. Keep an extra 1 GiB free.'),
  engine:t('本机引擎无法运行。Intel 需要 macOS 10.15 和 AVX2，Apple 芯片需要 macOS 11 或更高版本。','Engine unavailable. Requires Intel with AVX2 and macOS 10.15+, or Apple silicon with macOS 11+.'),
  damaged:t('模型记录或校验异常，已停止。','Model data failed validation. Stopped.'),
  probe:t('下载或双模型自检未通过，请重新检测并重试。','Download or model checks failed. Check again and retry.'),
  ax:t('可选核对需要在系统隐私设置的“辅助功能”中允许折页。','Optional verification requires Accessibility permission for Fold in System Settings.'),
  offline:t('请先启动本机模型。','Start local models first.'),
  miss:t('视觉定位未通过。没有执行操作，可重新检查预览。','Visual check failed. Nothing was created. Check the preview again.'),
  access:t('无法访问目标文档或应用。','Cannot access the document or app.'),
  goal:t('请先填写任务。','Enter a task first.')
}
Object.keys(labels).forEach(k => { $(k).textContent=labels[k] })
$('goal').placeholder=t('例如，提醒我明天上午九点开会。','Remind me about tomorrow’s 9 AM meeting.')
$('goal').setAttribute('aria-label',labels.welcome)
let busy=false, ready=false, canStart=false, ticket='', hasFile=false
let connected=false, lastSystem=null, lastError='none'
let metrics={build:37,ui:'loaded',device:'pending',models:'pending',note:'pending'}
function track(key,value) {
  metrics[key]=value
  $('report').textContent=JSON.stringify(Object.assign({},metrics,{error:lastError}),null,2)
}
function post(action,args) {
  window.webkit.messageHandlers.fold.postMessage(JSON.stringify(Object.assign({action:action},args||{})))
}
function tell(text,error) {
  $('notice').textContent=text
  $('notice').className=error?'error':''
}
function sync() {
  $('badge').textContent=ready?t('双模型就绪','Models ready'):t('未启动','Offline')
  $('badge').className=ready?'on':''
  $('start').disabled=busy||ready||!canStart
  $('inspect').disabled=busy||ready
  $('connect').disabled=busy||ready
  for (const name of ['plannerURL','plannerID','visionURL','visionID']) $(name).disabled=busy||ready
  $('stop').textContent=connected?t('断开本机服务','Disconnect services'):labels.stop
  $('step1').className=lastSystem?'done':''
  $('step2').className=ready?'done':''
  $('step3').className=hasFile?'done':''
  $('stop').disabled=!busy&&!ready
  $('draft').disabled=busy||!ready||!$('goal').value.trim()
  $('locate').disabled=busy||!ready||!!ticket
  $('save').disabled=busy||!ready||!ticket
  for (const id of ['edit','finder','verify']) $(id).disabled=busy||!hasFile
  $('count').textContent=$('goal').value.length+' / 600'
}
function preview(m) {
  ticket=''
  $('full').textContent=m.title+'.txt\n\n'+m.text
  $('review').hidden=false
  const ctx=$('card').getContext('2d')
  ctx.fillStyle='#fff'
  ctx.fillRect(0,0,640,384)
  ctx.fillStyle='#222'
  ctx.font='bold 31px sans-serif'
  ctx.fillText(m.title+'.txt',36,66,560)
  ctx.font='25px sans-serif'
  const text=m.text.replace(/\s+/g,' ')
  ctx.fillText(text.slice(0,36)+(text.length>36?'…':''),36,132,560)
  ctx.strokeStyle='#ddd'
  ctx.strokeRect(35,198,570,1)
  ctx.fillStyle='black'
  ctx.fillRect(368,248,240,88)
  ctx.fillStyle='white'
  ctx.textAlign='center'
  ctx.fillText(labels.save,488,300)
  ctx.textAlign='left'
  $('review').scrollIntoView({block:'nearest'})
}
function system(m) {
  const h=m.hw, o=m.offer
  const serial=o.profile==='serial'
  lastSystem=m
  $('journey').hidden=false
  $('location').hidden=h.location!=='image'
  $('location').textContent=t('建议先将折页复制到“应用程序”，再打开副本。','Copy Fold to Applications and open the copy before continuing.')
  $('profile').hidden=!!o.problem
  $('profile').textContent=serial?t('低内存 · 轮换加载','Low memory · one at a time'):t('双模型常驻','Both models resident')
  const context=serial?'2,048':'4,096'
  $('planner').textContent=t('规划 · ','Planner · ')+context+t(' 上下文',' context')
  $('vision').textContent=t('视觉 · ','Vision · ')+context+t(' 上下文',' context')
  metrics.os=h.version
  metrics.arch=h.arch
  metrics.memoryGiB=h.total
  metrics.availableGiB=h.free
  metrics.install=h.location||'unknown'
  metrics.engine=h.backend
  metrics.mode=o.problem?'unavailable':(serial?'serial':'resident')
  lastError=o.problem||'none'
  track('device',o.problem?'blocked':'ok')
  $('hw').textContent='macOS '+h.version+' · '+(h.arch==='arm64'?'Apple Silicon':'Intel')+' · CPU'
  $('memory').textContent=h.total+' GiB · '+h.free+t(' GiB 可用',' GiB available')
  $('ax').textContent=m.ax?t('辅助功能已授权','Accessibility enabled'):t('辅助功能未授权 · 可选','Accessibility off · optional')
  canStart=!o.problem
  $('pname').textContent=o.problem?'—':'Qwen2.5 '+(o.index===0?'7B':'1.5B')+' · Q4'
  $('vname').textContent=o.problem?'—':(serial?'Qwen3-VL 2B · Q4':'Holo3.1 4B · Q5')
  $('volume').textContent=o.problem?'':(o.remaining/1e9).toFixed(2)+t(' GB 待下载',' GB to download')
  $('start').textContent=o.remaining?t('下载并启动','Download and start'):t('启动双模型','Start models')
  const tip=serial?t('已选择低内存模式。规划和视觉模型依次运行，每步完成后释放内存。','Low-memory mode selected. Models run in sequence and unload after each step.'):t('检测完成。模型只在本机运行。','Check complete. Models run locally.')
  tell(o.problem?words[o.problem]:tip,!!o.problem)
}
window.receive=function(m) {
  switch(m.event) {
    case 'system': system(m)
      break
    case 'busy':
      busy=true
      lastError='none'
      track('step',m.action)
      if(m.action==='draft') { ticket='';$('review').hidden=true }
      tell(words[m.action]||t('正在处理…','Working…'))
      break
    case 'idle':
      busy=false
      ready=m.ready
      connected=!!m.connected
      if(connected) {
        $('profile').hidden=false
        $('profile').textContent=t('已连接本机服务','Local services')
        $('pname').textContent=$('plannerID').value
        $('vname').textContent=$('visionID').value
        $('planner').textContent=t('规划','Planner')
        $('vision').textContent=t('视觉','Vision')
        $('volume').textContent=''
      }
      hasFile=m.hasFile
      if(!m.canSave) ticket=''
      if(!ready) $('review').hidden=true
      $('bar').hidden=true
      break
    case 'progress':
      track('step',m.phase)
      $('bar').hidden=false
      $('bar').value=100*m.done/m.size
      tell((m.phase==='download'?t('下载','Downloading'):t('校验','Verifying'))+' · '+labels[m.role]+' · '+Math.floor($('bar').value)+'%')
      break
    case 'status': $('bar').hidden=true
      if(m.code==='stopped' && connected && lastSystem) system(lastSystem)
      if(['connected','serialReady','ready'].includes(m.code)) {
        metrics.models='ok'
        if(m.code==='connected') metrics.mode='api'
      }
      track('step',m.code)
      tell(words[m.code]||m.code)
      break
    case 'error':
      lastError=m.code
      track('step','blocked')
      if(m.code==='exists') $('review').hidden=true
      tell(m.code==='draft'?t('草稿格式未通过检查，请换一种说法重试。','Invalid draft. Rephrase your request and retry.'):words[m.code]||words.failed,true)
      break
    case 'preview': preview(m)
      tell(t('请检查草稿，并点击“检查预览”完成视觉定位。','Review the draft and select Check preview to run visual grounding.'))
      break
    case 'located': ticket=m.ticket
      tell(t('定位通过。请确认正文后新建文件。','Preview verified. Confirm the contents before saving.'))
      break
    case 'saved':
      track('note','readback-ok')
      ticket=''
      $('review').hidden=true
      $('files').hidden=false
      $('filename').textContent=m.name
      tell(t('已新建并回读核对。','Created and read back successfully.'))
      break
  }
  sync()
}
for (const k of ['inspect','start','finder','edit','verify','stop']) $(k).onclick=()=>post(k)
$('goal').oninput=sync
$('draft').onclick=()=>post('draft',{goal:$('goal').value})
$('connect').onclick=()=>post('connect',{roles:{
  planner:{url:$('plannerURL').value.trim(),id:$('plannerID').value.trim()},
  vision:{url:$('visionURL').value.trim(),id:$('visionID').value.trim()}
}})
$('locate').onclick=()=>post('locate',{image:$('card').toDataURL('image/png').split(',')[1]})
$('save').onclick=()=>post('save',{ticket:ticket})
sync()
post('inspect')
