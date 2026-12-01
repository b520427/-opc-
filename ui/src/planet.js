/* Reference-driven homepage. Interactive content stays in the existing app router. */
const planetAssets = JSON.parse(document.getElementById('planet-assets-data')?.textContent || '{}');
if (typeof root !== 'undefined' && root) {
  if (typeof planetAssets['bg-page-aura'] === 'string') root.style.setProperty('--planet-bg-aura', `url("${planetAssets['bg-page-aura']}")`);
  if (typeof planetAssets['bg-mine-banner'] === 'string') root.style.setProperty('--planet-bg-mine', `url("${planetAssets['bg-mine-banner']}")`);
}
function planetIcon3d(name, size=34, cls='') {
  const source = typeof planetAssets['icon3d-' + name] === 'string' ? planetAssets['icon3d-' + name] : '';
  if (!source) return '';
  return `<img class="planet-icon3d${cls ? ' ' + e(cls) : ''}" src="${e(source)}" width="${size}" height="${size}" alt="" aria-hidden="true" decoding="async">`;
}
function planetAsset(key, label='', cls='', priority=false) {
  const source = typeof planetAssets[key] === 'string' ? planetAssets[key] : '';
  if (!source) return `<span class="planet-art planet-art-empty ${e(cls)}" role="img" aria-label="${e(label ? label+'，素材待补' : '素材待补')}"><small>素材待补</small></span>`;
  return `<img class="planet-art ${e(cls)}" src="${e(source)}" alt="${e(label)}" decoding="async" ${priority?'fetchpriority="high"':'loading="lazy"'}>`;
}
function planetAvatar(id, size=24) {
  const author = getA(id);
  return `<span class="avatar planet-avatar" style="--av-bg:${e(author.color)};width:${size}px;height:${size}px;font-size:11px;color:var(--ink)" aria-hidden="true">${e(author.initial)}</span>`;
}
const planetOldCover = cover;
cover = function(p,priority=false) {
  return planetWorks.some(work=>work.id===p.id) ? planetAsset(p.id,p.title+'的作品封面','',priority) : planetOldCover(p,priority);
};
const planetOldApplyFilters = applyDirectoryFilters;
const homeFilters = {college:'',type:'',task:''};
function homeCollection() { return collection('', homeFilters); }
applyDirectoryFilters = function(college,type,task) {
  if(curr().page==='home') {
    Object.assign(homeFilters,{college,type,task});
    render();
    body.querySelector('.planet-home-results')?.scrollIntoView({block:'start',behavior:motionPref.matches?'instant':'smooth'});
    return;
  }
  planetOldApplyFilters(college,type,task);
};
function planetIcon(name, size=24) {
  const paths = {
    home:'<path d="M4 10.5 12 4l8 6.5v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M9.5 20.5v-5.5a1.5 1.5 0 0 1 1.5-1.5h2a1.5 1.5 0 0 1 1.5 1.5v5.5"/>',
    planet:'<circle cx="12" cy="12" r="7"/><ellipse cx="12" cy="12" rx="11" ry="3.8" transform="rotate(-30 12 12)"/>',
    forum:'<path d="M5.5 4.5h13A2.5 2.5 0 0 1 21 7v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3v-3H5.5A2.5 2.5 0 0 1 3 15V7a2.5 2.5 0 0 1 2.5-2.5Z"/><path d="M8 9.8h8M8 13.2h5"/>',
    smile:'<circle cx="12" cy="12" r="8.5"/><path d="M8.5 14.2a4.2 4.2 0 0 0 7 0"/><circle cx="9.2" cy="9.8" r=".8" fill="currentColor" stroke="none"/><circle cx="14.8" cy="9.8" r=".8" fill="currentColor" stroke="none"/>',
    star:'<path d="M12 3.2l2.62 5.31 5.86.85-4.24 4.13 1 5.84L12 16.57l-5.24 2.76 1-5.84-4.24-4.13 5.86-.85L12 3.2Z"/>',
    clock:'<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.2 1.8"/>',
    rank:'<rect x="4" y="12.5" width="4" height="7.5" rx="1.2"/><rect x="10" y="5" width="4" height="15" rx="1.2"/><rect x="16" y="9" width="4" height="11" rx="1.2"/>',
    bell:'<path d="M6.2 16.5h11.6c-.8-.9-1.5-2.2-1.5-3.8V10a4.3 4.3 0 0 0-8.6 0v2.7c0 1.6-.7 2.9-1.5 3.8Z"/><path d="M9.8 19.5a2.4 2.4 0 0 0 4.4 0"/>',
    mail:'<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="m4 7.5 6.8 4.8a2.1 2.1 0 0 0 2.4 0L20 7.5"/>',
    filter:'<path d="M4 8h4M13 8h7M4 16h7M16 16h4"/><circle cx="10.5" cy="8" r="2.5"/><circle cx="13.5" cy="16" r="2.5"/>',
    search:'<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
    arrow:'<path d="M5 12h14m-5.5-5.5L19 12l-5.5 5.5"/>',
    flame:'<path d="M12 3.5c2.2 2.4 5.5 5.6 5.5 9.8a5.5 5.5 0 0 1-11 0c0-2.5 1.3-4.8 2.8-6.6.1 1.4.8 2.4 1.7 2.8-.2-2.1.3-4.2 1-6Z"/>',
    chat:'<path d="M5.5 5h13A2.5 2.5 0 0 1 21 7.5v7.5a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3v-3H5.5A2.5 2.5 0 0 1 3 15V7.5A2.5 2.5 0 0 1 5.5 5Z"/><path d="M8.5 11.2h.01M12 11.2h.01M15.5 11.2h.01" stroke-width="2.4"/>',
    chevrons:'<path d="m7 10 5 5 5-5"/>',
    spark:'<path d="M12 3.2c.6 4.4 3.4 7.2 7.8 7.8-4.4.6-7.2 3.4-7.8 7.8-.6-4.4-3.4-7.2-7.8-7.8 4.4-.6 7.2-3.4 7.8-7.8Z"/>'
  };
  return `<svg class="planet-icon pi-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]||paths.spark}</svg>`;
}
function logo() {
  return `<svg class="logomark planet-logo" viewBox="0 0 40 40" aria-hidden="true">${Array.from({length:8},(_,i)=>`<rect x="17" y="1" width="7" height="15" rx="3.5" fill="${['#48bcff','#3a9aff','#3a8bff','#63c6fa'][i%4]}" transform="rotate(${i*45} 20 20)"/>`).join('')}<circle cx="20" cy="20" r="5" fill="#eef6ff"/></svg>`;
}
function dockGlyph(i) {
  return planetIcon(['home','planet','forum','smile'][i],28);
}
const planetWorks = [
  {id:'campus-ai',title:'校园智能助手',short:'一键查询课表、答疑、办事…',desc:'把常用校园信息整理在一起。当前为本机样例，可查看一份课程安排与办事清单；正式教务与模型服务尚未接入。',type:'智能体',college:'信息工程学院',task:'校园生活',author:'lin',art:'index',sample:'周三有什么课？',expected:'展示示例课程与上课地点，注明为本地样例。',tags:['校园','课程','课表','答疑','办事','助手'],heat:23000,count:0},
  {id:'image-studio',title:'图像风格工坊',short:'一键生成多种风格…',desc:'浏览图片风格与创作样例。此处是前端展示作品，生成图片请使用已经部署在本机的生图工作台。',type:'网页',college:'艺术学院',task:'图像创作',author:'tang',art:'poster',sample:'为社团招新设计一张海报',expected:'整理主题、风格、构图与文案，形成可继续编辑的创作简报。',tags:['图片','生图','图像','海报','风格','设计'],heat:11000,count:0},
  {id:'focus-timer',title:'学习专注计时器',short:'高效学习，从此开始',desc:'轻量专注工具作品。当前展示一份 25 分钟学习安排样例，不需要提供个人账号或学习数据。',type:'安卓应用',college:'管理学院',task:'学习效率',author:'nan',art:'grid',sample:'复习本周课程',expected:'25 分钟专注学习 + 5 分钟休息，写下一个明确任务。',tags:['学习','专注','计时','效率'],heat:845,count:0}
];
for (const p of planetWorks) {
  if (!getP(p.id)) works.push({...p,date:'2026-11-23',version:'1.0',delivery:'web',base:0,rise:0,reuse:0,last:false,change:'校园作品展示版。',source:'平台本地演示数据',license:'仅供校内演示',limits:'当前是本机预览，未接入正式账号、教务或模型服务。',exportAllowed:false});
  samples[p.id]=['试用任务',p.sample];
}
const planetOldTrial = trial;
trial = function(p,input) {
  if(p.id==='campus-ai')return `本地样例 · 非实时教务数据\n任务：${input}\n周三 09:00—10:35 · 课程学习 · 示例教室 A201\n请以学校正式课表为准。`;
  if(p.id==='image-studio')return `创作简报样例\n主题：${input}\n建议准备：作品用途、目标读者、标题和参考图。\n可在本机图片工作台继续生成图片。`;
  if(p.id==='focus-timer')return `本地学习安排样例\n任务：${input}\n专注 25 分钟，休息 5 分钟。\n完成后记录一个收获与一个待解决问题。`;
  return planetOldTrial(p,input);
};
const planetHomePicks = [
  ['campus-ai', '查课表、看办事清单'],
  ['image-studio', '为社团海报写创作简报'],
  ['focus-timer', '25 分钟专注，5 分钟休息'],
  ['poster', '把社团照片排成一张招新海报']
];
function planetFeedCredit(work) {
  const name=getA(work.author).name;
  return `<span class="planet-author r6-feed-credit">${planetAvatar(work.author,19)}<span>${e(name)}</span></span>`;
}
function planetFeedMetric(work) {
  const users=usage(work,7).users;
  const value=users>=10000?Number((users/10000).toFixed(1))+'万':String(users);
  return `<span class="planet-stats r6-feed-metric" title="近七天示例试用人数" aria-label="近七天示例试用 ${users} 人">${value} 人试用</span>`;
}
function planetFeedCard([id, summary],index) {
  const work=getP(id); if(!work)return '';
  const name=e(work.title),key=e(id);
  const type=`<span class="planet-badge r6-feed-kind">${e(work.type)}</span>`;
  const signature=`<span class="r6-feed-signature">${planetFeedCredit(work)}${type}</span>`;
  // The lead work has two destinations; other works use a single full-card tap target.
  if(index===0)return `<article class="planet-feature r6-feed-card r6-feed-lead">
    <button type="button" class="planet-feature-cover r6-feed-cover" data-act="open" data-id="${key}" aria-label="查看${name}">${cover(work,true)}</button>
    <div class="planet-feature-copy r6-feed-copy"><div class="planet-work-title"><h2><button type="button" data-act="open" data-id="${key}">${name}</button></h2></div><p>${e(summary)}</p>
    ${signature}<div class="planet-feature-bottom">${planetFeedMetric(work)}<button type="button" class="planet-cta" data-act="experience" data-id="${key}">试用${planetIcon('arrow',14)}</button></div></div></article>`;
  const art=planetWorks.some(p=>p.id===id)?cover(work):`<span class="planet-art">${cover(work)}</span>`;
  return `<button type="button" class="planet-small-card r6-feed-card" data-act="open" data-id="${key}" aria-label="查看${name}">
    <span class="planet-small-art r6-feed-cover">${art}</span><span class="planet-small-copy r6-feed-copy">
      <strong>${name}</strong><span class="planet-small-summary">${e(summary)}</span>${signature}${planetFeedMetric(work)}
    </span></button>`;
}
let planetFeedObserver;
function planetFitFeed() {
  planetFeedObserver?.disconnect(); planetFeedObserver=null;
  const feed=body.querySelector('.r6-feed'); if(!feed||typeof ResizeObserver==='undefined')return;
  const slots=[...feed.children];
  function size() {
    const sizes=slots.map(slot=>Math.ceil(slot.firstElementChild.getBoundingClientRect().height)+9);
    slots.forEach((slot,i)=>{slot.style.gridRowEnd=`span ${sizes[i]}`});
    feed.dataset.fit='';
  }
  size();
  planetFeedObserver=new ResizeObserver(size);
  slots.forEach(slot=>planetFeedObserver.observe(slot.firstElementChild));
}
function planetFeatured() {
  const selected=homeCollection();
  if(Object.values(homeFilters).some(Boolean)) {
    return `<section class="pr-feed" aria-label="筛选后的推荐作品"><header><h2>推荐作品</h2><small>${selected.length} 件</small></header>${selected.length?selected.map((work,index)=>listRow(work,0,'',work.short)).join(''):`<div class="empty"><h2>没有符合条件的作品</h2><p>调整筛选条件，或查看全部校园作品。</p>${btn('home-clear-filters','清除筛选','','','secondary')}</div>`}</section>`;
  }
  requestAnimationFrame(planetFitFeed);
  return `<section class="r6-feed" aria-label="推荐校园作品">${planetHomePicks.map((item,i)=>`<div class="r6-feed-slot" style="--cover-ratio:${[1.06,.79,1.20,.99][i]}">${planetFeedCard(item,i)}</div>`).join('')}</section>`;
}
const planetDiscussionTicker = (() => {
  const interval = 3000;
  const slideDuration = 420;
  const avatarPool = ['avatar-1', 'avatar-2', 'avatar-3', 'avatar-4', 'avatar-5', 'avatar-6'];
  const authorAvatarMap = {
    tang: 'avatar-1',
    lin: 'avatar-2',
    he: 'avatar-3',
    nan: 'avatar-4',
    club: 'avatar-5',
    teacher: 'avatar-6',
    lab: 'avatar-6',
    me: 'avatar-2'
  };
  let index = 0, host = null, timer = null, cleanupTimer = null;
  let controller = null, observer = null, inView = true;

  function flameIcon() {
    return `<svg class="planet-hot-flame" width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><defs><linearGradient id="planet-flame-outer" x1="6" y1="2.5" x2="18.5" y2="22" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#ff4d26"/><stop offset="52%" stop-color="#ff7f24"/><stop offset="100%" stop-color="#ffa932"/></linearGradient><linearGradient id="planet-flame-inner" x1="12" y1="11" x2="12" y2="20.5" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#fff4a8"/><stop offset="100%" stop-color="#ffca38"/></linearGradient></defs><path class="planet-flame-body" d="M13.1 2.4c.5 3.1-1.3 5.1-2.5 6.4-.8.9-1.4 1.6-1.5 2.7-.9-.8-1.4-2.1-1.2-3.4-2.4 1.8-3.9 4.5-3.9 7.3 0 4.4 3.5 7.4 8 7.4 4.7 0 8-3.2 8-7.7 0-3.4-1.7-6.3-4.1-8.5-1.1-1.1-2.1-2.4-2.8-4.2Z" fill="url(#planet-flame-outer)"/><path class="planet-flame-core" d="M12.3 11.4c1.9 1.6 3.2 3.4 3.2 5.4 0 2.1-1.6 3.6-3.7 3.6-2 0-3.5-1.4-3.5-3.4 0-1.6.9-3 2.1-4.1.2.9.6 1.5 1.1 1.8-.2-1.2.1-2.3.8-3.3Z" fill="url(#planet-flame-inner)"/><circle class="planet-flame-spark s1" cx="12.2" cy="3.8" r="1.05" fill="#ff8424"/><circle class="planet-flame-spark s2" cx="15.0" cy="4.8" r="0.95" fill="#ffd24d"/><circle class="planet-flame-spark s3" cx="9.2" cy="5.0" r="0.9" fill="#ff5f24"/><circle class="planet-flame-spark s4" cx="13.8" cy="3.6" r="0.82" fill="#ffb136"/></svg>`;
  }
  function chevronIcon() {
    return `<svg class="planet-discussion-chevron" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>`;
  }
  function avatarsFor(post, slotIndex) {
    const chosen = [];
    const pushKey = key => {
      if (key && !chosen.includes(key) && chosen.length < 3) chosen.push(key);
    };
    pushKey(authorAvatarMap[post.author]);
    for (const reply of (post.reply || [])) pushKey(authorAvatarMap[reply.author]);
    const start = [0, 3, 5][slotIndex % 3];
    for (let offset = 0; offset < avatarPool.length && chosen.length < 3; offset += 1) {
      pushKey(avatarPool[(start + offset) % avatarPool.length]);
    }
    return chosen;
  }
  function sourceLabel(post) {
    const author = getA(post.author);
    if (/社|工作室|协会/.test(author.name)) return author.name;
    return author.school || author.name || '校园论坛';
  }
  function renderAvatar(key) {
    const source = typeof planetAssets[key] === 'string' ? planetAssets[key] : '';
    if (!source) return `<span class="planet-discussion-avatar planet-discussion-avatar-fallback" aria-hidden="true"></span>`;
    return `<span class="planet-discussion-avatar" aria-hidden="true"><img src="${e(source)}" alt="" width="34" height="34" decoding="async"></span>`;
  }
  function entries() {
    if (!posts.length) {
      return [{id:'', title:'去论坛发起校园讨论。', source:'校园论坛', replies:0, avatars:avatarPool.slice(0,3)}];
    }
    return posts.map((post, slotIndex) => ({
      id: post.id,
      title: post.title,
      source: sourceLabel(post),
      replies: (post.reply || []).length,
      avatars: avatarsFor(post, slotIndex)
    }));
  }
  function view() {
    const items = entries();
    index = items.length ? index % items.length : 0;
    const active = items[index];
    return `<section class="planet-discussion" aria-label="校园讨论" data-index="${index}" data-count="${items.length}" data-active-id="${e(active.id)}">
      <h2>${flameIcon()}<span>正在热议</span></h2>
      <button type="button" class="planet-discussion-more" data-act="home-discussion" data-id="${e(active.id)}"><span>去看看</span>${chevronIcon()}</button>
      <div class="planet-discussion-viewport">${items.map((item, i) => `<button type="button" class="planet-discussion-item" data-act="home-discussion" data-id="${e(item.id)}" data-state="${i===index?'active':'idle'}" ${i===index?'':'aria-hidden="true" inert'}><span class="planet-discussion-avatars" aria-hidden="true">${item.avatars.map(renderAvatar).join('')}</span><span class="planet-discussion-copy"><strong class="planet-discussion-title">${e(item.title)}</strong><span class="planet-discussion-meta">来自 ${e(item.source)} · ${item.replies}条回复</span></span></button>`).join('')}</div>
    </section>`;
  }
  function stopTimers() {
    clearTimeout(timer); timer = null;
    clearTimeout(cleanupTimer); cleanupTimer = null;
  }
  function step() {
    if (!host) return;
    const nodes = [...host.querySelectorAll('.planet-discussion-item')];
    if (nodes.length < 2) return;
    const prevIndex = index % nodes.length;
    const nextIndex = (prevIndex + 1) % nodes.length;
    const prevNode = nodes[prevIndex];
    const nextNode = nodes[nextIndex];
    index = nextIndex;
    const nextId = nextNode.dataset.id || '';
    host.dataset.index = String(index);
    host.dataset.activeId = nextId;
    const more = host.querySelector('.planet-discussion-more');
    if (more) more.dataset.id = nextId;
    nodes.forEach(node => {
      if (node !== prevNode && node !== nextNode) {
        node.dataset.state = 'idle';
        node.inert = true;
        node.setAttribute('aria-hidden', 'true');
      }
    });
    prevNode.inert = true;
    prevNode.setAttribute('aria-hidden', 'true');
    nextNode.inert = false;
    nextNode.removeAttribute('aria-hidden');
    if (motionPref.matches) {
      prevNode.dataset.state = 'idle';
      nextNode.dataset.state = 'active';
    } else {
      nextNode.dataset.state = 'prep';
      nextNode.getBoundingClientRect();
      prevNode.dataset.state = 'leave';
      nextNode.dataset.state = 'active';
      clearTimeout(cleanupTimer);
      cleanupTimer = setTimeout(() => {
        if (prevNode.isConnected && prevNode.dataset.state === 'leave') {
          prevNode.dataset.state = 'idle';
        }
      }, slideDuration + 50);
    }
    refresh();
  }
  function refresh() {
    clearTimeout(timer); timer = null;
    if (!host) return;
    const count = host.querySelectorAll('.planet-discussion-item').length;
    const blocked = root.querySelector('dialog[open],.app[inert]');
    const running = count > 1 && !motionPref.matches && inView && !document.hidden && !blocked && host.isConnected;
    host.dataset.running = String(running);
    if (running) {
      timer = setTimeout(() => {
        if (document.hidden || root.querySelector('dialog[open],.app[inert]')) { refresh(); return; }
        step();
      }, interval);
    }
  }
  function unmount() {
    stopTimers(); controller?.abort(); observer?.disconnect();
    host = null; controller = null; observer = null; inView = true;
  }
  function mount() {
    unmount();
    host = body.querySelector('.planet-discussion');
    if (!host) return;
    controller = new AbortController();
    const {signal} = controller;
    document.addEventListener('visibilitychange', refresh, {signal});
    root.addEventListener('focusin', refresh, {signal});
    root.addEventListener('close', refresh, {signal, capture:true});
    window.addEventListener('pagehide', stopTimers, {signal});
    window.addEventListener('pageshow', refresh, {signal});
    motionPref.addEventListener('change', refresh, {signal});
    if (typeof IntersectionObserver !== 'undefined') {
      observer = new IntersectionObserver(entriesList => {
        inView = (entriesList[0]?.intersectionRatio || 0) >= .35;
        refresh();
      }, {root: body, threshold: .35});
      observer.observe(host);
    }
    refresh();
  }
  return {view, mount, unmount};
})();
function planetDiscussion() {
  return planetDiscussionTicker.view();
}
function planetAlternativeFeed() {
  const rows=rankedWorks(homeCollection(),homeMode==='new'?'new':homeRank,homeDays);
  return `<section class="planet-alt-feed"><header><h2>${homeMode==='new'?'最新校园作品':'校园试用排行榜'}</h2><small>${homeMode==='new'?'按发布时间':'本机示例 · 按有效试用人数'}</small></header>${homeMode==='rank'?`<div class="planet-rank-tools">${chips([['hot','人气'],['rise','上升'],['new','新作']],homeRank,'home-rank')}${chips([['7','7天'],['30','30天']],String(homeDays),'home-days')}</div>`:''}<div class="${homeMode==='new'?'release-feed':'board-list'}">${rows.map((p,i)=>`<div class="release-line">${listRow(p,homeMode==='rank'?i+1:0,homeMode==='new'?p.date.slice(5):usage(p,homeDays).users+' 人',p.short)}</div>`).join('')}</div></section>`;
}
function planetHomeContent() {
  const conditions=Object.values(homeFilters).filter(Boolean);
  return `${conditions.length?`<div class="home-filter-summary"><span>${e(conditions.join(' · '))}</span>${btn('home-clear-filters','清除','','','ghost')}</div>`:''}${homeMode==='hot'?planetFeatured():planetAlternativeFeed()}`;
}
function home() {
  const unread=Object.keys(threads).filter(id=>!joinedReads.has(id)).length;
  const conditions=Object.values(homeFilters).filter(Boolean);
  return `<div class="planet-home">
    <header class="planet-header"><h1 class="visually">首页</h1>
      <div class="planet-tabs" aria-label="首页栏目"><div class="planet-tab-tray" role="group" aria-label="作品排序">${[['hot','推荐'],['new','最新'],['rank','排行']].map(([id,label])=>`<button class="planet-tab ${homeMode===id?'selected':''}" data-act="home-mode" data-id="${id}" aria-pressed="${homeMode===id}">${label}</button>`).join('')}</div><button class="planet-filter${conditions.length?' is-active':''}" data-act="filters" aria-haspopup="dialog" aria-label="筛选首页作品${conditions.length?'，已选 '+conditions.length+' 项':''}">${planetIcon('filter',16)}<span>筛选${conditions.length?' · '+conditions.length:''}</span></button></div>
      <button class="planet-notification" data-act="inbox" aria-label="查看私信，${unread} 个未读会话">${planetIcon('mail',19)}${unread?'<i aria-hidden="true"></i>':''}</button>
    </header>
    ${planetAnnouncements.view()}
    ${planetDiscussion()}
    <div class="planet-home-results" id="home-works">${planetHomeContent()}</div>
  </div>`;
}
function planetInstall() {
  root.classList.add('planet-app');
  const meButton=track.querySelector('[data-id="3"] span');
  if(meButton)meButton.textContent='我的';
}
