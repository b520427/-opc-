const covers = JSON.parse(document.getElementById('jz-art').textContent);
const filterPanel = document.getElementById('jz-filters');
const actionBar = document.getElementById('jz-actions');
const scrollPositions = new Map();
const chatScrollPositions = new Map();
const chatEndRequests = new Set();
function requestChatEnd(id) { chatEndRequests.add(id); }
const formDrafts = new Map();
const artworkLabel = {field:'带有山脊、等高线与沉积岩层的立体地形剖面',poster:'社团套色印刷样张',voice:'访谈录音频谱',index:'文献索引卡片',bench:'偏光薄片样图',grid:'小组时段表'};
Object.assign(glyph, {
  filter:'<path d="M4 8h4M13 8h7M4 16h7M16 16h4"/><circle cx="10.5" cy="8" r="2.5"/><circle cx="13.5" cy="16" r="2.5"/>',
  forward:'M6.5 17.5 17.5 6.5M9 6.5h8.5V15',
  close:'M6 6l12 12M18 6 6 18',
  tray:'<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7.5 6.8 4.8a2.1 2.1 0 0 0 2.4 0L20 7.5"/>',
  forum:'<path d="M5.5 4.5h13A2.5 2.5 0 0 1 21 7v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3v-3H5.5A2.5 2.5 0 0 1 3 15V7a2.5 2.5 0 0 1 2.5-2.5Z"/><path d="M8 9.8h8M8 13.2h5"/>'
});
function cover(p,priority=false) {
  const id=covers[p.art]?p.art:'field';
  return `<img src="${e(validCover(p.coverData) || covers[id])}" alt="${e(validCover(p.coverData) ? p.title+'的作品封面' : artworkLabel[id]||'作品封面')}" width="1050" height="700" decoding="async" ${priority?'fetchpriority="high"':'loading="lazy"'}>`;
}
function logo(){return `<svg class="logomark" viewBox="0 0 36 36" fill="none" aria-hidden="true"><path d="M4 8 15 5v21L4 30zm15-3 13 3v22l-13-4z" fill="currentColor"/><path d="m7.5 20 4-1m12-8 5 1" stroke="var(--paper)" stroke-width="2"/></svg>`}
function workDate(p){return `<time datetime="${e(p.date)}">${e(p.date.slice(5).replace('-','.'))}</time>`}
function piece(p){
  const author = getA(p.author);
  return `<button type="button" class="piece standard" data-act="open" data-id="${e(p.id)}" aria-label="查看作品：${e(p.title)}">
    <span class="art">${cover(p)}<span class="art-kind">${e(p.type)}</span></span>
    <span class="card-copy"><strong class="piece-title">${e(p.title)}</strong><span class="piece-copy">${e(p.short)}</span>
    <span class="card-credit">${avatar(p.author)}<span>${e(author.name)}</span><span class="card-usage" aria-label="近七天 ${usage(p,7).users} 人试用">${ic('users',13)} ${usage(p,7).users}</span></span></span></button>`;
}
let featureAt=0, homeRank='hot', homeDays=7;
function featuredWorks(){return rankedWorks(works.filter(p=>p.last),'hot',7).slice(0,3)}
function advanceFeature(step){const size=featuredWorks().length;if(!size)return;featureAt=(featureAt+step+size)%size;render();body.querySelector(`[data-act=cycle][data-id="${step}"]`)?.focus({preventScroll:true})}
function legacyHome(){
  const picks=featuredWorks(),featured=picks[featureAt];
  const mast=`<header class="bar mast"><h1 class="visually">首页</h1><div class="toolbar">${ib('global-search','AI 搜索作品','search')}${ib('inbox','查看私信','tray')}</div></header>`;
  const tabs=`<div class="edition-head"><h1>校园作品志</h1><div class="edition-tabs" role="group" aria-label="首页栏目">${chips([['hot','推荐'],['new','最新'],['rank','排行']],homeMode,'home-mode','tab')}</div></div>`;
  let content;
  if(homeMode==='rank'){
    const rows=rankedWorks(works,homeRank,homeDays);
    content=`<section class="board-panel"><header class="board-heading"><h2>校园试用榜</h2><span class="meta">示例数据</span></header><div class="board-controls"><div class="segmented">${chips([['hot','人气榜'],['rise','上升榜'],['new','新作榜']],homeRank,'home-rank')}</div>${homeRank!=='new'?`<div>${chips([['7','近 7 天'],['30','近 30 天']],String(homeDays),'home-days')}</div>`:''}</div><div class="board-list">${rows.map((p,i)=>{const m=usage(p,homeDays);return listRow(p,i+1,homeRank==='new'?p.date:homeRank==='rise'?`${m.growth>0?'+':''}${m.growth} 人`:`${m.users} 人`,`${p.type} · ${m.users} 人有效试用 · ${m.repeat} 人跨日复用`)}).join('')}</div><p class="rank-foot">有效试用按人去重。上升榜比较两个完整周期的试用人数。</p></section>`;
  }else if(homeMode==='new'){
    const rows=rankedWorks(works,'new',7);
    content=`<section class="latest-panel"><header class="collection-title"><h2>最新发布</h2><span class="meta">按发布日期</span></header><div class="release-feed">${rows.map(p=>`<div class="release-line"><span class="release-date">${workDate(p)}</span>${listRow(p,0,'',getA(p.author).name+' · '+p.short)}</div>`).join('')}</div></section>`;
  }else{
    const all=rankedWorks(works,'hot',7).filter(p=>p.id!==featured.id);
    content=`${homeShowcase(featured,featureAt,picks.length)}<div class="discovery-layout"><section class="collection-section"><header class="collection-title"><h2>值得一试</h2>${btn('profile-plaza','全部作品','arrow','','ghost')}</header><div class="collection">${all.slice(0,visibleHome-1).map(piece).join('')}</div>${all.length>visibleHome-1?`<div class="moreline">${btn('more','更多作品','chevron','','secondary')}</div>`:''}</section><aside id="jz-shelf" aria-label="榜单与社区">${shelfContents()}</aside></div>`;
  }
  return `${mast}<div class="home-wrap">${tabs}${content}</div>`;
}
function listRow(p,i,right,sub){return `<button type="button" class="listrow projectrow" data-act="open" data-id="${e(p.id)}" aria-label="查看${e(p.title)}">${i?`<span class="ranknum">${String(i).padStart(2,'0')}</span>`:''}<span class="tinyart">${cover(p)}</span><span class="grow"><span class="name">${e(p.title)}</span><small>${e(sub||p.type+' · '+p.college)}</small></span><span class="route">${e(right)}</span></button>`}
function discover(){
  const rows=rankedWorks(collection(query),rank,period);
  const count=[chosenCo,chosenType,chosenTask].filter(Boolean).length;
  const categories=[['','全部'],...types.map(t=>[t,t])];
  return `<header class="section-mast"><h1>作品广场</h1><span class="section-count">${works.length} 件校园作品</span></header>
    <button type="button" class="search-gate" data-act="global-search">${ic('spark',21)}<strong>AI 搜索</strong><span>${e(query||'描述需求，找一件作品')}</span>${ic('search',19)}</button>
    <div class="plaza-categories" role="group" aria-label="作品分类">${chips(categories,chosenType,'quick-type','category-pill')}</div>
    <div class="query-tools"><div class="segmented" aria-label="作品排序">${chips([['hot','人气'],['rise','上升'],['new','最新']],rank,'rank','chip')}</div><button class="filterbtn" type="button" data-act="filters" aria-haspopup="dialog">${ic('filter',16)}筛选${count?' · '+count:''}</button></div>
    ${rank!=='new'?`<div class="rank-period"><div aria-label="统计周期">${chips([['7','近 7 天'],['30','近 30 天']],String(period),'period','chip')}</div><span>示例试用数据</span></div>`:''}
    <div class="results-line"><span>${e([query,chosenCo,chosenType,chosenTask].filter(Boolean).join(' / ')||'全部作品')}</span><span>${rows.length} 件作品</span></div>
    ${rows.length?`<div class="plaza-grid">${rows.map(piece).join('')}</div>`:`<div class="empty"><h3>没有匹配的作品</h3>${btn('reset','清除搜索和筛选','','','secondary')}</div>`}`;
}
function detail(p){
  const a=getA(p.author), all=[...(mineReviews[p.id]?[mineReviews[p.id]]:[]),...(reviews[p.id]||[])];
  return `${top('作品详情',btn('quote','引用到论坛','link',p.id,'ghost'))}<div class="detail-layout"><div class="detail-art">${cover(p,true)}</div><div class="detailtitle"><p class="meta">${e(p.type)} · <time datetime="${e(p.date)}">${e(p.date.replaceAll('-','.'))}</time></p><h2>${e(p.title)}</h2><p class="copy">${e(p.short)}</p><div class="author authorline">${avatar(p.author)}<div><strong>${e(a.name)}</strong> ${badge(p.author)}<p class="meta">${e(p.college)}</p></div></div><dl class="stats"><div><dt>近 7 天试用</dt><dd>${usage(p,7).users}<small> 人</small></dd></div><div><dt>跨日复用</dt><dd>${usage(p,7).repeat}<small> 人</small></dd></div><div><dt>评分</dt><dd>${e(mean(p).replace(' 分',''))}</dd></div></dl></div></div><section class="section prose"><h3>作品介绍</h3><p class="copy">${e(p.desc)}</p><div class="detail-tools">${saveButton(p)}${p.author==='me'?btn('edit-work','编辑作品','edit',p.id,'secondary'):''}${likeButton(p.id)}${copyButton('brief','复制简介',p.id)}</div></section>${workDossier(p)}<section class="section prose"><div class="split row"><h3>评分与评论</h3>${btn('review','写评价','note',p.id,'ghost')}</div>${all.length?all.map(m=>`<article class="comment"><div class="split row"><strong>${e(getA(m.id).name)}</strong><span class="meta">${m.n} / 5</span></div><p class="copy">${e(m.text)}</p></article>`).join(''):'<p class="muted tile">还没有文字评价</p>'}</section>`;
}
function actionStrip(p){return `${p.author==='me'?'':btn('dm','私信作者','chat',p.author,'secondary')}${btn('experience',p.delivery==='android'?'安卓下载':'在线体验',p.delivery==='android'?'download':'forward',p.id,'primary')}`}
function routeKey() {
  const route = curr();
  const key = `${active}:${route.page}:${route.id}`;
  if(['search','search-results'].includes(route.page))return `${key}:${route.searchId || route.q || 'entry'}`;
  return route.page === 'feedback' ? `${key}:${route.version}` : key;
}
const routeFocus = new WeakMap();
function remember(){
  if(body.dataset.viewKey)scrollPositions.set(body.dataset.viewKey,body.scrollTop);
  const transcript=body.querySelector('.ac-talk-scroll');
  if(transcript && body.dataset.viewKey)chatScrollPositions.set(body.dataset.viewKey,transcript.scrollTop);
  saveBrowserPosition();
  const node=document.activeElement;
  if(!root.contains(node))return;
  let selector;
  if(node.hasAttribute('data-act')){
    selector=`[data-act="${CSS.escape(node.dataset.act)}"]`;
    if(node.hasAttribute('data-id'))selector+=`[data-id="${CSS.escape(node.dataset.id)}"]`;
  }else if(node.id)selector=`#${CSS.escape(node.id)}`;
  else if(node.name)selector=`[name="${CSS.escape(node.name)}"]`;
  else return;
  routeFocus.set(curr(),{selector,index:[...root.querySelectorAll(selector)].indexOf(node)});
}
function focusRouteHeading(){
  const heading=body.querySelector('h1');
  if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true})}
}
function go(page,id=''){
  if(curr().page===page && curr().id===id)return;
  remember();const prior=curr(), entry={page,id};
  if(page==='feedback'){const p=getP(id);entry.version=versionOf(p);entry.sample=p.sample;entry.expected=p.expected;if(prior.page==='experience'&&prior.id===id&&prior.run?.version===entry.version)entry.run=prior.run;}
  routes[active].push(entry);scrollPositions.delete(routeKey());
  if(page==='review')rating=mineReviews[id]?.n||0;if(page==='chat'){joinedReads.add(id);saveWorkspace()}
  render();focusRouteHeading();
}
function back(){
  if(planetShare.dismiss()||planetMessages.dismiss())return;
  if(planetCompose.dismiss())return;
  if(filterPanel.open){closeFilters();return}
  if(routes[active].length<=1)return;
  remember();
  if(travelToParentRoute())return;
  routes[active].pop();render();
  const saved=routeFocus.get(curr());
  const target=saved && root.querySelectorAll(saved.selector)[saved.index];
  if(target)target.focus({preventScroll:true});else focusRouteHeading();
}
let pendingParentUpdate=null;
function backWithRouteUpdate(patch,after){
  if(routes[active].length<=1)return;
  const parent=routes[active].at(-2);
  pendingParentUpdate={identity:browserRouteIdentity(parent),patch:{...patch},after};
  back();
}
function applyParentUpdate(){
  if(!pendingParentUpdate||browserRouteIdentity(curr())!==pendingParentUpdate.identity)return null;
  const update=pendingParentUpdate;pendingParentUpdate=null;
  Object.assign(curr(),update.patch);return update.after;
}
function changeTab(i,velocity){
  if(!Number.isInteger(i)||i<0||i>=pages.length)return;
  const old=active;remember();if(old===i){routes[i]=[{page:pages[i],id:''}];scrollPositions.delete(i+':'+pages[i]+':');body.scrollTop=0}
  active=i;render();dockMotion.select(i,velocity);
}
function hwBack(){if(!localSession.signedIn)return false;if(planetShare.dismiss()||planetMessages.dismiss())return true;if(planetCompose.dismiss())return true;if(filterPanel.open){closeFilters();return true}if(routes[active].length>1){back();return true}if(active!==0){changeTab(0);return true}return false}
window.jianzBack=hwBack;
// History owns actual page snapshots. Changes to a page's filters use replace;
// entering another page uses push. Browser Forward restores, never calls Back.
const browserMarker='jianz-catalog-v3';
let browserIndex=0, browserRestoring=false, browserReady=false;
let browserRollback=null, browserApprovedIndex=null, browserPendingIndex=null;
let browserStableState=null;
const browserEntries=new Map();
function navigateBrowser(action){action()}
function browserRouteIdentity(entry){return [entry.page,entry.id||'',entry.searchId||''].join(':')}
function browserSignature(){return `${active}|${routes[active].map(browserRouteIdentity).join('/')}`}
function browserSnapshot(){
  const focus=routeFocus.get(curr());
  return {active,routes:JSON.parse(JSON.stringify(routes)),
    view:{homeMode,homeRank,homeDays,visibleHome,query,chosenCo,chosenType,chosenTask,rank,period,forumTab,feedMode,deskMode,homeFilters:{...homeFilters}},
    scroll:[...scrollPositions],chatScroll:[...chatScrollPositions],focus:focus||null};
}
function browserState(index=browserIndex){return {spot:browserMarker,index,signature:browserSignature(),snapshot:browserSnapshot()}}
function saveBrowserPosition(){
  if(!browserReady||browserRestoring||history.state?.spot!==browserMarker)return;
  // remember() is called before mutating routes. Never save a new page's data
  // over the entry which is still showing the previous page.
  if(history.state.signature!==browserSignature())return;
  try{
    const state=browserState();
    history.replaceState(state,'',routeLocation());browserEntries.set(browserIndex,state);browserStableState=state;
  }catch{}
}
function prepareBrowserNavigation(){
  if(!history.replaceState)return;
  try{
    history.scrollRestoration='manual';
    const previous=history.state;
    browserIndex=previous?.spot===browserMarker&&Number.isInteger(previous.index)?previous.index:0;
    // A direct work link gets a genuine directory parent so the in-app Back
    // can leave the detail without requiring a visit to another site.
    if(curr().page==='detail'&&routes[active].length===2&&previous?.spot!==browserMarker){
      const detailEntry=routes[active].pop(), detailUrl=location.href;
      const parent=browserState(browserIndex);
      history.replaceState(parent,'',routeLocation());browserEntries.set(browserIndex,parent);
      routes[active].push(detailEntry);browserIndex++;
      const state=browserState();history.pushState(state,'',detailUrl);browserEntries.set(browserIndex,state);browserStableState=state;
    }else{
      const state=browserState();history.replaceState(state,'',routeLocation());browserEntries.set(browserIndex,state);browserStableState=state;
    }
    browserReady=true;
  }catch{browserReady=false}
}
function reflectNavigation(){
  if(!browserReady||browserRestoring||!history.pushState)return;
  try{
    const current=history.state,signature=browserSignature();
    if(current?.spot===browserMarker&&current.signature===signature){
      const state=browserState();history.replaceState(state,'',routeLocation());browserEntries.set(browserIndex,state);browserStableState=state;return;
    }
    browserIndex++;
    for(const index of browserEntries.keys())if(index>=browserIndex)browserEntries.delete(index);
    const state=browserState();history.pushState(state,'',routeLocation());browserEntries.set(browserIndex,state);browserStableState=state;
  }catch{}
}
function travelToParentRoute(){
  if(!browserReady||browserPendingIndex!==null)return browserPendingIndex!==null;
  const parentSignature=`${active}|${routes[active].slice(0,-1).map(browserRouteIdentity).join('/')}`;
  const previous=[...browserEntries].filter(([index,state])=>index<browserIndex&&state.signature===parentSignature).sort((a,b)=>b[0]-a[0])[0];
  if(!previous)return false;
  browserPendingIndex=previous[0];history.go(previous[0]-browserIndex);return true;
}
function closeBrowserLayers(){
  planetShare.dismiss();planetMessages.dismiss();planetCompose.dismiss();
  if(filterPanel.open)closeFilters();
}
function restoreBrowserState(state){
  const snapshot=state?.snapshot;
  if(!snapshot||!Array.isArray(snapshot.routes)||!Number.isInteger(snapshot.active)||!snapshot.routes[snapshot.active]?.length)return false;
  browserRestoring=true;
  try{
    closeBrowserLayers();
    // Current scroll and ephemeral focus are retained in the existing maps;
    // target snapshot supplies the last saved position if not visited here.
    for(const [key,value]of snapshot.scroll||[])scrollPositions.set(key,value);
    for(const [key,value]of snapshot.chatScroll||[])chatScrollPositions.set(key,value);
    routes=JSON.parse(JSON.stringify(snapshot.routes));active=snapshot.active;
    const view=snapshot.view||{};
    homeMode=view.homeMode||'hot';homeRank=view.homeRank||'hot';homeDays=view.homeDays===30?30:7;visibleHome=view.visibleHome||5;
    query=view.query||'';chosenCo=view.chosenCo||'';chosenType=view.chosenType||'';chosenTask=view.chosenTask||'';rank=view.rank||'hot';period=view.period===30?30:7;
    forumTab=view.forumTab||'community';feedMode=view.feedMode||'全部';deskMode=view.deskMode||'works';Object.assign(homeFilters,{college:'',type:'',task:''},view.homeFilters||{});
    browserIndex=state.index;browserPendingIndex=null;browserEntries.set(browserIndex,state);browserStableState=state;
    const after=applyParentUpdate();
    // Force scroll/form restoration even if a different history entry reused
    // the same page. Draft values come from the latest draft store, not history.
    delete body.dataset.viewKey;render();dockMotion.select(active);
    const saved=snapshot.focus,target=saved&&root.querySelectorAll(saved.selector)[saved.index];
    if(target)target.focus({preventScroll:true});else focusRouteHeading();
    after?.();
    const restored=browserState();history.replaceState(restored,'',routeLocation());browserEntries.set(browserIndex,restored);browserStableState=restored;
    return true;
  }finally{browserRestoring=false}
}
window.addEventListener('popstate',event=>{
  const state=event.state;
  if(browserRollback){
    const action=browserRollback;browserRollback=null;browserPendingIndex=null;action();return;
  }
  if(state?.spot!==browserMarker){if(handleWorkHashNavigation())return;return;}
  if(!Number.isInteger(state.index)||!state.snapshot)return;
  const approved=browserApprovedIndex===state.index;browserApprovedIndex=null;
  const hasLayer=!!root.querySelector('dialog[open]');
  const needsGuard=!approved&&curr().page==='profile'&&(planetProfileEditor.dirty()||body.querySelector('#ac-profile-form')?.getAttribute('aria-busy')==='true');
  if(!approved&&(hasLayer||needsGuard)){
    const delta=browserIndex-state.index;
    if(delta){
      browserRollback=()=>{
        if(hasLayer){hwBack();return;}
        navigateBrowser(()=>{browserApprovedIndex=state.index;browserPendingIndex=state.index;history.go(-delta)});
      };
      history.go(delta);return;
    }
  }
  restoreBrowserState(state);
});
let browserScrollFrame=0;
body.addEventListener('scroll',()=>{
  if(!browserReady||browserRestoring)return;
  cancelAnimationFrame(browserScrollFrame);browserScrollFrame=requestAnimationFrame(()=>{
    if(body.dataset.viewKey)scrollPositions.set(body.dataset.viewKey,body.scrollTop);saveBrowserPosition();
  });
},{passive:true});
body.addEventListener('focusin',()=>{if(browserReady&&!browserRestoring)remember()});
function render(){
  planetLoader.cancel();
  planetAnnouncements.unmount();
  planetDiscussionTicker.unmount();
  if(!localSession.signedIn){if(root.dataset.page!=='login')dismissConfirmation();renderLogin();return;} 
  const afterParentUpdate=applyParentUpdate();
  const r=curr(),p=getP(r.id),k=routeKey(),changed=body.dataset.viewKey!==k;
  const previousTranscript=body.querySelector('.ac-talk-scroll');
  if(previousTranscript && body.dataset.viewKey)chatScrollPositions.set(body.dataset.viewKey,previousTranscript.scrollTop);
  if(changed)dismissConfirmation();
  let h;switch(r.page){case 'home':h=home();break;case 'feedback':h=feedbackPage(p);break;case 'mentors':h=mentorPage();break;case 'guidance':h=candidates.has(p?.id)?guidancePage(p):mentorPage();break;case 'project-card':h=projectCard(p);break;case 'discover':h=discover();break;case 'forum':case 'thread':case 'newpost':case 'photo':h=forumView(r);break;case 'mine':h=mine();break;case 'detail':h=detail(p);break;case 'review':h=reviewPage(p);break;case 'experience':h=experience(p);break;case 'search':case 'search-results':h=searchPage();break;case 'settings':case 'preferences':case 'password':case 'opinion':case 'session':h=settingsPage(r.page);break;case 'inbox':h=inbox();break;case 'chat':h=chat(r.id);break;case 'profile':h=profile();break;case 'certs':h=certs();break;case 'cert':h=cert(r.id);break;case 'publish':case 'edit-work':h=publishPage(r.page==='edit-work'?p:null);break;default:h=home()}
  const depth=routes[active].length, oldDepth=Number(body.dataset.depth||1);
  const previousTab=body.dataset.section;
  const segment=planetInteraction.before(changed);
  const railPosition=changed?null:planetSectionRail.snapshot();
  body.dataset.enter=!changed||previousTab===undefined?'':previousTab!==String(active)?'switch':depth<oldDepth?'pop':'push';
  body.dataset.section=String(active);
  body.dataset.depth=String(depth);body.innerHTML=h;body.dataset.viewKey=k;root.dataset.page=r.page;actionBar.hidden=r.page!=='detail';actionBar.innerHTML=r.page==='detail'?actionStrip(p):'';
  planetRouteShell.sync();
  if(changed){body.scrollTop=scrollPositions.get(k)||0;const draft=formDrafts.get(k),f=body.querySelector('form');if(draft&&f&&f.dataset.form!=='forum-post')for(const [name,val] of Object.entries(draft)){const n=f.elements.namedItem(name);if(n&&n.type!=='file'){if(n.type==='checkbox')n.checked=val==='on';else n.value=val}}}
  upgradeChoices();pruneCopyJobs();showcaseNav();planetInteraction.after(segment);planetSectionRail.mount(railPosition);planetAnnouncements.mount();planetDiscussionTicker.mount();
  if(r.page==='chat'){
    const transcript=body.querySelector('.ac-talk-scroll');
    if(transcript){
      const saved=chatScrollPositions.get(k);
      transcript.scrollTop=chatEndRequests.delete(r.id)||saved===undefined?transcript.scrollHeight:saved;
    }
  }
  track.querySelectorAll('.dockbtn').forEach((n,i)=>{if(n.dataset.act==='tab'&&Number(n.dataset.id)===active)n.setAttribute('aria-current','page');else n.removeAttribute('aria-current')});
  announce(body.querySelector('h1')?.textContent||navnames[active]);reflectNavigation();
  afterParentUpdate?.();
}
body.addEventListener('input', event => {
  const form = event.target.form;
  if (!form || !['profile','publish','edit-work','feedback','guidance','forum-post','review','message','forum-reply'].includes(form.dataset.form)) return;
  const draft = Object.fromEntries([...new FormData(form)].filter(([, value]) => typeof value === 'string'));
  for (const box of form.querySelectorAll('input[type=checkbox][name]')) draft[box.name] = box.checked ? 'on' : '';
  formDrafts.set(routeKey(), draft);
});
let focusedField=null;
root.addEventListener('focusin',ev=>{const n=ev.target;if(!n.matches('textarea,input:not([type=checkbox])'))return;focusedField=n;requestAnimationFrame(()=>{const b=n.getBoundingClientRect(),end=Math.min(body.getBoundingClientRect().bottom,window.visualViewport?.height||innerHeight);if(b.bottom>end-16||b.top<body.getBoundingClientRect().top)n.scrollIntoView({block:'center',behavior:motionPref.matches?'instant':'smooth'})})});
root.addEventListener('focusout',ev=>{if(ev.target===focusedField){focusedField=null;root.style.removeProperty('--keyboard-space')}});
window.visualViewport?.addEventListener('resize',()=>{if(!focusedField?.isConnected){root.style.removeProperty('--keyboard-space');return}const h=window.visualViewport.height;root.style.setProperty('--keyboard-space',Math.max(0,innerHeight-h)+'px');if(focusedField.getBoundingClientRect().bottom>h-12)focusedField.scrollIntoView({block:'center'})});


