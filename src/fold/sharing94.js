'use strict';
const share94={serial:0,pending:null,data:null,tab:'links',message:''};
function clear94(){
 const h=share94;
 clearTimeout(h.pending?.timer);h.pending=null;h.data=null;h.message='';h.tab='links';
 if($('#popup')?.open&&$('#popup .modal94'))$('#popup').close()
}
function text94(){
 const t=ui31;
 return {project:t('请打开已保存的普通对话，在分层记忆设置中填写项目名并启用项目记忆。','Open a saved regular chat, name its project and enable project memory in Memory settings.'),
  busy:t('请等待当前任务结束。','Wait for the current task to finish.'),
  unsafe:t('包含疑似敏感内容或指令，未保存。请改用简短的非敏感文字。','Possible sensitive text or instruction. Use a short non-sensitive note.'),
  duplicate:t('该助手已获得这条便签，请先撤销旧共享。','Already shared with this agent. Revoke the existing link first.'),
  rule:t('请先在权限中心按本项目名设置读写规则。','Set the relevant memory rules for this exact project in Permissions.'),
  limit:t('已达记录上限，请先检查已有记录。','Record limit reached. Review the existing entries.'),
  changed:t('预览已过期或设置已变化。请刷新再试。','Preview expired or settings changed. Refresh and try again.'),
  invalid:t('无法确认结果，请重新读取。','Could not confirm the result. Reload to verify.'),
  stopped:t('已紧急停止，无法新增。','Emergency stop is active. New entries are blocked.'),
  storage:t('无法安全读取本机记录，操作已停止。','Local records unavailable. Operation stopped.'),
  denied:t('此请求未获许可。','Request denied.'),
  commit:t('已确认，仅在本机生效。','Confirmed locally.'),
  revoke:t('已撤销，原便签保留。','Access revoked. Source note retained.'),
  forget:t('已移除此私有记录。','Private record removed.'),
  loading:t('正在读取…','Loading…')}
}
function control94(k,label,attrs='',strong=false){
 return '<button type="button" class="btn '+(strong?'primary':'')+'" data-sharing="'+k+'" '+attrs+
  (share94.pending?' disabled':'')+'>'+esc(label)+'</button>'
}
function stamp94(ts){
 return esc(new Date(ts*1000).toLocaleString(english31()?'en-US':'zh-CN',{dateStyle:'short',timeStyle:'short'}))
}
function page94(){
 const t=ui31,h=share94,d=h.data;
 const titleBar=title(t('共享记忆','Shared memory'),t('助手只能通过折页访问已授权的内容。外部账号尚未连接。','Agents can access approved content through Fold. External accounts are disconnected.'),
  btn('page',t('权限中心','Permissions'),'','shield','data-key="permissions"'));
 const notice='<div class="notice94" role="status">'+esc(text94()[h.message]||'')+'</div>';
 if(!d||d.chat!==chat47.id||chat47.temp){
  return titleBar+notice+'<div class="none92">'+ic('share94')+'<h3>'+t('从命名项目开始','Start with a named project')+'</h3><p>'+
   t('从「记忆与偏好」设置项目，再在对话中把一条消息保存为项目约定。','Set a project under Memory, then save a project note in the conversation.')+'</p>'+
   btn('page',t('记忆与偏好','Memory'),'','layers93','data-key="memory"')+control94('view',t('重新读取','Reload'))+'</div>'
 }
 const ready=!d.stopped&&!stopped92,canRead=d.access.some(a=>a.read);
 const intro='<div class="hero94"><div><small>'+t('当前项目','Current project')+'</small><h2>'+esc(d.project)+'</h2><p>'+
  (ready?t('仅共享逐条确认的便签。私有记录和留言不进入普通问答。','Only confirmed notes are shared. Private entries and replies stay out of chat recall.'):text94().stopped)+
  '</p></div><div class="row wrap">'+(ready&&d.access.length?control94('privateNote',t('新建私有记录','New private note')):'')+
  (ready&&d.notes.length&&canRead?control94('new',t('共享便签','Share note'),'',true):'')+'</div></div>';
 const counts=d.access.map(a=>'<div class="access94"><b>'+esc(clients92[a.agent])+'</b><small>'+esc(words91().methods[a.method])+
  '</small><span>'+(a.read&&a.write?t('可读 · 可新增','Read · append'):a.read?t('可读','Read'):a.write?t('仅新增','Append only'):t('未授权','No access'))+'</span></div>').join('');
 const tutorial=!d.access.length?t('先到智能体中心添加助手。','Add an agent in Agent center first.'):
  !ready?'':!d.notes.length?t('本对话暂无符合条件的项目便签。请在文字问答下选择「记住 → 项目约定」。','No eligible project notes here. Choose Remember → Project under a text answer.'):
  !canRead?t('请在权限中心新建「读取项目记忆」规则，目标填上方项目名。','Grant Read agent memory for this exact project in Permissions.'):'';
 const help='<div class="actors94">'+counts+'</div>'+(tutorial?'<div class="help94">'+tutorial+
  (!d.access.length?btn('page',t('智能体中心','Agent center'),'','agents91','data-key="agents"'):'')+'</div>':'');
 const tabs='<div class="tabs94 filter91">'+[['links',t('共享便签','Shared')],['private',t('私有记录','Private')],['audit',t('操作记录','Activity')]].map(([k,name])=>
  '<button type="button" data-sharing="'+k+'" aria-pressed="'+(h.tab===k)+'">'+name+' '+d[k].length+'</button>').join('')+'</div>';
 let rows='';
 if(h.tab==='audit'){
  const names={store:t('私有记录新增','Private note added'),share:t('共享已确认','Shared'),revoke:t('已撤销','Revoked'),
    expire:t('共享失效','Link expired'),detach:t('登记已变更','Registration changed'),reply:t('收到留言','Reply added'),forget:t('移除私有记录','Private note removed')};
  rows='<p class="help94">'+t('工作区最近 100 条操作。授权使用情况可在权限中心查阅。','Latest 100 workspace events. See Permissions for rule usage.')+'</p>'+
   '<ol class="audit92">'+d.audit.map(r=>'<li><span>'+esc(names[r.event])+'</span><span>'+esc(clients92[r.agent])+(r.ref?' · '+esc(r.ref.slice(0,8)):'')+'</span><time>'+stamp94(r.stamp)+'</time></li>').join('')+'</ol>'
 }else{
  const priv=h.tab==='private';
  rows=d[h.tab].map(r=>{
   const ref=' data-id="'+esc(r.id)+'"';
   const what=priv?(r.retired?t('已隔离 · 原登记已变更','Isolated · old registration'):r.source==='agent'?t('助手写入','Agent entry'):t('用户保存','Saved by you')):
    t('来源 #','Source #')+r.seq+' · '+(r.write_rule?t('可留言','Replies enabled'):t('只读','Read only'))+' · '+r.replies+t(' 条留言',' replies');
   return '<article class="line94"><div><b>'+esc(clients92[r.agent])+'</b><small>'+esc(words91().methods[r.method])+' · '+esc(r.id.slice(0,8))+'</small></div><div><b>'+what+
    '</b><small>'+stamp94(r.stamp)+'</small></div><div class="row wrap">'+control94('inspect',t('查看','View'),ref)+
    control94(priv?'forget':'revoke',priv?t('移除','Remove'):t('撤销','Revoke'),ref)+'</div></article>'
  }).join('');
  rows=rows?'<div class="rows94">'+rows+'</div>':'<div class="none92">'+ic(priv?'shield':'share94')+
   '<h3>'+(priv?t('暂无私有记录','No private entries'):t('尚未共享便签','No shared notes'))+'</h3><p>'+
   (priv?t('每条记录只属于一个助手和项目。','Each entry belongs to one agent and project.'):t('授权后还需要逐条选择并确认。','Choose and confirm individual notes after granting access.'))+'</p></div>'
 }
 return titleBar+intro+help+tabs+notice+rows
}
function paint94(){
 const box=$('#sharing94');if(page==='sharing'&&box)box.innerHTML=page94()
}
function send94(cmd,data={}){
 const h=share94,id=chat47.id;
 if(page!=='sharing'||h.pending)return;
 if(!id||chat47.temp){clear94();h.message='project';paint94();return}
 const serial=++h.serial;
 h.pending={cmd,serial,id,epoch:chat47.epoch,data};h.message='loading';
 h.pending.timer=setTimeout(()=>receive94({serial,status:'invalid'}),12000);
 paint94();
 try{post('sharing94',{id,cmd,serial,...data})}catch{receive94({serial,status:'invalid'})}
}
function receive94(m){
 const h=share94,p=h.pending,t=ui31;
 if(!p||p.serial!==m.serial)return;
 clearTimeout(p.timer);h.pending=null;
 if(page!=='sharing'||chat47.temp||chat47.id!==p.id||chat47.epoch!==p.epoch){clear94();return}
 h.message='';
 if(m.status!=='ok'){
  h.message=Object.hasOwn(text94(),m.status)?m.status:'invalid';
  if(!['unsafe','duplicate','rule','limit','busy'].includes(h.message))h.data=null
 }else if(p.cmd==='store'||p.cmd==='prepare'){
  const r=m.preview,priv=p.cmd==='store',d=h.data;
  if(!r||!/^[0-9a-f]{32}$/.test(m.ticket)||r.agent!==p.data.agent||r.project!==d?.project||
     !d.access.some(a=>a.agent===r.agent&&a.method===r.method)||typeof r.text!=='string'||
     (priv?r.kind!=='private':r.kind!=='project'||r.seq!==p.data.seq||r.rev!==p.data.rev||!!r.write!==p.data.reply))h.message='invalid';
  else if(!$('#popup').open){
   const mode=priv?t('私有记录','Private note'):r.write?t('可读、可留言','Read and reply'):t('只读','Read only');
   popup(priv?t('确认保存','Confirm private note'):t('确认共享','Confirm sharing'),'<div class="modal94"><b>'+esc(clients92[r.agent])+' · '+esc(words91().methods[r.method])+
    '</b><p>'+esc(r.project)+' · '+mode+(priv?'':' · #'+r.seq)+'</p><blockquote>'+esc(r.text)+'</blockquote><p>'+
    (r.masked?t('已处理部分敏感内容，请再次检查。','Some content was masked. Review it again.'):t('请检查文字中是否仍有隐私信息。','Check for remaining private details.'))+
    (r.expires?' '+t('便签到期时间 ','Source expires ')+stamp94(r.expires):'')+'</p><p>'+
    t('仅保存本机设置，不向外部账号发送内容。','Local settings only. Nothing will be sent externally.')+'</p></div>',
    t('确认','Confirm'),()=>{if(h.data===d&&p.id===chat47.id)send94('commit',{ticket:m.ticket})})
  }
 }else if(p.cmd==='inspect'){
  const item=m.item;
  if(!item||!Array.isArray(item.replies)||!Object.hasOwn(clients92,item.agent))h.message='invalid';
  else if(!$('#popup').open)popup(clients92[item.agent],'<div class="modal94"><p>'+
    (item.kind==='private'?t('私有记录','Private entry'):t('项目便签 #','Project note #')+item.seq)+'</p><blockquote>'+esc(item.text)+'</blockquote>'+
    item.replies.map(v=>'<p>'+t('助手留言 · ','Agent reply · ')+stamp94(v.stamp)+'</p><blockquote>'+esc(v.body)+'</blockquote>').join('')+'</div>')
 }else if(typeof m.project==='string'&&['access','notes','links','private','audit'].every(k=>Array.isArray(m[k]))){
  h.data={...m,chat:p.id};h.message=p.cmd==='view'?'':p.cmd;
  if(p.cmd==='commit')h.tab=m.private.length>(h.before||0)?'private':'links'
 }else{h.data=null;h.message='invalid'}
 paint94()
}
function form94(priv){
 const d=share94.data,t=ui31;
 const agents=d.access.filter(a=>priv||a.read).map(a=>[a.agent,clients92[a.agent]+' · '+words91().methods[a.method]]);
 const note=priv?'<label>'+t('私有内容','Private text')+'<textarea name="text" required rows="3" maxlength="240"></textarea></label>':
  selectField('seq',d.notes.map(n=>[String(n.seq),'#'+n.seq+' · '+n.title]),t('当前对话的项目便签','Project note from this chat'))+
  '<label class="reply94"><input type="checkbox" name="reply">'+t('允许留言，保留原文','Allow replies, keep the original')+'</label>';
 popup(priv?t('新建私有记录','New private note'):t('共享便签','Share note'),
  '<div class="modal94">'+selectField('agent',agents,t('接收助手','Recipient'))+note+'<p>'+
  (priv?t('只有该助手获得本项目读取权限后才能读取。本机用户可管理。','This agent needs project read access to retrieve it. The local user can manage it.'):
  t('允许留言还需本项目的新增权限。下一步预览实际共享的文字。','Replies also require append access. Review the actual text next.'))+'</p></div>',
  t('预览','Preview'),v=>{
   if(d!==share94.data||d.chat!==chat47.id)return;
   share94.before=d.private.length;
   if(priv)send94('store',{agent:v.agent,text:v.text});
   else{
    const n=d.notes.find(x=>x.seq===Number(v.seq));
    if(n)send94('prepare',{agent:v.agent,seq:n.seq,rev:n.rev,reply:v.reply==='on'})
   }
  });
 if(!priv){
  const box=$('#popup [name=reply]'),agent=$('#popup [name=agent]');
  function set(){box.disabled=!d.access.some(a=>a.agent===agent.value&&a.write);if(box.disabled)box.checked=false}
  agent.onchange=set;set()
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('#sharing94 [data-sharing]'),h=share94,t=ui31;
 if(!b||!e.isTrusted||!b.isConnected||page!=='sharing'||h.pending)return;
 const k=b.dataset.sharing,key=b.dataset.id,d=h.data;
 if(k==='view'){send94(k);return}
 if(!d||d.chat!==chat47.id||chat47.temp)return;
 if(['links','private','audit'].includes(k)){h.tab=k;h.message='';paint94()}
 else if(k==='new'||k==='privateNote')form94(k!=='new');
 else if(k==='inspect')send94(k,{key});
 else if(k==='forget'||k==='revoke'){
  const priv=k==='forget';
  popup(priv?t('移除私有记录？','Remove private entry?'):t('撤销这条共享？','Revoke access?'),
   '<div class="modal94"><p>'+(priv?t('该记录会从本机移除，无法恢复。','The entry will be permanently removed.'):
   t('停止后续读取并删除关联留言。原便签保留。无法收回已读内容。','Blocks future access and deletes linked replies. The original remains. Already read content cannot be recalled.'))+'</p></div>',
   t('确认','Confirm'),()=>{if(h.data===d&&d.chat===chat47.id)send94(k,priv?{key,confirm:true}:{key})})
 }
});
