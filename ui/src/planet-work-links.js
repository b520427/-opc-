/* Only catalog records exist on another browser. Local drafts never acquire a
   platform URL merely because they have an id. Share URLs carry no invite data. */
const catalogWorkIds = new Set(works.filter(p => p.author !== 'me').map(p => p.id));
let pendingWorkLinkNotice = '';
function publicWorkLink(p) {
  if (!p || !catalogWorkIds.has(p.id) || !/^https?:$/.test(location.protocol)) return '';
  const url = new URL(location.pathname, location.origin);
  url.hash = `work=${encodeURIComponent(p.id)}`;
  return url.href;
}
function routeLocation() {
  const url = new URL(location.href);
  // Only manage this application's own hash; do not turn an invitation query
  // into a work link (publicWorkLink always constructs a clean URL).
  if (curr().page === 'detail' && catalogWorkIds.has(curr().id)) {
    url.hash = `work=${encodeURIComponent(curr().id)}`;
  } else if (url.hash.startsWith('#work=')) {
    url.hash = '';
  }
  return url.href;
}
function prepareWorkDeepLink() {
  if (!location.hash.startsWith('#work=')) return false;
  let id;
  try { id = decodeURIComponent(location.hash.slice(6)); } catch { id = ''; }
  const valid = /^[a-zA-Z0-9_-]{1,80}$/.test(id) && catalogWorkIds.has(id) && getP(id);
  if (history.state?.spot !== browserMarker || !valid) {
    const base = new URL(location.href);
    base.hash = '';
    history.replaceState(history.state, '', base.href);
  }
  if (!valid) {
    pendingWorkLinkNotice = '这件作品暂时无法打开，可能只保存在发布者本机。';
    return false;
  }
  active = 1;
  routes[active] = [{page:'discover',id:''},{page:'detail',id}];
  return true;
}
function finishWorkDeepLink() {
  if (!pendingWorkLinkNotice) return;
  confirmation(pendingWorkLinkNotice);
  pendingWorkLinkNotice = '';
}
function handleWorkHashNavigation() {
  if (!location.hash.startsWith('#work=')) return false;
  // Fragment navigation dispatches popstate before hashchange. Route it before
  // the app's back handler can replace the URL, and consume its second event.
  if (curr().page === 'detail' && history.state?.spot === browserMarker &&
      location.hash === `#work=${encodeURIComponent(curr().id)}`) return true;
  planetShare.dismiss();
  planetMessages.dismiss();
  const opened = prepareWorkDeepLink();
  render();
  if (opened) dockMotion.select(active);
  finishWorkDeepLink();
  return true;
}
window.addEventListener('hashchange', handleWorkHashNavigation);
