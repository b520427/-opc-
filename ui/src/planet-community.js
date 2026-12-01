/* Keep the workspace forms and handlers as the source of truth for these views. */
function communityFragment(html) {
  const template = document.createElement('template');
  template.innerHTML = html;
  return template;
}

function communityMascot(asset, className) {
  return `<div class="com-mascot ${className}" aria-hidden="true">${planetAsset(asset, '', '', true)}</div>`;
}

const publishWorkspaceForm = publishPage;
publishPage = function planetPublish(work) {
  restoreWorkDraftAtCurrentRoute();
  const page = communityFragment(publishWorkspaceForm(work));
  const form = page.content.querySelector('form');
  const intro = form.querySelector('.form-note');
  const head = page.content.querySelector('header');
  intro.textContent='作品与封面保存在本机。标有“必填”的项目需要填写，其他信息可稍后补充。';
  head.after(intro);
  head.insertAdjacentHTML('afterend', `<div class="creation-save-line">${draftSaveStatus()}</div>`);
  const fields=formDrafts.get(routeKey());
  if(fields)for(const [name,value]of Object.entries(fields)){
    const control=form.elements.namedItem(name);if(control&&control.type!=='file')control.value=value;
  }
  const section=(title,className='com-fields')=>{
    const node=document.createElement('section');node.className=className;
    node.innerHTML=`<h2>${e(title)}</h2>`;return node;
  };
  const basics=section('基本信息');
  basics.append(form.querySelector('[name=title]').closest('label'),form.querySelector('[name=short]').closest('label'),form.querySelector('[name=type]').closest('.filterrow'));
  const experience=section('作品介绍与体验');
  experience.append(form.querySelector('[name=desc]').closest('label'),form.querySelector('[name=url]').closest('label'));
  const coverPanel = document.createElement('section');
  coverPanel.className = 'com-cover-panel';
  coverPanel.innerHTML = `<h2>${ic('photo',17)}作品封面<span class="cover-required">必填</span></h2>`;
  coverPanel.append(form.querySelector('.upload-row'));
  const version=section('版本信息','editor-group');
  version.append(form.querySelector('[name=version]').closest('label'));
  const optional=document.createElement('details');optional.className='creation-optional';
  optional.innerHTML='<summary>补充信息<span>选填</span></summary><div class="creation-optional-fields"></div>';
  for(const name of ['task','change','source'])optional.lastElementChild.append(form.querySelector(`[name="${name}"]`).closest('label'));
  const optionalDraft=['task','change','source'].some(name=>fields?.[name]?.trim());
  optional.open=Boolean(optionalDraft);
  const error=form.querySelector('.formerror'),submit=form.querySelector('[type=submit]');
  form.replaceChildren(basics,experience,coverPanel,version,optional,error,submit);
  for(const field of form.querySelectorAll('label.field')){
    const control=field.querySelector('input,textarea,select');if(!control)continue;
    const required=control.required||['type','college'].includes(control.name);
    const caption=document.createElement('span');caption.className='creation-field-label';
    const nodes=[...field.childNodes].filter(node=>node!==control);
    const labelText=nodes.map(node=>node.textContent).join('').trim();
    for(const node of nodes)node.remove();
    caption.innerHTML=`<span>${e(labelText)}</span> <small>${required?'必填':'选填'}</small>`;
    field.prepend(caption);
  }
  return `<div class="com-page com-publish${work ? ' com-edit' : ''}">${page.innerHTML}</div>`;
};

const communityUpgradeChoices = upgradeChoices;
upgradeChoices = function communityChoiceLabels() {
  communityUpgradeChoices();
  for (const group of body.querySelectorAll('.com-publish .choice-block[data-picker="field"]')) {
    const label = {type:'类型',college:'学院'}[group.dataset.choice];
    const caption = group.querySelector('.choice-head > span:first-child');
    if (!label || !caption) continue;
    caption.className = 'creation-choice-label';
    caption.innerHTML = `<span>${label}</span><small>必填</small>`;
  }
};

const forumWorkspaceView = forumView;
forumView = function planetCommunity(route) {
  const original = forumWorkspaceView(route);
  const page = communityFragment(original);
  const content = page.content;
  if (route.page === 'photo') {
    return `<div class="com-page com-photo">${page.innerHTML}</div>`;
  }
  if (route.page === 'newpost') {
    return `<div class="com-page com-compose">${page.innerHTML}</div>`;
  }
  for (const link of content.querySelectorAll('.social-card .quoted')) {
    const work = getP(link.dataset.id);
    if (work) {
      link.innerHTML = `<span class="com-ref-art">${cover(work)}</span><span class="com-ref-copy"><strong class="grow">${e(work.title)}</strong><small>${e(work.type)} · ${e(work.short)}</small></span>${ic('chevron', 16)}`;
    }
  }
  for (const tag of content.querySelectorAll('.social-by .topic-tag')) {
    tag.dataset.kind = tag.textContent.trim();
  }
  if (route.page === 'forum') {
    const mast = content.querySelector('.section-mast');
    mast.classList.add('com-forum-toolbar');
    mast.querySelector('h1').classList.add('visually');
    const tabs = content.querySelector('.forum-tabs');
    mast.insertBefore(tabs, mast.querySelector('.primary'));
    const compose = mast.querySelector('.primary');
    compose.classList.add('com-forum-compose');
    compose.setAttribute('aria-label', '发文章');
    compose.setAttribute('title', '发文章');
    compose.innerHTML = `${ic('ink', 16)}<span>发帖</span>`;
    if(forumTab==='community'){
      const first=content.querySelector('.timeline-post');
      if(first){
        const timeline=document.createElement('section');
        timeline.className='com-timeline';
        timeline.setAttribute('aria-label','校园讨论时间线');
        first.before(timeline);
        timeline.append(...content.querySelectorAll('.timeline-post'));
      }
    }
    const empty = content.querySelector('.activity-empty');
    if (empty && forumTab==='activity') empty.insertAdjacentHTML('afterbegin', `<div class="com-activity-art">${communityMascot('pose-listen','com-empty-dragon')}</div>`);
    return `<div class="com-page com-forum" data-section="${e(forumTab)}">${page.innerHTML}</div>`;
  }
  const article = getPost(route.id);
  if (article) {
    const replies = content.querySelector('.reply-section');
    const composer = document.createElement('div');
    composer.className = 'com-thread-reply';
    const banner = replies.querySelector('.reply-target-banner');
    if (banner) composer.append(banner);
    const row = document.createElement('div');
    row.className = 'com-thread-reply-row';
    row.append(replies.querySelector('form'));
    const liked = postLikes.has(article.id), saved = postSaves.has(article.id);
    const quick = document.createElement('div');
    quick.className = 'com-thread-quick';
    quick.innerHTML = `<button type="button" class="thread-quick-btn social-act-like${liked?' selected':''}" data-act="forum-like" data-id="${e(article.id)}" aria-label="点赞，当前 ${postLikeCount(article)}" aria-pressed="${liked}">${ic('heart',19)}<span>${postLikeCount(article)}</span></button><button type="button" class="thread-quick-btn social-act-save${saved?' selected':''}" data-act="forum-save" data-id="${e(article.id)}" aria-label="收藏，当前 ${postSaveCount(article)}" aria-pressed="${saved}">${ic('bookmark',19)}<span>${postSaveCount(article)}</span></button>`;
    row.append(quick);
    composer.append(row, replies.querySelector('.formerror'));
    content.querySelector('.social-column').append(composer);
  }
  return `<div class="com-page com-thread">${page.innerHTML}</div>`;
};

mine = function planetMine() {
  const certStatus = authStates.student || authStates.school || authStates.company ? '审核中' : '去认证';
  const shortcuts = [
    ['mentors', '导师候选夹', 'mentors', `${candidates.size} 件`],
    ['certs', '身份认证', 'cert', certStatus],
    ['inbox', '我的私信', 'inbox', `${Object.keys(threads).length} 会话`]
  ];
  const shelf = communityFragment(profileShelf());
  const historyIcons = {liked:'liked', saved:'saved', recent:'recent'};
  for (const tab of shelf.content.querySelectorAll('[data-act="desk-mode"]')) {
    const id = tab.dataset.id;
    if (historyIcons[id]) tab.insertAdjacentHTML('afterbegin', planetIcon3d(historyIcons[id], 22, 'com-hist-ic'));
  }
  const empty = shelf.content.querySelector('.empty');
  if (empty) {
    const shelfIcon = empty.querySelector('svg');
    if (shelfIcon) shelfIcon.remove();
    const artKey = ['liked','saved','recent'].includes(deskMode) ? 'pose-empty-search' : 'pose-empty-works';
    empty.insertAdjacentHTML('afterbegin', `<div class="com-mine-empty-art" aria-hidden="true">${planetAsset(artKey, '', '', true)}</div>`);
  }
  return `<div class="com-page com-mine" data-shelf="${e(deskMode)}">
    <header class="com-mine-head"><h1 class="visually">个人中心</h1></header>
    <section class="com-profile profilecard">
      ${ib('settings','设置','settings','','com-profile-settings')}
      ${avatar('me')}<div class="com-identity"><h2>${e(me.name)} ${badge('me')}</h2>
        <p>${e(me.school)}</p>${me.bio ? `<p class="com-bio">${e(me.bio)}</p>` : ''}
        ${btn('profile','编辑资料','edit','','secondary')}</div>
      ${communityMascot('pose-mine-companion', 'com-profile-dragon')}
    </section>
    <div class="com-shortcuts profile-shortcuts">${shortcuts.map(([action,label,icon,count]) => `
      <button type="button" data-act="${action}" aria-label="${e(count ? `${label}，${count}` : label)}">
        <span class="com-sc-art" aria-hidden="true">${planetIcon3d(icon, 36)}</span><strong>${label}</strong><small>${e(count)}</small></button>`).join('')}</div>
    ${shelf.innerHTML}
  </div>`;
};

let contentDraftToDelete='';
function contentDraftEntries(){
  const drafts=workDraftEntries().map(draft=>({...draft,key:`work:${draft.token}`,kind:draft.page==='edit-work'?'作品修改':'作品',title:draft.fields.title||'未命名作品',summary:draft.fields.short||draft.fields.desc||'继续补充作品信息'}));
  for(const [ref,draft]of articleDrafts){
    if(!draft.title?.trim()&&!draft.text?.trim()&&!draft.photos?.length)continue;
    drafts.push({key:`article:${ref}`,kind:'文章',title:draft.title||'未命名文章',summary:draft.text||`已添加 ${draft.photos.length} 张配图`,updated:draft.updated||0,ref});
  }
  return drafts.sort((a,b)=>b.updated-a.updated);
}
function contentDraftRow(draft){
  const key=e(draft.key),when=draft.updated?shortTime(draft.updated):'本机草稿';
  return `<article class="content-draft"><div class="content-draft-copy"><span class="content-draft-kind">${e(draft.kind)}</span><strong>${e(draft.title)}</strong><p>${e(draft.summary)}</p><small>${e(when)}</small></div><div class="content-draft-actions">${contentDraftToDelete===draft.key?`<span>删除这份草稿？</span><button type="button" data-content-act="cancel-delete">取消</button><button type="button" class="content-delete" data-content-act="confirm-delete" data-content-key="${key}">删除草稿</button>`:`<button type="button" data-content-act="resume" data-content-key="${key}">继续编辑${ic('chevron',15)}</button><button type="button" class="content-delete" data-content-act="delete" data-content-key="${key}" aria-label="删除草稿：${e(draft.title)}">删除</button>`}</div></article>`;
}
body.addEventListener('click',event=>{
  const node=event.target.closest('[data-content-act]');if(!node)return;
  const action=node.dataset.contentAct,key=node.dataset.contentKey;
  if(action==='cancel-delete'){contentDraftToDelete='';render();return;}
  const draft=contentDraftEntries().find(item=>item.key===key);if(!draft)return;
  if(action==='delete'){contentDraftToDelete=key;render();body.querySelector('[data-content-act="confirm-delete"]')?.focus({preventScroll:true});return;}
  if(action==='resume'){
    contentDraftToDelete='';flushCreationDrafts();
    if(key.startsWith('article:'))go('newpost',draft.ref);
    else go(draft.page,draft.id);
    body.querySelector('[name=title]')?.focus({preventScroll:true});return;
  }
  if(action!=='confirm-delete')return;
  const fieldBackup=new Map(formDrafts),coverBackup=new Map(coverDrafts),articleBackup=new Map(articleDrafts);
  if(key.startsWith('article:')){
    articleDrafts.delete(draft.ref);
    for(const route of [...formDrafts.keys()])if(route.endsWith(`:newpost:${draft.ref}`))formDrafts.delete(route);
  }else for(const route of new Set([...formDrafts.keys(),...coverDrafts.keys()]))if(creationToken(route)===draft.token){formDrafts.delete(route);coverDrafts.delete(route)}
  if(!flushCreationDrafts()){
    formDrafts.clear();coverDrafts.clear();articleDrafts.clear();
    for(const [k,v]of fieldBackup)formDrafts.set(k,v);
    for(const [k,v]of coverBackup)coverDrafts.set(k,v);
    for(const [k,v]of articleBackup)articleDrafts.set(k,v);
    confirmation('删除未保存，草稿仍保留，请稍后重试。');return;
  }
  contentDraftToDelete='';render();body.querySelector('[data-act="desk-mode"][data-id="drafts"]')?.focus({preventScroll:true});confirmation('草稿已删除');
});
