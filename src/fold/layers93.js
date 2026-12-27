'use strict';
function names93(){
 const t=ui31;
 return {
  working:[t('工作记忆','Working'),t('最近六轮文字问答和本对话便签','Last six text exchanges and chat notes')],
  episode:[t('情景记忆','Episodic'),t('更早的原话、历史要点与单次引用','Older exchanges, highlights and one-time quotes')],
  project:[t('项目记忆','Project'),t('同一项目中确认的约定','Confirmed notes in the same project')],
  preference:[t('长期偏好','Preferences'),t('本工作区跨项目使用的问答偏好','Text preferences across this workspace')],
  skill:[t('技能记忆','Skills'),t('同项目内与问题匹配的操作经验，只供参考','Matching procedures in this project, for reference only')]
 }
}
function durations93(edit){
 const t=ui31;
 return [...(edit?[['keep',t('保持原有效期','Keep current expiry')]]:[]),
  ['always',t('直至忘记','Until forgotten')],['hour',t('1 小时','1 hour')],['day',t('1 天','1 day')],
  ['week',t('7 天','7 days')],['month',t('30 天','30 days')]]
}
function deadline93(n){
 if(n.active===false)return ' · '+ui31('此层已关闭','Layer off');
 if(!n.expires)return '';
 const date=new Date(n.expires*1000);
 return ' · '+ui31('到期 ','Expires ')+esc(date.toLocaleString(english31()?'en-US':'zh-CN',{dateStyle:'short',timeStyle:'short'}))
}
function layerCard93(d,wide=false){
 const t=ui31,l=d?.layers;
 if(!l||chat47.temp||d.paused){
  if(!wide)return '';
  return '<section class="card93"><b>'+t('分层记忆','Memory layers')+'</b><p>'+
   (d?.paused?t('当前对话已暂停记忆，请从对话记忆面板恢复。','Recall is paused. Resume it in the chat panel.'):
    t('打开一段已保存的普通对话，分别管理五层记忆。临时对话不参与。','Open a saved regular chat to manage its five memory layers. Temporary chats are excluded.'))+'</p></section>'
 }
 const rows=Object.entries(names93()).map(([key,[name,desc]],i)=>{
  const on=l.enabled[key];
  return '<li class="'+(on?'':'muted93')+'"><span class="num93">0'+(i+1)+'</span><div><b>'+name+'</b>'+
   (wide?'<p>'+desc+'</p>':'')+'</div><span class="count93">'+(on?l.counts[key]:t('关闭','Off'))+'</span></li>'
 }).join('');
 return '<section class="card93 '+(wide?'wide93':'')+'"><div class="heading93"><div><b>'+t('分层记忆','Memory layers')+
  '</b><p>'+esc(l.project||t('默认项目','Default project'))+'</p></div>'+
  '<button type="button" data-layer="setup">'+ic('layers93')+t('设置','Settings')+'</button></div>'+
  '<ol>'+rows+'</ol><div class="foot93"><p>'+t('可选记录数，实际引用取决于问题和上下文。','Candidate counts. Recall depends on your question and context.')+'</p>'+
  '<button type="button" data-layer="preview">'+ic('search')+t('预览引用','Preview recall')+'</button></div></section>'
}
function configure93(l,apply){
 const t=ui31;
 const rows=Object.entries(names93()).map(([k,[name,desc]])=>
  '<label><span><b>'+name+'</b><small>'+desc+'</small></span><input type="checkbox" name="'+k+'" '+(l.enabled[k]?'checked':'')+'></label>').join('');
 popup(t('分层记忆设置','Memory settings'),'<div class="settings93"><label>'+t('当前对话所属项目','Project for this chat')+
  '<input name="groupName" maxlength="40" autocomplete="off" value="'+esc(l.project)+'" '+(l.locked?'readonly':'')+
  ' placeholder="'+t('留空使用默认项目','Blank for default project')+'"></label><p>'+
  (l.locked?t('此对话存有项目或技能便签，无法直接迁移。请新建对话或先忘记相关便签。','This chat owns project or skill notes. Start a new chat or forget those notes before moving.'):
   t('同名项目共享项目和技能便签。请用文字、数字、空格、点、短横线或下划线。','Use the same name to share project and skill notes. Use letters, digits, spaces, dots, hyphens or underscores.'))+
  '</p><div class="switches93">'+rows+'</div><p>'+
  t('关闭一层会停用该层的调用和共享。依赖它的旧回答将不再自动回看。不会删除原对话。','Turning a layer off stops recall and sharing for that layer. Dependent answers drop out of automatic recall. Transcripts remain.')+'</p></div>',
  t('保存设置','Save settings'),values=>apply('layers93',{project:values.groupName,revision:l.revision,
   enabled:Object.fromEntries(Object.keys(names93()).map(k=>[k,values[k]==='on']))}))
}
function preview93(l,apply){
 const t=ui31;
 popup(t('预览引用','Preview recall'),'<div class="settings93"><label>'+t('输入示例问题','Try a question')+
  '<textarea name="question" rows="3" required maxlength="600" placeholder="'+t('这个项目以前约定的交付格式是什么？','Which format did we agree on?')+'"></textarea></label><p>'+
  t('按 4,096 上下文估算自动引用，不含单次引用。不发送给模型，不保存示例问题。','Estimates automatic recall at 4,096 context, excluding one-time quotes. No model call. The question is not saved.')+'</p></div>',
  t('查看引用','Show references'),v=>{chat47.preview93=apply('preview93',{question:v.question,revision:l.revision})})
}
function showPreview93(m){
 const t=ui31;
 if(m.serial!==chat47.preview93||!Array.isArray(m.refs)||$('#popup').open||!['chat','memory'].includes(page))return;
 chat47.preview93=null;
 popup(t('可能引用的记忆','Potential references')+' · '+m.refs.length,'<div class="memory48 preview93">'+
  hint47(t('按 4,096 上下文估算。实际回答的引用请查看消息下方的「查看上下文」。','Estimated at 4,096 context. Use View context under an answer to see its actual references.'))+
  (refs48(m.refs)||hint47(t('没有匹配的记忆。','No matching memory.')))+'</div>')
}
document.addEventListener('click',e=>{
 const b=e.target.closest('.card93 [data-layer]');
 if(!b||!b.isConnected||!e.isTrusted||!canChange47())return;
 const h=chat47,d=h.data?.memory48,l=d?.layers,id=h.id,epoch=h.epoch;
 if(!id||!l||d.paused||h.temp)return;
 const apply=(cmd,values)=>{
  if(h.id===id&&epoch===h.epoch&&!h.temp&&canChange47())return hist47(cmd,values)
 };
 if(b.dataset.layer==='setup')configure93(l,apply);
 else if(b.dataset.layer==='preview')preview93(l,apply)
});
