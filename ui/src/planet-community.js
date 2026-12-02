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
  if (intro) intro.remove();
  head.insertAdjacentHTML('beforeend', `<span class="compose-draft-pill creation-save-line">${draftSaveStatus()}</span>`);
  const fields=formDrafts.get(routeKey());
  if(fields)for(const [name,value]of Object.entries(fields)){
    const control=form.elements.namedItem(name);if(control&&control.type!=='file')control.value=value;
  }
  const titleLabel = form.querySelector('[name=title]').closest('label');
  const shortLabel = form.querySelector('[name=short]').closest('label');
  const descLabel = form.querySelector('[name=desc]').closest('label');
  const urlLabel = form.querySelector('[name=url]').closest('label');
  const versionLabel = form.querySelector('[name=version]').closest('label');
  const filterRow = form.querySelector('[name=type]').closest('.filterrow');
  const uploadRow = form.querySelector('.upload-row');

  const titleInput = titleLabel.querySelector('input');
  const shortInput = shortLabel.querySelector('input');
  const descArea = descLabel.querySelector('textarea');
  const urlInput = urlLabel.querySelector('input');
  const typeSelect = form.querySelector('select[name=type]');

  titleInput.placeholder = '给作品起个一眼记住的名字…';
  shortInput.placeholder = '一句话说明它能帮同学解决什么问题…';
  descArea.placeholder = '介绍一下核心功能、使用场景，或你打磨过的关键细节…';
  descArea.rows = 5;
  urlInput.placeholder = 'https:// 填写体验或下载地址';

  const wrapCanvasField = (label, cls, key, max) => {
    const control = label.querySelector('input,textarea');
    const labelText = [...label.childNodes].filter(n => n !== control).map(n => n.textContent).join('').trim();
    label.className = `field ${cls}`;
    label.replaceChildren();
    const sr = document.createElement('span');
    sr.className = 'visually';
    sr.textContent = labelText;
    const counter = document.createElement('span');
    counter.className = 'compose-counter';
    counter.dataset.publishCount = key;
    counter.textContent = `${Array.from(control.value || '').length}/${max}`;
    label.append(sr, control, counter);
  };
  wrapCanvasField(titleLabel, 'publish-title-field', 'title', 26);
  wrapCanvasField(shortLabel, 'publish-short-field', 'short', 65);
  wrapCanvasField(descLabel, 'publish-body-field', 'desc', 600);

  const canvas = document.createElement('section');
  canvas.className = 'publish-canvas';
  const coverBlock = document.createElement('div');
  coverBlock.className = 'publish-cover-block';
  coverBlock.innerHTML = `<div class="media-line"><strong>${ic('photo',16)}作品封面</strong><small class="cover-required">必填</small></div>`;
  coverBlock.append(uploadRow);
  canvas.append(titleLabel, shortLabel, descLabel, coverBlock);

  const metaCard = document.createElement('section');
  metaCard.className = 'publish-meta-card';
  const currentType = typeSelect?.value || types[0];
  const quickTypes = document.createElement('div');
  quickTypes.className = 'compose-quick-topics publish-quick-types';
  quickTypes.setAttribute('role', 'group');
  quickTypes.setAttribute('aria-label', '快速选择作品类型');
  quickTypes.innerHTML = `<span class="compose-quick-label">${ic('hash',14)}类型</span>${types.map(t => `<button type="button" class="compose-topic-chip${currentType===t?' active':''}" data-publish-type="${e(t)}" aria-pressed="${currentType===t}">${e(t)}</button>`).join('')}`;
  const selectWrap = document.createElement('div');
  selectWrap.className = 'compose-select-rows publish-select-rows';
  selectWrap.append(filterRow);

  const formatMetaField = (label, required) => {
    const control = label.querySelector('input,textarea,select');
    if (!control) return;
    const nodes = [...label.childNodes].filter(n => n !== control);
    const text = nodes.map(n => n.textContent).join('').trim();
    for (const n of nodes) n.remove();
    const caption = document.createElement('span');
    caption.className = 'publish-field-head';
    caption.innerHTML = `<span>${e(text)}</span><small>${required?'必填':'选填'}</small>`;
    label.prepend(caption);
  };
  formatMetaField(urlLabel, Boolean(urlInput.required));
  formatMetaField(versionLabel, true);

  const linkGrid = document.createElement('div');
  linkGrid.className = 'publish-link-grid';
  linkGrid.append(urlLabel, versionLabel);
  metaCard.append(quickTypes, selectWrap, linkGrid);

  const optional = document.createElement('details');
  optional.className = 'creation-optional publish-optional';
  optional.innerHTML = `<summary><span>补充信息</span><small>用途、改动与来源 · 选填</small>${ic('chevron',15)}</summary><div class="creation-optional-fields"></div>`;
  for (const name of ['task','change','source']) {
    const lbl = form.querySelector(`[name="${name}"]`).closest('label');
    formatMetaField(lbl, false);
    optional.lastElementChild.append(lbl);
  }
  const optionalDraft = ['task','change','source'].some(name => fields?.[name]?.trim());
  optional.open = Boolean(optionalDraft);

  const error = form.querySelector('.formerror');
  const submit = form.querySelector('[type=submit]');
  submit.innerHTML = `${ic('send',16)}${work ? '保存修改' : '发布作品'}`;
  const foot = document.createElement('div');
  foot.className = 'editor-foot';
  foot.innerHTML = `<div class="editor-foot-meta"><span class="editor-dot" aria-hidden="true"></span><small>${draftSaveStatus()}</small></div>`;
  foot.append(submit);

  form.replaceChildren(canvas, metaCard, optional, error, foot);
  return `<div class="com-page com-publish${work ? ' com-edit' : ''}">${page.innerHTML}</div>`;
};

body.addEventListener('input', ev => {
  const form = ev.target.form;
  if (!form || !['publish','edit-work'].includes(form.dataset.form)) return;
  const maxMap = {title: 26, short: 65, desc: 600};
  const max = maxMap[ev.target.name];
  if (!max) return;
  const badge = form.querySelector(`[data-publish-count="${ev.target.name}"]`);
  if (badge) badge.textContent = `${Array.from(ev.target.value || '').length}/${max}`;
});

body.addEventListener('click', ev => {
  const chip = ev.target.closest('button[data-publish-type]');
  if (!chip) return;
  const form = chip.closest('form');
  const select = form?.querySelector('select[name=type]');
  if (!select) return;
  const val = chip.dataset.publishType;
  select.value = val;
  for (const btnNode of form.querySelectorAll('button[data-publish-type]')) {
    const activeChip = btnNode.dataset.publishType === val;
    btnNode.classList.toggle('active', activeChip);
    btnNode.setAttribute('aria-pressed', String(activeChip));
  }
  const block = form.querySelector('.choice-block[data-choice="type"]');
  if (block) {
    const cur = block.querySelector('.choice-current');
    if (cur) cur.textContent = val;
    for (const opt of block.querySelectorAll('.choice-option')) {
      const checked = opt.textContent.trim() === val;
      opt.setAttribute('aria-checked', String(checked));
      opt.classList.toggle('active', checked);
    }
  }
  select.dispatchEvent(new Event('change', {bubbles: true}));
  select.dispatchEvent(new Event('input', {bubbles: true}));
});

body.addEventListener('change', ev => {
  if (ev.target.name !== 'type' || !ev.target.form || !['publish','edit-work'].includes(ev.target.form.dataset.form)) return;
  const val = ev.target.value;
  for (const btnNode of ev.target.form.querySelectorAll('button[data-publish-type]')) {
    const activeChip = btnNode.dataset.publishType === val;
    btnNode.classList.toggle('active', activeChip);
    btnNode.setAttribute('aria-pressed', String(activeChip));
  }
});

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
  const certPending = Boolean(authStates.student || authStates.school || authStates.company);
  const certStatus = certPending ? '审核中' : '去认证';
  const ownCount = works.filter(p => p.author === 'me').length;
  const articleCount = posts.filter(post => post.author === 'me').length;
  const receivedLikes = works.filter(p => p.author === 'me').reduce((sum, p) => sum + (p.likes || 0), 0)
    + posts.filter(post => post.author === 'me').reduce((sum, post) => sum + postLikeCount(post), 0);
  const likesCount = [...liked].map(getP).filter(Boolean).length;
  const savedCount = [...savedWorks].map(getP).filter(Boolean).length;
  const recentCount = [...recentWorks.keys()].map(getP).filter(Boolean).length;
  const records = [
    ['liked', '我的点赞', 'liked', `${likesCount} 件`],
    ['saved', '我的收藏', 'saved', `${savedCount} 件`],
    ['recent', '浏览足迹', 'recent', `${recentCount} 条`]
  ];
  const shelf = communityFragment(profileShelf());
  const activeDesk = ['works', 'articles', 'drafts'].includes(deskMode) ? deskMode : 'works';
  return `<div class="com-page com-mine" data-shelf="${e(activeDesk)}">
    <header class="com-mine-head"><h1 class="visually">个人中心</h1></header>
    <section class="com-profile profilecard">
      <div class="com-profile-top">
        <div class="com-profile-user">
          ${avatar('me')}
          <div class="com-identity">
            <h2>${e(me.name)} ${badge('me')}</h2>
            <p>${e(me.school)}</p>
          </div>
        </div>
        <div class="com-profile-actions">
          ${btn('profile','编辑资料','edit','','secondary com-edit-pill')}
          ${ib('settings','设置','settings','','com-profile-settings')}
        </div>
      </div>
      <div class="com-profile-foot">
        ${me.bio ? `<p class="com-bio">${e(me.bio)}</p>` : ''}
        <div class="com-profile-stats" aria-label="创作概览">
          <span><strong>${ownCount}</strong>作品</span>
          <span><strong>${articleCount}</strong>文章</span>
          <span><strong>${receivedLikes}</strong>获赞</span>
        </div>
      </div>
      ${communityMascot('pose-mine-companion', 'com-profile-dragon')}
    </section>
    <div class="com-mine-grid2 com-shortcuts profile-shortcuts">
      <button type="button" class="com-mine-tile" data-act="mentors" aria-label="导师候选夹，${candidates.size} 件作品">
        <span class="com-tile-ic" aria-hidden="true">${planetIcon3d('mentors', 32)}</span>
        <span class="com-tile-copy"><strong>导师候选夹</strong><small>${candidates.size} 件作品</small></span>
        <span class="com-tile-arrow" aria-hidden="true">${ic('chevron', 14)}</span>
      </button>
      <button type="button" class="com-mine-tile" data-act="inbox" aria-label="我的私信，${Object.keys(threads).length} 个会话">
        <span class="com-tile-ic" aria-hidden="true">${planetIcon3d('inbox', 32)}</span>
        <span class="com-tile-copy"><strong>我的私信</strong><small>${Object.keys(threads).length} 个会话</small></span>
        <span class="com-tile-arrow" aria-hidden="true">${ic('chevron', 14)}</span>
      </button>
    </div>
    <button type="button" class="com-mine-rowcard" data-act="certs" aria-label="身份认证，${e(certStatus)}">
      <span class="com-row-ic" aria-hidden="true">${planetIcon3d('cert', 32)}</span>
      <span class="com-row-copy">
        <strong>身份认证</strong>
        <small>${certPending ? '认证申请已提交，等待审核' : '完成校园认证，解锁作品发布'}</small>
      </span>
      <span class="com-row-pill${certPending ? ' is-pending' : ''}">${e(certStatus)}</span>
      <span class="com-tile-arrow" aria-hidden="true">${ic('chevron', 14)}</span>
    </button>
    <section class="com-mine-records" aria-label="点赞、收藏与足迹">
      ${records.map(([id, label, icon, count]) => `
        <button type="button" class="com-record-item" data-act="mine-shelf" data-id="${id}" aria-label="${e(`${label}，${count}`)}">
          <span class="com-record-ic" aria-hidden="true">${planetIcon3d(icon, 36)}</span>
          <strong>${label}</strong>
          <small>${e(count)}</small>
        </button>`).join('')}
    </section>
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
