'use strict';
// The saved pair, not the unsaved inputs, is shown in the live resource panel.
let modelInfo={config:{version:1,planner:{mode:'builtin'},vision:{mode:'builtin'}},previous:null,presets:{}};
let modelRequest=0;
let roleNames;bind31(()=>{roleNames={planner:ui31('规划模型','Planner'),vision:ui31('视觉模型','Vision model')}});
let modeNames;bind31(()=>{modeNames={builtin:ui31('原有配置','Original settings'),gguf:ui31('本机 GGUF','Local GGUF'),api:ui31('本机 API','Local API')}});
const roleList=Object.keys(roleNames);
function modelPage(){
 if(modelInfo.firstUse||guide32.active)return welcome32();
 return title(ui31('模型与资源','Models & resources'),ui31('两个角色可以分别连接本机接口或加载本地文件。','Each role can use a local API or load a model file.'),'<div class="row actions30">'+btn('start32',ui31('入门指南','Get started'))+btn('download30',ui31('模型中心','Model hub'),'','cube')+btn('configureModels',ui31('配置模型','Configure'),'primary')+'</div>')+
  '<div id="modelNote" aria-live="polite"></div>'+entry90()+entry79()+'<div id="scan29"></div><div id="dataGrid">'+models()+'</div>'
}
// Explicit read-only discovery. The two links only navigate within Fold.
const names90=['ChatGPT','Codex','Cursor','Dot','Grok'];
let serial90=0,panel90=null;
function entry90(){
 return '<section class="entry90"><div class="grow"><b>'+ui31('本机智能体','Local agents')+
  '</b><p>'+ui31('只读检查本机安装信息，不启动应用。','Check installed clients without opening them.')+
  '</p></div>'+btn('agents90',ui31('发现智能体','Find agents'),'','scan')+'</section>'
}
function openAgents90(){
 const t=ui31;
 popup(t('本机智能体','Local agents'),
  '<section id="inventory90"><p class="note90">'+
  t('检测安装位置与接入方式，不会登录、授权或发送任务。','Checks installed clients and local preferences. No sign-in, grants or tasks.')+
  '</p><div class="row spread"><b role="status" aria-live="polite"></b><button class="btn" type="button">'+
  ic('refresh')+t('重新检测','Rescan')+'</button></div><ul></ul><p class="note90">'+
  t('共用桌面端只计一次。未发现的客户端可能安装在其他位置。','Shared apps count once. Custom installations may be missed.')+
  '</p><div class="row wrap">'+btn('page',t('智能体中心','Agent center'),'','','type="button" data-key="agents"')+
  btn('page',t('前往 Codex 协作台','Open Codex collaboration'),'primary','','type="button" data-key="collab"')+'</div></section>');
 const dialog=$('#popup'),box=$('#inventory90'),s=panel90={box,dialog,summary:box.querySelector('b'),list:box.querySelector('ul'),button:box.querySelector('button')};
 dialog.addEventListener('close',()=>{
  if(dialog.open&&$('#inventory90')===box)return;
  clearTimeout(s.timer);if(panel90===s)panel90=null
 },{once:true});
 s.button.onclick=()=>scan90(s);
 box.addEventListener('click',ev=>{if(active90(s)&&ev.target.closest('[data-a="page"]'))dialog.close()});
 scan90(s)
}
function active90(s){
 return s&&s===panel90&&s.dialog.open&&s.box===$('#inventory90')&&page==='models'
}
function scan90(s){
 if(!active90(s)||s.pending)return;
 serial90=serial90===2147483647?1:serial90+1;
 const serial=s.pending=serial90;
 s.list.replaceChildren();s.button.disabled=true;
 s.summary.textContent=ui31('正在检测…','Checking…');
 s.timer=setTimeout(()=>receiveAgents90({serial,status:'timeout'}),8000);
 try{post('agents90',{serial})}catch{receiveAgents90({serial,status:'unavailable'})}
}
function inventory90(items,cli){
 if(!Array.isArray(items)||items.length!==names90.length)return null;
 const t=ui31,hosts=new Set(),rows=[];
 const labels={
  found:t('发现客户端','Client found'),shared:t('共用桌面端','Shared desktop app'),
  cloud:t('云端服务，未检查账号','Cloud service, account unchecked'),
  missing:t('常用位置未发现','Not found in checked locations'),unknown:t('无法确认安装信息','Installation unconfirmed')
 };
 for(const [i,name] of names90.entries()){
  const r=items[i],states=i===3?['cloud']:i<2?['found','shared','unknown','missing']:['found','unknown','missing'];
  if(!r||r.id!==name.toLowerCase()||!states.includes(r.status)||r.connected!==false||
     !Array.isArray(r.permissions)||r.permissions.length||typeof r.version!=='string')return null;
  const linked=r.status==='shared',present=linked||r.status==='found';
  if(present?!/^[0-9]{1,5}(?:\.[0-9]{1,5}){1,3}$/.test(r.version):r.version!=='')return null;
  if(i===0&&linked&&(items[1]?.status!=='shared'||items[1].version!==r.version))return null;
  if(present)hosts.add(linked?'openai':r.id);
  let badge=present?t('已发现','Detected'):r.status==='cloud'?t('云端','Cloud'):r.status==='missing'?t('未发现','Not found'):t('未确认','Unverified');
  let note='';
  if(r.id==='codex'){
   const details={
    registered:t('命令行已登记，发送时核对登录。','CLI registered. Sign-in checked on send.'),
    found:t('已找到命令行。请到协作台点击「登记 Codex」。','CLI found. Select Register Codex in Collaboration.'),
    desktop:t('请在智能体中心将接入方式改为命令行。','Choose Command line in Agent center.'),
    missing:t('未找到兼容的命令行，暂时无法委派。','Compatible CLI not found. Delegation unavailable.')
   };
   note='<span>'+(Object.hasOwn(details,cli)?details[cli]:t('请在协作台核对命令行。','Check the CLI in Collaboration.'))+'</span>';
   if(cli==='registered')badge=t('已登记','Registered');
   if(cli==='found')badge=t('待登记','Not registered');
   if(cli==='desktop')badge=t('需切换','Switch method')
  }
  rows.push('<li><div><strong>'+name+'</strong><span>'+labels[r.status]+(present?' · '+esc(r.version):'')+
   '</span>'+note+'</div><small>'+badge+'</small></li>')
 }
 const n=hosts.size;
 return {html:rows.join(''),title:t('发现 '+n+' 个桌面端 · 未检查登录',n+(n===1?' desktop app':' desktop apps')+' · Sign-in unchecked')}
}
function receiveAgents90(m){
 const s=panel90;
 if(!active90(s)||!s.pending||m.serial!==s.pending)return;
 clearTimeout(s.timer);s.pending=0;s.button.disabled=false;
 const view=m.status==='ok'&&inventory90(m.items,m.codexCli);
 s.list.innerHTML=view?view.html:'';
 s.summary.textContent=view?view.title:m.status==='busy'?
  ui31('请等当前任务结束再检测。','Wait for the current task to finish.'):
  ui31('检测未完成，请重试。','Check incomplete. Try again.')
}
function modelSummary(q){
 const s=modelInfo.config[q?'planner':'vision'];
 return '<div class="source27"><span>'+modeNames[s.mode]+'</span><b class="clip" title="'+esc(s.id||ui31('本机默认','Local default'))+'">'+esc(s.id||ui31('本机默认','Local default'))+'</b></div>'
}
function modelNote(){
 refresh79();
 const box=$('#modelNote');
 if(!box)return;
 const txt=modelInfo.problem||(modelInfo.firstUse?'':stats.error||stats.warning)||modelInfo.message||'';
 box.textContent=status31(txt);box.hidden=!txt;
}
function modelReceive(m){
 if(m.type==='modelConfig'){
  const initial=!!modelInfo.firstUse;
  firstModel70=m.firstUse===true?m:null;
  modelInfo=m;
  if(!initial&&m.firstUse){page='models';nav();draw(true)}
  if(initial&&!m.firstUse&&page==='models'){guide32.active=true;guide32.step=3;draw(true)}
  if(m.switching){guide32.proof=null;stats.error='';stats.warning=''}
  if(m.switching){stats.status='starting';stats.visual=false;stats.startup='connecting';header();enable()}
  if(initial||m.firstUse){update32();enable()}
  if($('#dataGrid'))$('#dataGrid').innerHTML=models();
  modelNote();
  if(!m.switching&&m.message){
   if(!m.error&&$('#popup').open&&$('#model27'))$('#popup').close();
   if(!m.error)freshChat47(false,false);
   notify(m.message,m.error)
  }
 }
 if(m.type==='modelCheck'&&m.request!==modelRequest)return;
 const result=$('#modelResult');
 if(result){
  result.textContent=status31(m.message||m.problem||'');
  result.classList.toggle('problem',!!m.error);
  $('#model27 fieldset').disabled=!!m.switching
 }
}
function modelEditor(proposal=null){
 if(!modelInfo.presets.planner){notify(ui31('配置正在读取，请稍后再试。','Reading settings. Please try again shortly.'));return}
 modelRequest++;
 const body='<form id="model27" autocomplete="off"><fieldset><div class="roles27">'+roleList.map((r,i)=>
   '<section data-role="'+r+'"><div class="row">'+tile(i?'holo':'cube')+'<div><b>'+roleNames[r]+'</b><small>'+(i?ui31('根据画面定位控件','Locate controls in images'):ui31('理解任务并调用工具','Plan tasks and use tools'))+'</small></div></div>'+
   ui31('<label>连接方式<select name="mode">','<label>Connection<select name="mode">')+Object.keys(modeNames).filter(v=>v!=='builtin'||!modelInfo.standalone).map(v=>'<option value="'+v+'">'+modeNames[v]+'</option>').join('')+'</select></label><div class="params27"></div></section>').join('')+'</div>'+
   '<div class="bar27"><button type="button" class="btn" id="defaults27">'+(modelInfo.standalone?ui31('重置表单','Reset form'):ui31('恢复原有配置','Restore defaults'))+'</button>'+
   '<button type="button" class="btn" id="safe33">'+ui31('CPU 兼容参数','CPU preset')+'</button>'+
   (modelInfo.previous?ui31('<button type="button" class="btn" id="previous27">上一次配置</button>','<button type="button" class="btn" id="previous27">Previous settings</button>'):'')+
   ui31('<span class="grow"></span><button class="btn" type="button" id="check27">检查配置</button>','<span class="grow"></span><button class="btn" type="button" id="check27">Check settings</button>')+
   ui31('<button class="btn primary" type="submit">应用并保存</button></div></fieldset>','<button class="btn primary" type="submit">Apply and save</button></div></fieldset>')+
   ui31('<p class="small" id="modelResult" role="status"></p><p class="small">检查接口只发合成测试数据。应用时会重连两项服务并清空本轮文字对话，连接失败将恢复原配置。外部服务由你自行启动和关闭。</p></form>','<p class="small" id="modelResult" role="status"></p><p class="small">API checks send synthetic data. Applying reconnects both services and clears this chat. Fold restores the previous settings if the connection fails. You manage external services.</p></form>');
 popup(ui31('配置模型','Configure'),body);
 const form=$('#model27'),result=$('#modelResult');
 const pane=r=>form.querySelector('[data-role="'+r+'"]');
 const field=(n,label,v='',example='',kind='text',attrs='')=>'<label>'+label+'<input name="'+n+'" type="'+kind+'" value="'+esc(v)+'" placeholder="'+esc(example)+'" '+attrs+'></label>';
 const flag=(name,caption,active)=>'<label class="flag27"><input type="checkbox" name="'+name+'" '+(active?'checked':'')+'>'+caption+'</label>';
 const drafts={planner:{},vision:{}};
 function values(r){
  const el=pane(r),get=name=>el.querySelector('[name="'+name+'"]'),mode=el.dataset.mode;
  let spec={mode};
  if(mode==='builtin')return spec;
  spec.id=get('id').value.trim();spec.context=Number(get('context').value);
  if(mode==='api'){
   spec.url=get('url').value.trim();spec.auth=get('auth').checked;spec.images=r==='vision'||get('images').checked
  }else{
   spec.file=get('file').value.trim();spec.projector=get('projector').value.trim();spec.layers=Number(get('layers').value)
  }
  return spec
 }
 function show(r,s){
  const el=pane(r),d=modelInfo.presets[r],v=r==='vision',api=s.mode==='api';
  if(modelInfo.standalone&&s.mode==='builtin')s={mode:'gguf',id:'fold-'+r,context:v?8192:16384,layers:99,file:'',projector:''};
  el.dataset.mode=s.mode;el.querySelector('select').value=s.mode;
  let body='';
  if(s.mode==='builtin'){
   body=ui31('<div class="default27"><b>随折页自动准备</b><small>上下文 ','<div class="default27"><b>Starts with Fold</b><small>Context ')+ctx(d.context)+' · '+(v?ui31('本机视觉定位','Local visual grounding'):ui31('优先复用已有服务','Reuse a running service first'))+ui31('</small><button type="button" class="tiny">使用原有文件作为起点 ','</small><button type="button" class="tiny">Start from original files ')+ic('arrow')+'</button></div>'
  }else{
   if(api)body+=field('url',ui31('本机接口地址','Local API URL'),s.url,ui31('http://127.0.0.1:端口/v1','http://127.0.0.1:PORT/v1'),'text','required maxlength="100"');
   body+=field('id',api?ui31('模型 ID','Model ID'):ui31('模型别名','Model alias'),s.id,ui31('填写准确的模型名称','Exact model name'),'text','required maxlength="160"');
   if(!api)body+=field('file',ui31('模型文件','Model file'),s.file,'D:\\Models\\model.gguf','text','required maxlength="480"')+
    field('projector',v?ui31('视觉投影文件','Vision projector'):ui31('视觉投影文件（可选）','Vision projector (optional)'),s.projector,'D:\\Models\\mmproj.gguf','text',(v?'required ':'')+'maxlength="480"');
   body+='<div class="row">'+field('context',api?ui31('服务上下文（手动填写）','Server context length'):ui31('上下文','Context'),s.context,'','number','min="2048" max="262144" required')+
     (api?'':field('layers',ui31('GPU 层数','GPU layers'),s.layers,'','number','min="0" max="999" required'))+'</div>';
   if(api)body+=(v?'':flag('images',ui31('支持图片复核','Supports image review'),s.images))+flag('auth',ui31('读取专用环境变量中的密钥','Read key from the dedicated environment variable'),s.auth)+
     ui31('<small>仅限本机 · ','<small>Local only · ')+(v?'FOLD_VISION_API_KEY':'FOLD_PLANNER_API_KEY')+'</small>';
   else body+=ui31('<small>使用本机 llama.cpp。分片模型请选择第一片，GPU 层数填 0 可用 CPU。','<small>Uses local llama.cpp. Choose the first shard. Set GPU layers to 0 for CPU.')+(v?'':ui31('留空投影文件将停用规划模型的图片复核。','Leaving the projector empty disables planner image review.'))+'</small>'
  }
  el.querySelector('.params27').innerHTML=body;
  if(s.mode==='builtin')el.querySelector('button').onclick=()=>{show(r,d);result.textContent=ui31('已填入文件路径，请检查模型参数。','Paths filled in. Check model parameters.')}
 }
 const serial=document.createElement('label');
 serial.className='flag27';
 serial.innerHTML='<input type="checkbox"> '+ui31('轻量双模型轮换 · 仅限指定的 1.5B 和 2B 文件，CPU，2,048 上下文','Load one at a time · pinned 1.5B and 2B pair only, CPU, 2,048 context');
 const bar=form.querySelector('.bar27');
 bar.before(serial);
 function fill(pair){
  serial.firstChild.checked=!!pair.serial;
  serial.hidden=!(modelInfo.config.serial||modelInfo.previous?.serial||pair.serial);
  roleList.forEach(r=>show(r,pair[r]))
 }
 fill(proposal||modelInfo.config);
 $('#safe33').onclick=()=>{
  let changed=false;
  for(const r of roleList){
   const el=pane(r);
   if(el.dataset.mode!=='gguf')continue;
   el.querySelector('[name=layers]').value='0';
   const context=el.querySelector('[name=context]');
   context.value=String(Math.max(2048,Math.min(4096,Number(context.value)||4096)));
   changed=true
  }
  result.classList.remove('problem');
  result.textContent=changed?ui31('仅修改表单中的本机文件参数。GPU 层数为 0，上下文最多 4,096。请检查配置再应用。','Local files only. GPU layers set to 0 and context capped at 4,096. Check before applying.'):ui31('请先为至少一个角色选择本机文件。接口参数保留不变。','Choose a local file for at least one role. API settings stay unchanged.')
 };
 roleList.forEach(r=>{
  pane(r).querySelector('select').onchange=e=>{
   const old=values(r),mode=e.target.value;drafts[r][old.mode]=old;
   show(r,drafts[r][mode]||{mode,context:modelInfo.presets[r].context,layers:99,images:r==='vision'});
   result.textContent=''
  }
 });
 $('#defaults27').onclick=()=>{fill({planner:{mode:'builtin'},vision:{mode:'builtin'}});result.textContent=modelInfo.standalone?ui31('已重置表单，当前设置保持不变。','Form reset. Active settings are unchanged.'):ui31('已选择原有双模型，应用后生效。','Original model pair selected. Apply to switch.')};
 if($('#previous27'))$('#previous27').onclick=()=>{fill(modelInfo.previous);result.textContent=ui31('已填入上一次配置，应用后生效。','Previous settings filled in. Apply to switch.')};
 function request(cmd){
  if(!form.reportValidity())return;
  const config={version:1,planner:values('planner'),vision:values('vision')};
  if(serial.firstChild.checked)config.serial=true;
  result.textContent=cmd==='apply'?ui31('正在准备切换…','Preparing to switch…'):ui31('正在核对文件或测试本机接口…','Checking files or local API…');
  form.querySelector('fieldset').disabled=true;
  post('models27',{cmd,config,request:++modelRequest})
 }
 $('#check27').onclick=()=>request('check');
 form.onsubmit=e=>{e.preventDefault();request('apply')};
 form.querySelector('fieldset').disabled=!!modelInfo.switching;
 result.textContent=proposal?ui31('已填入建议值。请核对路径和参数，检查通过后再应用。','Suggested settings filled in. Check the paths and parameters before applying.'):modelInfo.problem||modelInfo.message||''
}

// Detection never changes a live service. Only the existing editor can apply a draft.
const scanState={request:0,busy:false,folder:'',url:'',data:null,error:'',selection:null,choosing:false,profile:'auto'};
function detect29(){
 const s=scanState;
 if(s.busy)return;
 s.busy=true;s.choosing=false;s.error='';s.data=null;s.selection=null;s.profile='auto';
 post('discover29',{request:++s.request,folder:s.folder,url:s.url});
 discoverPanel()
}
function discoveryReceive(m){
 const s=scanState;
 if(m.request!==s.request)return;
 s.error=m.error||'';
 if(m.type==='discovered29'){
  s.busy=false;s.data=m.error?null:m;
  if(m.suggestion)s.selection=[m.suggestion.planner,m.suggestion.vision]
 }else if(s.data){
  if(m.suggestion&&s.selection?.join()!=[m.suggestion.planner,m.suggestion.vision].join())return;
  s.choosing=false;s.data.suggestion=m.suggestion||null
 }
 discoverPanel()
}
function engine33(h){
 const t=ui31;
 return ({cpu:t('CPU 兼容','CPU mode'),cuda:h.gpu?.unified?t('CUDA · 统一内存','CUDA · Unified memory'):t('CUDA · 独立显存','CUDA · Dedicated GPU'),
   unmetered:t('显存读数不可用 · CPU 模式','VRAM unavailable · CPU mode'),missing:t('引擎不完整','Missing engine files'),error:t('引擎自检失败','Engine check failed')})[h.backend]||t('按设备估算','Hardware estimate')
}
function options33(s,d){
 const t=ui31,p=d.suggestion,h=d.hardware;
 const toggles=[['auto',t('自动','Auto')],['eco',t('节省内存','Low memory')],['cpu',t('CPU 兼容','CPU only')]];
 const hint=({auto:t('优先保留上下文，资源不足时缩短。','Shortens contexts when memory is tight.'),
   eco:t('规划最多 8,192，视觉最多 4,096。','Up to 8,192 tokens for planning and 4,096 for vision.'),
   cpu:t('关闭 GPU 卸载，两端最多 4,096，速度可能较慢。','No GPU offload. Up to 4,096 tokens per role. May be slower.')})[s.profile];
 const budget=d.checks32?.budget;
 return '<div class="plan33"><div><b>'+engine33(h)+'</b>'+
   (budget==null?'':'<span>'+t('内存预算 ','RAM budget ')+budget+' GiB</span>')+
   (p?.vramBudget?'<span>'+t('预计显存 / 预算 ','VRAM estimate / budget ')+p.vram+' / '+p.vramBudget+' GiB</span>':'')+
   '</div><div role="group" aria-label="'+t('硬件方案','Hardware profile')+'">'+toggles.map(([key,label])=>'<button class="btn" data-profile33="'+key+'" aria-pressed="'+(s.profile===key)+'" '+(s.choosing?'disabled':'')+'>'+label+'</button>').join('')+'</div>'+
   '<small>'+hint+t(' 仅调整 GGUF 建议值，不改接口和已保存设置。',' GGUF suggestions only. API and saved settings stay unchanged.')+'</small></div>'
}
function discoverPanel(){
 const node=$('#scan29'),s=scanState,d=s.data;
 if(!node)return;
 if(!s.request&&window.chrome?.webview){detect29();return}
 const count=d?.items?.length||0;
 const button=(id,text,primary=false,disabled=false)=>'<button id="'+id+'" type="button" class="btn '+(primary?'primary':'')+'" '+(disabled?'disabled':'')+'>'+text+'</button>';
 const summary=ui31('<div class="top29"><b>本机检测</b><span class="grow">','<div class="top29"><b>Local detection</b><span class="grow">')+(d?ui31('找到 ','Found ')+count+ui31(' 个候选模型',' candidates'):'')+'</span>'+
   button('more29',ui31('指定目录或接口','Add folder or API'),false,s.busy)+button('refresh29',ic('refresh')+ui31(' 重新检测',' Rescan'),false,s.busy)+'</div>';
 let html=summary;
 if(s.busy)html+=ui31('<div class="wait29"><span class="spin"></span> 正在核对本机资源、模型文件和服务列表…</div>','<div class="wait29"><span class="spin"></span> Checking resources, model files and service lists…</div>');
 if(d){
  const hw=d.hardware,g=hw.gpu;
  html+='<div class="hardware29"><span><strong>'+hw.cores+ui31(' 核</strong> CPU</span><span><strong>',' cores</strong> CPU</span><span><strong>')+hw.free+' / '+hw.total+ui31(' GiB</strong> 可用内存 / 总内存</span>',' GiB</strong> Free / total memory</span>')+
    '<span title="'+esc(g?.name||'')+'"><strong>'+esc(g?g.name.split(' (')[0]:ui31('CPU 模式','CPU only'))+'</strong> '+(g?(g.unified?ui31('统一内存','Unified memory'):g.free+ui31(' GiB 显存可用',' GiB VRAM free')):ui31('未读取到独立显存','No dedicated VRAM reading'))+'</span></div>';
  if(!s.selection)s.selection=[-1,-1];
  const plan=d.suggestion;
  const roleCard=(r,i)=>{
   const selected=s.selection[i],it=d.items[selected],spec=plan?.config[r],api=spec?.mode==='api';
   const opts=d.items.map((x,n)=>{
    if(i===1&&x.spec.mode==='gguf'&&!x.spec.projector)return '';
    const text=x.label+' · '+(x.spec.mode==='api'?x.spec.url.split(':').pop().split('/')[0]+' API':(x.bytes/1073741824).toFixed(2)+' GiB');
    return '<option value="'+n+'" '+(selected===n?'selected':'')+'>'+esc(text)+'</option>'
   }).join('');
   const src=it?.spec;
   const hint=spec?(api?ui31('本机 API · 上下文 ','Local API · Context ')+ctx(spec.context):ui31('上下文 ','Context ')+ctx(spec.context)+' · GPU '+spec.layers+ui31(' 层',' layers')+(it.shards>1?' · '+it.shards+ui31(' 个分片',' shards'):'')+(spec.projector?ui31(' · 已配投影',' · Projector matched'):'')):(i?ui31('需要图片定位能力','Needs visual grounding'):ui31('需要支持工具调用','Needs tool calling'));
   return '<section><div class="row">'+tile(i?'holo':'cube')+'<b>'+roleNames[r]+'</b>'+(it?.occupied?ui31('<small>已在运行</small>','<small>Already running</small>'):'')+'</div>'+
     '<select aria-label="'+roleNames[r]+ui31('候选" id="candidate29',' candidate" id="candidate29')+i+ui31('"><option value="-1">选择','"><option value="-1">Choose ')+roleNames[r]+'</option>'+opts+'</select>'+
     '<div class="hint29">'+hint+'</div>'+(src?'<div class="path29" title="'+esc(src.file||src.url)+'">'+esc(src.file||src.url)+'</div>':'')+'</section>'
  };
  html+=options33(s,d)+'<div class="choices29">'+roleList.map(roleCard).join('')+'</div>';
  if(plan){
   const status={engine:ui31('请改用本机接口或重新安装','Use local APIs or reinstall'),occupied:ui31('检测到已加载的权重','Weights already loaded'),low:ui31('当前可用内存不足','Low available memory'),oversize:ui31('超出整机内存预算','Exceeds system memory'),ok:ui31('建议配置','Suggested settings')}[plan.status];
   html+='<div class="summary29"><div><b>'+status+'</b>'+(plan.required?ui31('　新增加载约 ','　Additional memory needed ')+plan.required+' GiB':ui31('　使用现有服务','　Use existing service'))+'</div>'+
     button('fill29',ui31('填入建议','Use suggestion'),true,s.choosing||plan.status!=='ok')+'</div>'+
     '<div class="hint29">'+esc(plan.notes.slice(0,3).map(status31).join(' '))+'</div>';
  }else if(!s.error){
   html+='<p class="hint29">'+(count?ui31('请为两个角色各选择一个不同的候选，也可以手动配置。','Select a different model for each role or configure them manually.'):ui31('常用目录中未找到可用模型。请指定模型所在目录或本机 API。','No usable models found. Specify a model folder or a local API.'))+'</p>'
  }
  html+=ui31('<details class="details29"><summary>检测明细 · ','<details class="details29"><summary>Scan details · ')+d.roots.length+ui31(' 个目录 · ',' folders · ')+d.services.length+ui31(' 个服务',' services')+(d.warnings.length?' · '+d.warnings.length+ui31(' 条提示',' notes'):'')+'</summary>'+
   d.services.map(x=>'<div>'+esc(x.url)+'　'+esc(status31(x.status))+'</div>').join('')+
   d.warnings.map(x=>'<div>'+esc(status31(x))+'</div>').join('')+
   d.roots.map(x=>'<div>'+esc(x)+'</div>').join('')+
   (plan?ui31('<div>扣除预留内存后，当前本地加载预算约 ','<div>Local loading budget after reserves ')+plan.budget+ui31(' GiB。估算不含外部服务。</div>',' GiB. Excludes external services.</div>'):'')+
   ui31('<div>仅检查模型文件与本机接口的模型列表。不加载权重，不发送对话或密钥。</div></details>','<div>Checks only model files and local API listings. No weights are loaded and no messages or keys are sent.</div></details>')
 }
 if(s.error)html+='<p class="hint29" role="alert">'+esc(status31(s.error))+'</p>';
 node.innerHTML=html;
 paint32();
 $('#refresh29').onclick=detect29;
 $('#more29').onclick=()=>{
  const row=(n,t,v,p)=>'<label>'+t+'<input name="'+n+'" value="'+esc(v)+'" placeholder="'+esc(p)+'" maxlength="360" autocomplete="off"></label>';
  popup(ui31('指定本机来源','Add local source'),row('folder',ui31('模型目录（可选）','Model folder (optional)'),s.folder,'D:\\Models\\Local')+row('url',ui31('本机 API（可选）','Local API (optional)'),s.url,'http://127.0.0.1:1234/v1')+
    ui31('<p class="small">本次检测会额外查找该目录及三层子目录，或读取该接口的模型列表。留空恢复常用目录。此处不填写密钥。</p>','<p class="small">Search this folder up to three levels deep or list models from this API. Leave blank to restore defaults. Do not enter a key here.</p>'),
    ui31('开始检测','Scan'),v=>{s.folder=v.folder.trim();s.url=v.url.trim();detect29()})
 };
 if(!d)return;
 function recalculate(){
  s.error='';d.suggestion=null;s.choosing=false;
  const [planner,vision]=s.selection;
  if(planner>=0&&vision>=0){
   if(planner===vision)s.error=ui31('请选择两个不同的模型。','Choose two different models.');
   else{s.choosing=true;post('estimate29',{request:s.request,planner,vision,profile:s.profile})}
  }
  discoverPanel()
 }
 for(let i=0;i<2;i++)$('#candidate29'+i).onchange=e=>{s.selection[i]=Number(e.target.value);recalculate()};
 for(const choice of node.querySelectorAll('[data-profile33]'))choice.onclick=()=>{
  if(s.choosing||s.profile===choice.dataset.profile33)return;
  s.profile=choice.dataset.profile33;recalculate()
 };
 if($('#fill29'))$('#fill29').onclick=()=>{if(d.suggestion?.status==='ok')modelEditor(d.suggestion.config)}
}

// Remote metadata is displayed as text. Only the backend can issue a download ticket.
const hub30={tab:'find',query:'',jobs:[],results:null,detail:null,quote:null,pending:'',progress:null,message:'',retry:''};
function bytes30(n){
 const i=Math.min(4,Math.floor(Math.log(Math.max(1,n))/Math.log(1024)));
 return (n/1024**i).toFixed(i>1?2:0)+' '+['B','KiB','MiB','GiB','TiB'][i]
}
function action30(cmd,text,key='',dark=false){
 return '<button type="button" data-hub="'+cmd+'" data-key="'+esc(key)+'" class="btn'+(dark?' primary':'')+'">'+esc(text)+'</button>'
}
function openHub30(preset=null){
 const h=hub30;
 if(h.progress)h.tab='local';
 popup(ui31('模型中心','Model hub'),'<section id="downloads30"><div class="tabs30"></div><div id="note30" role="status"></div><div id="pane30"></div></section>');
 $('#downloads30').onclick=e=>{
  const b=e.target.closest('button[data-hub]');
  if(b&&!b.disabled)command30(b.dataset.hub,b.dataset.key)
 };
 draw30();
 if(!h.pending&&preset){
  h.tab='find';h.detail=h.quote=null;h.preset=preset;h.query=preset.repo;
  ask30('repo',{repo:preset.repo})
 }else if(!h.pending)ask30('list')
}
function ask30(cmd,data={}){
 const h=hub30;
 if(h.pending)return;
 h.pending=cmd;h.message='';h.retry='';
 post('modelHub30',{cmd,...data});draw30()
}
function command30(cmd,key){
 const h=hub30;
 if(cmd==='tab'){h.tab=key;h.retry='';draw30();return}
 if(cmd==='pause'){post('modelHub30',{cmd});h.message=ui31('正在暂停，请等待当前读取结束…','Pausing after the current read…');note30();return}
 if(h.pending)return;
 if(cmd==='back'){if(h.quote)h.quote=null;else h.detail=null;h.message='';draw30();return}
 if(cmd==='pick'){h.query=key;cmd='search'}
 if(cmd==='search'){
  h.query=h.query.trim();
  if(!h.query)return;
  h.quote=h.detail=h.results=null;
  if(h.query.includes('/'))ask30('repo',{repo:h.query});else ask30('search',{query:h.query})
 }else if(cmd==='repo')ask30(cmd,{repo:key});
 else if(cmd==='quote'){
  const d=h.detail;
  d.index=+$('#weights30').value;d.projection=+$('#proj30').value;
  ask30(cmd,{index:d.index,projection:d.projection,rev:d.rev,repo:d.repo})
 }
 else if(cmd==='start'){h.tab='local';ask30(cmd,{token:h.quote.token});h.quote=null}
 else if(cmd==='planner'||cmd==='vision')ask30('configure',{role:cmd,id:key});
 else if(cmd==='again'||cmd==='cancel'){h.retry=cmd==='again'?key:'';draw30()}
 else if(cmd==='pair'){$('#popup').close();detect29()}
 else ask30(cmd,{id:key})
}
function receiveHub30(m){
 const h=hub30,open=$('#popup').open&&$('#downloads30');
 if(m.jobs)Object.assign(h,{jobs:m.jobs,folder:m.folder,free:m.free,invalid:m.invalid});
 if(m.event==='progress'||m.event==='busy'){
  h.progress=m.event==='progress'?m:m.progress;
  if(open&&h.tab==='local'&&h.progress)progress30();
  return
 }
 if(m.event==='result'){
  h.pending='';h.progress=null;h.message=m.error||m.message||'';
  if(m.results)h.results=m.results;
  if(m.detail){
   h.detail=m.detail;
   if(h.preset&&m.detail.repo===h.preset.repo){
    const i=m.detail.files.findIndex(f=>f.path===h.preset.file);
    const p=h.preset.projector?m.detail.projections.findIndex(f=>f.path===h.preset.projector):-1;
    if(i<0||(h.preset.projector&&p<0))h.message=ui31('推荐文件有变化，请核对当前版本与投影。','The suggested files changed. Review the version and projector.');
    else{h.detail.index=i;h.detail.projection=p}
   }
  }
  if(m.cmd==='repo')h.preset=null;
  if(!m.error&&['start','resume','retry'].includes(m.cmd))detect29();
  if(m.quote)h.quote=m.quote;
  if(m.config&&open){modelEditor(m.config);return}
  if(!open&&h.message)notify(h.message)
 }
 if(open)draw30()
}
function note30(){
 const h=hub30,node=$('#note30');
 if(!node)return;
 node.textContent=status31(h.message)||({search:ui31('正在搜索公开模型…','Searching public models…'),repo:ui31('正在读取可下载版本…','Checking available versions…'),quote:ui31('正在检查磁盘空间…','Checking disk space…'),configure:ui31('正在重新校验文件，完成后将打开配置表单…','Verifying files before opening settings…')}[h.pending]||'');
 node.hidden=!node.textContent
}
function fit30(item){
 return {fit:ui31('当前内存可容纳','Fits available RAM'),low:ui31('当前可用内存偏少','Low free RAM'),large:ui31('预计超出整机内存','May exceed system RAM')}[item.status]
}
function browse30(){
 const h=hub30,d=h.detail,q=h.quote;
 if(q)return '<div class="spread row">'+action30('back',ui31('返回版本','Back to versions'))+ui31('<small>版本 ','<small>Revision ')+esc(q.rev.slice(0,12))+'</small></div>'+
  '<h3>'+esc(q.repo)+'</h3><p>'+q.files.length+ui31(' 个文件，共 ',' files · ')+bytes30(q.size)+' · '+fit30(q)+ui31(' · 磁盘可用 ',' · Free disk ')+bytes30(h.free)+'</p>'+
  '<div class="files30">'+q.files.map(f=>'<div><b>'+esc(f.path)+'</b>　'+bytes30(f.size)+'<small>SHA-256　'+esc(f.sha)+'</small></div>').join('')+'</div>'+
  ui31('<p class="small">校验通过后保存至 ','<p class="small">Verified files will be saved to ')+esc(h.folder)+ui31('。请确认发布者可信并核对模型许可。下载不会切换当前模型。</p>','. Check the publisher and license. Downloading leaves active models unchanged.</p>')+action30('start',ui31('确认下载 ','Download ')+bytes30(q.size),'',true);
 if(d){
  const hw=d.hardware;
  return '<div class="row spread">'+action30('back',ui31('返回搜索','Back to search'))+ui31('<small>版本 ','<small>Revision ')+esc(d.rev.slice(0,12))+'</small></div><h3>'+esc(d.repo)+'</h3>'+
   ui31('<p class="small">可用内存 ','<p class="small">Free RAM ')+hw.free+' / '+hw.total+' GiB · '+(hw.gpu?esc(hw.gpu.name):'CPU')+ui31(' · 磁盘可用 ',' · Free disk ')+bytes30(h.free)+'</p>'+
   (d.files.length?ui31('<label>模型文件<select id="weights30">','<label>Model file<select id="weights30">')+d.files.map((f,i)=>'<option value="'+i+'">'+esc(f.path)+'　'+bytes30(f.size)+(f.count>1?' · '+f.count+ui31(' 片',' shards'):'')+' · '+fit30(f)+'</option>').join('')+'</select></label>'+
   ui31('<label>视觉投影文件<select id="proj30"><option value="-1">不附带投影文件</option>','<label>Vision projector<select id="proj30"><option value="-1">No projector</option>')+d.projections.map((p,i)=>'<option value="'+i+'">'+esc(p.path)+'　'+bytes30(p.size)+'</option>').join('')+'</select></label>'+
   ui31('<p class="small">优先列出内存可容纳的 Q4_K_M 和 Q5_K_M 版本。仅粗估单个模型，双模型和上下文请在下载后重新检测。视觉角色需选择匹配的投影文件。</p>','<p class="small">Q4_K_M and Q5_K_M versions that fit are listed first. Estimates cover one model. Rescan after download for paired memory and context estimates. Choose a matching projector for vision.</p>')+
   action30('quote',ui31('查看下载清单','Review download'),'',true):ui31('<p>未找到分片齐全且带有 SHA-256 的 GGUF 权重。</p>','<p>No complete GGUF weights with SHA-256 found.</p>'))+
   (d.skipped?ui31('<p class="small">已略过 ','<p class="small">Skipped ')+d.skipped+ui31(' 个不完整、不支持或超过显示上限的条目。</p>',' incomplete, unsupported or excess entries.</p>'):'')
 }
 return ui31('<form id="search30" class="row"><input aria-label="模型关键词或仓库" maxlength="162" placeholder="输入关键词或发布者/仓库名" value="','<form id="search30" class="row"><input aria-label="Model keyword or repository" maxlength="162" placeholder="Keyword or owner/repository" value="')+esc(h.query)+ui31('"><button type="submit" class="btn primary">搜索</button></form>','"><button type="submit" class="btn primary">Search</button></form>')+
  ui31('<p class="small">Hugging Face 公开 GGUF 仓库 · 仅在主动查询或下载时联网</p>','<p class="small">Public GGUF on Hugging Face · Online only when searching or downloading</p>')+
  (h.results===null?'<div class="row">'+['Qwen','Holo3.1','Gemma','Llama'].map(v=>action30('pick',v,v)).join('')+'</div>':
  h.results.length?'<div class="files30">'+h.results.map(r=>'<div class="row spread"><div><b>'+esc(r.repo)+'</b><small>'+r.downloads.toLocaleString()+ui31(' 次下载</small></div>',' downloads</small></div>')+action30('repo',ui31('查看版本','View versions'),r.repo)+'</div>').join('')+'</div>':ui31('<p>没有找到公开版本，请尝试其他关键词或完整仓库名。</p>','<p>No public versions found. Try a keyword or full repository name.</p>'))
}

function local30(){
 const h=hub30;
 return ui31('<div class="row spread"><small>磁盘可用 ','<div class="row spread"><small>Free disk ')+bytes30(h.free||0)+ui31(' · 校验完成后可填入配置</small>',' · Configure after verification</small>')+action30('pair',ui31('重新检测双模型','Rescan model pair'))+'</div>'+
  (h.jobs.length?'<div class="files30">'+h.jobs.map(j=>{
   const ready=j.status==='ready',retry=h.retry===j.id;
   const state={ready:ui31('已安装','Installed'),paused:ui31('未完成','Incomplete'),damaged:ui31('临时文件损坏','Damaged temporary files'),invalid:ui31('请检查本机文件','Check local files')}[j.status];
   return '<div class="job30" data-job="'+j.id+'"><b>'+esc(j.name)+'</b><small>'+esc(j.repo)+' · '+esc(j.rev.slice(0,10))+' · '+j.count+ui31(' 个文件</small>',' files</small>')+
    '<div class="stats30"><progress max="'+j.size+'" value="'+j.done+'"></progress><small>'+state+'　'+bytes30(j.done)+' / '+bytes30(j.size)+'</small></div>'+
    '<div class="ops30">'+(ready?action30('planner',ui31('填入规划模型','Use for planning'),j.id)+(j.projection?action30('vision',ui31('填入视觉模型','Use for vision'),j.id):'')+action30('verify',ui31('重新校验','Verify again'),j.id):
     j.status==='invalid'?action30('verify',ui31('重新校验','Verify again'),j.id):
     j.status==='damaged'?(retry?ui31('保留损坏的临时文件，重新下载 ','Keep damaged files and download again ')+bytes30(j.size)+'。'+action30('retry',ui31('确认重下','Confirm download'),j.id,true)+action30('cancel',ui31('取消','Cancel')):action30('again',ui31('重新下载','Download again'),j.id)):action30('resume',ui31('继续下载','Resume download'),j.id,true))+'</div></div>'
  }).join('')+'</div>':ui31('<p>还没有下载记录。可在「发现模型」中搜索公开仓库。</p>','<p>No downloads yet. Search public repositories in Discover.</p>'))+
  (h.invalid?ui31('<p>已跳过 ','<p>Skipped ')+h.invalid+ui31(' 份无法读取的下载记录。</p>',' unreadable download records.</p>'):'')+
  ui31('<p class="small">模型目录　','<p class="small">Model folder　')+esc(h.folder||'')+ui31('</p><p class="small">关闭窗口后下载会继续。退出折页会保留进度，下次可在这里继续。</p>','</p><p class="small">Downloads continue when you close this panel. Quitting Fold saves progress for manual resume.</p>')
}
function progress30(){
 const p=hub30.progress,box=$('[data-job="'+p.id+'"]');
 if(!box)return;
 const downloading=p.phase==='download';
 box.querySelector('progress').value=p.done;
 box.querySelector('.stats30 small').textContent=(downloading?ui31('下载中','Downloading'):ui31('校验 SHA-256','Verifying SHA-256'))+'　'+(100*p.done/p.size).toFixed(1)+'%　'+bytes30(p.done)+' / '+bytes30(p.size)+'　'+bytes30(p.speed)+'/s';
 const ops=box.querySelector('.ops30');
 if(!ops.querySelector('[data-hub="pause"]'))ops.innerHTML=action30('pause',downloading?ui31('暂停下载','Pause download'):ui31('停止校验','Stop verification'));
 ops.querySelector('button').textContent=downloading?ui31('暂停下载','Pause download'):ui31('停止校验','Stop verification')
}
function draw30(){
 const h=hub30;
 $('.tabs30').innerHTML=action30('tab',ui31('发现模型','Discover'),'find',h.tab==='find')+action30('tab',ui31('本机管理 · ','Local · ')+h.jobs.length,'local',h.tab==='local');
 note30();
 const pane=$('#pane30');
 pane.innerHTML=h.tab==='find'?browse30():local30();
 if($('#weights30')&&h.detail.index!==undefined){
  $('#weights30').value=h.detail.index;$('#proj30').value=h.detail.projection
 }
 const form=$('#search30');
 if(form){
  form.querySelector('input').oninput=e=>h.query=e.target.value;
  form.onsubmit=e=>{e.preventDefault();command30('search')}
 }
 if(h.pending)pane.querySelectorAll('button,select').forEach(b=>b.disabled=true);
 if(h.progress&&h.tab==='local')progress30()
}

// First run: readiness, role setup and a file task that works before inference.
const guide32={active:false,step:1,preview:null,result:null,proof:null,pending:'',notice:'',signature:''};
const say32=ui31;
function button32(key,title,primary=false,disabled=false){
 return '<button type="button" class="btn'+(primary?' primary':'')+'" data-first="'+key+'" '+(disabled?'disabled':'')+'>'+esc(title)+'</button>'
}
function show32(step){
 guide32.active=step>0;guide32.step=step||1;guide32.notice='';
 page='models';nav();draw(true)
}
function entry70(){
 if(!first70()||modelInfo.local70!==true)return '';
 return button32('write70',ui31('用自己的原文新建文件','Create a file from your text'),false,!available70())
}
function welcome32(){
 const t=say32,s=guide32.step,visible=n=>s===n?'':' hidden';
 const labels=[t('检查环境','Check system'),t('连接模型','Connect models'),t('示例任务','Try a task')];
 const heads=[t('欢迎使用折页','Welcome to Fold'),t('连接你的两个模型','Connect your two models'),t('免模型试用','Try without models')];
 const intro=[t('无需下载模型就能核对原文，或用示例练习 Excel 汇总。连接双模型后，可在对话中规划和执行任务。',
  'Compare texts or practice Excel summaries without downloading models. Connect both models to plan and run tasks in chat.'),
 t('规划模型选择工具，视觉模型定位控件。两端可以分别使用本地文件或本机接口。','The planner selects tools. The vision model locates controls. Use local files or loopback APIs for either role.'),
 t('直接核对两段原文，或用内置的 6 条模拟入库记录练习汇总。','Compare two texts or practice summarizing six sample receipts.')];
 return '<div id="first32"><div class="intro32">'+logo+'<span>FOLD　/　WINDOWS</span><span class="grow"></span>'+
  (!modelInfo.firstUse?button32('exit',t('返回模型与资源','Back to models')):'')+'</div><h1>'+heads[s-1]+'</h1><p>'+intro[s-1]+'</p>'+
  '<nav aria-label="'+t('入门步骤','Setup steps')+'">'+labels.map((l,i)=>'<button data-first="step'+(i+1)+'" '+(s===i+1?'aria-current="step"':'')+'><span>0'+(i+1)+'</span>'+l+'</button>').join('')+'</nav>'+
  (s===1?entry90():'')+(s===1&&modelInfo.firstUse?entry79():'')+
  '<div id="modelNote" aria-live="polite"></div><div role="status" id="notice32"></div>'+
  '<div id="pair35" aria-live="polite"></div>'+
  '<div'+visible(1)+'><div id="checks32"></div><div class="actions32">'+button32('step2',t('选择双模型','Choose models'))+button32('step3',t('免模型试用','Try without models'))+'<span id="entry70">'+entry70()+'</span></div></div>'+
  '<div'+visible(2)+'><div id="tips32"></div><div id="scan29"></div><div class="actions32">'+
  btn('configureModels',t('手动配置','Manual setup'),'','cube')+btn('download30',t('模型中心','Model hub'))+
  button32('step3',t('先试示例任务','Try the sample'))+'</div></div>'+
  '<div id="sample32"'+visible(3)+'></div></div>'
}
function checks32(d){
 const t=say32,b=button32;
 if(scanState.busy||!d?.checks32){
  const waiting=scanState.busy;
  return '<div class="box32">'+(waiting?'<span class="spin"></span> '+t('正在检查设备、工作区和模型…','Checking hardware, workspace and models…'):
   esc(status31(scanState.error)||t('尚未取得检查结果。','No scan results yet.'))+' '+b('rescan',t('重试','Retry')))+'</div>'
 }
 const c=d.checks32,h=d.hardware,plan=d.suggestion,serial=d.auto35?.profile==='serial';
 const line=(ok,label,hint,value)=>'<div class="line32"><span class="mark32">'+(ok?'✓':'!')+'</span><div><b>'+esc(label)+'</b><small>'+esc(hint)+'</small></div><strong>'+esc(value)+'</strong></div>';
 const disk=c.disk>=1;
 return '<div class="box32">'+
  line(true,t('运行环境','Runtime'),'Python '+c.python+' · WebView2 · Windows',t('已启动','Running'))+
  line(c.workspace&&disk,t('工作区','Workspace'),!c.workspace?t('请检查目录权限或选择普通本地目录。','Check folder access and use a regular local directory.'):!disk?t('可用空间偏少，请先清理磁盘。','Free disk space before downloading.'):t('临时读写测试已通过，未读取个人文档。','Temporary read/write check passed. No personal documents read.'),c.disk+' GiB '+t('可用','free'))+
  line(c.engine,t('本机推理引擎','Inference engine'),c.engine?engine33(h)+t(' · 实际能力需加载验证。',' · Verify capabilities on load.'):t('可改用本机 API，或在新目录安装 CPU 轻量版。','Use a local API or install the CPU edition in a new folder.'),c.engine?t('文件齐全','Files found'):engine33(h))+
  line(serial||c.budget>=4,t('内存与设备','Memory and device'),serial?t('支持按需轮换 · 可用 / 总量','On-demand loading supported · Free / total'):t('预留系统空间后可用于双模型约 ','After system reserves, both models can use about ')+c.budget+' GiB · '+t('可用 / 总量','Free / total'),h.free+' / '+h.total+' GiB')+
  line(serial||!!plan&&plan.status==='ok',t('本机模型','Local models'),serial?t('只在请求期间加载一个模型。','Loads one model per request.'):t('找到 ','Found ')+d.items.length+t(' 个候选。连接前需确认配置。',' candidates. Confirm settings before connecting.'),serial?(d.auto35.remaining?t('待下载','Download needed'):t('待校验','Verify files')):plan?({engine:t('检查引擎','Check engine'),ok:t('可配置','Available'),low:t('可用内存偏少','Low RAM'),oversize:t('超过预算','Over budget'),occupied:t('已在运行','In use')})[plan.status]:t('待配置','Setup needed'))+
  '</div><div class="actions32 minor32">'+b('rescan',t('重新检测','Rescan'))+b('feedback',t('预览诊断摘要','Preview diagnostics'),false,!!guide32.pending)+'</div>'
}
function tips32(d){
 if(!d?.checks32||scanState.busy)return '';
 if(modelInfo.firstUse&&d.auto35)return '<p class="hint32">'+ui31('也可在下面选择自己的模型，或连接已授权的本机接口。','You can also select your own files or connect authorized local APIs below.')+'</p>';
 const t=say32,b=button32,c=d.checks32,p=d.suggestion;
 let help=p?.status==='ok'?t('已有可用组合。先填入建议并检查，确认后再应用。','A local pair is available. Review the suggestion and check settings before applying.'):
 p?.status==='engine'?t('引擎自检未通过。可以连接本机接口，或先免模型试用。','The engine check failed. Use local APIs or try the offline sample.'):
 p?.status==='occupied'?t('已有服务占用权重。可在手动配置里连接已授权的本机 API，或退出占用程序后重新检测。','Weights are in use. Connect an authorized local API in Manual setup or close the other app and rescan.'):
 p?t('这组模型需要更多内存。可选择更小的量化版本或连接运行中的服务。','This pair needs more RAM. Try smaller weights or a running API.'):
 t('已有模型？添加模型目录或接口。新用户可查看下面的下载建议。','Already have models? Add their folder or API. Otherwise review a suggested pair below.');
 const index=c.options.findIndex(o=>o.status==='ok'),o=c.options[index];
 const recommended=!!o&&c.engine&&c.workspace;
 return '<p class="hint32">'+help+'</p><details class="pair32" '+(!p?'open':'')+'><summary>'+t('没有模型？查看适配建议','Need models? See recommendations')+'</summary>'+
 (recommended?'<b>'+esc(o.planner.split('/')[1].replace('-GGUF',''))+' + Holo 3.1 4B</b><p>'+t('预计下载 ','Estimated download ')+o.download+' GiB · '+t('双模型内存初估 ','Estimated paired RAM ')+o.estimate+' GiB</p><small>'+
 t('规划端选 Q4_K_M，视觉端选社区 Q5_K_M 和 F16 投影。分两次查看清单并确认下载，完成后重新检测。实际能力仍需验证。','Review both downloads separately. Use Q4_K_M for planning and community Q5_K_M with F16 projector for vision. Rescan afterwards and verify capabilities.')+
 '</small><div class="actions32">'+b('planRepo',t('查看规划模型','Review planner'))+b('eyeRepo',t('查看视觉模型','Review vision model'))+'</div>':
 '<p>'+(!c.workspace?t('请先修复工作区权限。','Check workspace access first.'):!c.engine?t('推荐先连接已运行的本机接口。','Connect an existing local API first.'):c.options[1].status==='disk'?t('磁盘不足。请腾出空间或使用本机接口。','Free disk space or use a local API.'):t('当前内存不足以推荐下载双模型。可连接已有接口，或先做示例任务。','Not enough free RAM to suggest a download. Connect existing APIs or try the sample first.'))+'</p>')+
 '<small>'+t('只有点击查看才会查询 Hugging Face，不会自动下载或切换模型。','Only a review click contacts Hugging Face. No automatic downloads or model changes.')+'</small></details>'
}

function table32(rows,summary){
 return '<table class="table32"><tbody>'+rows.map((row,i)=>'<tr'+(summary&&(i===0||i===rows.length-1)?' class="strong32"':'')+'>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function sample32(){
 const t=say32,b=button32,g=guide32,p=g.preview,r=g.result;
 const pending=!!g.pending;
 let html='';
 if(p?.kind==='demo'){
  html='<div class="box32"><div class="tables32"><div><b>'+t('模拟入库记录','Sample receipts')+'</b>'+table32(p.source,false)+'</div><div><b>'+t('汇总预览','Summary preview')+'</b>'+table32(p.rows,true)+'</div></div>'+
   '<p>'+t('仅在工作区新建 ','Create only in Workspace · ')+esc(p.name)+'</p><small>'+t('不会覆盖文件。预览五分钟内有效，本步不调用模型。','No overwrites. Preview expires in five minutes. This step runs without models.')+'</small>'+
   '<div class="actions32">'+b('create',t('确认新建 Excel','Create Excel file'),true,pending)+b('cancel',t('取消','Cancel'),false,pending)+'</div></div>'
 }else if(r){
  html='<div class="box32"><b>✓ '+t('已创建并逐格回读','Created and verified cell by cell')+'</b><p>Workspace / '+esc(r.name)+'</p>'+table32(r.rows,true)+
   '<small>SHA-256 · '+esc(r.digest.slice(0,16))+'…</small><div class="actions32">'+btn('workspace',t('打开工作区','Open workspace'),'primary','folder')+b('demo',t('再试一次','Try again'),false,pending)+'</div></div>'
 }else{
  html='<div class="box32"><b>'+t('练习 01　/　按品名汇总数量','Exercise 01　/　Group quantities by product')+'</b><p>'+t('先查看输入和计算结果。确认后只会在工作区新建一个 Excel 文件。','Review the rows and totals. Approval creates one new workbook in Workspace.')+'</p><small>'+t('离线示例 · 无需模型或 Microsoft Office','Offline sample · No models or Microsoft Office required')+'</small><div class="actions32">'+
    b('demo',t('预览汇总','Preview summary'),true,pending)+'</div></div>'
 }
 const link=ready()&&stats.visual;
 if(first70()&&modelInfo.local70===true){
  html='<div class="box32"><b>'+t('用原文新建 TXT 或 Markdown','Create a TXT or Markdown file')+'</b>'+
   '<p>'+t('在智能对话中指定新文件名和要写入的原文。核对并批准后才会写入工作区。','In Smart mode, supply a new name and the exact text. Review and approve before writing to Workspace.')+'</p>'+
   '<small>'+esc(localExample70())+'</small><div class="actions32">'+entry70()+'</div></div>'+html
 }
 const verdict=(v)=>v?t('通过','Passed'):t('未通过','Failed');
 return (g.step===3?entry79():'')+html+'<div class="box32 proof32"><b>'+t('双模型能力验证','Test both models')+'</b><p>'+
  (g.pending==='probe'?t('正在核对工具调用和图片定位…','Checking tool calls and visual grounding…'):g.proof?
   t('规划工具调用 · ','Planner tool call · ')+verdict(g.proof.planner)+'　 /　'+t('视觉定位 · ','Visual grounding · ')+verdict(g.proof.vision):
   link?t('使用空参数工具和合成图片，不会执行外部动作或截取屏幕。','Uses a dummy tool and a synthetic image. No tool execution or screenshots.'):
   t('连接两个模型后可验证工具调用与图片定位。离线示例不代表模型已通过验证。','Connect both roles to test tools and grounding. The offline sample checks file handling only.'))+'</p>'+
   (g.proof&&(!g.proof.planner||!g.proof.vision)?'<small>'+t('规划端需支持标准工具调用，视觉端需返回 0–1000 坐标。请核对模型、投影和接口设置。','Check tool support, the vision projector and normalized 0–1000 coordinates.')+'</small>':'')+
   '<div class="actions32">'+(link?b('probe',t('开始验证','Run model checks'),false,pending||busy):'')+
   b('step2',t('连接模型','Connect models'))+(link?b('chat',t('开始对话','Open chat'),true):'')+'</div></div>'
}
function paint32(){
 if(!$('#first32'))return;
 refresh79();
 paintPair35();
 const g=guide32;
 if($('#entry70'))$('#entry70').innerHTML=entry70();
 $('#checks32').innerHTML=checks32(scanState.data);
 $('#tips32').innerHTML=tips32(scanState.data);
 $('#sample32').innerHTML=sample32();
 $('#notice32').textContent=g.notice||'';
 $('#notice32').hidden=!g.notice
}
function update32(){
 refresh79();
 const g=guide32,signature=[stats.status,!!stats.visual,!!busy,first70(),modelInfo.local70===true,available70()].join('-');
 if(g.signature!==signature){
  g.signature=signature;
  if(!ready()||!stats.visual)g.proof=null;
  if($('#entry70'))$('#entry70').innerHTML=entry70();
  if($('#sample32'))$('#sample32').innerHTML=sample32()
 }
}
function request32(cmd,data={}){
 guide32.pending=cmd;guide32.notice='';
 post('guide32',{cmd,...data});paint32()
}
function receive32(m){
 const g=guide32,t=say32;
 g.pending='';
 if(m.event==='problem'){
  g.preview=null;
  const message=({
   expired:t('预览已失效，请重新预览。','Preview expired. Preview again before creating.'),
   exists:t('文件名冲突，已保留原文件。请重新预览。','This name is taken. Existing files are unchanged. Preview again.'),
   verification:t('文件回读不一致，请检查工作区。','Readback failed. Check the new file.'),
   workspace:t('无法读写工作区，请检查目录权限、磁盘空间和链接。','Check workspace permissions, disk space and folder links.'),
   busy:t('请等待当前任务完成，再试一次。','Wait for the current task to finish, then retry.'),
   scan:t('请等待环境检测结束或重新检测。','Wait for detection or rescan.'),
   models:t('模型尚未就绪，请先连接两个模型。','Connect both models first.')
  })[m.reason]||t('未完成操作，请重试。','Could not finish. Try again.');
  g.notice=message;notify(message,true)
 }else if(m.event==='proof'){
  g.proof=m.checks
 }else if(m.event==='preview'){
  if(m.kind==='feedback'){
   if(!$('#first32')||$('#popup').open){post('guide32',{cmd:'cancel'});paint32();return}
   popup(t('诊断摘要','Diagnostic summary'),'<p>'+t('仅包含以下环境和检查状态，不含路径、原始日志、对话或密钥。确认后在工作区新建文件，不会上传。','Only the following fields are saved. No paths, raw logs, messages or keys. Creates a local file without uploading.')+'</p><pre class="report32">'+esc(m.text)+'</pre><p class="small">Workspace / '+esc(m.name)+'</p><div class="actions32">'+button32('report',t('保存到工作区','Save to workspace'),true)+btn('close',t('取消','Cancel'))+'</div>');
   let saving=false;
   $('#popup').addEventListener('close',()=>{if(!saving)post('guide32',{cmd:'cancel'})},{once:true});
   $('#popup [data-first=report]').onclick=()=>{saving=true;$('#popup').close();request32('create',{ticket:m.ticket})}
  }else{g.preview=m;g.result=null}
 }else if(m.event==='created'){
  g.preview=null;
  if(m.kind==='demo'){g.result=m;g.notice=t('核验通过。文件已保存到工作区。','Verified and saved in Workspace.')}
  else g.notice=t('诊断摘要已保存在工作区 · ','Diagnostics saved in Workspace · ')+m.name;
  notify(g.notice)
 }
 paint32()
}
document.addEventListener('click',e=>{
 const target=e.target.closest('#first32 [data-first]');
 if(!target||target.disabled)return;
 const key=target.dataset.first,g=guide32;
 if(key.startsWith('step')||key==='exit'){
  if(g.preview&&!g.pending){post('guide32',{cmd:'cancel'});g.preview=null}
  show32(key==='exit'?0:Number(key.slice(-1)));return
 }
 if(g.pending)return;
 if(key==='write70'){
  if(page!=='models'||!available70())return;
  if(selected){selected=0;detail=null;post('select',{id:0})}
  $('#mode').value='smart';$('#preview').checked=false;
  view47.tab='';g.active=false;page='chat';nav();draw(true);return
 }
 if(key==='rescan'){g.notice='';detect29()}
 if(key==='demo'||key==='feedback')request32('preview',{kind:key,lang:english31()?'en':'zh'});
 if(key==='create'&&g.preview)request32('create',{ticket:g.preview.ticket});
 if(key==='cancel'){post('guide32',{cmd:'cancel'});g.preview=null;paint32()}
 if(key==='probe')request32('probe');
 if(key==='chat'){g.active=false;page='chat';nav();draw(true)}
 if(key==='planRepo'||key==='eyeRepo'){
  const o=scanState.data?.checks32?.options.find(v=>v.status==='ok');
  if(!o)return;
  openHub30(key==='planRepo'?{repo:o.planner,file:o.file}:{repo:o.vision,file:o.eye,projector:o.projector})
 }
});

// Only the transient dialog knows the pasted text. No chat, tool plan, or
// clipboard access is involved. The host validates and computes the answer.
let panel79=null,serial79=Date.now();
function available79(){
 return page==='models'&&!busy&&!recordingState()&&!modelInfo.switching&&!quick35.active&&!guide32.pending&&
  (first70()?modelInfo.firstUse===true&&stats.status==='setup'&&[1,3].includes(guide32.step):
   ready()&&(!guide32.active||guide32.step===3))
}
function entry79(){
 const t=ui31;
 return '<section class="entry79"><span aria-hidden="true">'+ic('file')+'</span><div class="grow"><b>'+
  t('本地核对 · 无需下载','Local comparison · No downloads')+'</b><p>'+
  t('粘贴两段原文核对指定字段，或选择两个工作区文件核对整条记录。不存入聊天历史。','Paste two texts to check specific fields, or select two Workspace files to compare whole records. Neither goes into chat history.')+
  '</p></div><div class="tools84"><button type="button" class="btn" data-compare79 '+(available79()?'':'disabled')+'>'+
  t('核对两段原文','Compare two texts')+'</button><button type="button" class="btn" data-compare84 '+(available79()?'':'disabled')+'>'+
  t('核对两个文件','Compare two files')+'</button></div></section>'
}
function context79(){
 return JSON.stringify([page,store.folder,selected,chat47.id,chat47.epoch,first70(),guide32.active,guide32.step,english31()])
}
function clear79(s,wipe=false){
 clearTimeout(s.timer);s.request=null;s.submit.disabled=false;
 s.result.onclick=null;s.result.replaceChildren();
 s.details.hidden=true;s.details.onclick=()=>{};
 if(wipe)for(const el of s.inputs)el.value='';
 s.whole.disabled=s.all.disabled=s.inputs[0].value.length>0;
 s.example.disabled=s.inputs.some(el=>el.value.length>0);
 s.inputs.forEach((el,i)=>{
  const max=i?1000:240,n=el.value.length>2*max?max+1:Array.from(el.value).length;
  s.counts[i].textContent=(n>max?'>'+max:n+' / '+max);el.setAttribute('aria-invalid',String(n>max))
 })
}
function close79(s){
 if(panel79!==s)return;
 panel79=null;s.observer?.disconnect();clear79(s,true);
 // Never close a subsequent, unrelated confirmation using the shared dialog.
 if($('#compareBox79')===s.box){
  if(s.dialog.open)s.dialog.close();
  s.dialog.replaceChildren()
 }
}
function live79(s){
 if(!s||panel79!==s)return false;
 if(!s.dialog.open||$('#compareBox79')!==s.box||!available79()||s.context!==context79()){
  close79(s);return false
 }
 return true
}
function refresh79(){
 if(panel79)live79(panel79);
 if(panel84)live84(panel84);
 for(const b of $$('[data-compare84]'))b.disabled=!available79();
 for(const b of $$('[data-compare79]'))b.disabled=!available79()
}
function printable79(value,max,lines=false){
 if(typeof value!=='string'||!value.trim()||value.length>max*2||Array.from(value).length>max)return false;
 const text=lines?value.replace(/[\r\n\t]/g,''):value;
 return !/[^\p{L}\p{M}\p{N}\p{S}\p{P} ]|\p{Default_Ignorable_Code_Point}/u.test(text)
}
function note79(s,status){
 const t=ui31;
 const messages={
  invalid:t('请填写问题和两段原文，检查字数和不可见字符。','Fill in all three boxes. Check the lengths and remove hidden characters.'),
  question:t('请单独询问记录是否一致、有哪些差异，或指明要核对的字段。','Ask whether the records match, ask for differences, or name specific fields to compare.'),
  records:t('两边各填一条记录。检查字段是否缺失或重复，每行只写一个字段和原值。','Use one record per side. Check for missing or repeated fields and put one field and value on each line.'),
  busy:t('当前有任务在运行，请稍后重试。','A task is running. Try again shortly.'),
  waiting:t('正在本机核对…','Comparing locally…'),
  failed:t('未收到有效的核对结果，请重试。','No valid comparison received. Please retry.')
 };
 s.result.innerHTML='<p>'+esc(messages[status])+'</p>'
}
function send79(s){
 if(!live79(s)||s.request)return;
 clear79(s);
 const [question,left,right]=s.inputs.map(el=>el.value);
 if(!printable79(question,240)||!printable79(left,1000,true)||!printable79(right,1000,true))return note79(s,'invalid');
 const serial=++serial79;
 if(!Number.isSafeInteger(serial)||serial<1)return note79(s,'failed');
 s.request={serial,question,left,right};
 s.submit.disabled=true;note79(s,'waiting');
 s.timer=setTimeout(()=>{
  if(live79(s)&&s.request?.serial===serial){clear79(s);note79(s,'failed')}
 },15000);
 try{post('compare79',s.request)}
 catch{clear79(s);note79(s,'failed')}
}
function exact79(obj,keys){
 return obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k))
}
function rows79(rows,request){
 if(!Array.isArray(rows)||rows.length<1||rows.length>6)return false;
 // Resolve physical line numbers against the submitted strings, including
 // empty lines. Preserve inner spaces, case and leading zeros in the values.
 const original=(name,value,line,source)=>{
  if(!Number.isSafeInteger(line)||line<1||!printable79(value,1000))return false;
  let found=false;
  for(const [i,raw] of source.split(/\r\n?|\n/).entries()){
   if(!raw.trim())continue;
   const at=raw.search(/[:：]/);
   if(at<1)return false;
   const key=raw.slice(0,at).trim().replace(/^[-*] +/,'').trim().replace(/^\*\*(.*)\*\*$/,'$1');
   if(key!==name&&(!/^[\x00-\x7f]+$/.test(key+name)||key.toLowerCase()!==name.toLowerCase()))continue;
   if(i+1!==line||raw.slice(at+1).trim()!==value)return false;
   found=true
  }
  return found
 };
 const seen=new Set();
 let start=0;
 return rows.every(r=>{
  if(!exact79(r,['field','left','right','leftLine','rightLine','same'])||
     !printable79(r.field,40)||r.field.trim()!==r.field||!/^[A-Za-z\u3400-\u9fff][\p{L}\p{N}_ -]*$/u.test(r.field)||
     r.same!==(r.left===r.right)||!original(r.field,r.left,r.leftLine,request.left)||
     !original(r.field,r.right,r.rightLine,request.right))return false;
  const id=r.field.normalize('NFKC').toLowerCase(),q=request.question;
  let at=q.indexOf(r.field,start);
  while(at>=0&&(/[a-z0-9_]$/i.test(q.slice(0,at))||/^[a-z0-9_]/i.test(q.slice(at+r.field.length))))
   at=q.indexOf(r.field,at+1);
  if(seen.has(id)||at<0)return false;
  seen.add(id);start=at+r.field.length;return true
 })
}
// Keep the whole-question expressions in sync with diff80.py. An answer
// for a named field must never authorize disclosure of the other labels.
const allZH80=new RegExp('^(?:'+
 '(?:请)?(?:帮我)?(?:(?:这)?两(?:段(?:文字|文本|原文)|条记录)(?:中|里|之间)?(?:的)?[，, ]*)?'+
 '(?:(?:有)?哪(?:些|几个)(?:字段|项)(?:的值)?(?:不同|不一致|有差异|不相同|不一样|有区别)|'+
 '(?:有)?哪些(?:差异|不同|不同点|区别)|哪里(?:不同|不一样)|'+
 '(?:找出|列出|显示|标出)(?:(?:这)?两(?:段(?:文字|文本|原文)|条记录)(?:中|里|之间)?(?:的)?)?'+
 '(?:所有|全部)?(?:的)?(?:差异|不同点|区别|(?:不同|不一致|有差异|不相同|不一样)的(?:字段|项)))'+
 '[。？?！!]?)$');
const allEN80=new RegExp('^(?:'+
 '(?:(?:can|could) you )?(?:please )?'+
 '(?:(?:which|what) fields (?:differ|are different|do not match|are missing or different)|'+
 '(?:what are |show (?:me )?|find |list |identify )(?:all (?:the )?|the )?(?:differences|different fields|mismatched fields|fields that differ)|'+
 'what (?:differs|is different))'+
 '(?: (?:between|in|across) (?:(?:the |these )?two|both) (?:texts|records|passages|snippets))?[.?!]?)$','i');
function wantsDiff80(question){
 const text=question.trim();
 return allZH80.test(text)||(/^[\x00-\x7f]+$/.test(text)&&allEN80.test(text))
}
function record80(text){
 if(!printable79(text,1000,true))return null;
 const entries=new Map();
 let offset=0;
 for(const [index,line] of text.split(/\r\n?|\n/).entries()){
  const start=offset,end=start+line.length;
  offset=end+(text.startsWith('\r\n',end)?2:1);
  if(!line.trim())continue;
  const at=line.search(/[:：]/);
  if(at<1)return null;
  const field=line.slice(0,at).trim().replace(/^[-*] +/,'').trim().replace(/^\*\*(.*)\*\*$/,'$1');
  const key=field.normalize('NFKC').toLowerCase(),value=line.slice(at+1).trim();
  if(!printable79(field,40)||field!==field.trim()||!/^[A-Za-z\u3400-\u9fff][\p{L}\p{N}_ -]*$/u.test(field)||
     !value||value.includes('\t')||entries.has(key)||entries.size>=12)return null;
  entries.set(key,{field,value,line:index+1,start,end})
 }
 return entries
}
// Only explicit whole-record questions allow a summary. In particular, an
// action or a named-field request cannot be generalized into this mode.
const wholeZH81=/^(?:请问[，, ]*)?(?:这)?两条记录(?:是否(?:完全)?(?:一致|相同|一样)|(?:完全)?(?:一致|相同|一样)吗)[。？?]?$/;
const wholeEN81=/^(?:do (?:these two|the two|both) records match|are (?:these two|the two|both) records (?:identical|the same|equal))[.?]?$/i;
function wantsSummary81(question){
 const text=question.trim();
 return wholeZH81.test(text)||(/^[\x00-\x7f]+$/.test(text)&&wholeEN81.test(text))
}
// Both result types must match the same pair. Only a request for details
// may provide rows, and no raw values are retained here.
function verifiedCount81(checked,left,right,rows=null){
 if(!Number.isSafeInteger(checked)||checked<1||checked>12)return -1;
 const a=record80(left),b=record80(right);
 if(!a||!b)return -1;
 const keys=new Set([...a.keys(),...b.keys()]);
 if(keys.size!==checked||a.size+b.size===checked)return -1;
 let next=0;
 for(const key of keys){
  const x=a.get(key),y=b.get(key);
  if(x&&y){
   if(x.field!==y.field&&(!/^[\x00-\x7f]+$/.test(x.field+y.field)||x.field.toLowerCase()!==y.field.toLowerCase()))return -1;
   if(x.value===y.value)continue
  }
  if(rows){
   const r=rows[next],kind=!x?'onlyRight':!y?'onlyLeft':'changed';
   if(!exact79(r,['field','leftLine','rightLine','kind'])||r.field!==(x||y).field||r.kind!==kind||
      r.leftLine!==(x?.line??null)||r.rightLine!==(y?.line??null))return -1
  }
  next++
 }
 return next
}
function checked80(rows,checked,question,left,right){
 return Array.isArray(rows)&&rows.length<=checked&&printable79(question,240)&&wantsDiff80(question)&&
  verifiedCount81(checked,left,right,rows)===rows.length
}
function counts81(checked,n){
 return ui31('已核对 '+checked+' 个字段 · '+n+' 项差异',
  checked+(checked===1?' field':' fields')+' checked · '+n+(n===1?' difference':' differences'))
}
function askDetails81(s){
 s.inputs[0].value=ui31('这两段文字有哪些差异？','Which fields differ between these two texts?');
 clear79(s)
}
function summary81(s,question,checked,different){
 const verdict=different?ui31('记录不一致','Records do not match'):ui31('记录一致','Records match');
 s.result.innerHTML='<div class="summary80 summary81"><b>'+verdict+'</b><span>'+counts81(checked,different)+'</span></div>';
 s.details.hidden=false;
 s.details.onclick=function fill81(){
  if(s.details.onclick!==fill81||s.details.hidden||!live79(s))return;
  const [q,a,b]=s.inputs;
  if(q.value!==question||verifiedCount81(checked,a.value,b.value)!==different)return clear79(s);
  askDetails81(s);q.focus()
 }
}
function differences80(s,checked,rows){
 const t=ui31,n=rows.length,counts=counts81(checked,n);
 const summary='<div class="summary80"><b>'+counts+'</b><small>'+
  (n?t('选择行号，在输入框中查看原文。','Select a line number to see the original text.'):
   t('两边的字段和原值均一致。','The fields and their values match.'))+'</small></div>';
 if(!n){s.result.innerHTML=summary;return}
 const labels={changed:t('原值不同','Changed'),onlyLeft:t('仅 A 有','Only in A'),onlyRight:t('仅 B 有','Only in B')};
 const cell=(r,i,side)=>{
  const line=r[side+'Line'],box=side==='left'?'A':'B';
  if(line===null)return '<td><span>'+t('无此字段','Missing')+'</span></td>';
  const caption=t('第 '+line+' 行','Line '+line);
  return '<td><button type="button" data-row80="'+i+'" data-side80="'+side+'" aria-label="'+esc(r.field+' · '+box+' · '+caption)+'">'+caption+'</button></td>'
 };
 s.result.innerHTML=summary+'<table class="diff80" aria-label="'+t('字段差异','Field differences')+'"><thead><tr>'+
  [t('字段','Field'),t('原文 A','Text A'),t('原文 B','Text B'),t('差异','Difference')].map(v=>'<th scope="col">'+v+'</th>').join('')+
  '</tr></thead><tbody>'+rows.map((r,i)=>'<tr><th scope="row">'+esc(r.field)+'</th>'+cell(r,i,'left')+cell(r,i,'right')+
  '<td><span class="'+(r.kind==='changed'?'different79':'partial80')+'">'+labels[r.kind]+'</span></td></tr>').join('')+'</tbody></table>';
 s.result.onclick=function locate80(event){
  if(s.result.onclick!==locate80||!live79(s))return;
  const button=event.target.closest('button[data-row80]');
  if(!button||button.isConnected===false||s.result.contains?.(button)===false)return;
  const {row80,side80}=button.dataset;
  if(!/^(?:[0-9]|1[01])$/.test(row80)||!['left','right'].includes(side80))return;
  const row=rows[Number(row80)],line=row?.[side80+'Line'];
  if(!line)return;
  if(!checked80(rows,checked,...s.inputs.map(el=>el.value)))return clear79(s);
  const el=s.inputs[side80==='left'?1:2],match=record80(el.value).get(row.field.normalize('NFKC').toLowerCase());
  if(match?.line!==line)return clear79(s);
  el.focus();el.setSelectionRange(match.start,match.end);el.scrollIntoView?.({block:'nearest'})
 }
}
function result79(m){
 const s=panel79;
 if(!live79(s)||!s.request||m?.serial!==s.request.serial)return;
 const request=s.request;
 clear79(s);
 if(s.inputs.some((el,i)=>el.value!==[request.question,request.left,request.right][i]))return;
 if(m.type!=='compare79')return note79(s,'failed');
 if(m.status==='summary'){
  if(!exact79(m,['type','serial','status','checked','different'])||!wantsSummary81(request.question)||
     !Number.isSafeInteger(m.different)||m.different<0||
     verifiedCount81(m.checked,request.left,request.right)!==m.different)return note79(s,'failed');
  return summary81(s,request.question,m.checked,m.different)
 }
 if(m.status==='diff'){
  if(!exact79(m,['type','serial','status','checked','rows'])||
     !checked80(m.rows,m.checked,request.question,request.left,request.right))return note79(s,'failed');
  return differences80(s,m.checked,m.rows)
 }
 if(m.status!=='ok'){
  const valid=exact79(m,['type','serial','status'])&&['invalid','question','records','busy'].includes(m.status);
  return note79(s,valid?m.status:'failed')
 }
 if(wantsDiff80(request.question)||wantsSummary81(request.question)||
    !exact79(m,['type','serial','status','rows'])||!rows79(m.rows,request))return note79(s,'failed');
 const t=ui31,cell=(value,n)=>'<td><bdi>'+esc(value)+'</bdi><small>'+t('原文第 '+n+' 行','Line '+n)+'</small></td>';
 s.result.innerHTML='<table><caption>'+t('核对结果','Comparison')+'</caption><thead><tr>'+
  [t('字段','Field'),t('原文 A','Text A'),t('原文 B','Text B'),t('结论','Result')].map(v=>'<th scope="col">'+v+'</th>').join('')+
  '</tr></thead><tbody>'+m.rows.map(r=>'<tr><th scope="row">'+esc(r.field)+'</th>'+cell(r.left,r.leftLine)+cell(r.right,r.rightLine)+
   '<td><span class="'+(r.same?'same79':'different79')+'">'+(r.same?t('一致','Match'):t('不一致','Mismatch'))+'</span></td></tr>').join('')+
  '</tbody></table>'
}
function open79(){
 const dialog=$('#popup'),t=ui31;
 if(!available79()||dialog.open)return;
 if(panel79)close79(panel79);
 const demo=t(['请逐项核对两段文字的站号和车次是否一致。','站号：007\n车次：K18','车次：K18\n站号：7'],
  ['Compare Gate and Badge field by field in both texts.','Gate: 007\nBadge: K18','Badge: K18\nGate: 7']);
 const ids=['question79','left79','right79'];
 const input=(i,title)=>'<label><span>'+title+'<small id="'+ids[i]+'Count"></small></span>'+
  '<textarea id="'+ids[i]+'" aria-describedby="'+ids[i]+'Count" autocomplete="off" autocapitalize="off" spellcheck="false" rows="'+
  (i?5:2)+'" placeholder="'+esc(demo[i])+'"></textarea></label>';
 popup(t('核对两段原文','Compare two texts'),'<section id="compareBox79">'+
  '<p>'+t('只在本机核对，不调用模型，不存入历史。关闭后清空。','Compared locally without models or chat history. Closing clears the text.')+'</p>'+
  input(0,t('要核对什么？','What would you like to check?'))+
  '<div class="scope80"><button type="button" id="match81" aria-controls="question79">'+t('填入“这两条记录是否一致”','Fill in “Do these two records match?”')+
  '</button><button type="button" id="all80" aria-controls="question79">'+t('填入“找出全部差异”','Fill in “Find all differences”')+
  '</button><small>'+t('最多 12 个字段。仅点名核对时显示原值。','Up to 12 distinct fields. Values appear only for fields you name.')+'</small></div>'+
  '<p>'+t('每边一条记录，每行按「字段名：原值」填写。忽略两端空白，保留大小写、前导零和内部空格。',
   'Enter one record per side, one “Field: value” per line. Outer spaces are trimmed. Case, leading zeros and inner spaces count.')+'</p>'+
  '<div class="texts79">'+input(1,t('原文 A','Text A'))+input(2,t('原文 B','Text B'))+'</div>'+
  '<div class="actions79"><button class="btn" type="button" id="example79">'+t('填入示例','Use example')+'</button>'+
  '<button class="btn" type="button" id="clear79">'+t('清空','Clear')+'</button><span class="grow"></span>'+
  '<small>Ctrl + Enter</small><button class="btn primary" type="button" id="submit79" aria-keyshortcuts="Control+Enter">'+t('开始核对','Compare')+
  '</button></div><div id="result79" role="status" aria-live="polite" aria-atomic="true"></div>'+
  '<button type="button" class="btn" hidden id="details81" aria-controls="question79">'+
  t('改问“有哪些差异” · 填入后手动核对','Fill in a request for details · Compare when ready')+'</button></section>');
 const s=panel79={dialog,box:$('#compareBox79'),context:context79(),inputs:ids.map(id=>$('#'+id)),
  counts:ids.map(id=>$('#'+id+'Count')),example:$('#example79'),all:$('#all80'),submit:$('#submit79'),result:$('#result79'),
  whole:$('#match81'),details:$('#details81')};
 const reset=()=>{if(live79(s))clear79(s)};
 s.inputs.forEach(el=>{el.oninput=reset});
 s.all.onclick=()=>{
  if(!live79(s)||s.inputs[0].value)return;
  askDetails81(s)
 };
 s.whole.onclick=()=>{
  if(!live79(s)||s.inputs[0].value)return;
  s.inputs[0].value=t('这两条记录是否一致？','Do these two records match?');
  clear79(s)
 };
 s.example.onclick=()=>{
  if(!live79(s)||s.inputs.some(el=>el.value))return;
  s.inputs.forEach((el,i)=>el.value=demo[i]);clear79(s)
 };
 $('#clear79').onclick=()=>{if(live79(s)){clear79(s,true);s.inputs[0].focus()}};
 s.submit.onclick=()=>send79(s);
 s.box.onkeydown=e=>{
  if(e.isComposing||e.keyCode===229)return;
  if(e.key==='Escape'){e.preventDefault();close79(s)}
  if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){
   e.preventDefault();if(!e.repeat)send79(s)
  }
 };
 dialog.addEventListener('close',()=>{if(!dialog.open)close79(s)},{once:true});
 if(typeof MutationObserver!=='undefined'){
  s.observer=new MutationObserver(()=>live79(s));
  s.observer.observe($('#page'),{childList:true});
  s.observer.observe(dialog,{childList:true,attributes:true,attributeFilter:['open']})
 }
 clear79(s,true);s.inputs[0].focus()
}
document.addEventListener('click',event=>{
 const enter=event.target.closest('[data-compare79]');
 if(enter&&!enter.disabled)open79()
});

// Separate read-only file comparison. Its selectors never feed chat,
// attachments, task previews or the text comparison's value-rendering path.
let panel84=null,serial84=0;
function fileNames84(){
 const files=store.files;
 if(!store.folder||!Array.isArray(files)||files.length>100)return [];
 const names=files.filter(name=>{
  const m=typeof name==='string'&&/^([a-z0-9\u4e00-\u9fff_ ()（）-]{1,64})\.(?:txt|md)$/i.exec(name);
  return m&&m[0]===name&&m[1].trim()===m[1]&&!/^(?:con|prn|aux|nul|(?:com|lpt)[0-9])$/i.test(m[1])
 });
 // Never choose a winner between aliases, even if just one looks usable.
 const folded=files.filter(n=>typeof n==='string').map(n=>n.normalize('NFKC').toLowerCase());
 return names.filter(name=>{
  const key=name.normalize('NFKC').toLowerCase();
  return folded.indexOf(key)===folded.lastIndexOf(key)
 })
}
// Keep the four whole-question patterns in step with files84.py. A yes/no
// question about differences never authorizes returning the field labels.
const prefixZH85='(?:请问[，, ]?|(?:请|能否|能不能)?(?:帮我|帮忙)?(?:看看|看一下|(?:检查|核对|确认)(?:一下)?)[，, ]?)?这?两(?:[份个]文件|条记录)';
const nounZH85='(?:差别|区别|差异|不同点?|不一样的地方)';
const summaryZH85=new RegExp('^'+prefixZH85+
 '(?:(?:之间)?(?:(?:有没有|是否有)'+nounZH85+'|有'+nounZH85+'吗)|'+
 '(?:是不是|是否)(?:完全)?(?:一致|相同|一样)的?|(?:完全)?(?:一致|相同|一样)吗|一不一样|相不相同|一致不一致)[。？！?!]?$');
const diffZH85=new RegExp('^'+prefixZH85+
 '(?:差在(?:哪里|哪儿|什么地方)|(?:哪里|哪儿|哪些地方)(?:不一样|不同|不一致|有差别|有区别|有差异)|'+
 '(?:之间)?(?:有什么|有哪些|有何)(?:'+nounZH85+'|不一样|不同的地方|不一致的地方))[。？！?!]?$');
const pairEN85='(?:these(?: two)?|the(?: two)?|both) (?:files|records)';
const prefixEN85='(?:(?:can|could|would) you )?(?:please )?';
const verbEN85='(?:match|differ|have any differences)',adjectiveEN85='(?:different|identical|equal|the same)';
const summaryEN85=new RegExp('^(?:do '+pairEN85+' '+verbEN85+'|are '+pairEN85+' '+adjectiveEN85+
 '|(?:are there (?:any )?differences|is there (?:a|any) difference) between '+pairEN85+
 '|'+prefixEN85+'(?:check|verify|confirm) (?:whether|if) '+pairEN85+' (?:'+verbEN85+'|are '+adjectiveEN85+'))[.?!]?$','i');
const diffEN85=new RegExp('^(?:(?:how|where) do '+pairEN85+' differ|how are '+pairEN85+' different|'+
 "what(?:['’]s| is) different between "+pairEN85+'|what (?:is the difference|are the differences) between '+pairEN85+
 '|'+prefixEN85+'(?:show me|tell me|show) (?:where|how) '+pairEN85+' differ)[.?!]?$','i');
function questionMode84(question){
 if(!printable79(question,240))return '';
 const text=question.replace(/两[份个]文件/,'两条记录').replace(/\bfiles\b/i,'records');
 if(text.split('两条记录').length>2||/两段|\b(?:texts|passages|snippets)\b/i.test(text))return '';
 if(wantsSummary81(text))return 'summary';
 if(wantsDiff80(text))return 'diff';
 const original=question.trim();
 if(summaryZH85.test(original)||summaryEN85.test(original))return 'summary';
 return diffZH85.test(original)||diffEN85.test(original)?'diff':''
}
// Keep the path out of HTML, the comparison request and the closed dialog.
function location85(s,reveal=false){
 const available=typeof store.folder==='string'&&!!store.folder.trim();
 const shown=reveal&&available;
 s.path.textContent=shown?store.folder:'';
 s.path.hidden=!shown;
 s.location.disabled=!available;
 s.location.setAttribute('aria-expanded',String(shown));
 s.location.textContent=shown?ui31('隐藏工作区位置','Hide Workspace location'):ui31('显示工作区位置','Show Workspace location')
}
function context84(){
 return JSON.stringify([context79(),$('#mode')?.value,chat47.temp,!!chat47.once])
}
// A chat preview is a read-only snapshot of an explicit two-file draft.
// The dialog may refine the question but never edit the original chat.
function availableChat86(){
 return page==='chat'&&ready()&&!first70()&&!modelInfo.firstUse&&!modelInfo.switching&&!busy&&!recordingState()&&
  !chat47.loading&&!chat47.broken&&smart57()&&!$('#preview').checked&&!retry71&&!source61.pending&&
  !source57.pending&&!source57.reselect&&!source57.reuse&&source57.names.length===2
}
function boundChat86(c){
 if(!availableChat86()||c.prompt!==$('#prompt')||c.prompt.value!==c.question||
    c.files.some((name,i)=>source57.names[i]!==name))return false;
 const valid=fileNames84();
 return !same57(...c.files)&&c.files.every(n=>valid.includes(n))
}
function previewCandidate88(prompt){
 if(!availableChat86()||!questionMode84(prompt.value)||!source57.names.every(n=>/\.(?:txt|md)$/i.test(n)))return null;
 return {prompt,question:prompt.value,files:source57.names.slice()}
}
function sendHint88(prompt){
 const t=ui31,names=source57.names;
 if(!names.length||!prompt.value.trim()||page!=='chat'||!smart57()||first70()||modelInfo.firstUse||
    modelInfo.switching||busy||!ready()||recordingState()||chat47.loading||chat47.broken||
    $('#preview').checked||retry71||source61.pending||source57.pending||source57.reuse||source57.reselect||
    !Array.isArray(store.files)||names.some(n=>!local57(n)||!store.files.includes(n)))return null;
 const preview=previewCandidate88(prompt);
 if(preview){
  if(!boundChat86(preview))return [t('检查所选文件','Check selected files'),
   t('请重新选择两份不同且可用的工作区记录。','Choose two different, available Workspace records.')];
  return [t('打开本机预览','Open local preview'),
   t('本机预览 · 点击「读取并核对」后才读取文件。','Local preview · Files are read only after you select Read and compare.')]
 }
 const label=t('在对话中提问','Ask in chat');
 if(!questionMode84(prompt.value))return [label,t('提问将使用所选附件。','Ask in chat with the selected attachments.')];
 const valid=fileNames84();
 if(names.length===1&&valid.includes(names[0]))return [label,
  t('当前会在对话中提问。若要先核对，请点「＋」再选一份记录。','Ask in chat now. To compare first, use + to add a second record.')];
 return [label,t('当前会在对话中提问。若要先核对，请只选两份可用的 TXT 或 MD 记录。',
  'Ask in chat now. To compare first, choose exactly two eligible TXT or MD records.')]
}
function previewChat86(prompt){
 const c=previewCandidate88(prompt);
 if(!c)return false;
 if(!boundChat86(c)){
  notify(ui31('请重新选择两份不同且可核对的工作区文件。','Choose two different, available Workspace records.'),true);
  return true
 }
 try{
  open84(c);
 }catch{
  // showModal can fail before the panel has an owner. Never submit the
  // original draft through chat as a fallback for a local-only preview.
  if(panel84?.chat===c)close84(panel84);
  else if(!panel84&&!$('#popup').open&&$('#compareBox84'))$('#popup').replaceChildren();
  notify(ui31('无法打开本机预览。草稿和附件已保留，请重试。','Could not open local preview. Your draft and attachments are unchanged. Try again.'),true)
 }
 return true
}
function syncChat86(){
 if(panel84?.chat)live84(panel84)
}
function selection84(s){
 const names=s.selects.map(el=>el.value);
 if(s.chat&&names.some((name,i)=>name!==s.chat.files[i]))return null;
 return names[0]!==names[1]&&names.every(n=>s.names.includes(n))?names:null
}
function update84(s){
 const t=ui31,q=s.question.value,files=selection84(s),mode=questionMode84(q);
 const duplicate=s.selects[0].value&&s.selects[0].value===s.selects[1].value;
 s.submit.disabled=!!s.request||!!s.composing||!files||!mode;
 s.question.setAttribute('aria-invalid',String(!!q&&!mode));
 s.disclosure.textContent=mode==='summary'?t('只返回一致性判断和数量，不显示字段名或原值。','Only the verdict and counts will appear. Field names and values stay hidden.'):
  mode==='diff'?t('将列出差异字段、类型和行号，不显示原值。','See differing fields, types of differences and line numbers. Values stay hidden.'):
  t('问是否一致，只看结论和数量。问具体差异，另看字段和行号。原值不显示。','A match check shows the verdict and counts. Ask where the files differ for fields and lines. Values stay hidden.');
 for(const b of s.samples)b.disabled=!!q&&!s.examples.includes(q);
 s.scope.textContent=s.names.length<2?t('可选文件不足两份。请在工作区根目录放入两个 TXT 或 MD 文件。','Add two TXT or MD files to the root of Workspace.'):
  duplicate?t('请选择两个不同的文件。','Choose two different files.'):
  files?'A · '+files[0]+'\nB · '+files[1]:'';
 s.hint.textContent=q&&!mode?t('请单独询问是否一致或有哪些差异。问题限一行，最多 240 字。','Ask only for a match or the differences. Use one line, up to 240 characters.'):''
}
function reset84(s){
 hideCheck87(s);
 clearTimeout(s.timer);s.request=null;s.result.replaceChildren();update84(s)
}
function loadNames84(s){
 s.list=JSON.stringify(store.files);
 if(s.chat){
  s.names=s.chat.files.slice();
  s.selects.forEach((el,i)=>{
   const name=s.names[i];
   el.disabled=true;
   el.innerHTML='<option value="'+esc(name)+'">'+esc(name)+'</option>';
   el.value=name
  });
  reset84(s);return
 }
 s.names=fileNames84();
 const choices='<option value="">'+ui31('选择文件','Choose a file')+'</option>'+
   s.names.map(n=>'<option value="'+esc(n)+'">'+esc(n)+'</option>').join('');
 for(const select of s.selects){
  const prior=select.value;select.innerHTML=choices;
  select.value=s.names.includes(prior)?prior:''
 }
 reset84(s)
}
function close84(s=panel84){
 if(!s||panel84!==s)return;
 hideCheck87(s);
 panel84=null;s.observer?.disconnect();clearTimeout(s.timer);s.request=null;
 location85(s);s.context='';s.chat=null;
 s.question.value='';s.result.replaceChildren();s.scope.textContent='';
 for(const el of s.selects){el.value='';el.replaceChildren()}
 if($('#compareBox84')===s.box){
  if(s.dialog.open)s.dialog.close();
  s.dialog.replaceChildren()
 }
}
function live84(s){
 if(!s||panel84!==s)return false;
 if(!s.dialog.open||$('#compareBox84')!==s.box||s.context!==context84()||
    (s.chat?!boundChat86(s.chat)||!selection84(s):!available79())){
  close84(s);return false
 }
 if(s.list!==JSON.stringify(store.files)){
  loadNames84(s);
  s.result.textContent=ui31('工作区列表已变更，请确认选择后再核对。','Workspace changed. Check the selections before comparing again.');
  return false
 }
 return true
}
function note84(s,status){
 const t=ui31;
 const labels={
  unavailable:t('文件不可用。请检查文件是否仍在工作区，且为 UTF-8 文本，每份最多 1000 字。','File unavailable. Check that each file is still in Workspace, in UTF-8 and at most 1,000 characters.'),
  busy:t('当前正忙，请稍后重试。','Busy. Try again shortly.'),
  invalid:t('请重新检查文件名和问题。','Check both file names and the question.'),
  question:t('请只问是否一致或有哪些差异。','Ask only for a match or the differences.'),
  records:t('无法核对。每份文件应只有一条记录，字段名不能重复。可重新读取这两份文件检查当前格式，不修改文件。','Could not compare the records. Use one record per file with unique field names. You can reread just these two files to check their format. No files will be changed.'),
  waiting:t('正在本机核对…','Comparing locally…'),
  timeout:t('核对超时。请重试。','Comparison timed out. Please retry.'),
  failed:t('未收到有效的核对结果，请重试。','No valid result received. Please retry.')
 };
 s.result.textContent=labels[status]
}
function send84(s){
 if(!live84(s)||s.request||s.composing)return;
 const files=selection84(s),question=s.question.value;
 reset84(s);
 if(!files||!questionMode84(question)||serial84>=2147483647)return;
 const serial=++serial84;
 s.request={serial,files,question};s.deadline=Date.now()+15000;
 s.revoked87=false;s.until87=Date.now()+300000;
 update84(s);note84(s,'waiting');
 s.timer=setTimeout(()=>{
  if(live84(s)&&s.request?.serial===serial){reset84(s);note84(s,'timeout')}
 },15000);
 try{post('compareFiles84',s.request)}
 catch{reset84(s);note84(s,'failed')}
}
// A format check is a separate, one-use command tied to the rejected
// comparison. Neither this offer nor its result is a comparison result.
function hideCheck87(s){
 s.offer87=null;
 s.check87.hidden=true;s.check87.disabled=true;s.check87.onclick=()=>{}
}
function revoke87(){
 const s=panel84;
 if(!s)return;
 s.revoked87=true;
 if(!s.offer87&&!s.request?.prior)return;
 reset84(s);
 s.result.textContent=ui31('格式检查已失效。请重新点击「读取并核对」。','Format check expired. Select Read and compare again.')
}
function offer87(s,request){
 if(s.revoked87||Date.now()>=s.until87||serial84!==request.serial||serial84>=2147483647)return note84(s,'failed');
 note84(s,'records');s.offer87=request;
 s.check87.hidden=false;s.check87.disabled=false;
 s.check87.onclick=()=>checkFormat87(s,request);
 s.timer=setTimeout(()=>{
  if(live84(s)&&s.offer87===request)revoke87()
 },s.until87-Date.now())
}
function sameInputs87(s,r){
 return !s.composing&&s.question.value===r.question&&!!questionMode84(r.question)&&
  JSON.stringify(selection84(s))===JSON.stringify(r.files)
}
function checkFormat87(s,original){
 if(!live84(s)||s.offer87!==original||s.request||s.check87.hidden||s.check87.disabled)return;
 if(s.revoked87||Date.now()>=s.until87||serial84!==original.serial||!sameInputs87(s,original))return revoke87();
 reset84(s);
 const serial=++serial84;
 s.request={serial,prior:original.serial,files:original.files.slice(),question:original.question};
 s.deadline=Date.now()+15000;
 update84(s);
 s.result.textContent=ui31('正在重新读取两份文件，检查格式…','Rereading the two files to check their format…');
 s.timer=setTimeout(()=>{
  if(live84(s)&&s.request?.serial===serial)revoke87()
 },15000);
 try{post('checkFormat87',s.request)}
 catch{revoke87()}
}
function advice87(m){
 const t=ui31,{side,line,issue}=m;
 if(side==='pair'&&line===0){
  switch(issue){
   case 'disjoint':return t('两份记录没有共同字段。请统一至少一个对应字段的名称。','No fields are shared. Use the same name for at least one corresponding field in both records.');
   case 'fields':return t('两份记录合计超过 12 个不同字段。请精简至最多 12 个。','The records contain more than 12 distinct fields in total. Reduce the combined set to 12 or fewer.');
   case 'ambiguous':return t('无法确定具体问题。请检查每份文件是否只有一条清晰的记录。','The issue is unclear. Check that each file contains a single unambiguous record.');
   case 'ready':return t('当前格式可用。请再点「读取并核对」查看结果。','The format is ready. Select Read and compare again for results.')
  }
 }
 if(side!=='A'&&side!=='B')return '';
 const file=t('文件 '+side,'File '+side);
 if(line===0){
  switch(issue){
   case 'encoding':return file+t(' 不是有效的 UTF-8 文本。请用 UTF-8 编码保存。',' is not valid UTF-8. Save it as UTF-8 text.');
   case 'length':return file+t(' 超过 1000 字。请缩短到 1000 字以内。',' exceeds 1,000 characters. Shorten it to 1,000 or fewer.');
   case 'empty':return file+t(' 为空或只含空白字符。请按「字段名：原值」逐行填写。',' is empty or contains only whitespace. Enter one field and value per line, separated by a colon.')
  }
 }
 if(!Number.isSafeInteger(line)||line<1||line>1000)return '';
 const where=file+t(' 第 '+line+' 行',', line '+line);
 if(issue==='separator')return where+t(' 缺少冒号。请用冒号分隔字段名和原值。',' is missing a colon. Separate the field name and value with a colon.');
 if(issue==='duplicate')return where+t(' 的字段名重复。请核实后只保留一条。',' repeats a field name. Check the entries and keep that field only once.');
 return ''
}
function result87(m){
 const s=panel84;
 if(!live84(s))return;
 const r=s.request;
 if(!r?.prior||r.serial!==m.serial||m.type!=='checkFormat87'||s.revoked87||Date.now()>=s.deadline||
    !sameInputs87(s,r))return revoke87();
 reset84(s);
 const keys=['type','serial','status'],t=ui31;
 let message='';
 if(m.status==='advice'&&exact79(m,[...keys,'issue','side','line']))message=advice87(m);
 if(exact79(m,keys)){
  if(m.status==='busy')message=t('当前正忙。请稍后再点「读取并核对」。','Busy. Select Read and compare again later.');
  if(m.status==='unavailable')message=t('无法读取文件。请检查所选文件后重新核对。','Could not read the files. Check your selection and compare again.')
 }
 s.result.textContent=message||t('未获得有效的格式检查结果。请重新点击「读取并核对」。','No valid format check received. Select Read and compare again.')
}
// diff80 orders changes by file A, then fields found only in file B.
// Do not display extra keys, line conflicts or any raw value.
function validRows84(rows,checked){
 if(!Array.isArray(rows)||rows.length>checked)return false;
 const fields=new Set(),right=new Set();
 let lastA=0,lastB=0,shared=rows.length<checked;
 for(const row of rows){
  if(!exact79(row,['field','kind','leftLine','rightLine']))return false;
  const {field,kind,leftLine:a,rightLine:b}=row;
  if(!printable79(field,40)||field.trim()!==field||!/^[a-zA-Z\u3400-\u9fff][\p{L}\p{N}_ -]*$/u.test(field))return false;
  const key=field.normalize('NFKC').toLowerCase();
  if(fields.has(key))return false;
  fields.add(key);
  const line=n=>Number.isSafeInteger(n)&&n>0&&n+Array.from(field).length+1<=1000;
  if(kind==='changed'){if(!line(a)||!line(b))return false;shared=true}
  else if(kind==='onlyLeft'){if(!line(a)||b!==null)return false}
  else if(kind==='onlyRight'){if(a!==null||!line(b)||b<=lastB)return false;lastB=b}
  else return false;
  if(a!==null){if(lastB||a<=lastA)return false;lastA=a}
  if(b!==null){if(right.has(b))return false;right.add(b)}
 }
 return shared
}
function result84(m){
 const s=panel84;
 if(!live84(s))return;
 if(!s.request||s.request.prior||m?.serial!==s.request.serial)return revoke87();
 const request=s.request;
 reset84(s);
 if(s.question.value!==request.question||JSON.stringify(selection84(s))!==JSON.stringify(request.files))return;
 if(Date.now()>=s.deadline)return note84(s,'timeout');
 const base=['type','serial','status'],{status,checked,rows}=m;
 if(m.type!=='compareFiles84')return note84(s,'failed');
 if(status==='records'&&exact79(m,base))return offer87(s,request);
 if(['invalid','question','busy','unavailable'].includes(status))return note84(s,exact79(m,base)?status:'failed');
 if(!Number.isSafeInteger(checked)||checked<1||checked>12||status!==questionMode84(request.question))return note84(s,'failed');
 if(status==='summary'){
  if(!exact79(m,[...base,'checked','different'])||!Number.isSafeInteger(m.different)||m.different<0||m.different>checked)return note84(s,'failed')
 }else if(status!=='diff'||!exact79(m,[...base,'checked','rows'])||!validRows84(rows,checked))return note84(s,'failed');
 const t=ui31,n=status==='diff'?rows.length:m.different;
 const verdict=n?t('记录不一致','Records do not match'):t('记录一致','Records match');
 const summary='<div class="summary84"><b>'+verdict+'</b><span>'+counts81(checked,n)+'</span></div>'+
   '<small>'+t('本次核对快照。文件变化后请重新核对。','Snapshot of this comparison. Compare again if the files change.')+'</small>';
 if(!rows?.length){s.result.innerHTML=summary;return}
 const labels={changed:t('原值不同','Changed'),onlyLeft:t('仅 A 有','Only in A'),onlyRight:t('仅 B 有','Only in B')};
 const line=k=>k===null?t('缺失','Missing'):t('第 '+k+' 行','Line '+k);
 s.result.innerHTML=summary+'<table><thead><tr>'+[t('字段','Field'),t('文件 A','File A'),t('文件 B','File B'),t('差异','Difference')]
  .map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+
  rows.map(r=>'<tr><th scope="row">'+esc(r.field)+'</th><td>'+line(r.leftLine)+'</td><td>'+line(r.rightLine)+'</td><td>'+labels[r.kind]+'</td></tr>').join('')+
  '</tbody></table>'
}
function open84(chat=null){
 const t=ui31,dialog=$('#popup');
 if(dialog.open||(chat?!boundChat86(chat):!available79()))return;
 const examples=[t('这两个文件一致吗？','Do these two files match?'),t('这两份文件有哪些差异？','Which fields differ between these two files?')];
 const select=(id,side)=>'<label>'+t('文件 ','File ')+side+'<select id="'+id+'" autocomplete="off" aria-describedby="scope84"></select></label>';
 popup(t('核对两个文件','Compare two files'),'<section id="compareBox84">'+
  (chat?'<div class="note" id="chatPreview86"><b>'+t('本机预览','Local preview')+'</b><p>'+
   t('已按选择顺序锁定两份文件。核对结果不写入对话，原草稿和附件会保留。',
    'Both files are fixed in the order you chose. Results stay out of chat. Your draft and attachments are preserved.')+'</p></div>':'')+
  '<p>'+t('仅在点击核对后读取所选的两个本地文件。不调用模型，不存入聊天历史。','Only the two selected local files are read, and only when you compare. No models or chat history.')+'</p>'+
  '<div class="workspace85"><p>'+t('仅支持工作区根目录下的 UTF-8 文件。列表最多包含 100 项。','Choose UTF-8 files in the Workspace root. The list contains up to 100 entries.')+'</p>'+
  '<button type="button" id="location85" aria-controls="path85" aria-expanded="false"></button>'+
  '<code id="path85" dir="ltr" tabindex="0" hidden></code></div>'+
  '<div class="pair84">'+select('left84','A')+select('right84','B')+'</div><small id="scope84" role="status"></small>'+
  '<p>'+t('每个 TXT 或 MD 文件一条记录，每行写「字段名：原值」。每份最多 1000 字，合计最多 12 个不同字段。','Use one record per TXT or MD file, one “Field: value” per line. Up to 1,000 characters each and 12 distinct fields in total.')+'</p>'+
  '<label>'+t('要核对什么？','What would you like to check?')+'<textarea rows="2" id="question84" spellcheck="false" autocomplete="off" aria-describedby="hint84 disclosure85" placeholder="'+esc(examples[0])+'"></textarea></label>'+
  '<div class="samples84"><button id="match84" type="button">'+t('填入“一致吗”','Fill in a match question')+'</button>'+
  '<button id="diff84" type="button">'+t('填入“有哪些差异”','Fill in a differences question')+'</button></div>'+
  '<small id="hint84" role="status"></small><p id="disclosure85"></p>'+
  '<div class="actions79"><button id="clear84" type="button" class="btn">'+t('清空','Clear')+'</button><span class="grow"></span>'+
  '<button id="submit84" type="button" class="btn primary" disabled>'+t('读取并核对','Read and compare')+'</button></div>'+
  '<div id="result84" role="status" aria-live="polite" aria-atomic="true"></div>'+
  '<button id="checkFormat87" type="button" class="btn" aria-describedby="result84" hidden disabled>'+
  t('重新读取并检查格式','Reread and check format')+'</button></section>');
 const s=panel84={dialog,chat,box:$('#compareBox84'),context:context84(),selects:[$('#left84'),$('#right84')],
  location:$('#location85'),path:$('#path85'),disclosure:$('#disclosure85'),
  question:$('#question84'),scope:$('#scope84'),hint:$('#hint84'),examples,samples:[$('#match84'),$('#diff84')],
  submit:$('#submit84'),result:$('#result84'),check87:$('#checkFormat87')};
 const edit=()=>{if(live84(s))reset84(s)};
 for(const el of [...s.selects,s.question]){el.value='';el.oninput=edit;el.onchange=edit}
 if(chat)s.question.value=chat.question;
 s.question.oncompositionstart=()=>{s.composing=true;edit()};
 s.question.oncompositionend=()=>{s.composing=false;edit()};
 s.samples.forEach((el,i)=>el.onclick=()=>{
  if(!live84(s)||s.question.value&&!examples.includes(s.question.value))return;
  s.question.value=examples[i];reset84(s)
 });
 s.submit.onclick=()=>send84(s);
 location85(s);
 s.location.onclick=()=>{if(live84(s))location85(s,s.path.hidden)};
 $('#clear84').onclick=()=>{
  if(!live84(s))return;
  if(s.chat){close84(s);return}
  location85(s);
  for(const el of [...s.selects,s.question])el.value='';
  reset84(s);s.selects[0].focus()
 };
 s.box.onkeydown=e=>{if(e.key==='Escape'&&!e.isComposing&&e.keyCode!==229){e.preventDefault();close84(s)}};
 dialog.addEventListener('close',()=>{if(!dialog.open)close84(s)},{once:true});
 if(typeof MutationObserver!=='undefined'){
  s.observer=new MutationObserver(()=>live84(s));
  s.observer.observe($('#page'),{childList:true});
  s.observer.observe(dialog,{childList:true,attributes:true,attributeFilter:['open']})
 }
 loadNames84(s);
 (chat?s.question:s.selects[0]).focus()
}
document.addEventListener('click',event=>{
 const enter=event.target.closest('[data-compare84]');
 if(enter&&!enter.disabled&&enter.isConnected!==false)open84()
});
const quick35={event:'',reason:'',active:false,offer:null,progress:null};
function paintPair35(){
 const node=$('#pair35'),q=quick35,t=ui31;
 if(!node)return;
 node.hidden=!modelInfo.firstUse||guide32.step===3&&!q.active;
 if(node.hidden)return;
 const offer=q.active?q.offer:scanState.data?.auto35;
 const b=(key,label,primary=false)=>'<button type="button" class="btn '+(primary?'primary':'')+'" data-pair35="'+key+'">'+label+'</button>';
 const error=code=>({
  engine:t('未找到可用的本机引擎。可手动连接本机接口。','Engine unavailable. You can connect local APIs manually.'),
  workspace:t('请先检查工作区写入权限。','Check workspace write access.'),
  ram:t('轻量轮换至少需要 8 GiB 总内存，且可用内存和提交额度均需达到 4.5 GiB。释放内存后重新检测，或先试用示例。','On-demand mode needs 8 GiB of RAM and 4.5 GiB each of free RAM and commit. Free memory and rescan, or try the sample.'),
  budget:t('加载前可用内存已变化，请释放内存后重新检测。','Available memory changed. Free memory and rescan.'),
  disk:t('磁盘空间不足。请留出下载空间和至少 1 GiB 余量。','Free enough space for the download plus 1 GiB.'),
  expired:t('设备检测已过期，请重新检测。','Device check expired. Rescan to continue.'),
  damaged:t('模型校验失败，请在模型中心检查损坏的文件。','Verification failed. Review the damaged files in Model hub.'),
  network:t('下载中断，已保留进度。检查网络及目录权限后重试。','Download interrupted. Check connectivity and folder permissions. Progress is kept.'),
  changed:t('可用空间或推荐已变化。请重新检测并核对。','Resources or the recommendation changed. Rescan to review.'),
  occupied:t('所选权重已在使用。请连接现有本机接口。','These weights are in use. Connect the existing API instead.'),
  busy:t('另一个模型操作正在进行。请稍后重新检测。','Another model operation is active. Rescan when it finishes.'),
  paused:t('已暂停，下载进度已保留。','Paused. Your download progress is saved.'),
  proof:t('工具调用或视觉定位未通过。保留了文件，未保存配置。','Tool or vision test failed. Files kept, settings unchanged.'),
  load:t('加载未完成，请释放内存或改用手动配置。已校验的文件可复用。','Unable to load. Free memory or use manual setup. Verified files can be reused.')
 })[code]||t('未完成配置。请重新检测或查看模型中心。','Setup incomplete. Rescan or review Model hub.');
 const problem=q.reason||offer?.problem;
 if(problem&&!q.active){
  node.innerHTML='<section class="quick35"><b>'+t('双模型安装','Pair setup')+'</b><p>'+error(problem)+'</p><div class="actions32">'+
   b('rescan',t('重新检测','Rescan'),true)+button32('step3',t('免模型试用','Try without models'))+
   (problem==='damaged'?btn('download30',t('模型中心','Model hub')):'')+'</div></section>';return
 }
 if(!offer){node.innerHTML='';return}
 const serial=offer.profile==='serial',eye=serial?'Qwen3-VL 2B':'Holo 3.1 4B';
 const title=offer.index===0?'Qwen2.5 7B':'Qwen2.5 1.5B';
 const role=(name,value)=>'<div><small>'+name+'</small><strong>'+value+'</strong></div>';
 const head='<div class="line35"><b>'+t('为这台电脑推荐','Recommended for this PC')+'</b><span>'+(serial?t('CPU · 按需轮换','CPU · On demand'):offer.mode==='gpu'?t('CUDA 加速','CUDA acceleration'):t('CPU 兼容模式','CPU mode'))+'</span></div>'+
  '<div class="roles35">'+role(t('任务规划','Planner'),title)+role(t('视觉定位','Vision'),eye)+'</div>';
 let body='';
 if(q.active){
  const phases={checking:t('核对可用空间…','Checking resources…'),configuring:t('匹配投影与上下文…','Checking projection and context…'),loading:serial?t('正在校验轻量模型…','Verifying on-demand models…'):t('正在加载双模型…','Loading both models…'),testing:t('正在测试工具调用与图片定位…','Testing tools and image grounding…'),stopping:t('正在暂停…','Pausing…')};
  const p=q.progress;
  if(q.event==='progress'&&p){
   const pct=Math.min(100,Math.floor(p.done*100/p.size));
   body='<div class="line35"><span>'+(p.role==='planner'?title:eye)+' · '+(p.phase==='verify'?t('校验','Verifying'):t('下载','Downloading'))+'</span><b>'+pct+'%</b></div>'+
    '<progress max="100" value="'+pct+'"></progress><small>'+bytes30(p.done)+' / '+bytes30(p.size)+(p.speed?'　'+bytes30(p.speed)+'/s':'')+'</small>'
  }else body='<p><span class="spin"></span> '+(phases[q.event]||t('准备中…','Preparing…'))+'</p>';
  if(['progress','checking'].includes(q.event))body+=b('pause',t('暂停','Pause'));
 }else{
  const resume=offer.remaining>0&&offer.remaining<offer.total;
  body='<p>'+(offer.remaining?t('需下载 ','Download ')+bytes30(offer.remaining):t('本地文件齐全，将重新校验。','Local files found. They will be verified.'))+' · '+(serial?t('最低可用内存 ','Minimum free RAM '):t('内存预估 ','Est. RAM '))+offer.need+' GiB · '+(serial?t('当前可用 ','Available '):t('可用预算 ','Budget '))+offer.budget+' GiB</p>'+
    (serial?'<p>'+t('每次只加载一个模型，用完即释放。每个模型的上下文为 2,048，适合短任务。切换时需要等待。','One model loads per request and unloads afterwards. Both use a 2,048-token context for short tasks. Switching takes time.')+'</p>':'')+
    '<small>'+t('点击后从 Hugging Face 获取权重和投影，校验后加载。工具和视觉测试通过才保存。','Click to fetch weights and projector from Hugging Face. Settings are saved only after file, tool and vision checks.')+'</small>'+
    '<details><summary>'+t('文件来源与许可','Sources and licensing')+'</summary><small>'+esc(offer.planner)+' · Q4_K_M<br>'+esc(offer.vision)+(serial?' · Q4_K_M + Q8_0 mmproj<br>':' · Q5_K_M + F16 mmproj<br>')+t('请遵守各模型仓库的许可条款。不会上传设备信息。','Review each repository’s terms. Device details stay on this PC.')+'</small></details>'+
    '<div class="actions32">'+b('start',offer.remaining?(resume?t('继续安装双模型','Continue setup'):t('一键下载并启用','Download & enable both')):t('校验并启用','Verify & enable'),true)+button32('step3',t('免模型试用','Try without models'))+'</div>'
 }
 node.innerHTML='<section class="quick35">'+head+body+'</section>'
}
function receivePair35(m){
 const q=quick35;
 q.event=m.event;
 q.active=!['ready','error','busy'].includes(m.event);
 q.reason=m.event==='busy'?'busy':m.reason||'';
 if(m.event==='progress')q.progress=m;
 if(!q.active)q.offer=q.progress=null;
 paintPair35();update32();enable()
}
document.addEventListener('click',e=>{
 const key=e.target.closest('[data-pair35]')?.dataset.pair35;
 if(!key)return;
 const q=quick35,offer=scanState.data?.auto35;
 if(key==='start'&&!q.active&&offer?.token&&!scanState.busy){
  Object.assign(q,{active:true,reason:'',offer,event:'checking',progress:null});
  post('pair35',{cmd:'install',token:offer.token});paintPair35();update32();enable()
 }else if(key==='pause'&&q.active){
  q.event='stopping';post('pair35',{cmd:'pause'});paintPair35()
 }else if(key==='rescan'&&!q.active){q.reason='';detect29()}
});
