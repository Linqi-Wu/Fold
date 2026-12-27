'use strict';
const policy92={serial:0,pending:null,data:null,tab:'rules',note:'',timer:0};
const clients92={chatgpt:'ChatGPT',codex:'Codex',cursor:'Cursor',dot:'Dot',grok:'Grok'};
function words92(){
 const t=ui31;
 return {
  ops:{read:t('读取文件','Read files'),create:t('新建文件','Create files'),app:t('查看应用状态','Inspect app status'),
   https:t('访问指定域名','HTTPS access'),share:t('共享任务摘要','Share task summary'),review:t('草稿复核 · Codex → Cursor','Draft review · Codex → Cursor'),
   memory_read:t('读取项目记忆','Read agent memory'),memory_write:t('新增记忆与留言','Add memory and replies')},
  times:{once:t('仅一次','One use'), '15m':t('15 分钟','15 minutes'),'1h':t('1 小时','1 hour'),always:t('直至撤销','Until revoked')},
  events:{grant:t('已授权','Granted'),revoke:t('已撤销','Revoked'),expire:t('已过期','Expired'),detach:t('登记变化，已撤销','Registration changed'),
   stop:t('紧急停止，已清空规则','Stop · rules cleared'),resume:t('已解除停止','Stop lifted'),deny:t('已拒绝','Denied'),
   use:t('执行前放行','Authorized'),done:t('执行完成','Completed'),fail:t('执行失败','Failed'),
   check_yes:t('试算通过','Check passed'),check_no:t('试算拒绝','Check denied')},
  apps:{notepad:t('记事本','Notepad'),explorer:t('资源管理器','File Explorer')},
  notices:{scope:t('范围无效。请按说明填写单个目标。','Enter a single valid target as shown.'),
   conflict:t('登记或权限已变化，已刷新列表。请重新核对。','Settings changed. Review the updated list.'),
   unregistered:t('请先在智能体中心添加相关助手。','Add the relevant agents first.'),
   expired:t('确认已过期，请重新预览。','Preview expired. Review again.'),
   stopped:t('紧急停止期间无法授权。','Cannot grant access while stopped.'),
   overlap:t('范围与同类规则重叠。请先撤销旧规则。','Overlapping rule. Revoke the existing rule first.'),
   limit:t('已达到 64 条规则的上限。','The 64-rule limit has been reached.'),
   busy:t('请等当前任务结束后重试。','Wait for the current task to finish.'),
   storage:t('无法安全读写权限文件，已暂停执行。请检查本机配置并重新读取。','Cannot verify local settings. Execution paused. Check the files and reload.'),
   invalid:t('未能确认结果，请重新读取。','Result unconfirmed. Reload to check.'),
   loading:t('正在核对…','Checking…'),grant:t('规则已保存。尚未发送任务。','Rule saved. No task sent.'),
   revoke:t('已撤销这条规则。','Rule revoked.'),resume:t('已解除停止。原有权限不会恢复。','Stop lifted. Previous rules were not restored.'),
   stop:t('已阻止新任务并清空权限。正在执行的步骤可能需要时间结束。','New tasks blocked and rules cleared. Current steps may need time to finish.'),
   yes:t('规则匹配。没有执行操作或消耗单次权限。','Rule matched. Nothing ran and no grant was consumed.'),
   no:t('没有匹配的规则，默认拒绝。','No matching rule. Denied by default.')}
 }
}
function scopeText92(r,w){
 if(r.op==='app')return w.apps[r.scope]||'';
 if(r.op==='share'||r.op==='review')return clients92[r.scope]||'';
 return (r.op==='https'?'https://':'')+r.scope
}
function button92(k,text,icon='',primary=false,attrs=''){
 const disabled=policy92.pending&&k!=='stop'?'disabled':'';
 return '<button type="button" class="btn '+(primary?'solid92':'')+'" data-policy="'+k+'" '+disabled+' '+attrs+'>'+(icon?ic(icon):'')+esc(text)+'</button>'
}
function policyPage92(){
 const t=ui31,h=policy92,d=h.data,w=words92(),keys=d?Object.keys(d.entries):[];
 const halted=stopped92||d?.stopped;
 const titleBar=title(t('权限中心','Permissions'),t('只管理经折页调度的请求。外发仍需单独确认。','Rules apply to requests routed through Fold. Sending requires a separate confirmation.'),
  halted?(d?button92('resume',t('解除停止','Lift stop'),'play'):''):button92('stop',t('紧急停止','Emergency stop'),'stop92'));
 const banner='<div class="banner92 '+(halted?'halted':'')+'">'+ic(halted?'stop92':'shield')+
  '<div><b>'+(halted?t('任务已暂停','Tasks paused'):t('默认拒绝','Deny by default'))+'</b><p>'+
  (halted?t('解除后仍需重新授权。','Grant permissions again after lifting the stop.'):
    t('按助手、操作和具体目标授权。紧急停止会清空全部规则并阻止新任务。','Grant by agent, action and target. Emergency stop clears all rules and blocks new tasks.'))+
  '</p></div></div>';
 const notice='<div class="note92" role="status" aria-live="polite">'+esc(w.notices[h.note]||'')+'</div>';
 if(!d)return titleBar+banner+notice+(h.pending?'':button92('view',t('重新读取','Reload'),'refresh'));
 const tabs='<div class="strip92"><div class="filter91">'+['rules','audit'].map((k,i)=>
  '<button data-policy="'+k+'" aria-pressed="'+(h.tab===k)+'">'+(i?t('操作记录','Activity'):t('权限规则','Rules')+' '+d.rules.length)+'</button>').join('')+
  '</div><div class="row wrap">'+(!halted&&keys.length?
   button92('check',t('试算权限','Check access'),'search')+button92('new',t('新建规则','New rule'),'plus',true):'')+'</div></div>';
 let body='';
 if(h.tab==='audit'){
  body='<p class="explain92">'+t('最近 100 条记录。日志不保存目标路径、域名或实际内容。','Last 100 events. Logs omit target paths, hosts and content.')+'</p>'+
   (d.audit.length?'<ol class="audit92">'+d.audit.map(a=>'<li><span>'+esc(w.events[a.event])+'</span><span>'+
     esc([clients92[a.id],w.ops[a.op],a.rule?'#'+a.rule:''].filter(Boolean).join(' · '))+'</span><time>'+
     esc(new Date(a.ts*1000).toLocaleString(english31()?'en-US':'zh-CN',{hour12:false}))+'</time></li>').join('')+'</ol>':
    empty(t('暂无记录','No activity yet'),t('授权、撤销和试算会显示在这里。','Grants, revocations and checks will appear here.'),'history'))
 }else if(!d.rules.length){
  const intro=halted?t('解除停止后再创建规则。','Lift the stop before creating rules.'):keys.length?
   t('选择“新建规则”，或先试算某个请求是否会被允许。','Create a rule or check whether a request would be allowed.'):
   t('先在智能体中心添加助手，再为它划定操作范围。','Add an agent before choosing its scope.');
  body='<div class="none92">'+ic('shield')+'<h3>'+t('暂无权限规则','No permission rules')+'</h3><p>'+intro+'</p>'+
   (!keys.length?btn('page',t('前往智能体中心','Go to agent center'),'solid92','arrow','data-key="agents"'):'')+'</div>'
 }else{
  body='<div class="rows92">'+d.rules.map(r=>{
   const lifetime=r.seconds===null?w.times[r.duration]:t('剩余约 '+Math.ceil(r.seconds/60)+' 分钟','About '+Math.ceil(r.seconds/60)+' min left');
   return '<article><div><b>'+esc(clients92[r.id])+'</b><p>'+esc(words91().methods[r.method])+' · #'+r.rule+'</p></div><div><b>'+esc(w.ops[r.op])+
    '</b><p class="target92">'+esc(scopeText92(r,w))+'</p></div><div class="life92">'+esc(lifetime)+'</div>'+
    button92('revoke',t('撤销','Revoke'),'','', 'data-rule="'+r.rule+'" aria-label="'+t('撤销规则 ','Revoke rule ')+r.rule+'"')+'</article>'
  }).join('')+'</div>'
 }
 return titleBar+banner+tabs+notice+body+'<div class="to94">'+btn('page',t('管理共享记忆','Manage shared memory'),'','share94','data-key="sharing"')+'</div>'+'<p class="explain92">'+
  t('移除助手或变更接入方式会撤销相关规则。单次和限时授权在退出折页时失效。','Removing an agent or changing its connection revokes related rules. One-use and timed grants end when Fold exits.')+'</p>'
}
function paint92(){
 const box=$('#policy92');
 if(box&&page==='permissions')box.innerHTML=policyPage92()
}
function request92(cmd,data={}){
 const h=policy92;
 if(cmd!=='stop'&&(h.pending||page!=='permissions'))return;
 clearTimeout(h.timer);clearTimeout(h.pending?.timer);
 const serial=h.serial=h.serial>=2147483647?1:h.serial+1;
 h.pending={cmd,serial,data};h.note='loading';
 h.pending.timer=setTimeout(()=>receive92({serial,status:'invalid'}),12000);
 paint92();
 try{post('permissions92',{cmd,serial,...data})}catch{receive92({serial,status:'invalid'})}
}
function valid92(m){
 const w=words92(),known=(obj,key)=>typeof key==='string'&&Object.hasOwn(obj,key);
 return Number.isSafeInteger(m.revision)&&m.revision>=0&&Number.isSafeInteger(m.registry)&&m.registry>=0&&
  typeof m.stopped==='boolean'&&m.entries&&typeof m.entries==='object'&&!Array.isArray(m.entries)&&
  Object.entries(m.entries).every(([k,v])=>known(clients92,k)&&known(words91().methods,v))&&
  Array.isArray(m.rules)&&m.rules.length<=64&&m.rules.every(r=>r&&known(m.entries,r.id)&&
   known(w.ops,r.op)&&known(w.times,r.duration)&&r.method===m.entries[r.id]&&typeof r.scope==='string'&&
   Number.isSafeInteger(r.rule)&&r.rule>0&&(r.seconds===null||Number.isSafeInteger(r.seconds)&&r.seconds>=0))&&
  Array.isArray(m.audit)&&m.audit.length<=100&&m.audit.every(a=>a&&known(w.events,a.event)&&Number.isSafeInteger(a.ts)&&
   (!a.id||known(clients92,a.id))&&(!a.op||known(w.ops,a.op))&&Number.isSafeInteger(a.rule))
}
function receive92(m){
 const h=policy92,p=h.pending;
 if(!p||m.serial!==p.serial)return;
 clearTimeout(p.timer);h.pending=null;
 if(m.status==='storage'||!valid92(m)){
  h.data=null;h.note=m.status==='storage'?'storage':'invalid';
  if(m.stopped===true)stopped92=true
 }else{
  h.data=m;stopped92=m.stopped;
  h.note=m.status==='ok'?(p.cmd==='check'?(m.allowed===true?'yes':'no'):p.cmd==='view'||p.cmd==='prepare'?'':p.cmd):
   Object.hasOwn(words92().notices,m.status)?m.status:'invalid';
  const remaining=m.rules.map(r=>r.seconds).filter(Number.isFinite);
  if(remaining.length)h.timer=setTimeout(function refresh92(){
   if(page!=='permissions'||h.pending)return;
   if($('#popup').open)h.timer=setTimeout(refresh92,2000);else request92('view')
  },Math.min(60,...remaining)*1000+250);
  if(p.cmd==='prepare'&&m.status==='ok'&&page==='permissions'){
   const r=m.preview,raw=p.data.scope.replaceAll('\\','/');
   const expected=p.data.op==='https'?raw.toLowerCase():raw;
   if(r&&['id','op','duration'].every(k=>r[k]===p.data[k])&&r.method===m.entries[r.id]&&
      r.scope===expected&&/^[0-9a-f]{32}$/.test(m.ticket))confirm92(m);
   else h.note='invalid'
  }
 }
 header();enable();paint92();
 if(p.cmd==='stop'&&page!=='permissions')notify(words92().notices[h.note]||'')
}
function select92(name,obj,chosen){
 return '<select name="'+name+'">'+Object.entries(obj).map(([key,value])=>'<option value="'+esc(key)+'" '+(chosen===key?'selected':'')+'>'+esc(value)+'</option>').join('')+'</select>'
}
function form92(check){
 const d=policy92.data,w=words92(),t=ui31;
 if(!d||!Object.keys(d.entries).length||stopped92)return;
 const options=Object.fromEntries(Object.keys(d.entries).map(k=>[k,clients92[k]]));
 const name=check?t('试算权限','Check access'):t('新建规则','New rule');
 popup(name,'<div class="edit92"><label>'+t('发起助手','Agent')+select92('id',options)+'</label>'+
  '<label>'+t('操作','Action')+select92('op',w.ops)+'</label><div id="scope92"></div>'+
  (check?'':'<label>'+t('有效期','Duration')+select92('duration',w.times)+'</label>')+
  '<p>'+ (check?t('只核对规则，不访问目标，也不消耗单次权限。','Checks rules only. No target access or grant consumption.'):
    t('下一步将展示授权范围，确认后才会保存。','Review the exact scope before you grant access.'))+'</p></div>',
  check?t('开始试算','Check'):t('核对范围','Review scope'),data=>{
   if(policy92.data!==d){request92('view');return}
   request92(check?'check':'prepare',{...data,revision:d.revision,registry:d.registry})
  });
 const form=$('#popup form'),s=form.elements;
 function update(){
  const op=s.op.value,box=$('#scope92');
  let input='',label='',desc='',blocked=false;
  if(op==='review'){
   label=t('接收助手','Recipient');input=select92('scope',{cursor:'Cursor'});
   blocked=s.id.value!=='codex'||d.entries.codex!=='cli'||d.entries.cursor!=='cli';
   desc=blocked?t('请将两位助手设为命令行，并选择 Codex 发起。','Select Codex and register both command lines.'):t('仅允许把任务和草稿交给 Cursor。仍需逐次核对。','Task and draft only. Each send requires your confirmation.')
  }else if(op==='share'){
   const others=Object.fromEntries(Object.entries(options).filter(([key])=>key!==s.id.value));
   blocked=!Object.keys(others).length;
   label=t('接收助手','Recipient');input=select92('scope',others);
   desc=blocked?t('请先添加第二个助手。','Add a second agent first.'):t('只允许单向摘要。每次实际发送仍须确认。','One direction only. Each actual send still needs approval.')
  }else if(op==='memory_read'||op==='memory_write'){
   const current=chat47.data?.memory48?.layers?.project||'';
   label=t('精确项目名','Exact project name');
   input='<input name="scope" required maxlength="40" autocomplete="off" value="'+esc(current)+'">';
   desc=op==='memory_read'?t('仅限该助手在此项目的私有记录和你另行确认的共享便签。','Only this agent’s private records and individually shared project notes.'):
    t('允许新增私有记录，或在另行允许留言的便签下回复。不可覆盖原文。','Allows new private records and replies to selected notes. No overwrites.')
  }else if(op==='app'){
   label=t('目标应用','Application');input=select92('scope',w.apps);
   desc=t('仅后台查询状态，不允许点击、输入或激活窗口。','Background status only. No clicks, typing or activation.')
  }else{
   const web=op==='https';
   label=web?t('精确域名','Exact host'):t('工作区相对路径','Workspace path');
   input='<input name="scope" required maxlength="180" autocomplete="off" spellcheck="false" placeholder="'+
    (web?'docs.example.org':t('资料/计划.txt','Notes/plan.txt'))+'">';
   desc=web?t('仅此 HTTPS 域名。请勿输入网址、端口、IP 或通配符。','Exact HTTPS host. No URLs, ports, IPs or wildcards.'):
    t('支持 TXT、MD、CSV、JSON，最多 1 MiB。','TXT, MD, CSV or JSON up to 1 MiB. ')+
    (check?t('请填写单个文件名。','Enter one file path.'):t('目录以 / 结尾，仅包括直接子文件。','End a folder with / for direct files only.'))+
    (op==='create'?t('禁止覆盖。',' Never overwrites.'):'')
  }
  box.innerHTML='<label>'+label+input+'</label><p>'+desc+'</p>';
  form.querySelector('[type=submit]').disabled=blocked
 }
 s.id.onchange=s.op.onchange=update;update()
}
function confirm92(m){
 if(!/^[0-9a-f]{32}$/.test(m.ticket)||$('#popup').open)return;
 const w=words92(),t=ui31,r=m.preview;
 const rows=[[t('助手','Agent'),clients92[r.id]+' · '+words91().methods[r.method]],[t('操作','Action'),w.ops[r.op]],
  [t('目标','Target'),scopeText92(r,w)],[t('有效期','Duration'),w.times[r.duration]]];
 const hint=r.duration==='once'?t('执行前消耗一次，执行失败也不退还。','Consumed before execution, even if the operation fails.'):
  r.duration==='always'?t('重启后保留，直至撤销。','Persists across restarts until revoked.'):
  t('到期或退出折页时失效。','Ends on expiry or when Fold exits.');
 popup(t('确认授权','Confirm permission'),'<div class="review92">'+rows.map(([a,b])=>'<p><span>'+esc(a)+'</span><b>'+esc(b)+'</b></p>').join('')+
  '</div><p>'+hint+'</p><p class="small">'+t('本次只保存规则，不会连接账号或执行操作。','Saves a rule only. No sign-in or action will occur.')+'</p>',
  t('确认授权','Grant access'),()=>request92('grant',{ticket:m.ticket,revision:m.revision,registry:m.registry}))
}
document.addEventListener('click',e=>{
 const b=e.target.closest('#policy92 [data-policy]');
 if(!b||!b.isConnected||!e.isTrusted||b.disabled||page!=='permissions')return;
 const k=b.dataset.policy,d=policy92.data,t=ui31;
 if(k==='rules'||k==='audit'){policy92.tab=k;paint92()}
 else if(k==='view'||k==='stop')request92(k);
 else if(k==='new'||k==='check')form92(k==='check');
 else if(k==='revoke'&&d)request92('revoke',{rule:Number(b.dataset.rule),revision:d.revision});
 else if(k==='resume'&&d)popup(t('解除紧急停止？','Lift emergency stop?'),
  '<p>'+t('允许接收新任务。到期的定时任务可能继续运行，已清空的权限不会恢复。','New work will be allowed. Due scheduled work may resume. Cleared grants will not return.')+'</p>',
  t('确认解除','Lift stop'),()=>request92('resume',{revision:d.revision,confirm:true}))
});
