let arrow31;bind31(()=>{arrow31={'向下':ui31('向下','Down'),'向上':ui31('向上','Up'),'首页':ui31('首页','Home'),'末页':ui31('末页','End'),'下一页':ui31('下一页','Page down'),'上一页':ui31('上一页','Page up')}});
'use strict';
let actionHeading;bind31(()=>{actionHeading={act_pick:ui31('选择动作','Choose action'),act_review:ui31('等待确认','Awaiting confirmation'),act_done:ui31('已核验','Verified'),act_check:ui31('请核对画面','Review the image'),act_stop:ui31('已停止','Stopped')}});
function markPreview(p){
 const marks=p.points.map(([x,y],i)=>'<i class="aPoint" style="left:'+100*x/p.size[0]+'%;top:'+100*y/p.size[1]+'%"><strong>'+(i+1)+'</strong></i>').join('');
 return '<div class="aCanvas"><img src="'+esc(p.image)+ui31('" alt="两个本地模型核对的画布">','" alt="Canvas checked by both local models">')+marks+'</div>';
}
function engineView(d){
 const e=d.engine,s=d.state,w=d.windows.find(x=>x.role===e.role);
 const titlebar=title(ui31('通用操作','General actions'),ui31('限定在一个指定窗口，每次只执行一项。','Perform one action at a time in a selected window.'),btn('deskCancel',ui31('结束并清除','End and clear'),'','close'));
 const actionbar='<div class="row spread"><div class="row">'+tile('panel')+'<div><b>'+clip(w.title)+ui31('</b><small>窗口 ','</b><small>Window ')+w.role+'　·　'+esc(w.app)+'</small></div></div>'+badge(actionHeading[s],s==='act_done'?'ok':s==='act_stop'?'err':'pending',true)+'</div>';
 const visual=!!e.preview.image;
 const next=btn('deskNext',ui31('重新识别','Rescan'),'primary','refresh');
 let body='';
 if(s==='act_pick'){
  const list=e.options.map(c=>'<button class="btn" data-a="deskOption" data-key="'+esc(c.id)+'">'+esc(c.name)+ic('arrow')+'</button>').join('');
  body='<div class="actionline">'+(list?btn('deskAskAction',ui31('协助选择动作','Suggest an action'),'primary','cube'):'')+btn('deskNext',ui31('刷新','Refresh'),'','refresh')+'</div></section>'+
  ui31('<section class="note"><h3>可用动作　','<section class="note"><h3>Available actions　')+e.options.length+ui31('</h3><p class="small">直接选择不会立即执行。画布操作会先请求截图许可，其余操作使用 Windows 控件。</p><div class="aList">','</h3><p class="small">Choosing an action does not run it. Canvas actions require screenshot permission. Others use Windows controls.</p><div class="aList">')+
  (list||ui31('<p>未找到兼容的空框、复选框、列表、滑块或画布。请检查页面和控件类型。</p>','<p>No compatible empty box, checkbox, list, slider or canvas found. Check the page and control type.</p>'))+'</div>';
 }else{
  body='<div class="pilotGoal">'+esc(e.summary||ui31('本次动作未完成','Action incomplete'))+'</div>';
  if(visual)body+=ui31('<div class="small">两个模型已分别定位　·　','<div class="small">Both models located the target ·　')+(e.preview.points.length===1?ui31('① 单击位置','① Click point'):ui31('① 起点　② 终点','① Start ② End'))+'</div>'+markPreview(e.preview);
  if(e.after)body+=ui31('<p class="small">操作后</p><img class="aAfter" alt="操作后的画布" src="','<p class="small">After action</p><img class="aAfter" alt="Canvas after action" src="')+esc(e.after)+'">';
  if(s==='act_review'){
   body+='<div class="alert">'+(visual?ui31('请逐一核对标记，仅在可信的本地绘图区操作。','Check each marker. Only use a trusted local drawing area.'):ui31('请核对应用、目标和参数。','Review the app, target and parameters.'))+ui31('若可能触发提交、删除、付款或其他外部操作，请拒绝。本次预览五分钟内有效。</div><div class="actionline">','Decline if this could submit, delete, pay or trigger any external action. The preview expires in five minutes.</div><div class="actionline">')+btn('deskActRun',visual?ui31('已核对落点，执行一次','Points verified, run once'):ui31('确认执行一次','Run once'),'primary','check')+btn('deskCancel',ui31('拒绝','Decline'),'warn')+'</div>';
  }else{
   body+='<div class="'+(s==='act_done'?'result':'alert')+'">'+esc(e.result)+'</div><div class="actionline">'+
    (s==='act_check'?btn('deskGood',ui31('结果正确','Correct result'),'primary','check')+btn('deskBad',ui31('效果不符','Unexpected result'),'warn'):next)+'</div>';
  }
 }
 return titlebar+'<section class="note navigator">'+actionbar+(busy?ui31('<div class="small deskBusy"><span class="spin"></span>正在核对窗口或模型结果…</div>','<div class="small deskBusy"><span class="spin"></span>Checking window or model output…</div>'):'')+body+'</section>'+
 (deskError&&deskError!==e.result?'<section class="alert">'+esc(deskError)+'</section>':'')+
 '<div class="row small">'+ic('shield')+ui31('不使用系统剪贴板，不发送全局按键。只连接无敏感内容、无自动提交的本地窗口。</div>','No system clipboard or global keystrokes. Use local windows without sensitive content or automatic submission.</div>')
}
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-a^=desk]');if(!b||b.disabled||busy)return;
 const d=deskState,k=b.dataset.a,e=d.engine;
 if(k==='deskActions'){
  popup(ui31('通用操作','General actions'),selectField('role',d.windows.map(w=>[w.role,w.role+' · '+w.title]),ui31('选择一个窗口','Select window'))+
   ui31('<p>识别可切换的控件、空白文本框、列表、滑块及独立绘图区。</p><p class="small">只连接可信的本地软件。不要使用带有隐私信息或自动提交功能的页面。识别时不截图。</p>','<p>Detect switches, empty text fields, lists, sliders and drawing areas.</p><p class="small">Use trusted local software. Avoid private data and automatic submission. Detection takes no screenshots.</p>'),ui31('查看可用动作','View actions'),v=>deskSend('actOpen',v));
  return;
 }
 if(!e)return;
 const ticket=d.ticket;
 if(k==='deskAskAction')popup(ui31('选择下一步','Choose next step'),field('goal',ui31('请写出完整控件名','Enter the full control name'),ui31('例如　勾选显示网格','Example check Show grid'),160)+ui31('<p class="small">可以试试「在备注里输入“本期样本”」「将缩放比例调到 70%」。自绘画布请直接选择对应动作。</p>','<p class="small">Try entering a note or setting zoom to 70%. Choose canvas actions directly.</p>'),ui31('生成预览','Preview'),v=>deskSend('actPrepare',v));
 if(k==='deskNext')deskSend('actOpen',{role:e.role});
 if(k==='deskGood'||k==='deskBad')deskSend('actMark',{ok:k==='deskGood'});
 if(k==='deskActRun')deskSend('actRun',{ticket,pointsChecked:!!e.preview.image});
 if(k!=='deskOption')return;
 const option=e.options.find(x=>x.id===b.dataset.key);
 if(!option)return;
 const {id,kind}=option,visual=['drag','click'].includes(kind);
 const prepare=v=>deskSend('actPrepare',{id,visual,...v});
 let input='';
 if(kind==='type')input=field('arg',ui31('仅填写空框，最多 64 字','Empty fields only, up to 64 characters'),ui31('输入普通文字','Enter plain text'),64);
 if(kind==='slider')input=field('arg',ui31('滑块位置（0 至 100 的整数，单位 %）','Slider position (integer from 0 to 100%)'),'70',3);
 if(['key','scroll','wheel'].includes(kind))input=selectField('arg',(kind==='key'?['向下','向上','首页','末页','下一页','上一页']:['向下','向上']).map(x=>[x,arrow31[x]]),kind==='key'?ui31('列表导航按键','List navigation key'):ui31('方向','Direction'));
 if(visual)input=field('arg',kind==='drag'?ui31('起点名称','Start name'):ui31('目标名称','Target name'),ui31('例如　青松','Example Pine'),24)+(kind==='drag'?field('end',ui31('终点名称','End name'),ui31('例如　湖畔','Example Lake'),24):'')+
  ui31('<p class="alert">允许本机截取指定窗口客户区，并将画布区域交给两个本地模型定位。请避开含敏感数据或业务按钮的画面。核对标记后才能执行。</p>','<p class="alert">Allow a local capture of the selected window and send the canvas area to both local models. Avoid sensitive data and business controls. Check the markers before running.</p>');
 if(!input)prepare({});
 else popup(esc(option.name),input,visual?ui31('授权定位并预览','Allow and preview'):ui31('生成预览','Preview'),prepare);
});
