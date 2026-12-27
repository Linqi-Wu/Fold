'use strict';
const job95={n:0,pending:null,data:null,notice:'',poll:null,text:''};
function leave95(){
 const h=job95;clearTimeout(h.pending?.timer);clearTimeout(h.poll);
 h.data=h.pending=null;h.notice='';
 if($('#popup')?.open&&$('#popup .confirm95'))$('#popup').close()
}
function messages95(){
 const t=ui31;
 return {
  filename:t('请填写工作区根目录下的 .txt 文件名，最多 80 个字符。','Use a .txt filename of up to 80 characters without a folder.'),
  exists:t('已有同名文件，未覆盖。请换一个文件名。','This file exists. Choose another name. Nothing overwritten.'),
  verify:t('未能核实新文件，请先检查工作区。','Could not verify the new file. Check your workspace before retrying.'),
  busy:t('请等待当前任务结束。','Wait for the current task to finish.'),
  register:t('在智能体中心将助手登记为命令行。','Register the command line in Agent center.'),
  client:t('未找到兼容客户端或版本校验失败。','Compatible client unavailable or integrity check failed.'),
  rule:t('请为 Codex → Cursor 创建草稿复核权限。','Grant draft review from Codex to Cursor.'),
  unsafe:t('文本可能包含敏感内容，已拦截。','Possible sensitive content blocked.'),
  changed:t('确认已失效，请刷新后重新预览。','Approval expired or settings changed. Refresh and review again.'),
  denied:t('权限检查未通过。','Access denied.'),storage:t('无法核对本机权限。','Local rules unavailable.'),
  workspace:t('未确认临时目录或内容异常。未发送。','Temporary folder not approved or unexpected content found. Nothing sent.'),
  login:t('请先在官方客户端登录。','Sign in with the official client first.'),
  stopped:t('紧急停止已开启。','Emergency stop is active.'),
  cancelled:t('已取消。已发送的内容无法撤回。','Cancelled. Submitted content cannot be recalled.'),
  timeout:t('等待超时，未自动重试。','Timed out. No automatic retry.'),
  limit:t('返回内容超出限制。','Response too large.'),
  format:t('无法核对客户端回复。','Unrecognized client response.'),
  tools:t('检测到额外工具请求，已拒收结果。','Unexpected tool activity. Result rejected.'),
  failed:t('调用失败。请检查客户端登录、网络和额度。不会自动重发。','Call failed. Check sign-in, network and quota. No automatic retry.'),
  invalid:t('无法确认状态，请刷新。','Cannot confirm status. Refresh to check.')
 }
}
function button95(id,label,enabled=true,primary=false){
 return '<button type="button" class="btn '+(primary?'primary':'')+'" data-job="'+id+'"'+(enabled&&!job95.pending?'':' disabled')+'>'+esc(label)+'</button>'
}
function page95(){
 const h=job95,d=h.data,t=ui31,msg=messages95();
 let out=title(t('协作台','Collaboration'),t('让 Codex 起草或修改内容，满意后保存到本机。','Draft and revise with Codex. Save the result locally when ready.'),
 '<div class="foot95">'+btn('page',t('代码协作','Code changes'),'','code96','data-key="project"')+button95('view',t('刷新状态','Refresh'))+'</div>');
 const error=h.notice||d?.problem;
 if(error)out+='<p role="alert" class="warn95">'+esc(msg[error]||msg.invalid)+'</p>';
 if(!d)return out+(error?'':t('正在检查客户端…','Checking clients…'));
 const stage=d.phase,active=['codex','cursor'].includes(stage),blocked=d.stopped||stopped92;
 const can=k=>d.registered[k]&&d.installed[k]&&!blocked&&!active;
 const status=!d.installed.codex?t('未找到兼容的本机客户端','Compatible client not found'):
  !d.registered.codex?t('请先登记命令行客户端','Register the command-line client first'):
  stage==='codex'?t('等待回复中，请勿重复发送…','Waiting for a reply…'):
  d.draft?t('已收到回复','Reply received'):t('已检测到客户端，发送时核对登录','Client detected. Sign-in checked on send.');
 if(blocked)out+='<p class="warn95">'+msg.stopped+'</p>';
 out+='<section class="actor95"><span class="num95">&lt;/&gt;</span><div><h3>Codex</h3><p>'+status+'</p></div>'+
  (d.installed.codex&&d.method===null?button95('register',t('登记 Codex','Register Codex'),!blocked&&!active,true):
   btn('page',t('智能体中心','Agent center'),'','','data-key="agents"'))+'</section>';
 if(!d.run){
  out+='<section class="card95"><h3><label for="task95">'+t('要交给 Codex 的任务','Task for Codex')+'</label></h3>'+
   '<textarea id="task95" maxlength="280" rows="4" autocomplete="off" placeholder="'+t('例如，写一个函数，计算列表中所有奇数的和。','Example: Write a function that sums odd integers.')+'">'+esc(h.text)+'</textarea>'+
   '<div class="foot95"><small>'+t('仅限单行文字，最多 280 字。','One line, up to 280 characters.')+'</small>'+
   button95('draft',t('预览并发送','Preview task'),can('codex'),true)+'</div></section>'
 }else{
  out+='<section class="card95"><div class="foot95"><h3>'+t('本次任务','Current task')+'</h3>'+
   (active?button95('cancel',t('取消调用','Cancel call')):button95('clear',t('清空任务','Clear task')))+'</div><p>'+esc(d.task)+'</p>';
  if(d.change)out+='<h3>'+t('最近的修改要求','Latest revision request')+'</h3><p>'+esc(d.change)+'</p>';
  if(d.draft){
   out+='<h3>Codex · '+t('第 '+d.round+' 稿','Draft '+d.round)+'</h3><pre id="answer95">'+esc(d.draft)+'</pre>';
   if(d.receipt)out+='<div class="receipt95" role="status">'+ic('shield')+'<div><b>'+t('已保存并校验','Saved and verified')+'</b><p>'+esc(d.receipt.name)+' · '+d.receipt.bytes+' B</p></div></div>';
   if(!active)out+='<div class="foot95"><div>'+(!d.review?button95('revise',t('继续修改','Revise'),can('codex')):'')+'</div>'+
    button95('save',d.receipt?t('另存一份','Save another copy'):t('保存到工作区','Save to workspace'),!blocked&&d.registered.codex,true)+'</div>'
  }
  if(d.review){
   const verdict=d.verdict==='PASS'?t('复核通过','Reviewer approved'):d.verdict==='REVISE'?t('建议修改','Changes requested'):t('需人工判断','Manual judgment needed');
   out+='<h3>Cursor · '+verdict+'</h3><pre>'+esc(d.review)+'</pre><small>'+t('以上是复核意见。折页没有运行代码或修改文件。','Reviewer opinion only. Fold did not run the code or change files.')+'</small>'
  }else if(d.draft&&!active&&d.allowed&&d.registered.cursor){
   out+='<details class="extra95"><summary>'+t('其他协作选项','Other collaboration options')+'</summary>'+
    button95('review',t('预览复核请求','Preview review'),!blocked)+'</details>'
  }
  out+='</section>'
 }
 return out+'<p class="help95">'+t('未保存的草稿仅在本次会话保留。不会自动附带记忆、文件或聊天。外部服务可能保存请求并消耗订阅额度。','Unsaved drafts last for this session only. No automatic memory, files or chat attachments. Providers may retain requests and use subscription quota.')+'</p>'
}
function paint95(){
 const box=$('#desk95');
 if(box&&page==='collab')box.innerHTML=page95()
}
function request95(cmd,fields={}){
 const h=job95;
 if(h.pending||page!=='collab')return;
 clearTimeout(h.poll);
 const serial=++h.n;
 h.pending={cmd,serial,timer:setTimeout(()=>receive95({serial,status:'invalid'}),12000)};
 try{post('collab95',{serial,cmd,...fields})}catch{receive95({serial,status:'invalid'})}
}
function receive95(r){
 const h=job95,p=h.pending,t=ui31;
 if(!p||r.serial!==p.serial||page!=='collab')return;
 clearTimeout(p.timer);h.pending=null;
 if(r.status!=='ok'||!r.registered||!r.installed){
  h.notice=Object.hasOwn(messages95(),r.status)?r.status:'invalid';paint95();return
 }
 h.data=r;h.notice='';
 if(r.run||p.cmd==='clear')h.text='';
 paint95();
 if(['codex','cursor'].includes(r.phase))h.poll=setTimeout(()=>request95('view'),1000);
 if(p.cmd==='prepareFile'){
  const f=r.filePreview;
  if(!f||f.text!==r.draft||typeof f.name!=='string'||!/^[0-9a-f]{32}$/.test(f.ticket)){
   h.notice='invalid';paint95();return
  }
  popup(t('确认保存','Confirm save'),'<div class="confirm95"><b>'+esc(f.name)+'</b><p>'+
   t('只在工作区新建此文本文件并校验，不覆盖、不执行、不外发。将使用或授予本次新建权限。','Create and verify this text file in your workspace. No overwrite, execution or external call. Uses or grants permission for this creation.')+
   '</p><pre>'+esc(f.text)+'</pre></div>',t('确认新建','Create file'),()=>{
    if(h.data===r&&page==='collab')request95('createFile',{run:r.run,ticket:f.ticket,confirm:true})
   });
  return
 }
 if(!['draft','review','revise'].includes(p.cmd))return;
 const v=r.preview,who=p.cmd==='review'?'cursor':'codex';
 if(v?.to!==who||typeof v.text!=='string'||!/^[0-9a-f]{32}$/.test(v.ticket)){
  h.notice='invalid';paint95();return
 }
 const name=who==='codex'?'Codex':'Cursor';
 popup(t('确认发送给 ','Confirm send to ')+name,
 '<div class="confirm95"><p>'+t('以下为完整任务文本，请核对敏感信息。90 秒内有效，可能消耗额度。','Check the full prompt for sensitive details. Valid for 90 seconds. May use quota.')+'</p><pre>'+esc(v.text)+'</pre>'+
 (who==='cursor'?'<label><input type="checkbox" required name="scratch" value="yes"> '+t('允许 Cursor 信任折页为本次请求新建的临时目录。目录仅含限制工具的配置，不含项目文件。Cursor 可能保留该目录的信任记录。','Allow Cursor to trust a fresh temporary folder containing only tool restrictions. No project files. Cursor may remember this folder.')+'</label>':'')+'</div>',
 t('发送给 ','Send to ')+name,fields=>{if(h.data===r&&page==='collab')request95('send',{ticket:v.ticket,confirm:true,trustScratch:who==='cursor'&&fields.scratch==='yes'})})
}
document.addEventListener('input',e=>{if(e.target.id==='task95'&&page==='collab')job95.text=e.target.value});
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-job]'),d=job95.data,t=ui31;
 if(!b||!b.isConnected||b.disabled||!e.isTrusted||page!=='collab'||job95.pending)return;
 const cmd=b.dataset.job;
 if(cmd==='view')return request95('view');
 if(!d)return;
 const live=()=>page==='collab'&&job95.data===d;
 if(cmd==='register')return popup(t('登记 Codex','Register Codex'),'<p class="confirm95">'+
  t('将本机 Codex 命令行加入智能体中心。此次只登记，不发送任务，不授予文件权限。','Add the local command line to Agent center. No task or file access is granted.')+'</p>',
  t('确认登记','Register'),()=>{if(live())request95('register',{registry:d.registry,confirm:true})});
 if(cmd==='revise')return popup(t('继续修改','Revise draft'),'<div class="confirm95"><label>'+
  t('修改要求','Requested change')+'<input required name="text" maxlength="280" autocomplete="off"></label><p>'+
  t('只附上当前草稿。新回复会替换当前草稿，已保存的文件保留。','Only the current draft is attached. A new answer replaces the draft. Saved files are preserved.')+'</p></div>',
  t('预览请求','Preview request'),v=>{if(live())request95('revise',{run:d.run,text:v.text})});
 if(cmd==='save')return popup(t('保存到工作区','Save to workspace'),'<div class="confirm95"><label>'+
  t('文本文件名','Text filename')+'<input required name="name" maxlength="80" autocomplete="off" value="Codex-'+esc(d.run.slice(0,10))+
  '.txt"></label><p>'+t('仅保存当前回复。文件名已存在时会停止。','Only the current reply is saved. Stops if the name exists.')+'</p></div>',
  t('核对内容','Review file'),v=>{if(live())request95('prepareFile',{run:d.run,name:v.name})});
 if(cmd==='draft')return request95(cmd,{text:$('#task95').value});
 if(cmd==='review'||cmd==='cancel')return request95(cmd,{run:d.run});
 if(cmd==='clear')popup(t('清空任务？','Clear task?'),'<p class="confirm95">'+t('清空本次任务与回复。已保存的文件和外部服务记录会保留。','Remove the current task and replies from Fold. Saved files and provider records are unaffected.')+'</p>',
 t('清空','Clear'),()=>{if(job95.data===d)request95(cmd,{run:d.run,confirm:true})})
});
