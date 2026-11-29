// The same silhouettes are used at every drag position. Only the ink amount
// changes while tracking. On release, each icon gets its own short gesture.
dockGlyph = function (tab) {
  const glyphs = [
    `<path class="dock-glyph-body" d="M3.7 10.7c0-.7.3-1.3.85-1.75l5.98-4.9a2.32 2.32 0 0 1 2.94 0l5.98 4.9c.55.45.85 1.05.85 1.75v7.46a2.45 2.45 0 0 1-2.45 2.45H6.15a2.45 2.45 0 0 1-2.45-2.45z"/>
     <g class="glyph-door"><path d="M10 17.5v-5.2a.8.8 0 0 1 .8-.8h2.4a.8.8 0 0 1 .8.8v5.2z"/></g>`,
    `<circle class="dock-glyph-body" cx="12" cy="12" r="6.95"/>
     <g class="glyph-ring"><g transform="rotate(-29 12 12)"><path d="M5.55 9.55c-2.8.64-4.22 1.52-4.22 2.57 0 1.96 4.8 3.48 10.67 3.48s10.67-1.52 10.67-3.48c0-1.05-1.42-1.93-4.22-2.57"/></g></g>`,
    `<path class="dock-glyph-body" d="M8.7 4.2h6.6a5.8 5.8 0 0 1 5.8 5.8v2.45a5.8 5.8 0 0 1-5.8 5.8h-4.8l-4.87 2.7.56-4.11a5.7 5.7 0 0 1-3.09-5.04V10a5.7 5.7 0 0 1 5.6-5.8z"/>
     <g class="dock-glyph-eyes"><circle class="glyph-dot" cx="7.8" cy="11.2" r="1.02"/><circle class="glyph-dot" cx="12" cy="11.2" r="1.02"/><circle class="glyph-dot" cx="16.2" cy="11.2" r="1.02"/></g>`,
    `<circle class="dock-glyph-body" cx="12" cy="12" r="8.85"/>
     <g class="dock-glyph-eyes"><ellipse cx="9" cy="10" rx=".92" ry="1.08"/><ellipse class="glyph-wink" cx="15" cy="10" rx=".92" ry="1.08"/></g>
     <path class="dock-glyph-detail glyph-smile" d="M8.8 14.2a3.84 3.84 0 0 0 6.4 0"/>`
  ];
  return `<svg class="dock-glyph" width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${glyphs[tab]}</svg>`;
};

// A touch tap deliberately focuses its trigger for Back and dialog return.
// Some WebViews also paint that programmatic focus as a keyboard selection.
track.addEventListener('pointerdown', () => { track.dataset.pointerInput = ''; }, {passive: true});
root.addEventListener('keydown', () => { delete track.dataset.pointerInput; }, true);

const planetDockFeedback = (() => {
  const running = new Set();
  const rest = [1, 'none'];
  const gestures = {
    home: {duration: 325, parts: [
      ['svg', [.22, 'translateY(1px) scale(1.04,.92)'], [.57, 'translateY(-1.6px) scale(.98,1.035)'], rest],
      ['.glyph-door', [.27, 'scaleX(1)'], [.54, 'skewY(-13deg) scaleX(.30)'], [.68, 'skewY(-12deg) scaleX(.30)'], rest]
    ]},
    discover: {duration: 340, parts: [
      ['svg', [.25, 'translateY(1px) scale(1.09,.83)'], [.57, 'translateY(-3px) scale(.96,1.08)'], [.84, 'translateY(.3px) scale(1.02,.98)'], rest],
      ['.glyph-ring', [.22, 'rotate(-10deg) scaleY(.9)'], [.55, 'rotate(33deg) scaleY(1.14)'], [.81, 'rotate(-6deg)'], rest]
    ]},
    forum: {duration: 345, parts: [
      ['svg', [.22, 'rotate(-5deg) scale(.97)'], [.54, 'rotate(4deg) scale(1.035)'], rest],
      ['.glyph-dot:nth-child(1)', [.27, 'translateY(-2.8px)'], [.55, 'none'], rest],
      ['.glyph-dot:nth-child(2)', [.14, 'none'], [.43, 'translateY(-2.8px)'], [.73, 'none'], rest],
      ['.glyph-dot:nth-child(3)', [.30, 'none'], [.59, 'translateY(-2.8px)'], [.89, 'none'], rest]
    ]},
    mine: {duration: 340, parts: [
      ['svg', [.26, 'translateY(-1px) rotate(5deg)'], [.57, 'translateY(-.7px) rotate(7deg)'], rest],
      ['.glyph-wink', [.25, 'scale(1.55,.20)'], [.48, 'scale(1.55,.20)'], [.76, 'scale(.96,1.08)'], rest],
      ['.glyph-smile', [.38, 'translateY(.45px) scale(1.25,1.28)'], [.61, 'translateY(.45px) scale(1.25,1.28)'], rest]
    ]},
    publish: {duration: 235, parts: [
      ['svg', [.30, 'scale(.82) rotate(-9deg)'], [.64, 'scale(1.06) rotate(5deg)'], rest]
    ]}
  };

  function stop() {
    for (const animation of running) animation.cancel();
    running.clear();
  }

  function bounce(button) {
    const gesture = button && gestures[button.dataset.route || 'publish'];
    if (!gesture || motionPref.matches || document.hidden || !button.animate) {
      stop();
      return;
    }
    // Read each part before cancelling so a quick second tap starts at the
    // visible pose. Cancellation restores sleeping tabs to their resting ink.
    const tracks = gesture.parts.map(([selector, ...poses]) => {
      const part = button.querySelector(selector);
      const frames = [[0, getComputedStyle(part).transform], ...poses].map(([offset, transform]) => ({
        offset, transform, easing: 'cubic-bezier(.30,0,.24,1)'
      }));
      return {part, frames};
    });
    stop();
    for (const {part, frames} of tracks) {
      const animation = part.animate(frames, {duration: gesture.duration});
      running.add(animation);
      animation.onfinish = () => running.delete(animation);
    }
  }

  function touchTick(event) {
    if (!event.isTrusted || event.pointerType !== 'touch') return;
    // The Android host applies the user's system haptic preference.
    try { window.JianzWorkspace?.selectionTick?.(); } catch { /* The host can detach during navigation. */ }
  }

  track.addEventListener('click', event => {
    if (!event.isTrusted) return;
    const button = event.target.closest('.dockbtn');
    if (button) bounce(button);
  });
  // The router has already moved keyboard focus, including wrapped movement.
  document.addEventListener('keydown', event => {
    if (!event.isTrusted || !event.defaultPrevented || !track.contains(event.target) ||
        !['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    const button = document.activeElement;
    if (button?.matches('.dockbtn[aria-current=page]')) bounce(button);
  });
  motionPref.addEventListener('change', () => { if (motionPref.matches) stop(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  return {bounce, touchTick};
})();
