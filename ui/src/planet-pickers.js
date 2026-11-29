/* Form disclosures and scrollable type filters use the same choices across routes. */
(() => {
  const field = '.choice-block[data-picker=field]';
  const railSelector = '.dir-types,.pr-facets .plaza-categories';
  const observed = new Set();
  let railBeforeClick = null;
  const headOf = group => group?.querySelector('.choice-head');
  const expanded = group => headOf(group)?.getAttribute('aria-expanded') === 'true';

  function foldOthers(target) {
    for (const group of body.querySelectorAll(field)) {
      if (expanded(group) && !group.contains(target)) setFold(group, false);
    }
  }
  function reflectSelect(select) {
    const group = select.closest(field);
    if (!group) return;
    const row = [...group.querySelectorAll('[role=radio]')].find(n => n.dataset.value === select.value);
    if (!row) return;
    group.querySelector('.choice-current').textContent = select.selectedOptions[0]?.text || '';
    for (const option of group.querySelectorAll('[role=radio]')) {
      option.setAttribute('aria-checked', String(option === row));
      option.tabIndex = option === row && !option.disabled ? 0 : -1;
    }
  }
  function closeField() {
    const group = [...body.querySelectorAll(field)].find(expanded);
    if (!group) return false;
    setFold(group, false);
    headOf(group).focus({preventScroll:true});
    return true;
  }
  // A native Android Back dismisses an open inline picker before leaving its form.
  const previousBack = hwBack;
  hwBack = () => {
    if (!filterPanel.open && !planetCompose.isOpen() && closeField()) { reflectNavigation(); return true; }
    return previousBack();
  };
  window.jianzBack = hwBack;

  function railEdges(rail) {
    const end = rail.scrollWidth - rail.clientWidth;
    const edge = `${rail.scrollLeft > 2 ? 'l' : ''}${end - rail.scrollLeft > 2 ? 'r' : ''}`;
    if (rail.dataset.pickerEdges !== edge) rail.dataset.pickerEdges = edge;
  }
  const sizeObserver = new ResizeObserver(items => items.forEach(({target}) => railEdges(target)));
  function findRails() {
    for (const old of observed) if (!old.isConnected) { sizeObserver.unobserve(old); observed.delete(old); }
    for (const rail of body.querySelectorAll(railSelector)) {
      if (!observed.has(rail)) { observed.add(rail); sizeObserver.observe(rail); }
      railEdges(rail);
    }
  }
  new MutationObserver(findRails).observe(body, {childList:true});
  body.addEventListener('scroll', event => {
    if (event.target.matches?.(railSelector)) railEdges(event.target);
  }, {capture:true, passive:true});

  function revealChip(rail, node) {
    const outer = rail.getBoundingClientRect(), inner = node.getBoundingClientRect();
    if (inner.left < outer.left + 9) rail.scrollLeft += inner.left - outer.left - 9;
    if (inner.right > outer.right - 9) rail.scrollLeft += inner.right - outer.right + 9;
    railEdges(rail);
  }
  body.addEventListener('click', event => {
    railBeforeClick = null;
    const chip = event.target.closest('[data-act=quick-type]');
    const rail = chip?.closest(railSelector);
    if (rail) railBeforeClick = {left:rail.scrollLeft, selector:rail.matches('.dir-types') ? '.dir-types' : '.pr-facets .plaza-categories', id:chip.dataset.id, route:body.dataset.viewKey};
  }, true);
  window.addEventListener('click', () => {
    const prev = railBeforeClick; railBeforeClick = null;
    if (!prev || body.dataset.viewKey !== prev.route) return;
    const rail = body.querySelector(prev.selector);
    const chip = rail && [...rail.children].find(n => n.dataset.id === prev.id);
    if (!chip) return;
    rail.scrollLeft = prev.left;
    revealChip(rail, chip);
  });
  // An outside tap must reach the intended field or submit button before the layout contracts.
  root.addEventListener('click', event => foldOthers(event.target));
  root.addEventListener('change', event => {
    if (event.target.matches(`${field}>select`)) reflectSelect(event.target);
  });
  root.addEventListener('reset', event => {
    const form = event.target;
    requestAnimationFrame(() => form.querySelectorAll(`${field}>select`).forEach(reflectSelect));
  });
  root.addEventListener('keydown', event => {
    const node = event.target, group = node.closest('.choice-block');
    if (event.key === 'Tab' && group?.matches(field)) {
      requestAnimationFrame(() => foldOthers(document.activeElement));
    }
    if (event.key === 'Escape' && group?.matches(field) && expanded(group)) {
      event.preventDefault(); event.stopImmediatePropagation(); closeField(); return;
    }
    if (group && node.matches('.choice-head') && ['ArrowDown','ArrowUp'].includes(event.key)) {
      event.preventDefault(); event.stopImmediatePropagation();
      if (!expanded(group)) operateChoice(node);
      const radio = group.querySelector('[role=radio][aria-checked=true]:not(:disabled)') ||
                    group.querySelector('[role=radio]:not(:disabled)');
      radio?.focus(); return;
    }
    const rail = node.closest(railSelector);
    if (!rail || !node.matches('button') || !['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    event.preventDefault();
    const items = [...rail.querySelectorAll('button:not(:disabled)')], i = items.indexOf(node);
    const index = event.key === 'Home' ? 0 : event.key === 'End' ? items.length-1 :
      Math.max(0, Math.min(items.length-1, i + (event.key === 'ArrowRight' ? 1 : -1)));
    items[index].focus({preventScroll:true}); revealChip(rail,items[index]);
  }, true);
})();
