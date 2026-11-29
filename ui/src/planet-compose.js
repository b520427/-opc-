const planetCompose = (() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'planet-compose-sheet';
  dialog.setAttribute('aria-labelledby', 'planet-compose-title');
  dialog.innerHTML = `
    <header class="planet-compose-head">
      <h2 id="planet-compose-title" tabindex="-1" autofocus>发布</h2>
      <button type="button" class="planet-compose-cancel" aria-label="关闭发布菜单">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><path d="m6 6 12 12M18 6 6 18"/></svg>
      </button>
    </header>
    <div class="planet-compose-choices">
      <button type="button" data-compose-route="publish">
        ${planetAsset('compose-work', '', 'planet-compose-art', true)}
        <strong>发布作品</strong>${ic('chevron', 12)}
      </button>
      <button type="button" data-compose-route="newpost">
        ${planetAsset('compose-article', '', 'planet-compose-art', true)}
        <strong>写文章</strong>${ic('chevron', 12)}
      </button>
    </div>`;
  root.append(dialog);

  const head = dialog.querySelector('.planet-compose-head');
  const title = head.querySelector('h2');
  const choices = dialog.querySelectorAll('[data-compose-route]');
  const cancel = dialog.querySelector('.planet-compose-cancel');
  let trigger = null;
  let pressedBackdrop = false;
  let drag = null;

  function show(button) {
    if (dialog.open) return;
    trigger = button;
    trigger.setAttribute('aria-expanded', 'true');
    dialog.showModal();
    root.classList.add('compose-open');
    title.focus({preventScroll: true});
    reflectNavigation();
  }

  function close(route) {
    if (!dialog.open) return false;
    dialog.close();
    root.classList.remove('compose-open');
    pressedBackdrop = false;
    releaseDrag();
    // Closing the modal removes its native focus trap immediately, but the
    // route observer clears the dock's inert state in the next microtask.
    // Release that state now so returning focus to this trigger can succeed.
    planetRouteShell.sync();
    if (trigger) {
      trigger.setAttribute('aria-expanded', 'false');
      // go() remembers this button so Back from either editor can return to it.
      if (trigger.isConnected) trigger.focus({preventScroll: true});
      trigger = null;
    }
    // Render the destination before updating the shared browser-history marker.
    if (route) go(route);
    reflectNavigation();
    return true;
  }

  function dismiss() { return close(); }
  function outside(event) {
    if (event.target !== dialog) return false;
    const box = dialog.getBoundingClientRect();
    return event.clientX < box.left || event.clientX >= box.right ||
      event.clientY < box.top || event.clientY >= box.bottom;
  }

  for (const choice of choices) {
    choice.addEventListener('click', () => close(choice.dataset.composeRoute));
  }
  cancel.addEventListener('click', dismiss);
  // The dock already activates a completed tap on pointerup. Suppress its
  // subsequent compatibility mouse events before they can hit the new sheet.
  track.addEventListener('touchend', event => {
    if (dialog.open && trigger?.contains(event.target) && event.cancelable) event.preventDefault();
  }, {passive: false});
  dialog.addEventListener('pointerdown', event => {
    pressedBackdrop = event.isPrimary && event.button === 0 && outside(event);
  });
  dialog.addEventListener('pointercancel', () => { pressedBackdrop = false; });
  dialog.addEventListener('click', event => {
    if (pressedBackdrop && outside(event)) dismiss();
    pressedBackdrop = false;
  });
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    dismiss();
  });
  function releaseDrag() {
    const pointer = drag?.id;
    drag = null;
    if (pointer !== undefined && head.hasPointerCapture(pointer)) head.releasePointerCapture(pointer);
    dialog.classList.remove('compose-dragging');
    dialog.style.removeProperty('--compose-drag-y');
  }
  function updateDrag(event) {
    if (event.pointerId !== drag?.id) return false;
    const dy = event.clientY - drag.y, dx = event.clientX - drag.x;
    if (!drag.axis && Math.max(Math.abs(dx), Math.abs(dy)) >= 5) {
      drag.axis = Math.abs(dy) > Math.abs(dx) ? 'vertical' : 'horizontal';
    }
    if (drag.axis !== 'vertical') return false;
    if (!motionPref.matches) {
      const room = Math.max(1, drag.limit - drag.offset);
      // Starts at finger speed, tapering continuously toward the travel limit.
      const travel = dy < 0 ? dy : room * (1 - Math.exp(-dy / room));
      dialog.style.setProperty('--compose-drag-y', `${Math.max(0, drag.offset + travel)}px`);
    }
    return dy >= drag.threshold;
  }
  head.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0 || cancel.contains(event.target)) return;
    const transform = getComputedStyle(dialog).transform;
    const offset = transform === 'none' ? 0 : new DOMMatrixReadOnly(transform).m42;
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY, axis:'', offset,
      limit:Math.min(96, dialog.offsetHeight * .46), threshold:Math.max(48, Math.min(72, dialog.offsetHeight * .35))};
    dialog.classList.add('compose-dragging');
    dialog.style.setProperty('--compose-drag-y', `${offset}px`);
    head.setPointerCapture(event.pointerId);
  });
  head.addEventListener('pointermove', updateDrag);
  head.addEventListener('pointerup', event => {
    if (event.pointerId !== drag?.id) return;
    if (updateDrag(event)) dismiss();
    else releaseDrag();
  });
  head.addEventListener('lostpointercapture', event => {
    if (event.pointerId === drag?.id) releaseDrag();
  });
  head.addEventListener('pointercancel', releaseDrag);
  dialog.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      dismiss();
    }
    if (event.key !== 'Tab') return;
    if (event.shiftKey && (document.activeElement === title || document.activeElement === cancel)) {
      event.preventDefault();
      choices[1].focus();
    } else if (!event.shiftKey && document.activeElement === choices[1]) {
      event.preventDefault();
      cancel.focus();
    }
  });
  return {show, dismiss, isOpen: () => dialog.open};
})();
