'use strict';
// UI language controls only display strings. Task input, content and protocol keys stay intact.
const lang31={system:window.foldWindowsUI||(/^zh(?:-|$)/i.test(navigator.language)?'zh':'en'),choice:'auto',bindings:[]};
const english31=()=> (lang31.choice==='auto'?lang31.system:lang31.choice)==='en';
const ui31=(zh,en)=>english31()?en:zh;
function bind31(render){lang31.bindings.push(render);render()}
function picker31(){
 const option=(k,v)=>'<option value="'+k+'"'+(lang31.choice===k?' selected':'')+'>'+v+'</option>';
 return '<div class="locale31"><select id="language31" title="Language / 语言" aria-label="Language / 语言">'+
  option('auto',ui31('语言 · 跟随系统','Language · System'))+option('zh','简体中文')+option('en','English')+'</select></div>'
}
document.addEventListener('change',e=>{
 if(e.target.id==='language31'){
   const choice=e.target.value;
   if(!['auto','en','zh'].includes(choice))return;
   post('language31',{choice});
   e.target.value=lang31.choice
 }
});
function sync31(){
 document.documentElement.lang=ui31('zh-CN','en');
 document.title=ui31('折页 · 桌面助手','Fold · Desktop assistant');
 const set=(selector,attr,zh,en)=>document.querySelector(selector).setAttribute(attr,ui31(zh,en));
 set('#prompt','aria-label','输入消息或任务','Message or task');
 set('#prompt','placeholder','问点什么，或描述你想完成的任务…','Ask a question or describe a task…');
 set('#prompt','title','Enter 发送，Shift + Enter 换行','Enter to send, Shift + Enter for a new line');
 set('.filebtn','title','选择工作区文件','Choose a workspace file');
 set('.filebtn','aria-label','选择工作区文件','Choose a workspace file');
 set('#attachments57','aria-label','本次来源','Sources for this request');
 set('#mode','aria-label','任务模式','Task mode');
 set('.preview','title','只生成计划，暂不执行','Create a plan without running it');
 set('#send','title','发送','Send');
 document.querySelector('.preview').lastChild.nodeValue=ui31('仅预览计划','Preview only');
 const modes=ui31(['智能选择','任务接管','操作示教','生成工作流','自主编排','自主任务','办公汇总','普通计划','MCP 工具','本地问答'],
   ['Smart','Task handoff','Teach','Workflow','Orchestration','Autonomous','Office summary','Basic plan','MCP tools','Local chat']);
 document.querySelectorAll('#mode option').forEach((entry,i)=>entry.textContent=modes[i]);
}
function language31(m){
 if(!['en','zh'].includes(m.system)||!['auto','zh','en'].includes(m.choice))return;
 if(m.error){notify(ui31('无法读写语言偏好。','Could not read or save language preferences.'),true);return}
 const before=english31();
 lang31.choice=m.choice;lang31.system=m.system;
 if(window.foldWindowsUI)post('localeChanged31',{lang:english31()?'en':'zh'});
 if(before===english31()){nav();return}
 lang31.bindings.forEach(fn=>fn());sync31();
 const drafts=Array.from(document.querySelectorAll('#page input,#page textarea,#page select')).map(x=>[x.name,x.type,x.value,x.checked]);
 $('#quick').replaceChildren();
 if($('.hero'))$('#page').replaceChildren();
 nav();draw();
 document.querySelectorAll('#page input,#page textarea,#page select').forEach((x,i)=>{
   const d=drafts[i];
   if(d&&d[0]===x.name&&d[1]===x.type&&x.type!=='file'){x.value=d[2];x.checked=d[3]}
 })
}
sync31();

// Only system messages are looked up. User-authored content is never passed through this table.
const messages31 = new Map(Object.entries({
 '本机引擎不可用。请使用本机 API，或在新目录安装 CPU 轻量版。':'Engine unavailable. Use local APIs or install the CPU edition in a new folder.',
 '当前引擎无法确认 GPU 可用。请使用 CPU 兼容参数，或检查驱动和安装版本。':'GPU unavailable. Use the CPU preset or check drivers and edition.',
 '双模型显存预算不足。请选择节省内存或 CPU 兼容参数后重试。':'Insufficient VRAM for both roles. Try Low memory or the CPU preset.',
 '本机模型超过当前内存或提交预算。请缩短上下文，释放内存或连接本机 API。':'Insufficient RAM or Windows commit. Shorten contexts, free memory or use local APIs.',
 '请指定第一片并检查同目录所有 GGUF 分片。':'Select the first shard and check every GGUF part in that folder.',
 '无法核对模型头，请检查 GGUF 文件和版本。':'Check the GGUF header and file version.',
 '上下文超过模型声明的上限。请缩短上下文。':'Context exceeds the model limit. Choose a shorter context.',
 '请选择有效的硬件方案。':'Select a valid hardware profile.',
 '正在检查双模型能力':'Checking both models',
 '请先在「模型与资源」中配置两个模型。':'Configure both roles under Models & resources first.',
 '权重已在本机运行。请先核对占用情况，避免重复加载。':'Weights are already in use. Check running services before loading another copy.',
 '统一内存按系统内存估算，未把显存重复加到预算里。':'Unified memory counts toward system RAM only.',
 '当前可用内存不足以再加载这组模型。请释放资源后重新检测。':'Insufficient free memory for another pair. Free resources and rescan.',
 '整机内存不足，建议改用更小的量化模型或现有接口。':'Try a smaller quantization or a running service.',
 '未检测到可用的 NVIDIA 显存读数，先按 CPU 模式推荐。':'NVIDIA memory readings unavailable. Showing CPU estimates.',
 '内存包含权重、投影、上下文缓存和运行开销的估算，实际占用以加载结果为准。':'Estimates include weights, projectors, context cache and overhead. Actual use can vary.',
 '接口未声明上下文，暂填 8,192，请按实际服务核对。':'Context length not provided. Verify the 8,192 default.',
 '接口能力尚未验证。请点「检查配置」测试工具调用与图片定位。':'Use Check settings to test tool calling and image grounding.',
 '需要授权':'Authentication required','接口暂不可用':'API unavailable','未连接':'Disconnected',
 '未能唯一匹配投影文件的模型只列为规划候选。':'Models without a unique projector are available for planning only.',
 '已跳过格式异常或不可读的 GGUF 文件。':'Skipped an invalid or unreadable GGUF file.',
 '有分片缺少第一片，已跳过。':'Skipped shards missing the first part.',
 '已跳过模型中心标记为校验失败的文件。':'Skipped files that failed verification.',
 '接口不兼容，请检查模型服务。':'Incompatible API. Check the model service.',
 '本机检测未完成，请稍后重试或手动配置。':'Scan did not finish. Retry or configure manually.',
 '文件完整，SHA-256 校验通过。':'All files passed SHA-256 verification.',
 '全部文件已校验并加入本机模型。':'Files verified and added to local models.',
 '该版本已有记录，请在本机列表中继续或校验。':'Already listed. Resume or verify it under Local.',
 '可用磁盘空间不足。':'Insufficient disk space.',
 '网络连接中断或不可用，已有进度会保留。请稍后重试。':'Connection lost. Progress saved. Try again later.',
 '仓库或文件不可公开访问，请核对名称、访问权限和版本。':'Repository or file unavailable. Check the name, permissions and revision.',
 '请求过于频繁，请稍后再试。':'Too many requests. Try again later.',
 '已暂停。下载可从断点继续，校验需要重新开始。':'Paused. Downloads can resume. Verification starts over.',
 '下载中断，已保留进度。':'Download interrupted. Progress saved.',
 '无法完成操作，请检查模型目录、磁盘空间或仓库信息。':'Check the model folder, disk space or repository details.',
 '未识别到配套的视觉投影文件，请核对型号或手动配置。':'No matching projector found. Check versions or configure manually.',
 '请选择两个不同的模型。':'Select two different models.',
 '单个模型估算已超出内存预算，请选更小的量化版本。':'This model exceeds estimated memory. Select a smaller version.',
 '此模型与所选角色不匹配，请核对模型用途。':'Check whether this model supports the selected role.',
 '双模型已切换并保存。新对话将使用当前配置。':'Both roles saved. New chats will use these settings.',
 'SHA-256 校验失败，文件未通过验证。':'SHA-256 verification failed.',
 '轮换模式需要至少 8 GiB 内存及 4.5 GiB 可用内存和提交额度。请释放内存后重试。':'On-demand mode needs 8 GiB of RAM and 4.5 GiB each of free memory and commit. Free memory and try again.',
 '轮换模式仅支持指定的两款轻量模型、CPU 和 2,048 上下文。':'On-demand mode requires the selected small pair, CPU and a 2,048-token context.',
 '模型文件已变化，请重新验证。':'Model files changed. Verify again.',
 '轻量模型启动失败，请检查引擎和可用内存。':'Could not start the small model. Check the engine and available memory.',
 '双模型能力检查未通过，已保留已校验的文件。':'Model checks failed. Verified files have been kept.',
 '轮换会话已停止。':'The on-demand session has stopped.',
 '请提供有效的发布者/仓库名。':'Enter a valid owner/repository name.',
 '请输入有效的发布者/仓库名。':'Enter a valid owner/repository name.',
 '输入模型关键词或发布者/仓库名。':'Enter a model keyword or owner/repository.',
 '只支持提供固定版本与校验值的公开仓库。':'Only public repositories with revision and checksum metadata are supported.',
 '请填写本机 GGUF 文件的完整路径。':'Enter the full local GGUF path.',
 '视觉模型需要配套的投影文件。':'Vision requires a matching projector.',
 '请选择本地磁盘上的模型文件。':'Choose a model on a local drive.',
 '无法读取模型文件，请检查路径和权限。':'Unable to read model. Check path and permissions.',
 '正在核对窗口与控件':'Checking controls','正在执行跨应用组合':'Running sequence',
 '正在处理工作流':'Processing workflow','正在处理接管任务':'Processing handoff',
 '正在核对示教窗口与路径':'Checking demonstration','正在核对窗口、页面与技能版本':'Checking window, page and skill',
 '正在进行实战对照评测':'Comparing trials','正在评测真实软件':'Running benchmark','正在核对插件':'Checking plugin',
 '正在重新生成原样本并复测':'Regenerating sample and retesting',
 '规划模型':'Planner','视觉模型':'Vision model','工具调用通过':'Tool calls verified',
 '文件头和参数有效，应用时加载验证':'Header and settings valid. Loading will be tested on apply.',
 '沿用原有启动配置':'Keep current startup settings','合成图片定位通过':'Synthetic image grounding passed',
 '工具调用通过，图片定位通过':'Tool calling and grounding passed'
}));
function status31(text){
 if(!english31()||typeof text!=='string')return text;
 if(messages31.has(text))return messages31.get(text);
 for(const [suffix,translation] of [[' 未保存更改，正在恢复原配置。',' Changes not saved. Restoring previous settings.'],[' 未保存更改，请检查两个角色的设置。',' Changes not saved. Check both roles.']]){
  if(text.endsWith(suffix))return status31(text.slice(0,-suffix.length))+translation
 }
 if(/^已发现 \d+ 个模型$/.test(text))return text.match(/\d+/)[0]+' models found';
 if(/^(规划模型|视觉模型) · /.test(text))return text.split('\n').map(r=>r.split(' · ').map(x=>messages31.get(x)||x).join(' · ')).join('\n');
 return text
}

'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const esc=x=>String(x??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
let adaptData={state:'idle',library:[]},adaptPanel=false,adaptError='';
let seqData={state:'idle',library:[]},seqPanel=false,seqError='';
const recordingState=()=>[seqData.state,teachData.state].find(s=>['observing','paused'].includes(s));
let teachData={state:'idle',library:[]},teachError='';
let scheduleData={rules:[],runs:[],unread:0};
const icons={
 teach:'M8.6 9.2V5a1.8 1.8 0 1 1 3.6 0v6.6-3a1.7 1.7 0 0 1 3.4 0v3.5-1.7a1.7 1.7 0 1 1 3.4 0v3.7c0 4.7-2.5 7.1-6.2 7.1-2.1 0-3.8-.7-5.3-2.3l-4.2-4.8c-.8-1.1.3-3.1 2-2.3L8.6 14V9M4 7.3a6 6 0 0 1 2.2-5',
 flow:'M6 3.2a2.7 2.7 0 1 0 .01 0M18 15.4a2.7 2.7 0 1 0 .01 0M8.8 6H15a3 3 0 0 1 0 6H9a3 3 0 0 0 0 6h6.2',
 clock:'M5 5.7a8.9 8.9 0 1 0 3-2M12 6.7v5.6l3.8 2.1M4.5 2.3 2 4.8m17.5-2.5L22 4.8',
 benchmark:'M3.5 18V7m0 11c0 1.5 1 2.5 2.5 2.5h15M8 16v-3m5 3V9m5 7V4',
 plug:'M14 3.5h-2.5A2.5 2.5 0 0 0 9 6l-1 1H5a2 2 0 0 0-2 2v2h2a2.4 2.4 0 0 1 0 4.8H3V19a2 2 0 0 0 2 2h4v-1.6a2.6 2.6 0 0 1 5.2 0V21H18a2 2 0 0 0 2-2v-4h-1.6a2.6 2.6 0 0 1 0-5.2H20V6a2 2 0 0 0-2-2h-1',
 chat:'M5 17c-1.5-1.6-2-3.4-2-5.6C3 6.6 7.2 3 12 3s9 3.6 9 8.4-4.2 8.5-9 8.5a10 10 0 0 1-3.1-.5L4 21l1-4ZM8.5 10h7m-7 3.4h4.2',
 history:'M3.7 9a8.7 8.7 0 1 1 .2 6.5M3.5 4.7V9h4.4M12 7.5V12l3 2',
 inbox:'M15.8 4.7H18A2 2 0 0 1 20 7v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2.3h2.2M10 3h4a1.7 1.7 0 0 1 0 3.4h-4A1.7 1.7 0 1 1 10 3ZM8.3 13.5l2.5 2.5 5-5',
 cube:'M4.1 7.9 12 3l7.9 4.9v8.6L12 21l-7.9-4.5V7.9Zm.4.2 7.5 4.4 7.5-4.4M12 12.5V21',
 chip:'M8 5h8a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3ZM9 9h6v6H9ZM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 book:'M12 6.5C9.7 4.8 6.8 4.2 3 4.8v13.6c3.7-.6 6.5 0 9 1.6 2.5-1.6 5.4-2.2 9-1.6V4.8c-3.8-.6-6.7 0-9 1.7V20M6.5 9.2l2 .4m-2 3.2 2 .4',
 skill:'m5 19 9-9M3 21l3.4-.8L20.5 6c1.9-2-1.1-4.5-3-2.8L3.9 17.4 3 21ZM14.1 6.6l3.2 3.1M4 3v5M1.5 5.5h5M18 14v7m-3.5-3.5h7',
 folder:'M3 17.7V6.4c0-1.2.9-2 2.2-2H9l2.7 2.7h7.1c1.3 0 2.2 1 2.2 2.3v8.3c0 1.3-.9 2.2-2.2 2.2H5.2C3.9 19.9 3 19 3 17.7Zm0-7.3h18',
 help:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9.4 9.3a2.7 2.7 0 1 1 4.2 2.3c-1.2.8-1.6 1.2-1.6 2.3M12 17v.1',
 shield:'m12 3 7.5 3v4.5c0 5.1-2.8 8.4-7.5 10.5-4.7-2.1-7.5-5.4-7.5-10.5V6L12 3Zm-3.1 9 2.1 2 4.2-4.1',
 panel:'M5.5 4h13A2.5 2.5 0 0 1 21 6.5v11a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5v-11A2.5 2.5 0 0 1 5.5 4ZM9 4v16',
 screen:'M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM12 17v3m-4 0h8',
 join:'M14.5 9.5h3a3.8 3.8 0 0 0 0-7.5h-4A3.8 3.8 0 0 0 10 6v3m-.5 5.5h-3a3.8 3.8 0 0 0 0 7.5h4a3.8 3.8 0 0 0 3.5-4v-3M8 16 16 8',
 plus:'M5 12h14M12 5v14',arrow:'M4 12h16m-6-6 6 6-6 6',link:'M6 18 18 6M7 6h11v11',
 up:'M12 19V5m-6 6 6-6 6 6',close:'m5 5 14 14M5 19 19 5',check:'m4 12 5 5L20 6',
 file:'M7 3h7l5 5v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm6 0v6h6M8.5 12h7m-7 4h5',
 sheet:'M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM3 9h18M3 14h18M9.5 9v11',
 scan:'M3 8V6q0-3 3-3h2m8 0h2q3 0 3 3v2m0 8v2q0 3-3 3h-2M8 21H6q-3 0-3-3v-2M7 9h10M7 12h10M7 15h6',
 holo:'M2 12c6-10 14-10 20 0-6 10-14 10-20 0Zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 pulse:'M2 12h5l3-8 4 16 3-8h5',clip:'M20 10.5 11.5 19a5.3 5.3 0 1 1-7.4-7.5L14 2a3.4 3.4 0 1 1 4.8 4.9L9 16.5a1.5 1.5 0 0 1-2.1-2.1L15 6.5',
 pause:'M8 5v14m8-14v14',play:'M6 3v18l15-9Z',refresh:'M20 10a8.3 8.3 0 0 0-15.7-1M20 5.5V10h-4.5M4 14a8.3 8.3 0 0 0 15.7 1M4 18.5V14h4.5',
 search:'M17 10.5a6.8 6.8 0 1 1-13.6 0 6.8 6.8 0 1 1 13.6 0Zm-2 5L20.5 21',
 compose:'M12 4H6.8A2.8 2.8 0 0 0 4 6.8v10.4A2.8 2.8 0 0 0 6.8 20h10.4a2.8 2.8 0 0 0 2.8-2.8V12M10 14l.5-3L18 3.5a1.8 1.8 0 0 1 2.5 2.6L13 13.5l-3 .5Z',
 rescue:'M9 18a7 7 0 0 1-.8-11H5m3.2 0V3M15 6a7 7 0 0 1 .8 11H19m-3.2 0v4M10 12h4m-2-2v4',
 q:'M4 6Q4 4 6 4h12q2 0 2 2v9q0 2-2 2h-6l-6 4v-4q-2 0-2-2Z'
};
const ic=n=>'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[n]+'"/></svg>';
const logo='<svg class="logo" viewBox="0 0 64 64" fill="currentColor" aria-hidden="true">'+Array.from({length:8},(_,i)=>'<path transform="rotate('+i*45+' 32 32)" d="M33 26Q30 18 22 8Q26 4 36 2L36 21Q36 25 33 26Z"/>').join('')+'</svg>';
// Translate only system-generated labels. User text, filenames and execution records are unchanged.
const serviceLabel=value=>String(value??'').replace(/\bqwen(?:4(?:-35b-a3b)?)?(?![\w.])/gi,ui31('规划模型','Planner')).replace(/\bholo(?:3\.1(?:-4b)?)?(?![\w.])/gi,ui31('视觉模型','Vision model'));
const serviceText=value=>esc(status31(serviceLabel(value)));
const post=(action,data={})=>{
 if(action!=='compareFiles84'&&action!=='checkFormat87'&&typeof revoke87==='function')revoke87();
 // Match the host's invalidation on changes of operation, including those
 // initiated outside the conversation (model selection, observation, etc.).
 if(agreementEdit?.error&&['ask','select','models27','pair35','reconnect','approve','reject','reset',
    'pipeline','watch45','clarify','pause','resume','step','cancel'].includes(action))clearAgreement();
 if(retry71&&['models27','pair35','reconnect','approve','reject','reset','pipeline','watch45'].includes(action)){
  retry71=null;enable()
 }
 return window.chrome.webview.postMessage(JSON.stringify({action,...data}))
};
const btn=(a,t,k='',icon='',extra='')=>'<button class="btn '+k+'" data-a="'+a+'" '+extra+'>'+(icon?ic(icon):'')+esc(t)+'</button>';
const tile=(icon,cls='')=>'<span class="tile '+cls+'">'+ic(icon)+'</span>';
const dot='<i class="dot"></i>';
icons.agents91='M3 10V6a2 2 0 0 1 2-2h4v6H3Zm12 0V4h4a2 2 0 0 1 2 2v4h-6ZM3 14h6v6H5a2 2 0 0 1-2-2v-4Zm12 0h6v4a2 2 0 0 1-2 2h-4v-6Z';
const badge=(t,style='',show=false)=>'<span class="badge '+style+'">'+(show?dot:'')+esc(t)+'</span>';
const empty=(title,desc,i)=>'<div class="empty">'+tile(i)+'<b>'+esc(title)+'</b>'+esc(desc)+'</div>';
let pages;bind31(()=>{pages={chat:[ui31('任务对话','Chat'),'chat'],desk:[ui31('桌面操作','Desktop'),'screen'],teach:[ui31('操作示教','Teach'),'teach'],pipe:[ui31('跨应用组合','App sequences'),'join'],studio:[ui31('工作流','Workflows'),'flow'],schedule:[ui31('任务调度','Schedules'),'clock'],history:[ui31('任务记录','History'),'history'],approve:[ui31('人工审批','Approvals'),'inbox'],models:[ui31('模型与资源','Models & resources'),'chip'],memory:[ui31('记忆与偏好','Memory'),'book'],skills:[ui31('我的技能','Skills'),'skill'],plugins:[ui31('插件中心','Plugins'),'plug'],bench:[ui31('能力评测','Benchmarks'),'benchmark'],rescue:[ui31('诊断与恢复','Recovery'),'rescue']}});
let labels;bind31(()=>{labels={planned:ui31('已规划','Planned'),paused:ui31('已暂停','Paused'),running:ui31('执行中','Running'),done:ui31('已完成','Completed'),failed:ui31('待处理','Pending'),cancelled:ui31('已取消','Canceled'),pending:ui31('待审批','Needs approval'),approved:ui31('已批准','Approved'),rejected:ui31('已拒绝','Declined')}});
const tone={pending:'pending',done:'ok',approved:'ok',failed:'err',running:'activebg',rejected:'err',planned:'activebg'};
let store={jobs:[],files:[],facts:[],options:{},prefs:{},skills:[],hints:[],suggestions:[]};
let page='chat',selected=0,detail=null,phase='',busy=false,filter='all',messages=[],toastTimer,taskFilter='',traceOpen=false;
let stats={status:'starting',visual:false},series=[],template='',dialogKey='';
const status=j=>j.review==='pending'||j.review==='rejected'?j.review:j.state;
const pending=()=>store.jobs.filter(j=>j.review==='pending').concat(store.samples||[]);
const tag=j=>badge(labels[status(j)],tone[status(j)]||'');
// Lists and chat links only use fixed labels. Keep the reason and any
// clarification ticket in the selected task, never in the conversation.
function taskGuidance(j,full=false){
 if(!j||status(j)!==j.state)return '';
 const t=ui31;
 if(j.state==='paused'){
  switch(j.guidance){
   case 'clarify':return full?t('请在当前任务中补充条件。','Clarify within this task.'):
    t('需要补充条件 · 查看详情','Clarification needed · View details');
   case 'recheck':return full?t('请核对材料和要求，重新发起任务。','Check the sources and instructions, then start a new task.'):
    t('需要重新发起 · 查看原因','New task needed · View reason');
   case 'paused':return full?t('核对已完成的步骤后，可继续执行或单步执行。','Check the completed steps, then resume or run one step.'):
    t('可继续执行 · 查看进度','Ready to resume · View progress')
  }
 }
 if(j.state==='failed'){
  if(j.guidance==='verify'&&j.review==='approved')return full?
   t('批准后执行失败，交付尚未核实。请先检查目标文件，再决定是否重试。','Execution failed after approval. Check the destination file before retrying.'):
   t('交付未核实 · 查看原因','Delivery unconfirmed · View reason');
  if(j.guidance==='failed')return full?t('请核对失败原因，再决定是否重试。','Review the cause before retrying.'):
   t('执行失败 · 查看原因','Task failed · View reason')
 }
 return ''
}
function jobStamp(j){
 const hint=taskGuidance(j);
 return '<small>#'+j.id+'　'+esc(j.modified.replace('T',' '))+(hint?' · '+esc(hint):'')+'</small>'
}
const ready=()=>stats.status==='ready';
const clip=s=>'<div class="clip" title="'+esc(s)+'">'+esc(s)+'</div>';
function notify(text,error=false){
 const t=$('#toast');t.textContent=status31(text);t.className='show'+(error?' problem':'');clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.className='',error?6500:3800)
}

let resourceOpen=false,quietWork=true;
bind31(()=>{pages.agents=[ui31('智能体中心','Agent center'),'agents91']});
bind31(()=>{pages.permissions=[ui31('权限中心','Permissions'),'shield']});
bind31(()=>{pages.sharing=[ui31('共享记忆','Shared memory'),'share94']});
bind31(()=>{pages.collab=[ui31('协作台','Collaboration'),'collab95']});
bind31(()=>{pages.project=[ui31('代码协作','Code changes'),'code96']});
icons.code96='M8 6l-6 6 6 6m8-12 6 6-6 6M14 3l-4 18';
icons.collab95='M4 7h15m-4-4 4 4-4 4M20 17H5m4 4-4-4 4-4';
icons.share94='M4 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6m14-7a3 3 0 1 0 0 6 3 3 0 0 0 0-6m0 14a3 3 0 1 0 0 6 3 3 0 0 0 0-6M7 11l8-5M7 13l8 5';
let stopped92=false;
icons.layers93='M4 7h5m5 0h6M4 17h10m5 0h1M14 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M19 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0';
icons.stop92='M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9 9h6v6H9Z';
let sections;bind31(()=>{sections=[[ui31('工作台','Workspace'),['chat','agents','collab','project','permissions','sharing','desk','teach','pipe','studio','schedule']], [ui31('资料与工具','Library & tools'),['history','approve','memory','skills','plugins']], [ui31('系统','System'),['models','bench','rescue']]]});
const mini=(a,t,i)=>'<button type="button" class="mini" title="'+t+'" aria-label="'+t+'" data-a="'+a+'">'+ic(i)+'</button>';
function nav(){
 const pendingCount=pending().length,scroll=$('.navScroll')?.scrollTop||0;
 function item(k){
  const [t,icon]=pages[k];
  const count=k==='approve'?pendingCount:k==='teach'&&recordingState()?(recordingState()==='paused'?'Ⅱ':'●'):k==='schedule'?scheduleData.unread:0;
  return '<button data-a="page" data-key="'+k+'" title="'+t+'" aria-label="'+t+'" '+(k===page?'aria-current="page" class="active"':'')+'>'+ic(icon)+'<span>'+t+'</span>'+(count?'<em>'+count+'</em>':'')+'</button>'
 }
 const side=$('#side'),fold=$('#shell').classList.contains('fold');
 side.innerHTML='<div class="brand"><div class="identity">'+logo+ui31('<span>折页</span></div>','<span>Fold</span></div>')+mini('search',ui31('查找页面和任务 · Ctrl + K','Search pages and tasks · Ctrl + K'),'search')+mini('fold',fold?ui31('展开侧栏','Expand sidebar'):ui31('折叠侧栏','Collapse sidebar'),'panel')+'</div>'+
  startControls47(ui31('<button class="new" title="新对话" aria-label="新对话" data-a="new">','<button class="new" title="New chat" aria-label="New chat" data-a="new">')+ic('compose')+ui31('<span>新对话</span></button>','<span>New chat</span></button>'))+
  '<div class="navScroll">'+recentChats47()+'<nav class="nav">'+sections.map(([name,keys])=>'<section><div class="sideLabel">'+name+'</div>'+keys.map(item).join('')+'</section>').join('')+'</nav>'+
  (store.jobs.length?ui31('<div class="recent"><div class="sideLabel">最近任务</div>','<div class="recent"><div class="sideLabel">Recent tasks</div>')+store.jobs.slice(0,5).map(j=>'<button data-a="open" data-id="'+j.id+'">'+clip(j.goal)+'</button>').join('')+'</div>':'')+'</div>'+
  ui31('<div class="sidebottom">'+picker31()+'<button data-a="folder" title="工作区" aria-label="工作区">','<div class="sidebottom">'+picker31()+'<button data-a="folder" title="Workspace" aria-label="Workspace">')+ic('folder')+ui31('<span>工作区</span>','<span>Workspace</span>')+ic('link')+'</button></div>';
 $('.navScroll').scrollTop=scroll;
 header()
}
function header(){
 const loading=({planner:ui31('加载规划模型','Loading planner'),vision:ui31('加载视觉模型','Loading vision model')})[stats.startup]||ui31('正在连接','Connecting');
 const statusText=({setup:ui31('等待配置','Setup required'),ready:stats.serial?ui31('轮换就绪','On demand'):stats.visual?ui31('双模型就绪','Both models ready'):ui31('规划模型就绪','Planner ready'),offline:ui31('连接失败','Connection failed'),lost:ui31('连接中断','Disconnected'),starting:loading})[stats.status]||ui31('正在连接','Connecting');
 const left=(selected&&page==='chat'?ui31('<span class="muted">/　任务 #','<span class="muted">/ Task #')+selected+'</span>':'');
 const badgeText='<span class="dot"></span>'+statusText;
 const meterBtn=page==='chat'?'<button data-a="resources" class="localStatus" aria-expanded="'+resourceOpen+ui31('" title="查看模型和资源">','" title="View models and resources">')+badgeText+ic('pulse')+'</button>':'<span class="localStatus">'+badgeText+'</span>';
 const hint=quietWork?ui31('保持界面可见，自动操作不切换前台。点击切回普通模式','Keep Fold visible without switching focus. Click to exit background mode.'):ui31('点击开启纯后台，避免自动操作干扰前台窗口','Run in the background without taking focus.');
 const quietBtn='<button class="quietMode" data-a="quiet" aria-pressed="'+quietWork+'" title="'+hint+'">'+ic('shield')+ui31('纯后台<span aria-hidden="true"></span></button>','Background<span aria-hidden="true"></span></button>');
 const emergency=stopped92?btn('page',ui31('已停止','Stopped'),'locked92','stop92','data-key="permissions"'):mini('halt92',ui31('紧急停止并清空跨助手权限','Stop tasks and clear all agent rules'),'stop92');
 const markup='<h3>'+heading47()+'</h3>'+left+'<div class="right row">'+buttons47()+emergency+quietBtn+meterBtn+
   (stats.status==='setup'?(page==='models'?'':btn('configureModels',ui31('配置模型','Configure'))):!ready()&&stats.status!=='starting'?btn('reconnect',ui31('重连','Reconnect')):'')+mini('refresh',ui31('刷新','Refresh'),'refresh')+mini('help',ui31('使用帮助','Help'),'help')+'</div>';
 if($('#header').innerHTML!==markup)$('#header').innerHTML=markup
}
let demos;bind31(()=>{demos=[['sheet',ui31('汇总表格','Summarize sheets'),'sum'],['file',ui31('总结文档','Summarize a document'),'summary'],['scan',ui31('摘录原文','Extract lines'),'extract']]});
function home(){
 if(firstModel70?.local70===true)return '<div class="hero" data-local70="1">'+logo+'<h1>'+ui31('想原样保存哪段文字？','What text would you like to save?')+'</h1></div>';
 return '<div class="hero">'+logo+ui31('<h1>今天想完成什么？</h1></div>','<h1>What would you like to do?</h1></div>')
}
function quickStarts(){
 return demos.map(([i,t,k])=>'<button data-a="demo" data-key="'+k+'">'+ic(i)+t+'</button>').join('')+
 '<button data-a="guide">'+ic('chat')+ui31('边聊边定</button>','Plan together</button>')
}
function lookup(query=''){
 const needle=query.trim().toLocaleLowerCase();
 const matches=v=>v.toLocaleLowerCase().includes(needle);
 const links=Object.entries(pages).filter(([,v])=>matches(v[0])).map(([k,[t,i]])=>'<button data-a="page" data-key="'+k+'">'+ic(i)+t+'</button>');
 const jobs=store.jobs.filter(j=>matches(j.goal)||String(j.id)===needle).slice(0,25).map(j=>'<button data-a="open" data-id="'+j.id+'">'+ic('history')+clip(j.goal)+tag(j)+'</button>');
 return (jobs.length?ui31('<small>任务记录</small>','<small>History</small>')+jobs.join(''):'')+(links.length?ui31('<small>页面</small>','<small>Pages</small>')+links.join(''):'')||ui31('<p class="small">没有找到匹配的页面或任务</p>','<p class="small">No matching pages or tasks</p>')
}
function findPage(){
 popup(ui31('查找','Search'),ui31('<div class="finder"><input id="lookup" type="search" aria-label="查找页面或任务" placeholder="页面名称、任务编号或关键词" autocomplete="off"><div id="hits">','<div class="finder"><input id="lookup" type="search" aria-label="Find a page or task" placeholder="Page, task number or keyword" autocomplete="off"><div id="hits">')+lookup()+'</div></div>');
 const input=$('#lookup');input.focus();
 input.oninput=()=>$('#hits').innerHTML=lookup(input.value);
 input.onkeydown=e=>{if(e.isComposing)return;
  if(e.key==='Enter')$('#hits button')?.click();
  if(e.key==='ArrowDown'){e.preventDefault();$('#hits button')?.focus()}
 };
 $('#hits').onkeydown=e=>{
  const row=e.target.closest('button');if(!row||!['ArrowDown','ArrowUp'].includes(e.key))return;
  e.preventDefault();const rows=$$('#hits button'),i=rows.indexOf(row)+(e.key==='ArrowUp'?-1:1);
  (rows[i]||input).focus()
 }
}
document.addEventListener('keydown',e=>{
 if(e.isComposing||$('#popup').open)return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();findPage()}
 if(e.key==='Escape'&&page==='chat'&&view47.tab){toggle47('');return}
 if(e.key==='Escape'&&page==='chat'&&resourceOpen){resourceOpen=false;draw();header()}
});
function meter(name,val,pct,color){
 return '<div class="meter"><div class="row spread">'+esc(name)+'<b>'+esc(val)+'</b></div><div class="track"><i style="--bar:'+color+';width:'+Math.max(0,Math.min(100,pct||0))+'%"></i></div></div>'
}
const gib=m=>m==null?'—':(m/1024).toFixed(1)+' GB';
const pct=n=>n==null?'—':Math.round(n)+'%';
const ctx=n=>n?Number(n).toLocaleString('en-US'):ui31('读取中','Reading');
function modelRow(q){
 const active=q?ready()||stats.startup==='vision':stats.visual;
 const inactive=q?(stats.status==='starting'?ui31('连接中','Connecting'):ui31('离线','Offline')):stats.startup==='vision'?ui31('加载中','Loading'):stats.warning?ui31('加载失败','Load failed'):ready()?ui31('已释放','Unloaded'):ui31('等待启动','Waiting to start');
 return '<div class="model">'+tile(q?'cube':'holo',q?'vip':'')+'<div class="grow"><b>'+(q?ui31('规划模型','Planner'):ui31('视觉模型','Vision model'))+'</b><small>'+(q?ui31('理解需求与规划步骤','Understand tasks and plan steps'):ui31('定位与核对界面','Locate and verify controls'))+'</small></div>'+badge(active?(stats.serial?ui31('按需加载','On demand'):ui31('运行中','Running')):inactive,active?'ok':'',true)+'</div>'
}
function device(){
 const g=stats.gpu,r=stats.ram;
 return meter('CPU',pct(stats.cpu),stats.cpu,'#848484')+meter(ui31('内存','RAM'),r?gib(r.used)+' / '+gib(r.total):'—',r?.pct,'#8c8c8c')+
 meter('GPU',pct(g?.pct),g?.pct,'#7d7d7d')+meter(ui31('显存','VRAM'),g?gib(g.used)+' / '+gib(g.total):'—',g?100*g.used/g.total:0,'#a2a2a2')
}
function monitor(){
 const d=detail,show=page==='chat'&&selected&&d&&d.id===selected;
 $('#monitor').innerHTML=ui31('<h3>运行状态<button class="tiny right" data-a="page" data-key="models">详情 ','<h3>Status<button class="tiny right" data-a="page" data-key="models">Details ')+ic('arrow')+'</button></h3>'+modelRow(true)+modelRow(false)+
 ui31('<div class="section"><h3>设备资源<span class="right small row">','<div class="section"><h3>System resources<span class="right small row">')+(stats.ram?ui31('<span class="dot teal"></span> 实时','<span class="dot teal"></span> Live'):ui31('读取中','Reading'))+'</span></h3>'+device()+'<div class="device">'+ic('chip')+clip(stats.gpu?.name?.replace(/\s*\(.*/,'')||ui31('正在读取设备','Checking hardware'))+'</div></div>'+
 (show?ui31('<div class="section"><h3>任务进度','<div class="section"><h3>Task progress')+tag(d)+'</h3>'+meter(ui31('步骤已核验','steps verified'),d.count+' / '+d.steps.length,d.count/d.steps.length*100,'#828282')+'<p class="small">'+serviceText(d.log.at(-1)||ui31('等待执行','Waiting to run'))+'</p></div>':
 ui31('<div class="section"><h3>工作区<button class="tiny right" data-a="folder">查看 ','<div class="section"><h3>Workspace<button class="tiny right" data-a="folder">View ')+ic('arrow')+'</button></h3><button class="row" data-a="folder">'+tile('folder','blue')+'<div style="text-align:left"><b>Workspace</b><div class="small">'+store.files.filter(x=>!x.endsWith('/')).length+ui31(' 个可选文件</div></div></button></div>',' available files</div></div></button></div>'))
}
function chart(key,color){
 let data=series.map(s=>s[key]).filter(x=>x!=null);
 if(data.length<2)return '<div class="spark"></div>';
 const path=data.map((v,i)=>((i+30-data.length)*310/29).toFixed(1)+','+(84-v*.81).toFixed(2)).join(' ');
 return '<svg viewBox="0 0 310 88" preserveAspectRatio="none" class="spark"><polyline points="'+path+'" fill="none" stroke-width="2.4" stroke-linejoin="round" stroke="'+color+'"/></svg>'
}
function models(){
 const api=modelInfo.config.vision.mode==='api',serial=modelInfo.config.serial;
 return '<div class="grid2">'+[true,false].map(q=>'<div class="note">'+modelRow(q)+modelSummary(q)+
 ui31('<div class="listrow spread">上下文 <b>','<div class="listrow spread">Context <b>')+ctx(q?stats.nctx:stats.hctx)+ui31('</b></div><div class="listrow spread">进程工作集 <b>','</b></div><div class="listrow spread">Working set <b>')+gib(q?stats.rss?.q:stats.rss?.h)+'</b></div>'+
 (q?ui31('<div class="listrow spread">推理服务 ','<div class="listrow spread">Inference ')+badge(serial?ui31('用完即释放','Unload after use'):stats.owned==null?ui31('本地服务','Local service'):stats.owned?ui31('随折页退出','Stops with Fold'):ui31('复用已有服务','Existing service'))+'</div>':ui31('<div class="listrow spread">本次请求 ','<div class="listrow spread">Requests ')+(stats.calls||0)+ui31(' 次',' calls')+(serial?'':btn('vision',api?(stats.visual?ui31('断开视觉接口','Disconnect vision'):ui31('连接视觉接口','Connect vision')):(stats.visual?ui31('释放视觉模型','Unload vision model'):ui31('加载视觉模型','Loading vision model')),stats.visual?'':'primary'))+'</div>')+'</div>').join('')+'</div><div class="space"></div>'+
 '<div class="grid2">'+[['cpu','CPU',stats.cpu,'#848484'],['ram',ui31('系统内存','System memory'),stats.ram?.pct,'#7f7f7f'],['gpu','GPU',stats.gpu?.pct,'#7c7c7c'],['vram',ui31('显存','VRAM'),stats.gpu?100*stats.gpu.used/stats.gpu.total:null,'#a0a0a0']].map(([k,t,p,c])=>'<div class="note"><div class="row spread">'+t+'<span class="big">'+pct(p)+'</span></div>'+chart(k,c)+'</div>').join('')+'</div><div class="space"></div><div class="note">'+device()+'<p class="small">'+esc(stats.gpu?.name||ui31('显卡数据不可用','GPU data unavailable'))+ui31('　·　整机读数，含其他程序。工作集是进程驻留内存。折线保留最近 30 次采样。</p></div>','　· System readings include other apps. Working set shows resident memory. Charts show the last 30 samples.</p></div>')
}
const title=(t,d,extra='')=>'<div class="pageTitle"><div><h1>'+t+'</h1><p>'+d+'</p></div>'+extra+'</div>';
function records(review=false){
 let items=store.jobs.filter(j=>!review||j.review);
 const choices=review?{all:ui31('全部','All'),pending:ui31('待审批','Needs approval'),approved:ui31('已批准','Approved'),rejected:ui31('已拒绝','Declined')}:{all:ui31('全部','All'),planned:ui31('已规划','Planned'),running:ui31('执行中','Running'),paused:ui31('已暂停','Paused'),failed:ui31('待处理','Pending'),done:ui31('已完成','Completed')};
 const selectedItems=items.filter(j=>filter==='all'||(review?j.review:j.state)===filter);
 if(review)choices.samples=ui31('示教样本 (','Demonstrations (')+(store.samples||[]).length+')';
 return title(review?ui31('人工审批','Approvals'):ui31('任务记录','History'),review?ui31('核对本次文件范围，批准后才允许新建。示教样本单独审核。','Check file access before approving creation. Demonstrations have a separate review.'):ui31('查看计划、执行轨迹和保存结果。','View plans, execution history and saved results.'))+
 '<div class="pillrow">'+Object.entries(choices).map(([v,t])=>'<button data-a="filter" data-key="'+v+'" class="'+(filter===v?'chosen':'')+'">'+t+'</button>').join('')+'</div>'+
 (filter==='samples'?(store.samples?.length?'<section class="col">'+store.samples.map(s=>'<button class="job" data-a="sample" data-id="'+s.id+'">'+tile('book','purple')+ui31('<b>示教样本 #','<b>Demonstration #')+s.id+'</b><span class="right small">'+esc(s.stamp)+'</span>'+ic('arrow')+'</button>').join('')+'</section>':empty(ui31('暂无待审核样本','No samples to review'),ui31('只有明确示教并通过自动质检的样本才会进入审核。','Only explicitly taught samples that pass automatic checks appear here.'),'book')):
 selectedItems.length?'<section class="col">'+selectedItems.map(j=>'<button class="job" data-a="open" data-id="'+j.id+'">'+tile(review?'inbox':'file',j.state==='done'?'':'blue')+
 '<div class="grow">'+clip(j.goal)+jobStamp(j)+'</div>'+(review?badge(labels[j.review],tone[j.review]):tag(j))+ic('arrow')+'</button>').join('')+'</section>':empty(review?ui31('没有符合条件的审批','No matching approvals'):ui31('暂无相关任务','No matching tasks'),review?ui31('涉及新建文件的计划会出现在这里。','Plans that create files will appear here.'):ui31('从任务对话发起一个本地文件任务。','Start a local file task in Chat.'),review?'inbox':'history'))
}
function verification55(v,info=delivery66(v)){
 if(!v||info.blocked77||info.blocked78)return '';
 const labels={
   lines:ui31('行数','Lines'),characters:ui31('字数','Characters'),line_characters:ui31('每行字数','Characters per line'),
   data_rows:ui31('数据行','Data rows'),sheet_rows:ui31('含表头行数','Rows including header'),
   contains:ui31('必须包含','Include'),excludes:ui31('不能包含','Exclude'),headers:ui31('列顺序','Column order'),
   unique:ui31('去重','Unique rows'),order:ui31('排序','Sort'),no_blank_lines:ui31('无空行','No blank lines')
 };
 const notes=(Array.isArray(v.checks)?v.checks:[]).map(c=>{
   let value=c.value??'';
   if(c.columns)value=c.columns;
   if(c.by)value=c.by.map(([k,d])=>k+(d==='desc'?' ↓':' ↑'));
   return (labels[c.kind]||'')+({min:' ≥ ',max:' ≤ ',eq:' = '}[c.op]||' ')+(Array.isArray(value)?value.join(' · '):value)
 });
 const spec=v.lookup58,{ordinary,compare,byField,columnsOK,verified,report}=info;
 // A verified comparison may still report a mismatch. Its verdict belongs
 // in the actual answer, never in the plan or inferred from other checks.
 if(info.retained76)notes.unshift(ui31('本次报告来源 · ','Report sources · ')+info.retained76.join(' ｜ '));
 if(info.named78)notes.unshift(ui31('原选择顺序 · ','Original selection · ')+info.named78.names.join(' ｜ '));
 if(info.origin67)notes.unshift(info.origin67);
 if(report)notes.unshift(report);
 if(ordinary&&!report){
   if(v.fields)notes.push(ui31('已核对原文对应字段','Source fields matched')+' × '+v.fields);
   if(v.revised)notes.push(ui31('已重新起草并复核一次','Revised and checked once'));
   if(v.route==='projection55')notes.push(ui31('已按列名计算并复核','Calculated from named columns'));
 }
 if(!report&&v.reuse59)notes.push(ui31('只读复查 · 来源沿用任务 #','Read-only recheck · Sources from task #')+v.reuse59.job);
 if(compare){
   notes.push(ui31('逐字比较原文值，区分大小写，保留前导零。','Compare the original text exactly, including case and leading zeros.'));
   notes.push(ui31('不判断语义或数值是否等价，也不换算单位。','The comparison ignores meaning and numeric equivalence. Units are not converted.'));
   if(!info.table77)notes.push(ui31('首行显示“一致”或“不一致”，随后逐行列出每份文件和原值。','The first line shows “Match” or “Mismatch”. Each following line lists a file and its original value.'));
 }else if(byField){
   if(!info.table77)notes.push(ui31('首行按提问顺序逐项显示“一致”或“不一致”，随后每份文件一行。','The first line shows “Match” or “Mismatch” for each field in the requested order. One row per file follows.'));
   notes.push(ui31('只去除原值首尾空白，区分大小写、前导零和内部空白。','Only outer whitespace is trimmed. Case, leading zeros and internal spaces matter.'));
 }
 if(info.table77){
   notes.push(info.table77.layout,info.table77.header)
 }else if(columnsOK){
   const columns=(compare||byField||spec.filename||v.reuse59?.filename)?[ui31('文件名','File name'),...spec.columns]:spec.columns;
   const label=report?ui31('报告列顺序','Report columns'):ui31('只读列顺序','Read-only columns');
   notes.push(label+' · '+columns.join(' ｜ '));
   if(!report&&verified)notes.push(ui31('已逐份核对，原文行号见「来源」','Each row checked. See Sources for line numbers.')+' × '+spec.files);
 }
 if(!notes.length)return '';
 return '<div class="note pre"><b>'+ui31('交付检查','Delivery checks')+'</b><br>'+notes.map(t=>esc(t)).join('<br>')+'</div>'
}
function delivery66(v,j){
 const spec=v?.lookup58,off=flag=>flag===undefined||flag===false;
 const ordinary=off(spec?.compare64)&&off(spec?.compare65);
 const compare=spec?.compare64===true&&off(spec.compare65);
 const byField=spec?.compare65===true&&off(spec.compare64);
 const columnsOK=Array.isArray(spec?.columns)&&spec.columns.length>0&&spec.columns.every(c=>typeof c==='string'&&c.trim());
 const count=columnsOK?spec.columns.length:0;
 const exact=count>0&&spec.columns.every(c=>c.trim()===c&&/^[A-Za-z\u3400-\u9fff][\p{L}\p{N}_ -]{0,39}$/u.test(c))&&
   new Set(spec.columns.map(c=>c.normalize('NFKC').toLowerCase())).size===count;
 const valid=columnsOK&&Number.isSafeInteger(spec.files)&&spec.files>=1&&spec.files<=6&&
   (ordinary||(spec.filename===true&&spec.files>=2&&exact&&((compare&&count===1)||(byField&&count>=2&&count<=6))));
 const verified=valid&&spec.verified===true;
 const info={ordinary,compare,byField,columnsOK,verified};
 const marked=Array.isArray(j?.sources)&&j.sources.some(s=>s?.project56&&
  (Object.hasOwn(s.project56,'table77')||s.project56.outputRow===s.project56.row+2));
 if(marked&&!spec?.report66)return {...info,verified:false,blocked77:true};
 if(!spec||!Object.hasOwn(spec,'report66'))return info;
 // Source checks alone cannot certify a saved file. Require a read-back
 // receipt and, on the task card, an approved, completed write to this name.
 const r=spec.report66,t=ui31,target=typeof r?.target==='string'?r.target:'';
 // The host identifies the previous comparison. This label is never sent
 // as part of a new request or used as approval for creating the report.
 const from=r?.fromJob67,linked=r&&Object.hasOwn(r,'fromJob67');
 const validLink=!linked||(Number.isSafeInteger(from)&&from>0&&from!==j?.id);
 const named=target.trim()===target&&/^[\p{L}\p{N}_ ()（）-]{1,64}\.(txt|md)$/iu.test(target)&&
   !/^(con|prn|aux|nul|lpt\d|com\d) *\./i.test(target.normalize('NFKC'));
 const writes=Array.isArray(j?.steps)?j.steps.filter(s=>s?.op==='create'):[];
 const bound=!j||(writes?.length===1&&writes[0].path===target);
 const name=target?t('「'+target+'」','“'+target+'”'):'';
 const stopped=j&&(j.review==='rejected'||['failed','cancelled'].includes(j.state)||
  (j.state==='paused'&&j.review!=='pending'));
 const state=stopped?'stopped':r?.state;
 let report=t('报告交付未核实','Report delivery unconfirmed')+(name?' · '+name:'');
 let saved=false;
 const validReport=valid&&!ordinary&&named&&bound&&!v.reuse59&&validLink;
 const reused=r&&Object.hasOwn(r,'reuse76');
 if(marked||(r&&Object.hasOwn(r,'table77'))){
  const table=validReport&&!linked&&!reused&&r.table77===true&&selectedReport77(spec,j);
  if(!table)return {...info,verified:false,report,saved:false,validReport:false,blocked77:true};
  info.table77=table
 }
 if(r&&Object.hasOwn(r,'named78')){
  const plan=validReport&&!linked&&!reused&&r.named78===true&&
    (info.table77||selectedReport77(spec,j))&&namedTurns78(j,target);
  if(!plan)return {...info,verified:false,report,saved:false,validReport:false,blocked78:true};
  info.named78={names:info.table77?.names||selectedNames77(j.goal)};
  info.origin67=state==='approval'||state==='preview'?
   t('已补充报告文件名。请核对原件和文件名，批准后才会新建。','Report name supplied. Check the sources and filename before approving creation.'):
   t('报告文件名由下一条回复提供。','The report name came from the follow-up reply.')
 }
 if(reused){
  const retained=validReport&&selection76(spec,j);
  if(!retained)return {...info,verified:false,report,saved:false,validReport:false,blocked76:true};
  info.retained76=retained
 }
 if(validReport){
  if(state==='preview')report=t('报告预览 · 批准后新建'+name,'Preview · Approval required to create '+name);
  if(state==='approval')report=t('待审批 · 将新建'+name+'，不覆盖已有文件。','Awaiting approval to create '+name+' without overwriting files.');
  if(state==='running')report=j?.state==='planned'&&j.review==='approved'?
   t('已批准 · 执行时新建'+name,'Approved · Run the plan to create '+name):
   t('正在处理报告'+name,'Preparing report '+name);
  if(state==='stopped')report=t('报告暂停或已停止 · 尚未确认交付'+name,'Paused or stopped · Delivery unconfirmed for '+name);
  if(state==='saved'&&verified&&(!j||(j.state==='done'&&j.review==='approved'&&writes[0].state==='done'))){
   saved=true;
   report=t(name+'已回读核验，原文行号见「来源」。',name+' was read back and verified. See Sources for line numbers.')
  }
  if(linked){
   const approved=saved||(state==='running'&&j?.review==='approved');
   const a=r.reuse76;
   const origin=reused?t('报告采用最近一次核对 #'+from+' 的结果。从首次选择 #'+a.job+' 的 '+a.original+' 份文件中保留 '+a.retained+' 份。',
     'Report from the latest comparison #'+from+'. Includes '+a.retained+' of '+a.original+' files selected in #'+a.job+'. '):
    t('来源为上轮只读核对任务 #'+from+'。','Based on read-only comparison #'+from+'. ');
   info.origin67=origin+(approved?t('本次新建报告已单独批准。','This report received separate approval.'):
     t('新建报告需单独批准。','Creating a report requires separate approval.'))
  }
 }
 return {...info,report,saved,validReport}
}
function literalPreview68(j){
 const data=j.literal68;
 if(!data||typeof data.target!=='string'||!data.target||typeof data.text!=='string'||!data.text.trim())return '';
 const writes=j.steps.filter(s=>s.op==='create');
 if(writes.length!==1||writes[0].path!==data.target||j.sources?.length||
    j.steps.some(s=>!['create','answer'].includes(s.op)))return '';
 const t=ui31,label=t('原样正文','Exact text');
 // A div keeps even the first newline. The body is inert, never a form field.
 return '<div class="note"><div class="pre"><b>'+t('新文件','New file')+'</b>　'+esc(data.target)+'</div>'+
  '<p class="small">'+t('无需读取工作区原件。','No workspace source files are needed.')+'</p>'+
  '<b>'+label+'</b><div class="pre" role="region" tabindex="0" aria-label="'+label+'" '+
  'style="max-height:min(26vh,220px);overflow:auto;white-space:break-spaces;overflow-wrap:anywhere;user-select:text">'+
  esc(data.text)+'</div></div>'
}
// Keep only the current card's check in memory. A render, history lookup,
// model status change or workspace refresh must never request a file read.
const check72={serial:Date.now(),current:null,timeout:15000};
// Ordinarily the comparison immediately precedes the save. A server-validated
// collision may add exactly one turn. Do not infer this from the wording.
function parent75(view,index,parent){
 const rows=view.turns,save=rows[index];
 const older=Number.isSafeInteger(view.older)&&view.older>0;
 if(!save)return older;
 if(!Object.hasOwn(save,'retry75'))return index?rows[index-1]?.job===parent:older;
 const seq=save.retry75;
 if(!Number.isSafeInteger(seq)||seq<1||!Number.isSafeInteger(save.seq)||seq>=save.seq)return false;
 if(!index)return older;
 const gap=rows[index-1];
 if(gap?.seq!==seq||!collision75(gap))return false;
 if(index===1)return older;
 const prior=rows[index-2];
 return prior?.job===parent&&Number.isSafeInteger(prior.seq)&&prior.seq>0&&prior.seq<seq
}
// Display only an ordered subset established by the two archived reads.
// No directory lookup, live source request or permission comes from this label.
function selection76(spec,j){
 const {reuse76:r,fromJob67:recent,target}=spec.report66;
 if(!j||!r||typeof r!=='object'||Array.isArray(r)||Object.keys(r).length!==3||
    ![r.job,recent,j.id,r.original,r.retained].every(Number.isSafeInteger)||
    !(0<r.job&&r.job<recent&&recent<j.id&&2<=r.retained&&r.retained<=r.original&&r.original<=6)||
    spec.files!==r.retained||j.literal68||j.visual)return null;
 const h=chat47,v=h.data;
 if(detail!==j||selected!==j.id||page!=='chat'||!store.folder||h.folder59!==store.folder||
    h.temp||h.broken||!h.id||v?.id!==h.id||!Array.isArray(v.jobs)||!Array.isArray(v.turns)||
    !Array.isArray(v.sources)||v.memory48?.paused||
    (v.memory48?.omitted!==undefined&&!Array.isArray(v.memory48.omitted)))return null;
 const ids=[r.job,recent,j.id],pos=v.jobs.indexOf(j.id),older=Number.isSafeInteger(v.older)&&v.older>0;
 const index=id=>v.turns.findIndex(t=>t?.job===id);
 if(pos<2||!ids.every((id,i)=>{
  const at=pos-2+i,rows=v.turns.filter(t=>t?.job===id);
  return v.jobs.indexOf(id)===at&&v.jobs.lastIndexOf(id)===at&&
   (rows.length===0?older:rows.length===1&&rows[0].reply===''&&Number.isSafeInteger(rows[0].seq)&&
     rows[0].seq>0&&!v.memory48?.omitted?.includes(rows[0].seq))
 }))return null;
 const a=index(recent),b=index(j.id);
 if((a>0?v.turns[a-1]?.job!==r.job||v.turns[a-1].seq>=v.turns[a].seq:!older)||!parent75(v,b,recent)||
    (b>0&&(v.turns[b-1].seq>=v.turns[b].seq||v.memory48?.omitted?.includes(v.turns[b-1].seq)))||
    (j.review==='pending'&&b!==v.turns.length-1))return null;
 const all=v.sources.filter(s=>s?.job===r.job),latest=v.sources.filter(s=>s?.job===recent);
 const names=all.map(s=>s.path),used=latest.map(s=>s.path),n=r.retained,steps=j.steps;
 if(all.length!==r.original||latest.length!==n||
    !all.every((s,i)=>s.web===false&&local57(s.path)&&/\.(txt|md)$/i.test(s.path)&&
     !same57(s.path,target)&&!names.slice(0,i).some(x=>same57(x,s.path))&&
     citedRow73(s)&&s.project56.row===i+1))return null;
 let last=-1;
 for(const [i,s] of latest.entries()){
  const k=names.indexOf(s.path),row=s.project56;
  if(k<=last||s.web!==false||!citedRow73(s)||row.row!==i+1||row.outputRow!==i+2||
     row.fields.length!==spec.columns.length||row.fields.some((f,p)=>f.name!==spec.columns[p]))return null;
  last=k
 }
 if(!Array.isArray(steps)||steps.length!==n+3||steps[n]?.op!=='reason'||steps[n].path!==''||
    steps[n+1]?.op!=='create'||steps[n+2]?.op!=='answer'||steps[n+2].path!==''||
    !used.every(name=>steps.slice(0,n).some(s=>s?.op==='read'&&s.path===name)))return null;
 if(j.review==='pending'&&(j.state!=='planned'||j.count!==0||!steps.every(s=>s.state==='waiting')||
    !/^[a-f0-9]{64}$/.test(j.ticket)||spec.verified!==false||spec.report66.state!=='approval'))return null;
 if(j.state==='done'&&(j.error||typeof j.answer!=='string'||!j.answer.includes(target)||
    j.count!==steps.length||!steps.every(s=>s.state==='done')||
    !Array.isArray(j.sources)||j.sources.length!==n||!j.sources.every((s,i)=>{
     const prev=latest[i].project56,row=s?.project56;
     return s?.path===used[i]&&Number.isSafeInteger(s.step)&&steps[s.step-1]?.path===s.path&&
      s.web===false&&citedRow73(s)&&row.row===i+1&&row.outputRow===i+2&&
      row.fields.length===prev.fields.length&&row.fields.every((f,k)=>f.name===prev.fields[k].name&&f.line===prev.fields[k].line)
    })))return null;
 return used
}
// Check the archived card shape only. The host independently establishes
// approval and delivery. Never consult the live source list or send paths.
// The canonical attachment prefix, not the order of read steps, fixes the
// output order. It is generated by the host when binding a selection.
function selectedNames77(goal){
 if(typeof goal!=='string')return [];
 const prefix=goal.split('\n',1)[0],names=Array.from(prefix.matchAll(/“([^”]+)”/g),m=>m[1]);
 return prefix==='读取“'+names.join('”、“')+'”。'||prefix==='Read “'+names.join('”, “')+'”.'?names:[]
}
// The host resolves the name. Check that this view still shows the paired
// question and reply, even when a background refresh keeps older pages.
function namedTurns78(j,target){
 const h=chat47,v=h.data;
 if(!j||detail!==j||selected!==j.id||page!=='chat'||!store.folder||h.folder59!==store.folder||
    h.temp||h.once||h.broken||h.loading||!h.id||v?.id!==h.id||!Array.isArray(v.jobs)||
    !Number.isSafeInteger(j.id)||j.id<1||!v.jobs.includes(j.id)||v.jobs.indexOf(j.id)!==v.jobs.lastIndexOf(j.id)||
    v.memory48?.paused||(v.memory48?.omitted!==undefined&&!Array.isArray(v.memory48.omitted)))return '';
 const pair=rows=>{
  if(!Array.isArray(rows))return '';
  const n=rows.findIndex(t=>t?.job===j.id),prior=rows[n-1],turn=rows[n];
  if((j.state==='done'&&n<=0)&&Number.isSafeInteger(v.older)&&v.older>0)return 'older';
  if(n<1||!collision75(prior)||!Number.isSafeInteger(prior.seq)||prior.seq<1||
     !Number.isSafeInteger(turn.seq)||turn.seq<=prior.seq||turn.reply!==''||
     typeof turn.ask!=='string'||!turn.ask.includes(target)||Object.hasOwn(turn,'retry75')||
     v.memory48?.omitted?.some(k=>k===turn.seq||k===prior.seq)||
     (j.review==='pending'&&n!==rows.length-1))return '';
  return JSON.stringify([prior.seq,prior.ask,prior.reply,turn.seq,turn.ask])
 };
 const key=pair(v.turns);
 if(!v.synced78)return key;
 const current=pair(v.synced78);
 return current===key||current==='older'?key:''
}
function selectedReport77(spec,j){
 const {target,state,table77}=spec.report66,n=spec.files;
 if(!j||!(table77?/\S\.md$/i:/\S\.(md|txt)$/i).test(target)||j.visual||j.literal68||!Array.isArray(j.steps)||!Array.isArray(j.sources)||
    j.steps.length!==n+3||j.steps[n]?.op!=='reason'||j.steps[n].path!==''||
    j.steps[n+1]?.op!=='create'||j.steps[n+2]?.op!=='answer'||j.steps[n+2].path!==''||
    !['approval','preview','running','stopped','saved'].includes(state))return null;
 const names=selectedNames77(j.goal),reads=j.steps.slice(0,n);
 if(names.length!==n||!names.every((name,i)=>local57(name)&&/\.(md|txt)$/i.test(name)&&
   !same57(name,target)&&!names.slice(0,i).some(other=>same57(name,other))&&
   reads.some(s=>s?.op==='read'&&s.path===name)))return null;
 if(state==='saved'||j.state==='done'){
  if(state!=='saved'||j.state!=='done'||j.review!=='approved'||spec.verified!==true||j.error||
     j.count!==n+3||!j.steps.every(s=>s.state==='done')||typeof j.answer!=='string'||!j.answer.includes(target)||
     !rows73(j,spec,names))return null;
  // History can still be refreshing after approval. If it already contains
  // table evidence, its line numbers and order must agree with the detail.
  const evidence=chat47.data?.sources;
  if(Array.isArray(evidence)){
   const sources=evidence.filter(s=>s?.job===j.id);
   if(sources.some(s=>s.project56)&&(!rows73({sources,steps:j.steps},spec,names)||
      sources.some((s,i)=>s.project56.fields.some((f,k)=>f.line!==j.sources[i].project56.fields[k].line))))return null
  }
 }else if(spec.verified!==false||j.sources?.some(s=>s?.project56)||
   (j.review==='pending'&&(j.state!=='planned'||state!=='approval'||!/^[a-f0-9]{64}$/.test(j.ticket)||
     ![0,n].includes(j.count)||!j.steps.every((s,i)=>s.state===(i<j.count?'done':'waiting')))))return null;
 if(!table77)return {names};
 // Column labels follow the report language even if the UI language changes.
 const en=j.goal.startsWith('Read '),result=en?'Result':'结论';
 const layout=ui31('Markdown 表格 · 第 1 行是表头，第 2 行是分隔行。第 3 至 '+(n+2)+' 行按选择顺序每份文件一行。末行「'+result+'」列出核对结论。',
  'Markdown table · Line 1 is the header and line 2 is the separator. Lines 3–'+(n+2)+' list one file per row in the selected order. The final line gives the verdict under “'+result+'”.');
 return {names,layout,header:ui31('表头顺序 · ','Header order · ')+[en?'File':'文件',...spec.columns].join(' ｜ ')}
}
function report73(j,v){
 const spec=j.validation55?.lookup58;
 if(!spec?.report66||!delivery66(j.validation55,j).saved)return false;
 const {target,fromJob67:parent}=spec.report66,n=spec.files,steps=j.steps;
 if(j.literal68||!j.answer.includes(target)||j.count!==n+3||steps.length!==j.count||
    steps[n].op!=='reason'||steps[n].path!==''||steps[n+1].op!=='create'||
    steps[n+2].op!=='answer'||steps[n+2].path!==''||
    !Array.isArray(j.sources)||j.sources.length!==n)return false;
 const archivedOnce=id=>{
  const rows=v.turns.filter(t=>t?.job===id);
  return v.jobs.indexOf(id)===v.jobs.lastIndexOf(id)&&(rows.length===0||rows.length===1&&rows[0].reply==='')
 };
 if(!archivedOnce(j.id)||parent===undefined&&v.turns.some(t=>t?.job===j.id&&Object.hasOwn(t,'retry75')))return false;
 if(parent!==undefined){
  // A later chat turn doesn't revoke a historical delivery. The previous
  // comparison can be on an older page, but must belong to this same chat.
  const index=v.turns.findIndex(t=>t?.job===j.id);
  if(parent>=j.id||!archivedOnce(parent)||v.jobs[v.jobs.indexOf(j.id)-1]!==parent||!parent75(v,index,parent))return false
 }
 return spec.report66.table77===true||rows73(j,spec)
}
function rows73(j,spec,selectedNames=null){
 const n=spec.files,steps=j.steps;
 if(!Array.isArray(j.sources)||j.sources.length!==n)return false;
 const names=new Set([spec.report66.target.normalize('NFKC').toLowerCase()]);
 return j.sources.every((src,i)=>{
  // Display order follows the user's selection, not sorted read order.
  const row=src?.project56,k=src?.step;
  if(!Number.isSafeInteger(k)||k<1||k>n||steps[k-1].op!=='read'||steps[k-1].path!==src.path||
     src.web!==false||!local57(src.path)||!/\.(txt|md)$/i.test(src.path)||
     row?.row!==i+1||!citedRow73(src)||
     (selectedNames&&src.path!==selectedNames[i])||
     (spec.report66.table77===true?row.table77!==true:row.table77!==undefined||row.outputRow!==i+2)||
     row.fields.length!==spec.columns.length||row.fields.some((f,p)=>f.name!==spec.columns[p]))return false;
  names.add(src.path.normalize('NFKC').toLowerCase());
  return names.size===i+2
 })
}
function receiptKey73(j){
 if(j.literal68)return JSON.stringify(['literal',j.literal68.target,j.literal68.text]);
 const spec=j.validation55.lookup58;
 return JSON.stringify(['report',spec.report66.target,spec.report66.fromJob67,spec.report66.reuse76,spec.report66.table77,
  spec.report66.named78&&namedTurns78(j,spec.report66.target),spec.columns,
  chat47.data.turns.find(t=>t?.job===j.id)?.retry75,
  j.sources.map(s=>[s.step,s.path,s.project56.fields.map(f=>f.line)])])
}
function linked72(j){
 const h=chat47,v=h.data;
 if(!j||j!==detail||page!=='chat'||selected!==j.id||!Number.isSafeInteger(j.id)||j.id<=0||
    j.state!=='done'||j.review!=='approved'||j.error||j.visual||typeof j.answer!=='string'||!j.answer.trim()||
    h.temp||h.broken||!store.folder||h.folder59!==store.folder||typeof h.id!=='string'||!/^[a-f0-9]{32}$/.test(h.id)||
    v?.id!==h.id||!Array.isArray(v.jobs)||!v.jobs.includes(j.id)||
    !Array.isArray(v.turns)||(!v.turns.some(t=>t?.job===j.id)&&!(Number.isSafeInteger(v.older)&&v.older>0)))return false;
 if(!Array.isArray(j.steps)||!j.steps.every(s=>s?.state==='done'))return false;
 if(j.validation55?.lookup58?.report66)return report73(j,v);
 const name=j.literal68?.target;
 return local57(name)&&/\S\.(txt|md)$/i.test(name)&&!/^(con|prn|aux|nul|lpt\d|com\d) *\./i.test(name.normalize('NFKC'))&&
  j.count===2&&j.steps.length===2&&j.steps[0].op==='create'&&j.steps[1].op==='answer'&&j.steps[1].path===''&&!!literalPreview68(j)
}
function forget72(){
 const c=check72.current;
 if(c?.status==='pending')clearTimeout(c.timer);
 check72.current=null
}
function sync72(){
 const c=check72.current;
 if(!c)return;
 if(!linked72(detail)||detail.id!==c.id||chat47.id!==c.thread47||chat47.epoch!==c.epoch||
    store.folder!==c.folder||detail.modified!==c.modified||detail.answer!==c.answer||
    receiptKey73(detail)!==c.receipt)forget72()
}
function canCheck72(id){
 return !busy&&!chat47.loading&&!recordingState()&&id===selected&&linked72(detail)&&check72.current?.status!=='pending'
}
function delivery72(j){
 if(j.state!=='done'||j.review!=='approved'||!j.steps.some(s=>s.op==='create'))return '';
 const t=ui31,report=j.validation55?.lookup58?.report66;
 if(!j.literal68&&!report)return '<p class="small">'+t('仅支持重新核验按原文新建的文件或已交付的核对报告（TXT、Markdown）。','Rechecking is available for exact-text files and delivered comparison reports in TXT or Markdown.')+'</p>';
 if((report&&!j.sources?.length)||!linked72(j))return '<p class="small">'+t('无法重新核验，请从原对话打开完整的交付记录。','Recheck unavailable. Open the complete delivery record in its original chat.')+'</p>';
 const c=check72.current;
 const label=c?{
  pending:t('正在只读核验…','Checking the file without modifying it…'),
  match:t('文件内容与交付时一致。','The file matches the delivered content.'),
  changed:t('文件内容与交付时不同。','The file content has changed since delivery.'),
  missing:t('在原位置找不到文件。','File not found at its original location.'),
  unavailable:t('无法核验此文件，当前内容未确认。','File unavailable for verification. The current content is unconfirmed.'),
  timeout:t('核验超时，请重试。','The check timed out. Try again.'),
  failed:t('未收到有效的核验结果，请重试。','No valid check result was received. Try again.')
 }[c.status]:report?'':t('仅检查这份成品，不修改文件。','Checks only this file without changing it.');
 return '<div class="note"><div class="row spread"><b>'+t('本次核验','File check')+
  (report?.table77?t(' · Markdown 表格',' · Markdown table'):'')+'</b>'+
  btn('verify72',t('重新核验','Recheck file'),'','refresh','data-id="'+j.id+'" '+(canCheck72(j.id)?'':'disabled'))+
  '</div>'+(report?'<p class="small">'+t('仅核对报告文件与交付时的内容，未检查当前来源文件。',
   'This check compares only the report with the delivered content. Current source files are not checked.')+'</p>':'')+
  '<div role="status" aria-live="polite">'+esc(label)+
  (c?.checkedAt?'<div class="small">'+t('核验时间　','Checked at ')+
   '<time datetime="'+esc(c.checkedAt)+'">'+esc(c.checkedAt.replace('T',' ').replace(/(Z|[+-]\d\d:\d\d)$/,(_,z)=>z==='Z'?' UTC':' UTC'+z))+'</time></div>':'')+'</div></div>'
}
function finish72(c,status,checkedAt=''){
 if(c!==check72.current||c.status!=='pending')return;
 clearTimeout(c.timer);
 c.status=status;c.checkedAt=checkedAt;draw()
}
function verify72(id){
 sync72();
 if(!canCheck72(id))return;
 const serial=++check72.serial,thread47=chat47.id;
 const c=check72.current={id,thread47,serial,epoch:chat47.epoch,folder:store.folder,modified:detail.modified,
  receipt:receiptKey73(detail),answer:detail.answer,status:'pending',started:Date.now()};
 c.timer=setTimeout(()=>finish72(c,'timeout'),check72.timeout);
 try{post('verify72',{id,thread47,serial})}
 catch{finish72(c,'failed');return}
 draw()
}
function result72(m){
 sync72();
 const c=check72.current;
 if(!c||c.status!=='pending'||m.serial!==c.serial||m.thread47!==c.thread47||m.id!==c.id)return;
 const now=Date.now();
 if(now<c.started||now-c.started>=check72.timeout)return finish72(c,'timeout');
 const stamp=m.checkedAt;
 const parts=typeof stamp==='string'&&/^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:Z|[+-](?:(?:0\d|1[0-3]):[0-5]\d|14:00))$/.exec(stamp);
 const when=parts?Date.parse(stamp):NaN;
 if(Object.keys(m).length!==6||!['match','changed','missing','unavailable'].includes(m.status)||
    !Number.isFinite(when)||when<c.started-1000||when>now+1000||
    new Date(parts[1]+'Z').toISOString().slice(0,19)!==parts[1])return finish72(c,'failed');
 finish72(c,m.status,stamp)
}
function agreementBasis18(j,dialog=false){
 const v=j.agreement18,t=ui31;
 if(!v||typeof v.field!=='string'||!v.field.trim()||!Number.isInteger(v.count)||
    v.count<2||v.count>6||typeof v.defaultBody!=='boolean')return '';
 const done=j.state==='done'&&j.review==='approved'&&v.verified===true;
 const rule=t('逐字核对 '+v.count+' 份原件的「'+v.field+'」。仅在全部相同时新建。',
              'Compare “'+v.field+'” exactly across '+v.count+' sources. Create only if all match.');
 const body=v.defaultBody?t('未指定正文，默认只写一次原值。','No body specified. Default to one copy of the original value.'):
              t('按要求只写一次原值。','Write the original value once, as requested.');
 const evidence=done?t('每份原件的行号见「来源」。','See Sources for the line in each original.'):'';
 const checked=j.read32?.consistent===true&&j.review==='pending'&&j.state==='planned'&&
   j.read32.count===v.count&&j.read32.field===v.field;
 return '<div class="note pre"'+(dialog?'':' id="basis18"')+'><b>'+
   (done?t('完成依据','Basis for this result'):t('核对规则','Comparison rule'))+'</b><br>'+
   esc((j.interpreted31===true?t('本机模型解析，折页已核对范围。','Local interpretation, scope checked by Fold.')+' ':'')+
       (checked?t('已只读核对，原值一致。批准后将复查原件再新建。','Read-only check passed. Fold will recheck the originals after approval before creating the file.')+' ':'')+
       rule+' '+body+(evidence?' '+evidence:''))+'</div>'
}
function task(j){
 const id='data-id="'+j.id+'"',inReview=j.review==='pending'&&!j.clarify&&!j.record60,live=busy&&j.state==='running';
 const record=recordIssue60(j);
 const delivery=delivery66(j.validation55,j);
 if(delivery.blocked78)return '<div class="taskcard"><p class="alert">'+
  ui31('无法核实原请求和补充的文件名，请在原对话重新核对。',
   'The request and follow-up filename could not be confirmed. Check the original chat.')+'</p></div>';
 if(delivery.blocked77)return '<div class="taskcard"><p class="alert">'+
  ui31('无法核实 Markdown 表格的格式或来源，请在原对话重新核对。',
   'The Markdown table format or sources could not be confirmed. Review the original chat.')+'</p></div>';
 if(delivery.blocked76)return '<div class="taskcard"><p class="alert">'+
  ui31('无法核实这份报告与最近核对的关联，请在原对话查看或重新核对。',
   'Could not verify the link to the latest comparison. Open the original chat or compare again.')+'</p></div>';
 let buttons='';
 if(j.record60&&!record)buttons=j.state==='paused'?btn('cancel',ui31('取消任务','Cancel task'),'warn','',id):'';
 else if(inReview)buttons=btn('review',delivery.report&&j.count>0?ui31('重新审批','Review again'):ui31('查看并审批','Review'),'primary','inbox',id)+btn('reject',ui31('拒绝','Decline'),'warn','',id);
 else if(j.state==='paused'&&j.guidance==='recheck')buttons=btn('cancel',ui31('取消任务','Cancel task'),'warn','',id);
 else if(j.clarify)buttons=btn('clarify',record?ui31('核对单条记录','Review single record'):ui31('补充条件','Clarify'),'primary','',id)+btn('cancel',ui31('取消任务','Cancel task'),'warn','',id);
 else if(live)buttons=btn('pause',ui31('请求暂停','Request pause'),'','pause',id);
 else if(['planned','paused','failed','running'].includes(j.state))buttons=btn('resume',j.state==='planned'?ui31('执行计划','Run plan'):ui31('继续执行','Resume'),'primary','play',id)+btn('step',ui31('单步','One step'),'','',id)+btn('cancel',ui31('取消任务','Cancel task'),'warn','',id);
 else if(j.learn)buttons=btn('learn',ui31('保存为技能','Save as skill'),'','skill',id);
 const literal=literalPreview68(j);
 const nextStep=j.record60?'':taskGuidance(j,true);
 return '<div class="bubble mine">'+esc(j.goal)+ui31('</div><div class="taskcard"><div class="row spread"><h3>任务计划 <span class="small">#','</div><div class="taskcard"><div class="row spread"><h3>Task plan <span class="small">#')+j.id+'</span></h3>'+tag(j)+'</div>'+
 (Object.keys(j.prefs).length?ui31('<p class="small">本次偏好　','<p class="small">Preferences for this run　')+esc(Object.values(j.prefs).join(' · '))+'</p>':'')+
 meter(delivery.report||literal?ui31('步骤进度','Step progress'):ui31('已核验','Verified'),j.count+' / '+j.steps.length,j.count/j.steps.length*100,'#898989')+
 j.steps.map((s,i)=>'<div class="step"><span class="index '+(s.state==='done'?'ok':i===j.count&&live?'activebg':'')+'">'+(s.state==='done'?ic('check'):i+1)+'</span><div class="grow"><b>'+esc(s.name+' '+s.path)+'</b><small>'+esc(s.purpose)+'</small></div>'+(i===j.count&&live?'<span class="spin"></span>':'')+'</div>').join('')+
 literal+agreementBasis18(j)+verification55(j.validation55,delivery)+
 (j.sources?.some(s=>s.project56)?'<div class="actionline"><button type="button" data-pane="sources" aria-controls="dock47">'+ic('book')+ui31('核对逐行来源','View sources by row')+'</button></div>':'')+
 (inReview&&literal&&j.local70===false?ui31('<p class="alert">预览已失效。请重新提交新文件名和原文。</p>','<p class="alert">Preview expired. Submit the new filename and exact text again.</p>'):
  inReview&&!delivery.report?ui31('<p class="alert">等待你批准新建计划。尚未写入目标文件。</p>','<p class="alert">Waiting for approval. No output files have been written.</p>'):'')+
 (record?'<p class="alert pre">'+esc(recordSummary60(record))+'</p>':j.error||nextStep?
  '<p class="alert">'+(nextStep?'<strong>'+esc(nextStep)+'</strong>':'')+(j.error&&nextStep?'<br>':'')+esc(j.error||'')+'</p>':'')+
 (j.answer&&j.answer!==j.error&&(!delivery.report||delivery.saved)?'<div class="result">'+
  ((literal||delivery.saved)&&j.state==='done'&&j.review==='approved'?'<b class="small">'+ui31('交付时的记录','Original delivery')+'</b>\n':'')+esc(j.answer)+'</div>':'')+
 delivery72(j)+
 (buttons?'<div class="actionline">'+buttons+'</div>':'')+
 '<details id="trace" '+(traceOpen?'open':'')+ui31('><summary>执行轨迹 · ','><summary>Execution log · ')+j.log.length+ui31(' 条</summary><div class="trace">',' entries</summary><div class="trace">')+serviceText(j.log.join('\n'))+'</div></details></div>'
}
function memory(){
 const preferences=Object.entries(store.options).map(([key,options])=>'<div class="listrow"><div class="grow"><b>'+esc(key)+'</b><div class="small">'+esc(store.prefs[key]||ui31('未设置','Not set'))+'</div></div>'+
 (store.prefs[key]?btn('disablePref',ui31('停用','Disable'),'','','data-key="'+key+'"'):btn('pref',ui31('设置','Set'),'','','data-key="'+key+'"'))+'</div>').join('');
 return title(ui31('记忆与偏好','Memory'),ui31('普通记忆供查询，已启用的偏好用于新任务。','Search stored memories here. Enabled preferences apply to new tasks.'),btn('fact',ui31('添加记忆','Add memory'),'primary','plus'))+
 layerCard93(chat47.data?.memory48,true)+
 ui31('<section class="note"><h3>任务偏好</h3>','<section class="note"><h3>Task preferences</h3>')+preferences+'</section>'+
 (store.hints.length?ui31('<section class="note"><h3>学习建议</h3>','<section class="note"><h3>Suggested preferences</h3>')+store.hints.map(h=>'<div class="listrow spread"><div>'+esc(h.value)+ui31('<div class="small">最近 ','<div class="small">Recently used in ')+h.total+ui31(' 组来源中使用过 ',' source groups ')+h.count+ui31(' 次</div></div>',' calls</div></div>')+btn('adopt',ui31('采纳','Accept'),'','','data-key="'+esc(h.value)+'"')+'</div>').join('')+'</section>':'')+
 ui31('<section class="note"><h3>本机记忆 · ','<section class="note"><h3>Local memory · ')+store.facts.length+ui31('</h3><input id="searchFacts" placeholder="搜索名称或内容" aria-label="搜索记忆"><div id="facts">','</h3><input id="searchFacts" placeholder="Search names or content" aria-label="Search memory"><div id="facts">')+factRows('')+'</div></section>'
}
function factRows(q){
 const items=store.facts.filter(f=>(f.key+' '+f.value).toLowerCase().includes(q.toLowerCase()));
 return items.length?items.map(f=>'<div class="listrow"><b style="min-width:100px">'+esc(f.key)+'</b><p>'+esc(f.value)+'</p></div>').join(''):ui31('<div class="small" style="margin-top:16px">暂无匹配的记忆</div>','<div class="small" style="margin-top:16px">No matching memories</div>')
}
function skills(){
 return title(ui31('我的技能','Skills'),ui31('管理探索生成的桌面技能和已核验的文件任务。','Manage desktop skills learned through exploration and verified file tasks.'),btn('chooseLearn',ui31('学习技能','Learn a skill'),'primary','plus'))+
 routeShelf(true)+ui31('<h3 class="fileSkillHeading">文件技能</h3>','<h3 class="fileSkillHeading">File skills</h3>')+
  (store.suggestions.length?ui31('<section class="note"><h3>重复任务建议</h3>','<section class="note"><h3>Repeated tasks</h3>')+store.suggestions.map(s=>'<div class="listrow"><div class="grow">'+esc(s.desc)+ui31('<div class="small">已在 ','<div class="small">Completed with ')+s.count+ui31(' 组来源中完成</div></div>',' source groups</div></div>')+btn('learn',ui31('学习','Learn'),'','','data-id="'+s.id+'"')+'</div>').join('')+'</section>':'')+
 (store.skills.length?'<div class="grid2">'+store.skills.map((s,i)=>'<div class="note"><div class="row">'+tile('skill','purple')+'<b class="grow clip">'+esc(s.name)+'</b>'+badge(s.active?ui31('启用中','Enabled'):ui31('已停用','Disabled'),s.active?'ok':'')+'</div><div class="space"></div><p>'+esc(s.desc)+'</p><div class="space"></div><p class="small">'+esc(s.usage.split('　').slice(2).join(' · '))+'</p><div class="actionline">'+(s.active?btn('use',ui31('使用技能','Use skill'),'primary','play','data-i="'+i+'"'):'')+btn('toggle',s.active?ui31('停用','Disable'):ui31('启用','Enable'),'','','data-i="'+i+'"')+'</div></div>').join('')+'</div>':empty(ui31('还没有保存的技能','No saved skills yet'),ui31('完成一次文件任务后，在任务结果中选择“保存为技能”。','After a file task finishes, choose Save as skill in its results.'),'skill'))
}
function draw(scroll=false){
 sync72();
 const c=$('#page'),isChat=page==='chat',welcome=isChat&&!selected&&!messages.length&&!busy;
 const pos=c.scrollTop;
 if($('#trace'))traceOpen=$('#trace').open;
 $('#compose').hidden=!isChat;$('#monitor').hidden=!isChat||!resourceOpen;c.className=welcome?'home':'';
 $('#central').classList.toggle('welcome',welcome);$('#quick').hidden=!welcome;
 if(welcome&&!$('#quick').children.length)$('#quick').innerHTML=quickStarts();
 if(welcome){const hero=$('.hero');if(!hero||!!hero.dataset.local70!==(firstModel70?.local70===true))c.innerHTML=home()}
 else if(isChat){
  const content=chatBody47();
  c.innerHTML='<div class="chat">'+content+(busy?'<div class="row small"><span class="spin"></span>'+phase97()+'</div>':'')+pending97()+'</div>'
 }else if(page==='agents')c.innerHTML='<div class="pane">'+agentsPage91()+'</div>';
 else if(page==='project')c.innerHTML='<div class="pane" id="project96">'+page96()+'</div>';
 else if(page==='collab')c.innerHTML='<div class="pane" id="desk95">'+page95()+'</div>';
 else if(page==='sharing')c.innerHTML='<div class="pane" id="sharing94">'+page94()+'</div>';
 else if(page==='permissions')c.innerHTML='<div class="pane" id="policy92">'+policyPage92()+'</div>';
 else c.innerHTML='<div class="pane">'+({desk:()=>desktopView(),history:()=>records(false),approve:()=>records(true),models:()=>modelPage(),memory,skills,plugins:()=>hubView(),bench:()=>benchView(),pipe:()=>pipeView(),teach:()=>adaptPanel?adaptView():seqPanel?sequenceView():teachView(),studio:()=>missionOpen?missionView():studioView(),schedule:()=>scheduleView(),rescue:()=>recoveryView()}[page]())+'</div>';
 if(page==='models'){modelNote();discoverPanel()}
 c.scrollTop=scroll?(isChat&&!selected?c.scrollHeight:0):pos;
 monitor();enable();render47()
}
// First-use writing never makes a model, tool or ordinary chat "ready".
// The host alone can grant this capability and validate each request.
let firstModel70=null;
function first70(){return firstModel70!==null}
function available70(){
 return firstModel70?.local70===true&&stats.status==='setup'&&!firstModel70.switching&&
  !busy&&!recordingState()&&!chat47.loading&&!chat47.broken&&!chat47.temp&&!chat47.once&&
  !source57.pending&&!has57()&&!guide32.pending&&!guide32.preview&&!quick35.active
}
function canWrite70(){
 return page==='chat'&&available70()&&smart57()&&(!selected||detail?.local70!==true||detail.review!=='pending')
}
function canReview70(j){
 return page==='chat'&&available70()&&j?.local70===true&&selected===j.id&&j.review==='pending'&&j.state==='planned'&&
  typeof j.ticket==='string'&&/^[a-f0-9]{64}$/.test(j.ticket)&&!j.visual&&Array.isArray(j.steps)&&!!literalPreview68(j)
}
function localExample70(){
 return ui31('新建「便签.txt」，正文是「周五带上材料」。','Create "Note.txt" with the text "Bring the notes on Friday".')
}
function enable(){
 expireDialog74();
 syncPicker83();
 renderSources57();
 const first=first70(),localReview=canReview70(detail);
 $('#send').disabled=first?!canWrite70():busy||chat47.loading||chat47.broken||!ready()||!!recordingState();
 $$('[data-a]').forEach(b=>{
  const a=b.dataset.a;
  if(a==='verify72'){b.disabled=!canCheck72(Number(b.dataset.id));return}
  if(a==='reject'||a==='review'){
   b.disabled=busy||!!b.dataset.fixed||!(first?localReview&&Number(b.dataset.id)===selected:ready()&&detail?.local70===undefined);return
  }
  if(/^(teach|flow|desk|hub|pipe)/.test(a)||a==='benchStart'||['clarify','resume','step','cancel','vision','learn','toggle','use','pref','fact','disablePref','new','adopt'].includes(a))b.disabled=first||busy||!ready()||!!b.dataset.fixed
 });
 const hint=stats.error||({planner:ui31('正在加载规划模型，首次启动可能需要几分钟…','Loading the planner. First launch can take a few minutes…'),vision:ui31('规划模型已就绪，正在加载视觉模型…','Planner ready. Loading vision model…')})[stats.startup]||(stats.status==='lost'?ui31('连接已中断，请点击右上角重连。','Connection lost. Select Reconnect in the upper right.'):ui31('正在连接本机推理服务…','Connecting to local inference…'));
 $('#central').classList.toggle('private47',chat47.temp);
 $('#mode').disabled=!!(first||chat47.temp||chat47.once||source57.pending);
 $('.filebtn').disabled=!!(first||chat47.loading||chat47.temp||chat47.once||source57.pending||source57.reuse);
 const trigger=$('#trigger45');
 if(trigger)trigger.disabled=first;
 const prompt=$('#prompt'),naming=waitingName71();
 if(stopped92){
  $('#send').disabled=true;
  $('#foot').innerHTML=ic('shield')+ui31('已紧急停止，草稿未发送。','Emergency stop is on. Draft not sent.')+
   btn('page',ui31('查看权限中心','View permissions'),'','','data-key="permissions"');
  return
 }
 if(busy&&queue97.active){
  const allowed=canQueue97();
  $('#send').disabled=!allowed||queue97.wait.length>=8;
  $('#mode').disabled=true;
  const start=$('[data-a="new"]');
  if(start)start.disabled=!allowed;
  $('#foot').textContent=queue97.wait.length>=8?ui31('已排满 8 条，可撤回后再发。','Queue full. Remove a message to add another.'):
   allowed?ui31('可继续发送 · 排队内容仅作文字问答','Keep typing · Queued messages are text only'):ui31('等待本次操作完成','Waiting for this operation');
  return
 }
 if(first||prompt.dataset.local70){
  $('#quick').hidden=first||page!=='chat'||!!selected||!!messages.length||busy;
  $('.preview').hidden=first||['chat','mission'].includes($('#mode').value);
 }
 if(naming||first||prompt.dataset.local70){
  prompt.placeholder=naming&&retry71.missing82?ui31('新文件名是“便签'+retry71.missing82+'”。','New filename: "Note'+retry71.missing82+'".'):
   naming&&retry71.naming78?ui31('新文件名是“核对报告.'+(retry71.naming78.table?'md':'txt')+'”。','New filename: "Report.md".'):
   naming?ui31('新文件名是“另一个.txt”。','New filename: "Another.md".'):
   firstModel70?.local70===true?localExample70():ui31('问点什么，或描述你想完成的任务…','Ask a question or describe a task…');
  if(first||naming)prompt.dataset.local70='1';else delete prompt.dataset.local70
 }
 if(naming){
  $('#foot').innerHTML=ic('shield')+(retry71.missing82?
   ui31('请在本对话中于五分钟内补名。确认预览并批准后才会新建文件。','Reply here within five minutes. Review and approve the preview before the file is created.'):
   ui31('仅限本轮，五分钟内有效。原文件不变，新建仍需批准。','Reply within five minutes. The original stays unchanged. A new file still needs approval.'));
  return
 }
 if(!busy&&firstModel70?.local70===true&&stats.status==='setup'&&!firstModel70.switching&&!chat47.temp&&!chat47.once){
  $('#foot').innerHTML=ic('shield')+ui31('免模型试用 · 仅按原文新建 TXT 或 Markdown，批准后写入工作区。','Without models · Only new TXT or Markdown files from your exact text. Approval is required.');
  return
 }
 $('#foot').innerHTML=chat47.once?ui31('已选单次引用 · 仅文字问答','Quote ready · text chat only')+mButton48('cancel',ui31('取消引用','Cancel quote')):chat47.temp?ic('shield')+ui31('临时对话 · 离开后不保存在历史中','Temporary chat · not saved to history'):recordingState()?ui31('请先回到「操作示教」结束观察或取消。','Finish or cancel the demonstration in Teach first.'):busy?'<span class="spin"></span>'+serviceText(phase):!ready()?serviceText(hint):stats.warning?serviceText(stats.warning):ic('shield')+ui31('本地处理，创建文件前请核对计划','Processed locally. Review the plan before creating files.')
}

const field=(key,title,placeholder='',limit=180)=>'<label>'+title+'<input name="'+key+'" maxlength="'+limit+'" placeholder="'+esc(placeholder)+'" required autocomplete="off"></label>';
const selectField=(name,items,label)=>'<label>'+label+'<select name="'+name+'" required>'+items.map(([v,k])=>'<option value="'+esc(v)+'">'+esc(k)+'</option>').join('')+'</select></label>';
// A clarification and a write decision are separate prompts. Expire the old
// one even if the user later returns to exactly the same task and workspace.
let dialog74=null;
function bindDialog74(){
 const snapshot=()=>JSON.stringify([page,selected,store.folder,chat47.id,chat47.epoch,chat47.data?.id,
  chat47.data?.jobs?.includes(selected),detail?.visual,detail?.auto,detail?.local70,
  detail?.validation55?.lookup58?.report66?.named78&&namedTurns78(detail,detail.validation55.lookup58.report66.target),
  detail?.sources?.map(s=>[s.step,s.path,s.web,s.cited]),
  detail?.id,detail?.state,detail?.review,detail?.ticket,detail?.modified,detail?.goal,detail?.clarify,
  detail?.record60,detail?.literal68,detail?.validation55?.lookup58,detail?.steps,detail?.count,detail?.error]);
 const context=snapshot();
 const valid=()=>!busy&&ready()&&!first70()&&!chat47.loading&&!chat47.temp&&!chat47.broken&&context===snapshot()&&
  (!detail?.validation55?.lookup58?.report66?.reuse76||delivery66(detail.validation55,detail).validReport);
 dialog74=valid;
 return ()=>{
  if(dialog74!==valid)return false;
  dialog74=null;
  if(valid())return true;
  expired74();return false
 }
}
function expired74(){
 notify(ui31('此确认或审批已失效，请重新核对当前任务。','This confirmation or approval expired. Review the current task again.'),true)
}
function expireDialog74(){
 if(!dialog74)return;
 const p=$('#popup');
 if(!p.open){dialog74=null;return}
 if(!dialog74())closeOnSwitch74()
}
function closeOnSwitch74(){
 const p=$('#popup');
 if(!p.open)return;
 p.close();
 if(dialog74){dialog74=null;expired74()}
}
function popup(title,body,submit,callback){
 if(typeof close84==='function')close84();
 forgetPicker83();
 dialog74=null;
 const p=$('#popup');
 if(p.open)p.close();
 p.innerHTML='<div class="row spread"><h2>'+title+ui31('</h2><button class="mini" data-a="close" aria-label="关闭">','</h2><button class="mini" data-a="close" aria-label="Close">')+ic('close')+'</button></div>'+
 (submit?'<form>'+body+ui31('<div class="actionline"><button class="btn" type="button" data-a="close">取消</button><button type="submit" class="btn primary">','<div class="actionline"><button class="btn" type="button" data-a="close">Cancel</button><button type="submit" class="btn primary">')+submit+'</button></div></form>':'<div class="space"></div>'+body);
 p.showModal();
 if(submit){
  const form=$('dialog form');
  form.onsubmit=ev=>{
   ev.preventDefault();
   if(!p.open||form!==$('dialog form')||ev.isTrusted===false)return;
   const data=Object.fromEntries(new FormData(ev.currentTarget));p.close();callback(data)
  }
 }
}
// A repeated unrequested field is not a choice of value. A paused report
// needs a separate, new approval after the factual clarification.
function duplicate60(meta){
 return typeof meta?.field==='string'&&/^[a-zA-Z\u3400-\u9fff][a-zA-Z0-9\u3400-\u9fff _-]{0,39}$/.test(meta.field)&&
  meta.field.trim()===meta.field&&Array.isArray(meta.lines)&&meta.lines.length===2&&
  meta.lines.every((n,i)=>Number.isSafeInteger(n)&&n>0&&n<=16384&&(!i||n>meta.lines[i-1]))
}
const fieldKey60=name=>name.toLowerCase().replace(/[-_ ]/g,'');
function readReport74(j,r){
 const spec=j.validation55?.lookup58,report=spec?.report66,s=j.steps;
 if(!report||spec.verified!==false||j.auto!==false||j.visual||j.literal68||j.local70!==undefined||
    typeof j.ticket!=='string'||!/^[a-f0-9]{64}$/.test(j.ticket)||typeof j.goal!=='string'||
    !delivery66(j.validation55,j).validReport)return false;
 const n=spec.files;
 if(s.length!==n+3||j.count!==n||s[n].op!=='reason'||s[n].path!==''||
    s[n+1].op!=='create'||s[n+2].op!=='answer'||s[n+2].path!==''||
    s.slice(n).some(step=>step.state!=='waiting')||!Array.isArray(j.sources)||j.sources.length!==n)return false;
 // The host's canonical first line lists the selected files, while the read
 // steps may be sorted differently. Never infer a file number from a step.
 const names=selectedNames77(j.goal);
 if(names.length!==n||(r&&names[r.row-1]!==r.source)||new Set(names).size!==n)return false;
 const paths=s.slice(0,n).map(step=>step.path);
 return new Set(paths).size===n&&paths.every((name,i)=>{
  const src=j.sources[i];
  return local57(name)&&/\.(txt|md)$/i.test(name)&&names.includes(name)&&!same57(name,report.target)&&
   s[i].op==='read'&&s[i].state==='done'&&src?.step===i+1&&src.path===name&&src.web===false&&
   src.cited===false&&!src.project56
 })
}
function recordIssue60(j){
 const r=j?.record60,s=j?.steps,columns=j?.validation55?.lookup58?.columns;
 // Display rows follow the original selection. Read steps may be sorted.
 if(!duplicate60(r)||!Number.isSafeInteger(r.row)||r.row<1||!local57(r.source)||
    !/\.(txt|md)$/i.test(r.source)||j.state!=='paused'||
    typeof j.clarify!=='string'||!/^[a-f0-9]{64}$/.test(j.clarify)||
    !Array.isArray(s)||s.some(step=>!step)||
    (columns&&(!Array.isArray(columns)||columns.some(f=>typeof f!=='string'||fieldKey60(f)===fieldKey60(r.field)))))return null;
 const report=j.validation55?.lookup58?.report66;
 if(report)return report.state==='stopped'&&!Object.hasOwn(report,'fromJob67')&&j.review==='approved'&&
   j.ticket!==j.clarify&&j.error&&j.answer===j.error&&readReport74(j,r)&&!j.goal.includes('【用户补充】')?r:null;
 if(j.review||s.length<4||s.length>8||s.at(-2)?.op!=='reason'||s.at(-1)?.op!=='answer'||
    !s.slice(0,-2).every(step=>step?.op==='read'&&step.state==='done')||
    r.row>s.length-2||s.filter(step=>step.op==='read'&&step.path===r.source).length!==1)return null;
 return r
}
function recordSummary60(r){
 return ui31('第'+r.row+'份「'+r.source+'」的「'+r.field+'」出现在原文第'+r.lines.join('、')+'行。请核对这份文件是否只包含一条记录。',
  'File '+r.row+' (“'+r.source+'”) contains “'+r.field+'” on lines '+r.lines.join(', ')+'. Check whether this file contains just one record.')
}
function confirmRecord60(j){
 const r=recordIssue60(j),t=ui31,report=j.validation55?.lookup58?.report66;
 const stale=()=>notify(t('任务或来源已变化，请刷新后重新核对。','The task or sources changed. Refresh and check again.'),true);
 if(!r||selected!==j.id||busy||!ready()||first70()||chat47.loading||chat47.temp||chat47.broken)return stale();
 const {id,clarify:ticket}=j,epoch=chat47.epoch,folder=store.folder;
 const scope=JSON.stringify(r),text=t('第'+r.row+'份确认单条记录','File '+r.row+' confirm one record');
 // No form or default submit. Both the checkbox and the explicit button are
 // required. The service replays the conflict and checks the ticket and files.
 popup(t('核对单条记录','Review single record'),
  '<p class="note pre">'+esc(recordSummary60(r))+'</p><p>'+
  (report?esc(t('报告不采用该重复字段的任何值。本次确认不会新建「'+report.target+'」，写入前须重新审批。',
    'The report will not use either value of the repeated field. Confirming does not create “'+report.target+'”. A separate approval is required to write the file.')):
   t('本次只读核对会略过未查询的重复字段，不选用其中任何值，也不授权写入文件。以后若查询此字段，需重新选择原文行。',
    'This read-only check skips the unrequested field. No value is chosen and no file writes are authorized. A later question about this field requires a separate line choice.'))+
  '</p><p class="small">'+t('若有多条记录或无法确认，请取消。','Cancel if there are multiple records or you are unsure.')+
  (report?'':t('确认后请手动执行计划。',' After confirming, run the plan manually.'))+
  '</p><label class="tOption"><input type="checkbox" id="checked60" autocomplete="off">'+
  t('我已核对原件，这份文件只有一条记录。','I checked the original. It contains one record.')+'</label>'+
  '<div class="actionline"><button type="button" class="btn" data-a="close">'+t('取消','Cancel')+
  '</button><button type="button" class="btn primary" id="confirm60" disabled>'+(report?t('仅确认记录','Confirm record only'):t('仅本次确认','Confirm once'))+'</button></div>');
 const active=report?bindDialog74():null;
 const dialog=$('#popup'),box=$('#checked60'),button=$('#confirm60');
 box.checked=false;button.disabled=true;
 box.onchange=()=>{button.disabled=!box.checked};
 button.onclick=event=>{
  if(!event.isTrusted||!dialog.open||button!==$('#confirm60')||button.disabled||!box.checked)return;
  button.disabled=true;dialog.close();
  if(active&&!active())return;
  if(busy||!ready()||selected!==id||detail?.id!==id||detail.clarify!==ticket||
     epoch!==chat47.epoch||folder!==store.folder||scope!==JSON.stringify(recordIssue60(detail)))return stale();
  try{post('clarify',{id,ticket,text})}
  catch{notify(t('确认未送达，请重新核对。','Confirmation was not sent. Review the record again.'),true)}
 }
}
const openId=id=>taskView47(id);
// Drafts hold names and a receipt identifier in memory, never file contents.
// The service resolves and checks each file again before answering.
const source57={names:[],pending:null,reselect:false,reuse:null};
const workspaceDrafts59=new Map();
const smart57=()=>$('#mode').value==='smart'&&!chat47.temp&&!chat47.once;
const local57=name=>typeof name==='string'&&name===name.trim()&&/^[\p{L}\p{N}_ ()（）-]{1,64}\.(txt|md|html?|xlsx|docx|pdf)$/iu.test(name);
const has57=()=>source57.names.length>0||source57.reselect||!!source57.reuse;
const same57=(a,b)=>a.normalize('NFKC').toLowerCase()===b.normalize('NFKC').toLowerCase();
// A request for sources happens before a turn is saved. Keep the original
// locally, not in history, and leave the editor available for the next draft.
const source61={serial:0,pending:null,question:''};
// Only the live, rejected request can offer its text for editing. A saved
// transcript, matching error text or identical new message cannot recreate it.
let agreementEdit=null;
// Match the complete host notice. Slashes in arbitrary errors, paths and
// conversation text are content, never a language selector.
const agreementNotices=new Map([
 ['已找到原件、字段、一致条件、新文件名和正文要求。请只说明标出的这句对任务有什么影响。','I found the sources, field, condition, new filename and content. How does the highlighted part affect the task?'],
 ['已找到原件、字段、一致条件、新文件名和正文要求。还有多处说明不明确，请检查附加要求。','I found the sources, field, condition, new filename and content. Please check the additional requirements.'],
 ['核对后，什么情况下可以新建文件，里面写什么？','When may I create the file after comparing, and what should it contain?'],
 ['条件不完整或有其他要求。请分开说明来源、核对字段、一致条件和新文件名。','Review sources, field, condition and destination.'],
 ['请给每个文件名和核对字段分别加上成对的引号，例如“文件名”和“字段名”。','Use paired quotes around each filename and the field, for example “filename” and “field”.'],
 ['请明确列出 2 至 6 份不同的 TXT 或 Markdown 原件。','Name two to six distinct TXT or Markdown sources.'],
 ['请明确指定要核对的一个字段。','Specify one field to compare.'],
 ['请明确指定一个不同于原件的新文件名。','Specify one new filename distinct from the sources.'],
 ['请明确新文件是否只写原值。','Confirm whether to write only the original value.'],
 ['请明确所有原件的字段原值完全一致时才新建。','Require exact agreement across all sources.'],
 ['请先替换草稿里的占位文字。','Replace the draft placeholders first.']
].map(pair=>[pair.join(' / '),pair]));
let agreementSlot=null;
// The bridge can identify a missing part. Only these local Chinese clauses
// enter the draft, including when the controls are shown in English.
const agreementGaps=new Map([
 ['field',{label:['补充字段名','Add field name'],clause:'核对「〔填写字段名〕」。',slot:'〔填写字段名〕',
  hint:['请将〔填写字段名〕替换为原件中的字段名，再检查并发送。','Replace 〔填写字段名〕 with the field name in the sources. Review before sending.']}],
 ['target',{label:['补充新文件名','Add new filename'],clause:'输出文件名：「〔填写新文件名〕」。',slot:'〔填写新文件名〕',
  hint:['请将〔填写新文件名〕替换为新的 .txt 或 .md 文件名，再检查并发送。','Replace 〔填写新文件名〕 with a new .txt or .md filename. Review before sending.']}],
 ['body',{label:['补充“仅写原值”','Add “original value only”'],clause:'正文只写原值。'}],
 ['equality',{label:['要求全部一致','Require all values to match'],clause:'只有所有原件的原值完全一致时才新建。'}]
]);
function agreementDraft(r){
 const text=r.text.trimEnd();
 return text+(text.endsWith('。')?'':'。')+r.gap.clause
}
// The host sends UTF-16 offsets in the trimmed request. Accept only a whole
// clause, then retain offsets in the untouched textarea value for editing.
function agreementSpan(original,span){
 if(!Array.isArray(span)||span.length!==2||!span.every(Number.isSafeInteger))return null;
 const text=original.trim(),pad=original.length-original.trimStart().length;
 for(const part of text.matchAll(/[^，。！？,；;?!\r\n]+/gu)){
  const raw=part[0],phrase=raw.trim(),start=part.index+raw.length-raw.trimStart().length;
  if(phrase&&span[0]===start&&span[1]===start+phrase.length&&[...phrase].length<=200)
   return {phrase,start:pad+start,end:pad+span[1]}
 }
 return null
}
// Match the destination cues in assist.py. Establish all roles from the
// original request alone, never by trying different files as the output.
const agreementTarget=/(?:(?:新建|创建|建立|另建|建个|建(?=一个|一份|个|新文件)|生成|写入|写到|写进|写至|存入|另存为|保存为|保存到|输出到)(?:一个|一份|个)?(?:新文件)?(?:名为|叫做?|命名为)?|新文件(?:名)?(?:叫|为|是|名为|[：:])?)$/u;
const agreementQuotes={'「':'」','“':'”','‘':'’','《':'》','"':'"','\x60':'\x60'};
function agreementRoles(text,outside){
 if([...text].length>600)return null;
 const marks=Array.from(text.matchAll(/[「」“”‘’《》"\x60]/gu));
 if(marks.length<8||marks.length>16||marks.length%2)return null;
 const sources=[],names=new Set();
 let target='',field='',lastSource=0,end=0,surrounding='';
 // Every delimiter must belong to exactly one pair. In particular, never
 // skip broken or nested quotes to find a convenient subset of literals.
 for(let i=0;i<marks.length;i+=2){
  const a=marks[i],b=marks[i+1];
  if(agreementQuotes[a[0]]!==b[0])return null;
  const value=text.slice(a.index+1,b.index),prefix=text.slice(0,a.index).trimEnd();
  const role=agreementTarget.exec(prefix);
  outside?.push(text.slice(end,a.index));
  // Exclude only the matched destination cue (e.g. 创建一份叫做) from source counts.
  surrounding+=text.slice(end,role?.index??a.index)+' ';
  end=b.index+1;
  const output=role||(/(?:叫|名为)$/u.test(prefix)&&text.slice(end).trimStart().startsWith('的新文件'));
  if(!/\.(txt|md)$/i.test(value)){
   if(output||field||!/^[A-Za-z\u3400-\u9fff][\p{L}\p{N}_ -]{0,39}$/u.test(value))return null;
   field=value;continue
  }
  if(!local57(value)||[...value.slice(0,value.lastIndexOf('.'))].length>60)return null;
  const key=value.normalize('NFKC').toLowerCase().replace(/ß/g,'ss').replace(/ς/g,'σ');
  if(names.has(key)||/^(?:con|prn|aux|nul|lpt\d|com\d) *\./.test(key))return null;
  names.add(key);
  if(output){
   if(target)return null;
   target=value
  }else{
   if(lastSource&&!/^[\s、，,]*(?:和|与|及|以及|跟|还有)?\s*$/u.test(text.slice(lastSource,a.index)))return null;
   if(/(?:新建|生成|写入|写进|写到|存到|另存为|输出到|保存为|创建|名为|叫)(?:一个|一份|到)?$/u.test(prefix))return null;
   sources.push(value);lastSource=end
  }
 }
 if(!field||!target||sources.length<2||sources.length>6)return null;
 // Reject unquoted filenames, unsupported delimiters and conflicting counts.
 surrounding+=text.slice(end);
 outside?.push(text.slice(end));
 if(/[^\u3400-\u9fff0-9\s，。、！？,；：:;?!]/u.test(surrounding))return null;
 const counts={二:2,两:2,三:3,四:4,五:5,六:6};
 for(const [,n] of surrounding.matchAll(/([一二两三四五六七八九十\d]+)(?:份|个文件|个文档|个原件|边|处)/gu)){
  if(counts[n]!==sources.length&&n!==String(sources.length))return null
 }
 return {sources,field,target}
}
// Reconstruct the same literal-free choices as assist._fragments. In
// particular a quoted filename or a truncated condition is never evidence.
function checkedInterpretation(r,m){
 const pair=m.evidence;
 if(!r.span||m.draft!==''||m.reason!=='clarify'||!Array.isArray(pair)||pair.length!==2)return null;
 const [match,value]=pair;
 if(match===value||![match,value].every(s=>typeof s==='string'&&s.length>=2&&s.length<=100)||
    !/一致|相同|一样|相等|相符|吻合/u.test(match))return null;
 const outside=[],roles=agreementRoles(r.text.trim(),outside);
 if(!roles)return null;
 const phrases=outside.flatMap(s=>s.split(/[，。、！？,；：:;?!\r\n]/u).map(v=>v.trim()));
 if(!phrases.includes(match)||!phrases.includes(value))return null;
 const verb='(?:写[入进到至]?|抄录?|放|保留|留|填)';
 const body=new RegExp(verb+'\\s*(?:一次|一遍)?\\s*(?:这个|该|这项)?\\s*(?:原值|原始值)|'+
  '(?:原值|原始值)\\s*(?:照原样|按原样|原样)?\\s*(?:只|仅|单独)?\\s*'+verb,'u');
 return body.test(value)?{...roles,match,value}:null
}
function checkedAgreement(r,draft){
 const limit=$('#prompt').maxLength;
 if(typeof draft!=='string'||!draft||limit>=0&&draft.length>limit)return null;
 const roles=agreementRoles(r.text.trim());
 if(!roles)return null;
 const {sources,field,target}=roles;
 const expected='读取'+sources.map(n=>'「'+n+'」').join('、')+'，核对「'+field+'」，仅当原值完全相同时，写入新文件「'+target+'」，只写原值。';
 return draft===expected?{...roles,draft:expected}:null
}
function agreementSummary({sources,field,target,draft}){
 const t=ui31,literal=value=>'<bdi>'+esc(value)+'</bdi>';
 const row=(label,value)=>'<dt>'+label+'</dt><dd>'+value+'</dd>';
 return '<div class="note agreementReview" role="status"><b>'+t('待核对的建议','Suggested request')+'</b>'+
  '<dl id="agreementRoles">'+
   row(t('来源','Sources'),sources.map(literal).join(t('、',', ')))+
   row(t('字段','Field'),literal(field))+
   row(t('条件','Condition'),t('所有来源的原值完全相同时才新建。','Create only if the original values match exactly across all sources.'))+
   row(t('新文件','New file'),literal(target))+
   row(t('正文','Contents'),t('只写一次原值。','Write the original value once and nothing else.'))+
  '</dl><div class="pre" id="agreementDraft" lang="zh-CN">'+esc(draft)+'</div><small>'+
  t('请对照原请求核对以上内容。确认后可填入空白草稿，再手动发送并审批新计划。填入草稿不会新建文件。',
    'Check these details against your request. Fill the empty draft, then send it yourself and approve the new plan. Filling the draft creates no file.')+
  '</small></div>'
}
// Keep only local copy for the first correlated empty reply. Never render
// host error details, or infer why a draft failed the UI's own checks.
const agreementReasons=new Map([
 ['unavailable',['整理会话已变更或已过期。','The review session changed or expired.']],
 ['service',['本机模型请求失败。','The request to the local model failed.']],
 ['declined',['本机模型未给出完整建议。','The local model did not provide a complete suggestion.']],
 ['abstained',['本机模型未能确认这条请求的含义。','The local model could not confirm what this request means.']],
 ['roles',['建议中的文件或字段与原请求不符。','The suggested files or field do not match your original request.']],
 ['evidence',['建议的依据与原请求不符。','The evidence for the suggestion does not match your original request.']]
]);
function agreementFailure(reason){
 const t=ui31;
 const message=reason?'<b id="agreementReason">'+t(...reason)+'</b><small>'+
  t('点击“编辑原请求”可将原文填回空白草稿。检查后需手动发送。',
    'Choose “Edit original request” to restore the text to an empty draft. Review it and send it yourself.')+'</small>':
  t('未获得可核对的建议。请编辑原请求，给每个来源文件名、字段名和新文件名分别加上成对的引号，并说明仅当所有原值完全相同时才新建，只写一次原值。',
    'No suggestion available. Edit your original request. Quote each source filename, the field and the new filename separately. Specify that all values must match exactly before creating the file and writing only the original value once.');
 return '<div class="note agreementReview" role="status">'+message+'</div>'
}
function clarificationNote(r){
 const t=ui31,review=r.received;
 const row=(label,value)=>'<dt>'+label+'</dt><dd><bdi>'+esc(value)+'</bdi></dd>';
 let html='<b>'+t('这句还需确认','This part needs clarification')+'</b>'+
  '<div class="pre" id="agreementSpan"><bdi>'+esc(r.span.phrase)+'</bdi></div>';
 if(review){
  html+='<b>'+t('本机核对结果（只读）','Local interpretation (read-only)')+'</b><dl id="agreementRoles">'+
   row(t('来源','Sources'),review.sources.join(t('、',', ')))+
   row(t('字段','Field'),review.field)+row(t('新文件','New file'),review.target)+
   row(t('一致条件原文','Match evidence'),review.match)+row(t('写入要求原文','Copy evidence'),review.value)+'</dl>'
 }else if(r.failed){
  html+='<b id="agreementReason">'+(r.reason?t(...r.reason):
   t('未能核实本机模型的理解。','The local interpretation could not be verified.'))+'</b>'
 }
 return '<div class="note agreementReview" role="status">'+html+'<small>'+
  t('请对照原请求核对所有限制。编辑时会选中上面这句。核对不会改写草稿、发送请求、写入文件或审批任务。',
    'Check every constraint against your original request. Editing selects the passage above. This check leaves your draft unchanged and does not submit a task, write files or approve anything.')+
  '</small></div>'
}
function clearAgreement(){
 clearTimeout(agreementEdit?.timer);
 agreementEdit=null;
 $('#agreementActions')?.remove()
}
function finishAgreement(r){
 // A result and its completion are separate host messages. Recheck the
 // composer before publishing even when a valid result already arrived.
 if(r.autoSuggestion&&r.reviewing){
  syncAgreementEdit();
  if(agreementEdit!==r)return
 }
 clearTimeout(r.timer);
 r.reviewing=false;r.token='';
 r.suggestion=!r.clarify&&r.received||'';
 r.failed=!r.received
 if(r.clarify&&r.received&&r.error)r.error.agreementNotice=[
  '已核对文件和字段。请确认标出的原话对任务有什么影响。尚未读取文件。',
  'Files and field identified. Check how the highlighted passage affects the request. No files have been read.']
 if(r.autoSuggestion&&r.error)r.error.agreementNotice=r.suggestion?[
  '已按原话整理好建议。请核对后再使用，尚未读取文件。',
  'I’ve prepared a suggestion based on your original request. Review it before use. No files have been read.']:
  agreementNotices.get(r.error.text)
}
// Capture eligibility at send time. Returning to an empty draft, switching
// focus back or withdrawing a queued message cannot revive an automatic offer.
function skipAutoSuggestion(){
 const r=agreementEdit;
 if(!r?.fresh)return;
 r.fresh=null;
 // The host still owns busy. Forget the pending suggestion and its timer,
 // leaving the current draft untouched until the host completes the review.
 if(r.autoSuggestion&&r.reviewing)clearAgreement()
}
document.addEventListener('focusin',ev=>{
 const fresh=agreementEdit?.fresh;
 if(fresh&&ev.target!==fresh.focus)skipAutoSuggestion()
});
function cleanAgreementInput(r){
 const p=$('#prompt');
 return !r.edited&&!composing86&&!$('#popup').open&&!$('#preview').checked&&!p.value&&!p.readOnly
}
function freshSuggestion(r){
 return r.fresh&&r.fresh.serial===queue97.serial&&r.id===''&&!chat47.data&&!view47.status?.root&&
  messages.length===2&&(r.fresh.focus!==$('#prompt')||document.activeElement===r.fresh.focus)
}
// Spend either offer once, after the original ask settles. Only a verified
// suggestion can expose the existing manual fill button. Checks stay read-only.
function checkPendingInterpretation(){
 const r=agreementEdit;
 if(!r?.checkNow&&!r?.suggestNow)return;
 const suggest=r.suggestNow;
 r.checkNow=r.suggestNow=false;
 syncAgreementEdit();
 if(agreementEdit!==r||busy||r.reviewing||r.expired||!r.token||r.gap||
    r.id||!r.error||!cleanAgreementInput(r)||!agreementRoles(r.text.trim()))return;
 if(suggest){
  if(busy!==false||r.clarify||r.span||!freshSuggestion(r))return;
  r.autoSuggestion=true
 }else if(!r.clarify||!r.span)return;
 r.reviewing=true;
 r.timer=setTimeout(expireAgreement,60000,r.request);
 busy=true;phase=suggest?ui31('正在本机整理请求','Preparing a suggestion locally'):
  ui31('正在本机核对原话','Checking the original request locally');
 try{post('reviewAgreement',{request61:r.request,thread47:r.id,reviewToken:r.token})}
 catch{busy=false;phase='';finishAgreement(r)}
}
function expireAgreement(request){
 const r=agreementEdit;
 if(!r?.reviewing||r.request!==request)return;
 r.received='';r.reason=null;finishAgreement(r);
 // A missing host completion must not unlock sending or a different task.
 r.expired=busy;
 draw()
}
function receiveAgreement(m){
 syncAgreementEdit();
 const r=agreementEdit;
 if(!busy||!r?.reviewing||r.received!==undefined||m.request61!==r.request||
    m.thread47!==r.id||m.reviewToken!==r.token)return;
 // A success on the automatic path has exactly one result: the fixed draft.
 // A reason, read-only evidence or another payload cannot accompany it.
 const conflict=r.autoSuggestion&&Object.keys(m).some(k=>!['type','request61','thread47','reviewToken','draft'].includes(k));
 r.received=r.clarify?checkedInterpretation(r,m):
  conflict||m.reason==='clarify'||'evidence' in m?null:checkedAgreement(r,m.draft);
 if(m.draft==='')r.reason=agreementReasons.get(m.reason)
}
function agreementActions(message){
 const r=agreementEdit,t=ui31;
 if(!r?.error||r.bubble!==message||busy&&!r.expired)return '';
 if(r.reviewing)return '<small id="agreementActions" role="status">'+(r.clarify?
  t('正在本机核对理解…','Checking the interpretation locally…'):t('正在本机整理请求…','Preparing a suggestion locally…'))+'</small>';
 const action=(id,text)=>btn('editAgreement',text,'','','type="button" data-id="'+r.request+'" id="'+id+'"');
 const review=r.span?clarificationNote(r):r.suggestion?agreementSummary(r.suggestion):r.failed?agreementFailure(r.reason):'';
 return '<div id="agreementActions">'+review+'<div class="actionline">'+
  action('editAgreement',t('编辑原请求','Edit original request'))+
  (r.gap?action('fillAgreement',t(...r.gap.label)):r.token?action('reviewAgreement',r.span?
   t('本机核对理解','Check interpretation locally'):t('本机模型整理','Suggest with local model')):
   r.suggestion?action('useAgreement',t('填入空白草稿','Fill empty draft')):'')+'</div></div>'
}
function syncAgreementEdit(){
 const r=agreementEdit,h=chat47,q=queue97,button=$('#editAgreement');
 if(!r)return;
 const pending=source61.pending===r;
 if(page!=='chat'||selected||!smart57()||!ready()||first70()||stopped92||recordingState()||
    (r.autoSuggestion&&r.reviewing&&(!cleanAgreementInput(r)||!freshSuggestion(r)))||
    h.loading||h.broken||h.id!==r.id||h.epoch!==r.epoch||!r.folder||store.folder!==r.folder||
    (h.id&&(h.data?.id!==h.id||h.folder59!==r.folder))||has57()||source57.pending||source61.question||
    retry71||r.pick||source61.serial!==r.request||q.wait.length||r.bubble.text.trim()!==r.text.trim()||
    (q.active&&(q.active.stop||q.active.lane!==q.visible))||
    (pending?!busy:(busy&&!r.reviewing&&!r.expired)||source61.pending||q.active||!r.error)||
    (r.error?messages.at(-2)!==r.bubble||messages.at(-1)!==r.error:messages.at(-1)!==r.bubble)){
  clearAgreement();
  return
 }
 if(!button||pending)return;
 const p=$('#prompt'),fill=$('#fillAgreement,#reviewAgreement,#useAgreement');
 button.disabled=!!p.value||p.readOnly;
 if(fill)fill.disabled=button.disabled;
 button.textContent=button.disabled?ui31('清空草稿后可编辑原请求','Clear the draft to edit the original request'):
  ui31('编辑原请求','Edit original request')
}
function editOriginalRequest(ev,button){
 syncAgreementEdit();
 const r=agreementEdit,p=$('#prompt');
 if(!ev.isTrusted||!r?.error||r.reviewing||busy&&!r.expired||!button.isConnected||button.disabled||
    button.dataset.id!==String(r.request)||composing86||$('#popup').open||p.readOnly||p.value)return;
 if(button===$('#reviewAgreement')&&r.token&&!r.gap&&!busy){
  r.reviewing=true;
  r.timer=setTimeout(expireAgreement,60000,r.request);
  try{post('reviewAgreement',{request61:r.request,thread47:r.id,reviewToken:r.token})}
  catch{finishAgreement(r)}
  draw();return
 }
 const fill=!r.clarify&&button===$('#fillAgreement')&&r.gap;
 if(fill)p.value=agreementDraft(r);
 else if(!r.clarify&&button===$('#useAgreement')&&r.suggestion&&!busy){
  const draft=r.suggestion.draft;
  if(r.bubble.text.trim()!==r.text.trim()||!checkedAgreement(r,draft)||$('#agreementDraft')?.textContent!==draft){
   r.received=null;finishAgreement(r);draw();return
  }
  p.value=draft
 }
 else if(button===$('#editAgreement'))p.value=r.text;
 else return;
 clearAgreement();
 if(r.span)p.setSelectionRange(r.span.start,r.span.end);
 else if(fill&&r.gap.slot){
  const start=p.value.lastIndexOf(r.gap.slot);
  p.setSelectionRange(start,start+r.gap.slot.length);
  agreementSlot={gap:r.gap,epoch:r.epoch,folder:r.folder}
 }
 renderSources57()
}
// A pointer click can restore the text without taking focus from the editor.
document.addEventListener('mousedown',ev=>{
 if(ev.button===0&&ev.target.closest('#agreementActions button'))ev.preventDefault()
});
// A transient hint, never a grant. Keep the original text on the host and
// never infer a retry by inspecting an error string or a historical reply.
let retry71=null;
function collision75(turn){
 return turn?.job===null&&typeof turn.ask==='string'&&!!turn.ask.trim()&&
  typeof turn.reply==='string'&&!!turn.reply.trim()&&
  (turn.files===undefined||Array.isArray(turn.files)&&!turn.files.length)
}
function pair75(view){
 const rows=view?.turns;
 if(!Array.isArray(rows)||rows.length<2||!Array.isArray(view.jobs)||view.memory48?.paused)return '';
 const prior=rows.at(-2),gap=rows.at(-1);
 if(!collision75(gap)||!Number.isSafeInteger(gap.seq)||!Number.isSafeInteger(prior?.seq)||prior.seq<1||
    prior.seq>=gap.seq||!Number.isSafeInteger(prior.job)||prior.job<1||prior.reply!==''||
    view.jobs.at(-1)!==prior.job||view.jobs.indexOf(prior.job)!==view.jobs.length-1||
    (view.memory48?.omitted&&(!Array.isArray(view.memory48.omitted)||view.memory48.omitted.some(n=>n===prior.seq||n===gap.seq))))return '';
 return JSON.stringify([prior.job,prior.seq,prior.ask,gap.seq,gap.ask,gap.reply])
}
function expireName75(request,delay=300000){
 // Only keep the numeric request ID in the timer, never the transcript.
 setTimeout(()=>{if(retry71?.request75===request){retry71=null;enable()}},delay)
}
// Accept a one-time name hint from a live save only. Refreshes can revoke
// the hint, never grant it or change the associated question.
function namingKey71(view){
 const rows=view?.turns,last=Array.isArray(rows)&&rows.at(-1);
 if(!last||!collision75(last)||!Number.isSafeInteger(last.seq)||last.seq<1||
    !Array.isArray(view.jobs)||view.memory48?.paused||view.reuse59||Object.hasOwn(view,'retry75')||
    (Object.hasOwn(view,'retry71')&&view.retry71!==true)||
    (view.memory48?.omitted!==undefined&&(!Array.isArray(view.memory48.omitted)||view.memory48.omitted.includes(last.seq))))return '';
 return JSON.stringify([view.id,last.seq,last.ask,last.reply,view.jobs])
}
function namingKey78(view,scope){
 const meta=view?.naming78;
 if(!view||Object.hasOwn(view,'missing82')||
    (Object.hasOwn(view,'naming78')&&(!meta||Object.keys(meta).length!==2||meta.table!==scope.table||
      !Array.isArray(meta.names)||meta.names.length!==scope.names.length||meta.names.some((n,i)=>n!==scope.names[i]))))return '';
 return namingKey71(view)
}
function namingKey82(view,ext){
 if(!view||Object.hasOwn(view,'naming78')||Object.hasOwn(view,'missing82')!==Object.hasOwn(view,'retry71')||
    (Object.hasOwn(view,'missing82')&&view.missing82!==ext))return '';
 return namingKey71(view)
}
function receivedName78(view){
 const p=source57.pending,h=chat47,scope=view.naming78;
 if(!p||p.failed||p.reuse||p.edited||$('#prompt').value||!busy||!smart57()||first70()||
    page!=='chat'||selected||has57()||h.loading||h.broken||p.id!==h.id||p.epoch!==h.epoch||p.folder!==store.folder||
    !store.folder||typeof view.id!=='string'||!/^[a-f0-9]{32}$/.test(view.id)||
    (p.id&&(p.id!==view.id||h.folder59!==store.folder))||view.retry71!==true||
    !scope||typeof scope.table!=='boolean'||p.names.length<2||p.names.length>6||
    !p.names.every((name,i)=>local57(name)&&/\.(md|txt)$/i.test(name)&&!p.names.slice(0,i).some(s=>same57(s,name))))return;
 const naming78={names:p.names.slice(),table:scope.table},key=namingKey78(view,naming78);
 const last=view.turns?.at(-1),delay=p.expires78-Date.now();
 if(!key||last.ask.trim()!==p.text.trim()||last.seq<=p.previous78||!(delay>0&&delay<=300000))return;
 const request75=++source61.serial;
 retry71={id:view.id,epoch:h.epoch,folder:p.folder,seq:last.seq,expires:p.expires78,notice:true,
  naming78,key,request75};
 expireName75(request75,delay)
}
function receivedName71(view){
 retry71=null;
 if(Object.hasOwn(view,'naming78'))return receivedName78(view);
 const p=source61.pending,h=chat47,last=Array.isArray(view.turns)&&view.turns.at(-1),report=Object.hasOwn(view,'retry75');
 if(view.retry71!==true||!busy||!p||p.id!==h.id||p.epoch!==h.epoch||p.folder!==store.folder||
    !smart57()||selected||has57()||!view.id||last?.job||!Number.isSafeInteger(last?.seq)||
    last.seq<1||typeof last.reply!=='string'||!last.reply.trim())return;
 if(p.missing82||Object.hasOwn(view,'missing82')){
  const ext=view.missing82,delay=p.expires82-Date.now();
  if((ext!=='.txt'&&ext!=='.md')||p.missing82!==ext||page!=='chat'||h.loading||h.broken||
     p.edited||$('#prompt').value||!store.folder||typeof view.id!=='string'||!/^[a-f0-9]{32}$/.test(view.id)||
     (p.id&&(p.id!==view.id||h.folder59!==store.folder))||last.seq<=(p.turn75||0)||
     !(delay>0&&delay<=300000))return;
  const key=namingKey82(view,ext);
  if(!key||last.ask!==p.text)return;
  retry71={id:view.id,epoch:h.epoch,folder:p.folder,seq:last.seq,expires:p.expires82,
   missing82:ext,key,request75:p.request};
  expireName75(p.request,delay);return
 }
 if(report){
  const prior=view.turns.at(-2);
  if(view.retry75!==true||first70()||page!=='chat'||h.id!==view.id||h.folder59!==store.folder||
     !pair75(view)||prior.job!==p.parent75||prior.seq!==p.turn75||
     last.ask!==p.bubble.text)return
 }else if(last.ask!==p.text)return;
 retry71={id:view.id,epoch:h.epoch,folder:p.folder,seq:last.seq,expires:Date.now()+300000,notice:true}
 if(report){
  retry71.report=pair75(view);retry71.edited=!!(p.edited||$('#prompt').value);
  retry71.request75=p.request;expireName75(p.request)
 }
}
function waitingName71(){
 const r=retry71,h=chat47;
 if(!r)return false;
 const staleReport=(r.report||r.naming78)&&((r.edited&&!busy)||first70()||page!=='chat'||h.loading||h.data?.id!==r.id||
    (r.naming78?namingKey78(h.data,r.naming78)!==r.key:pair75(h.data)!==r.report));
 const staleText=r.missing82&&(r.edited||page!=='chat'||h.loading||!smart57()||h.folder59!==r.folder||
   namingKey82(h.data,r.missing82)!==r.key);
 if(staleText||staleReport||Date.now()>=r.expires||r.id!==h.id||r.epoch!==h.epoch||r.folder!==store.folder||
    h.data?.turns?.at(-1)?.seq!==r.seq||h.temp||h.once||h.broken||selected){
  retry71=null;return false
 }
 return page==='chat'&&!busy&&!h.loading&&!recordingState()&&!source57.pending&&!has57()&&
  smart57()&&(first70()?canWrite70():ready())
}
function nameHint71(){
 const t=ui31,editing=!!$('#prompt').value,report=!!retry71?.report,scope=retry71?.naming78;
 const format=scope?.table?t('Markdown 表格（.md）','Markdown table (.md)'):t('普通报告（.txt 或 .md）','Plain report (.txt or .md)');
 const ext=retry71?.missing82;
 const heading=ext?t('请填写新文件名','Name the new file'):scope?t('请填写报告文件名','Name the report'):report?t('报告文件名已占用','Report name in use'):t('文件名已占用','Name in use');
 const message=ext?t('保留原文。请用 '+ext+' 结尾，不含路径，或回复「取消保存」。',
   'Your text stays unchanged. Use a name ending in '+ext+' without a path, or reply “Cancel this save.”'):
   scope?format+' · '+scope.names.map((name,i)=>(i+1)+'. '+esc(name)).join(' ｜ '):
   report?t('只改报告文件名，保留上次核对结果。也可回复「取消保存」。',
   'Only the report name changes. The comparison stays the same. You can also reply “Cancel this save.”'):
   t('填好新文件名后发送，或回复「取消保存」。','Send a different name or reply “Cancel this save.”');
 return '<div class="scope59" role="status"><b>'+heading+'</b><small>'+message+'</small>'+
  (editing?'':'<button type="button" class="reuse59" data-fill71="name">'+t('填写新文件名','Fill in a new name')+'</button>'+
   '<button type="button" class="clear57" data-fill71="cancel">'+t('填入取消指令','Fill in cancellation')+'</button>')+'</div>'
}
function needsFiles61(m){
 const p=source61.pending;
 if(p&&m.pick61===true&&m.request61===p.request&&m.thread47===p.id)p.pick=true
}
function settle61(offline=false){
 const pending=source61.pending;
 source61.pending=null;
 if(!pending||(!pending.pick&&!offline)||pending.id!==chat47.id||pending.epoch!==chat47.epoch||
    pending.folder!==store.folder||chat47.temp||chat47.once||selected)return;
 const p=$('#prompt'),index=messages.indexOf(pending.bubble);
 if(index>=0)messages.splice(index,1);
 if(!pending.edited&&!p.value&&!has57()&&smart57())p.value=pending.text;
 if(pending.pick)source61.question=pending.text;
 renderSources57()
}
function pickerHint61(){
 if(!source61.question||!smart57()||busy||selected||chat47.loading||chat47.broken||
    source57.reselect||source57.reuse||source57.pending)return '';
 const t=ui31,p=$('#prompt');
 // Restoring text is an explicit action, independent of picking new files.
 if(!p.value)return '<button type="button" data-restore61>'+t('恢复待选来源的提问','Restore question awaiting files')+'</button>';
 if(source57.names.length)return '';
 if(p.value.trim()!==source61.question.trim())return '<small>'+
  t('上次提问需要补充说明。已保留当前输入，清空后可恢复上次提问。','The last question needs clarification. Your edits are kept. Clear the input to restore that question.')+'</small>';
 return '<button type="button" class="reuse59" data-pick61>'+ic('file')+t('选择来源','Choose files')+'</button><small>'+
  t('请选择要读取的文件，或改写问题后再发送。原样新建时，请用引号标出正文。','Select files or rephrase your question before sending again. To create a file from your text, quote the exact text.')+'</small>'
}
$('#prompt').addEventListener('input',()=>{
 skipAutoSuggestion();
 if(agreementEdit)syncAgreementEdit();
 if(typeof syncChat86==='function')syncChat86();
 if(source61.pending)source61.pending.edited=true;
 if(source57.pending)source57.pending.edited=true;
 if(busy&&(retry71?.report||retry71?.naming78||retry71?.missing82))retry71.edited=true;
 if(source61.question||retry71||agreementSlot)renderSources57();
 else refreshRoute88()
});
// A saved excerpt, prior answer or list of files alone cannot enable a follow-up.
// Only the latest verified turn of this conversation can offer a read-only scope.
function offer59(){
 if(first70())return null;
 const h=chat47,view=h.data,r=view?.reuse59,last=Array.isArray(view?.turns)&&view.turns.at(-1);
 if(!smart57()||!h.id||h.loading||h.broken||!store.folder||h.folder59!==store.folder||
    !r||view.id!==h.id||!last||last.seq!==r.turn||last.job!==r.job||(selected&&selected!==r.job)||
    view.memory48?.paused||view.memory48?.omitted?.includes(r.turn)||
    !Number.isSafeInteger(r.turn)||r.turn<1||!Number.isSafeInteger(r.job)||r.job<1||
    typeof r.token!=='string'||!/^[a-f0-9]{64}$/.test(r.token)||
    !Array.isArray(r.names)||r.names.length<2||r.names.length>6||
    !r.names.every((n,i)=>local57(n)&&/\.(md|txt)$/i.test(n)&&!r.names.slice(0,i).some(v=>same57(v,n))))return null;
 return r
}
function sameScope59(r,active){
 if(!r||!active||active.id!==chat47.id||active.folder!==store.folder||
    r.turn!==active.turn||r.job!==active.job||r.token!==active.token||
    r.names.length!==active.names.length||r.names.some((v,i)=>v!==active.names[i]))return false;
 let previous=-1;
 return source57.names.every(name=>{
  const i=r.names.indexOf(name);
  if(i<=previous)return false;
  previous=i;return true
 })
}
function reuseProblem59(){
 const active=source57.reuse,t=ui31;
 if(!active)return '';
 if(!sameScope59(offer59(),active))return t('上轮来源已失效，请取消沿用后重新选择。','Previous sources are no longer valid. Cancel reuse and choose again.');
 if(source57.names.length<2)return t('沿用需至少两份来源。请取消沿用后重新选择。','Reuse requires at least two files. Cancel reuse and choose again.');
 if(source57.names.some(name=>!store.files.includes(name)))return t('部分来源不可用，请刷新或移除。','Some sources are unavailable. Refresh or remove them.');
 if(active.confirm)return t('请重新确认本轮只读来源。','Reconfirm the read-only sources for this request.');
 return ''
}
function reuseLabel59(){
 const r=offer59(),active=source57.reuse,t=ui31;
 if(!active&&(has57()||!r||busy||source57.pending))return '';
 const note=t('只读，发送时重新核对原件。原件有变会停止。','Read-only. Originals are rechecked on send. Changes stop the request.');
 if(!active)return '<button type="button" class="reuse59" data-reuse59>'+ic('book')+
  t('沿用上轮 '+r.names.length+' 份来源','Reuse '+r.names.length+' previous sources')+'</button><small>'+note+'</small>';
 const question=reuseProblem59();
 const confirm=active.confirm&&sameScope59(r,active)&&source57.names.length>=2&&source57.names.every(n=>store.files.includes(n));
 return '<div class="scope59">'+(confirm?'<button type="button" class="reuse59" data-reuse59>'+t('确认沿用','Confirm reuse')+'</button>':
  '<b>'+t('沿用上轮来源 · 只读','Read-only follow-up')+'</b>')+'<small>'+esc(question||note)+'</small></div>'
}
function chooseReuse59(){
 const r=offer59(),active=source57.reuse;
 if(!r||busy||source57.pending||(!active&&has57())||(active&&(!active.confirm||!sameScope59(r,active))))return;
 if(active){
  if(source57.names.length<2||source57.names.some(n=>!store.files.includes(n)))return;
  active.confirm=false
 }else{
  source57.names=r.names.slice();
  source57.reuse={id:chat47.id,folder:store.folder,turn:r.turn,job:r.job,token:r.token,names:r.names.slice()}
 }
 enable();render47();$('#prompt').focus()
}
function noMix59(){
 notify(ui31('沿用时只能移除来源。要添加新文件，请先取消沿用。','During reuse, sources can only be removed. Cancel reuse before adding files.'),true)
}
function warn57(){
 notify(ui31('来源仅限智能模式。请先移除来源，再切换模式。','Sources require Smart mode. Remove them before switching modes.'),true)
}
function renderSources57(){
 if(agreementEdit)syncAgreementEdit();
 if(typeof syncChat86==='function')syncChat86();
 refreshRoute88();
 const box=$('#attachments57'),t=ui31,files=source57.names;
 const parked=!selected&&!chat47.id&&!chat47.temp&&!chat47.once&&!source57.pending&&chat47.drafts.get('');
 let html='';
 if(source57.reselect)html='<small>'+t('工作区已切换，请重新选择来源。','Workspace changed. Select your sources again.')+'</small>';
 if(files.length)html='<small>'+t('来源 ','Sources ')+files.length+'/6</small>'+files.map((name,i)=>{
  const lost=!store.files.includes(name);
  const label=t('移除来源 ','Remove source ')+(i+1)+' · '+name;
  const stale=lost?t(' · 不可用',' · Unavailable'):'';
  return '<button type="button" data-remove57="'+i+'" class="'+(lost?'stale57':'')+'" title="'+esc(label+stale)+'" aria-label="'+esc(label+stale)+'">'+
   '<small>'+(i+1)+'</small>'+ic('file')+'<span>'+esc(name)+'</span>'+stale+ic('close')+'</button>'
 }).join('');
 if(files.length>1||source57.reselect||source57.reuse)html+='<button type="button" class="clear57" data-remove57="all">'+
  (source57.reuse?t('取消沿用','Cancel reuse'):t('清除来源','Clear sources'))+'</button>';
 html=waitingName71()?nameHint71():pickerHint61()+reuseLabel59()+html;
 // Keep placeholder instructions above the draft until the slot is replaced.
 const slot=agreementSlot;
 if(slot){
  if(html||page!=='chat'||selected||busy||stopped92||!smart57()||chat47.epoch!==slot.epoch||
     store.folder!==slot.folder||!$('#prompt').value.includes(slot.gap.slot))agreementSlot=null;
  else html='<small id="agreementSlot" role="status">'+esc(t(...slot.gap.hint))+'</small>'
 }
 if(!html&&parked&&parked.folder===store.folder)html='<button type="button" data-restore57>'+t('恢复未发送的草稿','Restore unsent draft')+'</button>';
 // Metrics refresh often. Preserve focus and scroll when the list hasn't changed.
 if(box._html57!==html){box.innerHTML=html;box._html57=html;box.hidden=!html}
}
function addSource57(name){
 if(first70())return false;
 const t=ui31,names=source57.names;
 if(source57.reuse){noMix59();return false}
 if(chat47.loading||chat47.temp||chat47.once||source57.pending){
  notify(t('请在普通对话中完成当前操作后再选择来源。','Finish the current action in a regular chat before adding sources.'),true);return false
 }
 if(!store.files.includes(name)){notify(t('文件列表已变更，请刷新。','File list changed. Refresh and try again.'),true);return false}
 if(!smart57()){
  const p=$('#prompt'),value=english31()?(p.value?', “':'Read “')+name+'”':(p.value?'、“':'读取“')+name+'”';
  if(p.value.length+value.length>p.maxLength){notify(t('输入框剩余长度不足。','Message too long.'),true);return false}
  p.value+=value;return true
 }
 if(!local57(name)){notify(t('请选择工作区根目录内支持的文档。','Choose a supported document at the workspace root.'),true);return false}
 if(names.some(n=>same57(n,name))){notify(t('这份来源已选中。','This source is already attached.'));return false}
 if(names.length>=6){notify(t('最多选择六份来源。','You can attach up to six sources.'),true);return false}
 names.push(name);source57.reselect=false;renderSources57();
 $('#attachments57').querySelector('[data-remove57="'+(names.length-1)+'"]')?.scrollIntoView({block:'nearest'});
 return true
}
function editSources57(e){
 const b=e.target.closest('button');
 if(!b||source57.pending)return;
 const p=$('#prompt'),t=ui31;
 if(b.hasAttribute('data-fill71')){
  if(!waitingName71()||p.value)return;
  const name=b.dataset.fill71==='name',prefix=t('新文件名是“','New filename: "');
  p.value=name?prefix+(retry71.missing82||'')+t('”。','".'):t('取消保存。','Cancel this save.');
  const caret=name?prefix.length:p.value.length;
  renderSources57();p.focus();p.setSelectionRange(caret,caret);return
 }
 if(b.hasAttribute('data-pick61')||b.hasAttribute('data-restore61')){
  if(!pickerHint61())return;
  if(b.hasAttribute('data-pick61')){
   if(p.value.trim()===source61.question.trim())attach()
  }else if(!p.value){p.value=source61.question;renderSources57()}
  return
 }
 if(b.hasAttribute('data-reuse59')){chooseReuse59();return}
 if(b.hasAttribute('data-restore57')){
  const saved=chat47.drafts.get('');
  if(!saved||chat47.temp||chat47.once||selected||chat47.id||saved.folder!==store.folder)return;
  if(p.value){notify(t('请先处理当前输入，再恢复草稿。','Finish or clear the current message before restoring.'));return}
  p.value=saved.text;source57.names=saved.names.slice();source57.reselect=saved.reselect;
  source61.question=saved.question61||'';
  $('#mode').value='smart';$('.preview').hidden=false;chat47.drafts.delete('')
 }else if(b.dataset.remove57==='all'){
  source57.names=[];source57.reselect=false;source57.reuse=null
 }else if(b.dataset.remove57!==undefined){
  source57.names.splice(Number(b.dataset.remove57),1)
 }
 enable();render47();p.focus()
}
$('#attachments57').addEventListener('click',editSources57);
function settle57(success){
 const pending=source57.pending;
 if(!pending)return;
 source57.pending=null;
 const p=$('#prompt');p.readOnly=false;
 if(!success&&pending.epoch===chat47.epoch&&pending.id===chat47.id&&pending.folder===store.folder){
  p.value=pending.text;source57.names=pending.names;
  source61.question=pending.question61;
  source57.reuse=pending.reuse?{...pending.reuse,confirm:true}:null;
  if(messages.at(-1)===pending.bubble)messages.pop()
 }
 renderSources57()
}
function workspace57(next){
 if(!store.folder||store.folder===next.folder)return;
 const changed=has57()||!!source57.pending,unanswered=!!source61.pending;
 forgetPicker83(true);
 // Park unsent drafts with their own workspace. Reopening a saved draft never
 // constitutes permission to read it, even when both folders have the same names.
 settle61(true);settle57(false);draft47();
 workspaceDrafts59.set(store.folder,chat47.drafts);
 chat47.drafts=workspaceDrafts59.get(next.folder)||new Map();
 workspaceDrafts59.delete(next.folder);
 if(chat47.id||selected||chat47.temp||source61.question||unanswered)startView47('',chat47.temp);
 else{chat47.epoch++;chat47.loading=false;source57.names=[];source57.reselect=changed;source57.reuse=null}
 chat47.once=null;chat47.folder59=null;
 if(changed)notify(ui31('已切换工作区，请重新选择来源。','Workspace changed. Select your sources again.'),true)
}
// Name-list refresh only. No path, text, task ID or permission leaves this
// dialog. A request belongs to one opening of one picker in one workspace.
let picker83=null,serial83=0;
function pickerContext83(){
 return JSON.stringify([page,store.folder,selected,chat47.id,chat47.epoch,$('#mode').value,english31()])
}
function forgetPicker83(close=false){
 const p=picker83;
 if(!p)return;
 picker83=null;template='';
 if(p.pending)clearTimeout(p.timer);
 if(close&&p.dialog.open&&p.button===$('#refreshFiles83'))p.dialog.close()
}
$('#popup').addEventListener('close',()=>{if(!$('#popup').open)forgetPicker83()});
function currentPicker83(){
 const p=picker83;
 if(!p)return null;
 if(!p.dialog.open||p.button!==$('#refreshFiles83')||p.list!==$('#list83')||p.kind!==template||
    first70()||chat47.loading||chat47.temp||chat47.once||source57.reuse||source57.pending||
    p.context!==pickerContext83()){
  forgetPicker83(true);return null
 }
 return p
}
function validName83(name){
 if(typeof name!=='string'||!name||name.length>361)return false;
 const dir=name.endsWith('/'),path=dir?name.slice(0,-1):name;
 return Array.from(path).length<=180&&(dir||/\.(?:txt|md|xlsx|docx|pdf|html?)$/i.test(name))&&
  path.split('/').every(part=>/^[\p{L}\p{N}_ （）(),，。.-]+$/u.test(part)&&
   !/^[ .]|[ .]$|^(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]) *(?:\.|$)/i.test(part))
}
function choices83(kind){
 return store.files.filter(f=>validName83(f)&&!f.endsWith('/')&&
  (kind!=='sum'||/\.xlsx$/i.test(f))&&(kind||!smart57()||local57(f)))
}
function list83(files){
 return files.map(f=>'<button type="button" class="choice" data-a="pick" data-key="'+esc(f)+'">'+ic('file')+clip(f)+'</button>').join('')||
  ui31('<p>工作区里没有匹配的文件。可以先把文件放进 Workspace，再刷新列表。</p>',
   '<p>No matching files. Add files to Workspace and refresh.</p>')
}
function syncPicker83(){
 const p=currentPicker83();
 if(!p)return;
 if(p.pending&&busy)return finishPicker83(p,'busy');
 // Background state updates remain authoritative. Do not let a delayed
 // response undo an intervening list change, even after a change back.
 const key=JSON.stringify(store.files);
 if(key!==p.key){
  if(p.pending)p.changed=true;
  p.key=key;
  const files=choices83(p.kind);
  if(JSON.stringify(files)!==JSON.stringify(p.files)){
   p.files=files;p.list.innerHTML=list83(files)
  }
 }
 const waiting=!!p.pending;
 // aria-disabled keeps the refresh button focused while the request runs.
 p.button.setAttribute('aria-disabled',String(waiting||busy));
 p.list.setAttribute('aria-busy',String(waiting));
 p.list.inert=waiting||busy||p.failed;
 if(p.example)p.example.disabled=p.list.inert
}
function finishPicker83(p,status){
 clearTimeout(p.timer);p.pending=0;p.failed=status!=='ok';
 const t=ui31;
 p.status.textContent=status==='ok'?t('列表已刷新。','List refreshed.'):
  status==='busy'?t('当前正忙，请稍后重试。','Busy. Please retry shortly.'):
  status==='timeout'?t('刷新超时，请重试。','Refresh timed out. Please retry.'):
  status==='changed'?t('列表已变更，请重新刷新。','The list changed. Refresh again.'):
  t('刷新失败，请重试。','Refresh failed. Please retry.');
 syncPicker83()
}
function refreshFiles83(){
 const p=currentPicker83();
 if(!p||p.pending||busy||serial83>=2147483647)return;
 const serial=++serial83;
 p.pending=serial;p.changed=false;p.deadline=Date.now()+12000;
 p.status.textContent=ui31('正在刷新文件列表…','Refreshing file list…');syncPicker83();
 p.timer=setTimeout(()=>{
  if(p===currentPicker83()&&p.pending===serial)finishPicker83(p,'timeout')
 },12000);
 try{post('refreshFiles83',{serial})}
 catch{finishPicker83(p,'error')}
}
function files83(m){
 const p=currentPicker83();
 if(!p||!p.pending||m.serial!==p.pending)return;
 if(Date.now()>=p.deadline)return finishPicker83(p,'timeout');
 const {status,files}=m;
 if(status!=='ok')return finishPicker83(p,status==='busy'&&Object.keys(m).length===3?'busy':'error');
 if(Object.keys(m).length!==4||!Array.isArray(files)||files.length>100||
    ![...files].every(validName83)||new Set(files).size!==files.length)return finishPicker83(p,'error');
 if(busy)return finishPicker83(p,'busy');
 if(p.changed&&JSON.stringify(files)!==p.key)return finishPicker83(p,'changed');
 store.files=files.slice();
 finishPicker83(p,'ok');renderSources57();render47()
}
function attach(kind=''){
 if(first70()||!['','sum','summary','extract'].includes(kind))return;
 if(source57.reuse){noMix59();return}
 if(kind&&has57()){warn57();return}
 if(chat47.temp||chat47.once||source57.pending||chat47.loading)return;
 const choose=!kind&&smart57(),files=choices83(kind);
 const hint=choose?ui31('按需要的顺序选择来源，最多六份。输入框只需填写任务要求。','Choose up to six sources in order. Type only your instructions in the message box.'):ui31('选择文件后可继续补充要求。','Select a file, then add instructions.');
 popup(ui31('选择工作区文件','Choose a workspace file'),'<p class="small">'+hint+'</p><div class="space"></div><div class="col">'+
  '<div class="row">'+btn('refreshFiles83',ui31('刷新列表','Refresh list'),'','refresh','id="refreshFiles83" type="button" aria-controls="list83"')+
  '<span class="small" id="status83" role="status"></span></div>'+
  '<div class="col" id="list83" style="max-height:42vh;overflow:auto">'+list83(files)+'</div>'+
  '<div class="row">'+btn('workspace',ui31('打开工作区','Open workspace'),'','folder')+
  (kind?btn('example',ui31('填入示例指令','Insert example'),'','','id="example83"'):'')+'</div></div>');
 template=kind;
 picker83={dialog:$('#popup'),button:$('#refreshFiles83'),list:$('#list83'),status:$('#status83'),example:kind&&$('#example83'),
  kind,context:pickerContext83(),files,key:JSON.stringify(store.files),failed:false,pending:0};
 syncPicker83()
}
function fill(name,example=false){
 const p=currentPicker83();
 if(!p||p.pending||p.failed||busy||(example?!p.kind:!p.files.includes(name)||!choices83(p.kind).includes(name)))return;
 const kind=p.kind;
 forgetPicker83(true);
 const area=$('#prompt');
 if(kind){
    if(has57()||source57.pending||chat47.temp||chat47.once){warn57();return}
    const targets={sum:ui31('按产品分组，合计数量，新建“汇总.xlsx”。','Group by product, sum quantities and create “Summary.xlsx”.'),summary:ui31('概括主要内容，新建“摘要.docx”。','Summarize the main points in a new “Summary.docx”.'),extract:ui31('提取包含“待办”的原文行，新建“摘录.md”。','Extract lines containing “TODO” to a new “Extract.md”.')};
    area.value=ui31('读取“','Read “')+name+'”，'+targets[kind];$('#mode').value='auto'
 }else addSource57(name);
 area.focus()
}
// Keep text destined for a new file out of local observation and automation
// shortcuts. Only the host parses the full request and authorizes a plan.
function inlineRequest68(text){
 if(!/\.(?:txt|md)\b/i.test(text))return false;
 const zh=text.replace(/^(?:请你?|麻烦你?)?(?:帮我|替我|给我)? */,'');
 if(/^(?:新建|创建)[^/\\\n]*\.(?:txt|md)[^/\\\n]*?(?:正文|内容|写入)/i.test(zh)||
    /^(?:把|将)? *(?:以下|下列|下面|这)[\p{L} ]*(?:存[到成为]|写[入到])[^/\\\n]*\.(?:txt|md)[」』”’"'》]? *[:：]/iu.test(zh)||
    /^(?:please )?create [^/\\\n]*\.(?:txt|md)[」』”’"'》]?,? (?:containing|with)\b/i.test(text))return true;
 const quoted=/^(?:把|将)[\p{L} ]*[「『“‘"'《]/u.test(zh)||
  /^(?:please )?(?:save|write) [a-z ]*[「『“‘"'《]/i.test(text);
 return quoted&&/[」』”’"'》] *(?:(?:原样|逐字|照原样|一字不改地?)?(?:[保另]?存[到成为]|写[入到])|(?:verbatim )?(?:as|to|in) )[^/\\\n]*\.(?:txt|md)[」』”’"'》]? *[。.!！]?$/i.test(text)
}
// A quoted body can itself mention a command such as "watch this window".
// Identify the outer file type for routing only. The host validates all text,
// binds a follow-up to a conversation and authorizes any eventual plan.
function unnamedRequest82(text){
 if(!/[「『“‘"'《]/.test(text))return '';
 text=text.replace(/ +/g,' '); // Routing copy only, never sent as the body.
 const zh=text.replace(/^(?:请你?|麻烦你?)? *(?:帮我|替我|给我)? */,'');
 const en=text.replace(/^please +/i,'');
 let m=zh.match(/^(?:新建|创建) *(?:一个|一份)? *(?:新的?)? *(纯文本|文本|\.?TXT|Markdown|\.?MD) *文件 *[，,。]? *(?:的?(?:文件)?(?:正文|内容)|(?:原样|逐字|照原样|一字不改地?)?写入)/i)||
  en.match(/^create +an? +(?:new +)?(plain +text|text|\.?txt|markdown|\.?md) +file,? +(?:with|containing)\b/i);
 if(!m&&/^(?:把|将)/.test(zh)){
  m=zh.match(/^.*[」』”’"'》] *(?:原样|逐字|照原样|一字不改地?)? *(?:[保另]?存[为成到]|写[入到]) *(?:一个|一份)? *(?:新的?)? *(纯文本|文本|\.?TXT|Markdown|\.?MD) *文件/is)
 }
 if(!m&&/^(?:save|write) +/i.test(en)){
  m=en.match(/^.*[」』”’"'》] +(?:verbatim +)?(?:as|to|in|into) +an? +(?:new +)?(plain +text|text|\.?txt|markdown|\.?md) +file\b/is)
 }
 return m?(/^(?:markdown|\.?md)$/i.test(m[1])?'.md':'.txt'):''
}
// A save clarification is an ordinary turn, not a local command. Leave the
// quotes, pending conversation and exact destination checks to the host.
function saveTurn69(text){
 const zh=text.replace(/^(?:请你?|麻烦你?)?(?:帮我|替我|给我)? */,'');
 const en=text.replace(/^please /i,'');
 if(/^(?:取消(?:本次|这次)?(?:保存(?:请求|操作)?|新建|写入)?|放弃(?:本次)?保存|(?:不用|不要|暂不|不)(?:保存|写入|新建)了?) *[。.!！]?$/.test(zh)||
    /^(?:cancel(?: (?:this |the )?(?:save|saving|save request|save operation))?|(?:do not|don['’]t) save(?: it)?|stop saving|never ?mind) *[。.!！]?$/i.test(en))return true;
 // Even an incomplete quoted body must not activate a shortcut inside it.
 if(/^(?:我的|实际|补充的?|要写入的|要保存的|待写入的?|需要写入的)?(?:文件的?)?(?:正文|内容|文本|文字|原文)\s*(?:是|为|如下|[:：「『“‘"'《])/.test(text)||
    /^(?:(?:here is|here['’]s) )?(?:(?:the|my) )?(?:exact |file )?(?:text|contents?|body|message)\s*(?:(?:is|are|follows)\b|[:：「『“‘"'《])/i.test(text)||
    /^use the following text\b/i.test(text))return true;
 if(!/\.(?:txt|md)[」』”’"'》]? *[。.!！]?$/i.test(text)||/[/\\\r\n]/.test(text))return false;
 // Limit the shortcut to references to prose. A previous comparison, for
 // example, must still take the existing verified-report route.
 if(/^(?:把|将|保存|另存|导出)? *(?:你|我)?(?:上面|前面|刚才|刚刚|方才|上文|[上前]一?[条句段个次])/.test(zh)){
  return /(?:上文|[上前]一?[条句段]|正文|文字|文本|内容|话|句子|段落|消息|回答|回复|答复|发言|留言|短文|(?:说|写|发|回复|回答|给出)[过的]?的(?:那[段句条])?) *(?:照?原样|原封不动地?)?(?:[保另]?存[为成到至入]|导出[为成到至入]|[写放][入到]|[为到至])/.test(zh)
 }
 if(!/^(?:write|save|store|export|put) /i.test(en))return false;
 return /\bwhat (?:i|you) just (?:said|wrote|typed|sent|posted)\b/i.test(en)||
  /\b(?:last|previous|preceding|most recent|above) (?:message|text|paragraph|sentence|reply|response|answer|content|passage|statement)\b/i.test(en)||
  /\b(?:message|text|paragraph|sentence|reply|response|answer|content|passage|statement) above\b/i.test(en)
}
// A report filename may itself contain an observation command. This is only
// a routing guard: the service parses the full request and validates the name.
function reportRequest75(text){
 return /\.(?:txt|md)\b/i.test(text)&&
  /(?:核对|比对|对比|比较|对照|核验|核实|查对|\b(?:comparison|check|verification)\b)/i.test(text)&&
  /(?:保存|另存|存[成到为至]|导出|输出|写入|\b(?:save|export|store|write)\b)/i.test(text)
}
// In a comparison with a distinct destination, quoted filenames and the
// field are data. Keep lengths and file extensions for real commands outside
// the quotes. Only shortcut detection sees this copy, never the host.
function agreementRouteText(text){
 const outside=[];
 if(!agreementRoles(text,outside)||!outside.some(s=>/一致|相同|一样|相等|相符|吻合/u.test(s)))return text;
 return text.replace(/[「“‘《"\x60]([^」”’》"\x60]+)[」”’》"\x60]/gu,(literal,value)=>{
  const ext=value.match(/\.(?:txt|md)$/i)?.[0]||'';
  return literal[0]+'_'.repeat(value.length-ext.length)+ext+literal.at(-1)
 })
}
let composing86=false;
function refreshRoute88(){
 const hint=$('#route88'),send=$('#send');
 if(!hint||!send)return;
 const choice=canQueue97()?[ui31('加入队列','Queue message'),'']:!composing86&&typeof sendHint88==='function'&&sendHint88($('#prompt'));
 const label=choice?choice[0]:ui31('发送','Send'),text=choice?choice[1]:'';
 // Keep this outside the live attachment list. Typing should neither rebuild
 // the file chips nor announce a message on each keystroke.
 if(send.title!==label)send.title=label;
 if(send._label88!==label){send.setAttribute('aria-label',label);send._label88=label}
 if(hint.textContent!==text)hint.textContent=text;
 if(hint.hidden!==!text)hint.hidden=!text
}
function ask(){
 if(composing86||$('#popup').open)return;
 if(stopped92){enable();return}
 const p=$('#prompt'),text=p.value.trim();
 if(!text){p.focus();return}
 if(busy){if(canQueue97())enqueue97(text);return}
 // Route filename fields (including malformed or unbound replies) as data.
 // A proposed "Watch window.md" must never activate screen observation.
 const nameField=/^(?:新的?文件的?(?:名称|名字|名)|(?:the +)?(?:new +file *name|name +(?:for|of) +(?:the +)?new +file)\b)/i.test(text.normalize('NFKC'));
 const follow=waitingName71(),missing=unnamedRequest82(text);
 if(first70()){
  if(!canWrite70())return;
  if(!follow&&!missing&&!inlineRequest68(text)&&!saveTurn69(text)){
   notify(ui31('当前仅支持按原文新建文件。例如，','To create a file without models, try ')+localExample70());return
  }
  sendChat47(p.value,'smart',true);return
 }
 if(busy||!ready()||recordingState()||source57.pending)return;
 if(has57()){
  if(retry71?.missing82&&(nameField||saveTurn69(text))){
   notify(ui31('补文件名时请先移除附件。','Remove attachments before naming the file.'),true);return
  }
  if((retry71?.report||retry71?.naming78)&&(nameField||saveTurn69(text)||reportRequest75(text))){
   notify(ui31('修改报告文件名时请先移除新选的附件。','Remove the new attachments before naming the report.'),true);return
  }
  if(!smart57()){warn57();return}
  if(source57.reselect||source57.names.some(name=>!local57(name)||!store.files.includes(name))){
   notify(ui31('来源不可用，请刷新后重新选择或移除。','A source is unavailable. Refresh, reselect or remove it.'),true);return
  }
  // A local preview consumes only this gesture. The draft and attachment
  // state stay with the original conversation, including on a failed open.
  if(typeof previewChat86==='function'&&previewChat86(p))return;
  sendChat47(p.value,'smart',!!missing||nameField||saveTurn69(text));return
 }
 if(chat47.once){sendChat47(text,"chat");return}
 if(chat47.temp){sendChat47(text,'chat');return}
 const mode=$('#mode').value;
 if(mode==='smart'&&source61.question&&text===source61.question.trim()){
  notify(ui31('请选择来源，或改写问题后再发送。','Choose files or rephrase before sending.'));return
 }
 if(follow||nameField||(missing&&(mode==='smart'||mode==='chat'))||
    (mode==='smart'&&(inlineRequest68(text)||saveTurn69(text)))){sendChat47(p.value,mode,true);return}
 if(mode==='smart'&&reportRequest75(text)){sendChat47(p.value,mode);return}
 const route=mode==='smart'?agreementRouteText(text):text;
 if((mode==='smart'||mode==='chat')&&ask45(text,route)){p.value='';return}
 if(mode==='mission'||(mode==='smart'&&missionIntent(route))){
  if(missionStart(text))p.value='';
  return
 }
 if((mode==='smart'||mode==='teach')&&/^(?:智能适配|适配技能|接着执行技能)/.test(text)){openAdapt(text.replace(/^(?:智能适配|适配技能|接着执行技能)[，,：: ]*/,''));p.value='';return}
 if((mode==='smart'||mode==='teach')&&/^(?:按(?:照)?(?:我)?上次教|按(?:照)?(?:我)?教|复用参数技能|运行参数技能|参数示教)/.test(text)){if(showSequence()){seqSend('suggest',{text});p.value=''}return}
 if(mode==='teach'||(mode==='smart'&&/^(?:我来示范|教你操作|开始示教|操作示教)/.test(text))){openTeach(text.replace(/^(?:我来示范|教你操作|开始示教|操作示教)[，,：: ]*/,''));p.value='';return}
 if(mode==='flow'||(mode==='smart'&&studioMatches(route))){studioStart(text);p.value='';return}
 if(mode==='smart'&&scheduleIntent(text)){p.value='';return}
 if(mode==='mcp'){
  page='plugins';p.value='';nav();draw(true);
  hubSend('plan',{goal:text,preview:$('#preview').checked});return
 }
 sendChat47(text,mode)
}
function review(j,approve){
 const first=first70();
 if(j.review!=='pending'||j.record60||j.clarify||(first?j!==detail||!canReview70(j):!ready()||busy||j.local70!==undefined))return;
 const receipt=j.validation55?.lookup58?.report66,revised=receipt&&j.count>0;
 const delivery=delivery66(j.validation55,j);
 if(delivery.blocked77||delivery.blocked78)return expired74();
 if(receipt&&(j.state!=='planned'||receipt.state!=='approval'||!delivery.validReport||
    (revised&&!readReport74(j))||
    chat47.temp||chat47.loading||chat47.broken||j.visual||!j.ticket))return expired74();
 const context=first?[firstModel70,chat47.id,chat47.epoch,store.folder,j.ticket,JSON.stringify(j.literal68)]:null;
 let sent=false,active=null;
 const names=j.steps.filter(t=>t.op==='create'&&t.state!=='done').map(t=>t.path).join('\n');
 const inputs=(delivery.named78?.names||delivery.table77?.names||delivery.retained76||j.steps.filter(t=>['read','web'].includes(t.op)).map(t=>t.path)).join('\n');
 const origin=delivery.origin67;
 const literal=literalPreview68(j);
 const scope=literal||'<p>'+esc(j.goal)+ui31('</p><div class="note pre"><b>指定来源</b>\n','</p><div class="note pre"><b>Allowed sources</b>\n')+esc(inputs||ui31('无','None'))+ui31('\n\n<b>准备新建</b>\n','\n\n<b>Files to create</b>\n')+esc(names)+'</div>';
 popup(approve?(revised?ui31('重新审批报告','Review the revised report'):ui31('批准本次计划','Approve this plan')):ui31('拒绝本次计划','Decline this plan'),scope+
 agreementBasis18(j,true)+
 (delivery.table77?'<p class="small pre">'+esc(delivery.table77.layout+'\n'+delivery.table77.header)+'</p>':'')+
 (revised?ui31('<p>补充说明仅更新了计划，尚未新建报告。原审批已失效。</p>','<p>The clarification updated the plan only. No report has been created. The earlier approval has expired.</p>'):'')+
 (origin?'<p class="small">'+esc(origin)+'</p>':'')+
 (approve?ui31('<p class="small">授权仅限本次计划，新文件名若已被占用将停止。','<p class="small">Approval applies only to this plan. Fold will stop if a target already exists.')+(j.visual&&!literal?ui31('本次包含视觉保存。','This plan includes visual saving.'):'')+'</p>'+
  (first?'':ui31('<label class="row"><input name="hold" type="checkbox">仅批准，稍后手动执行</label>','<label class="row"><input name="hold" type="checkbox">Approve only and run manually later</label>')):
  ui31('<p class="small">计划将被取消，不会新建文件。</p>','<p class="small">The plan will be canceled. No files will be created.</p>')),approve?(revised?ui31('批准新建报告','Approve report creation'):ui31('确认批准','Approve')):ui31('确认拒绝','Decline'),
 v=>{
  if(sent||active&&!active())return;
  if(first){
   const [config,id,epoch,folder,ticket,body]=context;
   if(!canReview70(detail)||firstModel70!==config||chat47.id!==id||chat47.epoch!==epoch||store.folder!==folder||
      detail.id!==j.id||detail.ticket!==ticket||JSON.stringify(detail.literal68)!==body||v.hold){
    notify(ui31('审批已失效，请重新核对。','Review expired. Check the plan again.'),true);return
   }
  }else if(first70()||!ready()||busy)return;
  sent=true;post(approve?'approve':'reject',{ticket:j.ticket,id:j.id,hold:!!v.hold})
 });
 if(receipt||(!first&&literal))active=bindDialog74()
}

function learn(id){
 const j=store.jobs.find(j=>j.id===id);
 if(!j)return;
 popup(ui31('保存为技能','Save as skill'),ui31('<p class="small">来自任务 #','<p class="small">From task #')+id+'</p><p>'+esc(j.goal)+ui31('</p><p class="small">保存可重复的规则。下次运行需重新指定来源和目标。</p>','</p><p class="small">Save the reusable rules. Choose new sources and targets next time.</p>')+field('name',ui31('技能名称','Skill name'),ui31('例如　进货汇总','Example stock summary'),24),ui31('保存技能','Save skill'),v=>post('learn',{id,name:v.name}))
}
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-a]');if(!b||b.disabled)return;
 const {a,key}=b.dataset,id=Number(b.dataset.id),s=store.skills[+b.dataset.i];
 switch(a){
  case 'start32':show32(1);break;
  case 'agents90':if(page==='models'&&b.isConnected)openAgents90();break;
  case 'download30':openHub30();break;
  case 'configureModels':modelEditor();break;
  case 'search':findPage();break;
  case 'resources':view47.tab='';resourceOpen=!resourceOpen;header();draw();break;
  case 'guide':
   if(missionData.current){missionOpen=true;page='studio';nav();draw(true)}else m26Compose(false);
   break;
  case 'page':if(page==='project'||key==='project')leave96();if(page==='collab'||key==='collab')leave95();if(page==='sharing'||key==='sharing')clear94();if(b.closest('#hits'))$('#popup').close();page=key;filter='all';nav();draw(true);if(page==='agents')request91('view');if(page==='permissions')request92('view');if(page==='sharing')send94('view');if(page==='collab')request95('view');if(page==='project')request96('view');break;
  case 'halt92':if(ev.isTrusted&&b.isConnected){clearAgreement();request92('stop')}break;
  case 'new':if(busy)another97();else freshChat47();break;
  case 'dequeue97':if(ev.isTrusted&&b.isConnected){queue97.wait=queue97.wait.filter(row=>row.serial!==id);draw()}break;
  case 'clearQueue97':if(ev.isTrusted&&b.isConnected){queue97.wait=[];draw()}break;
  case 'fold':$('#shell').classList.toggle('fold');nav();break;
  case 'quiet':
   if(busy||recordingState()){notify(ui31('请在当前步骤或示教结束后切换模式。','Wait for this step or demonstration to end before switching modes.'));break}
   post('quiet',{enabled:!quietWork});break;
  case 'refresh':if(page==='project')request96('view');else if(page==='collab')request95('view');else if(page==='sharing')send94('view');else if(page==='permissions')request92('view');else if(page==='agents')request91('view');else if(page==='bench')post('benchHistory');else{post('refresh');notify(ui31('已请求刷新工作区','Workspace refresh requested'))};break;
  case 'reconnect':post('reconnect');break;
  case 'attach':attach();break;
  case 'demo':attach(key);break;
  case 'refreshFiles83':if(b.isConnected!==false)refreshFiles83();break;
  case 'pick':if(b.isConnected!==false)fill(key);break;
  case 'example':if(b.isConnected!==false)fill(({sum:ui31('明细.xlsx','Details.xlsx'),extract:ui31('记录.txt','Notes.txt'),summary:ui31('通知.txt','Notice.txt')})[template],true);break;
  case 'workspace':$('#popup').close();post('openWorkspace');break;
  case 'folder':popup(ui31('本地工作区','Local workspace'),'<div class="col"><p class="pre small">'+esc(store.folder)+'</p>'+btn('workspace',ui31('打开工作区','Open workspace'),'','folder')+ui31('<p class="small">显示前 100 个可访问的文件与目录</p>','<p class="small">First 100 accessible files and folders</p>')+store.files.map(f=>'<div class="row">'+ic(f.endsWith('/')?'folder':'file')+clip(f)+'</div>').join('')+'</div>');break;
  case 'help':popup(ui31('使用控制中心','Using Fold'),ui31('<div class="col"><b>开始任务</b><p>将材料放入工作区，选择文件或输入一句话。例：读取“明细.xlsx”，按产品分组，合计数量，新建“汇总.xlsx”。</p><b>任务模式</b><p>智能选择可读取当前工作区根目录中最多六份本地材料。请先移出不相关的文件，纯聊天请选择本地问答。自主编排会先找本地明细、只读技能与已保存组合，展示计划后等待授权。自主任务支持本地材料，办公汇总用于计算，普通计划可以从零创建文档。用“精确提取「台账.xlsx」金额合计”核对数字，加上“，保存为「汇总.docx」”可在批准后新建文件。选择 MCP 工具会将本次任务交给插件中心。请先在插件中心启用已核验的服务。本地问答不会调用工具。普通对话自动保存在本机。历史对话可搜索和恢复，临时对话不保存。</p><b>批准与暂停</b><p>普通审批只允许本次计划新建文件。定时任务默认只规划，在任务调度单独授权后可按指定范围自动新建。暂停在步骤结束后生效。任务记录、偏好和技能保存在本机 LocalData。请勿输入密码或敏感信息。</p></div>','<div class="col"><b>Start a task</b><p>Add files to Workspace. Pick a file or type a task, such as “Read Details.xlsx, group by product and sum quantities into Summary.xlsx.”</p><b>Task modes</b><p>Smart mode can read up to six files in the workspace root. Keep unrelated files out of the workspace. Choose Local chat for conversation only. Orchestration finds local files, read-only skills and saved sequences, then waits for approval. Use autonomous mode for local materials, office mode for calculations or a basic plan for new documents. For verified extraction in Chinese, try 精确提取「data.xlsx」金额合计. Add ，保存为「total.docx」 to create a document after approval. Enable a trusted service in Plugins before using MCP. Local chat uses no tools. Regular chats are saved locally and can be resumed. Temporary chats are not saved.</p><b>Approval and pause</b><p>Approval allows creation only within this plan. Schedules plan by default and need separate approval for automatic creation. Pausing takes effect after the current step. Fold stores history, preferences and skills in LocalData. Avoid entering passwords or sensitive information.</p></div>'));break;
  case 'close':$('#popup').close();break;
  case 'send':ask();break;
  case 'editAgreement':editOriginalRequest(ev,b);break;
  case 'verify72':if(ev.isTrusted!==false&&b.isConnected!==false&&b.dataset.id===String(id))verify72(id);break;
  case 'open':if(b.closest('#hits'))$('#popup').close();openId(id);break;
  case 'filter':filter=key;draw();break;
  case 'sample':post('sample',{id});break;
  case 'review':case 'reject':if(selected===id&&detail?.id===id)review(detail,a==='review');break;
  case 'clarify':{
    const current=detail;
    if(current?.id===id&&current.record60){confirmRecord60(current);break}
    if(selected===id&&current?.id===id&&current.clarify){
     const report=current.validation55?.lookup58?.report66;
     if(report&&(current.review!=='approved'||current.state!=='paused'||report.state!=='stopped'||busy||!ready()||first70()))break;
     let active=null;
     popup(ui31('补充当前任务','Clarify this task'),
     '<p>'+esc(current.error)+'</p>'+field('text',ui31('补充事实或判断标准','Facts or decision criteria'),ui31('例如　只统计已签收的记录','Example — Count delivered items only'),360)+
     ui31('<p class="small">保留原材料和文件名。补充后请重新审批新建计划，或手动继续只读任务。','<p class="small">Sources and destination stay fixed. Review the revised plan before creating a file, or resume a read-only task.')+'</p>',
     ui31('更新任务','Update task'),v=>{if(!active||active())post('clarify',{id,ticket:current.clarify,text:v.text})});
     if(report)active=bindDialog74()
    }
    break}
  case 'pause':case 'resume':case 'step':post(a,{id});break;
  case 'cancel':popup(ui31('取消任务','Cancel task'),ui31('<p>保留已有成果，停止剩余步骤。</p>','<p>Keep existing results and stop the remaining steps.</p>'),ui31('确认取消','Confirm cancellation'),()=>post('cancel',{id}));break;
  case 'vision':post('vision',{load:!stats.visual});break;
  case 'pref':popup(ui31('设置偏好','Set preference'),selectField('value',store.options[key].map(v=>[v,v]),key),ui31('保存偏好','Save preference'),v=>post('pref',{key,value:v.value}));break;
  case 'disablePref':post('disablePref',{key});break;
  case 'fact':popup(ui31('添加本机记忆','Add local memory'),field('key',ui31('名称','Name'),ui31('例如　项目配色','Example project colors'),36)+field('value',ui31('内容','Content'),ui31('只保存简短的非敏感信息','Short, non-sensitive information only'),300)+ui31('<p class="small">保存后可以检索。这条记忆不会自动授权执行操作。</p>','<p class="small">You can search this memory after saving. Saving grants no permission to act.</p>'),ui31('保存记忆','Save memory'),v=>post('fact',v));break;
  case 'adopt':post('adopt',{value:key});break;
  case 'chooseLearn':{
    const jobs=store.jobs.filter(j=>j.state==='done');
    if(!jobs.length){notify(ui31('先完成一项汇总、摘要或摘录任务。','Complete a summary or extraction first.'));return}
    popup(ui31('从任务中学习','Learn from a task'),selectField('job',jobs.map(j=>[j.id,'#'+j.id+' '+j.goal.slice(0,26)]),ui31('选择已完成的任务','Choose a completed task')),ui31('下一步','Next'),v=>learn(Number(v.job)));break
  }
  case 'learn':learn(id);break;
  case 'toggle':post('toggle',{name:s.name,active:!s.active});break;
  case 'use':popup(ui31('使用技能 · ','Use skill · ')+esc(s.name),'<p class="small">'+esc(s.desc)+'</p>'+field('input',ui31('本次来源','Sources'),ui31('工作区内的路径，多个用顿号分隔','Workspace paths separated by 、'),650)+field('output',ui31('准备新建','Files to create'),ui31('按顺序提供 ','Provide in order ')+s.spec.outputs.join('、'),650)+(s.spec.kind==='extract'?field('keyword',ui31('匹配关键词','Keyword'),ui31('例如　待办','Example TODO'),50):''),ui31('生成计划','Create plan'),v=>post('skill',{...v,name:s.name}));break
 }
});
document.addEventListener('input',ev=>{if(ev.target.id==='searchFacts')$('#facts').innerHTML=factRows(ev.target.value)});
$('#prompt').addEventListener('compositionstart',()=>{composing86=true;skipAutoSuggestion();refreshRoute88()});
$('#prompt').addEventListener('compositionend',()=>{composing86=false;refreshRoute88()});
$('#prompt').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!composing86&&!ev.isComposing&&ev.keyCode!==229){ev.preventDefault();ask()}});
$('#preview').addEventListener('change',()=>{skipAutoSuggestion();if(typeof syncChat86==='function')syncChat86();refreshRoute88()});
$('#mode').onchange=()=>{
 if(typeof close84==='function')close84();
 if(retry71){retry71=null;enable()}
 if(has57()&&!smart57()){$('#mode').value='smart';warn57()}
 $('.preview').hidden=['chat','mission'].includes($('#mode').value);
 renderSources57();render47()
};
$('.filebtn').innerHTML=ic('plus');$('.filebtn').setAttribute('aria-label',ui31('选择工作区文件','Choose a workspace file'));$('#send').innerHTML=ic('up');
// A skill can also be reused by the composition and workflow engines.
function syncDesktopSkills(routes){
 if(!Array.isArray(routes))return;
 store.routes=deskState.routes=routes;
 teachData.library=routes.filter(r=>r.path.length)
}
function receive(m){
 if(intercept97(m))return;
 if(m.type==='reviewAgreement'){receiveAgreement(m);return}
 // Only a known earlier dispatch can be discarded. Keep ordinary errors visible.
 if(m.type==='error'&&m.editAgreement===true&&busy&&source61.pending&&
    Number.isSafeInteger(m.request61)&&m.request61>0&&m.request61<source61.pending.request)return;
 if(m.type==='checkFormat87'){result87(m);return}
 if(m.type==='compareFiles84'){result84(m);return}
 // Routine status pulses do not constitute another command. Workspace and
 // selection changes in a state update are checked by the live dialog.
 if(m.type!=='metrics'&&m.type!=='state'&&typeof revoke87==='function')revoke87();
 if(m.type==='files83'){files83(m);return}
 if(m.type==='agents90'){receiveAgents90(m);return}
 if(m.type==='agents91'){receive91(m);return}
 if(m.type==='project96'){receive96(m);return}
 if(m.type==='collab95'){receive95(m);return}
 if(m.type==='sharing94'){receive94(m);return}
 if(m.type==='permissions92'){receive92(m);return}
 if(m.type==='safety92'&&typeof m.stopped==='boolean'){const changed=stopped92!==m.stopped;stopped92=m.stopped;header();enable();if(changed&&page==='project'){leave96();request96('view')}if(changed&&page==='collab'){leave95();request95('view')}if(changed&&page==='sharing'){clear94();send94('view')}return}
 if(m.type==='compare79'){result79(m);return}
 if(m.type==='verify72'){result72(m);return}
 if(m.type==='history47'){receiveChat47(m);return}
 if(m.type==='panels47'){receive47(m);return}
 if(m.type==='watch45'){render45(m);return}
 if(m.type==='language31'){language31(m);return}
 switch(m.type){
 case 'modelConfig':case 'modelCheck':
   if(m.type==='modelConfig'&&(m.switching||first70()!==!!m.firstUse||m.firstUse&&m.local70!==true))retry71=null;
   modelReceive(m);if(page==='agents')paintPair91();break;
 case 'guide32':receive32(m);break;
 case 'modelHub30':receiveHub30(m);break;
 case 'pair35':receivePair35(m);break;
 case 'discovered29':case 'estimated29':discoveryReceive(m);break;
 case 'quiet':
   quietWork=m.enabled;header();
   if(m.message)notify(m.message);
   break;
 case 'adaptation':adaptData=m.data;if(page==='teach'&&adaptPanel)draw();break;
 case 'sequence':seqData=m.data;nav();if(page==='teach'&&seqPanel)draw();break;
 case 'teaching':teachData=m.data;nav();if(page==='teach')draw();break;
 case 'studio':studioData=m.data;if(page==='studio')draw();break;
 case 'studioLibrary':studioData.library=m.library;if(page==='studio')draw();break;
 case 'scheduler':scheduleData=m.data;nav();if(page==='schedule')draw();if(m.alert)notify(ui31('定时任务有新结果，已保存到任务调度','New scheduled results are available in Schedules.'));break;
 case 'schedulePreview':scheduleConfirm(m.data);break;
 case 'composeFocus':page='pipe';pipeError='';nav();draw(true);break;
 case 'pipeline':pipeReceive(m.data);break;
 case 'benchmark':benchReceive(m);break;
 case 'quality34':qualityReceive34(m);break;
 case 'practice':practiceReceive(m.data);break;
 case 'mission':missionReceive(m.data);break;
 case 'hub':hubData=m.data;if(page==='plugins')draw(true);break;
 case 'desktop':deskState=m.data;syncDesktopSkills(deskState.routes);deskError='';if(page==='desk'||page==='skills')draw();break;
 case 'state':{
   const changed=selected&&m.detail?.id===selected;
   workspace57(m);
   store=m;syncDesktopSkills(store.routes);if(changed)detail=m.detail;
   nav();
   if(page==='studio'&&missionOpen&&missionData.state==='clarify'&&$('#reply26'))break;
   if(page!=='memory'||document.activeElement?.id!=='searchFacts')draw();
   break}
 case 'focus':
   if(m.id){source61.pending=null;settle57(true)}
   if(selected!==m.id){detail=null;traceOpen=false}
   selected=m.id;if(selected){page='chat'}nav();draw(true);break;
 case 'detail':if(m.item.id===selected){detail=m.item;draw()}break;
 case 'busy':
   if(m.value===false&&agreementEdit?.reviewing)finishAgreement(agreementEdit);
   if(m.value===false&&agreementEdit?.expired)agreementEdit.expired=false;
   busy=m.value;phase=m.phase;
   if(!busy&&retry71)retry71.notice=false;
   if(!busy){settle61();settle57(!source57.pending?.failed)}
   if(!busy&&selected&&chat47.id)hist47('sync');
   if(!busy&&queue97.active)advance97();
   if(!busy)checkPendingInterpretation();
   draw();break;
 case 'sample':{
  const ok=m.quality['可进入人工审核'];
  popup(ui31('示教样本 #','Demonstration #')+m.id,ui31('<p class="small">请检查内容和隐私。通过审核只会标记样本，不会自动导出或训练。</p><div class="note pre">','<p class="small">Review content and privacy. Approval only marks the sample. It does not export or train.</p><div class="note pre">')+esc(JSON.stringify(m.quality,null,2))+'</div><div class="trace">'+esc(JSON.stringify(m.body,null,2))+'</div>',ok?ui31('确认通过审核','Approve sample'):null,()=>post('acceptSample',{id:m.id,token:m.token}));break
 }
 case 'notice':notify(m.text);break;
 case 'reply':source61.pending=null;messages.push({user:false,text:m.text});draw(true);break;
 case 'error':
   // The occupied-name warning follows the saved clarification. Preserve
   // its real notice without duplicating it as a second assistant turn.
   if(busy&&retry71?.notice&&!m.pick61){retry71.notice=false;notify(serviceLabel(m.text),true);break}
   retry71=null;
   if(m.pick61===true){needsFiles61(m);break}
   // The bridge also reports unrelated errors. An accepted focus/saved event
   // takes precedence; restore only when the pending dispatch ends unaccepted.
   if(source57.pending)source57.pending.failed=true;
   m={...m,text:serviceLabel(m.text)};
   if(page==='studio'&&missionOpen){missionError=serviceLabel(m.text);draw();notify(m.text,true);break}
   if(page==='teach'){if(adaptPanel)adaptError=m.text;else if(seqPanel)seqError=m.text;else teachError=m.text;draw()}
   if(page==='studio'){studioError=m.text;draw()}
   if(page==='pipe'){pipeError=m.text;draw(true)}
   if(page==='plugins'){hubError=m.text;draw(true)}
   if(page==='desk'){deskError=m.text;draw()}
   if(page==='chat'&&!selected&&messages.length){
    const error={user:false,text:m.text},r=agreementEdit;
    if(m.editAgreement===true&&busy&&r&&source61.pending===r&&r.request===m.request61&&
       r.id===m.thread47&&messages.at(-1)===r.bubble){
     r.error=error;
     error.agreementNotice=agreementNotices.get(m.text);
     // A malformed or conflicting read-only offer must never fall back to
     // generating a draft. The original always remains available to edit.
     r.clarify='clarifySpan' in m||'reviewOnly' in m;
     if(r.clarify){
      if(!('agreementGap' in m))r.span=agreementSpan(r.text,m.clarifySpan)
     }else r.gap=agreementGaps.get(m.agreementGap);
     const limit=$('#prompt').maxLength;
     if(r.gap&&limit>=0&&agreementDraft(r).length>limit)r.gap=null;
     // No mixed protocols. Even an empty gap, false check flag or extra
     // field invalidates an automatic suggestion, never upgrading a check.
     const conflict='suggestNow' in m&&Object.keys(m).some(k=>
      !['type','text','editAgreement','request61','thread47','reviewToken','suggestNow'].includes(k));
     if(!conflict&&!r.gap&&(!r.clarify||r.span&&m.reviewOnly===true)&&
        typeof m.reviewToken==='string'&&/^[0-9a-f]{32}$/.test(m.reviewToken))r.token=m.reviewToken
     r.checkNow=m.checkNow===true&&m.reviewOnly===true&&!!r.span&&!!r.token
     r.suggestNow=m.suggestNow===true&&m.thread47===''&&!!r.token
    }
    messages.push(error);draw(true);
    // The live clarification is already visible. Leave unrelated alerts alone.
    if(error.agreementNotice&&agreementEdit===r)break
   }
   notify(m.text,true);break;
 case 'metrics':
   stats=m;series.push({cpu:m.cpu,ram:m.ram.pct,gpu:m.gpu?.pct,vram:m.gpu?m.gpu.used/m.gpu.total*100:null});if(series.length>30)series.shift();
   header();monitor();update32();
   if(page==='agents')paintPair91();
   if($('#dataGrid'))$('#dataGrid').innerHTML=models();
   if($('#modelNote'))modelNote();
   enable();break
 }
}
if(window.chrome?.webview)window.chrome.webview.addEventListener('message',ev=>receive(ev.data));
// Conversation identity is separate from the focused workflow and the live model.
const chat47={id:'',temp:false,data:null,recent:[],serial:0,epoch:0,pending:new Map(),drafts:new Map(),lastSearch:0,loading:false,broken:false};
// The model remains serialized. Each pending text belongs to a distinct
// conversation object, including new drafts with no persisted id yet.
const queue97={wait:[],active:null,visible:null,serial:0};
function lane97(){
 return {id:chat47.id,after:chat47.data?.turns?.at(-1)?.seq||0,folder:store.folder,epoch:chat47.epoch}
}
function canQueue97(){
 const q=queue97;
 return !!(busy&&q.active&&q.visible&&!q.active.stop&&q.visible.folder===store.folder&&q.visible.epoch===chat47.epoch&&
  ready()&&!first70()&&!stopped92&&!selected&&!chat47.temp&&!chat47.loading&&!chat47.broken&&!chat47.once&&
  !has57()&&!source57.pending&&!recordingState()&&!retry71)
}
function phase97(){
 return queue97.active&&queue97.active.lane!==queue97.visible?ui31('正在处理另一段对话','Answering another chat'):serviceText(phase)
}
function pending97(){
 const q=queue97,t=ui31;
 if(!q.wait.length)return '';
 return '<section class="queued97" aria-live="polite"><div class="row spread"><b>'+
  t('等待发送 · '+q.wait.length,'Queued · '+q.wait.length)+'</b>'+btn('clearQueue97',t('全部撤回','Clear queue'))+'</div>'+
  q.wait.map((r,i)=>'<div class="row"><small>'+(i+1)+'</small><span>'+
   (r.lane===q.visible?esc(r.text):t('另一段对话','Another chat'))+'</span>'+
   btn('dequeue97',t('撤回','Remove'),'','','data-id="'+r.serial+'"')+'</div>').join('')+'</section>'
}
function enqueue97(text){
 const q=queue97;
 if(!canQueue97()||q.wait.length>=8||page!=='chat'||!text||text.length>1600||composing86)return;
 q.wait.push({text,lane:q.visible,serial:++q.serial});
 $('#prompt').value='';draw(true)
}
function another97(){
 const q=queue97;
 if(!canQueue97())return;
 if($('#prompt').value.trim()){notify(ui31('请先发送或清空当前草稿。','Send or clear your draft first.'));return}
 closeOnSwitch74();startView47('');
 q.visible=lane97();page='chat';nav();draw(true);$('#prompt').focus()
}
function cancel97(){
 const q=queue97;
 if(q.active)q.active.stop=true;
 if(q.wait.length){q.wait=[];notify(ui31('待发消息已撤回，不会自动重试。','Pending messages removed. No automatic retry.'),true)}
}
function intercept97(m){
 const q=queue97,a=q.active;
 if(!a)return false;
 if((m.type==='safety92'||m.type==='permissions92')&&m.stopped===true||
   m.type==='state'&&m.folder!==a.lane.folder||m.type==='metrics'&&m.status!=='ready')cancel97();
 const hidden=a.lane!==q.visible||a.lane.epoch!==chat47.epoch||a.lane.folder!==store.folder;
 if(m.type==='history47'&&m.event==='saved'){
  const d=m.data,last=d?.turns?.at(-1);
  if(!last||!d.id||a.lane.id&&a.lane.id!==d.id||last.ask!==a.text||last.seq<=a.lane.after){
   cancel97();return true
  }
  a.lane.id=d.id;a.lane.after=last.seq;
  a.saved=!!last.reply&&!last.job;
  return hidden
 }
 if(m.type==='focus'||m.type==='reply'||m.type==='error'){
  if(hidden&&m.type==='error')notify(ui31('另一段对话未能完成。','Another chat could not finish.'),true);
  return hidden
 }
 return false
}
function advance97(){
 const q=queue97,a=q.active;
 if(a.stop||stopped92||!ready()||chat47.broken||chat47.loading||q.visible.epoch!==chat47.epoch||
    q.visible.folder!==store.folder||first70()||recordingState())cancel97();
 if(!a.saved&&q.wait.some(r=>r.lane===a.lane)){
  q.wait=q.wait.filter(r=>r.lane!==a.lane);
  notify(ui31('上一条没有文字回复，已撤回本段待发消息。','No text reply. Removed queued messages for that chat.'),true)
 }
 const row=q.wait.shift();
 q.active=null;
 if(a.lane!==q.visible&&(!row||row.lane===q.visible)&&q.visible.folder===store.folder&&q.visible.epoch===chat47.epoch){
  post('select',{id:0});hist47('fresh')
 }
 if(!row){q.visible=null;nav();return}
 const {text,lane}=row;
 q.active={lane,text};busy=true;phase=ui31('正在回答排队消息','Answering queued message');
 if(lane===q.visible)messages.push({user:true,text});
 try{
  post('ask',{text,mode:'chat',thread47:lane.id,queued97:true,after97:lane.after})
 }catch{
  cancel97();q.active=q.visible=null;busy=false;phase='';
  notify(ui31('消息未送达，请重新发送。','Message not delivered. Please send again.'),true)
 }
 nav()
}
icons.pin47='M15 3l6 6-3 1-5 5-1 5-8-8 5-1 5-5 1-3ZM8 16l-5 5';
icons.more47='M5 12h.2m6.8 0h.2m6.8 0h.2';
function hist47(cmd,values={}){
 const h=chat47,serial=++h.serial;
 h.pending.set(serial,{cmd,epoch:h.epoch});
 post('history47',{cmd,id:h.id,serial,...values});
 return serial
}
function hButton47(cmd,text,icon='',id='',label=true){
 return '<button type="button" data-h47="'+cmd+'" data-chat="'+esc(id)+'" aria-label="'+esc(text)+'" title="'+esc(text)+'">'+(icon?ic(icon):'')+(label?'<span>'+esc(text)+'</span>':'')+'</button>'
}
function recentChats47(){
 const h=chat47,t=ui31;
 return '<div class="chatLinks47">'+hButton47('browse',t('历史对话','Chat history'),'history')+
  (h.broken?'<small>'+t('本地历史不可用','History unavailable')+'</small>':'')+
  h.recent.map(item=>'<div class="chatLine47'+(h.id===item.id&&page==='chat'?' current47':'')+'">'+
   hButton47('open',item.title,item.pinned?'pin47':'',item.id)+hButton47('options',t('管理对话','Manage chat'),'more47',item.id,false)+'</div>').join('')+'</div>'
}
function startControls47(button){
 return '<div class="start47">'+button+hButton47('temporary',ui31('临时对话 · 不保存','Temporary chat · not saved'),'shield','',false)+'</div>'
}
function heading47(){
 if(page!=='chat')return pages[page][0];
 if(chat47.temp)return ui31('临时对话','Temporary chat');
 const title=chat47.data?.title;
 return title?'<span class="name47" title="'+esc(title)+'">'+esc(title)+'</span>':pages[page][0]
}
function canChange47(){
 if(!busy&&!chat47.loading)return true;
 notify(ui31('请等待本次回复或操作完成。','Wait for the current operation to finish.'));return false
}
function draft47(){
 if(!chat47.temp){
  const text=$('#prompt').value,key=chat47.id;
  if(!key&&!has57()&&!text&&!source61.question)return;
  if(text||has57()||source61.question)chat47.drafts.set(key,{text,names:source57.names.slice(),reselect:source57.reselect,folder:store.folder,
   question61:source61.question,
   reuse:source57.reuse?{...source57.reuse,confirm:true}:null});
  else chat47.drafts.delete(key)
 }
}
function startView47(id,temp=false){
 forget72();
 clearAgreement();
 retry71=null;
 const h=chat47;
 settle57(true);
 h.once=null;h.matches=[];h.epoch++;h.id=id;h.data=null;h.temp=temp;h.loading=false;h.lastSearch=0;
 selected=0;detail=null;messages=[];traceOpen=false;template='';
 const saved=id&&!temp&&h.drafts.get(id);
 const draft=saved&&saved.folder===store.folder?saved:null;
 source61.pending=null;source61.question=draft?.question61||'';
 $('#prompt').value=draft?.text||'';
 source57.names=draft?.names.slice()||[];source57.reselect=!!draft?.reselect;
 source57.reuse=draft?.reuse?{...draft.reuse,confirm:true}:null;
 $('#mode').value=temp?'chat':'smart';$('#mode').disabled=temp;
 $('#preview').checked=false;$('.preview').hidden=temp;
 reset47()
}
function freshChat47(temp=false,switchPage=true){
 if(switchPage&&!canChange47())return;
 closeOnSwitch74();
 draft47();
 startView47('',temp);
 if(switchPage)page='chat';
 post('select',{id:0});hist47('fresh');nav();draw(true);
 if(switchPage)$('#prompt').focus()
}
function taskView47(id,fromChat=false){
 if(!canChange47())return;
 if(!fromChat){
  draft47();startView47('');chat47.loading=true;hist47('lookup',{job:id})
 }
 page='chat';selected=id;detail=null;traceOpen=false;
 post('select',{id});nav();draw(true)
}
function backChat47(){
 selected=0;detail=null;traceOpen=false;
 post('select',{id:0});nav();draw(true)
}
function chatOptions47(id){
 const row=chat47.recent.find(v=>v.id===id)||chat47.results?.find(v=>v.id===id)||(chat47.id===id&&chat47.data);
 if(!row)return;
 const t=ui31;
 popup(t('管理对话','Manage chat'),'<div class="actions47"><p>'+esc(row.title)+'</p>'+
  hButton47('rename',t('重命名','Rename'),'compose',id)+hButton47('pin',row.pinned?t('取消置顶','Unpin'):t('置顶','Pin'),'pin47',id)+
  hButton47('confirm',t('删除对话…','Delete chat…'),'close',id)+'</div>');
 chat47.editTitle=row.title
}
function searchHistory47(offset=0){
 if(!$('#findChat47'))return;
 chat47.lastSearch=hist47('browse',{query:$('#findChat47').value,offset})
}
function browseChats47(){
 const t=ui31;
 popup(t('历史对话','Chat history'),'<div class="library47"><label class="search47">'+ic('search')+
  '<input type="search" id="findChat47" maxlength="160" autocomplete="off" aria-label="'+t('搜索对话','Search chats')+'" placeholder="'+t('搜索标题或消息内容','Search titles or messages')+'"></label>'+
  '<div id="chatHits47"></div><div class="libFoot47">'+ic('shield')+t('普通对话自动保存在本机。','Regular chats are saved on this device.')+hButton47('temporary',t('临时对话','Temporary chat'))+'</div></div>');
 const input=$('#findChat47');
 input.oninput=()=>searchHistory47();
 input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('#chatHits47 [data-h47=open]')?.click()};
 input.focus();searchHistory47()
}
function results47(m){
 const el=$('#chatHits47'),t=ui31;
 if(!el||m.serial!==chat47.lastSearch)return;
 chat47.results=m.items;
 el.innerHTML=m.items.map(row=>'<div class="hit47"><button data-h47="open" data-chat="'+esc(row.id)+'">'+ic(row.pinned?'pin47':'chat')+
  '<span>'+esc(row.title)+'<small>'+esc(row.modified.slice(0,16).replace('T',' '))+' · '+row.count+t(' 轮对话',' turns')+'</small></span></button>'+
  hButton47('options',t('管理对话','Manage chat'),'more47',row.id,false)+'</div>').join('')+
  (!m.items.length?hint47(m.query?t('没有匹配的对话。','No matching chats.'):t('还没有保存的对话。','No saved chats yet.')):'')+
  (m.offset?hButton47('prev',t('上一页','Previous'),'',''+(m.offset-40)):'')+(m.more?hButton47('next',t('下一页','Next'),'',''+(m.offset+40)):'')
}
function transcript47(data){
 return data.turns.flatMap(turn=>[{user:true,text:turn.ask},turn.job?{job:turn.job}:{user:false,text:turn.reply,seq:turn.seq}])
}
function draftText19(text){
 if(typeof text!=='string')return esc(text);
 const parts=Array.from(text.matchAll(/\n\n(?:撰写依据|Draft basis)\n/g));
 if(parts.length!==1||!parts[0].index)return esc(text);
 const i=parts[0].index;
 if(!text.slice(i+parts[0][0].length).trim())return esc(text);
 // Only typography changes. Preserve the archived response verbatim.
 return esc(text.slice(0,i))+'\n\n<span class="draftBasis19">'+esc(text.slice(i+2))+'</span>'
}
function chatBody47(){
 const t=ui31,h=chat47;
 if(selected){
  const link=h.data?.jobs.includes(selected)?'<div class="return47">'+hButton47('back',t('返回对话','Back to chat'),'arrow')+'</div>':'';
  return link+(detail?.id===selected?task(detail):t('<span class="spin"></span> 正在读取任务','<span class="spin"></span> Reading task'))
 }
 return (h.data?.older?'<div class="earlier47">'+hButton47('older',t('加载更早消息','Load earlier messages'),'history')+'</div>':'')+messages.map(m=>{
  if(m.job){
   const job=store.jobs.find(j=>j.id===m.job);
   return '<button class="job47" data-h47="task" data-chat="'+m.job+'">'+ic('flow')+'<span>'+t('任务 #','Task #')+m.job+'</span>'+(job?tag(job):'')+'<span>'+esc(taskGuidance(job)||t('查看任务与结果','View task and result'))+'</span>'+ic('arrow')+'</button>'
  }
  if(m.user)return '<div class="bubble mine">'+esc(m.text)+agreementActions(m)+'</div>';
  return '<div class="msg">'+logo+'<div class="bubble theirs">'+(m.agreementNotice?esc(t(...m.agreementNotice)):draftText19(m.text))+'</div></div>'+controls48(m)
 }).join('')
}
function sendChat47(text,mode,inline=false){
 if(stopped92){enable();return}
 const h=chat47,origin47=inline||source61.question?0:selected;
 if(h.loading||h.broken){notify(ui31('历史记录正在加载或暂不可用。','History is loading or unavailable.'));return}
 if(source57.pending)return;
 if(has57()&&(mode!=='smart'||!smart57()||source57.reselect)){warn57();return}
 const blocked=reuseProblem59();
 if(blocked){notify(blocked,true);return}
 const editable=!first70()&&!selected&&!inline&&!source61.question&&!retry71;
 clearAgreement();
 retry71=null;
 if(selected){selected=0;detail=null;post('select',{id:0})}
 const request=inline||h.temp||h.id||source61.question?null:view47.status?.root?view47.status.request:null;
 const bubble={user:true,text},p=$('#prompt'),original=p.value;
 messages.push(bubble);p.value='';if(h.id)h.drafts.delete(h.id);busy=true;phase=ui31('正在理解任务','Interpreting task');
 const once48=h.once||undefined;h.once=null;
 const request47={text,mode,once48,preview:$('#preview').checked,thread47:h.id,temporary47:h.temp,origin47,git47:request};
 if(mode==='smart'&&smart57()&&!once48&&!has57()){
  request47.request61=++source61.serial;
  const prior=h.data?.turns?.at(-1);
  source61.pending={request:request47.request61,text:original,id:h.id,epoch:h.epoch,folder:store.folder,bubble,
   parent75:origin47||prior?.job,turn75:prior?.seq,
   missing82:inline?unnamedRequest82(text.trim()):'',expires82:Date.now()+300000}
  if(editable){
   agreementEdit=source61.pending;
   if(h.id===''&&!h.data&&messages.length===1&&request===null&&!view47.status?.root&&
      !request47.preview&&!queue97.active&&!queue97.wait.length&&!p.readOnly&&!composing86&&!$('#popup').open)
    agreementEdit.fresh={serial:queue97.serial,focus:document.activeElement}
  }
 }
 if(source57.names.length){
  request47.attachments=source57.names.slice();
  if(source57.reuse){
   // A follow-up is bound to the saved turn, never a continuation of a job.
   request47.reuse59=source57.reuse.token;request47.origin47=0
  }
  // Keep the picker requirement until the bound dispatch is acknowledged.
  source57.pending={names:source57.names,reuse:source57.reuse,question61:source61.question,
   text,id:h.id,epoch:h.epoch,folder:store.folder,bubble,
   expires78:Date.now()+300000,previous78:h.data?.turns?.at(-1)?.seq||0};
  source57.names=[];source57.reuse=null;p.readOnly=true
 }
 source61.question='';
 if(!inline&&!first70()&&!h.temp&&!once48&&!origin47&&!request&&!has57()&&!source57.pending&&
    !request47.preview&&['smart','chat'].includes(mode)){
  queue97.visible=lane97();queue97.active={lane:queue97.visible,text:text.trim()}
 }
 try{post('ask',request47)}
 catch(err){
  queue97.active=queue97.visible=null;
  if(!source57.pending&&!source61.pending){messages.pop();p.value=original}
  busy=false;settle61(true);settle57(false);
  notify(ui31('请求未送达。草稿和来源已恢复。','Request not sent. Your draft and sources were restored.'),true)
 }
 nav();draw(true)
}
function receiveChat47(m){
 const h=chat47,t=ui31,op=m.event,req=h.pending.get(m.serial);
 if(req){h.pending.delete(m.serial);if(req.epoch!==h.epoch)return}
 if(op==='saved'&&(h.temp||(h.id&&h.id!==m.data?.id)))return;
 if(op==='unavailable'){h.broken=true;h.loading=false;nav();if(check72.current)draw();else enable();return}
 if(op==='recent'){h.recent=m.items;nav();return}
 if(op==='blocked'||op==='invalid'){
  if(req?.cmd.endsWith('48')||req?.cmd.endsWith('93')){notify(t('记忆不可用。请检查重名、敏感内容或引用是否已过期。','Recall unavailable. Check duplicate names, private data or expired references.'),true);return}
  h.loading=false;enable();
  notify(op==='blocked'?t('任务运行中，请稍后再试。','Wait until the current task ends.'):t('无法读取或更新这条记录，请刷新后重试。','Could not access this record. Refresh and retry.'),true);return
 }
 if(op.endsWith('93')&&(!req||req.cmd!==op||m.id!==h.id||h.temp))return;
 if(op==='preview93'){showPreview93(m);return}
 if(op.endsWith('48')||op==='layers93'){
  if(m.id!==h.id||!h.id||h.temp)return;
  if(!m.data){handle48(m);return}
  h.once=null;
  notify(t('记忆设置已更新','Recall updated'))
 }
 if(op==='browse'){results47(m);return}
 if(op==='confirm'){
  popup(t('删除这段对话？','Delete this chat?'),'<p>'+esc(m.title)+'</p>'+hint47(t('将清除本机聊天内容和关联记录。工作区文件、原任务和 Git 仓库会保留。此操作无法撤销。','This permanently removes the local transcript and links. Files, tasks and repositories stay intact.')),
   t('确认删除','Delete permanently'),()=>hist47('remove',{id:m.id,ticket:m.ticket}));return
 }
 if(op==='remove'){
  h.once=null;
  if(m.id===h.id)freshChat47(false,false);
  else if(h.id)hist47('sync');
  h.drafts.delete(m.id);
  notify(t('已删除对话','Chat deleted'));return
 }
 if(op==='code'){
  if(m.id!==h.id||m.serial!==h.codeSerial||view47.tab!=='git')return;
  view47.view=null;view47.archive=m.data;view47.key='';render47();return
 }
 if(op==='lookup'||op==='open'){
  h.once=null;
  h.loading=false;
  if(op==='open'){
   closeOnSwitch74();
   // Opening already clears temporary messages, pending prompts and one-off
   // recall on the host. A second "fresh" would detach the reopened chat.
   draft47();startView47(m.data.id);page='chat';post('select',{id:0})
  }
  if(!m.data){enable();return}
 }
 if(!m.data)return;
 if(op==='older'&&m.id===h.id&&h.data){
  const c=$('#page'),before=c.scrollHeight;
  const more=m.data.turns.filter(a=>a.seq<h.data.turns[0].seq);
  h.data.turns=more.concat(h.data.turns);h.data.older=m.data.older;
  messages=transcript47(h.data);draw();c.scrollTop+=c.scrollHeight-before;return
 }
 if(!['open','saved','lookup'].includes(op)&&m.data.id!==h.id)return;
 if(op==='saveDiff')notify(t('已保存当前差异预览','Diff preview saved'));
 if(['open','saved','lookup'].includes(op)){
  if(op==='saved'){receivedName71(m.data);source61.pending=null;source61.question=''}
  if(op==='lookup'&&m.data.id!==h.id){
   const draft=h.drafts.get(m.data.id);
   source61.pending=null;source61.question='';
   if(draft&&draft.folder===store.folder){
    source61.question=draft.question61||'';
    $('#prompt').value=draft.text;source57.names=draft.names.slice();source57.reselect=draft.reselect
    source57.reuse=draft.reuse?{...draft.reuse,confirm:true}:null
   }
  }
  h.id=m.data.id;h.data=m.data;h.folder59=store.folder;h.temp=false;messages=transcript47(m.data)
  if(op==='saved')settle57(true)
 }else if(h.data){
  let {turns,older}=h.data;
  if(retry71?.report&&pair75(m.data)!==retry71.report)retry71=null;
  if(retry71?.missing82&&namingKey82(m.data,retry71.missing82)!==retry71.key)retry71=null;
  if(retry71?.naming78&&namingKey78(m.data,retry71.naming78)!==retry71.key)retry71=null;
  // The approval refresh may add a verified link after the report was
  // planned. Preserve the already-loaded pages and all original chat text.
  if(Array.isArray(m.data.turns)){
   const fresh=new Map(m.data.turns.map(t=>[t.seq,t]));
   turns=turns.map(row=>{
    const current=fresh.get(row.seq);
    if(!current||!row.job)return row;
    if(current.job===row.job&&current.ask===row.ask&&current.reply===row.reply&&Object.hasOwn(current,'retry75'))
     return {...row,retry75:current.retry75};
    if(!Object.hasOwn(row,'retry75'))return row;
    const {retry75,...plain}=row;return plain
   })
  }
  h.data={...m.data,turns,older,synced78:m.data.turns}
 }
 view47.key='';nav();draw(op==='saved'||op==='open')
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-h47]');if(!b)return;
 const {h47:op,chat:id}=b.dataset,h=chat47,t=ui31;
 if(op==='browse'){browseChats47();return}
 if(op==='next'||op==='prev'){searchHistory47(+id);return}
 if(!canChange47())return;
 if(op==='open'){h.loading=true;hist47('open',{id});enable();return}
 if(op==='task'){taskView47(+id,true);return}
 if(op==='back'){backChat47();return}
 if(op==='older'){hist47('older',{before:h.data.older});return}
 if(op==='options'){chatOptions47(id);return}
 if(op==='rename'){
  popup(t('重命名对话','Rename chat'),field('title',t('对话标题','Title'),'',80),t('保存','Save'),v=>hist47('rename',{id,title:v.title.trim()}));
  const input=$('#popup input');input.value=h.editTitle;input.select();return
 }
 if(op==='confirm'||op==='pin'){$('#popup').close();hist47(op,{id});return}
 if(op==='temporary'){
  popup(t('临时对话','Temporary chat'),hint47(t('只进行文字问答，离开这段对话后无法恢复。不会写入折页历史或保存代码快照。当前模型的处理方式保持不变。','Text only. Leaving clears this chat. Fold saves no transcript or Git snapshots. The configured model still processes messages.')),
   t('开始临时对话','Start temporary chat'),()=>freshChat47(true));return
 }
 if(op==='code'){h.codeSerial=hist47('code',{seq:+id});return}
 if(op==='live'){
  view47.repo=view47.archive.root;view47.archive=null;
  const input=$('#repo47');if(input)input.value=view47.repo;
  loadRepo47();return
 }
 if(op==='saveDiff'){
  const request=view47.result?.request;
  popup(t('保存这份代码差异？','Save this diff?'),hint47(t('将当前显示的差异和本地路径保存到本对话。请确认没有敏感信息。','Stores the visible diff and path in this local chat. Check for sensitive content first.')),t('保存差异','Save diff'),()=>hist47('saveDiff',{request}));return
 }
 if(op==='closeArchive'){view47.archive=null;view47.key='';render47()}
});
function archiveList47(){
 const entries=chat47.data?.codes||[],t=ui31;
 if(!entries.length)return '';
 return '<details class="past47" '+(!view47.status?'open':'')+'><summary>'+t('对话中的快照','Chat snapshots')+' · '+entries.length+'</summary><div>'+
  entries.map(item=>'<button data-h47="code" data-chat="'+item.seq+'">'+ic(item.kind==='status'?'branch47':'file')+'<span>'+esc(item.label)+'<small>'+esc(item.stamp.slice(0,16).replace('T',' '))+' · '+(item.kind==='status'?t('变更清单','Change list'):t('差异预览','Saved diff'))+'</small></span></button>').join('')+'</div></details>'
}
function archived47(d){
 const t=ui31;
 const title=d.kind==='status'?d.branch:d.entry.path||d.entry.subject||d.entry.oid;
 const changes=d.kind==='status'?d.changes.map(c=>'<div class="savedFile47"><code>'+esc(c.code)+'</code><span>'+esc(c.path)+'</span><small>'+parts47()[c.part]+'</small></div>').join(''):null;
 return '<div class="previewHead47">'+hButton47('closeArchive',t('返回列表','Back'),'arrow','',false)+'<strong>'+esc(title)+'</strong>'+hButton47('live',t('查看当前','View live'))+'</div>'+
  '<div class="list47"><div class="snapshot47">'+t('历史快照','Snapshot')+' · '+esc(d.date.slice(0,19).replace('T',' '))+'<br>'+esc(d.root)+(d.head?'<br>'+esc(d.head.slice(0,10)):'')+'</div>'+
  (changes===null?'<pre>'+esc(d.text)+'</pre>':changes||hint47(t('当时没有变更。','No changes at capture time.')))+
  (d.limited||d.clipped?hint47(t('快照只保留了部分内容。','Partial snapshot.')):'')+'</div>'
}

// Task side panels. Keep previews, repository paths and diffs out of model input.
icons.branch47='M6 3v12m0 0a3 3 0 1 0 .01 0M18 3a3 3 0 1 0 .01 0M18 9c0 5-4 9-9 9';
const panes47={files:['文件','Files','folder'],sources:['来源','Sources','book'],git:['代码变更','Code changes','branch47']};
const dock47=document.createElement('aside');
dock47.id='dock47';dock47.hidden=true;$('#monitor').before(dock47);
const view47={tab:'',scope:null,serial:0,lang:'',key:''};
function title47(k){const [zh,en]=panes47[k];return ui31(zh,en)}
function buttons47(){
 if(page!=='chat'||first70())return '';
 return '<div class="tabs47" role="group" aria-label="'+ui31('对话侧栏','Chat panels')+'">'+Object.entries(panes47).map(([key,[,,icon]])=>{
  const name=title47(key);
  return '<button type="button" data-pane="'+key+'" aria-expanded="'+(key===view47.tab)+'" aria-controls="dock47" title="'+name+'" aria-label="'+name+'">'+ic(icon)+'<span>'+name+'</span></button>'
 }).join('')+'</div>'
}
// v0.48. Only explicit user actions can save notes or borrow another chat.
icons.recall48='M12 3a7 7 0 0 0-4 12.74V18h8v-2.26A7 7 0 0 0 12 3ZM9 21h6M12 9v6M9.5 10.5l2.5 2 2.5-2';
panes47.memory=['对话记忆','Recall','recall48'];
function mButton48(op,label,seq=0){
 return '<button type="button" data-m48="'+op+'" data-seq="'+seq+'">'+esc(label)+'</button>'
}
function labels48(){
 const t=ui31;
 return {chat:t('仅本对话','This chat'),project:t('项目约定','Project'),preference:t('个人偏好','Preference'),skill:t('技能经验','Skill note'),
  once:t('单次引用','One-time quote'),recent:t('最近对话','Recent'),match:t('匹配原话','Match'),answer:t('旧回答','Past answer'),summary:t('要点','Highlight')}
}
function refs48(items){
 return items.map(r=>'<details class="entry48"><summary>'+labels48()[r.kind]+' · #'+r.seq+' · '+esc(r.stamp.slice(5,16).replace('T',' '))+'</summary><p>'+esc(r.text)+'</p></details>').join('')
}
function recallPanel48(){
 const h=chat47,d=h.data?.memory48,t=ui31;
 if(!d||h.temp)return hint47(h.temp?t('临时对话不会读取或写入长期记忆。','Temporary chats cannot access saved memory.'):t('发送第一条消息后可管理记忆。项目便签只在同一项目共享，偏好在工作区共享。','Send a message to manage recall. Shared notes stay in this workspace.'));
 const button=mButton48('pause',d.paused?t('恢复记忆','Resume'):t('暂停记忆','Pause'));
 const top='<div class="ctrl48"><b>'+t('本对话','This chat')+'</b>'+button+'</div>';
 if(d.paused)return top+hint47(t('已暂停。普通消息仍保存在历史中，回答时不使用历史和便签。本对话的共享便签也已暂停。','Paused. Messages are still saved. History and notes are excluded from answers. Sharing from this chat is paused too.'));
 return top+'<div class="list47 memory48">'+layerCard93(d)+hint47(t('自动回看本对话。仅文字问答使用记忆，任务仍需单独授权。','Only this chat is recalled automatically. Memory is for text answers. Tasks need separate approval.'))+
  (d.layers?.enabled.episode===false?'':'<div class="ctrl48">'+mButton48(h.once?'cancel':'search',h.once?t('取消单次引用','Cancel quote'):t('引用其他对话一次…','Quote another chat once…'))+'</div>')+
  section47(t('已确认的记忆','Saved notes'),d.notes.length)+
  (d.notes.map(n=>'<article class="entry48"><small>'+labels48()[n.scope]+' · #'+n.seq+deadline93(n)+'</small><b>'+esc(n.label)+'</b><p>'+esc(n.value)+'</p>'+
    (n.active===false?'':mButton48('edit',t('修正','Edit'),n.seq))+mButton48('forget',t('忘记','Forget'),n.seq)+'</article>').join('')||
    hint47(t('从消息下方选择「记住」，可保存本对话约定、项目约定或个人偏好。','Use Remember under a message to save a note for this chat or workspace.')))+
  section47(t('对话要点','Highlights'))+hint47(t('从首条和近期约定摘录，可能包含旧说法。','Extracts from the opening and recent decisions may be outdated.'))+
  d.highlights.map(r=>'<div class="entry48"><small>#'+r.seq+' · '+esc(r.stamp.slice(5,16).replace('T',' '))+'</small><p>'+esc(r.text)+'</p>'+mButton48('edit',t('记住','Remember'),r.seq)+mButton48('omit',t('排除','Exclude'),r.seq)+'</div>').join('')+
  section47(t('上次回答的上下文','Last answer context'),d.refs.length)+
  (refs48(d.refs)||hint47(t('暂无可显示的引用。','No references to display.')))+
  hint47(t('展开查看候选原文。模型可能只收到节选，也可能没有采用。','Expand to see the source. The model may receive only an excerpt or ignore it.'))+'</div>'
}
function controls48(m){
 const d=chat47.data?.memory48,t=ui31;
 if(!m.seq||!d||d.paused||m.job)return '';
 const excluded=d.omitted.includes(m.seq);
 const buttons=excluded?mButton48('restore',t('已排除 · 恢复','Excluded · Restore'),m.seq):
  mButton48('trace',t('查看上下文','View context'),m.seq)+mButton48('edit',d.notes.some(n=>n.seq===m.seq)?t('修正记忆','Edit note'):t('记住','Remember'),m.seq)+mButton48('omit',t('排除','Exclude'),m.seq);
 return '<div class="tools48">'+buttons+'</div>'
}
function handle48(m){
 const h=chat47,t=ui31;
 if(m.id!==h.id||h.temp||!h.id)return;
 if(m.event==='trace48'){
  popup(t('本轮回答的上下文','Context for this answer'),'<div class="memory48">'+hint47(t('列出送入模型的历史来源，原文可能经过截取。已失效的引用会隐藏。','Source texts may have been shortened. Revoked items are hidden.'))+
   (refs48(m.refs)||hint47(t('没有可显示的历史来源。','No history available.')))+'</div>');return
 }
 if(m.event==='search48'){
  const box=$('#matches48');
  if(!box||h.matchSerial!==m.serial)return;
  h.matches=m.items;
  box.innerHTML=m.items.map(r=>'<article class="entry48"><small>'+esc(r.title)+' · #'+r.seq+'</small><p>'+esc(r.ask)+'</p>'+mButton48('select',t('选择原话','Select quote'),r.seq)+'</article>').join('')||hint47(t('未找到可引用的原话。','No eligible quotes.'));return
 }
 if(m.event==='borrow48'){
  if(has57()||source57.pending){hist47('cancel48');warn57();return}
  h.once=m.token;h.matches=[];$('#mode').value='chat';view47.key='';draw();
  notify(t('仅下一次文字问答引用这条消息，5 分钟内有效。','Applies once to the next text answer within five minutes.'))
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-m48]');if(!b||!canChange47())return;
 const h=chat47,d=h.data?.memory48,t=ui31,op=b.dataset.m48,seq=Number(b.dataset.seq);
 if(!d||!h.id||h.temp)return;
 const n=d.notes.find(v=>v.seq===seq);
 if(op==='cancel'){h.once=null;hist47('cancel48');view47.key='';draw();return}
 if(op==='pause'){hist47('pause48',{value:!d.paused});return}
 if(op==='trace'){hist47('trace48',{seq});return}
 if(op==='restore'){hist47('omit48',{seq,value:false});return}
 if(op==='omit'||op==='forget'){
  popup(op==='omit'?t('排除这轮对话？','Exclude this turn?'):t('忘记这条记忆？','Forget this note?'),
   hint47(t('移除相关便签并停止回看该轮及依赖它的回复。已保存的对话原文仍会保留。','Removes the note and excludes this turn and dependent replies from recall. Saved transcripts remain.')),
   t('确认','Confirm'),()=>hist47(op==='omit'?'omit48':'forget48',{seq,rev:n?.rev,value:true}));return
 }
 if(op==='edit'){
  const sid=h.id,epoch=h.epoch;
  const items=Object.entries(labels48()).slice(0,4).filter(([k])=>
   (!n||n.local||k===n.scope)&&d.layers?.enabled[k==='chat'?'working':k]!==false);
  if(!items.length||n?.active===false){notify(t('请先开启对应记忆层。','Enable the relevant layer first.'));return}
  if(!n&&items[0][0]!=='chat')items.unshift(['',t('请选择使用范围','Choose a scope')]);
  popup(t('确认记忆','Confirm memory'),field('label',t('名称','Name'),t('例如　交付格式','Example — Delivery format'),30)+
   field('value',t('当前约定','Current value'),'',240)+selectField('scope',items,t('使用范围','Scope'))+
   selectField('duration',durations93(!!n),t('有效期','Duration'))+
   hint47(t('项目和技能便签在同名项目内共享。偏好跨本工作区使用。技能名称请写关键词，匹配时只提供文字参考。到期后排除原消息，保留聊天记录。','Project and skill notes stay in the same project. Preferences span this workspace. Use keywords in skill names. Matching notes are text only. Expiry excludes the source but keeps the transcript.')),
   t('保存记忆','Save note'),v=>{
    if(sid===h.id&&epoch===h.epoch&&!h.temp)hist47('save48',{seq,rev:n?.rev,revision93:d.layers?.revision,...v})
   });
  $('#popup [name=label]').value=n?.label||'';
  $('#popup [name=value]').value=n?.value||(h.data.turns.find(r=>r.seq===seq)?.ask||d.highlights.find(r=>r.seq===seq)?.text||'').slice(0,240);
  $('#popup [name=scope]').value=n?.scope||items[0][0];return
 }
 if(op==='search'){
  popup(t('引用其他对话','Quote from another chat'),'<div class="memory48">'+hint47(t('搜索同一项目其他对话中你发过的文字。只引用你确认的一条。','Search your messages in other chats in this project. Only the selected quote can be used.'))+
   '<input type="search" id="find48" autocomplete="off" maxlength="100" placeholder="'+t('输入关键词','Search messages')+'"><div id="matches48"></div></div>');
  const el=$('#find48');el.focus();
  el.oninput=()=>{h.matchSerial=el.value.trim()?hist47('search48',{query:el.value}):0;$('#matches48').replaceChildren()};return
 }
 if(op==='select'){
  if(has57()||source57.pending){warn57();return}
  const r=h.matches?.find(v=>v.seq===seq);if(!r)return;
  popup(t('仅引用一次？','Quote once?'),'<p class="pre">'+esc(r.ask)+'</p>'+hint47(t('下一条消息仅作文字问答，回复可能复述原话并保存在此对话。','The next message will use text chat only. Its saved reply may repeat this quote.')),
   t('仅此一次','Use once'),()=>hist47('borrow48',{seq}))
 }
});

function reset47(){
 Object.assign(view47,{scope:selected,serial:view47.serial+1,key:'',search:'',repo:'',archive:null,status:null,waiting:'',result:null,view:null,filter:'all',scroll:0})
 dock47.replaceChildren()
}
function toggle47(tab){
 view47.tab=tab===view47.tab?'':tab;
 if(view47.tab)resourceOpen=false;
 header();draw()
}
function action47(a,title,icon='',label=true,extra=''){
 return '<button type="button" data-panel-act="'+a+'" title="'+esc(title)+'" aria-label="'+esc(title)+'" '+extra+'>'+(icon?ic(icon):'')+(label?esc(title):'')+'</button>'
}
function hint47(value){return '<p class="hint47">'+esc(value)+'</p>'}
function section47(text,count){return '<h4>'+esc(text)+(count===undefined?'':'<span>'+count+'</span>')+'</h4>'}
function panelError47(key){
 const errors={
  repo:['请粘贴本机 Git 仓库根目录。需包含 .git 文件夹。','Enter a local repository root containing a .git directory.'],
  nogit:['未找到 Git。安装 Git for Windows 后重启折页。','Install Git for Windows and restart Fold.'],
  filters:['此仓库配置了外部文件过滤器。为避免运行外部程序，已停止读取。','External file filters are configured. Fold stopped to avoid running them.'],
  large:['变更列表过大，无法完整显示。','The change list is too large to display.'],
  missing:['无法预览此文件。请刷新列表，检查文件是否可用。','Preview unavailable. Refresh the list and check the file.'],
  binary:['二进制文件无法显示文本差异。','Binary file. No text diff available.'],
  stale:['列表已更新，请刷新重试。','The list has changed. Refresh and try again.'],
  git:['Git 读取失败或超时，请检查目录和权限。','Git did not respond. Check the path and permissions.']
 };
 return '<p class="warn47" role="status">'+esc(ui31(...(errors[key]||errors.git)))+'</p>'
}
function request47(cmd,data={}){
 const v=view47;
 v.waiting=cmd;v.result=null;
 post('panels47',{cmd,request:++v.serial,...data});render47()
}
function receive47(msg){
 const v=view47;
 if(msg.request!==v.serial||!v.waiting)return;
 if(v.waiting==='status'){
  v.status=msg;
  if(msg.root){skipAutoSuggestion();v.repo=msg.root;if(chat47.id&&!chat47.temp)hist47('attach',{request:msg.request})}
 }else v.result=msg;
 v.waiting='';render47()
}
function fileRows47(){
 const t=ui31, pattern=view47.search.toLowerCase().trim();
 const outputs=selected&&detail?.id===selected?new Set(detail.steps.filter(s=>s.state==='done'&&s.op==='create').map(s=>s.path)):new Set();
 const linked=chat47.data?.files||[];
 const names=store.files.filter(f=>!f.endsWith('/')&&f.toLowerCase().includes(pattern));
 const relevant=linked.filter(x=>x.path.toLowerCase().includes(pattern));
 const related=relevant.filter(x=>names.includes(x.path)&&!outputs.has(x.path)).map(x=>x.path);
 const lost=relevant.filter(x=>!store.files.includes(x.path));
 const made=names.filter(f=>outputs.has(f)), rest=names.filter(f=>!outputs.has(f)&&!related.includes(f));
 function group(title,items){
  if(!items.length)return '';
  return section47(title,items.length)+items.map(f=>'<div class="file47"><button data-panel-act="preview" data-file="'+esc(f)+'" title="'+esc(f)+'">'+ic(/\.xlsx$/i.test(f)?'sheet':'file')+'<span>'+esc(f)+'</span></button>'+
   insert57(f,false)+'</div>').join('')
 }
 return group(t('本次任务生成','Created by this task'),made)+
  group(t('对话关联文件','Linked to this chat'),related)+
  (lost.length?section47(t('当前列表中不可用','Unavailable in this list'),lost.length)+lost.map(x=>hint47(x.path)).join(''):'')+
  group(t('工作区','Workspace'),rest)+
  (!names.length?hint47(pattern?t('没有匹配的文件。','No matching files.'):t('工作区暂无可用文件。','No supported files in the workspace.')):'')+
  (store.files.length>=100?hint47(t('当前仅显示工作区前 100 个条目中的文件。','Showing files from the first 100 workspace entries.')):'')
}
function insert57(file,label){
 if(source57.reuse||chat47.temp||chat47.once||(smart57()&&!local57(file)))return '';
 const name=smart57()?ui31('添加来源','Attach source'):ui31('插入路径','Insert path');
 return action47('insert',name,'plus',label,'data-file="'+esc(file)+'"')
}
function files47(){
 const t=ui31;
 return '<label class="search47">'+ic('search')+'<input type="search" id="search47" value="'+esc(view47.search)+'" aria-label="'+t('搜索文件','Search files')+'" placeholder="'+t('搜索文件名或路径','Search name or path')+'"></label>'+
  '<div class="list47" id="files47">'+fileRows47()+'</div><div class="foot47">'+action47('workspace',t('打开工作区','Open workspace'),'folder')+
  '<small>'+(chat47.temp||chat47.once?'':source57.reuse?t('只读沿用中','Read-only reuse'):smart57()?t('＋ 添加来源，最多六份','＋ Attach up to six sources'):t('＋ 仅插入路径','＋ inserts a path only'))+'</small></div>'
}
function sourceRow56(item){
 if(!citedRow73(item))return '';
 const row=item.project56;
 const output=row.outputRow===undefined?row.row:row.outputRow;
 const label=(row.table77?ui31('Markdown 表格 · ','Markdown table · '):'')+ui31('输出第 '+output+' 行','Output row '+output);
 const fields=row.fields.map(f=>esc(f.name)+' · '+ui31('原文第 '+f.line+' 行','source line '+f.line));
 const r=row.record60;
 const separate=duplicate60(r)&&row.fields.every(f=>fieldKey60(f.name)!==fieldKey60(r.field)&&!r.lines.includes(f.line));
 const note=separate?ui31('已确认单条记录。「'+r.field+'」重复（原文第'+r.lines.join('、')+'行），本次未采用。',
  'One record confirmed. Duplicate “'+r.field+'” (lines '+r.lines.join(', ')+') was not used for this answer.'):'';
 return '<small><b>'+label+'</b><br>'+fields.join('<br>')+'</small>'+(note?'<small>'+esc(note)+'</small>':'')
}
function citedRow73(item){
 const row=item.project56;
 return item.cited===true&&Number.isSafeInteger(row?.row)&&row.row>0&&
  (Object.hasOwn(row,'table77')?
   row.table77===true&&row.row<=6&&row.outputRow===row.row+2&&Number.isSafeInteger(row.outputRow)&&
    Array.isArray(row.fields)&&row.fields.length<=6&&row.fields.every(f=>f?.line<=16384):
   row.outputRow===undefined||Number.isSafeInteger(row.outputRow)&&row.outputRow===row.row+1)&&
  Array.isArray(row.fields)&&row.fields.length>0&&
  row.fields.every(f=>typeof f?.name==='string'&&Number.isSafeInteger(f.line)&&f.line>0)&&
  new Set(row.fields.map(f=>f.line)).size===row.fields.length&&
  new Set(row.fields.map(f=>f.name.normalize('NFKC').toLowerCase())).size===row.fields.length
}
function sources47(){
 const t=ui31;
 if(!selected&&!chat47.data?.sources.length)return hint47(t('当前对话没有可核实的外部来源。任务读完文件或网页后，依据会显示在这里。','No recorded sources in this chat. Completed file and web reads will appear here.'));
 if(selected&&detail?.id!==selected)return hint47(t('正在读取任务…','Reading task…'));
 const entries=(selected?detail.sources:chat47.data.sources)||[];
 let s=section47(selected?t('任务 #','Task #')+selected:t('对话来源','Chat sources'),entries.length);
 if(!entries.length)return s+hint47(t('此任务还没有成功读取的资料。','This task has no successful reads yet.'));
 s+=hint47(t('以下是执行时保存的摘录。仅在有明确引用记录时标记引用行。','Excerpts were captured during execution. Citations are shown only when recorded.'));
 return s+entries.map(item=>'<details class="source47"><summary>'+ic(item.web?'link':'file')+'<span>'+esc(item.title||item.path)+'<small>'+
  (item.job?t('任务 #','Task #')+esc(item.job)+' · ':'')+t('步骤 ','Step ')+esc(item.step)+' · '+(item.cited?t('已引用','Cited'):t('已读取','Read'))+'</small>'+sourceRow56(item)+'</span></summary>'+
  (item.title?'<small>'+esc(item.path)+'</small>':'')+'<pre>'+esc(item.excerpt||t('没有文本摘录','No text excerpt'))+(item.clipped?'\n…':'')+'</pre></details>').join('')
}
function loadRepo47(){
 const v=view47;
 v.repo=($('#repo47')?.value??v.repo).trim().replace(/^"(.*)"$/,'$1');
 v.filter='all';v.status=null;v.archive=null;v.view=null;v.scroll=0;
 request47('status',{root:v.repo})
}
function parts47(){
 return {work:ui31('未暂存','Unstaged'),index:ui31('已暂存','Staged'),new:ui31('未跟踪','Untracked'),conflict:ui31('冲突','Conflicts')}
}
function git47(){
 if(view47.archive)return archived47(view47.archive);
 const t=ui31,v=view47,d=v.status, title=t('本地 Git 仓库','Local Git repository');
 const form='<form id="repoForm47"><label for="repo47">'+title+'</label><div><input id="repo47" type="text" autocomplete="off" spellcheck="false" maxlength="1024" value="'+esc(v.repo)+'" placeholder="'+t('粘贴仓库根目录路径','Paste repository path')+'"><button type="submit">'+t('查看','View')+'</button></div></form>';
 if(v.waiting==='status')return form+hint47(t('正在读取本地仓库…','Reading repository…'));
 if(!d||d.error)return form+archiveList47()+(d?panelError47(d.error):'')+hint47(t('留空可检查默认工作区。仅查看你信任的本地仓库。改动属于整个仓库，可能来自其他应用。','Leave blank for the workspace. Inspect only trusted local projects. Changes include work from other apps.'));
 const label=parts47();
 const changes=d.changes;
 const history=d.history.map((h,i)=>'<button class="commit47" data-panel-act="commit" data-index="'+i+'"><span>'+esc(h.subject||h.oid.slice(0,8))+'<small>'+esc(h.oid.slice(0,8))+' · '+esc(h.date)+'</small></span></button>').join('');
 const groups=Object.entries(label).map(([part,name])=>{
  const rows=changes.map((c,i)=>c.part===part?'<button class="change47" data-panel-act="diff" data-part="'+part+'" data-index="'+i+'" title="'+esc(c.path)+'"><code>'+esc(c.code)+'</code><span>'+esc(c.path)+'</span></button>':'').filter(Boolean);
  return rows.length?section47(name,rows.length)+rows.join(''):''
 }).join('');
 return form+archiveList47()+'<div class="branch47">'+ic('branch47')+'<strong>'+esc(d.branch)+'</strong><small>'+t('整个仓库 · 只读','Repository · read only')+'</small></div>'+
  '<div class="switch47">'+action47('changes',t('变更','Changes')+' '+changes.length,'',true,'aria-pressed="'+(v.filter!=='history')+'"')+
  action47('history',t('最近提交','Recent commits'),'',true,'aria-pressed="'+(v.filter==='history')+'"')+'</div><div class="list47">'+
  (v.filter==='history'?(history||hint47(t('尚无提交记录。','No commits yet.'))):((d.limited?hint47(t('仅显示前 1,000 项。','Showing the first 1,000 entries.')):'')+(groups||hint47(t('没有可显示的变更。','No changes to show.')))))+'</div>'
}
function preview47(){
 const v=view47, t=ui31, d=v.result, file=v.view.cmd==='preview';
 const caption=v.view.part?parts47()[v.view.part]:v.view.oid?.slice(0,8);
 const top='<div class="previewHead47">'+action47('back',t('返回列表','Back to list'),'arrow',false)+'<strong>'+esc(v.view.title)+(caption?'<small>'+esc(caption)+'</small>':'')+'</strong>'+
  (file?insert57(v.view.title,true):
   (chat47.id&&d?.text?hButton47('saveDiff',t('保存差异','Save diff')):''))+'</div>';
 if(!d)return top+hint47(t('正在读取…','Reading…'));
 if(d.error)return top+panelError47(d.error);
 const body=file?esc(d.text):d.text.split('\n').map(line=>{
  const kind=line.startsWith('@@')?'pos':line.startsWith('+')?'add':line.startsWith('-')?'del':'ctx';
  return '<span class="'+kind+'">'+esc(line)+'</span>'
 }).join('\n');
 return top+'<pre class="list47 '+(file?'':'diff47')+'">'+(body||t('没有可显示的文本。','No text to display.'))+'</pre>'+
  (d.clipped?hint47(t('仅显示部分内容。','Preview truncated.')):'')
}
function render47(){
 const v=view47, tab=v.tab,t=ui31;
 if(v.scope!==selected)reset47();
 dock47.hidden=page!=='chat'||first70()||!tab;
 if(dock47.hidden)return;
 const preview=v.view&&v.view.tab===tab;
 const key=JSON.stringify([selected,tab,chat47.id,smart57(),!!source57.reuse,!!chat47.once,chat47.temp,v.archive?.date,english31(),v.waiting,v.serial,preview,v.status?.request,v.result?.request,v.filter,
  !preview&&tab==='files'?[store.files,detail?.steps]:tab==='sources'?[detail?.id,detail?.sources]:null]);
 if(key===v.key)return;
 v.key=key;
 dock47.classList.toggle('wide47',!!preview||(tab==='git'&&!!v.archive));
 dock47.setAttribute('aria-label',title47(tab));
 dock47.innerHTML='<div class="bar47">'+ic(panes47[tab][2])+'<h3>'+title47(tab)+'</h3>'+
  (preview||(tab==='git'&&v.archive)?'':action47('refresh',t('刷新','Refresh'),'refresh',false))+action47('close',t('关闭侧栏','Close panel'),'close',false)+'</div>'+
  (preview?preview47():tab==='files'?files47():tab==='sources'?'<div class="list47">'+sources47()+'</div>':tab==='memory'?recallPanel48():git47());
 if(!preview&&v.scroll&&dock47.querySelector('.list47'))dock47.querySelector('.list47').scrollTop=v.scroll
}
dock47.addEventListener('input',e=>{
 if(e.target.id==='search47'){view47.search=e.target.value;$('#files47').innerHTML=fileRows47()}
 if(e.target.id==='repo47'){
  const v=view47;
  v.repo=e.target.value;
  if(v.status||v.waiting==='status'){
   // A different root needs an explicit reload. Preserve IME input and the caret.
   if(v.waiting==='status'){v.serial++;v.waiting=''}
   v.status=null;v.filter='all';v.scroll=0;
   const form=$('#repoForm47');
   while(form.nextSibling)form.nextSibling.remove()
  }
 }
});
dock47.addEventListener('submit',e=>{e.preventDefault();loadRepo47()});
document.addEventListener('click',e=>{
 const button=e.target.closest('[data-pane],[data-panel-act]');
 if(!button)return;
 if(button.dataset.pane){toggle47(button.dataset.pane);return}
 const v=view47,{panelAct:a,file,index}=button.dataset;
 if(a==='close'){toggle47('');return}
 if(a==='workspace'){post('openWorkspace');return}
 if(a==='refresh'){if(v.tab==='git')loadRepo47();else if(v.tab==='memory'&&chat47.id)hist47('sync');else post('refresh');return}
 if(a==='insert'){
  if(!addSource57(file))return;
  if(window.matchMedia('(max-width:1100px)').matches)toggle47('');
  $('#prompt').focus();return
 }
 if(a==='history'||a==='changes'){v.filter=a==='history'?'history':'all';v.scroll=0;render47();return}
 if(a==='back'){v.view=null;v.waiting='';v.result=null;v.serial++;render47();return}
 if(['diff','commit','preview'].includes(a)){
  const item=a==='preview'?null:(a==='diff'?v.status.changes:v.status.history)[Number(index)];
  v.scroll=dock47.querySelector('.list47')?.scrollTop||0;
  v.view={tab:v.tab,cmd:a,title:file||item.path||item.subject||item.oid,part:item?.part,oid:item?.oid};
  request47(a,file?{name:file}:{root:v.status.root,index:Number(index)})
 }
});

nav();draw();


// Read-only window advice lives outside the conversation and never calls focus().
const observe45=document.createElement('section'), trigger45=document.createElement('button');
observe45.id='observe45';observe45.hidden=true;trigger45.id='trigger45';
$('#stage').before(observe45);$('.preview').before(trigger45);
let state45={mode:'off'};
function send45(cmd,detail={}){post('watch45',{cmd,lang:english31()?'en':'zh',...detail})}
function ask45(text,route=text){
 const enControl=text.match(/^\s*(pause|stop|resume|end) (?:watching|observation|monitoring)[. !]*$/i);
 if(enControl){const cmd=enControl[1].toLowerCase();send45(cmd==='end'?'stop':cmd);return true}
 const control=text.match(/^\s*(?:请|帮我)?(暂停|继续|恢复|停止|结束|取消)(?:实时|持续|窗口|屏幕)?(?:观察|观察模式|监看|辅助|视觉辅助)[。！! ]*$/);
 if(control){send45(({暂停:'pause',继续:'resume',恢复:'resume'})[control[1]]||'stop');return true}
 if(!/(实时|持续|一直|主动|帮我|替我|开始|边玩边).{0,12}(观察|监看|盯着|看着|看屏|分析.{0,4}画面|视觉辅助)|(观察|看着|看一下|盯着|看我).{0,60}(屏幕|窗口|游戏|给.{0,4}建议|提醒|提示|文明)|\b(watch|monitor|observe)\b.{0,70}\b(screen|window|game|civilization|advise|tips|suggestions)\b/i.test(route))return false;
 send45('choose',{goal:text});return true
}
trigger45.onclick=()=>{if(!first70())has57()||source57.pending?warn57():send45('choose',{goal:$('#prompt').value.trim()})};
function render45(m){
 state45=m;
 const t=ui31,box=observe45;
 trigger45.textContent=t('窗口观察','Watch window');
 trigger45.hidden=m.mode!=='off';
 if(m.mode==='off'){
  box.hidden=true;box.replaceChildren();
  if(m.reason==='expired')notify(t('本次观察已到时，画面和建议已清除。','Session expired. Frames and notes cleared.'));
  return
 }
 box.hidden=false;
 const reason={
  lost:t('窗口已变化、最小化或选择已过期。请重新选择。','The window changed, was minimized or selection expired. Choose again.'),
  models:t('请先启动折页托管、可看图的本地双模型。接口模式不接收画面。','Start both local vision-capable models in Fold. API profiles cannot receive frames.'),
  capture:t('画面空白或暂时读不到。可尝试窗口化显示后继续。','No readable frame. Try windowed mode, then resume.'),
  analysis:t('本次分析未完成，请检查模型后继续。','Analysis failed. Check both models and resume.'),
  empty:t('没有匹配的可见窗口，请检查窗口后刷新。','No matching visible window. Check the window and refresh.')
 }[m.reason]||'';
 if(m.mode==='choose'){
  const options=m.options.map(v=>'<option value="'+esc(v.key)+'">'+esc(v.label)+'</option>').join('');
  box.innerHTML='<div class="watchrow"><b>'+t('窗口观察','Watch window')+'</b><span>'+t('只读 · 仅限本机 · 30 分钟后自动停止','Read only · Local · Stops after 30 min')+'</span><button id="end45">'+t('取消','Cancel')+'</button></div>'+
    '<p>'+t('只分析选中的窗口，包含其中可能出现的私人内容。不会点击、打字或保存截图。','Only the selected window is analyzed, including private content it may show. No clicks, typing or saved screenshots.')+'</p>'+
    '<div class="watchrow"><select id="window45" aria-label="'+t('目标窗口','Target window')+'">'+(m.options.length===1?'':'<option value="">'+t('请选择窗口','Select a window')+'</option>')+options+'</select>'+
    '<button id="refresh45">'+t('刷新','Refresh')+'</button></div>'+
    '<div class="watchrow"><input id="goal45" maxlength="480" aria-label="'+t('关注目标','Goal')+'" placeholder="'+t('想让我留意什么？','What should I watch for?')+'"><select id="pace45" aria-label="'+t('采样间隔','Sample interval')+'"><option value="12">'+t('每 12 秒','Every 12 s')+'</option><option value="5">'+t('每 5 秒','Every 5 s')+'</option></select><button id="start45">'+t('开始观察','Start watching')+'</button></div>';
  $('#goal45').value=m.goal;
  const sync=()=>$('#start45').disabled=!$('#window45').value;
  $('#window45').onchange=sync;sync();
  $('#refresh45').onclick=()=>send45('choose',{goal:$('#goal45').value});
  $('#start45').onclick=()=>send45('start',{key:$('#window45').value,goal:$('#goal45').value,interval:Number($('#pace45').value)})
 }else{
  const paused=m.mode==='paused';
  const status=paused?t('观察已暂停','Paused'):m.thinking?t('正在分析','Analyzing'):m.queued?t('等待分析','Queued'):t('正在观察','Watching');
  if(!$('#pause45')){
   box.innerHTML='<div class="watchrow"><b id="status45"></b><span id="target45"></span><button id="pause45"></button><button id="end45">'+t('停止并清除','Stop and clear')+'</button></div><div id="reason46"></div><div id="notes45" aria-live="polite"></div><div id="trail46"></div><small id="stats45"></small>';
  }
  $('#status45').textContent=status;$('#target45').textContent=m.target;
  $('#pause45').textContent=paused?t('继续','Resume'):t('暂停','Pause');
  $('#pause45').onclick=()=>send45(paused?'resume':'pause');
  const counts=m.quality||{},facts=m.scene||[];
  const explanations={
   changed:t('关键区域已变化，等待新画面核对。','The relevant area changed. Waiting for a fresh check.'),
   repeat:t('同一决策已提醒，等待新变化。','Already covered. Waiting for a new decision.'),
   unclear:t('看不清可核对的文字，暂缓建议。','No verifiable label yet. Holding advice.'),
   ocr:t('本机文字识别暂不可用，无法核对。','Local text recognition unavailable. Verification paused.')
  };
  const reason46=$('#reason46');
  reason46.textContent=paused?'':(explanations[m.review]||'');
  const timeline=facts.slice(-4).map(v=>v.label+(v.seen>1?' ×'+v.seen:'')).join('  →  ');
  $('#trail46').textContent=timeline?t('近期画面  ','Recent labels  ')+timeline:'';
  const logs=m.history.slice().reverse().map((v,i)=>{
   const old=v.newer||i>0;
   const evidence=v.evidence?'<span class="source46">'+esc(v.source==='paired'?t('模型与文字识别一致','Visual and text match'):t('文字识别 · 参考提示','Text-based tip'))+'</span>':'';
   const key=v.evidence?'<b>'+esc(v.evidence)+'</b>':'';
   return '<div class="entry46'+(old?' old46':'')+'"><div class="badge46">'+key+evidence+'<time>'+esc(v.stamp)+' · '+esc(v.seconds)+'s'+(old?t(' · 历史画面',' · Earlier frame'):'')+'</time></div><p>'+esc(v.text)+'</p></div>'
  });
  const current=m.history.length&&!m.history[m.history.length-1].newer;
  const archived=logs.slice(current?1:0);
  const notes=(current?logs[0]:'')+(archived.length?'<details><summary>'+t('之前的建议','Previous notes')+' · '+archived.length+'</summary>'+archived.join('')+'</details>':'');
  if($('#notes45').dataset.last!==notes){
   const open=$('#notes45 details')?.open;
   $('#notes45').innerHTML=notes;$('#notes45').dataset.last=notes;
   if(open&&$('#notes45 details'))$('#notes45 details').open=true
  }
  const held=(counts.withheld||0)+(counts.unclear||0);
  $('#stats45').textContent=t('仅本机只读 · 取画 '+m.reads+' · 分析 '+m.analyses+' · 画面稳定 '+m.skipped+' · 暂缓 '+held+' · 去重 '+(counts.repeated||0),
  'Local · '+m.reads+' frames · '+m.analyses+' analyses · '+m.skipped+' stable · '+held+' held · '+(counts.repeated||0)+' repeated');
 }
 $('#end45').onclick=()=>send45('stop');
 let warn=$('#warn45');
 if(reason){if(!warn){warn=document.createElement('p');warn.id='warn45';box.append(warn)}warn.textContent=reason}
 else if(warn)warn.remove()
}
bind31(()=>{observe45.replaceChildren();render45(state45)});
