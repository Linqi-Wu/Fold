let missionOpen=false,missionError='',missionData={state:'idle',library:[],events:[],done:[],steps:[]};
let m24Labels;bind31(()=>{m24Labels={web:ui31('工作区网页','Workspace page'),sheet:ui31('Excel 明细','Excel details'),mixed:ui31('网页或工作簿','Page or workbook'),table:ui31('分组核算','Grouped totals'),gate:ui31('核对条件','Check condition'),doc:ui31('原句摘录','Extract quotes'),desktop:ui31('窗口读数','Window reading'),delivery:ui31('预览交付','Preview delivery'),answer:ui31('只读答复','Read-only answer')}});
let m24Status;bind31(()=>{m24Status={missing:ui31('等待材料','Waiting for files'),review:ui31('核对计划','Review plan'),running:ui31('执行中','Running'),columns:ui31('请你选列','Select columns'),paused:ui31('已暂停','Paused'),window:ui31('指定窗口','Select window'),confirm:ui31('核对当前位置','Check position'),manual:ui31('由你操作','Your turn'),preview:ui31('核对交付','Review delivery'),rename:ui31('目录冲突','Folder conflict'),done:ui31('已完成','Completed'),failed:ui31('已停止','Stopped')}});
m24Status.restore=ui31('核对断点','Review checkpoint');
m24Status.clarify=ui31('补充需求','Add details');
m24Labels.clarify=ui31('补充需求','Add details');
const m26Vague=t=>/^(?:请)?(?:帮我|给我|麻烦你)?(?:整理|处理|汇总|统计|分析|算一下|看看).{0,24}(?:数据|销售|文件|材料|明细|报表|文档|表格)[吧啊呢。！!？?]*$/.test(t)&&!/(每天|定时|工作流|分钟后)/.test(t);
const m26Edit=t=>/^(?:请)?(?:补充|修改需求|变更要求|改成|改为|改用|换成|换用|取消归档|去掉窗口|取消条件|再加|追加|只回答|(?:把|将).{1,32}(?:改成|改为|换成)|不要生成)/.test(t);
const m26Follow=t=>missionData.state==='clarify'&&/^(?:用|选择|就用|选第|第[一二三四五六七八九十0-9]|按|汇总|合计|先看表头|沿用上次|授权后选列|仅生成|只生成|生成|从[“「"]|[0-9]{1,3}$)/.test(t);
const m26Editable=d=>d.current&&d.checkpoint!=='publishing'&&['missing','review','columns','paused','window','confirm','manual','preview','rename'].includes(d.state);
function m26Compose(edit){
 popup(edit?ui31('修改本次需求','Edit requirements'):ui31('边聊边定','Plan together'),'<label>'+(edit?ui31('要怎样调整？','What should change?'):ui31('想做什么？可以先说个大概。','What do you want to do? A rough idea is fine.'))+'<textarea rows="4" name="text" required maxlength="600" placeholder="'+(edit?ui31('例如　改为按门店汇总预算，只回答','Example group budgets by store and reply only'):ui31('帮我整理一下今天的数据','Organize today\'s data'))+'"></textarea></label><p class="small">'+(edit?ui31('更新后，原预览和授权会失效。请重新核对计划，再选择是否执行。','Changing the request invalidates the preview and permission. Review the plan again before running.'):ui31('助手会逐项确认缺少的信息。当前只看材料名称，读取内容前还会单独授权。','Fold asks for missing details and sees only filenames until you allow reading.'))+'</p>',edit?ui31('更新需求','Update request'):ui31('开始梳理','Get started'),v=>missionSend(edit?'amend26':'discuss26',edit?{text:v.text}:{goal:v.text}))
}
function m26Panel(d,ongoing){
 const readyNow=d.field==='ready',b=m24B;
 const fields=d.facts.map(([k,v])=>'<div class="pLine"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('');
 const diffs=d.changes.map(([k,a,v])=>'<li><b>'+esc(k)+'</b>　'+esc(a)+' → '+esc(v)+'</li>').join('');
 const turns=d.turns.map(([q,a])=>'<div><small>'+esc(q)+'</small><p>'+esc(a)+'</p></div>').join('');
 const choices=d.choices.map((v,i)=>b('pick26',(i+1)+'　'+v,false,i)).join('');
 const actions=(readyNow?b('build26',ui31('生成计划','Create plan'),true):'')+(d.canUndo?b('undo26',ui31('撤回上一条','Undo last message')):'')+(['source','docs','window','columns'].includes(d.field)?b('reload26',ui31('刷新候选','Refresh options')):'');
 return '<div class="sGrid m24Grid talk26"><div><section class="qBlock"><div class="row spread"><h2>'+(d.revised?ui31('调整任务','Edit task'):ui31('理清需求','Clarify request'))+'</h2>'+badge(readyNow?ui31('待核对','Needs review'):ui31('第 ','Round ')+d.turns.length+ui31(' 轮','  '))+'</div>'+
  ui31('<div class="turn26"><small>你的要求</small><p>','<div class="turn26"><small>Your request</small><p>')+esc(d.turns[d.turns.length-1][1])+'</p></div>'+
  '<h3>'+serviceText(d.message)+'</h3>'+(choices?'<div class="options26">'+choices+'</div>':'')+
  ui31('<div class="compose26"><textarea id="reply26" rows="2" maxlength="600" placeholder="补充具体要求，也可以改口。按 Enter 发送。" ','<div class="compose26"><textarea id="reply26" rows="2" maxlength="600" placeholder="Add details or correct the request. Enter to send." ')+(busy?'disabled':'')+'></textarea>'+b('answer26',ui31('发送','Send'),!readyNow)+'</div>'+
  '<div class="actionline">'+(ongoing?ui31('<span class="spin"></span> 正在核对本轮要求','<span class="spin"></span> Checking this request'):actions)+'</div></section>'+
  ui31('<details class="qBlock history26"><summary>对话记录　','<details class="qBlock history26"><summary>Conversation　')+d.turns.length+'</summary>'+turns+'</details></div>'+
  ui31('<div><section class="qBlock"><h2>当前要求</h2>','<div><section class="qBlock"><h2>Current request</h2>')+fields+
  (diffs?ui31('<h3>本次变化</h3><ul class="changes26">','<h3>Changes</h3><ul class="changes26">')+diffs+'</ul>':'')+
  '<p class="m24Tip">'+(d.revised?(d.canReuse?ui31('重新授权并复核来源后，可沿用原核算。窗口和交付需再次确认。','Reuse previous calculations after reauthorizing and verifying sources. Confirm windows and delivery again.'):ui31('旧授权和预览已失效，新计划需重新核对。','Prior permissions and previews expired. Review the new plan.')):ui31('只查看工作区文件名和已有的分组建议。确认计划后才会读取材料。','Only filenames and saved grouping suggestions are checked. Reading starts after approval.'))+'</p></section></div></div>'
}
function m26Reply(){
 const input=$('#reply26');
 if(input?.value.trim())missionSend('reply26',{text:input.value.trim()})
}
document.addEventListener('keydown',e=>{
 if(e.target.id==='reply26'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){
  e.preventDefault();m26Reply()
 }
});
const m25Request=/^(?:请)?(?:帮我)?(?:继续|恢复|接着做)(今天|昨天|上次)?(?:没做完的|未完成的|的)?(?:工作|任务)(?:\s*[#＃]\s*(\d+))?[。！!]?$/;
let m25Filter='',m25Ids=[];
function m25Candidates(items,when,id){
 const day=new Date();
 if(when==='昨天')day.setDate(day.getDate()-1);
 const date=[day.getFullYear(),String(day.getMonth()+1).padStart(2,'0'),String(day.getDate()).padStart(2,'0')].join('-');
 return items.filter(x=>x.phase!=='broken'&&(!id||x.id===Number(id))&&(!['昨天','今天'].includes(when)||x.stamp.startsWith(date)))
}
const missionIntent=t=>m26Follow(t)||m26Vague(t)||/^边聊边定/.test(t)||((missionData.state==='clarify'||m26Editable(missionData))&&m26Edit(t))||m25Request.test(t)||/^(?:请)?(?:帮我)?(?:接管任务|接手任务|任务接管|接管一下|接手一下|交给你处理|复用接管技能)/.test(t)||
 (/总计|合计|总金额/.test(t)&&/(?:超过|达到|低于|大于|小于)\s*\d/.test(t)&&/才|否则/.test(t)&&!/(?:每天|定时|工作流)/.test(t));
const m24B=(op,text,main=false,id=0)=>'<button class="btn '+(main?'primary':'')+'" data-m24="'+op+'" data-id="'+id+'" '+((busy||!ready()||recordingState())&&!['back','pause'].includes(op)?'disabled':'')+'>'+esc(text)+'</button>';
function missionReceive(d){
 missionData=d;
 if(page==='studio'&&missionOpen)draw();
}
function missionSend(cmd,extra={}){
 if(busy||!ready()||recordingState())return;
 missionError='';missionOpen=true;page='studio';nav();busy=true;phase=ui31('正在处理接管任务','Processing handoff');draw(true);
 post('mission',{cmd,ticket:missionData.ticket,...extra})
}
function missionStart(text){
 if(missionData.state==='clarify'&&!m25Request.test(text)){
  missionSend('reply26',{text:text.replace(/^补充[，,：:\s]*/,'')});return true
 }
 if(m26Editable(missionData)&&m26Edit(text)){
  missionSend('amend26',{text:text.replace(/^(?:补充|修改需求|变更要求)[，,：:\s]*/,'')});return true
 }
 if(missionData.current||!['idle','done','failed'].includes(missionData.state)){
  missionOpen=true;page='studio';nav();draw();notify(ui31('请先暂存或结束当前任务。','Save for later or end the current task first.'));return false
 }
 const request=text.trim().match(m25Request);
 m25Filter='';m25Ids=[];
 if(request){
  const [,when,id]=request,rows=m25Candidates(missionData.waiting||[],when,id);
  if(rows.length===1)missionSend('open25',{id:rows[0].id,rev:rows[0].rev});
  else{
   m25Ids=rows.map(x=>x.id);
   m25Filter=rows.length?ui31('有多条符合条件的任务，请选择一条。','Several tasks match. Choose one.'):ui31('没有找到对应的断点。下方显示全部待续任务。','No matching checkpoint. All unfinished tasks are shown below.');
   missionSend('list25')
  }
  return true
 }
 const saved=text.match(/^复用接管技能\s*[“「"]?([^”」"。]+)[”」"]?[。]?$/);
 if(saved){
  const x=missionData.library.find(v=>v.active&&v.name===saved[1].trim());
  if(!x){notify(ui31('没有同名的已启用任务技能','No enabled task skill with this name'));return false}
  missionSend('reuse',{id:x.id});return true
 }
 if(/^边聊边定/.test(text)){const goal=text.replace(/^边聊边定[，,：:\s]*/,'');if(goal)missionSend('discuss26',{goal});else m26Compose(false);return true}
 const goal=text.replace(/^(?:请)?(?:帮我)?(?:接管任务|接手任务|任务接管|接管一下|接手一下|交给你处理)[，,:：\s]*/,'');
 if(!goal){page='studio';missionOpen=true;nav();draw(true);return true}
 // The Smart shortcut may prepare a read-only plan. It never authorizes it.
 const smartTable=page==='chat'&&m26Vague(text)&&$('#mode')?.value==='smart'&&$('#preview')?.checked===false;
 missionSend('start',smartTable?{goal,smartTable:true}:{goal});return true
}
let m24Example;bind31(()=>{m24Example=ui31('读取“销售.xlsx”，按区域汇总金额，合计超过 300 元才生成 Excel 和 Word 报告并归档，否则只回答。','Read “Sales.xlsx”, group amounts by region and create and archive Excel and Word reports only if the total exceeds 300. Otherwise reply only.')});
function missionForm(goal=''){
 popup(ui31('交给助手处理','Hand off to Fold'),ui31('<label>任务目标<textarea name="goal" rows="5" maxlength="600" required placeholder="','<label>Task goal<textarea name="goal" rows="5" maxlength="600" required placeholder="')+esc(m24Example)+'">'+esc(goal)+ui31('</textarea></label><p class="small">可以指定一张本地明细、最多三份文档和一个已保存的只读窗口技能。先规划，确认后读取。</p>','</textarea></label><p class="small">Specify one local table, up to three documents and one saved read-only window skill. Review before reading.</p>'),ui31('生成计划','Create plan'),v=>missionStart(v.goal))
}
function m24Select(name,items,title,auto=true){
 return selectField(name,[...(auto&&items.length===1?[]:[['',ui31('请选择','Choose')]]),...items.map((v,i)=>[i,v])],esc(title))
}
function m24Sources(d){
 const slots=d.slots.map((s,i)=>m24Select('file'+i,s.options,(s.kind==='doc'?ui31('摘录文档','Documents to excerpt'):m24Labels[s.kind])+(s.wanted?' · '+s.wanted:''),!d.origin)).join('');
 const roles=d.options.length?m24Select('skill',d.options.map(s=>s.name+' · '+s.app+' · '+s.fields.join('、')),ui31('随后匹配窗口技能','Then match a window skill')):'';
 const dest=d.files.length?(d.locked?ui31('<div class="note">新目录　','<div class="note">New folder　')+esc(d.dest)+'</div>':ui31('<label>新建目录<input required name="dest" maxlength="48" value="','<label>New folder<input required name="dest" maxlength="48" value="')+esc(d.dest)+'"></label>'):'';
 const link=d.linked?(d.link?ui31('<div>链接　','<div>Link　')+esc(d.link)+'</div>':field('link',ui31('点击链接原文','Exact link text'),ui31('需与工作区网页一致','Must match the workspace page'),80)):'';
 popup(ui31('授权本轮材料','Authorize these files'),'<div class="col">'+slots+link+roles+dest+ui31('<p class="small">网页只在本机隔离浏览器中打开。窗口控件、截图及文件交付分别确认。</p></div>','<p class="small">Pages open in an isolated local browser. Controls, screenshots and delivery each need separate confirmation.</p></div>'),ui31('确认读取','Allow reading'),v=>
  missionSend('authorize',{sources:d.slots.map((_,i)=>Number(v['file'+i])),skill:d.options.length?Number(v.skill):null,dest:v.dest||d.dest,link:v.link||d.link}))
}
function missionShelf(d){
 return ui31('<section class="qBlock"><div class="row spread"><h2>任务技能</h2>','<section class="qBlock"><div class="row spread"><h2>Task skill</h2>')+badge(d.library.length+ui31(' 条',' entries'))+'</div>'+
 (d.library.map(x=>'<div class="qLine"><div><b>'+esc(x.name)+'</b>'+badge(x.active?ui31('可复用','Reusable'):ui31('已停用','Disabled'))+'<small>'+esc(x.steps.map(t=>m24Labels[t]).join(' → '))+ui31(' · 已用 ',' · Used ')+x.uses+ui31(' 次</small></div><div class="qButtons">',' calls</small></div><div class="qButtons">')+(x.active?m24B('reuse',ui31('换材料复用','Reuse with new files'),true,x.id):'')+m24B('toggle',x.active?ui31('停用','Disable'):ui31('启用','Enable'),false,x.id)+'</div></div>').join('')||ui31('<p class="qEmpty">完成并核验任务后，可以保存规则。每次重新指定来源、窗口和目录。</p>','<p class="qEmpty">Save rules after verifying a completed task. Choose files, windows and folder again for each run.</p>'))+'</section>'
}
function m25Shelf(d){
 const all=d.waiting||[],rows=m25Ids.length?all.filter(x=>m25Ids.includes(x.id)):all;
 const item=x=>{
  const info=x.phase==='broken'?ui31('无法核对本机账户或内容','Cannot verify local account or content'):x.phase==='publishing'?ui31('只核对交付结果','Verify delivery only'):x.next==='clarify'?ui31('继续补充需求','Continue clarification'):x.phase==='plan'?ui31('重新核对计划','Review plan again'):ui31('下一步　','Next　')+m24Labels[x.next];
  return '<div class="qLine"><div><small>#'+x.id+'　'+esc(x.stamp)+'　·　'+esc(info)+'</small><b>'+esc(x.goal)+'</b></div>'+
   (x.phase==='broken'?'':('<div class="qButtons">'+badge(x.count+' / '+x.total)+m24B('open25',ui31('查看断点','View checkpoint'),false,x.id)+'</div>'))+'</div>'
 };
 return ui31('<section class="qBlock"><div class="row spread"><h2>待续任务</h2>','<section class="qBlock"><div class="row spread"><h2>Unfinished tasks</h2>')+badge(rows.length+ui31(' 条',' entries'))+'</div>'+
  (m25Filter?'<p class="m24Tip">'+esc(m25Filter)+(all.length>rows.length?m24B('all25',ui31('显示全部','Show all')):'')+'</p>':'')+
  (rows.map(item).join('')||ui31('<p class="qEmpty">暂无待续任务。接管任务会自动保存进度，退出后可在这里继续。</p>','<p class="qEmpty">No unfinished tasks. Handoffs save progress automatically so you can resume after quitting.</p>'))+'</section>'
}
function missionView(){
 const d=missionData,s=d.state,b=m24B,ongoing=busy&&phase==='正在处理接管任务',active=!['idle','done','failed'].includes(s);
 const head=title(ui31('任务接管','Task handoff'),d.current?'#'+d.current+ui31('　进度已保存到本机，暂存后可切换任务。','　Progress saved locally. Save for later before switching tasks.'):ui31('可输入「继续昨天没做完的工作」查找断点。','Resume a saved task using the list above.'),'<div class="qButtons">'+b('back',ui31('工作流','Workflows'))+(ongoing?b('pause',ui31('我来接管','Take over')):d.current?b('park',s==='restore'?ui31('返回列表','Back to list'):ui31('暂存并切换','Save for later'))+b('cancel',ui31('结束任务','End task')):active?b('cancel',ui31('取消任务','Cancel task')):b('guide26',ui31('边聊边定','Plan together'))+b('new',ui31('新任务','New task'),true))+'</div>')+
 (missionError&&missionError!==d.message?'<div class="note pError">'+esc(missionError)+'</div>':'');
 if(s==='clarify')return head+m26Panel(d,ongoing);
 if(s==='idle')return head+m25Shelf(d)+ui31('<section class="sIntro"><small>先核算，再决定是否交付</small><p>','<section class="sIntro"><small>Calculate first, then decide on delivery</small><p>')+esc(m24Example)+ui31('</p><div class="row spread"><span>也可以在任务对话选择「任务接管」</span>','</p><div class="row spread"><span>Also available in Chat under Task handoff</span>')+b('example',ui31('用示例起草','Use example'))+'</div></section>'+missionShelf(d);
 const action=()=>{
  if(ongoing)return ui31('<span class="spin"></span> 请等待当前操作完成','<span class="spin"></span> Wait for this operation to finish');
  if(s==='restore')return b('continue25',d.checkpoint==='publishing'?ui31('只核对原交付','Check original delivery only'):d.checkpoint==='plan'?ui31('刷新并核对计划','Refresh and review plan'):ui31('重新授权并复核','Reauthorize and check'),true);
  if(s==='missing')return b('refresh',ui31('重新查找','Find again'),true)+b('folder',ui31('工作区','Workspace'));
  if(s==='review')return b('authorize',d.slots.length?ui31('核对来源并授权','Review and allow sources'):ui31('查找技能窗口','Find skill window'),true)+b('refresh',ui31('刷新候选','Refresh options'));
  if(s==='columns')return b('select',ui31('手动选列','Pick columns'),true);
  if(s==='window')return (d.windows?.length?b('inspect',ui31('选择并识别窗口','Select and scan window'),true):'')+b('find',ui31('重新查找','Find again'));
  if(s==='confirm')return b('run',d.window?.change?ui31('确认试走新路径','Try the new route'):d.remaining?ui31('授权截图并继续','Allow capture and continue'):ui31('仅核验最新读数','Verify latest reading only'),true)+(d.remaining?b('step',ui31('走一步交给我','Run one step, then stop')):'')+b('take',ui31('我来操作','My turn'));
  if(s==='manual')return b('recheck',ui31('重新识别','Rescan'),true)+b('find',ui31('改选窗口','Change window'));
  if(s==='paused')return b('resume',ui31('复核并继续','Verify and resume'),true);
  if(s==='preview')return b('write',ui31('核对并新建 ','Review and create ')+d.files.length+ui31(' 个文件',' files'),true);
  if(s==='rename')return b('rename',ui31('另选目录','Choose another folder'),true);
  if(s==='failed')return d.current?b('park',ui31('返回待续任务','Back to unfinished tasks'),true)+(d.checkpoint!=='publishing'?b('refresh',ui31('重新规划','Replan')):''):b('refresh',ui31('重新规划','Replan'),true)+b('edit',ui31('修改目标','Edit goal'))+b('clear',ui31('关闭','Close'));
  if(s==='done')return (d.canSave?b('save',ui31('保存任务技能','Save task skill'),true):d.saved?badge(ui31('技能已保存','Skill saved')):'')+b('clear',ui31('结束','End'));
  return ''
 };
 const labels=d.steps.map((k,i)=>{
  let t=k==='web'?(d.channel==='chrome'?'Chrome':'Edge')+ui31(' 取数',' Read data'):m24Labels[k];
  if(k==='gate')t+=ui31('　总计 ','　Total ')+d.gate.join(' ');
  if(k==='desktop')t+='　'+(d.skill?.name||d.options?.map(x=>x.name).join(' / ')||'');
  const done=i<d.done.length;
  return '<div class="m24Step '+(done?'past':i===d.done.length?'now':'')+'"><i>'+(done?'✓':String(i+1).padStart(2,'0'))+'</i><span>'+esc(t)+'</span></div>'
 }).join('');
 const pair=(l,v)=>'<div class="pLine"><span>'+esc(l)+'</span><b>'+esc(v)+'</b></div>';
 const t=d.table,w=d.window;
 const plan=ui31('<div class="qBlock"><div class="row spread"><h2>执行步骤</h2>','<div class="qBlock"><div class="row spread"><h2>Steps</h2>')+badge(d.done.length+' / '+d.steps.length)+'</div><div class="m24Steps">'+labels+'</div>'+
 (d.defaultRead26&&d.out==='read'?ui31('<p class="m24Tip">你指定了分组和合计列，没有要求保存文件。默认只在这里显示结果，不新建文件。</p>','<p class="m24Tip">You specified the grouping and sum columns without asking to save a file. Results appear here only.</p>'):'')+
 (d.omitted?ui31('<p class="m24Tip">已跳过　','<p class="m24Tip">Skipped　')+esc(d.omitted.map(k=>m24Labels[k]).join('、'))+'</p>':'')+
 (d.modelOK===false?ui31('<p class="m24Tip">模型建议与约束不同，已按明确要求收窄计划，请复核。</p>','<p class="m24Tip">The model suggestion differed from your instructions. Fold narrowed the plan to your request. Please review it.</p>'):'')+
 (d.origin&&d.group?ui31('<p class="m24Tip">沿用「','<p class="m24Tip">Use “')+esc(d.group)+ui31('」分组和「','” to group and “')+esc(d.measure)+ui31('」求和</p>','” to sum</p>'):'')+
 (d.gate?.length?ui31('<p class="m24Tip">未达条件时只回答，不读取之后的材料或窗口。</p>','<p class="m24Tip">If the condition fails, reply without reading later files or windows.</p>'):'')+'</div>';
 const details=s==='restore'?pair(ui31('上次进度','Previous progress'),d.stamp)+(d.checkpoint==='publishing'?'':Array.from(new Set([...(d.selected||[]).map(x=>x.path),...d.checks])).map(x=>pair(d.checks.includes(x)?ui31('复核内容','Review content'):ui31('待读取','Waiting to read'),x)).join('')+(d.link?pair(ui31('链接','Link'),d.link):'')):
 (s==='review'||s==='missing')?(d.slots||[]).map(x=>pair(x.wanted||m24Labels[x.kind],x.options.length===1?x.options[0]:x.options.length+ui31(' 份候选',' candidates'))).join('')+(d.link?pair(ui31('点击链接','Follow link'),d.link):''):'';
 const windowCard= w&&['confirm','manual'].includes(s)?'<div class="m24Window"><b>'+esc(w.title)+'</b><p>'+(s==='manual'?ui31('交还前完成 ','Completed before handoff ')+Number(d.justDone):ui31('跳过 ','Skip ')+Number(d.skipped))+ui31(' 步　·　剩余 ',' steps · Remaining ')+Number(d.remaining)+ui31(' 步</p><p>',' steps</p><p>')+esc(w.remaining.join(' → ')||ui31('导航已完成，等待读数核验','Navigation complete. Verify the reading.'))+'</p>'+
 (w.change?ui31('<p>入口变化　','<p>Entry changed　')+esc(w.change.old+' → '+w.change.new)+'</p>':'')+'<small>'+(s==='manual'?ui31('当前不观察窗口，也不记录你的操作。','Fold is not observing the window or recording actions.'):ui31('只截取这个窗口，在本机复核，不保存截图。','Capture this window for local review only. No screenshot is saved.'))+'</small></div>':'';
 const headline='<section class="m24Hero"><div>'+badge(m24Status[s]||ui31('处理中','Processing'))+'<strong>'+esc(d.goal)+'</strong></div>'+
 (t?'<div><small>'+esc(t.measure)+ui31('合计</small><b>','Sum</small><b>')+esc(t.total)+'</b></div>':'')+'</section>';
 const target=d.files.length?'<div class="pDest"><b>Workspace / '+esc(d.dest)+'</b><div>'+esc(d.files.join('　·　'))+'</div></div>':'';
 const result=(d.metrics||[]).map(v=>pair(v.name,v.value)).join('')+(t?'<div class="pTable">'+pair(t.group,t.measure)+t.rows.map(([k,v])=>pair(k,v)).join('')+'</div>':'');
 const body=d.body?'<details class="m24Details" '+(!t?'open':'')+ui31('><summary>查看完整内容</summary><p class="pre">','><summary>View full content</summary><p class="pre">')+esc(d.body)+'</p></details>':'';
 const record=ui31('<div class="qBlock"><h2>执行记录</h2><ol class="pLog">','<div class="qBlock"><h2>Run history</h2><ol class="pLog">')+d.events.map(e=>'<li>'+serviceText(e)+'</li>').join('')+'</ol>'+
 (d.routes?'<p class="m24Tip">'+esc(d.routes.join(' → '))+'</p>':'')+'</div>';
 return head+headline+'<div class="sGrid m24Grid"><div><section class="qBlock"><h2>'+esc(m24Status[s]||ui31('处理中','Processing'))+'</h2><p class="m24Hint">'+serviceText(d.message)+'</p>'+details+windowCard+target+'<div class="actionline">'+action()+(m26Editable(d)&&!ongoing?b('amend26',ui31('修改需求','Edit request')):'')+'</div>'+result+body+'</section>'+
 (d.hashes?ui31('<details class="qBlock"><summary>文件校验记录</summary><div class="trace">','<details class="qBlock"><summary>File verification</summary><div class="trace">')+esc(JSON.stringify(d.hashes,null,2))+'</div></details>':'')+'</div><div>'+plan+record+'</div></div>'+(!active&&!d.current?m25Shelf(d)+missionShelf(d):'')
}
document.addEventListener('click',ev=>{
 const el=ev.target.closest('[data-m24],[data-a="missionOpen"]');if(!el||el.disabled)return;
 if(el.dataset.a==='missionOpen'){missionOpen=true;draw(true);return}
 const cmd=el.dataset.m24,d=missionData,id=Number(el.dataset.id),item=d.library.find(x=>x.id===id);
 if(cmd==='back'){missionOpen=false;draw(true);return}
 if(cmd==='pause'){post('pauseMission');return}
 if(busy||!ready())return;
 switch(cmd){
 case 'guide26':return m26Compose(false);
 case 'amend26':return m26Compose(true);
 case 'answer26':return m26Reply();
 case 'pick26':return missionSend(cmd,{index:id});
 case 'all25':m25Filter='';m25Ids=[];draw();return;
 case 'park':m25Filter='';m25Ids=[];return missionSend('park');
 case 'open25':{
  m25Filter='';m25Ids=[];
  const x=d.waiting.find(v=>v.id===id);
  if(x)missionSend('open25',{id,rev:x.rev});
  return
 }
 case 'new':return missionForm();
 case 'example':return missionForm(m24Example);
 case 'edit':return missionForm(d.goal);
 case 'folder':return document.querySelector('[data-a=folder]').click();
 case 'authorize':return m24Sources(d);
 case 'inspect':return popup(ui31('选择要识别的窗口','Select window to scan'),m24Select('index',d.windows,ui31('只读取所选窗口的控件名称与状态','Read only names and states of controls in this window'))+ui31('<p class="small">本步不截图，也不会点击。</p>','<p class="small">No screenshot or click in this step.</p>'),ui31('同意识别','Allow scan'),v=>missionSend('inspect',{index:Number(v.index)}));
 case 'select':return popup(ui31('选择计算列','Select calculation columns'),m24Select('group',d.names,ui31('分组列','Group by'),false)+m24Select('measure',d.numeric,ui31('合计列','Sum column'),false),ui31('按此计算','Calculate'),v=>missionSend('select',{group:Number(v.group),measure:Number(v.measure)}));
 case 'rename':return popup(ui31('更换交付目录','Change output folder'),field('dest',ui31('新目录名','New folder name'),ui31('未占用的目录','Unused folder'),48),ui31('返回预览','Back to preview'),v=>missionSend('rename',v));
 case 'write':return popup(ui31('确认新建','Confirm creation'),'<div class="col"><b>Workspace / '+esc(d.dest)+'</b><p>'+esc(d.files.join('　·　'))+'</p><div class="trace">'+esc(d.body)+ui31('</div><small>使用本次核验的读数快照。来源变化或目录被占用时停止。Office 不可用时可使用本地文档库。</small></div>','</div><small>Use the verified snapshot. Stop if the source changes or the folder exists. Use local libraries if Office is unavailable.</small></div>'),ui31('确认新建','Confirm creation'),()=>missionSend('write'));
 case 'save':return popup(ui31('保存任务技能','Save task skill'),field('name',ui31('技能名称','Skill name'),ui31('例如　当班核算','Example Shift totals'),24)+ui31('<p class="small">保存材料类型、分组列、条件、软件与步骤。下次重新指定材料和授权窗口。</p>','<p class="small">Save file types, grouping column, condition, app and steps. Select files and allow window access on reuse.</p>'),ui31('保存','Save'),v=>missionSend('save',v));
 case 'cancel':return popup(ui31('结束当前任务','End task'),ui31('<p>结束后将清除这条待续进度。已经完成的导航和文件会保留。如需稍后继续，请返回并选择暂存。</p>','<p>Ending removes this checkpoint and keeps completed navigation and files. Go back and save for later to resume.</p>'),ui31('确认结束','Confirm end'),()=>missionSend('clear'));
 case 'toggle':return missionSend(cmd,{id,active:!item.active});
 case 'reuse':return missionSend(cmd,{id});
 default:return missionSend(cmd)
 }
});
