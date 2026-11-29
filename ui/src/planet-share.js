/* Share sheets borrow their hierarchy from the reviewed public reference flows.
   Actual delivery remains local; operating-system sharing never implies receipt. */
const planetShare = (() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'planet-share-sheet';
  dialog.setAttribute('aria-labelledby', 'ps-title');
  const shell = document.createElement('div');
  shell.className = 'ps-shell';
  dialog.append(shell);
  root.append(dialog);
  let state = null, trigger = null, closing = false, closeTimer = 0, backdropDown = false;
  let generation = 0;

  const shareIcon = `<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 5.5 19.5 12 13 18.5V14c-4.4 0-7.3 1.8-9 4 0-6.1 3.7-9 9-9z"/></svg>`;
  const wechatIcon = `<svg aria-hidden="true" width="25" height="25" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M18.5 13c0 4.1-3.7 7.2-8.2 7.2-1.1 0-2.2-.2-3.2-.6l-3.5 1 1-3C3 16.3 2.2 14.7 2.2 13c0-4 3.6-7.3 8.1-7.3 4.5 0 8.2 3.3 8.2 7.3Z"/><path d="M15 12c1-.6 2.3-.9 3.7-.9 3.8 0 7 2.6 7 5.9 0 1.5-.7 2.9-1.9 4l.7 2.4-2.8-.8c-.9.3-1.9.5-3 .5-3.5 0-6.4-2.1-6.9-4.9"/><path d="M7.5 11h.1m5.3 0h.1m3 5h.1m5 0h.1" stroke-width="2.5" stroke-linecap="round"/></svg>`;

  function work() { return state && getP(state.workId); }
  function publicLink() { const p = work(); return p ? publicWorkLink(p) : ''; }
  function recipientIds() {
    const recent = Object.keys(threads).filter(id => id !== 'me' && Object.hasOwn(people,id));
    recent.sort((a,b) => (threads[b]?.at(-1)?.time || 0) - (threads[a]?.at(-1)?.time || 0));
    return [...new Set([...recent, ...Object.keys(people)])].filter(id => id !== 'me');
  }
  function workPreview() {
    const p = work();
    if (!p) return '';
    return `<div class="ps-work"><span class="ps-work-cover">${cover(p,true)}</span><span class="ps-work-copy"><strong>${e(p.title)}</strong><span>${e(p.short)}</span><small>${e(p.type)}<i>·</i>${e(getA(p.author).name)}</small></span></div>`;
  }
  function head(title, back = false) {
    return `<header class="ps-head">${back?`<button type="button" class="ps-icon" data-share-action="back" aria-label="返回分享选项">${ic('back',20)}</button>`:'<span></span>'}<h2 id="ps-title" tabindex="-1">${e(title)}</h2><button type="button" class="ps-icon" data-share-action="close" aria-label="关闭分享">${ic('close',18)}</button></header>`;
  }
  function action(action, icon, label, extra='') {
    return `<button type="button" class="ps-channel ${extra}" data-share-action="${action}"><span class="ps-channel-icon">${icon}</span><span>${label}</span></button>`;
  }
  function status() { return '<p class="ps-status" role="status" aria-live="polite"></p>'; }
  function localNote() { return '<p class="ps-local-note">聊天为本机预览，不会发送给对方。</p>'; }
  function hub() {
    const recent = recipientIds().slice(0,4), link = publicLink();
    return `${head('分享作品')}<div class="ps-content">${workPreview()}
      <div class="ps-section-head"><h3>发送到聊天</h3><button type="button" class="ps-more" data-share-action="contacts">更多联系人${ic('chevron',13)}</button></div>
      <div class="ps-recent">${recent.map(id => `<button type="button" data-share-peer="${e(id)}" aria-label="分享给${e(getA(id).name)}">${avatar(id)}<span>${e(getA(id).name)}</span></button>`).join('')}</div>
      ${localNote()}
      <div class="ps-channels" aria-label="其他分享方式">
        ${action('native',shareIcon,'系统分享')}
        ${action('wechat',wechatIcon,'微信')}
        ${action('copy',ic('link',23),link?'复制链接':'复制介绍')}
        ${action('quote',ic('forum',23),'引用到论坛')}
      </div>
      <p class="ps-access-note">${link?'链接可在其他设备打开；团队评审仍需访问邀请。':'这件作品只保存在本机，暂时没有跨设备访问链接。'}</p>${status()}</div>
      <footer class="ps-footer"><button type="button" class="ps-cancel" data-share-action="close">取消</button></footer>`;
  }
  function contactRows() {
    const query = (state.query || '').trim().toLocaleLowerCase();
    const ids = recipientIds().filter(id => `${getA(id).name} ${getA(id).school}`.toLocaleLowerCase().includes(query));
    return ids.length ? ids.map(id => `<button type="button" class="ps-contact" data-share-peer="${e(id)}">${avatar(id)}<span><strong>${e(getA(id).name)}</strong><small>${e(getA(id).school)}</small></span>${ic('chevron',15)}</button>`).join('')
      : '<div class="ps-empty"><strong>没有找到联系人</strong><span>试试昵称或学院名称。</span></div>';
  }
  function contacts() {
    return `${head('选择联系人',true)}<div class="ps-search-wrap"><label class="ps-search">${ic('search',19)}<input type="search" aria-label="搜索联系人" placeholder="搜索昵称或学院" autocomplete="off" maxlength="80" value="${e(state.query||'')}"></label></div><div class="ps-content ps-contact-list" aria-label="联系人列表">${contactRows()}</div><footer class="ps-footer">${localNote()}</footer>`;
  }
  function confirm() {
    const a = getA(state.peer);
    return `${head('确认分享',true)}<div class="ps-content"><div class="ps-recipient">${avatar(state.peer)}<div><small>发送给</small><strong>${e(a.name)}</strong></div></div>${workPreview()}<label class="ps-note-label" for="ps-note">留言 <span>选填</span></label><textarea id="ps-note" aria-label="分享留言" maxlength="200" rows="2" placeholder="说点什么…" enterkeyhint="enter">${e(state.note||'')}</textarea>${localNote()}${status()}</div><footer class="ps-footer"><button type="button" class="ps-primary" data-share-action="send">确认发送</button></footer>`;
  }
  function wechat() {
    const link = publicLink();
    return `${head('分享到微信',true)}<div class="ps-content"><div class="ps-demo-heading"><span class="ps-demo-badge">演示</span><span>预览分享效果与返回流程</span></div>
      <div class="ps-wechat-tabs" role="group" aria-label="微信分享目标">
        <button type="button" data-share-target="friend" aria-pressed="${state.demoTarget!=='timeline'}">${wechatIcon}<span>微信好友</span></button>
        <button type="button" data-share-target="timeline" aria-pressed="${state.demoTarget==='timeline'}">${ic('users',23)}<span>朋友圈</span></button>
      </div><div class="ps-wechat-preview" data-target="${state.demoTarget||'friend'}">${workPreview()}<span class="ps-preview-caption">作品卡片预览</span></div>
      <p class="ps-guide-copy">可体验分享后返回作品的流程。这次演示不会打开微信，也不会发给真实好友。</p>
      <details class="ps-demo-options"><summary>返回结果选项</summary><fieldset><legend class="visually">模拟微信返回结果</legend>${[['success','成功'],['cancel','取消'],['failure','失败']].map(([value,label]) => `<label><input type="radio" name="share-demo-result" value="${value}" ${(state.demoResult||'success')===value?'checked':''}><span>${label}</span></label>`).join('')}</fieldset></details>
      <div class="ps-real-share"><span>需要实际分享？</span>${link?'<button type="button" data-share-action="native">系统分享</button>':''}<button type="button" data-share-action="copy">${link?'复制链接':'复制介绍'}</button></div>
      <p class="ps-access-note">${link?'系统分享中的应用由设备决定；团队链接仍需访问邀请。':'这件作品仅保存在本机，目前可以实际复制作品介绍。'}</p>${status()}</div>
      <footer class="ps-footer"><button type="button" class="ps-primary" data-share-action="demo-share">模拟分享</button></footer>`;
  }
  function copyText() {
    const p = work(), link = publicLink();
    return link || `${p.title}\n${p.short}\n${getA(p.author).name} · ${p.type}\n这件作品仅保存在作者的本机预览中。`;
  }
  function manualCopy() {
    const link = publicLink();
    return `${head(link?'复制作品链接':'复制作品介绍',true)}<div class="ps-content">${workPreview()}<p class="ps-guide-copy">浏览器未允许自动复制。长按下方内容选择复制，或使用键盘复制。</p><textarea class="ps-copy-field" aria-label="${link?'作品分享链接':'作品介绍'}" readonly rows="${link?'3':'5'}">${e(copyText())}</textarea>${link?'<p class="ps-access-note">链接不含邀请凭证，接收者仍需加入团队评审。</p>':''}${status()}</div><footer class="ps-footer"><button type="button" class="ps-primary" data-share-action="select-copy">选择全部内容</button></footer>`;
  }
  function sent() {
    return `${head('已保存到会话')}<div class="ps-content ps-sent"><span class="ps-sent-mark">${ic('seal',35)}</span><h3>已保存到本机</h3><p>已加入与${e(getA(state.peer).name)}的聊天预览。</p>${workPreview()}${localNote()}</div><footer class="ps-footer ps-footer-pair"><button type="button" class="ps-primary" data-share-action="view-chat">查看会话</button><button type="button" class="ps-cancel" data-share-action="close">完成</button></footer>`;
  }
  function render(focus = true) {
    shell.innerHTML = ({hub,contacts,confirm,wechat,copy:manualCopy,sent}[state.pane] || hub)();
    dialog.dataset.pane = state.pane;
    if (focus && dialog.open) shell.querySelector('#ps-title')?.focus({preventScroll:true});
  }
  function invalidatePending() {
    generation++;
    if (state) state.busy = false;
  }
  function openPane(pane) {
    invalidatePending();
    state.history.push(state.pane); state.pane = pane; render();
  }
  function paneBack() {
    invalidatePending();
    state.pane = state.history.pop() || 'hub'; render();
  }
  function feedback(text, error=false) {
    const slot = shell.querySelector('.ps-status');
    if (!slot) return;
    slot.textContent = text; slot.classList.toggle('is-error',error);
    const content = slot.closest('.ps-content');
    if (!content) return;
    const message = slot.getBoundingClientRect(), bounds = content.getBoundingClientRect();
    const top = bounds.top + content.clientTop, bottom = top + content.clientHeight;
    const delta = message.bottom > bottom ? message.bottom - bottom + 12
      : message.top < top ? message.top - top - 12 : 0;
    if (delta) content.scrollBy({top:delta,behavior:motionPref.matches?'instant':'smooth'});
  }
  function finishClose(after) {
    clearTimeout(closeTimer);
    dialog.close(); dialog.classList.remove('ps-closing'); closing = false; backdropDown = false;
    root.classList.remove('share-open');
    const original = trigger; trigger = null;
    if (original) { original.setAttribute('aria-expanded','false'); if (original.isConnected) original.focus({preventScroll:true}); }
    state = null;
    if (after) after();
    reflectNavigation();
  }
  function close(after) {
    if (!dialog.open) return false;
    if (closing) return true;
    closing = true; invalidatePending();
    dialog.classList.add('ps-closing');
    if (motionPref.matches) finishClose(after);
    else closeTimer = setTimeout(() => finishClose(after),160);
    return true;
  }
  function show(id, button) {
    if (!getP(id)) { announce('这件作品已不可用'); return; }
    if (dialog.open) return;
    planetMessages.dismiss();
    dismissConfirmation();
    trigger = button || document.activeElement;
    trigger?.setAttribute('aria-expanded','true');
    trigger?.setAttribute('aria-controls',dialog.id);
    state = {workId:id,pane:'hub',history:[],query:'',peer:'',note:'',busy:false,demoTarget:'friend',demoResult:'success'};
    generation++; render(false);
    dialog.showModal(); root.classList.add('share-open');
    shell.querySelector('#ps-title')?.focus({preventScroll:true});
    reflectNavigation();
  }
  async function nativeShare() {
    const p = work(), link = publicLink();
    if (!p || state.busy) return;
    if (!link) { feedback('这件作品暂时没有公开链接，可复制介绍或在本机聊天中预览。'); return; }
    const data = {title:p.title,text:p.short,url:link};
    let available = Boolean(navigator.share);
    try { if (available && navigator.canShare) available = navigator.canShare(data); } catch { available = false; }
    if (!available) {
      feedback('当前浏览器没有系统分享，请使用「复制链接」。'); return;
    }
    const token = generation;
    state.busy = true;
    try {
      await navigator.share(data);
      if (token === generation && state) feedback('已交给系统分享。');
    } catch (error) {
      if (token === generation && state && error.name !== 'AbortError') feedback('没有打开系统分享，可复制链接后发送。',true);
    } finally {
      if (token === generation && state) state.busy = false;
    }
  }
  async function copy() {
    if (state.busy) return;
    const text = copyText(), token = generation;
    state.busy = true;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('clipboard-unavailable');
      await navigator.clipboard.writeText(text);
      if (token === generation && state) feedback(publicLink()?'链接已复制':'作品介绍已复制');
    } catch {
      if (token === generation && state) {
        openPane('copy');
        const field = shell.querySelector('.ps-copy-field'); field?.focus(); field?.select();
      }
    } finally { if (token === generation && state) state.busy = false; }
  }
  function demoShare() {
    if (state.busy) return;
    state.busy = true;
    const button = shell.querySelector('[data-share-action=demo-share]'), token = generation;
    const result = state.demoResult, target = state.demoTarget, pane = button.closest('.ps-shell');
    button.disabled = true; button.textContent = '正在演示…';
    setTimeout(() => {
      if (token !== generation || !state || !button.isConnected || !pane.contains(button)) return;
      state.busy = false;
      if (state.pane !== 'wechat') return;
      if (result === 'cancel') { close(); return; }
      if (result === 'failure') {
        button.disabled = false; button.textContent = '重试模拟分享';
        feedback('演示分享失败。卡片已保留，可以切换返回结果后重试。',true); return;
      }
      const label = target === 'timeline' ? '朋友圈' : '微信好友';
      close(() => confirmation(`${label}分享演示成功，未实际发送`));
    },motionPref.matches ? 0 : 320);
  }
  function send() {
    const p = work();
    if (!p || !Object.hasOwn(people,state.peer) || state.busy) return;
    state.busy = true;
    const button = shell.querySelector('[data-share-action=send]'); button.disabled = true;
    const now = Date.now(), entries = [{kind:'work',mine:true,work:chatWorkSnapshot(p),time:now}];
    if (state.note.trim()) entries.push({kind:'text',mine:true,text:state.note.trim(),time:now});
    if (!appendChatMessages(state.peer,entries)) {
      state.busy = false; button.disabled = false;
      feedback('未能保存。留言已保留，请清理浏览器存储后重试。',true); return;
    }
    state.busy = false; state.pane = 'sent'; state.history = []; render();
  }
  shell.addEventListener('click', event => {
    if (!state || closing) return;
    const person = event.target.closest('[data-share-peer]');
    if (person) { state.peer = person.dataset.sharePeer; openPane('confirm'); return; }
    const button = event.target.closest('[data-share-action]');
    if (!button || button.disabled) return;
    switch (button.dataset.shareAction) {
      case 'close': close(); break;
      case 'back': paneBack(); break;
      case 'contacts': openPane('contacts'); break;
      case 'wechat': openPane('wechat'); break;
      case 'native': nativeShare(); break;
      case 'copy': copy(); break;
      case 'demo-share': demoShare(); break;
      case 'quote': { const id = state.workId; close(() => go('newpost',id)); break; }
      case 'select-copy': { const field = shell.querySelector('.ps-copy-field'); field.focus(); field.select(); break; }
      case 'send': send(); break;
      case 'view-chat': { const peer = state.peer; close(() => go('chat',peer)); break; }
    }
  });
  shell.addEventListener('click', event => {
    const target = event.target.closest('[data-share-target]');
    if (!target || !state || state.busy || closing) return;
    state.demoTarget = target.dataset.shareTarget;
    shell.querySelectorAll('[data-share-target]').forEach(button => button.setAttribute('aria-pressed',String(button === target)));
    shell.querySelector('.ps-wechat-preview').dataset.target = state.demoTarget;
  });
  shell.addEventListener('input', event => {
    if (!state) return;
    if (event.target.matches('.ps-search input')) {
      state.query = event.target.value;
      shell.querySelector('.ps-contact-list').innerHTML = contactRows();
    }
    if (event.target.id === 'ps-note') state.note = event.target.value;
    if (event.target.name === 'share-demo-result') state.demoResult = event.target.value;
  });
  function outside(event) {
    const box = dialog.getBoundingClientRect();
    return event.target === dialog && (event.clientX < box.left || event.clientX >= box.right || event.clientY < box.top || event.clientY >= box.bottom);
  }
  dialog.addEventListener('pointerdown', event => { backdropDown = event.isPrimary && event.button === 0 && outside(event); });
  dialog.addEventListener('pointercancel', () => { backdropDown = false; });
  dialog.addEventListener('click', event => {
    if (backdropDown && outside(event)) close();
    backdropDown = false;
  });
  dialog.addEventListener('cancel', event => { event.preventDefault(); close(); });
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.composedPath().some(node => node?.tagName === 'PAGE-HARNESS-ROOT')) return;
    event.preventDefault(); event.stopPropagation(); close();
  });
  root.addEventListener('click', event => {
    const button = event.target.closest('[data-work-share]');
    if (button) show(button.dataset.workShare,button);
  });
  return {show,dismiss:() => close(),isOpen:() => dialog.open};
})();
