/* The delay only controls whether an indicator is painted. Each caller owns
   the actual work, including its error message and the decision to retry. */
const planetLoader = (() => {
  const app = root.querySelector('.app');
  const delay = 180;
  let current = null;

  function show(job) {
    if (current !== job || job.node || document.hidden || !job.anchor.isConnected) return;
    const node = document.createElement('div');
    node.className = `planet-loader ${job.screen ? 'pl-screen' : 'pl-inline'}`;
    node.setAttribute('role', 'status');
    node.setAttribute('aria-live', 'polite');
    node.setAttribute('aria-atomic', 'true');
    node.innerHTML = `${job.screen ? '<span class="pl-orbit" aria-hidden="true"></span><span class="pl-stars" aria-hidden="true"></span>' : ''}
      <span class="pl-mascot" aria-hidden="true"></span>
      ${job.screen ? `<strong class="pl-brand">${logo()}灵感星球</strong>` : ''}
      <span class="pl-status"><span></span><i class="pl-dots" aria-hidden="true"></i></span>`;
    node.querySelector('.pl-status span').textContent = job.label;
    node.querySelector('.pl-mascot').style.backgroundImage = `url("${planetAssets.loader}")`;
    job.node = node;
    if (job.screen) {
      app.inert = true;
      root.append(node);
    } else {
      job.anchor.after(node);
    }
  }

  function finish(job, abort = false) {
    if (current !== job) return;
    current = null;
    clearTimeout(job.timer);
    if (abort) job.controller.abort();
    if (job.screen && job.node) app.inert = job.wasInert;
    job.node?.remove();
    if (job.previousBusy === null) job.anchor.removeAttribute('aria-busy');
    else job.anchor.setAttribute('aria-busy', job.previousBusy);
  }

  function cancel() {
    if (current) finish(current, true);
  }

  function begin(anchor, label, screen = false) {
    cancel();
    const job = {
      anchor, label, screen, controller: new AbortController(), wasInert: app.inert,
      previousBusy: anchor.getAttribute('aria-busy'), due: false, node: null
    };
    current = job;
    anchor.setAttribute('aria-busy', 'true');
    job.timer = setTimeout(() => {
      job.due = true;
      show(job);
    }, delay);
    return {signal: job.controller.signal, finish: () => finish(job)};
  }

  document.addEventListener('visibilitychange', () => {
    if (!current) return;
    if (current.node) current.node.hidden = document.hidden;
    else if (current.due) show(current);
  });
  window.addEventListener('pagehide', cancel);
  return {begin, cancel};
})();

function planetPrepareInitialView() {
  const job = planetLoader.begin(root.querySelector('.app'), '正在加载…', true);
  const images = [...body.querySelectorAll('img[fetchpriority="high"]')];
  const tasks = images.map(image => {
    if (image.decode) return image.decode();
    if (image.complete) return Promise.resolve();
    return new Promise(resolve => {
      const settle = () => {
        image.removeEventListener('load', settle);
        image.removeEventListener('error', settle);
        job.signal.removeEventListener('abort', settle);
        resolve();
      };
      image.addEventListener('load', settle);
      image.addEventListener('error', settle);
      job.signal.addEventListener('abort', settle, {once: true});
    });
  });
  if (document.fonts) {
    // Warm the actual first-screen headline, including the glyphs it uses.
    // The remaining type roles load through normal CSS as their text is laid out.
    const title = body.querySelector('.planet-hero h2') || body.querySelector('h1');
    if (title) {
      const style = getComputedStyle(title);
      tasks.push(document.fonts.load(`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`, title.textContent));
    }
  }
  Promise.allSettled(tasks).then(job.finish);
}
