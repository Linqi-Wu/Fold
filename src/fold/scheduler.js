'use strict';
let timing;bind31(()=>{timing={daily:ui31('每天','Daily'),weekday:ui31('周一至周五','Weekdays'),once:ui31('指定日期','Specific date'),now:ui31('立即排队','Queue now')}});
let runLabels;bind31(()=>{runLabels={queued:ui31('已排队','Queued'),waiting:ui31('已延后','Deferred'),running:ui31('执行中','Running'),publishing:ui31('发布中','Publishing'),done:ui31('已交付','Delivered'),review:ui31('等你确认','Awaiting approval'),failed:ui31('需检查','Check required'),skipped:ui31('已跳过','Skipped')}});
const qSend=(cmd,data={})=>post('schedule',{cmd,...data});
const qBtn=(cmd,label,id=0,main=false)=>btn('sched',label,main?'primary':'','','data-cmd="'+cmd+'" data-id="'+id+'"');
const qActive=r=>['queued','waiting','running','publishing'].includes(r.state);
const qTime=s=>s.when==='now'?timing.now:(s.date||timing[s.when])+' '+s.clock;
let qDraft=null;
function scheduleView(){
 const d=scheduleData,active=d.runs.filter(qActive),history=d.runs.filter(r=>!qActive(r));
 const card=(body,buttons)=>'<div class="qLine"><div>'+body+'</div><div class="qButtons">'+buttons+'</div></div>';
 const rule=r=>card('<b>'+esc(r.spec.name)+'</b> '+badge(r.state==='paused'?ui31('已暂停','Paused'):qTime(r.spec))+
   '<small>'+(r.spec.mode==='plan'?ui31('只规划','Plan only'):ui31('按授权新建','Authorized creation'))+' · '+(r.state==='paused'?ui31('恢复时跳过暂停期间的时段','Skip missed times while paused'):ui31('下次 ','Next ')+esc(r.due))+'</small>',
   qBtn('scope',ui31('范围','Scope'),r.id)+(r.spec.when==='once'?'':qBtn(r.state==='paused'?'resume':'pause',r.state==='paused'?ui31('恢复','Restore'):ui31('暂停','Pause'),r.id))+qBtn('retire',ui31('停用','Disable'),r.id));
 const row=r=>card('<b>'+(r.unread?'● ':'')+esc(r.name)+'</b> '+badge(runLabels[r.state],r.state==='failed'?'err':r.state==='done'?'ok':'')+
   '<small>#'+r.id+' · '+esc(r.slot)+(r.attempts>1?ui31(' · 第 ',' · Attempt ')+r.attempts+ui31(' 次尝试','  '):'')+'</small><div>'+esc(r.note)+'</div>'+
   (r.dest&&r.state==='done'?'<small>Workspace / '+esc(r.dest)+'</small>':''),
   r.state==='review'?qBtn('open',ui31('重新规划并查看','Replan and view'),r.id):qActive(r)&&r.state!=='publishing'?qBtn('skip',ui31('取消本轮','Cancel run'),r.id):'');
 const section=(label,items,empty,action='')=>'<section class="qBlock"><div class="row spread"><h2>'+label+'</h2>'+action+'</div>'+
    (items.join('')||'<p class="qEmpty">'+empty+'</p>')+'</section>';
 return title(ui31('任务调度','Schedules'),ui31('按本机时间运行。关闭控制中心会停止调度，下次启动时检查错过的任务。','Uses local time. Quitting stops scheduling. Fold checks missed tasks at startup.'),
   '<div class="qButtons">'+qBtn('tray',ui31('收起到托盘','Minimize to tray'))+qBtn('new',ui31('新建任务','New schedule'),0,true)+'</div>')+
   '<div class="qBand"><div><b>'+d.rules.filter(r=>r.state==='on').length+ui31('</b> 已启用</div><div><b>','</b> Enabled</div><div><b>')+active.length+ui31('</b> 队列中</div><div><b>','</b> In queue</div><div><b>')+d.unread+ui31('</b> 未读</div></div>','</b> Unread</div></div>')+
   '<div class="qTip">'+ic('shield')+ui31('<span>检测到幻兽帕鲁或负载过高时自动延后。任务逐个执行，错过多轮只补最近一轮。</span></div>','<span>Defer during Palworld or heavy load. Run tasks sequentially and catch up only the latest missed run.</span></div>')+
   (active.length?section(ui31('当前队列','Current queue'),active.map(row),''):'')+
   section(ui31('定时计划','Schedules'),d.rules.map(rule),ui31('还没有定时计划。新建后可选择单次、每天或周一至周五。','No schedules yet. Create a one-time, daily or weekday schedule.'))+
   section(ui31('运行记录与本地通知','Run history and local notices'),history.map(row),ui31('任务结束后，结果会保存在这里。','Results appear here after the task finishes.'),d.unread?qBtn('read',ui31('全部已读','Mark all read'),Math.max(0,...d.runs.map(v=>v.id))):'')+
   ui31('<p class="small">显示最近的运行记录。托盘图标可双击恢复，右键可退出。</p>','<p class="small">Double-click the tray icon to restore Fold or right-click to quit.</p>');
}
function scheduleIntent(text,extract=false){
 const m=text.match(/^(?:请)?(每天|每日|工作日|每个工作日|周一至周五)\s*(早上|上午|中午|下午|晚上)?\s*(\d{1,2}|[一二三四五六七八九十两]{1,3})(?:[:：](\d\d)|点(半|\d{1,2}分?)?)\s*[，,]?\s*(.+)$/);
 if(!m){
  if(extract)return null;
  if(!/^(?:请)?(?:每天|每日|工作日|每个工作日|周一至周五|定时|预约)/.test(text))return false;
  page='schedule';nav();draw(true);scheduleForm({goal:text});return true
 }
 let h=Number(m[3]);
 if(!Number.isFinite(h))h='零一二三四五六七八九十'.indexOf(m[3].replace('两','二'));
 if(m[3]==='十一'||m[3]==='十二')h=m[3]==='十一'?11:12;
 if(['下午','晚上','中午'].includes(m[2])&&h<12&&h>=0)h+=12;
 const mins=m[4]||(m[5]==='半'?'30':(m[5]||'00').replace('分',''));
 const clock=String(h).padStart(2,'0')+':'+mins.padStart(2,'0');
 if(extract)return {when:['每日','每天'].includes(m[1])?'daily':'weekday',clock,goal:m[6]};
 page='schedule';nav();draw(true);
 scheduleForm({when:['每日','每天'].includes(m[1])?'daily':'weekday',clock,name:ui31('定时任务','Scheduled task'),goal:m[6]});return true
}
function scheduleForm(d={}){
 const input=(k,t,h='',type='text',attrs='')=>'<label>'+t+'<input name="'+k+'" type="'+type+'" placeholder="'+esc(h)+'" '+attrs+'></label>';
 const pair=(a,b)=>'<div class="qPair">'+a+b+'</div>';
 const goal=ui31('<label>任务要求<textarea name="goal" maxlength="600" placeholder="读取“销售.xlsx”，按渠道合计金额，生成日报。"></textarea></label>','<label>Task requirements<textarea name="goal" maxlength="600" placeholder="Read “Sales.xlsx” and total amounts by channel in a daily report."></textarea></label>');
 const auto=input('source',ui31('工作区来源','Workspace source'),ui31('例如 销售.xlsx 或 练习/入口.html','Example Sales.xlsx or sample/index.html'),'text','list="qSources"')+
   '<datalist id="qSources">'+store.files.filter(f=>/\.(html?|xlsx)$/i.test(f)).map(f=>'<option value="'+esc(f)+'"></option>').join('')+'</datalist>'+
   pair(input('link',ui31('链接文字（可选）','Link text (optional)'),ui31('到货明细','Arrivals')),input('follow',ui31('落地页（含相对路径）','Landing page path'),ui31('练习/明细.html','sample/details.html')))+
   pair(input('group',ui31('分组列','Group by'),ui31('渠道','Channel')),input('measure',ui31('求和列','Column to sum'),ui31('金额','Amount')))+
   pair(selectField('out',[['sheet',ui31('仅 Excel','Excel only')],['word',ui31('Excel 和 Word','Excel and Word')],['pack',ui31('表格、报告和 ZIP','Sheet, report and ZIP')]],ui31('交付内容','Output')),input('prefix',ui31('新目录前缀','Folder prefix'),ui31('日报','Daily'),'text','maxlength="14"'));
 popup(ui31('新建调度任务','Create schedule'),
   '<div class="qForm">'+pair(input('name',ui31('名称','Name'),ui31('销售日报','Sales report'),'text','required maxlength="32"'),selectField('when',Object.entries(timing),ui31('执行频率','Frequency')))+
   '<div class="qPair" id="qDates">'+input('clock',ui31('本机时间','Local time'),'17:00','time')+input('date',ui31('执行日期','Date'),'','date')+'</div>'+
   selectField('mode',d.workflow?[['flow',ui31('执行已保存的工作流','Run saved workflow')]]:[['plan',ui31('到点只规划，等我确认','Plan and wait for approval')],['auto',ui31('按固定范围自动新建','Auto-create within scope')]],ui31('授权方式','Permission'))+
   '<div id="qPlan">'+goal+'</div><div id="qAuto" class="qForm">'+auto+'</div>'+
   ui31('<details id="qLimits"><summary>游戏与资源限制</summary><div class="qForm">','<details id="qLimits"><summary>Game and resource limits</summary><div class="qForm">')+
   input('game',ui31('额外避让的游戏进程','Additional game process'),ui31('例如 Game.exe','Example Game.exe'))+pair(input('cpu',ui31('CPU 达到 (%)','CPU threshold (%)'),'','number','required min="10" max="99"'),input('ram',ui31('内存达到 (%)','Memory threshold (%)'),'','number','required min="10" max="99"'))+
   '</div></details></div>',ui31('核对计划','Review plan'),v=>{
    qDraft={...(d.workflow?{workflow:d.workflow,epoch:d.epoch,fingerprint:d.fingerprint}:{}),...v,cpu:+v.cpu,ram:+v.ram};qSend('preview',{spec:qDraft})
   });
 const form=$('#popup form'),a=form.elements;
 for(const [k,v] of Object.entries({clock:'17:00',cpu:85,ram:90,prefix:ui31('日报','Daily'),...d}))if(a.namedItem(k))a.namedItem(k).value=v;
 function update(){
   const auto=a.mode.value==='auto';
   $('#qPlan').hidden=auto||!!d.workflow;$('#qAuto').hidden=!auto;
   for(const k of ['source','group','measure','prefix'])a[k].required=auto;
   a.goal.required=!auto&&!d.workflow;
   $('#qDates').hidden=a.when.value==='now';
   a.clock.required=a.when.value!=='now';
   a.date.parentElement.hidden=a.when.value!=='once';a.date.required=a.when.value==='once';
 }
 a.when.onchange=a.mode.onchange=update;update()
}
function scheduleScope(s){
 const rows=[[ui31('时间','Time'),qTime(s)],[ui31('延后条件','Defer when'),ui31('幻兽帕鲁','Palworld')+(s.game?'、'+s.game:'')+ui31(' 运行中，或 CPU ≥ ',' is running or CPU ≥ ')+s.cpu+ui31('%、内存 ≥ ','%, RAM ≥ ')+s.ram+'%']];
 if(s.mode==='flow')rows.push(...studioScope(s));
 else if(s.mode==='auto')rows.push([ui31('固定来源','Fixed source'),s.source+(s.link?' → '+s.link+' → '+s.follow:'')],[ui31('范围','Scope'),ui31('读取运行时的内容，按','Read current contents and group by')+s.group+ui31('合计','Sum')+s.measure+'。'+(s.source.toLowerCase().endsWith('.xlsx')?'':ui31('仅用 Chrome 读取本地网页。','Read local pages in Chrome only.'))],[ui31('交付','Delivery'),s.prefix+ui31('-日期-时间-计划编号 / ','-date-time-schedule ID / ')+({sheet:'汇总.xlsx',word:'汇总.xlsx、报告.docx',pack:'汇总.xlsx、报告.docx、归档.zip'})[s.out]]);
 else rows.push([ui31('到点只规划','Plan when due'),s.goal]);
 return '<div class="qScope"><h2>'+esc(s.name)+'</h2>'+rows.map(([k,v])=>'<div><small>'+esc(k)+'</small>'+esc(v)+'</div>').join('')+'</div>'
}
function scheduleConfirm(d){
 const s=d.spec,auto=s.mode!=='plan';
 popup(ui31('核对计划','Review plan'),scheduleScope(s)+'<div class="note">'+(auto?ui31('授权每轮读取上述固定路径并在工作区新建文件。来源内容可随时间变化。不会覆盖、删除或外发。','Allow each run to read these fixed paths and create files in Workspace. Source contents may change. No overwrites, deletion or external sending.'):ui31('仅按工作区名称和技能清单规划。读取内容及新建文件仍需单独审批。','Plan using filenames and skills only. Reading and creation need separate approval.'))+'</div>'+
 ui31('<button type="button" class="btn" data-a="sched" data-cmd="edit">返回修改</button>','<button type="button" class="btn" data-a="sched" data-cmd="edit">Back to edit</button>'),auto?ui31('授权并加入队列','Authorize and queue'):ui31('确认只规划','Confirm plan only'),()=>{qDraft=null;if(s.mode==='flow'){page='schedule';nav();draw(true)}qSend('accept',{ticket:d.ticket})})
}
document.addEventListener('click',ev=>{
 const el=ev.target.closest('[data-a=sched]');if(!el)return;
 const cmd=el.dataset.cmd,id=Number(el.dataset.id);
 if(cmd==='new'||cmd==='edit')return scheduleForm(cmd==='new'&&qDraft?.workflow?{}:qDraft||{});
 if(cmd==='tray')return post('background');
 if(cmd==='scope')return popup(ui31('授权详情','Permission details'),scheduleScope(scheduleData.rules.find(x=>x.id===id).spec));
 if(cmd==='retire'||cmd==='skip')return popup(cmd==='skip'?ui31('取消本轮','Cancel run'):ui31('停用计划','Disable schedule'),ui31('<p>尚未发布的工作会在下一次检查时停止，已生成的文件会保留。</p>','<p>Unpublished work stops at the next check. Completed files remain.</p>'),ui31('确认','Confirm'),()=>qSend(cmd,{id}));
 qSend(cmd,{id})
});
