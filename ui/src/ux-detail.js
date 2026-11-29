/* Task pages keep existing work, sharing and form handlers. This layer only
   changes their presentation, after planet-reading/planet-account load. */
const uxReadingDetail = detail;
detail = function uxWorkDetail(work) {
  const template = document.createElement('template');
  template.innerHTML = uxReadingDetail(work);
  const page = template.content.querySelector('.pr-detail');
  if (!page) return template.innerHTML;
  page.classList.add('ux-detail');
  page.querySelector('.pr-detail-hero > .pr-mascot')?.remove();

  const tools = page.querySelector('.pr-actions');
  if (tools) {
    tools.classList.add('ux-work-tools');
    tools.setAttribute('role', 'group');
    tools.setAttribute('aria-label', '作品操作');
    const more = document.createElement('details');
    more.className = 'ux-work-more';
    more.innerHTML = `<summary><svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg><span>更多</span></summary><div class="ux-work-more-actions" role="group" aria-label="更多作品操作"></div>`;
    const menu = more.querySelector('.ux-work-more-actions');
    for (const button of [...tools.querySelectorAll('button')]) {
      if (!['save-work', 'like'].includes(button.dataset.act)) menu.append(button);
    }
    if (menu.children.length) tools.append(more);
    const stats = page.querySelector('.pr-stats');
    if (stats) stats.after(tools);
  }

  const jumps = page.querySelector('.pr-jumps');
  if (jumps) {
    jumps.classList.add('ux-detail-sections');
    jumps.setAttribute('aria-label', '跳到作品内容');
    const labels = {'pr-dossier':'试用档案', 'pr-releases':'版本', 'pr-feedback':'反馈', 'pr-comments':'评论'};
    for (const button of jumps.querySelectorAll('button')) {
      const fullLabel = button.querySelector('span')?.textContent || '';
      button.setAttribute('aria-label', `跳到${fullLabel}`);
      button.querySelector('span').textContent = labels[button.dataset.readingJump] || fullLabel;
      button.querySelectorAll('svg').forEach(svg => svg.remove());
    }
  }
  return template.innerHTML;
};

function uxCloseWorkMore(restoreFocus = false) {
  const open = body.querySelector('.ux-work-more[open]');
  if (!open) return false;
  open.open = false;
  if (restoreFocus) open.querySelector('summary')?.focus({preventScroll:true});
  return true;
}
body.addEventListener('click', event => {
  const action = event.target.closest('.ux-work-more-actions button');
  if (action && action.dataset.act !== 'copy') uxCloseWorkMore();
});
document.addEventListener('pointerdown', event => {
  if (!event.target.closest('.ux-work-more')) uxCloseWorkMore();
}, {passive:true});
root.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !body.querySelector('.ux-work-more[open]')) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  uxCloseWorkMore(true);
}, {capture:true});

/* Restore an ordinary page heading on task pages. The old review h1 was
   visually hidden because its large illustrated stage repeated the title. */
const uxReviewPage = reviewPage;
reviewPage = function uxReview(work) {
  const template = document.createElement('template');
  template.innerHTML = uxReviewPage(work);
  const page = template.content.querySelector('.pr-review');
  page?.querySelector('.pr-stage')?.remove();
  return template.innerHTML;
};
