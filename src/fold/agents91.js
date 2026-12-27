'use strict';
// Inventory and saved preferences are separate. Neither enables an external action.
const hub91={serial:0,pending:null,view:null,notice:'',savedOnly:false};
const paths91={
 chatgpt:'M5 17 3 21l5-2a12 12 0 0 0 4 .7c5 0 9-3.6 9-8.1S17 3.5 12 3.5 3 7 3 11.6a7.7 7.7 0 0 0 2 5.4Zm3-7h8m-8 4h4',
 codex:'m8 6-6 6 6 6m8-12 6 6-6 6M14 3l-4 18',
 cursor:'m4 3 6 18 3.4-7.6L21 10 4 3Zm9.4 10.4 6.1 6.1',
 dot:'M5.6 13.7a6 6 0 1 1 10.9-5A5.2 5.2 0 0 1 17 19H6a4.3 4.3 0 0 1-.4-8.6M12 13h.1',
 grok:'M19 10.5a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM17 16l5 5m-15-10 2-2 2 3 4-5'
};
function words91(){
 const t=ui31;
 return {
  methods:{desktop:t('桌面端','Desktop'),web:t('网页版','Web'),cli:t('命令行','Command line'),cloud:t('云端服务','Cloud'),api:'API'},
  uses:{draft:t('文稿起草','Drafting'),review:t('内容审阅','Review'),code:t('编程','Coding'),
   test:t('测试','Testing'),edit:t('项目编辑','Editing'),research:t('资料调研','Research'),follow:t('持续跟进','Follow-up')},
  states:{unchecked:t('尚未检测','Not checked'),found:t('已发现','Detected'),shared:t('共用桌面端','Shared desktop app'),
   cloud:t('云端服务','Cloud service'),missing:t('常用位置未发现','Not found locally'),unknown:t('无法确认安装','Unconfirmed')},
  notices:{loading:t('正在读取列表…','Loading list…'),scan:t('正在检查本机…','Checking this computer…'),
   saving:t('正在保存…','Saving…'),invalid:t('结果无法核对，请刷新列表。','Unexpected result. Reload the list.'),
   conflict:t('列表已更新，请核对后再操作。','List changed. Review the latest settings.'),
   busy:t('请等当前任务结束后重试。','Wait for the current task to finish.'),
   storage:t('无法核实本机登记文件。请检查文件或目录权限后刷新。','Cannot verify the local list. Check the file and folder permissions, then reload.'),
   unavailable:t('检测未完成，请重新检测。','Scan incomplete. Try again.'),
   timeout:t('没有收到确认。请重新读取列表，再决定是否重试。','No confirmation received. Reload before retrying.'),
   add:t('已加入列表，未授予权限。','Added without granting access.'),
   change:t('已保存首选方式。','Preference saved.'),remove:t('已从列表移除。','Removed from your list.')}
 }
}
function localCards91(){
 return ['planner','vision'].map((role,i)=>{
  const t=ui31,m=modelInfo.config?.[role],setup=modelInfo.firstUse||stats.status==='setup';
  const active=!!(i?stats.visual:ready()||stats.startup==='vision');
  const state=setup?t('等待配置','Setup required'):modelInfo.switching?t('切换中','Switching'):
   stats.serial&&ready()?t('按需加载','On demand'):active?t('运行中','Running'):
   stats.startup===role?t('加载中','Loading'):i&&ready()?(stats.warning?t('不可用','Unavailable'):t('已释放','Unloaded')):
   stats.status==='starting'?t('连接中','Connecting'):t('离线','Offline');
  const name=setup?t('尚未选择模型','No model selected'):m?.id||t('本机默认','Local default');
  const mode=setup?'':({builtin:'',gguf:'GGUF',api:t('本机 API','Local API')})[m?.mode]||'';
  return '<article class="localCard91"><div class="row"><span class="mark91">'+ic(i?'holo':'cube')+'</span><b>'+
   (i?t('视觉模型','Vision model'):t('规划模型','Planner'))+'</b><span class="light91 right">'+state+'</span></div>'+
   '<div class="name91">'+esc(name)+(mode?' · '+mode:'')+'</div><p>'+
   (i?t('定位控件，核对界面变化','Locate controls and verify the screen'):t('理解任务，规划执行步骤','Understand tasks and plan steps'))+
   '</p></article>'
 }).join('')
}
function paintPair91(){
 const box=$('#pair91');if(!box)return;
 const html=localCards91();if(box.innerHTML!==html)box.innerHTML=html
}
function agentsPage91(){
 const t=ui31;
 return '<div id="agents91">'+title(t('智能体中心','Agent center'),
  t('查看本地双模型，管理外部助手的接入偏好。','View local models and manage preferences for external agents.'),
  '<div class="row wrap">'+btn('page',t('权限中心','Permissions'),'','shield','data-key="permissions"')+
  '<button type="button" class="btn scan91" data-hub91="scan" '+(hub91.pending?'disabled':'')+'>'+ic('scan')+t('检测本机','Scan this PC')+'</button></div>')+
  '<div class="row spread cap91"><h3>'+t('本地双模型','Local models')+'</h3>'+
  btn('page',t('模型与资源','Models & resources'),'link91','arrow','data-key="models"')+
  '</div><div id="pair91">'+localCards91()+'</div><div id="list91">'+external91()+'</div></div>'
}
function status91(row,words){
 return words.states[row.status]+(row.version?' · '+esc(row.version):'')
}
function external91(){
 const t=ui31,h=hub91,w=words91(),items=h.view?.items||[],count=items.filter(x=>x.method).length;
 const disable=h.pending?' disabled':'';
 const shown=items.filter(x=>!h.savedOnly||x.method);
 const detected=items.filter(x=>['shared','found'].includes(x.status));
 const hosts=new Set(detected.map(x=>x.status==='shared'?'shared':x.id)).size;
 const scanned=items.some(x=>!['unchecked','cloud'].includes(x.status));
 const summary=scanned?t('发现 '+hosts+' 个客户端',hosts+' local '+(hosts===1?'client':'clients')):t('未检测本机','PC not scanned');
 const notice=w.notices[h.notice]||'';
 return '<div class="row spread cap91"><h3>'+t('外部智能体','External agents')+'</h3><div class="filter91">'+
  [t('全部','All'),t('已添加','Added')+' '+count].map((label,i)=>'<button data-hub91="'+(i?'saved':'all')+'" aria-pressed="'+(h.savedOnly===!!i)+'">'+label+'</button>').join('')+
  '</div></div><div class="shield91">'+ic('shield')+'<span>'+t('添加只保存偏好。请到协作台逐次确认外发。','Adding saves preferences only. Approve each send in Collaboration.')+
  '</span>'+(items.length?'<span class="right">'+summary+'</span>':'')+'</div>'+
  '<div role="status" aria-live="polite" class="notice91">'+notice+'</div>'+
  (items.length?'<div class="rows91">'+shown.map(r=>{
   const name=names90[items.indexOf(r)],verb=r.method?t('管理','Manage'):t('添加','Add');
   return '<article class="agent91" data-id="'+r.id+'"><div class="info91"><span class="mark91"><svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths91[r.id]+'"/></svg></span>'+
    '<div><b>'+name+'</b><p>'+status91(r,w)+'</p></div></div><div class="uses91">'+r.uses.map(k=>w.uses[k]).join(' · ')+'</div>'+
    '<div class="method91">'+(r.method?'<b>'+w.methods[r.method]+'</b><p>'+t('已登记','Registered')+'</p>':t('未添加','Not added'))+'</div>'+
    '<button type="button" class="btn" data-hub91="edit" data-id="'+r.id+'" aria-label="'+verb+' '+name+'"'+disable+'>'+
    (r.method?'':ic('plus'))+verb+'</button></article>'
  }).join('')+(!shown.length?'<div class="none91">'+t('还没有添加外部助手。','No agents added yet.')+'<button class="btn" data-hub91="all">'+t('查看全部','Show all')+'</button></div>':'')+'</div>':
   h.pending?'':'<button class="btn" data-hub91="view">'+t('重新读取列表','Reload list')+'</button>')
}
function paint91(){
 if(page!=='agents'||!$('#list91'))return;
 const focus=document.activeElement,old=focus?.dataset.hub91,id=focus?.dataset.id;
 $('#agents91 .scan91').disabled=!!hub91.pending;
 $('#list91').innerHTML=external91();
 if(old&&!hub91.pending)Array.from($('#agents91').querySelectorAll('[data-hub91]')).find(b=>b.dataset.hub91===old&&b.dataset.id===id)?.focus({preventScroll:true})
}
function request91(cmd,data={}){
 const h=hub91;
 if(page!=='agents'||h.pending)return;
 const serial=h.serial=h.serial>=2147483647?1:h.serial+1;
 h.pending={serial,cmd,data,before:h.view};
 h.notice=cmd==='view'?'loading':cmd==='scan'?'scan':'saving';
 paint91();
 h.pending.timer=setTimeout(()=>receive91({serial,status:'timeout'}),10000);
 try{post('agents91',{serial,cmd,...data})}catch{receive91({serial,status:'timeout'})}
}
function valid91(m){
 if(!Number.isSafeInteger(m.revision)||m.revision<0||m.revision>2147483647||
    !Array.isArray(m.items)||m.items.length!==names90.length)return false;
 const w=words91();
 return m.items.every((r,i)=>{
  if(!r||r.id!==names90[i].toLowerCase()||r.connected!==false||!Array.isArray(r.permissions)||r.permissions.length)return false;
  if(!Array.isArray(r.methods)||!r.methods.length||!r.methods.every(k=>typeof k==='string'&&Object.hasOwn(w.methods,k))||
     !Array.isArray(r.uses)||!r.uses.length||!r.uses.every(k=>typeof k==='string'&&Object.hasOwn(w.uses,k))||
     !(r.method===null||r.methods.includes(r.method)))return false;
  const states=i===3?['cloud']:['unchecked','missing','unknown','found',...(i<2?['shared']:[])];
  if(!states.includes(r.status)||typeof r.version!=='string')return false;
  if(i===0&&r.status==='shared'&&(m.items[1]?.status!=='shared'||m.items[1]?.version!==r.version))return false;
  return ['shared','found'].includes(r.status)?/^[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}$/.test(r.version):!r.version
 })
}
function receive91(m){
 const h=hub91,p=h.pending;
 if(!p||m.serial!==p.serial)return;
 clearTimeout(p.timer);h.pending=null;
 const saved=['add','change','remove'].includes(p.cmd);
 if(m.status==='busy')h.notice='busy';
 else if(['storage','timeout'].includes(m.status)){h.view=null;h.notice=m.status}
 else if(!['unavailable','ok','conflict'].includes(m.status)||!valid91(m)){
  h.view=null;h.notice='invalid'
 }else if(saved&&m.status==='ok'&&(!p.before||m.revision!==p.data.revision+1||
   m.items.some((x,i)=>x.method!==(x.id===p.data.id?(p.data.method??null):p.before.items[i].method)))){
  h.view=null;h.notice='invalid'
 }else{
  h.view=m;h.notice=m.status!=='ok'?m.status:saved?p.cmd:''
 }
 paint91()
}
function edit91(id){
 const h=hub91,v=h.view,row=v?.items.find(x=>x.id===id);
 if(!row||h.pending)return;
 const t=ui31,w=words91(),name=names90[v.items.indexOf(row)],method=row.method||row.methods[0];
 const live=()=>page==='agents'&&h.view===v&&!h.pending;
 const change=(cmd,fields)=>{if(live())request91(cmd,{id,revision:v.revision,...fields})};
 popup(name,'<div class="pref91"><p>'+status91(row,w)+'</p><h3>'+t('可规划的用途','Potential uses')+'</h3><p>'+
  row.uses.map(k=>w.uses[k]).join(' · ')+'</p><fieldset><legend>'+t('首选接入方式','Preferred connection')+'</legend>'+
  row.methods.map(k=>'<label><input type="radio" name="method" value="'+k+'" '+(method===k?'checked':'')+'>'+w.methods[k]+'</label>').join('')+
  '</fieldset><p>'+t('只在本机记录这项选择，不会启动应用、登录账号或发送任务。','This preference stays on this PC. Fold won’t launch apps, sign in or send tasks.')+'</p>'+
  '<div class="shield91">'+ic('shield')+t('更换接入方式将撤销相关权限。','Changing the method revokes related rules.')+'</div>'+
  (row.method?'<button type="button" class="forget91">'+t('从列表移除','Remove from list')+'</button>':'')+'</div>',
  row.method?t('保存偏好','Save preference'):t('添加到列表','Add to list'),data=>{
   if(row.methods.includes(data.method)&&data.method!==row.method)change(row.method?'change':'add',{method:data.method})
  });
 const remove=$('#popup .forget91');
 if(remove)remove.onclick=()=>{
  if(!live()||!remove.isConnected)return;
  popup(t('移除 ','Remove ')+name+'?', '<p>'+t('移除接入偏好及相关权限规则。应用与账号不受影响。','Remove the preference and related permission rules. Your app and account stay unchanged.')+'</p>',
   t('确认移除','Remove'),()=>change('remove',{confirm:true}))
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('#agents91 [data-hub91]');
 if(!b||!b.isConnected||b.disabled||page!=='agents')return;
 const k=b.dataset.hub91;
 if(k==='saved'||k==='all'){hub91.savedOnly=k==='saved';paint91()}
 else if(k==='edit')edit91(b.dataset.id);
 else if(k==='scan'||k==='view')request91(k)
});
