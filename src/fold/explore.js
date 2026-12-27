'use strict';
const routeAction=x=>(x.mode==='read'?ui31('读取 ','Read '):ui31('选中 ','Select '))+x.fields.join('、');
let routeStatus;bind31(()=>{routeStatus={explore_preview:ui31('待授权','Permission required'),explore_live:ui31('探索中','Exploring'),explore_pause:ui31('已暂停','Paused'),explore_done:ui31('已核验','Verified'),explore_failed:ui31('已停止','Stopped')}});
function routeShelf(inSkills){
 const d=deskState,skills=d.routes||store.routes||[],one=d.windows?.length===1;
 const available=one&&!d.pilot&&!d.engine&&!d.explorer&&['ready','done','failed'].includes(d.state);
 const header='<div class="row spread"><div class="row">'+tile('skill')+ui31('<div><b>桌面技能　','<div><b>Desktop skills　')+skills.length+ui31('</b><small class="routeMuted">从已核验的窗口路径生成，每次重新读取数据</small></div></div>','</b><small class="routeMuted">Based on a verified window route. Data is read again on each run.</small></div></div>')+'<div class="qButtons">'+(inSkills?btn('deskGoLearn',ui31('桌面操作','Desktop'),'','arrow'):'')+btn('teachOpen',ui31('操作示教','Teach'),'','teach')+'</div>'+'</div>';
 const list=skills.map(s=>{
  const attr='data-id="'+Number(s.id)+'"';
  const compatible=available&&d.windows[0].app===s.app;
  const use=!s.active?'':compatible?btn('deskRouteUse',ui31('预览复用','Preview reuse'),'primary','play',attr):!one?btn('deskGoLearn',ui31('指定窗口','Select window'),'','panel'):'';
  return '<div class="routeLine"><div class="grow"><div class="row wrap"><b>'+esc(s.name)+'</b>'+badge(s.active?ui31('可复用','Reusable'):ui31('已停用','Disabled'))+'</div><div class="small">'+esc(s.app)+'　·　'+esc(routeAction(s))+ui31('　·　复用 ','　· Reuse ')+s.uses+ui31(' 次</div><small>',' calls</div><small>')+esc(s.path.join(' → ')||ui31('核验当前页面','Check current page'))+'</small></div><div class="row">'+use+btn('deskRouteToggle',s.active?ui31('停用','Disable'):ui31('启用','Enable'),'','',attr+' data-enabled="'+(+s.active)+'"')+'</div></div>'
 }).join('');
 return '<section class="note routeShelf">'+header+(list||ui31('<p class="small deskTip">连接一个可信窗口，选择「自主探索」。成功后在草稿中核对路径，再保存技能。</p>','<p class="small deskTip">Connect a trusted window and choose Explore. Review the draft route before saving.</p>'))+'</section>';
}
function explorationView(d){
 const x=d.explorer,preview=d.state==='explore_preview',paused=d.state==='explore_pause',live=d.state==='explore_live',success=d.state==='explore_done';
 const window=d.windows[0];
 const heading=title(x.origin?ui31('复用桌面技能','Reuse desktop skill'):ui31('自主探索','Explore'),ui31('仅在窗口 A 内导航。每次操作后重新读取控件。','Navigate only in A. Read controls again after each action.'),badge(routeStatus[d.state]||ui31('已停止','Stopped'),'',true));
 const intro='<div class="xGoal">'+esc(x.goal)+'</div><div class="xInfo">'+ic('panel')+esc(window.title)+'　·　'+esc(window.app)+'</div>';
 let actions='';
 if(preview||paused)actions+=btn('deskExploreRun',paused?ui31('继续','Continue'):x.origin?ui31('授权并复用','Allow reuse'):ui31('授权并探索','Allow exploration'),'primary','play')+btn('deskExploreStep',ui31('单步','One step'),'','scan');
 if(live)actions+='<button data-a="interruptPilot" class="btn">'+ic('pause')+ui31('请求暂停</button>','Request pause</button>');
 if(success&&x.draft&&!x.saved)actions+=btn('deskExploreSave',ui31('保存技能','Save skill'),'primary','skill');
 if(!live)actions+=btn('deskCancel',preview?ui31('拒绝','Decline'):paused?ui31('结束探索','End exploration'):ui31('结束并清除','End and clear'));
 const progress='<div class="xLine">'+[ [ui31('已导航','Navigated'),x.steps.length+' / '+x.limit],[ui31('已观察页面','Pages seen'),x.pages],[ui31('规划选路','Plan route'),x.decisions+ui31(' 次',' calls')],[ui31('视觉复核','Visual check'),x.visual+ui31(' 次',' calls')] ].map(([k,v])=>'<div><small>'+k+'</small><strong>'+esc(v)+'</strong></div>').join('')+'</div>';
 const scope=ui31('<p class="xScope">授权后允许本机模型查看此窗口的客户区截图。最多 ','<p class="xScope">Allow local models to see captures of this window. Up to ')+x.limit+ui31(' 次导航，只切换标签、选择单选列表或展开分组。',' moves across tabs, single-selection lists or groups.')+(x.origin?ui31('页面不匹配将停止。','Stop if the page differs.'):ui31('可探索新页面中出现的同类入口。','Explore similar entries on new pages.'))+ui31('请避开敏感窗口或选择即提交的应用。</p>','Avoid sensitive windows and apps that submit on selection.</p>');
 const info=preview?scope:'<div class="xMsg">'+(live?'<span class="spin"></span>':'')+serviceText(x.message)+'</div>';
 const result=x.result.length?'<div class="xRead">'+x.result.map(y=>'<div><small>'+esc(y.name)+'</small><strong>'+esc(y.value)+'</strong></div>').join('')+'</div>':'';
 const pos=preview?ui31('初始入口','Initial entry'):ui31('已核验路径','Verified route');
 const routes=preview?x.initial:x.steps.map(v=>v.name);
 const path='<section class="note"><h3>'+pos+ui31('</h3><div class="xTrace"><small>起点　','</h3><div class="xTrace"><small>Start　')+esc(x.start.join(' · ')||ui31('当前窗口','Current window'))+'</small>'+
  routes.map((r,i)=>'<div class="step"><span class="index ok">'+(i+1)+'</span><div><b>'+esc(r)+'</b>'+(!preview?'<small>'+serviceText(x.steps[i].model)+ui31(' · 已回读</small>',' · Verified</small>'):'')+'</div></div>').join('')+
  (!routes.length?ui31('<p class="small">尚无导航动作</p>','<p class="small">No navigation yet</p>'):'')+'</div></section>';
 let other='';
 if(x.draft||x.origin)other='<h3>'+(x.origin?ui31('技能预期路径','Expected route'):x.saved?ui31('已保存技能','Saved skill'):ui31('技能草稿','Draft skill'))+'</h3><p class="xRoute">'+esc(x.route.join('　→　')||ui31('核验当前页面','Check current page'))+'</p><b>'+esc(x.goal)+ui31('</b><p class="small deskTip">仅保留应用标识、入口名称、页面特征和目标。截图、读数和授权不会存入技能。</p>','</b><p class="small deskTip">Only app identity, entry names, page features and targets are saved. Screenshots, readings and permissions stay out of the skill.</p>');
 else other=ui31('<h3>最近一次核验</h3>','<h3>Last check</h3>')+(x.image?'<img class="observed" src="'+esc(x.image)+ui31('" alt="操作区域">','" alt="Action area">'):ui31('<p class="small deskTip">规划模型选择入口，视觉模型复核位置。通过验证后，由 Windows 控件接口执行。</p>','<p class="small deskTip">The planner chooses an entry. The vision model checks the position. Windows controls perform verified actions.</p>'));
 return heading+(deskError&&deskError!==x.message?'<section class="alert">'+esc(deskError)+'</section>':'')+
  '<section class="note xMain">'+intro+progress+info+result+'<div class="actionline">'+actions+'</div></section>'+
  '<section class="grid2">'+path+'<div class="note">'+other+'</div></section>'+
  ui31('<section class="note"><details><summary>探索记录 · ','<section class="note"><details><summary>Exploration log · ')+d.events.length+'</summary><div class="trace">'+serviceText(d.events.join('\n'))+'</div></details></section>';
}
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-a^=desk]');if(!el||el.disabled)return;
 const d=deskState,x=d.explorer,{a,id,enabled}=el.dataset;
 function openDesk(){if(page!=='desk'){page='desk';nav();draw(true)}}
 switch(a){
 case 'deskGoLearn':openDesk();if(!d.windows.length)$('[data-a=deskAttach]').click();break;
 case 'deskExplore':popup(ui31('探索一个窗口','Explore a window'),field('goal',ui31('想找到什么？','What should Fold find?'),ui31('例如　读取“采样次数”和“在线设备”','Example read sample count and online devices'),220)+selectField('limit',[[5,ui31('5 步','5 steps')],[3,ui31('3 步','3 steps')],[8,ui31('8 步','8 steps')],[1,ui31('1 步','1 step')]],ui31('最多导航次数','Maximum moves'))+ui31('<p class="small">填写同页 1 至 3 个字段的完整名称，或写「切换到实时监测」。可读取整数、带冒号的短文字。下一步先核对范围。</p>','<p class="small">Enter full names of one to three fields on the same page or request a tab change. Read integers or short labeled text. Check the scope next.</p>'),ui31('核对目标','Review goal'),v=>deskSend('explorePlan',{goal:v.goal.trim(),limit:+v.limit}));break;
 case 'deskExploreRun':case 'deskExploreStep':deskSend(a==='deskExploreRun'?'exploreRun':'exploreStep',{ticket:d.ticket});break;
 case 'deskExploreSave':popup(ui31('保存桌面技能','Save desktop skill'),field('name',ui31('技能名称','Skill name'),ui31('例如　查看设备概况','Example Device overview'),24)+'<div class="note pre">'+esc(d.windows[0].app)+'\n'+esc(x.route.join(' → ')||ui31('当前页面','Current page'))+'\n'+esc(x.goal)+ui31('</div><p class="small">请核对名称和路径中不含隐私。下次使用时会再次请求授权。</p>','</div><p class="small">Remove private information from names and paths. Each reuse requires fresh permission.</p>'),ui31('确认保存','Confirm save'),v=>deskSend('exploreSave',{name:v.name.trim()}));break;
 case 'deskRouteUse':openDesk();deskSend('exploreUse',{id:+id});break;
 case 'deskRouteToggle':deskSend('exploreToggle',{id:+id,active:enabled==='0'});break;
 }
});
