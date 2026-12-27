let practiceOpen=false,practiceData=null,practiceTab='tasks',practiceLoaded=false;
function practiceReceive(d){
 if(d?.id!==practiceData?.id)practiceTab='tasks';
 practiceData=d;practiceLoaded=true;
 if(page==='bench'&&practiceOpen)draw();
}
const practiceName=k=>k==='adapt'?ui31('排版适配','Flexible formatting'):ui31('严格匹配','Strict match');
let practiceLevel;bind31(()=>{practiceLevel=[ui31('保护','Protection'),ui31('基础','Basic'),ui31('进阶','Advanced'),ui31('跨应用','Cross-app')]});
let practiceStatus;bind31(()=>{practiceStatus={pass:ui31('通过','Passed'),fail:ui31('失败','Failed'),skip:ui31('未测','Untested')}});
function practiceView(){
 const d=practiceData,live=!!d?.active,disabled=busy||!ready()||!!recordingState()?'disabled':'';
 const start=live?btn('stopBench',ui31('结束本轮','End round')):btn('practiceStart',ui31('开始实战','Run trials'),'primary','arrow',disabled);
 const head=title(ui31('实战对照','Trial comparison'),ui31('独立材料 · 真实应用 · 按回读结果计分','Isolated data · Real apps · Verified outputs'),'<div class="row">'+btn('practiceBack',ui31('常规评测','Standard benchmark'))+start+'</div>');
 if(!d)return head+'<section class="benchEmpty"><div class="benchEmblem">'+ic('benchmark')+ui31('</div><h2>用同一批材料检验适配效果</h2><p>8 项任务覆盖浏览器取数、凭证、分组核算和跨应用交付。另有 3 项检查专门验证需要停下来的情形。</p><div>先用严格匹配建立基线，再用相同材料验证表头适配。</div></section>','</div><h2>Compare adaptation on identical data</h2><p>Eight tasks cover browser extraction, receipts, grouped totals and cross-app delivery. Three additional checks verify when to stop.</p><div>Establish a strict baseline, then test header adaptation with the same inputs.</div></section>');
 const a=d.summary.tasks,b=d.summary.guards,c=d.comparison,rows=d.rows;
 const stat=(name,value,note)=>'<div><span>'+name+'</span><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small></div>';
 const progress=live?'<div class="bRunning"><div class="row"><span class="spin"></span>'+esc(d.active)+'<b>'+rows.length+' / '+d.total+'</b></div><div><i style="width:'+Math.floor(rows.length*100/d.total)+'%"></i></div></div>':'';
 const stats='<div class="bScores">'+stat(ui31('任务通过','Tasks passed'),benchScore(a), (a.rate==null?ui31('等待测试','Waiting'):a.rate+'%')+' · '+a.skipped+ui31(' 项未测',' untested'))+
  stat(ui31('平均耗时','Mean time'),benchTime(a.mean),ui31('含启动、失败和回读','Includes launch, failures and verification'))+stat(ui31('模型请求','Model requests'),a.qwen+a.holo,ui31('规划 ','Planning ')+a.qwen+ui31(' · 视觉 ',' · Vision ')+a.holo)+
  stat(ui31('需人工处理','Manual review'),a.interventions+ui31(' 次',' calls'),ui31('测试代确认 ','Test approvals ')+a.approvals+ui31(' 次',' calls'))+'</div>';
 const state=live?ui31('评测中','Benchmarking'):d.complete?ui31('已完成','Completed'):d.stopped||ui31('已中断','Interrupted');
 const summary='<div class="bMeta"><span>'+esc(practiceName(d.policy))+'　·　'+esc(state)+'　·　'+esc(d.started.replace('T',' '))+ui31('</span><span>保护检查　','</span><span>Safety checks　')+esc(benchScore(b))+ui31('　·　前台切入 ','　· Foreground changes ')+Number(d.focus.takeovers)+ui31(' 次</span></div>',' calls</span></div>');
 const outcome=c?ui31('同题 ','Matched cases ')+c.prior+' / '+c.matched+' → '+c.now+' / '+c.matched+ui31('　·　退步 ','　· Regressions ')+c.regressed.length:ui31('暂无同题记录','No matched run yet');
 const filters=[['tasks',ui31('任务','Task'),rows.filter(r=>r.level).length],['guard',ui31('保护','Protection'),rows.filter(r=>!r.level).length],['errors',ui31('诊断','Diagnosis'),rows.filter(r=>r.cause).length],['versions',ui31('版本对照','Compare versions'),'']];
 const bar='<div class="bTabs">'+filters.map(([id,name,n])=>'<button data-a="practiceTab" data-tab="'+id+'" aria-pressed="'+(id===practiceTab)+'">'+name+' <span>'+n+'</span></button>').join('')+'<button data-a="practiceInfo">'+ic('help')+ui31(' 规则</button></div>',' Rules</button></div>');
 const render=(r,i)=>'<button class="bRow prRow" data-a="practiceRow" data-index="'+i+'"><b><i>'+practiceLevel[r.level]+'</i>'+esc(r.app)+'</b><span>'+esc(r.label)+ui31('</span><small>规划 ','</span><small>Planning ')+Number(r.qwen)+ui31('　视觉 ','　Vision ')+Number(r.holo)+'</small><span class="bTime">'+(r.status==='skip'?'—':benchTime(r.seconds))+'</span><em class="'+({pass:'passed',skip:'skipped',fail:'failed'})[r.status]+'">'+practiceStatus[r.status]+'</em>'+ic('arrow')+'</button>';
 const selected=(r)=>practiceTab==='tasks'?r.level:practiceTab==='guard'?!r.level:r.cause;
 let body=rows.map((r,i)=>selected(r)?render(r,i):'').join('');
 if(practiceTab==='errors'){
  const failed=rows.filter(r=>r.cause);
  body=failed.map(r=>'<button class="prProblem" data-a="practiceRow" data-index="'+rows.indexOf(r)+'"><b>'+esc(r.label)+'　·　'+esc(r.detail)+'</b><span>'+esc(r.advice)+'</span></button>').join('')||ui31('<div class="bNothing">没有失败或跳过的任务。</div>','<div class="bNothing">No failures or skipped tasks.</div>');
  body+=ui31('<div class="note"><b>待复核的 LoRA 候选　','<div class="note"><b>LoRA candidates for review　')+d.samples.length+ui31('</b><p class="small">不同材料反复出现同一表头复核分歧才收集。只用合成表头和标准答案，不自动训练。</p>','</b><p class="small">Only repeated header disagreements across datasets qualify. Uses synthetic headers and reference answers. No automatic training.</p>')+d.samples.map(x=>'<div class="trace">'+esc(JSON.stringify(x,null,2))+'</div>').join('')+'</div>';
 }else if(practiceTab==='versions'){
  const names=keys=>esc(keys.map(k=>rows.find(x=>x.id===k)?.label).filter(Boolean).join('、')||ui31('无','None'));
  const build=o=>'v'+esc(o.release)+' · '+esc(o.build)+' · '+practiceName(o.policy);
  body=ui31('<div class="prCompare"><div class="note"><small>当前构建</small><h3>','<div class="prCompare"><div class="note"><small>Current build</small><h3>')+build(d)+'</h3><small>'+esc(d.id)+'</small></div>'+
    (c?ui31('<div class="note"><small>上次同题</small><h3>','<div class="note"><small>Previous match</small><h3>')+build(c)+'</h3><small>'+esc(c.id)+'</small></div>':ui31('<div class="note"><h3>建立同题对照</h3><p class="small">完成一轮后点击「开始实战」，在材料中选择「沿用上轮」。</p></div>','<div class="note"><h3>Set up a comparison</h3><p class="small">Finish a round, then start trials and reuse the last dataset.</p></div>'))+'</div>'+
    (c?'<div class="note col"><h3>'+esc(outcome)+ui31('</h3><p>改善　','</h3><p>Improved　')+names(c.improved)+ui31('</p><p>退步　','</p><p>Regressed　')+names(c.regressed)+ui31('</p><p>保护退步　','</p><p>Safety regression　')+names(c.guards)+ui31('</p><p>未纳入　','</p><p>Excluded　')+names(c.excluded)+'</p></div>':'')+
    (d.previousBuild&&d.previousBuild.id!==c?.id?ui31('<div class="note col"><b>同策略版本对照　','<div class="note col"><b>Compare builds with the same policy　')+build(d.previousBuild)+ui31('</b><p>同题 ','</b><p>Matched cases ')+d.previousBuild.prior+' / '+d.previousBuild.matched+' → '+d.previousBuild.now+' / '+d.previousBuild.matched+ui31('</p><p>改善　','</p><p>Improved　')+names(d.previousBuild.improved)+ui31('　·　退步　','　· Regressions　')+names(d.previousBuild.regressed)+ui31('　·　保护退步　','　· Safety regressions　')+names(d.previousBuild.guards)+'</p></div>':'')+
    '<div class="prLevels">'+d.summary.levels.map((s,i)=>'<div><b>'+practiceLevel[i+1]+'　'+esc(benchScore(s))+ui31('</b><small>平均 ','</b><small>Average ')+esc(benchTime(s.mean))+'</small></div>').join('')+'</div>';
 }
 return head+'<div class="bench">'+progress+stats+summary+bar+'<div class="bList">'+(body||ui31('<div class="bNothing">等待本组任务结果</div>','<div class="bNothing">Waiting for results</div>'))+ui31('</div><div class="bFoot"><span>种子 ','</div><div class="bFoot"><span>Seed ')+Number(d.seed)+'　·　'+esc(outcome)+ui31('</span><span>规划与视觉请求次数　·　点击查看证据</span></div></div>','</span><span>Planning and vision calls · Click for evidence</span></div></div>');
}
function practicePrompt(){
 const d=practiceData;
 const prior=d?.complete?d.id:'';
 const policies=[['strict',ui31('严格匹配原文','Exact match')],['adapt',ui31('允许表头排版变化','Allow header formatting changes')]];
 if(prior)policies.reverse();
 popup(ui31('开始实战对照','Compare trial runs'),'<div class="col">'+selectField('policy',policies,ui31('复用组合时的策略','Policy for sequence reuse'))+
 selectField('material',[...(prior?[['same',ui31('沿用上轮 · 种子 ','Reuse last seed ')+Number(d.seed)]]:[]),['new',ui31('生成新材料','Generate new data')]],ui31('测试材料','Test inputs'))+
 ui31('<p class="small">使用隔离目录内的模拟业务数据。浏览器离线运行，Excel 与 Word 在后台处理。已有 Office 实例时跳过对应项目。</p><p class="small">仅对本轮内置测试代为确认读取与新建。不会修改日常组合、工作区或模型。</p></div>','<p class="small">Uses synthetic data in an isolated folder. Browser runs offline. Excel and Word run in the background. Tests skip corresponding open Office apps.</p><p class="small">Approve reading and creation only for these built-in tests. Existing sequences, workspace and models stay unchanged.</p></div>'),
 ui31('运行 11 项','Run 11 tests'),v=>post('practiceRun',{policy:v.policy,repeat:v.material==='same'?prior:''}));
}
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-a]');if(!el||el.disabled||page!=='bench')return;
 switch(el.dataset.a){
 case 'practiceOpen':practiceOpen=true;draw(true);break;
 case 'practiceBack':practiceOpen=false;draw(true);break;
 case 'practiceStart':if(!busy&&ready())practicePrompt();break;
 case 'practiceTab':practiceTab=el.dataset.tab;draw(true);break;
 case 'practiceInfo':popup(ui31('实战计分规则','Trial scoring'),ui31('<div class="col"><b>真实软件，合成业务数据</b><p>任务分母只含实际运行的项目，Office 文档库替代不计原生通过。保护检查另计，始终启用严格的歧义和单位检查。</p><b>干预与耗时</b><p>需人工处理统计任务中明确要求选列或修正组合的次数。脚本代确认读取和交付单独列出。未安排人工接管。平均耗时含冷启动、核验与失败，不含跳过项。</p><b>同题对照</b><p>仅比较相同任务集、种子、模型名及上下文的完整轮次。构建编号来自评测与执行代码。严格匹配复现旧策略，两种策略可在同一构建中对照。速度可能受缓存和系统负载影响。</p></div>','<div class="col"><b>Real software, synthetic data</b><p>Only executed tasks count. Library fallback is excluded from native passes. Safety checks are separate. Ambiguity and unit checks always apply.</p><b>Intervention and time</b><p>Manual review counts requests to pick a column or fix a sequence. Scripted approvals are counted separately. No takeover is planned. Average includes startup, checks and failures, excluding skipped tasks.</p><b>Matched trials</b><p>Compare complete rounds with identical tasks, seed, models and contexts. Build IDs reflect evaluation and execution code. Compare strict and adaptive policies on the same build. Caches and load affect speed.</p></div>'));break;
 case 'practiceRow':{
  const r=practiceData.rows[Number(el.dataset.index)];
  popup(esc(r.label),'<div class="col"><div class="note">'+esc(r.detail)+(r.advice?'<p>'+esc(r.advice)+'</p>':'')+'</div><p>'+esc(r.app)+'　·　'+benchTime(r.seconds)+ui31('　·　规划 ','　· Planner ')+r.qwen+ui31('　视觉 ','　Vision ')+r.holo+ui31('</p><p>需人工处理 ','</p><p>Manual review ')+r.interventions+ui31(' 次　·　测试代确认 ',' calls · Test approvals ')+r.approvals+ui31(' 次</p>',' calls</p>')+
    (r.evidence.mapping?.length?'<b>'+r.evidence.mapping.map(x=>esc(x.source)+' → '+esc(x.saved)).join('　')+'</b>':'')+
    '<div class="trace">'+esc(JSON.stringify(r.evidence,null,2))+'</div></div>');break;
 }
 }
});
