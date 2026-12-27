let composeFields={};
function resetCompose(d){
 composeFields={source:d.source||'',skill:d.skill||0,title:d.title||'',link:d.link||'',group:d.group||'',measure:d.measure||''};
}
function composeTrail(d){
 const v=composeFields,plan=[...(d.planSteps||[])];
 if(d.state==='plan16'){
  if(!d.only)plan[0]=!v.source?ui31('选择明细','Choose details'):(/\.xlsx$/i.test(v.source)?ui31('工作簿','Workbook'):d.channel==='msedge'?'Edge':'Chrome')+ui31(' 读取明细',' Read details');
  if(d.desktop)plan[d.only?0:1]=(d.skills.find(s=>s.id===v.skill)?.name||ui31('选择窗口技能','Select window skill'));
 }
 return '<div class="pSteps oTrail">'+plan.map((s,i)=>'<span><small>0'+(i+1)+'</small>'+esc(s)+'</span>').join(ic('arrow'))+'</div>'
}
function composeView(d){
 const v=composeFields;
 const head=title(ui31('自主编排','Orchestration'),ui31('只使用工作区材料、已启用的只读技能与本机应用。','Use only workspace files, enabled read-only skills and local apps.'),badge(ui31('本地规划','Local planning')))+
  (pipeError?'<div class="note pError">'+esc(pipeError)+'</div>':'');
 const goal='<div class="oGoal">'+tile('chat')+'<span>'+esc(d.goal)+'</span></div>';
 const actions=(a,t,disabled=false)=>'<div class="actionline">'+(a?btn(a,t,'primary','arrow',disabled?'data-fixed="1"':''):'')+btn('pipeClear',ui31('取消','Cancel'))+'</div>';
 if(d.state==='planning16')return head+goal+ui31('<div class="note"><span class="spin"></span> 正在查找材料和可用技能…</div>','<div class="note"><span class="spin"></span> Finding files and skills…</div>');
 if(d.state==='failed')return head+(d.goal?goal:'')+ui31('<div class="note"><h3>已停止，未发布文件</h3><p>请核对材料、列名和授权范围。</p>','<div class="note"><h3>Stopped without publishing files</h3><p>Review files, column names and permissions.</p>')+actions('pipeDescribe',ui31('调整要求','Edit request'))+'</div>';
 const field=(k,name,ph,max)=>'<label>'+name+'<input autocomplete="off" data-o="'+k+'" maxlength="'+max+'" value="'+esc(v[k])+'" placeholder="'+esc(ph)+'"></label>';
 const select=(k,name,items)=>'<label>'+name+'<select data-o="'+k+ui31('"><option value="">请选择</option>','"><option value="">Choose</option>')+items.map(([id,label])=>'<option value="'+esc(id)+'" '+(id===v[k]?'selected':'')+'>'+esc(label)+'</option>').join('')+'</select></label>';
 const pair=(key,val)=>'<div class="pLine"><small>'+esc(key)+'</small><b>'+esc(val)+'</b></div>';
 const log=ui31('<div class="note"><h3>已完成</h3><ol class="pLog">','<div class="note"><h3>Completed</h3><ol class="pLog">')+d.events.map(s=>'<li>'+serviceText(s)+'</li>').join('')+'</ol></div>';
 if(d.state==='answer16'){
  const t=d.table;
  return head+goal+composeTrail(d)+ui31('<div class="pGrid"><div class="note pPanel"><div class="row spread"><h2>核验结果</h2>','<div class="pGrid"><div class="note pPanel"><div class="row spread"><h2>Verify results</h2>')+badge(ui31('只读 · 未新建文件','Read-only · No files created'))+'</div>'+
   (t?'<div class="pSum"><div><small>'+esc(t.measure)+ui31('合计</small><strong>','Sum</small><strong>')+esc(t.total)+'</strong></div><span>'+t.count+ui31(' 条明细</span></div>',' rows</span></div>')+t.rows.map(([k,n])=>pair(k,n)).join(''):'')+
   (d.metrics?.length?ui31('<h3>窗口读数</h3>','<h3>Window reading</h3>')+d.metrics.map(z=>pair(z.name,z.value)).join(''):'')+
   '<div class="actionline">'+btn('pipeDescribe',ui31('继续编排','Continue orchestration'),'primary','plus')+btn('pipeNew',ui31('完成','Done'))+ui31('</div></div><div class="pCol"><div class="note"><h3>数据来源</h3>','</div></div><div class="pCol"><div class="note"><h3>Data source</h3>')+esc([d.web||d.source,d.title].filter(Boolean).join(' · '))+'</div>'+log+'</div></div>'
 }
 if(d.state==='columns16'){
  return head+goal+composeTrail(d)+ui31('<div class="pGrid"><div class="note pPanel"><h2>请确认计算列</h2><p class="small">表头有多种解释。确认后才会继续后面的步骤。</p><div class="pForm"><div class="pPair">','<div class="pGrid"><div class="note pPanel"><h2>Confirm columns</h2><p class="small">The headers are ambiguous. Confirm before continuing.</p><div class="pForm"><div class="pPair">')+
   select('group',ui31('按哪一列分组','Group by column'),d.names.map(n=>[n,n]))+select('measure',ui31('合计哪一列','Sum column'),d.numeric.map(n=>[n,n]))+'</div></div>'+
   actions('pipeColumns16',ui31('继续核验','Continue verification'),!v.group||!v.measure||v.group===v.measure)+'</div>'+log+'</div>'
 }
 const skill=d.skills.find(s=>s.id===v.skill);
 const xlsx=/\.xlsx$/i.test(v.source),linkable=!d.only&&!xlsx&&d.linked!==false;
 const missing=(!d.only&&!v.source)||(d.desktop&&(!skill||!v.title.trim()))||(d.linked===true&&!v.link.trim());
 const maySwitch=d.switchable&&linkable;
 const dest=d.readonly?ui31('本次只在控制中心显示结果。不会新建交付文件。','Results appear only in Fold. No output files will be created.'):ui31('核对计算结果后再次确认，才会新建整个目录。','Review the calculation and confirm again before creating the folder.');
 return head+goal+composeTrail(d)+'<div class="pGrid"><div class="note pPanel"><div class="row spread"><h2>'+ (missing?ui31('补充任务信息','Add task details'):ui31('核对读取范围','Review read access'))+'</h2>'+badge(d.recipeName?ui31('复用组合','Reuse sequence'):ui31('新计划','New plan'))+'</div>'+
  '<div class="pForm">'+(d.only?'':d.source?pair(ui31('工作区来源','Workspace source'),d.source):select('source',ui31('哪个文件是这次的明细？','Which file contains the details?'),d.options.map(x=>[x,x])))+
  (linkable?(d.link?pair(ui31('点击链接','Follow link'),d.link):field('link',d.linked?ui31('链接原文','Link text'):ui31('入口页链接 · 选填','Start page link · optional'),ui31('直接读表请留空','Leave blank for direct table access'),80)):'')+
  (d.desktop?((d.skill?'':select('skill',ui31('要复用哪个只读技能？','Which read-only skill should run?'),d.skills.map(s=>[s.id,s.name+' · '+s.app])))+
    (skill?'<div class="pInfo"><b>'+esc(skill.name)+'</b>　'+esc(skill.app)+'<div>'+esc([...skill.path,skill.fields.join('、')].join(' → '))+'</div></div>':'')+
    (d.title?pair(ui31('目标窗口','Target window'),d.title):field('title',ui31('目标窗口的完整标题','Full target window title'),ui31('授权后仅在这个窗口导航并读取','Navigate and read only this window after approval'),200))):'')+
  (maySwitch?'<label class="rAllow"><input type="checkbox" id="allowSwitch" '+(v.allowSwitch?'checked':'')+ui31('>若 ','>If ')+(d.channel==='msedge'?'Edge':'Chrome')+ui31(' 无法启动，本次允许改用 ',' fails to start, allow ')+(d.channel==='msedge'?'Chrome':'Edge')+'</label>':'')+
  ui31('</div><small>仅核对过文件名与技能清单，尚未打开材料或操作窗口。</small>','</div><small>Only filenames and the skill list have been checked. No file or window has been opened.</small>')+
  actions('pipeAuthorize16',d.readonly?ui31('授权读取并回答','Allow read and reply'):ui31('授权读取并预览','Allow read and preview'),missing)+'</div>'+
  ui31('<div class="pCol"><div class="note"><h3>计划交付</h3>','<div class="pCol"><div class="note"><h3>Planned delivery</h3>')+
  (d.readonly?badge(ui31('只读','Read-only')):'<div class="pInfo"><b>Workspace / '+esc(d.dest)+'</b><div>'+esc(d.files.join('　'))+'</div></div>')+
  '<p class="small">'+dest+ui31('</p></div><div class="note"><h3>编排依据</h3>','</p></div><div class="note"><h3>Planning basis</h3>')+
  (d.recipeName?ui31('<p>已匹配「','<p>Matched “')+esc(d.recipeName)+'」</p>':'')+
  '<p class="small">'+(d.only?ui31('只需窗口读数，无需浏览器与 Office。','Only a window reading is needed. Browser and Office are unnecessary.'):d.fields?.length?ui31('按','Group by')+esc(d.fields[0])+ui31('汇总','Summary')+esc(d.fields[1])+'。':ui31('按整张明细表分组求和。读取表头后确定计算列，有歧义时会暂停询问。','Group and sum all rows. Fold checks headers and asks about ambiguous columns.'))+ui31('</p><p class="small">已检索 ','</p><p class="small">Searched ')+d.tools+ui31(' 个可用技能与组合。授权仅限本次，五分钟内有效。</p></div></div></div>',' available skills and sequences. Permission is valid for this run for five minutes.</p></div></div></div>')
}
document.addEventListener('input',e=>{
 if(e.target.id==='allowSwitch'){composeFields.allowSwitch=e.target.checked;return}
 const key=e.target.dataset.o;if(!key)return;
 composeFields[key]=key==='skill'?Number(e.target.value):e.target.value;
 if(key==='source'&&/\.xlsx$/i.test(composeFields.source))composeFields.link='';
 if(e.target.tagName==='SELECT'){draw();return}
 const b=$('[data-a=pipeAuthorize16]');
 if(b){
  const d=pipeData,v=composeFields;
  b.dataset.fixed=(!d.only&&!v.source)||(d.desktop&&(!v.skill||!v.title.trim()))||(d.linked===true&&!v.link.trim())?'1':'';
  enable();
 }
});
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a^=pipe]');if(!b||busy||b.disabled)return;
 const d=pipeData,v=composeFields;
 switch(b.dataset.a){
 case 'pipeDescribe':
  popup(ui31('用一句话编排','Describe a workflow'),ui31('<p class="small">告诉助手用什么材料、要什么结果。没有给出的细节会在授权前询问。</p><label>任务要求<textarea name="goal" rows="4" maxlength="600" required style="width:100%;margin-top:8px" placeholder="整理今天的到货数据，生成日报并归档">','<p class="small">Describe the materials and desired result. Fold asks for missing details before approval.</p><label>Task requirements<textarea name="goal" rows="4" maxlength="600" required style="width:100%;margin-top:8px" placeholder="Summarize today\'s arrivals and archive a daily report">')+esc(d.goal||'')+'</textarea></label>',ui31('生成计划','Create plan'),values=>pipeSend('plan16',{goal:values.goal.trim()}));break;
 case 'pipeAuthorize16':pipeSend('authorize16',{ticket:d.ticket,source:v.source,skill:v.skill,title:v.title,link:v.link,allowSwitch:!!$('#allowSwitch')?.checked});break;
 case 'pipeColumns16':pipeSend('columns16',{ticket:d.ticket,group:v.group,measure:v.measure});break;
 }
});
