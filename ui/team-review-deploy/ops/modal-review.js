// Page Harness mounts one shadow host outside the app. Native showModal() makes
// that host inert. Keep the very same reviewer UI (and its draft/connection)
// inside the active dialog, in a separate viewport-sized coordinate system.
// On narrow screens, a dedicated review strip keeps the toolbar clear of the
// product's navigation, composer and form actions on every route.
(() => {
  'use strict';
  const hostSelector = 'page-harness-root[data-page-harness]';
  let host, home, following, owner = null;
  const order = [];
  const sheetMount = new MutationObserver(() => sync());

  function move(parent, node, before = null) {
    if (before?.parentNode !== parent) before = null;
    if (parent.moveBefore && node.isConnected && parent.isConnected) parent.moveBefore(node, before);
    else parent.insertBefore(node, before);
  }

  function sync() {
    if (!host) {
      host = document.querySelector(hostSelector);
      if (!host) return;
      home = host.parentNode;
      following = host.nextSibling;
      // This CSS belongs only to the review distribution. The clean product
      // bundle retains its full viewport and its original safe-area insets.
      const pageStyle = document.createElement('style');
      pageStyle.dataset.teamReviewLayout = '';
      pageStyle.textContent = `
        @media (max-width: 1000px) {
          html { --ph-review-space: calc(64px + env(safe-area-inset-top, 0px)); }
          /* Keep review clearance inside body: a root top margin collapses
             through body and creates a second, 64px document scroll range. */
          body:has(> #jz-pocket-062.planet-app) {
            box-sizing: border-box; padding-top: var(--ph-review-space);
          }
          #jz-pocket-062.planet-app {
            height: calc(100dvh - var(--ph-review-space));
            margin-top: 0;
          }
          #jz-pocket-062.planet-app > .app {
            height: 100%; padding-top: 0;
          }
          #jz-pocket-062.planet-app dialog,
          #jz-pocket-062.planet-app dialog .panel-form {
            max-height: calc(100dvh - var(--ph-review-space) - 8px);
          }
        }`;
      document.head.appendChild(pageStyle);
      const sheetStyle = document.createElement('style');
      sheetStyle.textContent = `
        /* Numbers are review controls, so expose them only while viewing
           feedback. Visibility also removes them from keyboard navigation.
           Picking takes precedence so old pins cannot steal a new target. */
        .layer > .rv-pins { visibility: hidden; pointer-events: none; }
        .ph:has(.rv-list:not([hidden]), .rv-pop:not([hidden])):not(:has(.bar button[data-act="pick"].on)) .rv-pins {
          visibility: visible; pointer-events: auto;
        }
        @media (max-width: 1000px) {
          .dock {
            top: calc(6px + env(safe-area-inset-top, 0px)); bottom: auto;
            right: max(8px, env(safe-area-inset-right, 0px));
            pointer-events: none;
          }
          .dock > .who { display: none; }
          .bar { pointer-events: auto; padding: 3px; box-shadow: 0 2px 9px #1c355412; }
          .bar button { height: 44px; min-height: 44px; }
          .rv-list {
            top: calc(64px + env(safe-area-inset-top, 0px)); bottom: auto;
            max-height: min(60dvh, calc(100dvh - 80px - env(safe-area-inset-top, 0px)));
          }
        }`;
      host.shadowRoot.appendChild(sheetStyle);
      // Key events from a review control must not also trigger app shortcuts
      // or dismiss the sheet below the comment editor.
      host.addEventListener('keydown', event => {
        if (!owner) return;
        if (event.key === 'Escape') event.preventDefault();
        event.stopPropagation();
      });
    }
    const active = order.filter(d => d.isConnected && d.matches(':modal')).at(-1)
      || [...document.querySelectorAll('dialog:modal')].at(-1);
    if (active && (owner !== active || host.parentNode !== active)) {
      if (host.matches(':popover-open')) host.hidePopover();
      owner = active;
      sheetMount.disconnect();
      sheetMount.observe(active.parentNode, {childList: true});
      move(active, host);
      host.setAttribute('popover', 'manual');
      host.style.overflow = 'visible';
    } else if (!active && owner) {
      sheetMount.disconnect();
      if (host.matches(':popover-open')) host.hidePopover();
      host.removeAttribute('popover');
      host.style.removeProperty('overflow');
      move(home, host, following);
      owner = null;
    }
    if (active && !host.matches(':popover-open')) host.showPopover();
  }

  if (!('showPopover' in HTMLElement.prototype)) return;
  const changes = new MutationObserver(records => {
    for (const {type, target} of records) {
      if (type !== 'attributes' || target.localName !== 'dialog') continue;
      const at = order.indexOf(target);
      if (at !== -1) order.splice(at, 1);
      if (target.matches(':modal')) order.push(target);
    }
    sync();
  });
  changes.observe(document.documentElement, {subtree: true, attributes: true, attributeFilter: ['open']});
  // Harness inserts its host directly under <html>; the app registers dialogs
  // before or after that. No need to observe every card/animation DOM change.
  const mounts = new MutationObserver(sync);
  mounts.observe(document.documentElement, {childList: true});
  sync();
})();
