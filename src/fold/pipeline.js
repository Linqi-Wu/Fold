let pipeData={state:'idle',recipes:[]},pipeError='',pipeDraft={};
const pipeDefaults=()=>({source:'',link:'',title:'',dest:'',goal:ui31('按区域汇总件数','Sum units by region'),skill:0,adaptHeaders:false,recipe:0,channel:'chrome',delivery:'pack'});
pipeDraft=pipeDefaults();
function pipeReceive(d){
 if(d.automatic&&d.ticket!==pipeData.ticket)resetCompose(d);
 if(d.sample&&d.sample!==pipeData.sample)pipeDraft={...pipeDefaults(),source:d.sample,link:ui31('到货明细','Arrivals'),dest:ui31('到货汇总-','Arrivals summary-')+d.sample.slice(3,11)};
 pipeData=d;
 if(page==='pipe'||page==='rescue')draw(true);
}
function pipeSend(cmd,args={}){
 if(!busy&&ready()){pipeError='';post('pipeline',{cmd,...args})}
}
function pipeSteps(p){
 const seq=[p.engine||(p.channel==='msedge'?'Edge':'Chrome')];
 if(p.skill||p.title)seq.push(ui31('窗口技能','Window skill'));
 seq.push('Excel');
 if(p.delivery?p.delivery!=='sheet':p.files?.length>1)seq.push('Word');
 if(p.delivery?p.delivery==='pack':p.files?.length>2)seq.push('ZIP');
 return '<div class="pSteps">'+seq.map((v,i)=>'<span><small>0'+(i+1)+'</small>'+esc(v)+'</span>').join(ic('arrow'))+'</div>'
}
const pipeRoutes=()=> (store.routes||[]).filter(v=>v.mode==='read'&&v.active);
function pipeForm(){
 const r=pipeDraft,recipe=pipeData.recipes.find(s=>s.id===r.recipe),routes=pipeRoutes(),skill=routes.find(s=>s.id===r.skill);
 const field=(k,name,ph,max=180)=>'<label>'+name+'<input data-p="'+k+'" placeholder="'+esc(ph)+'" autocomplete="off" maxlength="'+max+'" value="'+esc(r[k])+'"></label>';
 const select=(k,name,items)=>'<label>'+name+'<select data-p="'+k+'">'+items.map(([v,t])=>'<option value="'+esc(v)+'" '+(v===r[k]?'selected':'')+'>'+esc(t)+'</option>').join('')+'</select></label>';
 const line=(x,y)=>'<div class="pPair">'+x+y+'</div>';
 const blocked=!!((r.recipe&&!recipe?.active)||(r.skill&&!skill));
 return pipeSteps(r)+'<div class="pGrid"><div class="note pPanel"><div class="row spread"><h3>'+esc(recipe?.name||ui31('新建组合','New sequence'))+'</h3>'+
 (r.recipe?btn('pipeNew',ui31('退出复用','Exit reuse')):btn('pipeSample',ui31('新建练习网页','Create sample page'),'','plus'))+'</div><div class="pForm">'+
 (recipe?ui31('<div class="small">按','<div class="small">Group by')+esc(r.group)+ui31('汇总','Summary')+esc(r.measure)+ui31(' · 重新指定来源和目标</div>',' · Choose new sources and target</div>')+
 select('adaptHeaders',ui31('本次表头匹配','Header matching'),[[false,ui31('严格匹配原文','Exact match')],[true,ui31('允许中文间空格和圆括号排版变化','Allow Chinese spacing and parentheses variations')]]):
 line(select('channel',ui31('浏览器','Browser'),[['chrome','Google Chrome'],['msedge','Microsoft Edge']]),select('delivery',ui31('交付内容','Output'),[['pack','Excel + Word + ZIP'],['word','Excel + Word'],['sheet',ui31('仅 Excel','Excel only')]])))+
 line(field('source',ui31('工作区网页','Workspace page'),ui31('例如　仓储/入口.html','Example warehouse/index.html')),!recipe||r.linked?field('link',ui31('点击链接','Follow link')+(recipe?'':ui31(' · 选填',' · Optional')),recipe?ui31('链接原文','Link text'):ui31('直接读表请留空','Leave blank for direct table access'),80):ui31('<small>直接读取表格</small>','<small>Read table directly</small>'))+
 (!recipe?line(field('goal',ui31('计算要求','Calculation'),ui31('按区域汇总件数','Sum units by region'),110),select('skill',ui31('追加窗口读数','Include window reading'),[[0,ui31('不使用窗口技能','No window skill')],...routes.map(t=>[t.id,t.name])])):'')+
 (r.skill?(skill?'<div class="pInfo">'+esc(skill.app+'  ·  '+[...skill.path,skill.fields.join('、')].join(' → '))+'</div>':'')+field('title',ui31('授权窗口的完整标题','Full approved window title'),ui31('仅连接该窗口，执行上方路径并核验读数','Connect only to this window, follow the route and verify the reading'),200):'')+
 field('dest',ui31('新建目录','New folder'),ui31('例如　今日到货','Example Arrivals today'),48)+'</div>'+
 (blocked?ui31('<p>组合或依赖的窗口技能已停用</p>','<p>Sequence or required window skill disabled</p>'):'')+
 '<div class="actionline">'+btn('pipeRead',ui31('授权读取并预览','Allow read and preview'),'primary','arrow',blocked?'data-fixed="1"':'')+ui31('<small>确认后才会交付文件</small></div></div>','<small>Delivery requires confirmation</small></div></div>')+
 ui31('<div class="pCol"><div class="note"><h3>已保存的组合</h3>','<div class="pCol"><div class="note"><h3>Saved sequences</h3>')+
 (pipeData.recipes.length?pipeData.recipes.map(t=>'<div class="pRecipe"><b>'+esc(t.name)+ui31('</b><small>按','</b><small>Group by')+esc(t.group)+ui31('汇总','Summary')+esc(t.measure)+ui31(' · 已复用 ',' · Reused ')+t.uses+ui31(' 次</small>',' calls</small>')+pipeSteps(t)+'<div class="row">'+
 (t.active?btn('pipeUse',ui31('复用','Reuse'),'primary','','data-id="'+t.id+'"'):'')+btn('pipeToggle',t.active?ui31('停用','Disable'):ui31('启用','Enable'),'','','data-id="'+t.id+'"')+'</div></div>').join(''):ui31('<p class="small">完成一次交付后，可以把步骤保存为组合。复用时重新读取数据。</p>','<p class="small">Save steps as a sequence after delivery. Reuse reads fresh data.</p>'))+
 ui31('</div><div class="note"><h3>准备材料</h3><p class="small">工作区内的 UTF-8 网页应只有一张明细表。第一行为列名，最多 200 行数据。需要跳转时，请填写链接原文。</p><p class="small">在「桌面操作」中学会并保存读取技能后，可以把窗口读数附在报告里。读数单独列出。</p></div></div></div>','</div><div class="note"><h3>Prepare files</h3><p class="small">Use a UTF-8 workspace page containing a single table, headers first and up to 200 data rows. Provide exact link text for navigation.</p><p class="small">Learn and save a read skill in Desktop to add a separate reading to the report.</p></div></div></div>')
}
function pipeView(){
 const d=pipeData,t=d.table,done=d.state==='done',pending=d.state==='preview',running=['reading','writing'].includes(d.state);
 if(d.state==='rename17')return renameView(d);
 const head=title(ui31('跨应用组合','App sequences'),ui31('用网页明细生成汇总，可追加已学会的窗口读数。','Summarize web tables and optionally add a learned window reading.'),'<div class="row">'+(d.state==='idle'?btn('pipeDescribe',ui31('用一句话编排','Describe a workflow'),'primary','skill'):'')+btn('folder',ui31('工作区','Workspace'),'','folder')+'</div>')+
 recoveryStrip(d)+(pipeError?'<div class="note pError">'+esc(pipeError)+'</div>':'');
 if(d.automatic&&['planning16','plan16','columns16','answer16','failed'].includes(d.state))return composeView(d)+recoveryStrip(d);
 if(d.state==='idle')return head+pipeForm();
 const events=(d.events||[]).map((s,i)=>'<li>'+serviceText(s)+'</li>').join('');
 const actions=running?btn('interruptPilot',ui31('停止后续步骤','Stop remaining steps'),'','pause'):pending?
 btn('pipeWrite',ui31('确认新建 ','Confirm creation ')+d.files.length+ui31(' 个文件',' files'),'primary','plus')+btn('pipeClear',ui31('取消','Cancel')):
 (done&&!d.workbook&&!d.origin&&!d.saved?btn('pipeSave',ui31('保存组合','Save sequence'),'primary','skill'):'')+btn(done?'pipeNew':'pipeClear',done?ui31('下一次组合','Next sequence'):ui31('返回修改','Back to edit'));
 const rows=items=>items.map(([k,v])=>'<div class="pLine"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>').join('');
 return head+(d.automatic?composeTrail(d):d.files?pipeSteps(d):'')+'<div class="pGrid"><div class="note pPanel"><div class="row spread"><h2>'+
 (running?ui31('<i class="spin"></i> 处理中','<i class="spin"></i> Processing'):done?ui31('交付完成','Delivered'):pending?ui31('核对本次结果','Review results'):ui31('流程已停止','Sequence stopped'))+'</h2>'+
 (d.saved?badge(ui31('组合已保存','Sequence saved')):d.origin?badge(ui31('复用组合','Reuse sequence')):badge(ui31('新组合','New sequence')))+'</div>'+
 (t?'<div class="pSum"><div><small>'+esc(t.measure)+ui31('合计</small><strong>','Sum</small><strong>')+esc(t.total)+'</strong></div><span>'+t.count+ui31(' 条明细　/　',' rows /　')+t.rows.length+ui31(' 组</span></div>',' groups</span></div>'):'')+
 (d.mapping?.length?ui31('<div class="pInfo">仅本次适配 · 当前表头 → 原组合<br>','<div class="pInfo">Current mapping · New headers → Original sequence<br>')+d.mapping.map(x=>esc(x.source)+' → '+esc(x.saved)).join('<br>')+'</div>':'')+
 (d.metrics?.length?ui31('<div class="pInfo">附加读数 · ','<div class="pInfo">Extra reading · ')+esc(d.metrics.map(v=>v.name+' '+v.value).join('　'))+'</div>':'')+
 (d.dest?'<div class="pDest"><b>Workspace / '+esc(d.dest)+'</b><div>'+esc(d.files.join('　 · 　'))+'</div></div>':'')+
 (pending?ui31('<small>使用本次读取的快照，5 分钟内有效。Office 忙时自动改用本地文档库。</small>','<small>Use this snapshot within five minutes. Local libraries take over when Office is busy.</small>'):'')+
 '<div class="actionline">'+actions+'</div>'+
 (t?'<div class="pTable"><div class="pLine"><small>'+esc(t.group)+'</small><small>'+esc(t.measure)+'</small></div>'+rows(t.rows)+'</div>':'')+'</div>'+
 ui31('<div class="pCol"><div class="note"><h3>数据来源</h3><p>','<div class="pCol"><div class="note"><h3>Data source</h3><p>')+esc(d.source)+(d.link?' → '+esc(d.link):'')+'</p>'+(d.title?'<p>'+esc(d.title)+'</p>':'')+
 (d.body&&d.files.length>1?ui31('<details><summary>报告正文</summary><div class="pInfo pre">','<details><summary>Report text</summary><div class="pInfo pre">')+esc(d.body)+'</div></details>':'')+'</div>'+
 ui31('<div class="note"><h3>执行记录</h3><ol class="pLog">','<div class="note"><h3>Run history</h3><ol class="pLog">')+events+'</ol>'+
 (d.routes||[]).filter(v=>v.reason).map(v=>'<p class="small">'+esc(v.reason+ui31('，已使用 ',', using ')+v.engine)+'</p>').join('')+
 (done?ui31('<details><summary>文件校验值 · SHA-256</summary>','<details><summary>File checksum · SHA-256</summary>')+Object.entries(d.checksums).map(([k,v])=>'<p>'+esc(k)+'</p><small>'+esc(v)+'</small>').join('')+'</details>':'')+'</div></div></div>'
}
document.addEventListener('input',e=>{
 const key=e.target.dataset.p;
 if(!key)return;
 pipeDraft[key]=key==='skill'?Number(e.target.value):key==='adaptHeaders'?e.target.value==='true':e.target.value;
 if(e.target.tagName==='SELECT')draw();
});
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-a^=pipe]');
 if(!b||b.disabled||busy)return;
 const r=pipeData.recipes.find(t=>t.id===Number(b.dataset.id));
 switch(b.dataset.a){
 case 'pipeRead':pipeSend('read',pipeDraft);pipeDraft.adaptHeaders=false;break;
 case 'pipeSample':pipeSend('sample');break;
 case 'pipeClear':pipeSend('clear');break;
 case 'pipeNew':pipeDraft=pipeDefaults();pipeSend('clear');break;
 case 'pipeWrite':pipeSend('write',{ticket:pipeData.ticket});break;
 case 'pipeSave':popup(ui31('保存组合','Save sequence'),ui31('<p class="small">保存应用、分组与合计列、步骤和技能引用。下次需重新授权。</p>','<p class="small">Save app, grouping and sum columns, steps and skill references. Reuse requires fresh permission.</p>')+field('name',ui31('组合名称','Sequence name'),ui31('例如　每日入库','Example Daily receipts'),24),ui31('保存组合','Save sequence'),v=>pipeSend('save',{name:v.name}));break;
 case 'pipeUse':pipeDraft={...pipeDefaults(),recipe:r.id,channel:r.channel,delivery:r.delivery,group:r.group,measure:r.measure,skill:r.skill,linked:r.linked};pipeError='';draw(true);break;
 case 'pipeToggle':pipeSend('toggle',{id:r.id,active:!r.active});break;
 }
});
