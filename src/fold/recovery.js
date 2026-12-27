function incidentList(items,dates=false){
 return '<div class="rList">'+items.map(x=>'<div class="rLine"><div><b>'+esc(x.stage)+'</b><small>'+serviceText(x.via)+'</small></div><div><b>'+esc(x.cause)+'</b><span>'+esc(x.action)+'</span></div><div>'+badge(x.status)+(dates?'<small>'+esc(x.stamp.slice(5,16))+'</small>':'')+'</div></div>').join('')+'</div>'
}
function recoveryStrip(d){
 if(!d.diagnostics?.length)return '';
 const rows=d.diagnostics;
 return ui31('<section class="note rStrip"><div class="row spread"><b>本次诊断　','<section class="note rStrip"><div class="row spread"><b>Current diagnosis　')+rows.length+'</b>'+btn('page',ui31('诊断与恢复','Recovery'),'','arrow','data-key="rescue"')+'</div>'+
   incidentList(rows.slice(-3))+(d.kept?.length&&d.state==='preview'?ui31('<small>将继续使用已验证的 ','<small>Continue using verified ')+esc(d.kept.join('、'))+'</small>':'')+'</section>';
}
function renameView(d){
 return title(ui31('目录已被占用','Folder already exists'),ui31('已暂停交付，原目录内的文件保持不变。','Delivery paused. Existing files are unchanged.'),badge(ui31('等待确认','Awaiting confirmation')))+
  (pipeError?'<div class="note pError">'+esc(pipeError)+'</div>':'')+
  ui31('<div class="pGrid"><div class="note rRename"><h2>选择新的交付目录</h2><div class="pLine"><small>原目录</small><b>','<div class="pGrid"><div class="note rRename"><h2>Choose another output folder</h2><div class="pLine"><small>Original folder</small><b>')+esc(d.dest)+'</b></div>'+
  ui31('<div class="pInfo"><small>建议新建</small><h2>Workspace / ','<div class="pInfo"><small>Suggested folder</small><h2>Workspace / ')+esc(d.alternative)+'</h2></div>'+
  ui31('<p class="small">本次已核验 ','<p class="small">Verified ')+d.kept.length+ui31(' 个文件。选择新目录后仍需确认新建，原审批时限不变。</p>',' files. Creation needs confirmation for the new folder. The original approval deadline remains.</p>')+
  (d.kept.length?'<div class="rFiles">'+d.kept.map(s=>badge(s)).join('')+'</div>':'')+
  '<div class="actionline">'+btn('pipeMove17',ui31('选用新目录','Use new folder'),'primary','arrow')+btn('pipeClear',ui31('取消本次交付','Cancel delivery'))+'</div></div>'+
  ui31('<div class="note"><h3>本次诊断</h3>','<div class="note"><h3>Current diagnosis</h3>')+incidentList(d.diagnostics)+'</div></div>'
}
function recoveryView(){
 const d=pipeData,r=d.recovery||{policies:[],history:[]};
 const back=btn('page',ui31('返回组合','Back to sequence'),'','arrow','data-key="pipe"');
 const mode={normal:ui31('原生优先','Prefer native'),learned:ui31('备用库优先','Prefer fallback'),probe:ui31('下次复检原生','Retry native next'),paused:ui31('已暂停学习','Learning paused')};
 const cards=r.policies.map(p=>'<div class="note rCard"><div class="row spread"><h2>'+esc(p.app)+'</h2>'+badge(mode[p.mode])+'</div>'+
  '<div class="rScore">'+[[p.verified,ui31('备用恢复','Fallback recovery')],[p.total,ui31('经验复用','Reuse experience')],[p.probes,ui31('原生复检','Recheck native')]].map(([n,k])=>'<div><strong>'+n+'</strong><small>'+k+'</small></div>').join('')+'</div>'+
  '<div class="row spread"><small>'+esc(p.library)+' · '+(p.active?ui31('当前证据 ','Current evidence ')+p.count+' / 2':ui31('不再累积或采用偏好','Stop learning and using preferences'))+'</small>'+
  btn('pipePolicy',p.active?ui31('暂停学习','Pause learning'):ui31('恢复学习','Resume learning'),'','','data-kind="'+p.kind+'"')+'</div></div>').join('');
 return title(ui31('诊断与恢复','Recovery'),ui31('查看跨应用任务的异常、已核验的处置和下次执行方式。','Review cross-app failures, verified fixes and next actions.'),back)+
  ui31('<div class="rBanner"><b>两次验证后复用，两次复用后复检</b><p>按应用分别学习，只有成功交付才增加经验。故障记录只保留类别和处置，不保存材料内容、窗口名称或授权。</p></div>','<div class="rBanner"><b>Reuse after two checks, recheck after two reuses</b><p>Learn separately per app after successful delivery. Only failure category and resolution are stored. No content, window names or permissions.</p></div>')+
  '<section class="grid2 rCards">'+cards+'</section>'+
  (d.diagnostics?.length&&['rename17','preview','writing','reading'].includes(d.state)?ui31('<section class="note"><h3>当前任务</h3>','<section class="note"><h3>Current task</h3>')+incidentList(d.diagnostics)+'</section>':'')+
  ui31('<section class="note"><div class="row spread"><h2>最近的处理记录</h2><small>最多展示 16 条</small></div>','<section class="note"><div class="row spread"><h2>Recent actions</h2><small>Up to 16 entries</small></div>')+
  (r.history.length?incidentList(r.history,true):ui31('<p class="small rNothing">暂无记录。下次发生故障或复用经验时会在这里显示。</p>','<p class="small rNothing">No records yet. Future failures and reused solutions appear here.</p>'))+'</section>'
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a]');if(!b||busy||b.disabled)return;
 if(b.dataset.a==='pipeMove17')pipeSend('rename17',{ticket:pipeData.ticket,dest:pipeData.alternative});
 if(b.dataset.a==='pipePolicy'){
  const p=pipeData.recovery.policies.find(t=>t.kind===b.dataset.kind);
  const active=!p.active;
  popup((active?ui31('恢复','Restore'):ui31('暂停','Pause'))+esc(p.app)+ui31(' 路径学习',' Route learning'),ui31('<p>本次切换会重置当前偏好，保留历史记录和累计次数。','<p>Changing this resets the active preference and preserves history and counts.')+(active?ui31('将重新积累验证结果。','New checks will accumulate.'):ui31('暂停期间仍可在本次任务内使用安全的备用方式。','Safe fallbacks remain available within the current task while paused.'))+'</p>',active?ui31('恢复学习','Resume learning'):ui31('暂停学习','Pause learning'),()=>pipeSend('policy17',{kind:p.kind,active}));
 }
});
