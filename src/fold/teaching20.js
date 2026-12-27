'use strict';
let teachLabels;bind31(()=>{teachLabels={idle:ui31('尚未开始','Not started'),scope:ui31('核对窗口','Check window'),observing:ui31('正在观察','Observing'),paused:ui31('观察已暂停','Observation paused'),choose:ui31('确认目标','Check goal'),draft:ui31('路径草稿','Draft route'),confirm:ui31('回放待授权','Replay needs permission'),step:ui31('回放已暂停','Replay paused'),replaying:ui31('正在回放','Replaying'),verified:ui31('核验通过','Verified'),failed:ui31('已停止','Stopped')}});
const teachBtn=(op,text,main=false,id=0)=>btn('teachAct',text,main?'primary':'','','data-teach="'+op+'" data-id="'+id+'"');
const teachIdle=()=>['idle','failed','verified'].includes(teachData.state);
function teachSend(cmd,extra={}){
 if(busy)return;
 teachError='';busy=true;phase=ui31('正在核对示教范围','Reviewing teaching scope');draw();
 post('teach',{cmd,ticket:teachData.ticket,...extra})
}
function openTeach(goal=null){
 if(!leaveAdapt())return;
 if(!['idle','verified','failed'].includes(seqData.state)){seqPanel=true;page='teach';nav();draw(true);return notify(ui31('请先结束参数示教','Finish parameter teaching first'),true)}
 seqPanel=false;
 page='teach';nav();draw(true);
 if(!teachIdle()||goal===null)return;
 popup(ui31('新建示教','New demonstration'),field('title',ui31('指定窗口的完整标题','Full window title'),ui31('只观察这一个窗口','Observe only this window'),200)+
 ui31('<label>想学会什么？（选填）<input name="goal" autocomplete="off" maxlength="220" placeholder="读取“采样次数”和“在线设备”" value="','<label>What should Fold learn? (optional)<input name="goal" autocomplete="off" maxlength="220" placeholder="Read sample count and online devices" value="')+esc(goal)+'"></label>'+
 ui31('<p class="small">留空时，演示后可选终点页面或数字字段。短文字字段请在这里写明名称。请使用没有密码、个人信息和自动提交操作的窗口。</p>','<p class="small">Leave blank to choose a page or number after the demonstration. Specify short text fields here. Use windows without passwords, private data or automatic submission.</p>'),ui31('核对范围','Review scope'),v=>teachSend('prepare',{title:v.title.trim(),goal:v.goal.trim()}))
}
function teachGoal(d){
 const labels=[...new Set(d.available||[])];
 const opts=labels.map(v=>'<label class="tOption"><input type="checkbox" value="'+esc(v)+'">'+esc(v)+'</label>').join('');
 popup(ui31('选择示教目标','Choose goal'),selectField('mode',[...(labels.length?[['read',ui31('读取下方字段','Read these fields')]]:[]),['navigate',ui31('只选中「','Select only “')+d.last+'」']],ui31('到达终点后','At destination'))+
  (opts?'<div id="tFields">'+opts+ui31('<p class="small">请选择一至三个字段。</p></div>','<p class="small">Select one to three fields.</p></div>'):''),ui31('确定目标','Confirm target'),v=>{
   const fields=v.mode==='read'?$$('#tFields input:checked').map(e=>e.value):[d.last];
   if(!fields.length||fields.length>3){notify(ui31('请选择一至三个字段','Choose one to three fields'),true);return}
   teachSend('choose',{mode:v.mode,fields})
  });
 if(opts)$('#popup select').onchange=e=>$('#tFields').hidden=e.target.value!=='read'
}
function teachView(){
 const d=teachData,s=d.state,a=teachBtn,initial=['idle','failed'].includes(s);
 const head=title(ui31('操作示教','Teach'),ui31('在一个窗口里演示导航。回放验证通过后，才能保存桌面技能。','Demonstrate navigation in one window. Verify replay before saving the skill.'),initial?'<div class="qButtons">'+btn('teachAdapt',ui31('智能适配','Adapt skill'))+btn('teachParam',ui31('参数与跨窗口','Multi-window'))+a('new',ui31('新建示教','New demonstration'),true)+'</div>':badge(teachLabels[s],s==='verified'?'ok':''))+
  (teachError?'<div class="note pError">'+esc(teachError)+'</div>':'');
 const shelf=ui31('<section class="qBlock"><div class="row spread"><h2>可回放的桌面技能</h2>','<section class="qBlock"><div class="row spread"><h2>Replayable skills</h2>')+btn('teachManage',ui31('管理技能','Manage skills'))+'</div>'+
  (d.library.map(r=>'<div class="qLine"><div><b>'+esc(r.name)+'</b> '+badge(r.active?ui31('已启用','Enabled'):ui31('已停用','Disabled'))+'<small>'+esc(r.app)+' · '+esc(routeAction(r))+ui31(' · 复用 ',' · Reuse ')+r.uses+ui31(' 次</small>',' calls</small>')+esc(r.path.join(' → '))+'</div>'+
   (r.active&&teachIdle()?a('use',ui31('指定窗口','Select window'),false,r.id):'')+'</div>').join('')||ui31('<p class="qEmpty">这里会显示在示教和自主探索中保存的多步桌面技能。</p>','<p class="qEmpty">Multi-step skills from teaching and exploration appear here.</p>'))+'</section>';
 if(initial)return head+ui31('<section class="sIntro"><small>仅限本地单窗口</small><p>示范一次你常用的页面路径，让助手在下一次打开软件时找回它，重新读取数据。</p><div class="row spread"><span>不监听全局键鼠。观察时不截图，不记录输入内容。</span>','<section class="sIntro"><small>One local window</small><p>Demonstrate a common route once. Fold can find it again and read fresh data.</p><div class="row spread"><span>No global input monitoring. Observation captures no screenshots or typed content.</span>')+a('new',ui31('指定窗口','Select window'))+'</div></section>'+
   '<div class="tCards">'+[['01',ui31('演示','Demonstrate'),ui31('依次选中列表、标签或展开分组。每步等界面识别后再继续。','Select list items, tabs or expand groups. Wait for recognition after each step.')],['02',ui31('回放','Replay'),ui31('返回起点或指定同一软件的另一个窗口。逐步核对位置和结果。','Return to the start or choose another window of the same app. Check each step and result.')],['03',ui31('复用','Reuse'),ui31('保存路径与目标字段。每次使用都需确认窗口，可另行导出本次读数。','Save the route and target fields. Confirm windows each time. Export readings separately.')]].map(([n,k,v])=>'<div class="qBlock"><small>'+n+'</small><h2>'+k+'</h2><p>'+v+'</p></div>').join('')+'</div>'+shelf;
 const observe=s==='observing'||s==='paused',playing=['replaying','step','confirm'].includes(s),verified=s==='verified';
 const steps=d.steps.map((v,i)=>'<div class="sItem"><span class="sIndex">0'+(i+1)+'</span><div><b>'+esc(v)+'</b><div class="sTools">'+
   (d.verified[i]?serviceText(d.verified[i].model)+ui31(' · 选中状态已回读',' · Selection verified'):playing?ui31('待回放核验','Replay required'):ui31('已观察到状态变化','Change detected'))+'</div></div></div>').join('');
 const stages=[ui31('指定窗口','Select window'),ui31('观察演示','Observe demo'),ui31('核对路径','Review route'),ui31('回放验证','Verify replay'),ui31('保存复用','Save for reuse')];
 const active=s==='scope'?0:observe?1:['draft','choose'].includes(s)?2:verified?4:3;
 const path='<div class="tStages">'+stages.map((v,i)=>'<span class="'+(i===active?'tOn':'')+'">'+(i+1)+'　'+v+'</span>').join('')+'</div>';
 const line=(k,v)=>'<div class="tLine"><small>'+esc(k)+'</small><b>'+esc(v)+'</b></div>';
 const val=d.result.map(r=>'<div class="tMetric"><span>'+esc(r.name)+'</span><b>'+esc(r.value)+'</b></div>').join('');
 let actions='';
 if(s==='scope')actions=a('start',ui31('同意并开始观察','Allow and observe'),true);
 if(s==='observing')actions=a('finish',ui31('结束观察','End observation'),true)+a('pause',ui31('暂停','Pause'));
 if(s==='paused')actions=a('resume',ui31('继续观察','Resume observation'),true);
 if(s==='choose')actions=a('choose',ui31('选择目标','Choose target'),true);
 if(s==='draft')actions=a('bind',ui31('指定回放窗口','Select replay window'),true);
 if(s==='confirm'||s==='step')actions=a('run',s==='step'?ui31('继续回放','Resume replay'):ui31('授权回放','Allow replay'),true)+a('step',ui31('只走一步','Single step'));
 if(s==='replaying')actions=ui31('<button class="btn" data-a="holdReplay">暂停回放</button>','<button class="btn" data-a="holdReplay">Pause replay</button>');
 if(verified)actions=(!d.origin&&!d.saved?a('save',ui31('保存技能','Save skill'),true):'')+(d.mode==='read'&&!d.exported?a('export',ui31('导出日报','Export report')):'');
 if(s!=='replaying')actions+=btn('endTeach',verified?ui31('完成','Done'):ui31('取消示教','Cancel teaching'));
 const info=s==='scope'?ui31('最长观察五分钟，只接收导航和只读字段的名称与状态。不要操作输入框、按钮或涉密页面。','Observe for up to five minutes. Only names and states for navigation and read-only fields are collected. Avoid inputs, buttons and sensitive pages.'):
  observe?ui31('每步等到左侧显示再继续。最多保留八个有效步骤。暂停时仍计时，后台队列暂缓执行。','Wait for each step to appear. Keep up to eight steps. Time continues during pauses. Background tasks wait.'):
  playing?ui31('仅在该窗口截图并使用本地双模型。页面或目标不匹配就停止。','Capture only this window for both local models. Stop if the page or target differs.'):
  verified?ui31('保存不含坐标、标题、截图或旧读数。导出会在工作区新建读数表和日报。','Saved skills omit coordinates, titles, screenshots and old readings. Export creates a sheet and report in Workspace.'):ui31('回放前，请手动回到起点或准备同一软件的另一个窗口。','Return to the starting point or prepare another window of the same app.');
 return head+path+'<div class="sGrid"><section class="qBlock"><div class="row spread"><h2>'+esc(d.goal)+'</h2>'+badge(d.steps.length+ui31(' 步',' steps'))+'</div>'+
   (d.start.length?line(ui31('起始页','Starting page'),d.start.join(' / ')):'')+(steps||'<p class="qEmpty">'+(observe?ui31('请在目标软件中切换一个页面。','Change pages in the target app.'):ui31('等待观察已授权的控件状态。','Waiting for approved control states.'))+'</p>')+
   (observe&&d.current.length?line(ui31('当前页','Current page'),d.current.join(' / ')):'')+
   (d.count?'<div class="sFoot">'+ic('link')+ui31(' 观察到 ',' Observed ')+d.count+ui31(' 次切换，已去掉 ',' changes, removed ')+d.omitted+ui31(' 个往返步骤</div>',' round trips</div>'):'')+
   (verified?'<div class="tResults">'+val+ui31('</div><p class="small">本次核验时间　','</div><p class="small">Verification time　')+esc(d.stamp)+'</p>':'')+'</section>'+
   '<aside class="qBlock"><h2>'+esc(teachLabels[s])+'</h2>'+line(ui31('软件','App'),d.app)+(d.title?line(ui31('演示窗口','Demo window'),d.title):'')+
   (d.replayTitle?line(ui31('回放窗口','Replay window'),d.replayTitle):'')+'<p class="tMessage">'+(busy?'<span class="spin"></span> ':'')+serviceText(d.message)+'</p>'+
   (d.saved?ui31('<p class="small">已加入「我的技能」</p>','<p class="small">Added to Skills</p>'):'')+(d.exported?'<p class="small">Workspace / '+esc(d.dest)+'</p>':'')+
   '<p class="sTip">'+info+'</p><div class="qButtons">'+actions+'</div></aside></div>'+shelf
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a]');if(!b||b.disabled)return;
 const d=teachData,{a,teach:op}=b.dataset;
 if(a==='teachOpen')return openTeach();
 if(a==='teachManage'){page='skills';nav();draw(true);return}
 if(a==='holdReplay')return post('pauseVision');
 if(a==='endTeach')return teachSend('clear');
 if(a!=='teachAct')return;
 if(op==='new')return openTeach('');
 if(op==='choose')return teachGoal(d);
 if(op==='bind'||op==='use'){
   const id=Number(b.dataset.id),r=d.library.find(v=>v.id===id);
   return popup(ui31('指定回放窗口','Select replay window'),field('title',ui31('完整窗口标题','Exact window title'),ui31('请先返回起始页面','Return to start first'),200)+'<p class="small">'+
    esc(r?r.app+' · '+r.path.join(' → '):d.app+ui31(' · 起点 ',' · Start ')+(d.start.join(' / ')||ui31('原始页面','Original page')))+ui31('</p><p>下一步先核对范围，确认后才会截图和操作。</p>','</p><p>Next check scope. Capture and actions require confirmation.</p>'),ui31('核对回放','Review replay'),v=>teachSend(op,{id,title:v.title.trim()}))
 }
 if(op==='save')return popup(ui31('保存桌面技能','Save desktop skill'),field('name',ui31('技能名称','Skill name'),ui31('例如　设备巡检','Example Device check'),24)+'<div class="note pre">'+esc(d.app+'\n'+d.steps.join(' → ')+'\n'+d.goal)+ui31('</div><p class="small">确认上述名称不包含隐私。每次复用需重新授权。</p>','</div><p class="small">Verify this name contains no private data. Reuse requires fresh permission.</p>'),ui31('确认保存','Confirm save'),v=>teachSend('save',{name:v.name.trim()}));
 if(op==='export')return popup(ui31('导出本次核验结果','Export verified results'),'<div class="note pre">'+esc(d.stamp+'\n'+d.result.map(r=>r.name+'　'+r.value).join('\n'))+'</div><p>Workspace / '+esc(d.dest)+ui31('</p><p class="small">仅用已核验的读数新建「读数.xlsx」和「日报.docx」。不会操作目标软件的导出按钮。</p>','</p><p class="small">Create 读数.xlsx and 日报.docx from verified readings only. No app export button will be used.</p>'),ui31('确认新建两个文件','Create both files'),()=>teachSend('export'));
 teachSend(op)
});
