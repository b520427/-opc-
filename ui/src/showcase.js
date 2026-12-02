const desktopNav=document.getElementById('jz-side-nav');
const storageKey='jianz.workspace.v1';
const savedWorks=new Set(), recentWorks=new Map();
let deskMode='works', persistFailed=false;
Object.assign(glyph,{
  bookmark:'<path d="M6.5 4h11A1.5 1.5 0 0 1 19 5.5V20l-7-4.2L5 20V5.5A1.5 1.5 0 0 1 6.5 4Z"/>',
  clock:'<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.2 1.8"/>',
  edit:'<path d="M15.8 4.8a2.1 2.1 0 0 1 3 3L9.5 17.1l-4 1 1-4 9.3-9.3Z"/><path d="m14 6.6 3 3"/>',
  compass:'<circle cx="12" cy="12" r="8.5"/><path d="m15.2 8.8-1.8 4.6-4.6 1.8 1.8-4.6 4.6-1.8Z"/>',
  bell:'<path d="M6.2 16.5h11.6c-.8-.9-1.5-2.2-1.5-3.8V10a4.3 4.3 0 0 0-8.6 0v2.7c0 1.6-.7 2.9-1.5 3.8Z"/><path d="M9.8 19.5a2.4 2.4 0 0 0 4.4 0"/>'
});
function safeWorkUrl(value){
  try{const url=new URL(value);return url.protocol==='https:'&&!url.username&&!url.password?url.href:''}catch{return ''}
}
function restoreWorkspace(){
  try{
    const nativeSnapshot=window.JianzWorkspace?.read();
    const snapshot=nativeSnapshot??localStorage.getItem(storageKey);
    const d=JSON.parse(snapshot||'null');
    if(!d||d.version!==1)return;
    if(Array.isArray(d.own)) for(const p of d.own){
      if(!p||p.author!=='me'||typeof p.id!=='string'||!/^work-[0-9a-z-]+$/.test(p.id)||getP(p.id)||(p.url&&!safeWorkUrl(p.url))||!types.includes(p.type)||!co.includes(p.college)||!Object.prototype.hasOwnProperty.call(covers,p.art)||!Array.isArray(p.tags)||!['title','short','desc','date'].every(k=>typeof p[k]==='string'))continue;
      works.push(p);
    }
    restoreStudio(d); restoreSocial(d); restoreCreation(d);
    if(Array.isArray(d.searchHistory))searchHistory=[...new Set(d.searchHistory.filter(s=>typeof s==='string' && s.trim()).map(s=>s.slice(0,100)))].slice(0,10);
    for(const [target,patch] of [[me,d.me],[threads,d.threads],[mineReviews,d.reviews],[authStates,d.auth]]){
      if(patch&&typeof patch==='object'&&!Array.isArray(patch))for(const [key,value] of Object.entries(patch))if(!['__proto__','constructor','prototype'].includes(key))target[key]=value;
    }
    if(Array.isArray(d.posts)&&d.posts.every(p=>p&&typeof p.id==='string'&&Array.isArray(p.reply))) posts.splice(0,posts.length,...d.posts);
    for(const [list,target] of [[d.saved,savedWorks],[d.liked,liked],[d.read,joinedReads]]) if(Array.isArray(list))list.filter(id=>typeof id==='string').forEach(id=>target.add(id));
    if(Array.isArray(d.recent))for(const item of d.recent)if(Array.isArray(item)&&getP(item[0])&&Number.isFinite(item[1]))recentWorks.set(item[0],item[1]);
    if(window.JianzWorkspace && nativeSnapshot==null) persistFailed=!window.JianzWorkspace.write(snapshot);
  }catch{persistFailed=true}
}
function saveWorkspace(){
  try{
    const snapshot=JSON.stringify({version:1,...socialSnapshot(),...creationSnapshot(),searchHistory,candidates:[...candidates],feedback:feedbackRecords,own:works.filter(p=>p.author==='me'),me,threads,posts,reviews:mineReviews,auth:authStates,saved:[...savedWorks],liked:[...liked],read:[...joinedReads],recent:[...recentWorks]});
    if(window.JianzWorkspace) persistFailed=!window.JianzWorkspace.write(snapshot);
    else { localStorage.setItem(storageKey,snapshot); persistFailed=false; }
  }catch{persistFailed=true}
  refreshDraftSaveStatus();
  return !persistFailed;
}
let toastTimer;
function dismissConfirmation(){clearTimeout(toastTimer);const toast=document.getElementById('jz-toast');if(toast){toast.hidden=true;toast.textContent=''}}
function confirmation(text){
  const toast=document.getElementById('jz-toast');
  toast.textContent=persistFailed?'已更新当前页面，但无法保存到本机。':text;
  toast.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>{toast.hidden=true},3200);
}
function saveButton(p){const on=savedWorks.has(p.id);return `<button type="button" class="secondary save-work" data-act="save-work" data-id="${e(p.id)}" aria-pressed="${on}">${ic('bookmark',17)}<span>${on?'已收藏':'收藏作品'}</span></button>`}
function updateSave(node,id){
  if(!getP(id))return;
  const on=!savedWorks.has(id);if(on)savedWorks.add(id);else savedWorks.delete(id);
  saveWorkspace();node.setAttribute('aria-pressed',String(on));node.querySelector('span').textContent=on?'已收藏':'收藏作品';confirmation(on?'已加入我的收藏':'已取消收藏');
}
function recordTrial(id){
  if(!getP(id))return;
  recentWorks.delete(id);recentWorks.set(id,Date.now());
  if(recentWorks.size>30)recentWorks.delete(recentWorks.keys().next().value);
  saveWorkspace();
}
function jumpTab(i){
  if(active!==i)routes[i]=[{page:pages[i],id:''}];
  changeTab(i);
  body.scrollTop=0;
}
function itemLinks(items){return items.map((p,i)=>listRow(p,i+1,`${p.heat} 人试用`,`${p.type} · ${p.college}`)).join('')}
function shelfContents(){
  const rising=rankedWorks(works,'rise',7).slice(0,3);
  return `<section class="shelf-card"><div class="shelf-heading"><h2>${ic('trend',18)} 本周上升榜</h2>${ib('rise-board','查看完整上升榜','arrow')}</div>
    ${rising.map((p,i)=>`<button type="button" class="trend-row" data-act="open" data-id="${e(p.id)}"><b>${String(i+1).padStart(2,'0')}</b><span><strong>${e(p.title)}</strong><small>${e(p.college)}</small></span><em>↗ ${usage(p,7).growth}</em></button>`).join('')}</section>
    <section class="shelf-card"><div class="shelf-heading"><h2>${ic('forum',18)} 校园热议</h2>${ib('showcase-forum','全部讨论','arrow')}</div>
    ${posts.slice(0,2).map(p=>`<button class="shelf-thread" type="button" data-act="forum-thread" data-id="${e(p.id)}"><strong>${e(p.title)}</strong><small>${e(p.kind)} · ${p.reply.length} 条回复</small></button>`).join('')}</section>
    <button class="mentor-gate" type="button" data-act="mentors">${ic('folder',20)}<span>导师候选夹</span>${ic('chevron',16)}</button>`;
}
function showcaseNav(){
  const unread=Object.keys(threads).filter(id=>!joinedReads.has(id)).length;
  document.getElementById('jz-unread').textContent=unread||'';
  document.getElementById('jz-mini-avatar').innerHTML=avatar('me');
  document.getElementById('jz-mini-name').textContent=me.name;
  document.getElementById('jz-location').textContent=body.querySelector('h1')?.textContent||navnames[active];
  desktopNav.querySelectorAll('button').forEach(node=>{
    const current=node.dataset.act==='mentors'?['mentors','guidance','project-card'].includes(curr().page):node.dataset.act==='library'?curr().page==='shelf'&&curr().id===node.dataset.id:node.dataset.act==='tab'&&Number(node.dataset.id)===active&&!['mentors','guidance','project-card','shelf'].includes(curr().page);
    if(current)node.setAttribute('aria-current','page');else node.removeAttribute('aria-current');
  });
}
function homeShowcase(p,at,n){
  return `<section class="exhibit" data-art="${e(p.art)}" aria-label="本周精选作品"><div class="exhibit-image">${cover(p,true)}<span class="feature-stamp">${ic('spark',14)} 本周精选</span></div><div class="exhibit-content"><div class="exhibit-label">${e(p.task||p.type)}<span> / </span>${e(p.type)}</div><strong class="exhibit-title">${e(p.title)}</strong><p>${e(p.short)}</p><div class="exhibit-meta">${avatar(p.author)}<span>${e(getA(p.author).name)} · ${e(p.college)}</span></div><div class="exhibit-actions"><button type="button" class="exhibit-cta" data-act="open" data-id="${e(p.id)}" aria-label="查看作品：${e(p.title)}">查看作品 ${ic('arrow',16)}</button>${btn('experience',p.delivery==='android'?'体验说明':'直接试用','',p.id,'exhibit-try')}</div></div><div class="exhibit-switch">${ib('cycle','上一件精选作品','back','-1')}<span>${String(at+1).padStart(2,'0')} / ${String(n).padStart(2,'0')}</span>${ib('cycle','下一件精选作品','chevron','1')}</div></section>`;
}
function featureIndex(){
  const nav=(a,id,k,t)=>`<button type="button" class="side-item" data-act="${a}" data-id="${id}" aria-label="${t}">${ic(k,19)}<span>${t}</span></button>`;
  desktopNav.innerHTML=nav('tab',0,'compass','首页')+nav('tab',1,'square','作品广场')+nav('tab',2,'forum','论坛')+'<p class="side-label">我的工作台</p>'+nav('mentors','','folder','导师候选夹')+nav('library','saved','bookmark','我的收藏')+nav('library','liked','heart','我的点赞')+nav('library','recent','clock','试用足迹')+nav('tab',3,'user','个人中心');
  root.querySelector('#jz-top-controls').innerHTML=`<button type="button" class="global-search" data-act="global-search">${ic('search',16)}<span>搜索作品</span><kbd>Ctrl K</kbd></button>${ib('inbox','私信','tray','','top-bell')}<span id="jz-unread" aria-hidden="true"></span>${btn('publish','发布作品','plus','','primary top-publish')}`;
  root.querySelector('.side-footer').innerHTML=`<button type="button" class="side-profile" data-act="tab" data-id="3"><span id="jz-mini-avatar"></span><span class="side-profile-text"><strong id="jz-mini-name"></strong><small>个人工作台</small></span>${ic('chevron',14)}</button>`;
}
function profileShelf(){
  const own=works.filter(p=>p.author==='me').sort((a,b)=>b.id.localeCompare(a.id));
  const articles=posts.filter(post=>post.author==='me').sort((a,b)=>(b.time||0)-(a.time||0));
  const drafts=contentDraftEntries();
  const shelves={
    works:[own,'作品','暂无作品','pose-empty-works'],
    articles:[articles,'文章','暂无文章','pose-listen'],
    drafts:[drafts,'草稿','暂无草稿','pose-guide']
  };
  const activeKey=shelves[deskMode]?deskMode:'works';
  const [list,,empty,pose]=shelves[activeKey];
  const allTabs=['works','articles','drafts'].map(key=>[key,`${shelves[key][1]} ${shelves[key][0].length}`]);
  const emptyArt=typeof planetAsset==='function'
    ?`<div class="com-mine-empty-art" aria-hidden="true">${planetAsset(pose,'','',true)}</div>`
    :`<span class="com-empty-badge" aria-hidden="true">${ic(activeKey==='drafts'?'file':activeKey==='articles'?'edit':'folder',20)}</span>`;
  let content;
  if(activeKey==='drafts')content=drafts.length?`<div class="content-drafts">${drafts.map(contentDraftRow).join('')}</div>`:`<div class="empty">${emptyArt}<h3>${empty}</h3></div>`;
  else if(activeKey==='articles')content=articles.length?`<div class="content-articles">${articles.map(post=>`<button type="button" class="content-article" data-act="forum-thread" data-id="${e(post.id)}"><strong>${e(post.title)}</strong><span>${e(post.text)}</span><small>${e(post.kind)} · ${e(shortTime(post.time))} · ${post.reply.length} 条回复</small>${ic('chevron',16)}</button>`).join('')}</div>`:`<div class="empty">${emptyArt}<h3>${empty}</h3><button type="button" class="com-empty-link" data-act="forum-new">去写文章${ic('chevron',13)}</button></div>`;
  else content=list.length?`<div class="profile-items">${list.map(p=>listRow(p,0,'管理',p.short)).join('')}</div>`:`<div class="empty">${emptyArt}<h3>${empty}</h3><button type="button" class="com-empty-link" data-act="publish">去发布作品${ic('chevron',13)}</button></div>`;
  return `<section class="section profile-shelf"><h2 class="visually">我的创作</h2><div class="tabs desk-tabs" role="group" aria-label="我的创作分类">${chips(allTabs,activeKey,'desk-mode','tab')}</div>${content}</section>`;
}
function shelfPage(kind){
  const likes=[...liked].reverse().map(getP).filter(Boolean);
  const saved=[...savedWorks].reverse().map(getP).filter(Boolean);
  const recent=[...recentWorks.keys()].reverse().map(getP).filter(Boolean);
  const map={
    liked:['我的点赞','点赞',likes,'暂无点赞','在首页或广场发现喜欢的作品，随手点个赞'],
    saved:['我的收藏','收藏',saved,'暂无收藏','收藏常用作品，方便随时回到这里打开'],
    recent:['浏览足迹','足迹',recent,'暂无足迹','浏览或体验过的校园作品会按时间汇总在这里']
  };
  const activeKey=map[kind]?kind:'liked';
  const [title,,list,empty,hint]=map[activeKey];
  const tabs=['liked','saved','recent'].map(key=>{
    const [,shortLabel,items]=map[key];
    const iconHtml=typeof planetIcon3d==='function'?planetIcon3d(key,20,'com-shelf-tab-ic'):'';
    return `<button type="button" class="com-shelf-tab${key===activeKey?' active':''}" data-act="shelf-tab" data-id="${key}" aria-pressed="${key===activeKey}">${iconHtml}<span>${shortLabel}</span><small>${items.length}</small></button>`;
  }).join('');
  const artHtml=typeof planetAsset==='function'?`<div class="com-shelf-empty-art" aria-hidden="true">${planetAsset('pose-empty-search','','',true)}</div>`:`<span class="com-empty-badge" aria-hidden="true">${ic(({liked:'heart',saved:'bookmark',recent:'clock'})[activeKey]||'heart',22)}</span>`;
  const bodyHtml=list.length
    ?`<div class="profile-items">${list.map(p=>listRow(p,0,'查看',p.short)).join('')}</div>`
    :`<div class="empty com-shelf-empty">${artHtml}<h3>${empty}</h3><p>${hint}</p>${btn('profile-plaza','去作品广场','arrow','','secondary')}</div>`;
  return `<div class="com-page com-shelf-subpage" data-shelf="${activeKey}">${top(title)}<div class="com-shelf-tabs" role="group" aria-label="我的互动分类">${tabs}</div><section class="com-shelf-body">${bodyHtml}</section></div>`;
}
