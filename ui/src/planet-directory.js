/* Directory menus keep the existing ranking actions and restore their trigger after render. */
function directoryMenu(name, label, items, selected, action) {
  return `<div class="dir-menu" data-directory-menu="${name}">
    <button type="button" class="dir-menu-trigger" aria-expanded="false" aria-haspopup="menu" aria-controls="dir-menu-${name}">
      <span>${e(label)}</span>${ic('chevron',14)}</button>
    <div class="dir-menu-list" id="dir-menu-${name}" role="menu" aria-label="${name === 'sort' ? '作品排序' : '统计周期'}" hidden>
      ${items.map(([value,text]) => `<button type="button" role="menuitemradio" aria-checked="${String(selected) === value}" tabindex="-1" data-act="${action}" data-id="${value}">
        <span>${e(text)}</span><i aria-hidden="true">${String(selected) === value ? checkSvg : ''}</i></button>`).join('')}
    </div></div>`;
}
function closeDirectoryMenus(focus = false) {
  for (const menu of body.querySelectorAll('.dir-menu')) {
    const trigger = menu.querySelector('.dir-menu-trigger');
    if (trigger.getAttribute('aria-expanded') !== 'true') continue;
    trigger.setAttribute('aria-expanded','false');
    menu.querySelector('[role=menu]').hidden = true;
    if (focus) trigger.focus({preventScroll:true});
  }
}
body.addEventListener('click', event => {
  const trigger = event.target.closest('.dir-menu-trigger');
  if (trigger) {
    const opening = trigger.getAttribute('aria-expanded') !== 'true';
    closeDirectoryMenus();
    if (opening) {
      trigger.setAttribute('aria-expanded','true');
      const menu = trigger.nextElementSibling;
      menu.hidden = false;
      menu.querySelector('[aria-checked=true]')?.focus({preventScroll:true});
    }
    return;
  }
  const item = event.target.closest('.dir-menu [role=menuitemradio]');
  if (item) {
    const name = item.closest('.dir-menu').dataset.directoryMenu;
    requestAnimationFrame(() => body.querySelector(`[data-directory-menu="${name}"] .dir-menu-trigger`)?.focus({preventScroll:true}));
  }
});
document.addEventListener('pointerdown', event => {
  if (!event.target.closest('.dir-menu')) closeDirectoryMenus();
}, {passive:true});
body.addEventListener('keydown', event => {
  const menu = event.target.closest('.dir-menu');
  if (!menu) return;
  const list = menu.querySelector('[role=menu]');
  const items = [...list.querySelectorAll('button')];
  if (event.key === 'Escape' && !list.hidden) {
    event.preventDefault(); event.stopPropagation(); closeDirectoryMenus(true); return;
  }
  if (['ArrowUp','ArrowDown','Home','End'].includes(event.key)) {
    event.preventDefault(); event.stopPropagation();
    menu.querySelector('.dir-menu-trigger').setAttribute('aria-expanded','true');
    list.hidden = false;
    const index = items.indexOf(document.activeElement);
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? items.length-1 :
      (index + (event.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
    items[next]?.focus({preventScroll:true});
  }
  if (event.key === 'Tab') requestAnimationFrame(() => {
    if (!menu.contains(document.activeElement)) closeDirectoryMenus();
  });
});

/* Mobile directory, based on the selected 作品广场 composition. */
function directoryCard(work, index) {
  const author = getA(work.author);
  const metric = usage(work, period);
  let stat = metric.users.toLocaleString('zh-CN');
  let statLabel = `近 ${period} 天，${stat} 人试用`;
  let statIcon = planetIcon('flame', 14);
  if (rank === 'rise') {
    stat = `${metric.growth > 0 ? '+' : ''}${metric.growth}`;
    statLabel = `比上一周期增加 ${metric.growth} 人`;
    statIcon = ic('trend', 14);
  } else if (rank === 'new') {
    stat = work.date.slice(5);
    statLabel = `发布于 ${work.date}`;
    statIcon = planetIcon('clock', 14);
  } else if (metric.users >= 10000) {
    stat = `${Number((metric.users / 10000).toFixed(1))}万`;
  }
  return `<button type="button" class="piece dir-card" data-act="open" data-id="${e(work.id)}"
      aria-label="查看作品：${e(work.title)}，${e(author.name)}，${e(statLabel)}">
    <span class="dir-cover">${cover(work, index < 2)}<span class="dir-type-tag">${e(work.type)}</span></span>
    <span class="dir-card-body"><strong class="piece-title">${e(work.title)}</strong>
      <span class="dir-short">${e(work.short)}</span>
      <span class="dir-credit">${planetAvatar(work.author, 18)}<span class="dir-author" title="${e(work.college)} · ${e(author.name)}">${e(author.name)}</span>
      <span class="dir-stat" title="${e(statLabel)}">${statIcon}${e(stat)}</span></span>
    </span></button>`;
}

function directoryTypeButton(type) {
  const icons = {'':'square', '智能体':'layers', '网页':'browser', '工作流':'workflow', 'Skill':'plugin', '安卓应用':'phone'};
  const label = type || '全部';
  return `<button type="button" class="dir-pill category-pill" data-act="quick-type" data-id="${e(type)}"
    aria-pressed="${chosenType === type}">${ic(icons[type] || 'layers', 16)}${e(label)}</button>`;
}

discover = function planetDirectory() {
  const rows = rankedWorks(collection(query), rank, period);
  const conditions = [chosenCo, chosenType, chosenTask].filter(Boolean);
  const unread = Object.keys(threads).filter(id => !joinedReads.has(id)).length;
  const sortButtons = [
    ['hot', '人气', planetIcon('flame', 16)],
    ['rise', '上升', ic('trend', 16)],
    ['new', '最新', planetIcon('clock', 16)]
  ].map(([key, label, icon]) => `<button type="button" class="dir-pill" data-act="rank" data-id="${key}"
    aria-pressed="${rank === key}">${icon}${label}</button>`).join('');
  const summary = [query, ...conditions].filter(Boolean).join(' / ');
  const periods = rank === 'new' ? '' : `<div class="dir-period" role="group" aria-label="统计周期">${chips(
    [['7', '近 7 天'], ['30', '近 30 天']], String(period), 'period', 'dir-period-button'
  )}</div>`;
  return `<section class="planet-directory">
    <header class="dir-head">
      <h1 class="visually">作品广场</h1>
      <button type="button" class="planet-search" data-act="global-search" aria-label="搜索作品、作者或关键词">
        ${planetIcon('search', 18)}<span>${e(query || '搜索作品、作者或关键词')}</span>
      </button>
      <button type="button" class="planet-notification" data-act="inbox" aria-label="查看私信，${unread} 个未读会话">
        ${ic('tray', 19)}${unread ? '<i aria-hidden="true"></i>' : ''}
      </button>
    </header>
    <div class="dir-types" role="group" aria-label="作品分类">${['', ...types].map(directoryTypeButton).join('')}</div>
    <div class="dir-sort-row"><div class="dir-sort" role="group" aria-label="作品排序">${sortButtons}</div>
      <button type="button" class="dir-filter${conditions.length ? ' is-active' : ''}" data-act="filters" aria-haspopup="dialog">${ic('filter', 15)}<span>筛选${conditions.length ? ` · ${conditions.length}` : ''}</span></button>
    </div>
    <div class="dir-meta results-line">${periods}<span>共 ${rows.length} 件作品</span></div>
    ${summary ? `<p class="dir-summary">${e(summary)}</p>` : ''}
    ${rows.length ? `<div class="plaza-grid dir-grid">${rows.map(directoryCard).join('')}</div>` :
        `<div class="empty dir-empty"><span class="dir-empty-art">${planetAsset('pose-empty-search','','',true)}</span><h2>没有匹配的作品</h2><p>试试其他关键词，或清除当前筛选。</p>
          ${btn('reset', '清除搜索和筛选', '', '', 'secondary')}</div>`}
  </section>`;
};
