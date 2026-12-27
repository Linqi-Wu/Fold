'use strict';
let studioData={state:'idle',library:[]},studioError='',studioText='',studioTime=null;
let studioExample;bind31(()=>{studioExample=ui31('先读取“销售.xlsx”，按渠道合计金额，仅生成 Excel；再从“交接.docx”摘录要点；最后生成总览。','Read “Sales.xlsx”, sum amounts by channel and create Excel only. Extract key points from “Handoff.docx”, then create an overview.')});
let studioOutput;bind31(()=>{studioOutput={sheet:'Excel',word:ui31('Excel 和 Word','Excel and Word'),pack:ui31('Excel、Word 和 ZIP','Excel, Word and ZIP'),extract:ui31('原文摘录','Quotes')}});
const studioAction=(cmd,text,main=false,id=0)=>btn('flowAct',text,main?'primary':'','','data-op="'+cmd+'" data-id="'+id+'"');
function studioMatches(t){
 t=scheduleIntent(t,true)?.goal||t;
 return /^(?:请)?(?:帮我)?(?:新建|生成|设计|创建|使用|执行|运行|复用)?(?:一个)?工作流/.test(t)||
  (/[；;\n]|[，,。]\s*(?:再|然后|接着)/.test(t)&&/合计|汇总|归档|摘录|求和|组合|统计/.test(t)&&
   ((t.match(/\.(?:xlsx|html?|docx|pdf|md|txt)\b/gi)||[]).length>=2||/总览|综合概览/.test(t)||(/摘录|要点|摘要/.test(t)&&/按.+(?:统计|求和|合计|汇总)/.test(t))))
}
function studioSend(cmd,args={}){
 if(busy||!ready())return;
 studioError='';page='studio';nav();busy=true;phase=ui31('正在处理工作流','Processing workflow');draw();
 post('studio',{cmd,...args})
}
function studioStart(text){
 missionOpen=false;
 if(['review','resolve','preview'].includes(studioData.state)){page='studio';nav();draw();notify(ui31('请先完成或取消当前工作流','Finish or cancel the current workflow first'));return}
 const t=scheduleIntent(text,true);
 const goal=t?t.goal:text;
 studioTime=t?{when:t.when,clock:t.clock}:null;
 studioText=text;
 const saved=goal.match(/^(?:请)?(?:执行|运行|使用|复用)工作流\s*[“「"]([^”」"]+)[”」"][。]?$/);
 if(saved){
  const item=studioData.library.find(v=>v.active&&v.name===saved[1]);
  if(!item){page='studio';nav();studioError=ui31('没有同名的已启用工作流','No enabled workflow with that name');draw();return}
  if(t)return studioSchedule(item,studioTime);
  return studioSend('load',{id:item.id})
 }
 studioSend('generate',{goal})
}
function studioSchedule(r,when=null){
 page='studio';nav();draw();
 const t=when||(studioData.origin===r.id&&studioTime?studioTime:{when:'daily',clock:'17:00'});
 scheduleForm({name:r.name,mode:'flow',workflow:r.id,epoch:r.epoch,fingerprint:r.fingerprint,...t})
}
function studioDescribe(x){
 return [x.source||ui31('待选材料','Choose source'),x.link?ui31('点击「','Click “')+x.link+'」 → '+(x.follow||ui31('待选落地页','Choose landing page')):'',
   x.title?ui31('复用「','Reuse “')+x.title+'」':'',x.out==='extract'?ui31('最多三条原句','Up to three quotes'):ui31('按','Group by')+(x.group||ui31('待选列','Choose columns'))+ui31('合计','Sum')+(x.measure||ui31('待选列','Choose columns'))].filter(Boolean).join(' · ')
}
function studioScope(s){
 return [[ui31('工作流','Workflows'),s.title],...s.plan.items.map((x,i)=>[ui31('步骤 ','Steps ')+(i+1),studioDescribe(x)+' · '+(/\.html?$/i.test(x.source)?(x.channel==='chrome'?'Chrome':'Edge')+' · ':'')+studioOutput[x.out]]),
  [ui31('交付','Delivery'),ui31('工作流-日期-时间-计划编号 / 按步骤编号新建','Workflow-date-time-ID / Numbered by step')+(s.plan.summary?ui31('，附总览.txt',', with 总览.txt'):'')]]
}
function studioForm(){
 popup(ui31('用一句话描述工作流','Describe your workflow'),ui31('<label>任务要求<textarea name="goal" maxlength="900" required placeholder="','<label>Task requirements<textarea name="goal" maxlength="900" required placeholder="')+esc(studioExample)+'">'+esc(studioText)+'</textarea></label>'+
 ui31('<p class="small">可使用工作区内的 1 至 4 份材料。每份写一段，用分号隔开。需要复用时可指定「组合“名称”」。点击网页链接需要同时指定落地页。</p>','<p class="small">Use one to four workspace sources. Separate steps with a semicolon. Name a saved sequence to reuse it. Include the landing page for a link.</p>')+
 ui31('<button class="btn" type="button" data-a="flowAct" data-op="example">填入示例</button>','<button class="btn" type="button" data-a="flowAct" data-op="example">Insert example</button>'),ui31('生成草稿','Draft'),v=>studioStart(v.goal.trim()))
}
function studioFill(d){
 const text={source:ui31('工作区来源','Workspace source'),group:ui31('分组列','Group by'),measure:ui31('求和列','Column to sum'),follow:ui31('落地 HTML 页面','Landing HTML page')};
 const fields=d.missing.map(([i,k])=>{
  const x=d.plan.items[i],name=i+k,t=ui31('第 ','Round ')+(i+1)+ui31(' 步 · ',' steps · ')+text[k];
  if(['group','measure'].includes(k))return field(name,t,ui31('请填写表头原文','Enter exact header text'),32);
  const ok=x.out==='extract'?/\.(?:md|txt|docx|pdf)$/i:x.link||x.recipe?/\.html?$/i:/\.(?:html?|xlsx)$/i;
  return selectField(name,[['',ui31('请选择','Choose')],...d.choices.filter(v=>ok.test(v)).map(v=>[v,v])],t)
 }).join('');
 popup(ui31('补充缺失信息','Fill gaps'),fields,ui31('重新核对','Recheck'),values=>studioSend('resolve',{ticket:d.ticket,values}))
}
function studioView(){
 const d=studioData,st=d.state,a=studioAction,idle=['idle','failed'].includes(st),finished=st==='done';
 const shelf=ui31('<section class="qBlock"><div class="row spread"><h2>我的工作流</h2>','<section class="qBlock"><div class="row spread"><h2>My workflows</h2>')+badge(d.library.length+ui31(' 条',' entries'))+'</div>'+
  (d.library.map(r=>'<div class="qLine"><div><b>'+esc(r.name)+'</b>'+badge(r.active?ui31('可复用','Reusable'):ui31('已停用','Disabled'))+'<small>'+r.count+ui31(' 份来源 · ',' sources · ')+r.files+ui31(' 个文件 · 已复用 ',' files · Reused ')+r.uses+ui31(' 次</small></div><div class="qButtons">',' calls</small></div><div class="qButtons">')+
   (r.active?((idle||finished?a('load',ui31('载入','Load'),false,r.id)+a('rebind',ui31('换材料','Change files'),false,r.id):'')+a('time',ui31('设定时间','Schedule'),false,r.id)):'')+
   a('toggle',r.active?ui31('停用','Disable'):ui31('启用','Enable'),false,r.id)+'</div></div>').join('')||ui31('<p class="qEmpty">成功交付后可以保存工作流。这里只保存步骤和材料路径。</p>','<p class="qEmpty">Save the workflow after successful delivery. Only steps and file paths are stored.</p>'))+'</section>';
 const head=title(ui31('工作流','Workflows'),ui31('按来源规划步骤，核对结果后交付。','Plan by source and verify results before delivery.'),'<div class="row">'+btn('missionOpen',ui31('任务接管','Task handoff'),'','play')+(idle||finished?a('new',ui31('生成工作流','Create workflow'),true):badge(ui31('本机执行','Run locally')))+'</div>')+
   (studioError?'<div class="note pError">'+esc(studioError)+'</div>':'');
 if(idle)return head+ui31('<section class="sIntro"><small>从多份材料生成一套交付文件</small><p>','<section class="sIntro"><small>Combine multiple sources into one delivery</small><p>')+esc(studioExample)+'</p>'+
  ui31('<div class="row spread"><span>先核对来源，再预览结果，最后确认新建。</span>','<div class="row spread"><span>Review inputs, preview outputs and confirm creation.</span>')+a('sample',ui31('用示例起草','Use example'))+'</div></section>'+shelf;
 if(st==='planning')return head+'<div class="note"><span class="spin"></span> '+serviceText(d.message)+'</div>';
 if(!d.plan)return head;
 const flow=d.plan.items.map((x,i)=>{
   const r=d.rows?.[i],t=r?.table;
   const result=t?'<div class="sResult"><b>'+esc(t.measure)+ui31('合计　','Sum　')+esc(t.total)+'</b><span>'+t.count+ui31(' 条明细',' rows')+(r.visual?' · '+serviceText(r.visual):'')+'</span></div><div class="sValues">'+t.rows.map(([key,value])=>'<span>'+esc(key)+'　'+esc(value)+'</span>').join('')+'</div>':
     r?.quotes?'<div class="sQuotes">'+r.quotes.map(s=>'<div>'+esc(s)+'</div>').join('')+'</div>':'';
   return '<div class="sItem"><div class="sIndex">0'+(i+1)+'</div><div><b>'+esc(studioDescribe(x))+'</b><div class="sTools">'+d.steps[i].map(serviceText).join('　→　')+'</div>'+result+'</div></div>'
 }).join('');
 const label={resolve:ui31('请补充信息','More information needed'),review:ui31('核对读取范围','Review read access'),reading:ui31('正在读取','Reading'),preview:ui31('核对交付结果','Review delivery'),writing:ui31('正在生成','Generating'),done:ui31('已核验并交付','Verified and delivered')}[st];
 const actions={resolve:a('fill',ui31('补充信息','Add information'),true),review:a('preview',ui31('授权读取并预览','Allow read and preview'),true),preview:a('publish',ui31('确认新建 ','Confirm creation ')+d.files.length+ui31(' 个文件',' files'),true),
  done:(!d.origin?a('save',ui31('保存工作流','Save workflow'),true):a('time',ui31('设定时间','Schedule'),true,d.origin))}[st]||'';
 const tip={review:ui31('目前仅核对了材料名与组合清单。','Only names and sequences have been checked.'),preview:ui31('确认后一次性交付。任一来源变化将停止整批操作。','Confirm a single batch. Any change to an input stops the entire delivery.'),done:ui31('所有文件已经回读核对。保存和定时执行需单独确认。','All files were verified. Saving and scheduling require separate approval.'),resolve:ui31('信息不完整，尚未打开材料。','Missing details. Files remain unopened.')}[st]||d.message;
 return head+'<div class="sGoal">'+esc(d.goal)+(studioTime?'　·　'+esc(qTime(studioTime))+ui31('（待授权）','(awaiting permission)'):'')+'</div>'+
 '<div class="sGrid"><section class="qBlock"><div class="row spread"><h2>'+label+'</h2>'+badge(d.plan.items.length+ui31(' 份来源',' sources'))+'</div>'+flow+
 (d.plan.summary?'<div class="sFoot">'+ic('link')+ui31(' 合并各步结果，生成总览.txt</div>',' Combine results into 总览.txt</div>'):'')+'</section>'+
 '<aside class="qBlock"><h2>'+(finished?ui31('交付目录','Output folder'):ui31('预计交付','Expected outputs'))+'</h2><p class="sPath">'+esc(d.dest||ui31('待补充','Missing details'))+'</p>'+
 d.files.map(f=>'<div class="sFile">'+ic('file')+esc(f)+'</div>').join('')+'<p class="sTip">'+(busy?'<span class="spin"></span> ':'')+serviceText(tip)+'</p><div class="qButtons">'+actions+
 (busy?ui31('<button class="btn" data-a="stopFlow">停止</button>','<button class="btn" data-a="stopFlow">Stop</button>'):a('clear',finished?ui31('完成','Done'):ui31('取消','Cancel')))+'</div></aside></div>'+shelf
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a=flowAct],[data-a=stopFlow]');if(!b||b.disabled)return;
 if(b.dataset.a==='stopFlow')return post('pauseVision');
 const id=Number(b.dataset.id),cmd=b.dataset.op,d=studioData,r=d.library.find(z=>z.id===id);
 if(cmd==='new')return studioForm();
 if(cmd==='example'){$('#popup textarea').value=studioExample;return}
 if(cmd==='sample'){studioText=studioExample;return studioForm()}
 if(cmd==='fill')return studioFill(d);
 if(cmd==='time'&&r)return studioSchedule(r);
 if(cmd==='toggle'&&r)return popup(r.active?ui31('停用工作流','Disable workflow'):ui31('重新启用','Re-enable'),'<p>'+(r.active?ui31('这会终止关联日程，保留已生成的文件。','Related schedules will end. Existing output files remain.'):ui31('原来的日程不会自动恢复。','Previous schedules will stay disabled.'))+'</p>',ui31('确认','Confirm'),()=>studioSend('toggle',{id,active:!r.active}));
 if(cmd==='save')return popup(ui31('保存工作流','Save workflow'),field('name',ui31('名称','Name'),ui31('每日交接','Daily handoff'),24)+ui31('<p class="small">保存固定路径和步骤。下次载入仍需审批，可另外设定定时运行。</p>','<p class="small">Save fixed paths and steps. Reloading needs approval. Schedule separately.</p>'),ui31('保存','Save'),v=>studioSend('save',v));
 if(cmd==='load'||cmd==='rebind'){studioTime=null;return studioSend('load',{id,rebind:cmd==='rebind'})}
 if(cmd==='clear')studioTime=null;
 studioSend(cmd,{ticket:d.ticket})
});
