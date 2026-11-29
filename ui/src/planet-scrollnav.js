// Apply the route's layout before render restores its saved scroll position.
// Modal layers keep the underlying route geometry; native dialog supplies the
// focus trap and the dock also becomes inert for non-pointer navigation.
const planetRouteShell = (() => {
  const dock = root.querySelector('.dockarea');
  const roots = new Set(['home','discover','forum','mine']);
  let key = '';
  function sync() {
    const page = root.dataset.page;
    const nextKey = `${page}/${body.dataset.viewKey || ''}`;
    const primary = roots.has(page);
    if (key !== nextKey) {
      key = nextKey;
      delete root.dataset.feedDock;
      delete root.dataset.dockMotion;
    }
    root.dataset.routeShell = primary ? 'root' : page === 'login' ? 'login' : 'task';
    root.dataset.routeFooter = page === 'detail' ? 'action' : page === 'chat' ? 'chat' : primary ? 'dock' : 'none';
    const covered = !!root.querySelector('dialog[open]');
    dock.hidden = !primary;
    dock.inert = !primary || covered || root.dataset.feedDock === 'hidden';
    dock.setAttribute('aria-hidden', String(dock.inert));
    root.toggleAttribute('data-route-covered', covered);
  }
  new MutationObserver(sync).observe(root, {
    subtree:true, attributes:true, attributeFilter:['open','data-page','data-feed-dock']
  });
  return {sync};
})();

// Intent comes from the finger or wheel, never from momentum, scroll anchoring,
// or a route restoring scrollTop. The native scroller owns the entire gesture.
(() => {
  const app = document.getElementById('jz-pocket-062');
  const list = app.querySelector('main'), dock = app.querySelector('.dockarea');
  const feeds = new Set(['home','discover','forum']);
  const controls = '.planet-tabs,.dir-types,.dir-sort-row,.forum-tabs,.dockarea,dialog,input,textarea,select,[contenteditable=true],[role=slider],[role=tablist]';
  const hideDistance = 46, showDistance = 14, pause = 260;
  let finger = null, wheel = null, lastEnd = -Infinity, space = 80;
  let view = '', frame = 0, keyboardFocus = false;

  function hidden() { return app.dataset.feedDock === 'hidden'; }
  function show() { if (hidden()) delete app.dataset.feedDock; }
  function reset(restoreDock = true) {
    finger = wheel = null; lastEnd = -Infinity;
    cancelAnimationFrame(frame); frame = 0;
    delete app.dataset.dockMotion;
    if (restoreDock) show();
  }
  function eligible() {
    return app.dataset.routeShell === 'root' && feeds.has(app.dataset.page) && !app.classList.contains('panel-open') &&
      !app.querySelector('dialog[open]') && !dock.querySelector('[data-dragging=true]') &&
      !(keyboardFocus && dock.contains(document.activeElement));
  }
  function hasRoom() {
    // A feed can overflow with the dock visible yet fit as soon as it hides.
    // Its scrollTop then naturally clamps to zero. Keep the reading state until
    // the next deliberate gesture; don't oscillate or add an artificial spacer.
    return hidden() || list.scrollHeight-list.clientHeight > 16;
  }
  function control(target) {
    // A normal action, thumbnail or short headline can also begin a native pan.
    // The browser cancels its click as soon as the finger actually starts scrolling.
    return !!target.closest(controls);
  }
  function begin(now, fresh) {
    return {p:0, peak:0, low:0, origin:list.scrollTop, fresh, hiddenAtStart:hidden(), showed:false, time:now};
  }
  function intent(g, delta, now) {
    if (!delta) return;
    if (now - g.time >= pause) {
      // A finger can pause without lifting, then move again in either direction.
      g.fresh = true; g.hiddenAtStart = hidden(); g.p = g.peak = g.low = 0;
      g.origin = list.scrollTop;
    }
    g.time = now; g.p += delta;
    g.peak = Math.max(g.peak,g.p); g.low = Math.min(g.low,g.p);
  }
  function apply(g) {
    if (!g || g.showed || !eligible()) return;
    if (!hasRoom()) { show(); return; }
    if (hidden()) {
      if ((g.fresh && g.hiddenAtStart && Math.abs(g.p) >= showDistance) || g.peak-g.p >= showDistance) {
        app.dataset.dockMotion = '';
        show(); g.showed = true;
      }
    } else if (g.p-g.low >= hideDistance && list.scrollTop > 16 &&
               (g===wheel || list.scrollTop >= g.origin+8 || atEnd())) {
      // The legacy tab gesture focuses its button programmatically even on
      // touch. A qualifying pan hands focus back to the document before hiding.
      if (dock.contains(document.activeElement)) document.activeElement.blur();
      app.dataset.dockMotion = '';
      app.dataset.feedDock = 'hidden';
      g.fresh = false; g.hiddenAtStart = false; g.peak = g.p;
    }
  }
  function atEnd() { return list.scrollHeight - list.clientHeight - list.scrollTop <= 2; }
  function applyOnFrame() {
    if (!frame) frame = requestAnimationFrame(() => {
      frame = 0;
      const g = finger || wheel;
      if (g && performance.now()-g.time < 110) apply(g);
    });
  }
  const passive = {passive:true};
  app.addEventListener('pointerdown', () => { keyboardFocus = false; },passive);
  list.addEventListener('touchstart', e => {
    finger = wheel = null;
    if (e.touches.length !== 1 || !eligible() || control(e.target)) return;
    const t = e.touches[0], now = performance.now();
    finger = Object.assign(begin(now, now-lastEnd >= pause || atEnd()),
      {id:t.identifier,x:t.clientX,y:t.clientY,lastY:t.clientY,axis:''});
  },passive);
  function moveTouch(t) {
    const g = finger;
    if (!g || !t || t.identifier !== g.id || g.axis === 'x') return;
    const dx = Math.abs(t.clientX-g.x), dy = Math.abs(t.clientY-g.y);
    if (!g.axis) {
      if (dx > 7 && dx >= dy*1.18) { g.axis = 'x'; return; }
      if (dy < 7 || dy < dx*1.18) return;
      g.axis = 'y';
    }
    intent(g, g.lastY-t.clientY, performance.now()); g.lastY = t.clientY;
    apply(g); applyOnFrame();
  }
  list.addEventListener('touchmove', e => {
    if (e.touches.length !== 1) { finger = null; return; }
    moveTouch(e.touches[0]);
  },passive);
  list.addEventListener('touchend', e => {
    if (!finger) return;
    moveTouch(e.changedTouches[0]); lastEnd = performance.now(); finger = null;
  },passive);
  list.addEventListener('touchcancel', () => { finger = null; lastEnd = performance.now(); },passive);
  list.addEventListener('wheel', e => {
    if (e.ctrlKey || control(e.target) || Math.abs(e.deltaY) <= Math.abs(e.deltaX)*1.18) return;
    keyboardFocus=false;
    if (!eligible()) return;
    const now = performance.now();
    if (!wheel || now-wheel.time >= pause) wheel = begin(now,true);
    const scale = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? list.clientHeight : 1;
    intent(wheel,e.deltaY*scale,now); apply(wheel); applyOnFrame();
  },passive);
  list.addEventListener('scroll', applyOnFrame,passive);
  app.addEventListener('focusin', e => {
    if (e.target.closest('dialog')) return;
    if (dock.contains(e.target) || e.target.matches('input,textarea,select')) reset();
  });
  app.addEventListener('keydown', e => {
    keyboardFocus = true;
    if (['Tab','Escape','ArrowUp','ArrowDown','PageUp','PageDown','Home','End'].includes(e.key)) {
      reset(!app.querySelector('dialog[open]'));
    }
  },true);
  const sync = () => {
    const next = `${app.dataset.page}/${list.dataset.viewKey}`;
    if (next !== view) { view = next; reset(); }
    else if (!eligible()) reset(false);
    planetRouteShell.sync();
  };
  new MutationObserver(sync).observe(app,{attributes:true,attributeFilter:['data-page','class']});
  new MutationObserver(sync).observe(list,{attributes:true,attributeFilter:['data-view-key']});
  new ResizeObserver(() => {
    const measured = dock.offsetHeight;
    if (measured && measured !== space) space = measured;
    app.style.setProperty('--feed-dock-space',`${space}px`); sync();
  }).observe(dock, {box: 'border-box'});
  window.addEventListener('pageshow',reset,passive);

  // Some peer selectors rebuild the results and their buttons in the same click.
  // Preserve the tapped rail, including the horizontal offset of a scrolled chip.
  const rails = {
    'quick-type':'.dir-types', rank:'.dir-sort', period:'.dir-period',
    'forum-tab':'.forum-tabs', 'desk-mode':'.desk-tabs', 'forum-mode':'.topic-filter',
    'home-mode':'.planet-tabs'
  };
  let selection;
  list.addEventListener('click', event => {
    selection = null;
    const button = event.target.closest('button[data-act]');
    const selector = button && rails[button.dataset.act];
    const rail = selector && button.closest(selector);
    if (rail) selection = {selector, key:list.dataset.viewKey, top:rail.getBoundingClientRect().top,
      left:rail.scrollLeft, button, focused:button === document.activeElement};
  },true);
  window.addEventListener('click', () => {
    const saved = selection; selection = null;
    if (!saved || saved.key !== list.dataset.viewKey) return;
    const rail = list.querySelector(saved.selector);
    if (!rail) return;
    rail.scrollLeft = saved.left;
    if (saved.focused && !saved.button.isConnected) {
      rail.querySelector('button[aria-pressed=true]')?.focus({preventScroll:true});
    }
    const delta = rail.getBoundingClientRect().top - saved.top;
    if (Math.abs(delta) < 1) return;
    // A long panel replaced by an empty panel may clamp scrollTop. Give only
    // that panel the small missing distance needed to keep the rail in place.
    const shortfall = list.scrollTop + delta - (list.scrollHeight - list.clientHeight);
    const panel = rail.closest('.profile-shelf,.com-forum,.planet-directory,.planet-home');
    if (shortfall > 0 && panel) panel.style.minHeight = `${panel.offsetHeight + shortfall}px`;
    list.scrollTop += delta;
  });
})();
