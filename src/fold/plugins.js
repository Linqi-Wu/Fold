'use strict';
let hubData={packages:[],log:[],invalid:[],folder:''},hubError='',hubTab='packages';
let permissions;bind31(()=>{permissions={off:ui31('已禁用','Disabled'),review:ui31('逐次确认','Ask each time'),auto:ui31('只读自动','Auto read-only')}});
const hubJSON=v=>esc(typeof v==='string'?v:JSON.stringify(v,null,2));
const hubAttribute=(id,tool='')=>'data-pkg="'+esc(id)+'" data-tool="'+esc(tool)+'"';
function hubSend(cmd,values={}){
 if(!ready()||busy)return;
 hubError='';busy=true;phase=ui31('正在核对插件','Checking plugin');draw(true);post('mcp',{cmd,...values})
}
function pkgCard(p){
 const a=hubAttribute(p.id),status=p.changed?ui31('版本变化','Version changed'):!p.available?ui31('缺少文件','Missing files'):p.active?ui31('已启用','Enabled'):p.installed?ui31('已停用','Disabled'):ui31('待安装','Not installed');
 const actions=(!p.installed?btn('hubInstall',ui31('安装插件','Install plugin'),'primary','plus',a):
  p.active?btn('hubEnable',ui31('重新发现','Rediscover'),'','refresh',a)+btn('hubDisable',ui31('停用','Disable'),'','pause',a):
  (p.available&&!p.changed?btn('hubEnable',ui31('启用并发现','Enable and discover'),'primary','play',a):'')+btn('hubRemove',ui31('卸载','Uninstall'),'','close',a));
 return '<section class="note hubCard"><div class="row spread"><div class="row">'+tile(p.id==='numbers'?'sheet':p.id==='lines'?'file':'plug')+
  '<div class="grow"><h3>'+esc(p.title)+'</h3><small>'+esc(p.id)+'　v'+esc(p.version)+'</small></div></div>'+badge(status,p.active?'ok':p.changed?'err':'pending',true)+'</div>'+
  '<p>'+esc(p.summary)+'</p><div class="hubFacts">'+badge(p.builtin?ui31('随附插件','Bundled'):ui31('外部代码','External code'))+badge('stdio')+(p.active?badge(p.protocol):'')+'</div>'+
  (p.active?p.tools.map(t=>toolLine(p,t)).join(''):'')+
  '<div class="actionline">'+actions+btn('hubInfo',ui31('详情','Details'),'','',a)+'</div></section>'
}
function toolLine(p,t){
 const a=hubAttribute(p.id,t.name);
 return '<div class="hubTool"><div class="row spread"><b>'+esc(t.name)+'</b>'+badge(t.blocked?ui31('受限','Restricted'):permissions[t.rule],t.rule==='auto'?'activebg':'')+'</div>'+
  '<p class="small">'+esc(t.description||ui31('此工具没有说明','No description provided'))+'</p><div class="row">'+
  (!t.blocked?btn('hubPolicy',ui31('权限','Permissions'),'','shield',a):'')+
  (!t.blocked&&t.rule!=='off'?btn('hubManual',ui31('手动试用','Try manually'),'','play',a):'')+btn('hubSchema',ui31('参数','Parameters'),'','',a)+'</div></div>'
}
function hubView(){
 const d=hubData,p=d.pending,r=d.last,pkgs=d.packages;
 const count=pkgs.filter(x=>x.active).length;
 const tools=pkgs.filter(x=>x.active).flatMap(x=>x.tools).filter(t=>!t.blocked&&t.rule!=='off').length;
 const bar=title(ui31('插件中心','Plugins'),ui31('本地 MCP 服务　/　','Local MCP services /　')+count+ui31(' 个已启用插件　·　',' enabled plugins ·　')+tools+ui31(' 个可用工具',' available tools'),
  '<div class="row wrap">'+btn('hubGuide',ui31('接入说明','Setup guide'),'','book')+btn('hubFolder',ui31('插件目录','Plugin folder'),'','folder')+btn('hubScan',ui31('扫描插件','Scan plugins'),'','refresh')+'</div>');
 let review='';
 if(p||r){
  const x=p||r;
  review='<section class="note hubResult"><div class="row spread"><div class="row">'+tile(p?'shield':'check')+'<div><small>'+serviceText(x.via)+'　/　'+esc(x.id)+'</small><h3>'+esc(x.tool)+'</h3></div></div>'+
   badge(p?ui31('待确认','Awaiting confirmation'):ui31('已返回','Returned'),p?'pending':'ok',true)+ui31('</div><div class="hubValues"><div><b>本次参数</b><pre>','</div><div class="hubValues"><div><b>Arguments</b><pre>')+hubJSON(x.args)+'</pre></div>'+
   (p?ui31('<div><b>确认前请核对</b><p>仅向此插件传递左侧参数。预览五分钟内有效，批准一次只调用一次。请拒绝任何不符合预期的操作。</p></div>','<div><b>Review before confirming</b><p>Only these arguments go to this plugin. Preview expires in five minutes. Approval allows one call. Decline unexpected actions.</p></div>'):ui31('<div><b>工具返回</b><pre>','<div><b>Tool output</b><pre>')+hubJSON(r.result)+'</pre></div>')+'</div><div class="actionline">'+
   (p?btn('hubApprove',ui31('确认调用一次','Allow one call'),'primary','check')+btn('hubReject',ui31('拒绝','Decline'),'warn'):btn('hubClear',ui31('清除本次结果','Clear result'),'','close'))+'</div></section>';
 }
 const records=d.log.length?ui31('<section class="note"><h3>最近 15 条记录</h3>','<section class="note"><h3>Last 15 calls</h3>')+d.log.map(i=>'<div class="listrow"><small>'+esc(i.time.replace('T',' '))+'</small><b class="grow">'+esc(i.plugin+(i.tool?' / '+i.tool:''))+'</b>'+badge(i.status)+'</div>').join('')+'</section>':empty(ui31('尚无记录','No records'),ui31('这里仅保存工具名称、状态和时间。','Only tool name, status and time are saved here.'),'history');
 const menu='<div class="hubBar"><div class="row">'+btn('hubTab',ui31('本地插件','Local plugins'),hubTab==='packages'?'primary':'','','data-tab="packages"')+btn('hubTab',ui31('操作记录','Activity'),hubTab==='log'?'primary':'','','data-tab="log"')+'</div>'+
  (tools&&!p?btn('hubPlan',ui31('智能选择工具','Choose tool automatically'),'primary','cube'):'')+'</div>';
 return bar+(hubError?'<div role="alert" class="alert">'+esc(hubError)+'</div>':'')+
  (busy?'<div class="row deskBusy"><span class="spin"></span>'+esc(phase)+'</div>':'')+review+menu+
  (d.invalid.length?ui31('<p class="alert">未载入的目录　','<p class="alert">Unloaded folders　')+esc(d.invalid.join('、'))+'</p>':'')+
  (hubTab==='packages'?(pkgs.length?'<div class="grid2 hubGrid">'+pkgs.map(pkgCard).join('')+'</div>':empty(ui31('没有可安装的插件','No plugins to install'),ui31('将已审核的插件放入本机插件目录后扫描。','Place a reviewed plugin in the local plugin folder and scan.'),'plug')):records)+
  '<div class="row small">'+ic('shield')+ui31('扫描仅读取文件。启用后插件以当前用户身份运行，请核对代码来源。</div>','Scanning reads files only. Enabled plugins run as your Windows user. Verify the source.</div>')
}
function example(schema){
 const build=s=>s.example??s.default??s.enum?.[0]??(s.type==='array'?[build(s.items||{})]:s.type==='boolean'?false:['integer','number'].includes(s.type)?1:'');
 return JSON.stringify(Object.fromEntries(Object.entries(schema.properties||{}).map(([n,s])=>[n,build(s)])),null,2)
}
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-a^=hub]');if(!b||b.disabled||busy)return;
 const d=hubData,{a,pkg:id,tool,tab}=b.dataset,p=d.packages.find(c=>c.id===id),t=p?.tools.find(k=>k.name===tool);
 const info=p?'<div class="hubMeta"><b>'+esc(p.title)+'</b><p>'+esc(p.summary)+ui31('</p><small>本机入口</small><p>','</p><small>Local entry</small><p>')+esc(d.folder+'\\'+id+'\\server.py')+ui31('</p><small>清单与代码 SHA-256</small><p class="mono">','</p><small>Manifest and code SHA-256</small><p class="mono">')+esc(p.digest)+'</p></div>':'';
 const trust=ui31('<div class="alert">启用或重新发现会运行这份代码。它拥有当前用户的系统权限，插件调用策略不能隔离其进程。只信任你核对过的本地文件。</div>','<div class="alert">Enabling or rediscovering runs this code with your user permissions. Tool policies cannot isolate the process. Only trust local files you have reviewed.</div>');
 switch(a){
 case 'hubTab':hubTab=tab;draw();break;
 case 'hubGuide':popup(ui31('接入本地 MCP 插件','Connect local MCP plugins'),ui31('<div class="col"><b>1　准备单文件 Python 服务</b><p>按随附示例，在下方目录放入插件文件夹，其中包含 plugin.json 和独立的 server.py。不要放入密钥。仅支持标准输入输出，不自动安装依赖。</p><div class="note pre">','<div class="col"><b>1  Prepare a Python service</b><p>Use the bundled examples. Put plugin.json and a standalone server.py in a subfolder. Exclude keys. Only stdio is supported. Dependencies are not installed automatically.</p><div class="note pre">')+esc(d.folder)+ui31('</div><b>2　扫描并核对</b><p>核对代码和版本后安装。启用会启动服务，读取工具清单。外部工具默认禁用，请逐个设置为逐次确认。</p><b>3　调用工具</b><p>在任务对话里选择 MCP 工具，或在这里由助手选择。默认预览后调用。只有已授权的内置数字工具允许自动调用。</p></div>','</div><b>2  Scan and review</b><p>Check the code and version before installing. Enabling starts the service and discovers tools. External tools are disabled by default. Set individual tools to Ask each time.</p><b>3  Use a tool</b><p>Choose MCP tools in Chat or let Fold select here. Calls require preview by default. Only authorized bundled numeric tools allow automatic calls.</p></div>'));break;
 case 'hubScan':hubSend('scan');break;
 case 'hubFolder':post('openPlugins');break;
 case 'hubInfo':popup(ui31('插件详情','Plugin details'),info+(p.server?ui31('<p>服务　','<p>Service　')+esc(p.server)+'　/　'+esc(p.protocol)+'</p>':'')+trust);break;
 case 'hubInstall':case 'hubEnable':{
  const install=a==='hubInstall';
  popup(install?ui31('安装本地插件','Install local plugin'):ui31('允许启动本地服务','Allow local service to start'),info+trust+'<p class="small">'+(install?ui31('安装只登记此版本，不执行代码。','Installation registers the version without executing code.'):ui31('本次会重新发现工具并重置权限。内置工具需逐次确认，外部工具默认禁用。','Rediscovery resets permissions. Bundled tools need confirmation and external tools are disabled.'))+'</p>',install?ui31('信任并安装','Trust and install'):ui31('启用并发现工具','Enable and discover tools'),()=>hubSend(install?'install':'enable',{id,digest:p.digest,trust:true}));break}
 case 'hubDisable':hubSend('disable',{id});break;
 case 'hubRemove':popup(ui31('卸载插件','Uninstall plugin'),ui31('<p>解除「','<p>Revoke registration and permissions for “')+esc(p.title)+ui31('」的注册和授权，保留插件源文件与历史记录。</p>','”. Keep source files and history.</p>'),ui31('解除注册','Unregister'),()=>hubSend('remove',{id}));break;
 case 'hubPolicy':{
  const choices=[['off',ui31('禁用','Disable')],['review',ui31('逐次确认','Ask each time')],...(t.auto?[['auto',ui31('只读自动','Auto read-only')]]:[])].sort((x,y)=>Number(y[0]===t.rule)-Number(x[0]===t.rule));
  popup(ui31('工具权限','Tool permissions'), '<p>'+esc(p.title+' / '+tool)+'</p>'+selectField('rule',choices,ui31('调用策略','Call policy'))+ui31('<p class="small">修改后现有审批失效。','<p class="small">Changes invalidate existing approvals.')+(t.auto?ui31('只读自动只适用于通过校验的这份内置版本。','Automatic read-only applies only to this verified bundled version.'):ui31('此工具不可免确认调用。','This tool always requires confirmation.'))+'</p>',ui31('保存权限','Save permissions'),v=>hubSend('policy',{id,tool,rule:v.rule}));break}
 case 'hubSchema':popup(ui31('输入参数','Input arguments'),'<p>'+esc(tool)+'</p><pre class="mcpCode">'+hubJSON(t.schema)+'</pre>');break;
 case 'hubManual':popup(ui31('手动试用','Try manually'),'<b>'+esc(tool)+'</b><p>'+esc(t.description)+ui31('</p><label>JSON 参数<textarea name="raw" required maxlength="3300" rows="6">','</p><label>JSON arguments<textarea name="raw" required maxlength="3300" rows="6">')+esc(example(t.schema))+ui31('</textarea></label><p class="small">不要输入账户、密码或隐私信息。下一步会预览具体参数。</p>','</textarea></label><p class="small">Avoid accounts, passwords or private information. Review the arguments next.</p>'),ui31('预览参数','Preview arguments'),v=>hubSend('manual',{id,tool,raw:v.raw}));break;
 case 'hubPlan':popup(ui31('智能选择工具','Choose tool automatically'),field('goal',ui31('给出一次任务','Describe one task'),ui31('53 件，每箱 12 件，需要多少箱？','How many boxes of 12 are needed for 53 items?'),750)+ui31('<label class="row"><input type="checkbox" name="preview" checked>仅预览，暂不自动调用</label>','<label class="row"><input type="checkbox" name="preview" checked>Preview only, no automatic calls</label>'),ui31('选择工具','Choose tool'),v=>hubSend('plan',{goal:v.goal,preview:!!v.preview}));break;
 case 'hubApprove':case 'hubReject':hubSend(a==='hubApprove'?'approve':'reject',{ticket:d.pending.ticket});break;
 case 'hubClear':hubSend('clear');break;
 }
});
