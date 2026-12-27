'use strict';
let deskState={state:'empty',windows:[],steps:[],done:0,events:[]},deskError='';
const deskSend=(cmd,values={})=>{if(!busy&&ready()){deskError='';post('desktop',{cmd,...values})}};
let deskStates;bind31(()=>{deskStates={ready:ui31('可操作','Ready'),plan:ui31('待确认计划','Plan to review'),value:ui31('待核对数值','Value to review'),recording:ui31('示范中','Demonstrating'),running:ui31('执行中','Running'),done:ui31('已完成','Completed'),failed:ui31('已停止','Stopped'),reading:ui31('正在读取','Reading')}});
Object.assign(deskStates,{pilot_plan:ui31('待授权','Permission required'),pilot_live:ui31('执行中','Running'),pilot_pause:ui31('已暂停','Paused'),pilot_done:ui31('已完成','Completed'),pilot_blocked:ui31('已停止','Stopped')});
function pilotView(d){
 const p=d.pilot,s=d.state,preview=s==='pilot_plan',running=s==='pilot_live',paused=s==='pilot_pause',waiting=s==='value',ended=s==='pilot_done'||s==='pilot_blocked'||s==='failed';
 let buttons='';
 if(preview||paused)buttons=btn('deskPilotGo',paused?ui31('继续导航','Resume navigation'):ui31('授权并开始','Allow and start'),'primary','play')+btn('deskPilotStep',ui31('单步','One step'),'','scan');
 if(running)buttons='<button data-a="interruptPilot" class="btn">'+ic('pause')+ui31('请求暂停</button>','Request pause</button>');
 if(waiting)buttons=btn('deskConfirm',ui31('核对并填写','Review and fill'),'primary','check');
 if(!running)buttons+=btn('deskCancel',ended?ui31('结束并清除','End and clear'):preview||waiting?ui31('拒绝','Decline'):ui31('结束任务','End task'),ended?'':'warn');
 const scope=d.windows.filter(w=>w.role==='A'||p.mode==='transfer').map(w=>'<div class="row"><b>'+w.role+'</b>'+clip(w.title)+'</div>').join('');
 const after=p.mode==='transfer'&&s==='pilot_done'?d.windows[1].items.filter(i=>i.op==='read').map(i=>i.name+' '+i.value).join(' · '):'';
 const result=p.result?'<div class="result">'+esc(p.result)+(after?ui31('<br><b>窗口 B 当前读数　','<br><b>Current value in B　')+esc(after)+'</b>':'')+'</div>':waiting?ui31('<div class="alert">准备将 <b>','<div class="alert">About to enter <b>')+esc(d.value)+ui31('</b> 填入 B · ','</b> in B · ')+esc(p.dst)+ui31('。尚未填写。</div>','. Nothing has been entered.</div>'):'';
 return '<section class="note navigator"><div class="row spread"><div class="row">'+tile('holo')+ui31('<div><b>视觉自主　·　','<div><b>Visual mode ·　')+esc(p.kind)+ui31('</b><p class="small">本地规划与视觉定位</p></div></div>','</b><p class="small">Local planning and grounding</p></div></div>')+badge(deskStates[s]||s,ended?(p.result?'ok':'err'):running?'activebg':'pending',true)+'</div>'+
 '<div class="pilotGoal">'+esc(p.goal)+ui31('</div><div class="navTiles"><div class="col"><b>本次范围</b>','</div><div class="navTiles"><div class="col"><b>Scope</b>')+scope+ui31('<div class="small">目标　A · ','<div class="small">Target A · ')+esc(p.name)+(p.dst?'　→　B · '+esc(p.dst):'')+'</div></div>'+
 ui31('<div class="col"><b>执行进度</b><div class="row wrap">','<div class="col"><b>Progress</b><div class="row wrap">')+badge(ui31('导航 ','Navigation ')+p.path.length+' / '+p.limit)+badge(ui31('观察 ','Observation ')+p.rounds+ui31(' 次',' calls'))+badge(ui31('重规划 ','Replan ')+p.replans+ui31(' 次',' calls'))+'</div><div class="small">'+esc(p.current)+'</div></div></div>'+
 (preview?ui31('<p class="alert">允许本机模型查看上述窗口的客户区截图，最多进行 ','<p class="alert">Allow local models to see captures of the specified windows. Up to ')+p.limit+ui31(' 次标签、单选列表切换或分组展开。只选择可信窗口，避开敏感和自动提交界面。',' tab, list or group changes. Only use trusted windows without sensitive data or automatic submission.')+(p.dst?ui31('填写前将再次确认。','You will confirm again before filling.'):ui31('本次不填写。','No values will be entered.'))+'</p>':'')+
 result+'<div class="actionline">'+buttons+'</div></section>'+
 ui31('<section class="grid2"><div class="note"><h3>已核验路径</h3>','<section class="grid2"><div class="note"><h3>Verified route</h3>')+(p.path.length?p.path.map((x,i)=>'<div class="step"><span class="index ok">'+(i+1)+'</span><b>'+esc(x)+'</b></div>').join(''):ui31('<p class="small">每一步完成后会回读选中状态。</p>','<p class="small">The selection is checked after each step.</p>'))+'</div>'+
 ui31('<div class="note"><h3>最近一次定位</h3>','<div class="note"><h3>Last location</h3>')+(p.image?ui31('<img class="observed" alt="当前任务的局部图" src="','<img class="observed" alt="Target crop" src="')+esc(p.image)+'">':ui31('<p class="small">仅在本次会话展示目标周围的局部图。</p>','<p class="small">Only a crop around the target appears in this session.</p>'))+'</div></section>'+
 ui31('<section class="note"><h3>观察记录</h3><div class="trace">','<section class="note"><h3>Observations</h3><div class="trace">')+serviceText(d.events.slice().reverse().join('\n'))+'</div></section>'
}
function deskWindow(w,allow){
 const tabs=w.items.filter(c=>c.op==='tab'),fields=w.items.filter(c=>c.op!=='tab');
 return '<div class="note"><div class="row">'+tile('panel',w.role==='A'?'':'blue')+'<div class="grow"><b>'+clip(w.title)+ui31('</b><small>窗口 ','</b><small>Window ')+w.role+'　·　'+esc(w.app)+'</small></div>'+badge(w.items.length+ui31(' 项',' items'))+'</div>'+
 (tabs.length?'<div class="actionline">'+tabs.map(c=>'<button class="btn '+(c.active?'deskActive':'')+'" data-a="deskTab" data-key="'+esc(c.name)+'" data-role="'+w.role+'" '+(!allow||!c.enabled||c.active?'data-fixed="1" disabled':'')+'>'+(c.active?ic('check'):'')+esc(c.name)+'</button>').join('')+'</div>':'')+
 fields.map(c=>'<div class="listrow"><div class="grow">'+esc(c.name)+'</div>'+(c.op==='read'?'<b class="deskNumber">'+esc(c.value)+'</b>':badge(c.blank?ui31('空白输入框','Empty input'):ui31('已有内容 · 保护中','Existing content protected'),c.blank?'activebg':''))+'</div>').join('')+
 (!w.items.length?ui31('<p class="small">当前未发现标准标签或数值字段。可用「视觉自主」查找其他入口。</p>','<p class="small">No standard tabs or numeric fields detected. Try Visual mode to find other entries.</p>'):'')+'</div>'
}
function desktopView(){
 if(deskState.explorer)return explorationView(deskState);
 if(deskState.engine)return engineView(deskState);
 if(deskState.pilot)return title(ui31('桌面操作','Desktop'),ui31('根据实时界面选择下一步，核验后再继续。','Choose a step from the live interface and verify it before continuing.'))+(deskError?'<section class="alert">'+esc(deskError)+'</section>':'')+pilotView(deskState);
 const d=deskState,ws=d.windows,connected=ws.length,review=['plan','value'].includes(d.state),recording=d.state==='recording',free=!review&&!recording;
 const flows=store.flows||d.flows||[],hasSource=ws[0]?.items.some(c=>c.op==='read'&&c.enabled),hasTarget=ws[1]?.items.some(c=>c.op==='fill'&&c.blank&&c.enabled);
 const state=deskStates[d.state]||ui31('未连接','Disconnected');
 let controls='';
 if(review)controls=btn('deskConfirm',d.state==='value'?ui31('核对并填写','Review and fill'):ui31('查看并执行','Review and run'),'primary','check')+btn('deskCancel',ui31('拒绝','Decline'),'warn');
 else if(recording)controls=btn('deskRecord',ui31('记录这一步','Record step'),'primary','plus')+btn('deskCancel',ui31('结束示范','Finish demo'));
 else controls=(ws.length===1?btn('deskExplore',ui31('自主探索','Explore'),'primary','scan'):'')+btn('deskPilot',ui31('视觉自主','Visual mode'),ws.length===1?'':'primary','holo')+btn('deskActions',ui31('通用操作','General actions'),'','panel')+btn('deskPlan',ui31('智能规划','Plan steps'),'','cube')+btn('deskBegin',ui31('开始示范','Start demo'),'','scan')+btn('deskRefresh',ui31('刷新控件','Refresh controls'),'','refresh');
 if(!review&&hasSource&&hasTarget)controls+=btn('deskTransfer',ui31('传递数值','Transfer value'),'','link');
 if(!review&&d.steps.length&&d.done===d.steps.length&&['recording','done'].includes(d.state))controls+=btn('deskSave',ui31('保存流程','Save sequence'),'','skill');
 const head=title(ui31('桌面操作','Desktop'),ui31('指定窗口后识别控件，逐步核验跨应用操作。','Select windows and verify cross-app actions one step at a time.'),connected?btn('deskClear',ui31('断开窗口','Disconnect'),'','close'):badge(ui31('本机控件','Local controls'),'ok',true));
 const start='<section class="note deskWelcome"><div class="row">'+tile('panel')+ic('arrow')+tile('skill')+ui31('</div><h2>让助手学会操作一个窗口</h2><p>先用完整标题指定窗口 A。选择「自主探索」，只告诉助手你想找的字段或页面，完成后可将路径保存为技能。跨窗口传数时再指定窗口 B。</p><div class="actionline">','</div><h2>Teach Fold to use a window</h2><p>Enter the full title of window A. Use Explore to find a field or page and save the route as a skill. Specify B when transferring values.</p><div class="actionline">')+btn('deskAttach',ui31('指定窗口','Select window'),'primary','plus')+btn('deskGuide',ui31('查看操作示例','Examples'),'','book')+'</div></section>';
 const errors=deskError?'<section class="alert">'+esc(deskError)+'</section>':'';
 const live=busy?'<div class="row small deskBusy"><span class="spin"></span>'+esc(phase)+'</div>':'';
 const plan=connected?ui31('<section class="note"><div class="row spread"><b>本次流程　','<section class="note"><div class="row spread"><b>Current sequence　')+(d.steps.length?d.done+' / '+d.steps.length:'')+'</b>'+badge(state,d.state==='done'?'ok':review?'pending':d.state==='failed'?'err':'activebg',true)+'</div>'+
 d.steps.map((s,i)=>'<div class="step"><span class="index '+(i<d.done?'ok':'')+'">'+(i<d.done?ic('check'):i+1)+'</span><div class="grow">'+esc(s)+'</div></div>').join('')+
 (d.state==='value'?ui31('<div class="result">准备填写　<b>','<div class="result">Ready to fill　<b>')+esc(d.value)+ui31('</b>　·　请先核对两边的窗口与字段</div>','</b>　· Verify both windows and fields</div>'):'')+
 '<div class="actionline">'+controls+'</div><p class="small deskTip">'+serviceText(d.events.at(-1)||'')+'</p>'+
 (d.events.length>1?ui31('<details><summary>操作记录 · ','<details><summary>Actions · ')+d.events.length+ui31(' 条</summary><div class="trace">',' entries</summary><div class="trace">')+serviceText(d.events.join('\n'))+'</div></details>':'')+'</section>':'';
 const catalog=ui31('<section class="note"><div class="row spread"><b>已保存的流程　','<section class="note"><div class="row spread"><b>Saved sequences　')+flows.length+'</b>'+(connected?btn('deskGuide',ui31('使用说明','Guide'),'','help'):'')+'</div>'+
 (flows.length?flows.map(f=>'<div class="listrow">'+tile('skill','purple')+'<div class="grow"><b>'+clip(f.name)+'</b><small>'+esc(f.stamp.replace("T"," "))+'</small></div>'+badge(f.active?ui31('可复用','Reusable'):ui31('已停用','Disabled'),f.active?'ok':'')+(f.active&&connected&&free?btn('deskUse',ui31('预览','Preview'),'','play','data-id="'+f.id+'"'):'')+btn('deskToggle',f.active?ui31('停用','Disable'):ui31('启用','Enable'),'','','data-id="'+f.id+'" data-on="'+(+f.active)+'"')+'</div>').join(''):ui31('<p class="small deskTip">示范或执行成功后可保存。重用时会重新读取窗口和数值。</p>','<p class="small deskTip">Save after a successful demonstration or run. Reuse reads fresh windows and values.</p>'))+'</section>';
 return head+errors+live+(connected?'<section class="'+(ws.length>1?'grid2':'')+'">'+ws.map(w=>deskWindow(w,free)).join('')+'</section>'+plan:start)+routeShelf(false)+catalog+
 '<div class="row small">'+ic('shield')+ui31('只操作指定窗口，无全局按键或剪贴板操作。数值仅填入空框，不点击提交。</div>','Only selected windows. No global keys or clipboard. Values go into empty fields. Fold never clicks Submit.</div>')
}
let deskVision;bind31(()=>{deskVision=ui31('<label class="row"><input type="checkbox" name="visual">视觉复核标签位置</label><p class="small">勾选后，仅将指定窗口的标签栏截图交给本机模型定位。默认通过 Windows 控件操作。</p>','<label class="row"><input type="checkbox" name="visual">Visually check tab position</label><p class="small">When enabled, only the tab strip is sent to a local model for grounding. Windows controls are the default.</p>')});
document.addEventListener('click',ev=>{
 if(ev.target.closest('[data-a=interruptPilot]')){post('pauseVision');return}
 const el=ev.target.closest('[data-a^=desk]');if(!el||el.disabled||el.dataset.fixed)return;
 const d=deskState,{a,id,role,key,on}=el.dataset;
 const windows=d.windows.map(w=>w.role+'　'+w.title).join('\n');
 switch(a){
 case 'deskPilot':popup(ui31('视觉自主','Visual mode'),field('goal',ui31('你想找到什么？','What should Fold find?'),ui31('例如　先查看库存简报，再读取合计','Example read the inventory total'),250)+selectField('limit',[[6,ui31('6 步','6 steps')],[3,ui31('3 步','3 steps')],[10,ui31('10 步','10 steps')],[1,ui31('1 步','1 step')]],ui31('导航步数上限','Navigation limit'))+ui31('<p class="small">写明完整字段或页面名称。可选「切换到本期明细」「读取图中的峰值」「摘读统计口径字段的文字」或「把合计填入 B 的数量」。先核对范围，批准后才会截图。纯视觉读数仅供核对。</p>','<p class="small">Enter the exact field or page name. You can switch tabs, read a peak, extract a definition or transfer the total to B. Screenshots require approval. Verify visual readings yourself.</p>'),ui31('预览目标','Preview goal'),v=>deskSend('pilotPlan',{goal:v.goal,limit:Number(v.limit)}));break;
 case 'deskPilotGo':case 'deskPilotStep':deskSend(a==='deskPilotGo'?'pilotRun':'pilotStep',{ticket:d.ticket,resume:d.state==='pilot_pause'});break;
 case 'deskAttach':popup(ui31('指定已打开的窗口','Select open windows'),field('first',ui31('窗口 A · 来源','Window A · Source'),ui31('完整标题，例如　清单合计','Full title, e.g. Totals'),200)+ui31('<label>窗口 B · 目标（可选）<input name="second" placeholder="例如　装箱换算" maxlength="200" autocomplete="off"></label><p class="small">只指定可信应用。标题须完整且唯一，窗口请保持可见。将读取标准标签、受支持的数值和输入框是否为空。</p>','<label>Window B · Target (optional)<input name="second" placeholder="Example Packing" maxlength="200" autocomplete="off"></label><p class="small">Use trusted apps with unique full titles. Keep windows visible. Fold reads standard tabs, supported numbers and whether inputs are empty.</p>'),ui31('识别控件','Detect controls'),v=>deskSend('attach',{titles:[v.first.trim(),v.second.trim()].filter(Boolean)}));break;
 case 'deskGuide':popup(ui31('操作示例','Examples'),ui31('<div class="col"><b>视觉自主</b><p>打开库存分析练习程序，输入 17 25 11，指定「库存分析」。选择「视觉自主」，试试「先查看库存简报，再读取合计」「读取图中的峰值」或「摘读统计口径字段的文字」。只连接可信、无敏感信息的窗口。</p><b>准备窗口</b><p>打开清单合计和装箱换算练习程序。在清单明细输入 18 15 38，用标题「清单合计」和「装箱换算」指定两个窗口。</p><b>规划或示范</b><p>选择「智能规划」，输入「先把窗口 A 切换到汇总，再把窗口 B 切换到换算」。也可以开始示范，每手动切换一个标签就返回这里记录一次。</p><b>传递与复用</b><p>选「传递数值」，将合计填入数量。核对 71 后确认，目标应得到 6 箱。保存流程后可换一组数据复用。每次需重新指定窗口、核对数值。</p><p class="small">仅支持 Windows 暴露为标准控件的标签、数值和指定空框。第三方程序可能在填写后自行触发业务，请避开会自动提交的表单。</p></div>','<div class="col"><b>Visual mode</b><p>In a trusted inventory window try reading the total, chart peak or definition. Avoid sensitive content.</p><b>Prepare windows</b><p>In two test apps enter 18, 15 and 38 in a totals list. Select the totals and packing windows by title.</p><b>Plan or demonstrate</b><p>Plan a switch to Summary in A and Conversion in B. Alternatively switch each tab manually and return to record it.</p><b>Transfer and reuse</b><p>Transfer the total into Quantity after checking 71. For 12 items per box expect 6 boxes. Save and reuse with new data. Reselect windows and verify values each time.</p><p class="small">Requires standard Windows tabs, values or supported empty fields. Apps can act on input automatically. Avoid forms that submit on change.</p></div>'));break;
 case 'deskClear':deskSend('clear');break;
 case 'deskCancel':deskSend('cancel');break;
 case 'deskRefresh':deskSend('refresh');break;
 case 'deskPlan':popup(ui31('规划标签切换','Plan tab changes'),field('goal',ui31('按顺序写出窗口代号与标签名','List window identifiers and tabs in order'),ui31('先把窗口 A 切换到汇总，再把窗口 B 切换到换算','Switch A to Summary, then B to Conversion'),300)+deskVision,ui31('生成计划','Create plan'),v=>deskSend('plan',{goal:v.goal,visual:!!v.visual}));break;
 case 'deskTab':popup(ui31('预览标签切换','Preview tab changes'),ui31('<p>窗口 ','<p>Window ')+role+'　·　'+esc(key)+'</p>'+deskVision,ui31('预览','Preview'),v=>deskSend('tab',{role,name:key,visual:!!v.visual}));break;
 case 'deskConfirm':{
   const value=d.state==='value',token=d.ticket;
   popup(value?ui31('确认填写数值','Confirm value'):ui31('确认本次操作','Confirm action'),'<p class="pre">'+esc(windows)+'</p><div class="note pre">'+esc(d.steps.slice(d.done).join('\n'))+'</div>'+
   (value?ui31('<p>本次将填写　<b class="deskNumber">','<p>Value to enter　<b class="deskNumber">')+esc(d.value)+ui31('</b></p><p class="small">只填入空框，不点击提交。如该程序会自动提交，请取消操作。</p>','</b></p><p class="small">Only empty inputs will be filled. Fold will not click Submit. Cancel if the app submits automatically.</p>'):'<p class="small">'+(d.visual?ui31('本次会用本机模型复核标签位置。','A local model will verify tab positions.'):ui31('通过标准控件切换标签。','Switch tabs using standard controls.'))+ui31('如有传数步骤，将另行确认具体数值。</p>','Value transfers require separate confirmation.</p>')),value?ui31('确认填写','Confirm entry'):ui31('确认执行','Confirm run'),()=>deskSend(value?'fill':'run',{ticket:token}));break}
 case 'deskBegin':deskSend('begin');break;
 case 'deskRecord':deskSend('record');break;
 case 'deskTransfer':{
   const options=(i,op)=>d.windows[i].items.filter(c=>c.op===op&&c.enabled&&(op==='read'||c.blank)).map(c=>[c.name,c.name+(op==='read'?'　'+c.value:'')]);
   popup(ui31('准备传递数值','Prepare value transfer'),selectField('src',options(0,'read'),ui31('A · 来源数值','A · Source value'))+selectField('dst',options(1,'fill'),ui31('B · 空白输入框','B · Empty field'))+ui31('<p class="small">先回读两侧控件并显示预览，确认后才会填写。</p>','<p class="small">Read both controls for preview. Filling requires confirmation.</p>'),ui31('预览传递','Preview transfer'),v=>deskSend('transfer',v));break}
 case 'deskSave':popup(ui31('保存桌面流程','Save desktop sequence'),field('name',ui31('流程名称','Sequence name'),ui31('例如　合计装箱','Example Packing totals'),24)+ui31('<p class="small">保存应用标识、标签顺序和字段名。窗口标题、数值、截图和授权均不会存入流程。</p>','<p class="small">Save app identifiers, tab order and field names. Window titles, values, screenshots and permissions are excluded.</p>'),ui31('保存','Save'),v=>deskSend('save',v));break;
 case 'deskUse':popup(ui31('预览已保存的流程','Preview saved sequence'),'<p class="pre">'+esc(windows)+'</p>'+deskVision,ui31('查看步骤','View steps'),v=>deskSend('use',{id:+id,visual:!!v.visual}));break;
 case 'deskToggle':deskSend('toggle',{id:+id,active:!Number(on)});break;
 }
});
