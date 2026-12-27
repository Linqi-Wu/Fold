'use strict';
const adaptIdle=()=>['idle','failed'].includes(adaptData.state);
function leaveAdapt(){
 if(adaptPanel&&!adaptIdle()){page='teach';nav();draw();notify(ui31('请先完成当前智能适配','Finish the current adaptation first'),true);return false}
 adaptPanel=false;return true
}
const adaptBtn=(op,label,main=false,r=null)=>btn('teachAdaptive',label,main?'primary':'','',
 'data-adapt="'+op+'"'+(r?' data-kind="'+r.kind+'" data-id="'+r.id+'"':''));
function sendAdapt(cmd,extra={}){
 if(busy)return;
 busy=true;adaptError='';phase=ui31('正在核对技能与页面','Checking skill and page');draw();
 post('adapt',{cmd,ticket:adaptData.ticket,...extra})
}
function openAdapt(name=''){
 page='teach';nav();
 if(!teachIdle()||!['idle','failed','verified'].includes(seqData.state)){draw(true);return notify(ui31('请先结束当前示教','End the current demonstration first'),true)}
 adaptPanel=true;adaptError='';draw(true);
 if(name&&adaptIdle()){
  const matches=adaptData.library.filter(r=>r.name===name);
  if(matches.length!==1)return notify(ui31('请从列表中选择唯一的技能','Choose exactly one skill'),true);
  sendAdapt('find',{kind:matches[0].kind,id:matches[0].id})
 }
}
function adaptInspect(d){
 const t=d.table||{},seq=d.kind==='sequence';
 const fields=d.roles.map((r,i)=>{
  const list=r.options.map((title,j)=>[j,title]);
  if(list.length>1)list.unshift(['',ui31('请选择一个窗口','Choose a window')]);
  return selectField('pick'+i,list,ui31('窗口 ','Window ')+r.role+' · '+esc(r.app))
 }).join('');
 const args=seq?seqInput('date',ui31('日期','Date'),ui31('今天、昨天或 YYYY-MM-DD','YYYY-MM-DD, 今天 or 昨天'),'今天')+
 (t.filtercol?seqInput('word',ui31('精确筛选「','Exact match “')+t.filtercol+'」',ui31('本次关键词','Keyword')):'')+
 (t.group?seqInput('source',ui31('Excel 文件','Excel file'),t.pattern||ui31('工作区内 .xlsx 路径','Workspace .xlsx path'),'',!!t.pattern):'')+
 seqInput('dest',ui31('新目录（留空按模板）','New folder (blank for template)'),d.output,'',true):'';
 popup(ui31('核对窗口与范围','Review window and scope'),fields+args+
 ui31('<p class="small">本次仅比对指定窗口的控件名称与状态，暂不截图、导航或写文件。请确认窗口不含敏感信息，切换页面不会自动提交。</p>','<p class="small">Compare control names and states only. No screenshots, navigation or file writes yet. Confirm that the window has no sensitive data and navigation will not submit anything.</p>'),
 ui31('同意识别页面','Allow detection'),m=>sendAdapt('inspect',{picks:d.roles.map((r,i)=>Number(m['pick'+i])),
 params:seq?{date:m.date.trim(),word:(m.word||'').trim(),source:(m.source||'').trim(),dest:m.dest.trim()}:null}))
}
const diffLine=x=>ui31('<div class="adDiff"><small>窗口 ','<div class="adDiff"><small>Window ')+esc(x.role)+ui31('　入口变化</small><b>','　Entry changed</small><b>')+esc(x.old)+'　→　'+esc(x.new)+'</b></div>';
const adaptPaths=paths=>paths.map((p,i)=>'<div class="adRoute">'+'AB'[i]+'　'+esc(p.join(' → '))+'</div>').join('');
function adaptView(){
 const d=adaptData,s=d.state,a=adaptBtn,initial=adaptIdle(),verified=s==='verified',finding=s==='choose';
 const head=title(ui31('智能适配','Adapt skill'),ui31('识别当前页面，只执行剩余步骤。原版技能始终保留。','Detect this page and run only the remaining steps. The original skill stays available.'),initial?btn('teachAdaptive',ui31('返回示教','Back to Teach'),'','','data-adapt="back"'):badge('V'+d.rev+(d.name?'　'+d.name:'')))+
 (adaptError?'<div class="note pError">'+esc(adaptError)+'</div>':'');
 if(initial)return head+ui31('<section class="sIntro"><small>桌面技能　 /　 参数技能</small><p>软件已经打开？从当前页面继续。</p><span>先查找同一程序的可用窗口，确认后再识别页面。入口改名时，逐项核对候选路径。</span></section>','<section class="sIntro"><small>Desktop / Parameterized skills</small><p>Resume from the current page.</p><span>Find windows of the same app and approve detection. Check each alternative if an entry was renamed.</span></section>')+
 ui31('<section class="qBlock"><h2>可用技能</h2>','<section class="qBlock"><h2>Available skills</h2>')+(d.library.map(r=>'<div class="qLine"><div><b>'+esc(r.name)+'</b> '+badge('V'+r.rev)+'<small>'+esc((r.kind==='desktop'?ui31('桌面技能','Desktop skills'):ui31('参数技能','Parameterized skills'))+'　·　'+r.apps.join(' → ')+ui31('　·　复用 ','　· Reuse ')+r.uses+ui31(' 次',' calls'))+'</small>'+adaptPaths(r.paths)+'</div><div class="qButtons">'+a('history',ui31('版本记录','Version history'),false,r)+a('find',ui31('查找窗口','Find windows'),true,r)+'</div></div>').join('')||
 ui31('<p class="qEmpty">暂无启用的多步技能。先在操作示教中保存一条已验证的路径。</p>','<p class="qEmpty">No active multi-step skills. Save a verified route under Teach.</p>'))+'</section>';
 const ref={kind:d.kind,id:d.key};
 if(s==='history')return head+ui31('<section class="qBlock"><div class="row spread"><h2>版本记录</h2>','<section class="qBlock"><div class="row spread"><h2>Version history</h2>')+a('clear',ui31('完成','Done'))+'</div><p class="small">'+serviceText(d.message)+'</p>'+
 d.versions.map(v=>'<div class="qLine"><div><b>V'+v.rev+'</b> '+(v.rev===d.rev?badge(ui31('当前版本','Current version')):'')+'<small>'+esc(v.parent?ui31('来自 V','From v')+v.parent+'　'+v.stamp:ui31('原始技能','Original skill'))+'</small>'+
 adaptPaths(v.paths)+v.changes.map(diffLine).join('')+'</div>'+(v.rev===d.rev?'':a('switch',ui31('切换到 V','Switch to v')+v.rev,false,{id:v.rev,kind:d.kind}))+'</div>').join('')+
 ui31('<p class="sTip">这里的版本仅在智能适配中使用。切换不会操作软件，已保存的其他工作流继续使用原来的路径。</p></section>','<p class="sTip">Versions apply only to adaptation. Switching takes no desktop action. Saved workflows keep their original routes.</p></section>');
 const cards=d.roles.map((r,i)=>{
  const results=d.results[i],proof=(d.verified||[]).filter(v=>v.role===r.role);
  const status=finding?r.options.length+ui31(' 个窗口',' windows'):results?ui31('已核验','Verified'):r.remaining.length?ui31('剩余 ','Remaining ')+r.remaining.length+ui31(' 步',' steps'):ui31('已到终点','At destination');
  const windows=finding?r.options.map((v,k)=>seqRow(ui31('候选 ','Candidate ')+(k+1),v)).join(''):seqRow(ui31('识别起点','Find starting point'),r.page.join(' / ')||ui31('初始页面','Initial page'));
  const rows=finding?r.steps:r.skipped.concat(r.remaining);
  const skip=finding?0:r.skipped.length;
  return '<section class="qBlock x21card"><div class="row spread"><h2>'+r.role+'　'+esc(r.app)+'</h2>'+badge(status)+'</div>'+
   '<p>'+esc(r.title?r.title+'　·　'+r.goal:r.goal)+'</p>'+windows+(r.change?diffLine({...r.change,role:r.role}):'')+
   rows.map((v,j)=>'<div class="x21step '+(j<skip?'adSkip':'')+'"><span>'+(j+1)+'</span><b>'+esc(v)+'</b><small>'+
    serviceText(finding?ui31('原路径','Original route'):j<skip?ui31('已跳过','Skipped'):proof[j-skip]?.model||ui31('待执行','Pending'))+'</small></div>').join('')+
   (results?'<div class="tResults">'+results.values.map(v=>'<div class="tMetric"><span>'+esc(v.name)+'</span><b>'+esc(v.value)+'</b></div>').join('')+'</div>':'')+'</section>'
 }).join('');
 const p=d.params,t=d.table||{},table=d.tableResult;
 let buttons='';
 if(finding)buttons=(d.roles.every(r=>r.options.length)?a('inspect',ui31('核对窗口','Check window'),true):'')+a('find',ui31('重新查找','Find again'),false,ref);
 if(s==='confirm'||s==='step')buttons=a('run',s==='step'?ui31('继续执行','Resume'):d.changes.length?ui31('确认试走新路径','Try the new route'):d.remaining?ui31('授权执行','Allow execution'):ui31('仅核验结果','Verify result only'),true)+(d.remaining?a('step',ui31('只走一步','Single step')):'');
 if(s==='running')buttons=btn('holdReplay',ui31('暂停','Pause'));
 if(verified)buttons=(d.canSave?a('promote',ui31('保存为新版本','Save new version'),true):'')+(d.canExport&&!d.delivered?a('publish',ui31('新建并归档','Create archive')):'')+a('history',ui31('版本记录','Version history'),false,ref);
 if(s!=='running')buttons+=a('clear',verified?ui31('完成','Done'):ui31('取消','Cancel'));
 const info=finding?ui31('不会自动激活窗口。若候选不唯一，请依照完整标题选择。','No window will be activated. If several match, select by full title.'):
   verified?ui31('版本只记住路径与页面特征。导出另行确认。','Versions store only routes and page features. Export requires separate confirmation.'):ui31('仅在所选窗口中核验和导航。控件、页面或程序改变时将停止。','Check and navigate only the selected window. Stop if controls, page or app change.');
 const details=d.kind==='sequence'&&p?seqRow(ui31('日期','Date'),p.date)+(p.source?seqRow(ui31('来源','Source'),p.source)+seqRow(ui31('汇总','Summary'),ui31('按','Group by')+t.group+ui31('合计','Sum')+t.measure)+seqRow(ui31('日期列','Date column'),t.datecol||ui31('不筛选','No filter')):'')+
  (p.word?seqRow(t.filtercol,p.word):'')+seqRow(ui31('新目录','New folder'),p.dest)+(table?'<div class="x21sum">'+seqRow(ui31('匹配行数','Matching rows'),table.count)+table.rows.map(r=>seqRow(...r)).join('')+seqRow(ui31('合计','Sum'),table.total)+'</div>':''):'';
 const stages=[ui31('匹配窗口','Matching windows'),ui31('核对路径','Review route'),ui31('回放验证','Verify replay'),ui31('适配结果','Adaptation result')];
 const index=finding?0:verified?3:s==='confirm'?1:2;
 return head+'<div class="tStages adStages">'+stages.map((v,i)=>'<span class="'+(index===i?'tOn':'')+'">'+(i+1)+'　'+v+'</span>').join('')+'</div>'+
  '<div class="sGrid"><div>'+cards+'</div><aside class="qBlock"><h2>'+stages[index]+'</h2>'+
  (finding?'':'<div class="adCounts">'+[[ui31('跳过','Skip'),d.skipped],[ui31('计划执行','Planned'),d.remaining],[ui31('已执行','Executed'),d.verified.length]].map(([k,v])=>'<div><small>'+k+'</small><b>'+v+'</b></div>').join('')+'</div>')+
  details+'<p class="tMessage">'+(busy?'<span class="spin"></span> ':'')+serviceText(d.message)+'</p>'+
  (d.delivered?'<p class="small">Workspace / '+esc(d.params.dest)+'</p>':'')+
  '<p class="sTip">'+info+'</p><div class="qButtons">'+buttons+'</div></aside></div>'
}
document.addEventListener('click',ev=>{
 const el=ev.target.closest('[data-a]');if(!el||el.disabled||busy)return;
 const d=adaptData,{a,adapt:cmd,kind}=el.dataset,id=Number(el.dataset.id);
 if(a==='teachAdapt')return openAdapt();
 if(a!=='teachAdaptive')return;
 if(cmd==='back'){adaptPanel=false;draw(true);return}
 if(cmd==='find'||cmd==='history')return sendAdapt(cmd,{kind,id});
 if(cmd==='inspect')return adaptInspect(d);
 if(cmd==='promote')return popup(ui31('保存并启用新版本','Save and enable version'),d.changes.map(diffLine).join('')+
  ui31('<p class="small">仅在智能适配中启用。请核对名称不含隐私。可在版本记录中切回 V','<p class="small">Applies to adaptation only. Avoid private names. Restore from history to v')+d.rev+'。</p>',ui31('确认保存','Confirm save'),()=>sendAdapt('promote'));
 if(cmd==='switch'){
  const row=d.versions.find(v=>v.rev===id);
  return popup(ui31('切换到 V','Switch to v')+id,adaptPaths(row.paths)+ui31('<p class="small">切换后，下次适配将按此版本判断当前位置。不会触发桌面操作。</p>','<p class="small">The next adaptation uses this version to find your position. Switching performs no desktop actions.</p>'),ui31('确认切换','Confirm switch'),()=>sendAdapt('switch',{revision:id}))
 }
 if(cmd==='publish')return popup(ui31('新建并归档','Create archive'),'<p>Workspace / '+esc(d.params.dest)+'</p><div class="note pre">'+esc([d.params.date,d.params.source,d.params.word,
   d.tableResult?ui31('合计 ','Sum ')+d.tableResult.total:'',...d.results.flatMap(r=>r.values.map(v=>r.role+'　'+v.name+'　'+v.value))].filter(Boolean).join('\n'))+
   '</div><p>'+esc(d.files.join('、'))+ui31('</p><p class="small">使用本次核验快照。已有目录不会覆盖。</p>','</p><p class="small">Use the verified snapshot. Existing folders will be left untouched.</p>'),ui31('确认新建','Confirm creation'),()=>sendAdapt('publish'));
 sendAdapt(cmd)
});
