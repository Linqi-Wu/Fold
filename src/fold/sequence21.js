'use strict';
function showSequence(){
 if(!leaveAdapt())return false;
 page='teach';
 if(!teachIdle()){seqPanel=false;nav();draw(true);notify(ui31('请先结束单窗口示教','End single-window teaching first'),true);return false}
 seqPanel=true;seqError='';nav();draw(true);
 if(!['idle','failed'].includes(seqData.state)){notify(ui31('请先完成本次参数示教','Complete this parameter demonstration first'),true);return false}
 return true
}
const seqBtn=(op,text,main=false,id=0)=>btn('teachSeq',text,main?'primary':'','','data-seq="'+op+'" data-id="'+id+'"');
const seqSend=(cmd,extra={})=>{
 if(busy)return;
 seqError='';busy=true;phase=ui31('正在核对参数与窗口','Checking parameters and windows');draw();post('sequence',{cmd,ticket:seqData.ticket,...extra})
};
const seqInput=(key,text,hint='',value='',optional=false)=>'<label>'+esc(text)+'<input type="text" autocomplete="off" maxlength="200" name="'+key+'" placeholder="'+esc(hint)+'" value="'+esc(value)+'" '+(optional?'':'required')+'></label>';
const seqRow=(k,v)=>'<div class="x21row"><small>'+esc(k)+'</small><b>'+esc(v)+'</b></div>';
const seqSummary=d=>{
 const t=d.table||{};
 return (t.group?seqRow(ui31('明细表','Details'),t.pattern||ui31('每次填写文件名','Enter filename on each run'))+seqRow(ui31('汇总','Summary'),ui31('按','Group by')+t.group+ui31('合计','Sum')+t.measure)+
 (t.datecol?seqRow(ui31('日期列','Date column'),t.datecol):'')+(t.filtercol?seqRow(ui31('筛选列','Filter column'),t.filtercol):''):'')+seqRow(ui31('新目录','New folder'),d.output)
};
function sequenceSetup(){
 const choices=(teachData.library||[]).filter(r=>r.active&&r.path.length).map(r=>[r.id,r.name+' · '+r.app]);
 const slot=(letter)=>ui31('<fieldset class="x21set"><legend>窗口 ','<fieldset class="x21set"><legend>Window ')+letter+'</legend>'+
  selectField('skill'+letter,[...(letter==='B'?[['-1',ui31('仅用窗口 A','Window A only')]]:[]),[0,ui31('由我演示','Demonstrate manually')],...choices],ui31('操作方式','Method'))+
  '<div id="demo'+letter+'">'+seqInput('title'+letter,ui31('完整窗口标题','Exact window title'),letter==='A'?ui31('观测台','Monitor'):ui31('库存分析','Inventory'))+
  seqInput('goal'+letter,ui31('此窗口的目标','Goal for this window'),letter==='A'?ui31('读取“采样次数”和“在线设备”','Read sample count and online devices'):ui31('读取“合计”','Read the total'))+'</div></fieldset>';
 const table='<div id="x21table">'+seqInput('pattern',ui31('文件名模板（可留空，每次填写）','Filename template (optional)'),ui31('销售-{日期}.xlsx','Sales-{日期}.xlsx'),'',true)+
  '<div class="x21pair">'+seqInput('group',ui31('分组列','Group by'),ui31('渠道','Channel'))+seqInput('measure',ui31('求和列','Column to sum'),ui31('金额','Amount'))+
  seqInput('datecol',ui31('日期列（选填）','Date column (optional)'),ui31('日期','Date'),'',true)+seqInput('filtercol',ui31('精确筛选列（选填）','Exact filter column (optional)'),ui31('门店','Store'),'',true)+'</div></div>';
 popup(ui31('新建参数示教','Teach with parameters'),ui31('<p class="small">按 A、B 顺序分别观察。也可组合已保存的桌面技能。请使用无敏感信息、无自动提交的窗口。</p>','<p class="small">Observe A then B, or combine saved desktop skills. Use windows without sensitive content or automatic submission.</p>')+
  slot('A')+slot('B')+selectField('withTable',[[0,ui31('仅汇总窗口结果','Window results only')],[1,ui31('搭配工作区 Excel 明细表','Add an Excel table from Workspace')]],ui31('日报来源','Report source'))+table+
  seqInput('output',ui31('新目录模板','New folder template'),ui31('日报-{日期}','Daily-{日期}'),ui31('日报-{日期}','Daily-{日期}'))+
  ui31('<p class="small">模板支持 {日期}，指定筛选列后还可用 {关键词}。模板会随技能保存。不要填入个人数据。日期列留空时，日期仅用于文件名和报告标记。</p>','<p class="small">Templates support {日期} for date and {关键词} for filter text. They are saved with the skill. Avoid private data. Without a date column the date labels files and reports only.</p>'),
  ui31('核对规则','Review rules'),v=>{
   const roles=[];
   for(const k of ['A','B']){
    const skill=Number(v['skill'+k]);
    if(skill<0)continue;
    roles.push({skill,title:skill?'':v['title'+k].trim(),goal:skill?'':v['goal'+k].trim()})
   }
   const t={};
   if(v.withTable==='1')for(const key of ['group','measure','datecol','filtercol','pattern'])t[key]=v[key].trim();
   seqSend('prepare',{roles,table:t,output:v.output.trim()})
  });
 const f=$('#popup form');
 const link=(field,id,val)=>{
  const el=f.elements[field],div=$(id);
  const update=()=>{div.hidden=el.value!==val;div.querySelectorAll('input').forEach(x=>x.disabled=div.hidden)};
  el.onchange=update;update()
 };
 link('skillA','#demoA','0');link('skillB','#demoB','0');link('withTable','#x21table','1')
}
function sequenceBind(id,suggest=false){
 const d=id?seqData.library.find(r=>r.id===id):seqData;
 if(!d)return;
 const v=suggest?seqData.suggestion.params:id?{}:seqData.params||{};
 const t=d.table||{};
 const input=d.roles.map((r,i)=>seqInput('role'+i,ui31('窗口 ','Window ')+r.role+'　'+r.app,ui31('完整窗口标题','Exact window title'),id?'':seqData.titles?.[i]||r.title||'')+
 '<p class="small">'+esc(r.steps.join(' → ')+'　·　'+r.goal)+'</p>').join('');
 popup(id?ui31('复用 · ','Reuse · ')+esc(d.name):ui31('本次回放参数','Replay parameters'),
 (suggest?'<p class="note">'+esc(seqData.suggestion.request)+'</p>':'')+
 ui31('<p class="small">先让各窗口回到示教起点。窗口标题只用于本次授权。请核对全部参数，尤其是自动填写的内容。</p>','<p class="small">Reset windows to the starting point. Titles apply only to this permission. Review every parameter, especially filled values.</p>')+input+
 seqInput('date',ui31('日期','Date'),ui31('今天、昨天或 YYYY-MM-DD','YYYY-MM-DD, 今天 or 昨天'),v.date||'今天')+
 (t.filtercol?seqInput('word',ui31('筛选「','Filter “')+t.filtercol+'」',ui31('完整匹配','Exact match'),v.word):'')+
 (t.group?seqInput('source',ui31('明细表','Details')+(t.pattern?ui31('（留空按模板）','(blank for template)'):''),t.pattern||ui31('工作区内 .xlsx 路径','Workspace .xlsx path'),v.source,!!t.pattern):'')+
 seqInput('dest',ui31('本次新目录（留空按模板）','New folder (blank for template)'),d.output,v.dest,true)+
 '<p class="small">'+esc(t.datecol?ui31('按「','Use “')+t.datecol+ui31('」筛选日期。','” to filter dates.'):ui31('未指定日期列，不按日期筛选行。','No date column specified. All dates included.'))+ui31('下一步仅核对参数和窗口身份。</p>','Next, check parameters and window identities only.</p>'),
 ui31('预览本次任务','Preview task'),m=>seqSend(id?'use':'bind',{id,titles:d.roles.map((r,i)=>m['role'+i].trim()),params:{date:m.date.trim(),word:(m.word||'').trim(),source:(m.source||'').trim(),dest:m.dest.trim()}}))
}
function sequenceView(){
 const d=seqData,s=d.state,a=seqBtn,initial=['idle','failed'].includes(s),playing=['running','step','confirm'].includes(s),done=s==='verified';
 const head=title(ui31('参数与跨窗口示教','Parameters and multiple windows'),ui31('固定任务步骤，每次重新指定窗口和数据。','Keep steps fixed. Choose windows and data for each run.'),initial?'<div class="qButtons">'+a('back',ui31('单窗口示教','Single window'))+btn('teachAdapt',ui31('智能适配','Adapt skill'))+a('new',ui31('新建参数示教','Teach with parameters'),true)+'</div>':badge(({scope:ui31('待确认','Awaiting confirmation'),observing:ui31('正在观察','Observing'),paused:ui31('观察已暂停','Observation paused'),draft:ui31('路径草稿','Draft route'),confirm:ui31('回放待授权','Replay needs permission'),running:ui31('正在回放','Replaying'),step:ui31('回放已暂停','Replay paused'),verified:ui31('核验通过','Verified')})[s]))+
 (seqError?'<div class="note pError">'+esc(seqError)+'</div>':'');
 const library=ui31('<section class="qBlock"><h2>参数技能</h2>','<section class="qBlock"><h2>Parameterized skills</h2>')+(d.library.map(v=>'<div class="qLine"><div><b>'+esc(v.name)+'</b> '+badge(!v.available?ui31('依赖不可用','Dependency unavailable'):v.active?ui31('可复用','Reusable'):ui31('已停用','Disabled'))+
 '<small>'+esc(v.roles.map(r=>r.app).join(' → '))+ui31('　·　复用 ','　· Reuse ')+v.uses+ui31(' 次</small>',' calls</small>')+esc(v.table?.group?ui31('按','Group by')+v.table.group+ui31('合计','Sum')+v.table.measure:ui31('窗口读数','Window reading'))+'　'+esc(v.output)+'</div><div class="qButtons">'+
 (v.active&&v.available?a('use',ui31('填写参数','Set parameters'),true,v.id):'')+a('toggle',v.active?ui31('停用','Disable'):ui31('启用','Enable'),false,v.id)+'</div></div>').join('')||ui31('<p class="qEmpty">完成验证后，可把固定步骤保存到这里。</p>','<p class="qEmpty">Save verified steps here.</p>'))+'</section>';
 if(initial){
  const idea=d.suggestion,r=idea&&d.library.find(v=>v.id===idea.id);
  const intro=r?ui31('<section class="qBlock"><h2>建议复用「','<section class="qBlock"><h2>Suggested reuse “')+esc(r.name)+'」</h2><p>'+esc(idea.request)+'</p><p>'+esc(Object.values(idea.params).filter(Boolean).join('　·　'))+'</p>'+a('suggest',ui31('核对参数','Review parameters'),true,r.id)+' '+a('clear',ui31('取消','Cancel'))+'</section>':
  ui31('<section class="sIntro"><small>操作示教　 /　 多窗口</small><p>演示一次报表路径，换日期、换文件后继续用。</p><div class="row spread"><span>支持两个窗口和一份 Excel 明细表。观察时只读取指定窗口的控件名称与状态。</span>','<section class="sIntro"><small>Teach / Multiple windows</small><p>Demonstrate once, then change dates or files.</p><div class="row spread"><span>Use two windows and one Excel table. Observation reads only control names and states in selected windows.</span>')+a('new',ui31('配置窗口','Set up windows'))+'</div></section>';
  return head+intro+'<div class="tCards">'+[['01',ui31('逐个示范','Demonstrate in turn'),ui31('依次授权 A 和 B，或直接选择已核验的桌面技能。','Authorize A and B in sequence or select verified desktop skills.')],['02',ui31('填写参数','Set parameters'),ui31('日期、文件、筛选词和新目录可以每次调整。','Adjust dates, files, filters and output folders for each run.')],['03',ui31('核对交付','Review delivery'),ui31('检查读数与汇总，再决定是否保存规则或新建归档。','Check totals and readings before saving rules or creating an archive.')]].map(([n,k,v])=>'<div class="qBlock"><small>'+n+'</small><h2>'+k+'</h2><p>'+v+'</p></div>').join('')+'</div>'+library
 }
 const phase=['scope','observing','paused'].includes(s)?d.index:done?4:playing?3:2;
 const path='<div class="tStages">'+[ui31('窗口 A','Window A'),d.roles.length===2?ui31('窗口 B','Window B'):ui31('单窗口','Single window'),ui31('参数设置','Parameters'),ui31('回放核对','Verify replay'),ui31('保存复用','Save for reuse')].map((v,i)=>'<span class="'+(i===phase?'tOn':'')+'">'+v+'</span>').join('')+'</div>';
 const cards=d.roles.map((r,i)=>{
  const row=d.results[i],proof=(d.verified||[]).filter(v=>v.role===r.role);
  return '<section class="qBlock x21card"><div class="row spread"><h2>'+r.role+'　'+esc(r.app)+'</h2>'+badge(row?ui31('已核验','Verified'):r.skill?ui31('已有技能','Existing skills'):d.index===i&&phase<2?ui31('本次示范','Current demo'):r.steps.length+ui31(' 步',' steps'))+'</div>'+
  '<p>'+esc(d.titles?.[i]||r.title||ui31('回放前指定窗口','Choose replay windows'))+'　·　'+esc(r.goal)+'</p>'+
  (r.steps.map((v,j)=>'<div class="x21step"><span>'+(j+1)+'</span><b>'+esc(v)+'</b><small>'+serviceText(proof[j]?.model||(playing?ui31('待核验','Needs verification'):ui31('已记录','Recorded')))+'</small></div>').join('')||ui31('<p class="qEmpty">等待演示导航</p>','<p class="qEmpty">Waiting for navigation</p>'))+
  (row?'<div class="tResults">'+row.values.map(v=>'<div class="tMetric"><span>'+esc(v.name)+'</span><b>'+esc(v.value)+'</b></div>').join('')+'</div>':'')+'</section>'
 }).join('');
 let act='';
 if(s==='scope')act=a('start',ui31('同意观察窗口 ','Allow observation ')+d.roles[d.index].role,true);
 if(s==='observing')act=a('finish',ui31('结束本窗口示范','End window demo'),true)+a('pause',ui31('暂停','Pause'));
 if(s==='paused')act=a('resume',ui31('继续观察','Resume observation'),true);
 if(s==='draft')act=a('bind',ui31('填写参数','Set parameters'),true);
 if(s==='confirm'||s==='step')act=a('run',s==='step'?ui31('继续回放','Resume replay'):ui31('授权回放','Allow replay'),true)+a('step',ui31('只走一步','Single step'))+(s==='confirm'?a('bind',ui31('调整参数','Edit parameters')):'');
 if(s==='running')act=btn('holdReplay',ui31('暂停回放','Pause replay'));
 if(done)act=(!d.origin&&!d.saved?a('save',ui31('保存参数技能','Save parameter skill'),true):'')+(!d.delivered?a('publish',ui31('新建并归档','Create archive'),true):'');
 if(s!=='running')act+=a('clear',done?ui31('完成','Done'):ui31('取消','Cancel'));
 const p=d.params,t=d.table||{},total=d.tableResult;
 const panel=(p?seqRow(ui31('日期','Date'),p.date)+(p.source?seqRow(ui31('来源','Source'),p.source)+seqRow(ui31('日期列','Date column'),t.datecol||ui31('不筛选','No filter'))+seqRow(ui31('分组求和','Group and sum'),t.group+' / '+t.measure):'')+
 (p.word?seqRow(t.filtercol,p.word):'')+seqRow(ui31('新目录','New folder'),p.dest):seqSummary(d))+
 (total?'<div class="x21sum">'+seqRow(ui31('匹配明细','Matching rows'),total.count+ui31(' 行',' rows'))+total.rows.map(r=>seqRow(...r)).join('')+seqRow(ui31('合计','Sum'),total.total)+'</div>':'');
 return head+path+'<div class="sGrid"><div>'+cards+'</div><aside class="qBlock"><h2>'+(p?ui31('本次参数','Arguments'):ui31('固定规则','Fixed rules'))+'</h2>'+panel+
 '<p class="tMessage">'+(busy?'<span class="spin"></span> ':'')+serviceText(d.message)+'</p>'+
 (d.saved?ui31('<p class="small">参数技能已保存</p>','<p class="small">Parameter skill saved</p>'):'')+(d.delivered?'<p class="small">Workspace / '+esc(p.dest)+'</p>':'')+
 '<p class="sTip">'+(phase<2?ui31('每步等到界面识别后再继续。每个窗口最长五分钟。','Wait for detection after each step. Up to five minutes per window.'):playing?ui31('只对指定窗口截图并导航。写文件需另行确认。','Capture and navigate selected windows only. Writes require separate confirmation.'):done?'汇总.xlsx　报告.docx　归档.zip':ui31('请将所有窗口恢复原始状态。','Reset all windows first.'))+'</p><div class="qButtons">'+act+'</div></aside></div>'
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a]');if(!b||b.disabled)return;
 const d=seqData,{a,seq:cmd}=b.dataset,id=Number(b.dataset.id);
 if(a==='teachParam')return showSequence();
 if(a!=='teachSeq'||busy)return;
 if(cmd==='back'){seqPanel=false;draw(true);return}
 if(cmd==='new')return sequenceSetup();
 if(cmd==='use'||cmd==='suggest'||cmd==='bind')return sequenceBind(cmd==='bind'?0:id,cmd==='suggest');
 if(cmd==='toggle')return seqSend(cmd,{id,active:!d.library.find(r=>r.id===id).active});
 if(cmd==='save')return popup(ui31('保存参数技能','Save parameter skill'),field('name',ui31('技能名','Skill name'),ui31('销售巡检','Sales check'),24)+seqSummary(d)+
 '<div class="note pre">'+esc(d.roles.map(r=>r.app+'　'+r.steps.join(' → ')+'　'+r.goal).join('\n'))+ui31('</div><p class="small">将保存上述名称、列规则、模板和步骤。请确认其中没有隐私。窗口标题、本次输入和读数不会另存为参数。</p>','</div><p class="small">Save these names, column rules, templates and steps. Check for private data. Window titles, current inputs and readings are excluded from parameters.</p>'),ui31('确认保存','Confirm save'),m=>seqSend('save',{name:m.name.trim()}));
 if(cmd==='publish')return popup(ui31('核对新建文件','Review files to create'),'<p>Workspace / '+esc(d.params.dest)+'</p><div class="note pre">'+esc([d.params.date,d.params.source,d.params.word,d.tableResult?ui31('合计 ','Sum ')+d.tableResult.total:'',...d.results.flatMap(r=>r.values.map(v=>r.role+'　'+v.name+'　'+v.value))].filter(Boolean).join('\n'))+'</div><p>'+esc(d.files.join('、'))+ui31('</p><p class="small">仅使用本次核验快照。若目标目录已存在，不会覆盖。</p>','</p><p class="small">Use this verified snapshot only. Existing folders are left unchanged.</p>'),ui31('同意新建并归档','Allow creation and archive'),()=>seqSend('publish'));
 seqSend(cmd)
});
