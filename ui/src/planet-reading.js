/* Reading, retrieval and trials share the same works, versions and input drafts as the directory. */
function readingHeader(label, action = '') {
  return `<header class="pr-nav">${ib('back', '返回', 'back', '', 'mainback')}
    <h1>${e(label)}</h1><div>${action}</div></header>`;
}

function readingMascot(key = 'reader') {
  return `<span class="pr-mascot" aria-hidden="true">${planetAsset(key, '', '', true)}</span>`;
}

function readingStage(title, subtitle, key = 'reader') {
  return `<div class="pr-stage"><div><h2>${e(title)}</h2>${subtitle ? `<p>${e(subtitle)}</p>` : ''}</div>${readingMascot(key)}</div>`;
}

function readingWorkContext(p, version = versionOf(p)) {
  return `<div class="pr-context"><span class="pr-thumb">${cover(p, true)}</span>
    <span><strong>${e(p.title)}</strong><small><span class="pr-tag">v${e(version)}</span>${e(p.type)}</small></span></div>`;
}

function readingMetric(icon, label, value, unit = '') {
  return `<div><dt>${ic(icon, 15)}${e(label)}</dt><dd>${e(value)}${unit ? `<small> ${e(unit)}</small>` : ''}</dd></div>`;
}

function readingJump(id, title, icon) {
  return `<button type="button" data-reading-jump="${e(id)}">${ic(icon, 18)}<span>${e(title)}</span>${ic('chevron', 14)}</button>`;
}

body.addEventListener('click', event => {
  const target = event.target.closest('[data-reading-jump]');
  if (!target) return;
  const heading = document.getElementById(target.dataset.readingJump);
  if (!heading || !body.contains(heading)) return;
  heading.focus({preventScroll: true});
  heading.scrollIntoView({block: 'start', behavior: motionPref.matches ? 'instant' : 'smooth'});
});

function readingTimeline(items, renderItem) {
  return `<ol class="pr-timeline">${items.map(item => `<li>${renderItem(item)}</li>`).join('')}</ol>`;
}

function readingFacts(entries) {
  return `<dl class="pr-facts fact-grid">${entries.map(([label, value]) =>
    `<div><dt>${e(label)}</dt><dd>${e(value || '作者尚未填写')}</dd></div>`).join('')}</dl>`;
}

function readingVerdict(kind) {
  const problem = kind === '发现问题' || kind === '复测仍有问题';
  return `<strong class="pr-verdict ${problem ? 'pr-issue' : ''}">${ic(problem ? 'note' : 'seal',13)}${e(kind)}</strong>`;
}

workDossier = function readingDossier(p) {
  const releases = p.releases?.length ? p.releases : [{version: versionOf(p), date: p.date, change: p.change || '首次登记'}];
  const feedback = evidenceFor(p.id);
  return `<section class="dossier pr-card"><header><h3 id="pr-dossier" tabindex="-1">${ic('file', 19)}试用档案</h3>
      <span class="pr-tag">v${e(versionOf(p))}</span></header>
    ${readingFacts([['体验方式',p.url?'链接体验':'样例演示'],['用途',p.task],['输入样例',p.sample],['预期输出',p.expected],['模型与来源',p.source],['复用许可',p.license],['已知限制',p.limits]].filter(([,value])=>value))}</section>
    <section class="dossier pr-card"><header><h3 id="pr-releases" tabindex="-1">${ic('book', 19)}版本记录</h3>
      ${btn('candidate', candidates.has(p.id) ? '查看指导记录' : '加入候选夹', 'folder', p.id, 'pr-inline')}</header>
      ${readingTimeline(releases, rev => `<div class="revision"><b>v${e(rev.version)}</b><time>${e(rev.date)}</time><p>${e(rev.change)}</p></div>`)}</section>
    <section class="dossier pr-card"><header><h3 id="pr-feedback" tabindex="-1">${ic('chat', 19)}试用反馈 <small>${feedback.length}</small></h3>
      ${btn('feedback', '提交反馈', 'note', p.id, 'pr-inline')}</header>
    ${feedback.length ? readingTimeline(feedback, item => `<details class="evidence"><summary><span class="pr-tag">v${e(item.version)}</span>
      ${readingVerdict(item.kind)}<span class="pr-byline">${e(getA(item.author || 'me').name)} · ${e(localDate(item.time))}</span></summary>
      ${readingFacts([['输入或步骤',item.input],['实际结果',item.actual],['预期行为',item.expected]])}</details>`) : '<p class="pr-muted">还没有试用反馈。</p>'}</section>`;
};

detail = function readingDetail(p) {
  const author = getA(p.author);
  const stats = usage(p, 7);
  const comments = [...(mineReviews[p.id] ? [mineReviews[p.id]] : []), ...(reviews[p.id] || [])];
  const usersText = stats.users >= 10000 ? `${Number((stats.users / 10000).toFixed(1))}万` : stats.users.toLocaleString('zh-CN');
  const ratingVal = mean(p);
  const hasRating = ratingVal && ratingVal !== '暂无评分';
  const deliveryLabel = p.delivery === 'android' ? '安卓应用' : p.url ? '网页直达' : '在线样例';
  const secondStat = stats.repeat > 0
    ? readingMetric('book', '跨日复用', stats.repeat, '人')
    : `<div class="pr-stat"><dt>当前版本</dt><dd>v${e(versionOf(p))}</dd></div>`;
  const thirdStat = hasRating
    ? readingMetric('star', '作品评分', ratingVal.replace(' 分', ''), '分')
    : `<div class="pr-stat"><dt>体验方式</dt><dd>${e(deliveryLabel)}</dd></div>`;
  const ioPreview = (p.sample || p.expected) ? `<div class="ux-io-preview">
    ${p.sample ? `<div class="ux-io-row"><span class="ux-io-tag">输入示例</span><p>${e(p.sample)}</p></div>` : ''}
    ${p.expected ? `<div class="ux-io-row is-out"><span class="ux-io-tag">输出效果</span><p>${e(p.expected)}</p></div>` : ''}
  </div>` : '';
  return `<div class="pr-page pr-detail">
    ${readingHeader('作品详情', `<button type="button" id="pr-share-work" class="pr-share-trigger" data-work-share="${e(p.id)}" aria-label="分享作品" aria-haspopup="dialog" aria-expanded="false"><svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 5.5 19.5 12 13 18.5V14c-4.4 0-7.3 1.8-9 4 0-6.1 3.7-9 9-9z"/></svg></button>`)}
    <div class="pr-detail-hero"><div class="pr-detail-cover">${cover(p, true)}</div>${readingMascot('reader')}
      <section class="detailtitle pr-card"><small class="pr-meta"><span class="ux-type-badge">${e(p.type)}</span><time>${e(p.date.replaceAll('-', '.'))}</time></small>
        <h2>${e(p.title)}</h2><p>${e(p.short)}</p>
        <div class="pr-author">${planetAvatar(p.author, 25)}<strong>${e(author.name)}</strong>${badge(p.author)}<span>${e(p.college)}</span></div>
      </section></div>
    <dl class="stats pr-stats pr-card"><div class="pr-stat"><dt>近 7 天试用</dt><dd>${e(usersText)}<small>人</small></dd></div>${secondStat}${thirdStat}</dl>
    <section class="ux-trio" aria-label="快速了解作品">
      <div class="ux-trio-item">${planetIcon3d('what', 30)}<strong>是什么</strong><span>${e(p.type)} · v${e(versionOf(p))}</span></div>
      <div class="ux-trio-item">${planetIcon3d('who', 30)}<strong>适用场景</strong><span>${e(p.task || p.college)}</span></div>
      <div class="ux-trio-item">${planetIcon3d('gain', 30)}<strong>怎么用</strong><span>${e(deliveryLabel)}</span></div>
    </section>
    <section class="pr-card"><header><h3>作品介绍</h3></header><p class="pr-copy">${e(p.desc)}</p>${ioPreview}</section>
    <div class="detail-tools pr-actions">${saveButton(p)}${likeButton(p.id)}${copyButton('brief', '复制简介', p.id)}${btn('quote', '引用到论坛', 'forum', p.id, 'secondary')}
      ${p.author === 'me' ? btn('edit-work', '编辑作品', 'edit', p.id, 'secondary') : ''}</div>
    <nav class="pr-card pr-jumps" aria-label="作品内容">${readingJump('pr-dossier','试用档案','file')}${readingJump('pr-releases','版本记录','book')}${readingJump('pr-feedback','试用反馈','chat')}${readingJump('pr-comments','评分与评论','star')}</nav>
    ${workDossier(p)}
    <section class="pr-card"><header><h3 id="pr-comments" tabindex="-1">评分与评论</h3>${btn('review','写评价','note',p.id,'pr-inline')}</header>
    ${comments.length ? comments.map(c => `<article class="comment pr-comment"><div>${planetAvatar(c.id, 24)}<strong>${e(getA(c.id).name)}</strong>
      <span>${ic('star', 14)}${e(c.n)} / 5</span></div><p>${e(c.text)}</p></article>`).join('') : '<p class="pr-muted">还没有文字评价。</p>'}</section></div>`;
};

function readingSearchHistory() {
  const token = term => `<span class="history-token">${btn('search-term',term,'',term,'term')}${ib('forget-term','删除搜索 '+term,'close',term)}</span>`;
  return `<section class="search-group pr-card"><header><h2>历史搜索</h2>${searchHistory.length ? btn('forget-all','清空','','','pr-inline') : ''}</header>
    ${searchHistory.length ? `<div class="term-list">${searchHistory.map(token).join('')}</div>` : `<div class="pr-history-empty">${planetIcon('clock', 18)}<span>暂无搜索记录</span></div>`}</section>
    <section class="search-group pr-popular"><header><h2>试试这些</h2></header><div class="hot-terms">
    ${popularQueries.map(term => `<button type="button" data-act="search-term" data-id="${e(term)}"><span>${e(term)}</span>${ic('arrow',18)}</button>`).join('')}</div></section>`;
}

function readingNoMatches() {
  return `<section class="search-group search-results empty pr-empty"><div class="pr-empty-art">${readingMascot('lookup')}</div>
    <h2 tabindex="-1" data-search-outcome>没有找到匹配的作品</h2><p>试试作品名称、作者或更简短的关键词。</p>
    <div class="ux-empty-actions">${btn('reset-search', '修改关键词', 'search', '', 'pr-primary')}
      ${[curr().college,curr().type,curr().task].some(Boolean) ? btn('clear-search-filters','清除筛选','','','secondary') : ''}</div></section>`;
}

function readingHighlight(text, query) {
  const at = query ? text.toLowerCase().indexOf(query.toLowerCase()) : -1;
  if (at < 0) return e(text);
  return `${e(text.slice(0,at))}<mark>${e(text.slice(at,at+query.length))}</mark>${e(text.slice(at+query.length))}`;
}
function readingMatch(p, query) {
  const author=getA(p.author),metric=usage(p,7);
  const count=metric.users>=10000?Number((metric.users/10000).toFixed(1))+'万':metric.users.toLocaleString('zh-CN');
  return `<button type="button" data-act="open" data-id="${e(p.id)}" class="projectrow pr-match" aria-label="查看作品：${e(p.title)}，${e(author.name)}">
    <span class="pr-match-art">${cover(p)}</span>
    <span class="pr-match-copy"><strong class="name">${readingHighlight(p.title,query)}</strong>
      <span class="ux-result-summary">${readingHighlight(p.short,query)}</span>
      <span class="pr-match-author">${planetAvatar(p.author,18)}<span>${readingHighlight(author.name,query)}</span><span class="pr-tag">${e(p.type)}</span></span>
      <span class="ux-result-meta">${e(count)} 人试用<span>·</span>${e(p.college)}</span></span></button>`;
}

searchPage = function readingSearch() {
  const r = curr();
  const facets = [r.college, r.type, r.task].filter(Boolean);
  const resultsPage = r.page === 'search-results';
  const form = `<form class="searchform pr-search-form" data-form="search" role="search" aria-label="作品搜索">
    <span class="pr-search-symbol" aria-hidden="true">${ic('search', 19)}</span>
    <input type="search" name="q" aria-label="搜索作品" enterkeyhint="search" autocomplete="off" maxlength="100" value="${e(r.draft || '')}" placeholder="作品名、作者或一句需求">
    <button type="button" class="pr-search-clear" data-act="clear-query" aria-label="清除搜索词" ${r.draft ? '' : 'hidden'}>${ic('close', 14)}</button>
    </form>`;
  const inputHeader = `<header class="ux-search-header">${ib('back','返回','back','','mainback')}<h1 class="visually">搜索作品</h1>${form}<button class="ux-search-submit" type="submit" form="ux-search-input">搜索</button></header>`;
  const resultHeader = `<header class="ux-search-header">${ib('back','返回','back','','mainback')}<h1 class="visually">搜索结果</h1>
    <button class="ux-search-query" type="button" data-act="edit-search" aria-label="修改关键词：${e(r.q)}">${ic('search',19)}<span>${e(r.q)}</span>${ic('edit',16)}</button></header>`;
  const categoryChoices = [['', '全部'], ...types.map(type => [type, type])];
  if (!resultsPage) return `<div class="pr-page pr-search ux-search-input">${inputHeader.replace('class="searchform pr-search-form"','id="ux-search-input" class="searchform pr-search-form"')}
    ${facets.length ? `<p class="ux-search-scope">搜索范围：${e(facets.join(' · '))}</p>` : ''}${readingSearchHistory()}</div>`;
  const rows=collection(r.q,r);
  if (r.sort==='new') rows.sort((a,b)=>b.date.localeCompare(a.date)||b.id.localeCompare(a.id));
  else if (r.sort==='hot') rows.sort((a,b)=>usage(b,7).users-usage(a,7).users);
  else rows.sort((a,b)=>relevance(b,r.q)-relevance(a,r.q)||b.heat-a.heat);
  const results=rows.length ? `<section class="search-group search-results pr-matches"><header><h2 tabindex="-1" data-search-outcome aria-label="找到 ${rows.length} 件作品">找到 ${rows.length} 件作品</h2><small>与“${e(r.q)}”相关</small></header>
    <div class="ux-results-list">${rows.map(p=>readingMatch(p,r.q)).join('')}</div></section>` : readingNoMatches();
  replyFresh = false;
  return `<div class="pr-page pr-search ux-search-results has-results">${resultHeader}
    <div class="search-facets pr-facets"><div class="plaza-categories" role="group" aria-label="作品类型">${chips(categoryChoices,r.type,'quick-type','category-pill')}</div></div>
    <div class="ux-results-controls"><div role="group" aria-label="搜索结果排序">${chips([['relevance','相关'],['new','最新'],['hot','人气']],r.sort||'relevance','search-sort','ux-sort-button')}</div>
      <button class="filterbtn" type="button" data-act="filters" aria-haspopup="dialog">${ic('filter',16)}筛选${facets.length ? ` · ${facets.length}` : ''}</button></div>
    ${facets.length ? `<div class="ux-search-conditions"><p class="filter-summary">${e(facets.join(' · '))}</p>${btn('clear-search-filters','清除','','','ux-clear-conditions')}</div>` : ''}${results}</div>`;
};

function readingFormLabel(name, label, value, limit, required = false) {
  return `<label class="field pr-field"><span>${e(label)}</span><textarea name="${e(name)}" maxlength="${limit}" ${required ? 'required' : ''}>${e(value || '')}</textarea></label>`;
}

reviewPage = function readingReview(p) {
  const draft = formDrafts.get(routeKey());
  const comment = draft?.text ?? mineReviews[p.id]?.text ?? '';
  if (draft?.score) rating = Number(draft.score);
  return `<div class="pr-page pr-form-page pr-review">${readingHeader('评价作品')}${readingStage('评价作品','','scribe')}${readingWorkContext(p)}
    <form data-form="review" class="stack pr-form"><fieldset class="pr-card pr-rating-card"><legend>你的评分</legend>
    <input type="hidden" name="score" value="${rating}">
    <div class="rating" role="group" aria-label="选择评分">${[1,2,3,4,5].map(n => `<button type="button" data-act="rate" data-id="${n}" aria-label="${n} 分" aria-pressed="${rating === n}">
      <svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" fill="${n <= rating ? 'currentColor' : 'none'}"><path d="${glyph.star}"/></svg></button>`).join('')}</div></fieldset>
    <div class="pr-card pr-text-card">${readingFormLabel('text','评论',comment,500,true)}<small class="pr-counter" aria-hidden="true">${comment.length} / 500</small></div>
    <p class="formerror" role="alert"></p><button type="submit" class="primary pr-primary">发布评价</button></form></div>`;
};

body.addEventListener('click', event => {
  const star = event.target.closest('[data-act="rate"]');
  if (!star) return;
  const score = star.form.elements.namedItem('score');
  score.value = star.dataset.id;
  score.dispatchEvent(new Event('input', {bubbles:true}));
});

body.addEventListener('input', event => {
  if (event.target.form?.dataset.form !== 'review' || event.target.name !== 'text') return;
  event.target.form.querySelector('.pr-counter').textContent = `${event.target.value.length} / ${event.target.maxLength}`;
});

feedbackPage = function readingFeedback(p) {
  const draft = curr();
  return `<div class="pr-page pr-form-page pr-feedback">${readingHeader('提交试用反馈')}
    <div class="pr-feedback-title">${readingWorkContext(p, draft.version)}${readingMascot('scribe')}</div>
    <form class="stack pr-form" data-form="feedback"><label class="field">试用结论<select name="kind">${selectOpts(['试用成功','发现问题','复测通过','复测仍有问题'],'试用成功')}</select></label>
    ${readingFormLabel('input','输入或复现步骤',draft.run?.input || draft.sample,500,true)}
    ${readingFormLabel('actual','实际结果',draft.run?.output,500,true)}
    ${readingFormLabel('expected','预期行为',draft.expected,400)}
    <p class="formerror" role="alert"></p><button class="primary pr-primary" type="submit">保存版本反馈</button></form></div>`;
};

function readingExternalExperience(p) {
  const android = p.delivery === 'android';
  const url = safeWorkUrl(p.url);
  return `<div class="pr-page pr-trial pr-external">${readingHeader(android ? '安卓下载' : '在线体验')}
    ${android ? `<div class="pr-android-stage">${readingWorkContext(p)}<div class="pr-android-cover">${cover(p, true)}${readingMascot()}</div></div>` :
      `${readingStage('在线体验', '')}${readingWorkContext(p)}`}
    <section class="pr-card"><header><h3>${ic('link',18)}${p.url ? '作者填写的地址' : '作者下载地址（示意）'}</h3></header>
      <p class="demoout">${e(p.url || '/releases/huisheng/android-preview.apk')}</p>
      ${p.url ? copyButton('url','复制地址',p.id) : ''}
      ${url ? `<a class="primary external-work pr-primary" data-trial="${e(p.id)}" href="${e(url)}" target="_blank" rel="noopener noreferrer">${ic('exit',16)}在浏览器打开</a>`
        : '<p class="pr-muted">这是示例地址，暂不提供应用下载。</p>'}</section>
    ${btn('feedback','提交试用反馈','note',p.id,'pr-primary')}</div>`;
}

function readingTrialResult(p, run) {
  const output = run.output.split('\n').map(line => `<span>${e(line)}</span>`).join('');
  return `<section class="pr-card pr-output" aria-label="样例输出">
    <div class="demoout" role="status">${output}</div><div class="pr-action-pair">${copyButton('result','复制结果',p.id)}${btn('feedback','提交试用反馈','chat',p.id,'pr-primary')}</div></section>`;
}

experience = function readingExperience(p) {
  if (p.delivery === 'android' || p.url) return readingExternalExperience(p);
  if (p.author === 'me' || !samples[p.id]) {
    return `<div class="pr-page pr-trial pr-sample">${readingHeader('样例演示')}
      ${readingStage(p.title, `作者提供的样例 · v${versionOf(p)}`)}
      <section class="pr-card"><header><h3>${ic('file',18)}输入样例</h3></header><p class="demoout">${e(p.sample || '作者尚未填写')}</p></section>
      <section class="pr-card"><header><h3>${ic('book',18)}预期输出</h3></header><p class="demoout">${e(p.expected || '作者尚未填写')}</p></section>
      ${btn('feedback','提交试用反馈','send',p.id,'pr-primary')}</div>`;
  }
  const run = curr().run?.version === versionOf(p) ? curr().run : null;
  const [label, sample] = samples[p.id];
  return `<div class="pr-page pr-trial ${run ? 'pr-result' : 'pr-input'}">${readingHeader('在线体验')}${readingStage(run ? '体验结果' : p.title, run ? `${p.title} · v${versionOf(p)}` : '作者入口 · 本地样例',run ? 'reader' : 'scribe')}
    ${run ? readingTrialResult(p,run) : ''}
    <form data-form="trial" class="stack pr-form pr-notebook">${readingFormLabel('sample', label, run?.input || p.sample || sample, 400, true)}
    <button type="submit" class="secondary pr-primary">${ic('forward',16)}${p.id === 'poster' ? '预览版式' : '运行样例'}</button></form></div>`;
};

planetAlternativeFeed = function readingHomeFeed() {
  const latest = homeMode === 'new';
  const rows = rankedWorks(homeCollection(), latest ? 'new' : homeRank, homeDays);
  const mode = [['hot','人气'],['rise','上升'],['new','新作']];
  const periods = [['7','7 天'], ['30','30 天']];
  const sortLabel = {hot:'按有效试用人数', rise:'按试用人数增量', new:'按发布日期'};
  return `<section class="planet-alt-feed pr-feed ${latest ? 'pr-latest' : 'pr-board'}">
    <header><h2>${latest ? '' : planetIcon('rank',20)}${latest ? '最新校园作品' : '校园试用排行榜'}</h2>
      <small>${latest ? '按发布时间' : '本机示例 · ' + sortLabel[homeRank]}</small></header>
    ${latest ? '' : `<div class="planet-rank-tools"><div role="group" aria-label="榜单排序">${chips(mode,homeRank,'home-rank')}</div>
      ${homeRank === 'new' ? '' : `<div role="group" aria-label="统计周期">${chips(periods,String(homeDays),'home-days')}</div>`}</div>`}
    <div class="${latest ? 'release-feed' : 'board-list'} pr-feed-rows">${rows.map((p, index) => {
      const metric = usage(p,homeDays);
      const value = latest || homeRank === 'new' ? p.date.slice(5) :
        homeRank === 'rise' ? `${metric.growth > 0 ? '+' : ''}${metric.growth} 人` : `${metric.users} 人`;
      return `<div class="${latest ? 'release-line' : 'pr-rank-line'}">${listRow(p,latest ? 0 : index+1,value,latest ? p.short : p.type+' · '+getA(p.author).name)}</div>`;
    }).join('')}</div></section>`;
};
