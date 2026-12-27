'use strict';
const p96={seq:0,req:null,poll:null,data:null,error:'',edit:null};
function leave96(){
 const h=p96;clearTimeout(h.req?.timer);clearTimeout(h.poll);
 h.data=h.req=h.edit=null;h.error='';
 if($('#popup')?.open&&$('#popup .dialog96'))$('#popup').close()
}
function errors96(){
 const t=ui31;
 return {...messages95(),changed:t('文件、权限或预览已变化。请关闭本次任务并重新选择，避免覆盖其他修改。','File, permissions or preview changed. Close and select again to protect other edits.'),
  close:t('请先关闭当前任务。','Close this task first.'),
  scope:t('请选择较小的本机项目目录。最多 64 个 Python 文件、合计 2 MiB、1,200 个目录项。','Select a smaller local folder. Limit 64 Python files, 2 MiB total and 1,200 directory entries.'),
  selection99:t('请勾选 2 到 4 个含顶层函数的文件。','Select 2–4 files containing top-level functions.'),
  links:t('无法确认函数调用关系。请使用明确的直接导入，并选择相应的函数。','Could not verify the calls. Use explicit, unaliased imports and select the matching functions.'),
  gitConflict:t('Git 正忙或所选文件存在合并冲突，请处理后重新选择项目。','Git is busy or a selected file has a merge conflict. Resolve it and reopen the project.'),
  selection:t('请选择同一目录下 2 到 4 个不同的 Python 文件，每个文件的目标函数名必须不同。','Select 2–4 different Python files from one folder with distinct function names.'),
  joint:t('请检查用例及循环依赖。每条联合测试需涉及至少两个函数，所有目标函数都要用到。','Check examples and circular dependencies. Exercise two or more functions per combined test and cover all targets.'),
  recovery:t('存在待核对的回退副本。请关闭当前任务，检查磁盘上的文件状态。','An undo copy needs review. Close this task and check the files on disk.'),
  function:t('只支持单个独立的顶层 Python 函数。请检查函数名和代码范围。','Use a single self-contained top-level Python function. Check its name and supported syntax.'),
  file:t('请选本机 UTF-8 Python 文件，最多 128 KiB。无法读写、链接文件或格式不支持时会停止。','Select a local UTF-8 Python file up to 128 KiB. Check access, links and syntax.'),
  cases:t('每行一条例子，使用同一函数名、字面量参数和 ==，最多 12 条。','Enter up to 12 examples, one per line, using the same function, literal arguments and ==.'),
  signature:t('返回的函数签名已变化，修改被拒绝。','Signature changed. Proposal rejected.'),
  unchanged:t('没有代码变化。','No code changes.'),
  tests:t('新版本必须通过全部用例，才可应用。','All proposed examples must pass before applying.'),
  verify:t('未能核实写回结果，请检查文件。','Could not verify the write. Check the file.'),
  failed:t('本次操作未完成。请检查文件、客户端登录和测试限制。不会自动重试。','Operation failed. Check file, sign-in and test limits. No automatic retry.')}
}
function control96(cmd,label,main=false,enabled=true){
 return '<button type="button" class="btn '+(main?'primary':'')+'" data-dev="'+cmd+'"'+(!enabled||p96.req?' disabled':'')+'>'+esc(label)+'</button>'
}
function diff96(d,undo=false){
 return '<pre class="diff96">'+d.diff.slice(2).map(s=>{
  const sign=s[0]==='+'||s[0]==='-'?s[0]:'';
  const out=undo&&sign?(sign==='+'?'-':'+')+s.slice(1):s;
  return '<span class="'+(out.startsWith('+')?'add96':out.startsWith('-')?'del96':out.startsWith('@@')?'line96':'')+'">'+esc(out)+'</span>'
 }).join('')+'</pre>'
}
function multiStart98(d,blocked){
 const t=ui31,b=control96,ready=!blocked&&d.registered&&d.installed;
 if(d.pending98)return '<section class="card95 start96"><h2>'+t('核对上次多文件修改','Review the last batch')+'</h2><p>'+
  t('本机有一份加密回退副本。先检查各文件的现有内容，再选择恢复或保留。','An encrypted undo copy is available. Inspect the current files before choosing to restore or keep them.')+
  '</p><div class="foot95">'+b('inspect98',t('检查文件状态','Inspect files'),true,!blocked)+'</div></section>';
 return '<section class="card95 start96"><h2>'+t('一起修改多个文件','Change multiple files')+'</h2><p>'+
  t('在同一目录选 2 到 4 个 Python 文件，每个文件修改一个函数。通过单项和联合测试后，可整组应用或回退。','Select 2–4 Python files in one folder, one function per file. Test them individually and together, then apply or undo the batch.')+
  '</p><div class="foot95">'+b('choose98',t('选择多个文件','Select multiple files'),true,ready)+
  b('example98',t('试用双文件示例','Try two-file example'),false,ready)+'</div></section>'
}
function table98(cases,rows){
 if(!rows)return '';
 const t=ui31,score=side=>side.filter(x=>x.passed).length+'/'+side.length;
 return '<div class="foot95"><h3>'+t('对照测试','Test comparison')+'</h3><b>'+rows.map(score).join(' → ')+'</b></div>'+
  '<table><thead><tr><th>'+t('用例','Example')+'</th><th>'+t('原稿','Original')+'</th><th>'+t('提议','Proposed')+'</th></tr></thead><tbody>'+
  cases.split(/\r?\n/).filter(v=>v.trim()).map((v,i)=>'<tr><td>'+esc(v)+'</td>'+rows.map(side=>{
   const r=side[i];return '<td>'+(r.passed?'✓ ':'× ')+esc(r.actual)+'</td>'
  }).join('')+'</tr>').join('')+'</tbody></table>'
}
function inputs98(){
 return {text:$('#instruction96').value,sets:Array.from(document.querySelectorAll('.case98'),e=>e.value),joint:$('#joint98').value}
}
function intro99(blocked){
 const t=ui31,b=control96;
 return '<section class="card95 intro99"><h2>'+t('项目协作','Project collaboration')+'</h2><p>'+
  t('选择一个本机 Python 项目，查看文件依赖和 Git 变更。测试通过后，可以导出补丁，也可以确认写回。','Explore imports and Git changes in a local Python project. After testing, export a patch or confirm the changes.')+
  '</p><div class="foot95">'+b('choose99',t('选择项目目录','Select folder'),true,!blocked)+b('example99',t('试用跨目录示例','Try a sample project'),false,!blocked)+
  '</div><small>'+t('最多 64 个 Python 文件。分析只在本机进行，选目录不会发送代码。','Up to 64 Python files. Analysis stays local. Selecting a folder sends no code.')+'</small></section>'
}
function index99(d,blocked){
 const t=ui31,b=control96,g=d.project,files=g.files;
 const git={none:t('未发现 Git 仓库','No Git repository'),index:t('已对照 Git 索引','Compared to Git index'),unknown:t('无法解析 Git 索引','Git index unavailable'),busy:t('Git 正忙','Git busy'),empty:t('尚无 Git 索引','No Git index yet')};
 const status={same:t('与索引一致','Matches index'),different:t('与索引不同','Differs from index'),absent:t('索引外','Not in index'),conflict:t('合并冲突','Merge conflict')};
 const paths=ids=>esc(ids.map(i=>files[i].path).join(' · '));
 let out='<section class="card95 graph99"><div class="foot95"><h3>'+files.length+t(' 个文件',' files')+'</h3><b>'+git[g.git]+'</b></div>'+
  '<div class="file98">'+esc(g.folder)+'</div><p>'+t('勾选 2 到 4 个文件，每个文件修改一个函数。依赖分析仅覆盖可静态识别的本地导入。','Select 2–4 files, one function each. Only statically resolved local imports are shown.')+'</p>';
 if(g.skipped)out+='<p class="warn95">'+t('跳过的文件或目录数为 ','Files or directories skipped: ')+g.skipped+'</p>';
 if(g.git==='index')out+='<small>'+t('按文件原始字节与暂存区比较，换行差异也会标出。','Compares bytes to the staging area, including line endings.')+'</small>';
 out+=files.map(f=>'<label class="module99"><input type="checkbox" value="'+f.id+'" '+(!f.functions.length||blocked||f.state==='conflict'?'disabled ':g.example&&f.path!=='receipt.py'?'checked ':'')+'><span><strong>'+esc(f.path)+'</strong>'+
  '<small>'+esc(f.functions.join(' · ')||t('无可选函数','No selectable function'))+'</small>'+
  (f.dependencies.length?'<small>'+t('依赖　','Imports　')+paths(f.dependencies)+'</small>':'')+
  (f.affected.length?'<small>'+t('影响　','Affects　')+paths(f.affected)+'</small>':'')+'</span><small>'+esc(status[f.state]||'')+'</small></label>').join('');
 return out+'<div class="foot95"><span>'+t('原文件保持不变','No files will be modified')+'</span>'+b('plan99',t('配置修改与测试','Set up changes and tests'),true,!blocked&&g.git!=='busy'&&files.length>=2)+'</div></section>'
}
function multiPage98(d,blocked){
 const g=d.batch,b=control96,t=ui31,x=p96.edit,phase=d.phase;
 if(phase==='selected')return '<section class="card95 edit96"><label>'+t('修改要求','Requested change')+
  '<input maxlength="280" id="instruction96" autocomplete="off" value="'+esc(x?.text??d.text)+'"></label><p class="help95">'+
  t('每个文件填写 1 到 12 条用例，函数名决定修改位置。各文件的函数名要不同。','Enter 1–12 examples per file. Each function name selects a target and must be unique.')+'</p>'+
  g.files.map((f,i)=>'<label><span class="file98">'+esc(f.path)+'</span><small>'+esc(f.hints.join(' · '))+'</small>'+
   '<textarea class="case98" rows="3" maxlength="1600" spellcheck="false" placeholder="subtotal(7, 3) == 21">'+esc(x?.sets[i]??f.cases)+'</textarea></label>').join('')+
  '<label>'+t('联合测试','Combined tests')+'<textarea id="joint98" rows="4" maxlength="1600" spellcheck="false" placeholder="payable(subtotal(7, 3), 5) == 16">'+esc(x?.joint??g.joint)+'</textarea></label>'+
  '<p class="help95">'+(d.project?t('最多 6 行。每行至少涉及两个函数，可直接调用含依赖的入口函数。全部用例合计需覆盖所有目标。测试留在本机。','Up to 6 lines. Exercise at least two functions per line, including direct dependencies. Cover all targets. Tests stay local.'):t('最多 6 行，每行嵌套调用 2 到 4 次。所有函数都要至少用到一次。路径和用例留在本机。','Up to 6 lines with 2–4 nested calls each. Include every function at least once. Paths and tests stay local.'))+
  '</p><div class="foot95">'+b('prepare98',t('预览请求','Preview request'),true,!blocked&&d.registered&&d.installed)+'</div></section>';
 const states={before:t('原始内容','Original'),after:t('已修改','Applied'),conflict:t('内容变化或不可读','Changed or unreadable')};
 let out='<p class="goal96">'+esc(d.text)+'</p>';
 if(g.conflict)out+='<p class="warn95">'+t('文件有其他改动或无法读取，已阻止整组回退。请先核对，保留现状会删除回退副本。','A file changed or cannot be read. Restore is blocked. Keeping current files removes the undo copy.')+'</p>';
 out+=g.files.map(f=>'<section class="card95 changes96"><div class="file98">'+esc(f.path)+'</div><b>'+esc(states[f.state]||'')+'</b>'+
  (f.diff.length?diff96(f):'')+table98(f.cases,f.rows)+'</section>').join('');
 if(g.joint&&g.rows)out+='<section class="card95 changes96"><h3>'+t('联合测试','Combined tests')+'</h3>'+table98(g.joint,g.rows)+'</section>';
 if(['proposed','tested'].includes(phase))out+='<div class="foot95">'+b('test',g.rows?t('再次测试','Run again'):t('运行对照测试','Run comparison'),!g.rows,!blocked)+
  (d.project?b('exportPreview',t('导出 Git 补丁','Export Git patch'),false,!blocked&&d.passed):'')+
  b('applyPreview',t('核对并应用全部','Review and apply all'),d.passed,!blocked&&d.passed)+'</div>';
 if(d.exported)out+='<p class="file98">'+t('已导出　','Exported　')+esc(d.exported)+'</p>';
 if(['applied','recovery'].includes(phase))out+='<p class="help95">'+t('关闭任务或重启后仍可核对这组修改。回退只恢复标为「已修改」的文件。','Review again after closing or restarting. Restore only touches files marked Applied.')+
  '</p><div class="foot95">'+b('forgetPreview',t('保留现状并清除副本','Keep files and discard copy'),false,!blocked)+
  b('undoPreview',t('回退修改','Restore changes'),true,!blocked&&!g.conflict&&g.modified)+'</div>';
 return out
}
function page96(){
 const h=p96,d=h.data,t=ui31,b=control96,msg=errors96();
 let out=title(t('代码协作','Code changes'),t('Codex 提议修改，折页在本机对照测试，最后由你决定是否写回。','Codex proposes a change. Fold compares both versions locally. You decide what to apply.'),
  b('view',t('刷新','Refresh')));
 const error=h.error||d?.problem;
 if(error)out+='<p role="alert" class="warn95">'+esc(msg[error]||msg.invalid)+'</p>';
 if(!d)return out+(error?'':t('正在读取…','Loading…'));
 const phase=d.phase,active=['calling','testing'].includes(phase),blocked=d.stopped||stopped92;
 if(blocked)out+='<p class="warn95">'+msg.stopped+'</p>';
 if(!d.registered||!d.installed)out+='<div class="actor95"><div><h3>Codex</h3><p>'+(d.installed?t('先在协作台登记 Codex 命令行。','Register the Codex command line in Collaboration first.'):msg.client)+'</p></div>'+
  btn('page',t('前往协作台','Collaboration'),'','','data-key="collab"')+'</div>';
 if(!d.run){
  if(d.pending98)return out+multiStart98(d,blocked);
  return out+intro99(blocked)+'<div class="choices98"><section class="card95 start96"><h2>'+t('修改单个函数','Change one function')+'</h2><p>'+
   t('选择项目中的一个 .py 文件。只发送你确认的函数和修改要求，文件路径和测试用例留在本机。','Pick one .py file from your project. Only the approved function and request go to Codex. Paths and tests stay local.')+'</p><div class="foot95">'+
   b('choose',t('选择 Python 文件','Select Python file'),true,!blocked&&d.registered&&d.installed)+
   b('example',t('创建示例项目','Create example'),false,!blocked&&d.registered&&d.installed)+'</div></section>'+multiStart98(d,blocked)+'</div>'+
   '<p class="help95">'+t('支持 UTF-8 文件和独立的顶层函数。测试仅运行受限函数，不执行整份文件、导入、命令或项目脚本。','UTF-8 files and standalone top-level functions only. Tests run restricted functions, never the whole module, imports or project scripts.')+'</p>'
 }
 const labels={selected:t('已选择','Selected'),calling:t('正在生成…','Generating…'),proposed:t('待测试','Ready to test'),testing:t('正在对照测试…','Comparing…'),
  tested:d.passed?t('用例通过','Tests passed'):t('用例未通过','Tests failed'),applied:t('已应用并校验','Applied and verified'),restored:t('已回退并校验','Restored and verified')};
 labels.recovery=t('核对回退副本','Review undo copy');
 labels.indexed=t('项目概览','Project overview');
 out+='<div class="actor95 path96"><div><h3>'+esc(labels[phase]||'')+'</h3><p>'+esc(d.batch?d.batch.files.length+t(' 个文件',' files'):d.path)+'</p></div>'+
  (active?b('cancel',t('取消','Cancel')):b('close',t('关闭任务','Close task')))+'</div>';
 if(d.phase==='indexed')return out+index99(d,blocked);
 if(d.project&&d.batch){
  const links=Object.entries(d.batch.edges||{}).map(([name,targets])=>name+' → '+targets.join(', '));
  const changes=d.project.files.filter(f=>d.project.chosen.includes(f.path)&&['different','absent'].includes(f.state));
  if(changes.length)out+='<p class="warn95">'+t('选择时与 Git 索引不同或未列入索引的文件　','Changed or absent from the index at selection　')+esc(changes.map(f=>f.path).join(' · '))+'</p>';
  out+='<section class="scope99"><b>'+t('修改范围','Selected files')+'</b>　'+esc(d.project.chosen.join(' · '))+
   (links.length?'<div>'+t('函数调用　','Calls　')+esc(links.join(' · '))+'</div>':'')+
   '<div>'+t('可能受影响，未选择　','Potentially affected, excluded　')+esc(d.project.impact.join(' · ')||'—')+'</div></section>'
 }
 if(d.batch)return out+multiPage98(d,blocked);
 if(phase==='selected'){
  const x=h.edit||d;
  return out+'<section class="card95 edit96"><label>'+t('修改要求','Requested change')+
   '<input maxlength="280" id="instruction96" autocomplete="off" placeholder="'+t('例如，修正商品小计的计算','Example: Correct the subtotal calculation')+'" value="'+esc(x.text)+'"></label>'+
   '<label>'+t('本地测试用例','Local test cases')+'<textarea id="cases96" rows="5" maxlength="1600" spellcheck="false" placeholder="subtotal(7, 3) == 21">'+esc(x.cases)+'</textarea></label>'+
   '<p class="help95">'+t('每行一个输入和预期结果。函数名决定要修改的位置，最多 12 行。仅支持字面量参数。','One input and expected result per line, up to 12. The function name selects the target. Use literal arguments only.')+'</p>'+
   '<div class="foot95"><small>'+t('测试用例不会发送给 Codex。','Tests are not sent to Codex.')+'</small>'+b('prepare',t('预览请求','Preview request'),true,!blocked&&d.registered&&d.installed)+'</div></section>'
 }
 out+='<p class="goal96">'+esc(d.text)+'</p>';
 if(d.diff.length){
  out+='<section class="card95 changes96"><div class="foot95"><h3>'+t('代码变更','Code changes')+'</h3><small>'+
   t('− 原稿　 + 提议','− Original　 + Proposed')+'</small></div>'+diff96(d);
  if(d.rows){
   const n=d.rows[1].length,score=i=>d.rows[i].filter(x=>x.passed).length+'/'+n;
   out+='<div class="foot95"><h3>'+t('对照测试','Test comparison')+'</h3><b>'+score(0)+' → '+score(1)+'</b></div>'+
    '<table><thead><tr><th>'+t('用例','Example')+'</th><th>'+t('原稿','Original')+'</th><th>'+t('提议','Proposed')+'</th></tr></thead><tbody>'+
    d.cases.split(/\r?\n/).filter(v=>v.trim()).map((v,i)=>'<tr><td>'+esc(v)+'</td>'+d.rows.map(side=>{
     const r=side[i];return '<td>'+(r.passed?'✓ ':'× ')+esc(r.actual)+'</td>'
    }).join('')+'</tr>').join('')+'</tbody></table>'
  }
  if(['proposed','tested'].includes(phase))out+='<div class="foot95">'+
   b('test',d.rows?t('再次测试','Run again'):t('运行对照测试','Run comparison'),!d.rows,!blocked)+
   b('applyPreview',t('核对并应用','Review and apply'),!!d.passed,!blocked&&d.passed)+'</div>';
  if(phase==='applied')out+='<div class="foot95"><small>'+t('关闭任务或退出折页后将无法在此回退。','Undo is available until you close this task or exit Fold.')+'</small>'+b('undoPreview',t('回退修改','Undo change'),false,!blocked)+'</div>';
  if(phase==='restored')out+='<p>'+t('已恢复为选择时的文件，内容校验一致。','Original bytes restored and verified.')+'</p>';
  out+='</section>'
 }
 return out
}
function paint96(){const el=$('#project96');if(el&&page==='project')el.innerHTML=page96()}
function request96(cmd,fields={}){
 const h=p96;
 if(page!=='project'||h.req)return;
 const serial=++h.seq;
 clearTimeout(h.poll);
 const pick=['choose','choose98','choose99'].includes(cmd);
 h.req={cmd,serial,timer:setTimeout(()=>receive96({serial,status:'invalid'}),pick?300000:15000)};
 try{if(pick)post(cmd==='choose99'?'pickFolder99':cmd==='choose'?'pickProject96':'pickProject98',{serial});else post('project96',{cmd,serial,...fields})}
 catch{receive96({serial,status:'invalid'})}
}
function receive96(r){
 const h=p96,p=h.req,t=ui31;
 if(!p||page!=='project'||r.serial!==p.serial)return;
 clearTimeout(p.timer);h.req=null;
 if(r.status!=='ok'){h.error=Object.hasOwn(errors96(),r.status)?r.status:'invalid';paint96();return}
 const prior=h.data;
 if(r.run!==prior?.run||r.phase!=='selected')h.edit=null;
 h.data=r;h.error='';paint96();
 if(['calling','testing'].includes(r.phase))h.poll=setTimeout(()=>request96('view'),700);
 const v=r.preview,op={prepare:'send',prepare98:'send',applyPreview:'apply',undoPreview:'undo',forgetPreview:'forget',exportPreview:'export'}[p.cmd];
 if(!op||!v||v.op!==op||!/^[0-9a-f]{32}$/.test(v.ticket))return;
 if(op==='export')return popup(t('在工作区新建补丁？','Save patch in workspace?'),
  '<div class="dialog96"><p>'+t('补丁含相对路径、修改内容和相邻代码。不会改动原项目、暂存、提交或上传。','Includes relative paths, changes and nearby lines. No project changes, staging, commits or uploads.')+'</p><p class="file98">'+esc(v.path)+' · '+v.size+' B</p></div>',
  t('新建补丁','Create patch'),()=>{if(h.data===r&&page==='project')request96(op,{run:r.run,ticket:v.ticket,confirm:true})});
 const send=op==='send',undo=op==='undo';
 const forget=op==='forget';
 const heading=forget?t('删除本地回退副本？','Discard local undo copy?'):send?t('确认发送给 Codex','Send to Codex?'):undo?t('恢复原文件？','Restore originals?'):t('确认写回项目？','Apply to project?');
 const body=send?'<p>'+t('以下是完整请求，可能消耗订阅额度。不会自动写入项目。','Full request below. May use quota. No automatic project writes.')+'</p><pre>'+esc(v.prompt)+'</pre>':
  r.batch?r.batch.files.filter(f=>!undo||f.state==='after').map(f=>'<p class="file98">'+esc(f.path)+'</p>'+(forget?'':diff96(f,undo))).join('')+
  '<p>'+(forget?t('保留磁盘文件，永久清除这组修改的回退副本。','Keep current files and permanently remove this undo copy.'):undo?t('只恢复以上文件。校验后清除回退副本。','Restore only these files. The undo copy will be removed after verification.'):t('折页会先在本机加密保存原文件，再逐个替换并校验。请勿同时在其他编辑器保存。','Fold encrypts a local copy of the originals, then replaces and checks each file. Avoid simultaneous saves.'))+'</p>':
  '<p>'+esc(r.path)+'</p>'+diff96(r,undo)+'<p>'+t('仅覆盖以上文件。若文件已改变，折页会停止。','Only this file will be replaced. Fold stops if it has changed.')+'</p>';
 popup(heading,'<div class="dialog96 confirm95">'+body+'</div>',
  forget?t('清除副本','Discard copy'):send?t('发送给 Codex','Send to Codex'):undo?t('确认回退','Restore'):t('确认覆盖','Replace'),()=>{
   if(h.data===r&&page==='project')request96(op,{run:r.run,ticket:v.ticket,confirm:true})
  })
}
document.addEventListener('input',e=>{
 if(page==='project'&&p96.data?.batch&&e.target.closest('#project96 .edit96')){p96.edit=inputs98();return}
 if(page==='project'&&['instruction96','cases96'].includes(e.target.id))p96.edit={text:$('#instruction96').value,cases:$('#cases96').value}
});
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-dev]'),t=ui31,d=p96.data;
 if(!el||!e.isTrusted||el.disabled||!el.isConnected||page!=='project'||p96.req)return;
 const cmd=el.dataset.dev;
 if(['view','choose','choose98','choose99'].includes(cmd))return request96(cmd);
 if(!d)return;
 const run=d.run;
 if(cmd==='prepare')return request96(cmd,{run,text:$('#instruction96').value,cases:$('#cases96').value});
 if(cmd==='prepare98')return request96(cmd,{run,...inputs98()});
 if(cmd==='plan99')return request96(cmd,{run,ids:Array.from(document.querySelectorAll('.module99 input:checked'),i=>Number(i.value))});
 if(['applyPreview','undoPreview','forgetPreview','exportPreview','cancel'].includes(cmd))return request96(cmd,{run});
 const words={
  example99:[t('创建示例项目？','Create a sample project?'),t('在工作区新建三个虚构的 Python 文件，展示跨目录调用与下游影响。不会自动发送。','Create three fictional Python files in the workspace to explore imports and downstream effects. Nothing will be sent.'),t('新建','Create')],
  inspect98:[t('检查文件？','Inspect files?'),t('读取本机加密副本并核对原路径的文件，不会写入或发送。','Read the protected local copy and compare the files at their original paths. No changes or sharing.'),t('检查','Inspect')],
  example98:[t('创建双文件示例？','Create two-file example?'),t('在折页工作区新建一个目录和两个虚构的商品计算文件。不会自动发送。','Create a new workspace folder with two fictional pricing files. No automatic send.'),t('新建','Create')],
  example:[t('创建示例项目？','Create example?'),t('在折页工作区新建一个独立目录，写入虚构的商品计算函数。不会自动发送。','Create a new folder in the Fold workspace with a sample subtotal function. No automatic send.'),t('新建','Create')],
  test:[t('运行本地测试？','Run locally?'),t('将用相同的输入分别测试原函数和提议的函数。不会写回项目或发送数据。','Test the original and proposed functions with identical inputs. No project writes or external calls.'),t('开始测试','Run tests')],
  close:[t('关闭本次任务？','Close task?'),d.batch?t('关闭当前预览，不更改文件。已有的加密回退副本将保留。','Close this preview without changing files. Any encrypted undo copy will remain available.'):t('关闭将清除提议和会话中的回退副本，不会更改磁盘上的文件。','Closing clears this proposal and its undo copy. Files on disk stay as they are.'),t('关闭任务','Close task')]
 }[cmd];
 if(words)popup(words[0],'<p class="dialog96">'+words[1]+'</p>',words[2],()=>{
  if(p96.data===d&&page==='project')request96(cmd,['example','example98','inspect98','example99'].includes(cmd)?{confirm:true}:{run,confirm:true})
 })
});
