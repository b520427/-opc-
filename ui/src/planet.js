/* Reference-driven homepage. Interactive content stays in the existing app router. */
const planetAssets = JSON.parse(document.getElementById('planet-assets-data')?.textContent || '{}');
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
    home:'<path d="m4 10 8-7 8 7v10a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z"/>',
    planet:'<circle cx="12" cy="12" r="7"/><ellipse cx="12" cy="12" rx="12" ry="4" transform="rotate(-34 12 12)"/>',
    forum:'<path d="M5 3h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-8l-6 4v-4H3V5a2 2 0 0 1 2-2Z"/><circle cx="9" cy="11" r=".9"/><circle cx="15" cy="11" r=".9"/>',
    smile:'<circle cx="12" cy="12" r="9"/><path d="M8 14c2 3 6 3 8 0"/><circle cx="9" cy="9" r=".8"/><circle cx="15" cy="9" r=".8"/>',
    star:'<path d="m12 3 2.8 3.4 4.4.6.4 4.3 2 3.8-3.2 3-4.2-.7L10 21l-2.7-3.4-4.4-.6-.4-4.3L1 9l3.2-3 4.2.7Z"/>',
    clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    rank:'<rect x="3" y="11" width="5" height="10" rx="1.5"/><rect x="9.5" y="3" width="5" height="18" rx="1.5"/><rect x="16" y="7" width="5" height="14" rx="1.5"/>',
    bell:'<path d="M5 17h14l-2-3V9a5 5 0 0 0-10 0v5Zm5 3c1 2 3 2 4 0M12 3V2"/>',
    mail:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
    search:'<circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/>',
    arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
    flame:'<path d="M13 2c1 5-2 6-2 9-2-1-2-3-2-4-5 4-6 8-3 12 2 3 8 4 12 0 4-4 0-10-2-12 0 3-2 4-3 4 2-3 2-6 0-9Z"/>',
    chat:'<path d="M5 4h14a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3h-7l-6 3v-3H5a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Z"/>',
    chevrons:'<path d="m7 8 5 5 5-5M7 17h10"/>',
    spark:'<path d="m12 2 3 7 7 3-7 3-3 7-3-7-7-3 7-3Z"/>'
  };
  return `<svg class="planet-icon pi-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]||paths.spark}</svg>`;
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
function planetDiscussion() {
  const members=[...new Set(posts.flatMap(post=>[post.author,...post.reply.map(reply=>reply.author)]))];
  return `<section class="planet-discussion" aria-label="校园讨论"><h2><span class="planet-bubble">•••</span>正在热议</h2><div class="planet-discussion-people"><span class="planet-avatar-stack" style="display:inline-flex;align-items:center;flex:none">${members.slice(0,3).map(id=>planetAvatar(id,20)).join('')}</span><span>${members.length} 位同学参与了讨论</span></div><p>${e(posts[0]?.title || '去论坛发起校园讨论。')}</p><div class="planet-discussion-art">${planetAsset('discussion','小龙邀请你参与讨论')}</div><button type="button" data-act="home-discussion" data-id="${e(posts[0]?.id || '')}">去看看${planetIcon('arrow',18)}</button></section>`;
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
      <div class="planet-tabs" aria-label="首页栏目"><div class="planet-tab-tray" role="group" aria-label="作品排序">${[['hot','推荐','star'],['new','最新','clock'],['rank','排行','rank']].map(([id,label,icon])=>`<button class="planet-tab ${homeMode===id?'selected':''}" data-act="home-mode" data-id="${id}" aria-pressed="${homeMode===id}">${planetIcon(icon,23)}${label}</button>`).join('')}</div><button class="planet-filter" data-act="filters" aria-haspopup="dialog" aria-label="筛选首页作品${conditions.length?'，已选 '+conditions.length+' 项':''}">筛选${conditions.length?' · '+conditions.length:''}${planetIcon('chevrons',19)}</button></div>
      <button class="planet-notification" data-act="inbox" aria-label="查看私信，${unread} 个未读会话">${planetIcon('mail',25)}${unread?'<i aria-hidden="true"></i>':''}</button>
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
