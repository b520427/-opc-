// Versioned trial evidence and the local mentor workspace.
const candidates = new Map();
const feedbackRecords = [];
const coverDrafts = new Map();
const creationDraftTimes = new Map();
let creationSaveTimer = 0;
const creationFieldNames = ['title','short','type','college','desc','url','version','task','change','source'];
function creationToken(key) {
  const match=/^[0-3]:(publish|edit-work):(.*)$/.exec(key);
  return match ? `${match[1]}:${match[2]}` : '';
}
function workDraftEntries() {
  const entries=new Map();
  for(const key of new Set([...formDrafts.keys(),...coverDrafts.keys()])){
    const token=creationToken(key);if(!token)continue;
    const [page,id]=token.split(':');
    if(page==='edit-work'&&getP(id)?.author!=='me')continue;
    const fields=formDrafts.get(key)||{},cover=validCover(coverDrafts.get(key));
    if(!cover&&!['title','short','desc','url','task','change','source'].some(name=>fields[name]?.trim()))continue;
    const entry={token,page,id,fields,cover,updated:creationDraftTimes.get(token)||0};
    if(!entries.has(token)||entry.updated>=entries.get(token).updated)entries.set(token,entry);
  }
  return [...entries.values()];
}
function creationSnapshot() {
  return {creation:{drafts:workDraftEntries().map(({token,fields,cover,updated})=>({token,fields,cover,updated}))}};
}
function restoreCreation(snapshot) {
  for(const item of Array.isArray(snapshot.creation?.drafts)?snapshot.creation.drafts:[]){
    if(!item||typeof item.token!=='string'||!/^publish:$|^edit-work:work-[0-9a-z-]+$/.test(item.token))continue;
    const [page,id]=item.token.split(':');
    if(page==='edit-work'&&getP(id)?.author!=='me')continue;
    const fields={};
    for(const name of creationFieldNames)if(typeof item.fields?.[name]==='string')fields[name]=item.fields[name].slice(0,name==='desc'?600:350);
    const key=`3:${item.token}`;
    formDrafts.set(key,fields);
    const image=validCover(item.cover);if(image)coverDrafts.set(key,image);
    creationDraftTimes.set(item.token,Number.isFinite(item.updated)?item.updated:0);
  }
}
function restoreWorkDraftAtCurrentRoute() {
  const key=routeKey(),token=creationToken(key);if(!token)return;
  const draft=workDraftEntries().find(entry=>entry.token===token);if(!draft)return;
  for(const oldKey of new Set([...formDrafts.keys(),...coverDrafts.keys()]))if(oldKey!==key&&creationToken(oldKey)===token){formDrafts.delete(oldKey);coverDrafts.delete(oldKey)}
  formDrafts.set(key,draft.fields);if(draft.cover)coverDrafts.set(key,draft.cover);
}
function draftSaveLabel() {
  return persistFailed?'未保存，请勿关闭页面':creationSaveTimer?'正在保存…':'草稿自动保存在本机';
}
function draftSaveStatus() {
  return `<span data-draft-save-state role="status" aria-live="polite"${persistFailed?' data-failed="true"':''}>${e(draftSaveLabel())}</span>`;
}
function refreshDraftSaveStatus() {
  for(const node of body.querySelectorAll('[data-draft-save-state]')){
    node.textContent=draftSaveLabel();node.toggleAttribute('data-failed',persistFailed);
  }
}
function flushCreationDrafts() {
  clearTimeout(creationSaveTimer);creationSaveTimer=0;
  const saved=saveWorkspace();
  if(saved)for(const node of body.querySelectorAll('[data-draft-save-state]'))node.textContent='草稿已保存到本机';
  return saved;
}
function scheduleCreationSave() {
  clearTimeout(creationSaveTimer);creationSaveTimer=setTimeout(flushCreationDrafts,500);refreshDraftSaveStatus();
}
function captureCreationDraft(form) {
  const key=routeKey(),token=creationToken(key);if(!token)return;
  const fields=Object.fromEntries([...new FormData(form)].filter(([name,value])=>creationFieldNames.includes(name)&&typeof value==='string'));
  formDrafts.set(key,fields);creationDraftTimes.set(token,Date.now());
  for(const oldKey of [...formDrafts.keys()])if(oldKey!==key&&creationToken(oldKey)===token)formDrafts.delete(oldKey);
  scheduleCreationSave();
}
root.addEventListener('input',event=>{
  const form=event.target.form;
  if(form?.matches('[data-form=publish],[data-form=edit-work]')&&event.target.type!=='file')captureCreationDraft(form);
});
root.addEventListener('change',event=>{
  const form=event.target.form;
  if(form?.matches('[data-form=publish],[data-form=edit-work]')&&event.target.type!=='file')captureCreationDraft(form);
});
window.addEventListener('pagehide',()=>{if(creationSaveTimer)flushCreationDrafts()});
window.addEventListener('beforeunload',event=>{
  if(creationSaveTimer)flushCreationDrafts();
  const hasDraft=workDraftEntries().length||[...articleDrafts.values()].some(draft=>draft.title?.trim()||draft.text?.trim()||draft.photos?.length);
  if(persistFailed&&hasDraft){event.preventDefault();event.returnValue=''}
});
const guidanceStates = ['待指导', '待复测', '已复测'];
let chosenTask = '', period = 7;
Object.assign(glyph, {
  trend: '<path d="m4 16.5 5.2-5.2 3.8 3.8 7-7.6"/><path d="M15.5 7.5H20V12"/>',
  folder: '<path d="M3.5 7.5a2 2 0 0 1 2-2h4.1a2 2 0 0 1 1.56.75L12.4 7.8h6.1a2 2 0 0 1 2 2v7.7a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2v-10Z"/>',
  file: '<path d="M14 3.5H7.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8.5L14 3.5Z"/><path d="M13.5 3.5V8a1 1 0 0 0 1 1h4M9 13h6M9 16.5h4"/>',
  calendar: '<rect x="3.5" y="5.5" width="17" height="15" rx="2.5"/><path d="M8 3.5v3.5M16 3.5v3.5M3.5 10.5h17"/>'
});
const versionOf = p => p.version || '1.0';
const validCover = value => typeof value === 'string' && value.length < 420000 && /^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(value) ? value : '';
const taskNames = () => [...new Set(works.map(p => p.task).filter(Boolean))];
const canCompare = (p,days) => days === 30 ? p.monthComparable === true : p.comparable === true;
function localDate(stamp = Date.now()) {
  const date = new Date(stamp);
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`;
}
function restoreStudio(data) {
  for (const pair of Array.isArray(data.candidates) ? data.candidates : []) {
    if (!Array.isArray(pair) || !getP(pair[0]) || !guidanceStates.includes(pair[1]?.status)) continue;
    candidates.set(pair[0], {note:String(pair[1].note || ''), due:String(pair[1].due || ''), status:pair[1].status});
  }
  for (const item of Array.isArray(data.feedback) ? data.feedback : []) {
    if (item && getP(item.work) && typeof item.actual === 'string' && typeof item.input === 'string' && Number.isFinite(item.time)) feedbackRecords.push(item);
  }
}
function usage(p, days) {
  const base = days === 30 ? p.period30 || {} : {users:p.heat, repeat:p.reuse, previous:p.heat-p.rise};
  const today = new Date(); today.setHours(0,0,0,0);
  const start = new Date(today), prior = new Date(today);
  start.setDate(start.getDate()-days+1); prior.setDate(prior.getDate()-days*2+1);
  const visits = new Set(); let previousVisit = false;
  if (p.author !== 'me') {
    for (const item of feedbackRecords) {
      if (item.work !== p.id) continue;
      if (item.time >= start) visits.add(localDate(item.time));
      else if (item.time >= prior) previousVisit = true;
    }
  }
  const users = (base.users || 0) + Number(visits.size > 0);
  const previous = (base.previous || 0) + Number(previousVisit);
  return {users, previous, growth:users-previous, repeat:(base.repeat || 0) + Number(visits.size > 1)};
}
function rankedWorks(list, mode, days) {
  const rows = list.filter(p => mode !== 'rise' || canCompare(p,days));
  if (mode === 'new') return rows.sort((a,b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id));
  return rows.sort((a,b) => {
    const x = usage(a,days), y = usage(b,days);
    return (mode === 'rise' ? y.growth-x.growth : 0) || y.users-x.users || y.repeat-x.repeat || a.title.localeCompare(b.title,'zh');
  });
}
function publishingFields(p) {
  const k = routeKey(), image = coverDrafts.has(k) ? coverDrafts.get(k) : validCover(p?.coverData);
  return `<section class="editor-group"><h2>版本与来源</h2>
    <div class="upload-row${image?' has-cover':''}"><div class="cover-preview"><img id="jz-cover-preview" ${image?`src="${e(image)}"`:'hidden'} alt="已上传的作品封面"><span class="cover-placeholder"${image?' hidden':''}>${ic('photo',25)}<span>作品封面</span></span></div><div class="cover-upload-copy"><label class="upload-label">${ic('plus',16)}<span class="cover-upload-text">${image?'更换封面':'选择图片'}</span><input type="file" name="upload" aria-label="上传作品封面" aria-describedby="jz-cover-hint" accept="image/jpeg,image/png,image/webp"></label><small id="jz-cover-hint">JPG、PNG 或 WebP · 最大 8 MB</small><small class="cover-upload-state" role="status">${image?'已选择，可更换':'请上传一张能展示作品的图片'}</small></div></div>
    <div class="filterrow"><label class="field">版本号<input name="version" value="${e(p ? versionOf(p) : '1.0')}" pattern="[0-9]+([.][0-9]+){0,2}" maxlength="18" required></label><label class="field">用途<input name="task" value="${e(p?.task)}" maxlength="24" placeholder="如小组协作"></label></div>
    <label class="field">本版改动<input name="change" maxlength="120" value="${e(p?.change)}" placeholder="告诉试用者这次改了什么"></label>
    <label class="field">模型、素材或数据来源<input name="source" maxlength="150" value="${e(p?.source)}"></label></section>`;
}
function publicationData(v, prior) {
  if(!/^[0-9]+([.][0-9]+){0,2}$/.test(v.version)){err('版本号请使用 1.0 或 1.0.1 这样的格式。');return null;}
  const releases = Array.isArray(prior?.releases) ? [...prior.releases] : prior ? [{version:versionOf(prior),date:prior.date,change:prior.change || '首次登记'}] : [];
  const entry = {version:v.version, date:localDate(), change:v.change || '登记当前版本'};
  if (prior && v.version === versionOf(prior)) releases[0] = {...entry,date:releases[0]?.date || entry.date};
  else {
    if (releases.some(r=>r.version === v.version)) {err('这个版本号已使用，请填写新版本号。'); return null;}
    releases.unshift(entry);
  }
  const key = routeKey();
  // Removed editor fields remain unchanged on historical works; a new work grants no export permission.
  return {version:v.version, change:entry.change, task:v.task, sample:prior?.sample || '', expected:prior?.expected || '', license:prior?.license || '', limits:prior?.limits || '', source:v.source, exportAllowed:prior?.exportAllowed === true, coverData:validCover(coverDrafts.has(key)?coverDrafts.get(key):prior?.coverData), releases};
}
async function compressPhoto(file, signal){
  signal?.throwIfAborted();
  const url = URL.createObjectURL(file);
  const img = new Image();
  const abort = () => img.removeAttribute('src');
  signal?.addEventListener('abort', abort, {once:true});
  try {
    img.src = url; await img.decode();
    signal?.throwIfAborted();
    let scale = Math.min(1,760/Math.max(img.width,img.height));
    const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
    if(!ctx || !img.width || !img.height)throw new Error('image decode');
    // Detailed photos need a bounded second pass to fit the local workspace budget.
    for(let pass=0;pass<4;pass++){
      signal?.throwIfAborted();
      canvas.width = Math.max(1,Math.round(img.width*scale)); canvas.height = Math.max(1,Math.round(img.height*scale));
      ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);
      for(const quality of [.82,.68,.54,.4]){
        const data = validCover(canvas.toDataURL('image/jpeg',quality));
        if(data)return data;
      }
      scale*=.75;
    }
    throw new Error('image size');
  } finally {signal?.removeEventListener('abort',abort);URL.revokeObjectURL(url);}
}
let uploadSequence = 0;
root.addEventListener('input', event => {
  const form=event.target.form;
  if(form?.matches('form[data-form=publish],form[data-form=edit-work]') && event.target.type!=='file'){
    const error=form.querySelector('.formerror');
    if(error)error.textContent='';
  }
});
root.addEventListener('change',async event => {
  const control = event.target;
  if (control.name !== 'upload' || !control.files?.length) return;
  const key = routeKey(), seq = ++uploadSequence, file = control.files[0], form = control.form;
  planetLoader.cancel();
  delete form.dataset.coverPending;
  if (file.size > 8*1024*1024 || !['image/jpeg','image/png','image/webp'].includes(file.type)) {control.value='';form.querySelector('[type=submit]').disabled=false;form.querySelector('.cover-upload-state').textContent='图片未更换，请重新选择';err('请选择 8 MB 以内的 JPG、PNG 或 WebP 图片。');return;}
  const button = form.querySelector('[type=submit]'); button.disabled = true;
  form.dataset.coverPending='true';
  const row=control.closest('.upload-row'), state=row.querySelector('.cover-upload-state');
  state.textContent='正在处理图片…';
  const job = planetLoader.begin(control.closest('.upload-row'), '正在处理封面…');
  try {
    const data = await compressPhoto(file,job.signal);
    if (!job.signal.aborted && seq === uploadSequence && key === routeKey() && form.isConnected) {
      coverDrafts.set(key,data);
      const preview=form.querySelector('#jz-cover-preview');preview.src=data;preview.hidden=false;
      row.querySelector('.cover-placeholder').hidden=true;row.classList.add('has-cover');
      row.querySelector('.cover-upload-text').textContent='更换封面';
      state.textContent='已选择，可更换';err('');captureCreationDraft(form);flushCreationDrafts();
    }
  } catch {if (!job.signal.aborted && form.isConnected && key === routeKey() && seq === uploadSequence) {state.textContent='图片未更换，请重新选择';err('无法读取这张封面，请换一张图片。');}}
  finally {job.finish();if(seq===uploadSequence){button.disabled=false;delete form.dataset.coverPending;control.value='';}}
});
function evidenceFor(id) {
  const examples = id==='field' ? [{time:new Date(2026,10,10).getTime(),version:'1.2',kind:'复测通过',author:'nan',input:'露头呈灰白色，岩性未记录。',actual:'空栏显示待核实，原文仍可对照。',expected:'保留未知项。'}, {time:new Date(2026,10,5).getTime(),version:'1.1',kind:'发现问题',author:'nan',input:'岩性未记录。',actual:'自动填入了砂岩。',expected:'提醒作者补充观察记录。'}] : [];
  return [...feedbackRecords.filter(item=>item.work===id).slice().reverse(),...examples];
}
function workDossier(p) {
  const releases=p.releases?.length?p.releases:[{version:versionOf(p),date:p.date,change:p.change || '首次登记'}];
  const feedback=evidenceFor(p.id);
  return `<section class="dossier"><div class="dossier-head"><h3>试用档案</h3><span class="version-tag">v${e(versionOf(p))}</span></div><dl class="fact-grid">${[['用途',p.task],['输入样例',p.sample],['预期输出',p.expected],['模型与来源',p.source],['复用许可',p.license],['已知限制',p.limits]].map(([k,v])=>`<div><dt>${k}</dt><dd>${e(v || '作者尚未填写')}</dd></div>`).join('')}</dl>
    <div class="dossier-head"><h3>版本记录</h3>${btn('candidate',candidates.has(p.id)?'查看指导记录':'加入候选夹','folder',p.id,'secondary')}</div>
    ${releases.map(rev=>`<div class="revision"><b>v${e(rev.version)}</b><span>${e(rev.change)}</span><time>${e(rev.date)}</time></div>`).join('')}</section>
    <section class="dossier"><div class="dossier-head"><h3>试用反馈 <small>${feedback.length}</small></h3>${btn('feedback','提交反馈','note',p.id,'ghost')}</div>${feedback.length?feedback.map(item=>`<details class="evidence"><summary><span class="version-tag">v${e(item.version)}</span><strong>${e(item.kind)}</strong><span>${e(getA(item.author || 'me').name)} · ${localDate(item.time)}</span></summary><dl class="fact-grid">${[['输入或步骤',item.input],['实际结果',item.actual],['预期行为',item.expected]].map(([k,v])=>`<div><dt>${k}</dt><dd>${e(v || '未填写')}</dd></div>`).join('')}</dl></details>`).join(''):'<p class="muted">还没有反馈。试用后可以提交结果或复现步骤。</p>'}</section>`;
}
function feedbackPage(p) {
  const draft=curr(), liveRun=draft.run;
  return `${top('提交试用反馈')}<div class="context-work">${cover(p)}<div><strong>${e(p.title)}</strong><small>v${e(draft.version)} · ${e(p.type)}</small></div></div><form class="stack studio-form" data-form="feedback"><label class="field">试用结论<select name="kind">${selectOpts(['试用成功','发现问题','复测通过','复测仍有问题'],'试用成功')}</select></label>
    <label class="field">输入或复现步骤<textarea name="input" maxlength="500" required>${e(liveRun?.input || draft.sample || '')}</textarea></label>
    <label class="field">实际结果<textarea name="actual" maxlength="500" required>${e(liveRun?.output || '')}</textarea></label>
    <label class="field">预期行为<textarea name="expected" maxlength="400">${e(draft.expected)}</textarea></label><p class="formerror" role="alert"></p><button class="primary" type="submit">保存版本反馈</button></form>`;
}
function mentorPage() {
  return `${top('导师候选夹')}<p class="page-hint">记录指导意见、约定复测，再为已获作者授权的作品导出项目卡。</p>${candidates.size?`<div class="candidate-list">${[...candidates].reverse().map(([id,item])=>{const p=getP(id);return `<article class="candidate-card"><div class="context-work">${cover(p)}<div><strong>${e(p.title)}</strong><small>${e(p.college)} · v${e(versionOf(p))}</small></div><span class="version-tag">${e(item.status)}</span></div><p>${e(item.note || '还没有指导意见')}</p><small>${item.due?'复测日期 '+e(item.due):'尚未约定复测日期'}</small><div class="detail-tools">${btn('guidance','编辑指导意见','note',id,'secondary')}${btn('open','作品档案','file',id,'ghost')}${p.exportAllowed?btn('project-card','预览项目卡','download',id,'ghost'):'<span class="muted">待作者授权导出</span>'}</div></article>`}).join('')}</div>`:`<div class="empty mentor-empty">${ic('folder',36)}<h3>还没有候选作品</h3><p>从作品档案加入候选，开始第一条指导记录。</p>${btn('profile-plaza','浏览作品广场','arrow','','primary')}</div>`}`;
}
function guidancePage(p) {
  const item=candidates.get(p.id);
  return `${top('指导记录')}<div class="context-work">${cover(p)}<div><strong>${e(p.title)}</strong><small>${e(p.college)}</small></div></div><form class="stack studio-form" data-form="guidance"><label class="field">指导意见<textarea name="note" maxlength="800" required>${e(item.note)}</textarea></label><div class="filterrow"><label class="field">复测日期<input type="date" name="due" value="${e(item.due)}"></label><label class="field">跟进状态<select name="status">${selectOpts(guidanceStates,item.status)}</select></label></div><p class="formerror" role="alert"></p><button class="primary" type="submit">保存指导记录</button>${btn('remove-candidate','移出候选夹','',p.id,'ghost')}</form>`;
}
function projectCard(p) {
  if (!p.exportAllowed || !candidates.has(p.id)) return `${top('项目卡')}<p>此作品的项目卡当前不可导出。</p>`;
  const guidance = candidates.get(p.id);
  const evidence = evidenceFor(p.id).slice(0, 2);
  const revisions = p.releases?.length ? p.releases.slice(0, 2) : [{version:versionOf(p), date:p.date, change:p.change || '首次登记'}];
  const facts = rows => `<dl class="fact-grid">${rows.map(([label,value]) => `<div><dt>${e(label)}</dt><dd>${e(value || '待补充')}</dd></div>`).join('')}</dl>`;
  return `${top('校内项目卡')}<article class="project-paper"><p class="meta">河北地质大学 · 见作</p><h2>${e(p.title)}</h2><p>${e(p.short)}</p>
    ${facts([['作者',getA(p.author).name],['学院',p.college],['当前版本','v'+versionOf(p)],['使用许可',p.license]])}
    <h3>最近版本</h3>${facts(revisions.map(rev => ['v'+rev.version,rev.date+' · '+rev.change]))}
    <h3>最近试用反馈</h3>${evidence.length ? evidence.map(item => `<section><h4>v${e(item.version)} · ${e(item.kind)} · ${e(localDate(item.time))}</h4>${facts([['输入或步骤',item.input],['实际结果',item.actual],['预期行为',item.expected]])}</section>`).join('') : '<p>尚无反馈</p>'}
    <h3>导师跟进</h3>${facts([['指导意见',guidance.note],['复测日期',guidance.due],['跟进状态',guidance.status]])}
    <small>${p.author==='me'?'作者已授权校内项目卡':'示例作品与示例授权'}</small></article>${btn('download-card','导出项目卡','download',p.id,'primary')}`;
}
function saveStudioForm(kind,v) {
  const p=getP(curr().id), key=routeKey();
  if(kind==='feedback') {
    if(!v.input || !v.actual){err('请写下输入或步骤，以及实际结果。');return;}
    feedbackRecords.push({work:p.id, version:curr().version,kind:v.kind, input:v.input,actual:v.actual,expected:v.expected,author:'me',time:Date.now()});
    recordTrial(p.id);
  } else {
    if(!v.note || !guidanceStates.includes(v.status) || (v.status==='待复测' && !v.due)) {err('请填写指导意见，并为待复测作品选择日期。');return;}
    candidates.set(p.id,{note:v.note,status:v.status,due:v.due});saveWorkspace();
  }
  formDrafts.delete(key);back();confirmation(kind==='feedback'?'已保存此版本的试用反馈':'已保存指导记录');
}
function studioAction(action,id) {
  switch(action) {
    case 'global-search':openGlobalSearch();break;
    case 'period':period=Number(id)===30?30:7;render();break;
    case 'rise-board':rank='rise';period=7;chosenCo=chosenType=chosenTask=query='';jumpTab(1);break;
    case 'library':deskMode=id;routes[3]=[{page:'mine',id:''}];changeTab(3);break;
    case 'mentors':go('mentors');break;
    case 'feedback':go('feedback',id);break;
    case 'candidate':if(!candidates.has(id)){candidates.set(id,{note:'',status:'待指导',due:''});saveWorkspace();}go('guidance',id);break;
    case 'guidance':case 'project-card':if(candidates.has(id))go(action,id);break;
    case 'remove-candidate':candidates.delete(id);formDrafts.delete(routeKey());saveWorkspace();back();confirmation('已移出候选夹');break;
    case 'download-card':{
      const p=getP(id), card=body.querySelector('.project-paper');if(!p?.exportAllowed || !candidates.has(id) || !card)break;
      const html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+e(p.title)+' · 校内项目卡</title><style>body{font:16px/1.6 system-ui;color:#173b37;max-width:680px;margin:5% auto;padding:24px}h2{font-size:32px}dl div{display:grid;grid-template-columns:8em 1fr;padding:8px 0;border-bottom:1px solid #ddd}dd{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}</style>'+card.outerHTML+'</html>';
      if(window.JianzExport){window.JianzExport.saveCard(p.title,html);break;}
      const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=p.title.replace(/[\\/:*?"<>|]/g,'-')+'-校内项目卡.html';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);break;
    }
    default:return false;
  }
  return true;
}
window.addEventListener('keydown',event=>{if((event.ctrlKey || event.metaKey) && event.key.toLowerCase()==='k' && !filterPanel.open){event.preventDefault();openGlobalSearch();}});

