/* Account and correspondence. Keep action IDs, dataset contracts and persisted records
   separate from the presentation; never invent timestamps or delivery receipts. */
function accountHead(label, right='') {
  return `<header class="ac-head">${ib('back','返回','back','','mainback')}<h1>${e(label)}</h1><div>${right}</div></header>`;
}
function accountArt(key, cls='') {
  return `<span class="ac-art ${cls}" aria-hidden="true">${planetAsset(key,'','',true)}</span>`;
}
function accountSummary(title, copy, art='scribe') {
  return `<section class="ac-summary"><div><h2>${e(title)}</h2>${copy?`<p>${e(copy)}</p>`:''}</div>${accountArt(art)}</section>`;
}
function messageDate(value) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value <= 0) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}
function messageDay(date, now) {
  if (date.toDateString() === now.toDateString()) return '今天';
  const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  if (date.toDateString() === yesterday.toDateString()) return '昨天';
  const prefix = now.getFullYear() === date.getFullYear() ? '' : `${date.getFullYear()}年`;
  return `${prefix}${date.getMonth() + 1}月${date.getDate()}日`;
}
function messageTime(date, label) {
  return `<time datetime="${date.toISOString()}" title="${e(date.toLocaleString('zh-CN', {hour12:false}))}">${e(label)}</time>`;
}
function messageClock(date) {
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
}
function messageIdentity(id) {
  if (id !== 'me' && !Object.prototype.hasOwnProperty.call(people,id)) return '';
  return verifiedMark(id, false);
}
function accountMessageRows(entries, now) {
  return entries.map(([id, rows]) => {
    const who = getA(id), msg = rows.at(-1), unread = !joinedReads.has(id) && !msg.mine;
    const date = messageDate(msg.time), day = date && messageDay(date, now);
    const time = date ? messageTime(date, day === '今天' ? messageClock(date) : day) : '<span>刚刚</span>';
    return `<button type="button" class="ac-conversation listrow${unread?' is-unread':''}" data-act="dm" data-id="${e(id)}">
      <span class="ac-list-avatar">${avatar(id)}<span class="ac-online-ring" aria-hidden="true"></span>${unread?'<span class="dot" role="img" aria-label="未读">1</span>':''}</span>
      <span class="ac-row-content">
        <span class="ac-row-top"><span class="ac-peer-name"><strong>${e(who.name)}</strong>${messageIdentity(id)}<span class="ac-peer-school">${e(who.school)}</span></span><span class="ac-when">${time}</span></span>
        <span class="ac-excerpt">${msg.mine?'<span class="ac-excerpt-me">我：</span>':''}${e(chatMessagePreview(msg))}</span>
      </span>
    </button>`;
  }).join('');
}
inbox = function planetInbox(standalone=true) {
  const entries = Object.entries(threads).filter(([, rows]) => Array.isArray(rows) && rows.length);
  entries.sort((a,b) => (messageDate(b[1].at(-1).time)?.getTime() || 0) - (messageDate(a[1].at(-1).time)?.getTime() || 0));
  const unread = entries.filter(([id,rows]) => !joinedReads.has(id) && !rows.at(-1).mine).length;
  const metaBar = entries.length ? `<div class="ac-inbox-meta"><span class="ac-inbox-summary"><strong>最近会话</strong><em>${entries.length}</em></span><div class="ac-inbox-actions"><span class="ac-unread-total${unread?' has-unread':''}">${unread?`${unread} 条未读`:'全部已读'}</span>${unread?'<button type="button" class="ac-mark-read-btn" data-chat-mark-read="all">一键已读</button>':''}</div></div>` : '';
  const list = entries.length ? `${standalone?'':metaBar}<div class="message-list ac-conversations" role="group" aria-label="私信会话">${accountMessageRows(entries, new Date())}</div>`
    : `<div class="ac-mail-rest">${accountArt('reader')}<strong>还没有私信</strong><span>从作品页点「私信作者」即可发起 1v1 交流。</span></div>`;
  if (!standalone) return list;
  return `<div class="ac-page ac-inbox"><header class="ac-inbox-head">${ib('back','返回','back','','mainback')}<h1>消息私信</h1>${unread?'<button type="button" class="ac-head-pill" data-chat-mark-read="all">全部已读</button>':'<span></span>'}</header>
    ${metaBar}${list}</div>`;
};
function messageTranscript(rows, id, now) {
  let previousDay;
  return rows.map(msg => {
    const date = messageDate(msg.time), dayKey = date ? date.toDateString() : null;
    const separator = dayKey === previousDay ? '' : `<div class="ac-day"><span>${date ? e(messageDay(date,now)) : '历史消息 · 时间未记录'}</span></div>`;
    previousDay = dayKey;
    const timeEl = date ? messageTime(date, messageClock(date)) : '';
    const metaLine = (timeEl || msg.mine) ? `<div class="ac-turn-meta">${timeEl}${msg.mine?'<span class="ac-read-tag">已发送</span>':''}</div>` : '';
    return `${separator}<div class="ac-turn ${msg.mine?'out':''}" data-message-id="${e(msg.id||'')}">${avatar(msg.mine?'me':id)}<div class="ac-turn-body">${chatMessageContent(msg,id)}${metaLine}</div></div>`;
  }).join('');
}
chat = function planetChat(id) {
  const who = getA(id), rows = threads[id] || [], identity = messageIdentity(id);
  const draft = formDrafts.get(routeKey())?.text || '';
  const quickChips = ['👋 你好，想请教一下作品细节', '🚀 方便约个时间一起试用吗？', '✨ 很喜欢你的分享，保持联系！'];
  return `<div class="ac-page ac-chat">
    <header class="ac-chat-head">
      ${ib('back','返回','back','','mainback')}
      <div class="ac-chat-peer-wrap">
        <span class="ac-chat-peer-av">${avatar(id)}<span class="ac-online-ring" aria-hidden="true"></span></span>
        <div class="ac-peer">
          <div class="ac-peer-name"><h1>${e(who.name)}</h1>${identity}</div>
          <p><span class="ac-live-dot" aria-hidden="true"></span>在线 · ${e(who.school)}${identity?` · ${e(who.role)}认证`:''}</p>
        </div>
      </div>
      <button type="button" class="ac-chat-work-btn" data-msg-action="works" aria-label="发送作品卡片">${ic('layers',15)}<span>发作品</span></button>
    </header>
    <div class="ac-talk-scroll" tabindex="0" aria-label="对话记录">
      <div class="bubbles">
        <div class="ac-chat-intro">${identity||ic('seal',15)}<span>${e(who.name)} · ${e(who.school)}${who.role?`（${e(who.role)}官方认证）`:''} · 支持发送图片与作品卡片</span></div>
        ${messageTranscript(rows,id,new Date())}
      </div>
    </div>
    <footer class="ac-chat-foot">
      <div class="ac-quick-replies" role="group" aria-label="快捷回复">${quickChips.map(text=>`<button type="button" class="ac-quick-chip" data-chat-quick="${e(text)}">${e(text)}</button>`).join('')}</div>
      <form class="ac-compose" data-form="message"><button class="ac-compose-tool ac-attach" type="button" data-msg-action="tools" aria-label="更多发送方式" aria-expanded="false" aria-controls="ac-compose-tools">${ic('plus',21)}</button><div class="ac-entry"><textarea aria-label="私信内容" aria-describedby="ac-local-note" name="text" rows="1" maxlength="500" placeholder="发消息…" required enterkeyhint="enter">${e(draft)}</textarea><button class="ac-compose-tool ac-emoji-toggle" type="button" data-msg-action="emoji" aria-label="表情" aria-expanded="false" aria-controls="ac-compose-emoji">${chatSmileIcon()}</button></div><button class="ac-send" type="submit" ${draft.trim()?'':'disabled'}>发送</button></form>
    ${chatComposerPanels()}
    <p class="ac-chat-note" id="ac-local-note">演示会话 · 内容仅在本机保存</p><p class="formerror" role="alert"></p></footer></div>`;
};
body.addEventListener('click', event => {
  const markBtn = event.target.closest('[data-chat-mark-read]');
  if (markBtn) {
    for (const id of Object.keys(threads)) joinedReads.add(id);
    saveWorkspace(); render(); confirmation('已将全部私信标为已读'); return;
  }
  const quickBtn = event.target.closest('[data-chat-quick]');
  if (quickBtn) {
    const editor = body.querySelector(messageField);
    if (!editor) return;
    editor.value = quickBtn.dataset.chatQuick || '';
    updateMessageComposer(editor);
    editor.focus();
  }
});
const messageField = '.ac-compose textarea';
function keepComposingTurnVisible() {
  const editor = document.activeElement;
  if (!editor?.matches(messageField)) return;
  const transcript = body.querySelector('.ac-talk-scroll');
  if (transcript) transcript.scrollTop = transcript.scrollHeight;
}
function updateMessageComposer(editor) {
  const form = editor.form;
  form.querySelector('.ac-send').disabled = !editor.value.trim() || editor.matches('[data-composing]');
  // Browsers without field-sizing need an explicit height for a multiline draft.
  if (!CSS.supports('field-sizing','content')) {
    editor.style.height = 'auto';
    editor.style.height = `${editor.scrollHeight}px`;
  }
}
let messageKeyboardFocus = true;
document.addEventListener('keydown', event => {
  if (event.key === 'Tab') messageKeyboardFocus = true;
}, true);
root.addEventListener('pointerdown', event => {
  messageKeyboardFocus = false;
  event.target.closest('.ac-compose')?.removeAttribute('data-keyboard-focus');
}, true);
body.addEventListener('focusin', event => {
  if (!event.target.matches(messageField)) return;
  event.target.form.toggleAttribute('data-keyboard-focus', messageKeyboardFocus);
  updateMessageComposer(event.target);
  requestAnimationFrame(keepComposingTurnVisible);
});
body.addEventListener('input', event => {
  const editor = event.target;
  if (!editor.matches(messageField)) return;
  const transcript = body.querySelector('.ac-talk-scroll');
  const nearEnd = transcript.scrollHeight - transcript.clientHeight - transcript.scrollTop <= editor.clientHeight + 2;
  updateMessageComposer(editor);
  if (nearEnd) requestAnimationFrame(keepComposingTurnVisible);
});
body.addEventListener('compositionstart', event => {
  if (!event.target.matches(messageField)) return;
  event.target.setAttribute('data-composing','');
  updateMessageComposer(event.target);
});
body.addEventListener('compositionend', event => {
  if (!event.target.matches(messageField)) return;
  event.target.removeAttribute('data-composing');
  updateMessageComposer(event.target);
});
body.addEventListener('keydown', event => {
  const editor = event.target;
  if (!editor.matches(messageField) || event.key !== 'Enter' || !(event.ctrlKey || event.metaKey)) return;
  if (event.isComposing || event.keyCode === 229 || editor.hasAttribute('data-composing')) return;
  event.preventDefault();
  if (editor.value.trim() && !event.repeat) editor.form.requestSubmit();
});
body.addEventListener('submit', event => {
  if (!event.target.matches('.ac-compose')) return;
  const editor = event.target.elements.text;
  if (!editor.value.trim() || editor.hasAttribute('data-composing')) {
    event.preventDefault();event.stopPropagation();return;
  }
  if (document.activeElement === editor) queueMicrotask(() => body.querySelector(messageField)?.focus({preventScroll:true}));
});
(window.visualViewport || window).addEventListener('resize', keepComposingTurnVisible);
profile = function planetProfile() {
  const draft = planetProfileEditor.open();
  const count = value => Array.from(value).length;
  return `<div class="ac-page ac-profile">
    <header class="ac-profile-head">
      <button type="button" class="ac-profile-cancel" data-act="back">取消</button>
      <h1>编辑资料</h1>
      <button type="submit" form="ac-profile-form" class="ac-profile-save" disabled>保存</button>
    </header>
    <form id="ac-profile-form" class="stack ac-form ac-profile-form" data-form="profile" novalidate>
      <fieldset class="ac-profile-fields"><legend class="visually">个人资料</legend>
        <div class="ac-profile-field">
          <label class="field" for="ac-profile-name">昵称</label>
          <input id="ac-profile-name" name="name" value="${e(draft.name)}" required maxlength="32" autocomplete="nickname" aria-describedby="ac-profile-name-help ac-profile-name-error">
          <div class="ac-field-meta" id="ac-profile-name-help"><span>最多 16 个字</span><span data-profile-count="name">${count(draft.name)}/16</span></div>
          <p class="ac-field-error" id="ac-profile-name-error"></p>
        </div>
        <div class="ac-profile-field ac-profile-college">
          <label class="field">学院<select id="ac-profile-college" name="college" aria-describedby="ac-profile-college-error">${selectOpts(co,draft.college)}</select></label>
          <p class="ac-field-error" id="ac-profile-college-error"></p>
        </div>
        <div class="ac-profile-field">
          <label class="field" for="ac-profile-bio">个人简介</label>
          <textarea id="ac-profile-bio" name="bio" maxlength="240" rows="5" placeholder="介绍一下自己…" aria-describedby="ac-profile-bio-help ac-profile-bio-error">${e(draft.bio)}</textarea>
          <div class="ac-field-meta" id="ac-profile-bio-help"><span>最多 120 个字</span><span data-profile-count="bio">${count(draft.bio)}/120</span></div>
          <p class="ac-field-error" id="ac-profile-bio-error"></p>
        </div>
      </fieldset>
      <p class="formerror" role="alert"></p>
      <span class="visually" data-profile-status role="status" aria-live="polite"></span>
    </form>
  </div>`;
};

// The editor owns only the existing name/college/bio data. Its route guard is
// shared by the header, browser/native Back and programmatic tab navigation.
const planetProfileEditor = (() => {
  let session = null, bypass = false, pending = null, returnFocus = null;
  const leave = document.createElement('dialog');
  leave.id = 'ac-profile-leave';
  leave.setAttribute('aria-labelledby','ac-profile-leave-title');
  leave.setAttribute('aria-describedby','ac-profile-leave-copy');
  leave.innerHTML = `<div class="ac-leave-content">
    <h2 id="ac-profile-leave-title">放弃这次修改？</h2>
    <p id="ac-profile-leave-copy">资料尚未保存，离开后将恢复原来的内容。</p>
    <div class="ac-leave-actions"><button type="button" data-profile-leave="keep" autofocus>继续编辑</button>
    <button type="button" data-profile-leave="discard">放弃更改</button></div>
  </div>`;
  root.append(leave);
  const currentValues = () => ({name:me.name || '',college:me.school || '',bio:me.bio || ''});
  const normalize = values => Object.fromEntries(['name','college','bio'].map(key => [key,String(values[key] || '').trim()]));
  const form = () => body.querySelector('#ac-profile-form');
  function values() {
    const current = form();
    return current ? Object.fromEntries(['name','college','bio'].map(key => [key,current.elements.namedItem(key).value])) : {};
  }
  function open() {
    if (!session || session.entry !== curr()) {
      session = {entry:curr(),key:routeKey(),initial:normalize(currentValues()),touched:new Set(),saving:false};
    }
    return {...currentValues(),...(formDrafts.get(session.key) || {})};
  }
  function dirty() {
    if (!session || curr().page !== 'profile' || !form()) return false;
    const current = normalize(values());
    return Object.keys(session.initial).some(key => current[key] !== session.initial[key]);
  }
  function errors(current) {
    const next = normalize(current);
    return {
      name:!next.name ? '请填写昵称。' : Array.from(next.name).length > 16 ? '昵称最多 16 个字。' : /[\r\n]/.test(next.name) ? '昵称不能包含换行。' : '',
      college:co.includes(next.college) ? '' : '请选择有效的学院。',
      bio:Array.from(next.bio).length > 120 ? '个人简介最多 120 个字。' : ''
    };
  }
  function sync() {
    const current = form();
    if (!current || !session) return;
    const data = session.saving ? session.submitted : values(), invalid = errors(data);
    for (const key of ['name','college','bio']) {
      const control = current.elements.namedItem(key);
      const count = current.querySelector(`[data-profile-count="${key}"]`);
      if (count) {
        const size = Array.from(String(data[key] || '')).length, max = key === 'name' ? 16 : 120;
        count.textContent = `${size}/${max}`;
        count.toggleAttribute('data-over-limit',size > max);
      }
      const message = session.touched.has(key) ? invalid[key] : '';
      control.setAttribute('aria-invalid',String(!!message));
      current.querySelector(`#ac-profile-${key}-error`).textContent = message;
      control.closest('.ac-profile-field')?.toggleAttribute('data-invalid',!!message);
    }
    const submit = body.querySelector('.ac-profile-save');
    submit.disabled = session.saving || !dirty();
    submit.textContent = session.saving ? '保存中…' : '保存';
    current.setAttribute('aria-busy',String(session.saving));
    current.querySelector('.ac-profile-fields').disabled = session.saving;
    current.querySelector('[data-profile-status]').textContent = session.saving ? '正在保存资料' : '';
    body.querySelector('.ac-profile-cancel').disabled = session.saving;
  }
  function keep() {
    if (!leave.open) return false;
    leave.close();pending = null;
    if (returnFocus?.isConnected) returnFocus.focus({preventScroll:true});
    else form()?.elements.name?.focus({preventScroll:true});
    returnFocus = null;reflectNavigation();return true;
  }
  function guard(action) {
    if (bypass || curr().page !== 'profile') { action(); return; }
    if (session?.saving) { announce('资料正在保存，请稍候。'); return; }
    if (!dirty()) { formDrafts.delete(routeKey());action();return; }
    if (leave.open) return;
    pending = action;returnFocus = document.activeElement;
    leave.showModal();
    leave.querySelector('[data-profile-leave=keep]').focus({preventScroll:true});
    reflectNavigation();
  }
  leave.querySelector('[data-profile-leave=keep]').addEventListener('click',keep);
  leave.querySelector('[data-profile-leave=discard]').addEventListener('click',() => {
    const action = pending; pending = null;
    formDrafts.delete(session.key);
    leave.close();returnFocus = null;
    bypass = true;
    try { action?.(); } finally { bypass = false; }
    reflectNavigation();
  });
  leave.addEventListener('cancel',event => { event.preventDefault();keep(); });
  const previousGo = go, previousBack = back, previousTab = changeTab, previousHardwareBack = hwBack;
  const previousBrowserNavigation = navigateBrowser;
  navigateBrowser = action => guard(() => previousBrowserNavigation(action));
  go = function profileGuardedGo(page,id='') {
    if (curr().page === page && curr().id === id) return;
    guard(() => previousGo(page,id));
  };
  back = function profileGuardedBack() {
    if (keep()) return;
    if (filterPanel.open || planetCompose.isOpen() || planetShare.isOpen() || planetMessages.isOpen()) return previousBack();
    guard(previousBack);
  };
  changeTab = function profileGuardedTab(index,velocity) {
    guard(() => previousTab(index,velocity));
  };
  hwBack = function profileGuardedHardwareBack() { return keep() || previousHardwareBack(); };
  window.jianzBack = hwBack;
  window.addEventListener('beforeunload',event => {
    if (!dirty() && !session?.saving) return;
    event.preventDefault();event.returnValue = '';
  });
  body.addEventListener('input',event => {
    if (event.target.form !== form() || !form()) return;
    if (session.touched.has(event.target.name) || ['name','bio'].includes(event.target.name)) {
      const limit = event.target.name === 'name' ? 16 : 120;
      if (Array.from(event.target.value).length > limit) session.touched.add(event.target.name);
    }
    form().querySelector('.formerror').textContent = '';sync();
  });
  body.addEventListener('focusout',event => {
    if (event.target.form !== form() || !form()) return;
    session.touched.add(event.target.name);sync();
  });
  body.addEventListener('change',event => {
    if (event.target.form === form() && form()) sync();
  });
  new MutationObserver(() => { if (form()) sync(); }).observe(body,{childList:true});
  const previousAccountForm = accountForm;
  accountForm = function profileAccountForm(kind,data) {
    if (kind !== 'profile') return previousAccountForm(kind,data);
    const current = form();
    if (!current || session.saving) return true;
    const invalid = errors(data), key = Object.keys(invalid).find(name => invalid[name]);
    session.touched = new Set(['name','college','bio']);
    sync();
    if (key) {
      current.querySelector('.formerror').textContent = '请检查标出的资料。';
      const control = current.elements.namedItem(key);
      (control.hidden ? control.closest('.choice-block')?.querySelector('.choice-head') : control)?.focus();
      return true;
    }
    if (!dirty()) return true;
    session.submitted = normalize(data);session.saving = true;sync();
    const savingSession = session;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (!current.isConnected || session !== savingSession) { savingSession.saving = false;return; }
      const before = {...me}, next = savingSession.submitted;
      Object.assign(me,{name:next.name,initial:Array.from(next.name)[0],school:next.college,bio:next.bio});
      if (!saveWorkspace()) {
        Object.assign(me,before);
        savingSession.saving = false;
        sync();
        current.querySelector('.formerror').textContent = '保存失败，本机存储空间不足或不可用。填写内容已保留，请重试。';
        return;
      }
      savingSession.initial = next;savingSession.saving = false;
      formDrafts.delete(savingSession.key);
      bypass = true;
      try { previousBack(); } finally { bypass = false; }
      confirmation('资料已保存到本机');
    }));
    return true;
  };
  return {open,sync,dirty};
})();
const certSymbols={student:'idcard',school:'campus',company:'office'};
const certMeta={
  student:{
    isBlue:false,
    icon:'cert-student',
    role:'',
    title:'学生身份认证',
    desc:'核验在校学籍信息，通过后即可发布与管理个人作品',
    orgLabel:'学校名称',
    orgPh:'例如：河北地质大学',
    unitLabel:'所在学院',
    unitPh:'例如：信息工程学院',
    extraLabel:'年级 / 专业',
    extraPh:'例如：2024级 · 计算机科学与技术',
    submitText:'提交学生身份认证'
  },
  school:{
    isBlue:true,
    icon:'cert-school',
    role:'高校',
    title:'高校认证',
    badgeLabel:'高校认证',
    desc:'高校教师、指导导师、实验室与官方组织',
    orgLabel:'高校 / 实验室名称',
    orgPh:'例如：河北地质大学 · 地学实验中心',
    unitLabel:'所属院系 / 部门',
    unitPh:'例如：地球科学学院',
    extraLabel:'认证展示头衔',
    extraPh:'例如：指导教师 · 地球科学学院',
    submitText:'提交官方蓝标申请'
  },
  company:{
    isBlue:true,
    icon:'cert-company',
    role:'企业',
    title:'企业认证',
    badgeLabel:'企业认证',
    desc:'面向校园合作企业、工作室与创新团队',
    orgLabel:'企业 / 团队名称',
    orgPh:'例如：拾光校园产品工作室',
    unitLabel:'所属部门 / 业务线',
    unitPh:'例如：校园产品研发组',
    extraLabel:'认证展示头衔',
    extraPh:'例如：校园产品研发负责人',
    submitText:'提交官方蓝标申请'
  }
};
Object.assign(glyph,{
  idcard:'<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><circle cx="8.8" cy="10.8" r="1.7"/><path d="M6.2 15.5a3 3 0 0 1 5.2 0M14 10h4M14 13.5h3"/>',
  campus:'<path d="M3 20.5h18M4.5 20.5v-8.5h4.5m6 0h4.5v8.5M7 10.5 12 5l5 5.5M9 20.5v-10h6v10M11 20.5v-3h2v3M12 5V3l3.5 1L12 5"/>',
  office:'<path d="M3 20.5h18M5 20.5V7.5L13 4v16.5m0-10h6v10M8 9.5v.8M10.5 8.5v.8M8 13v.8M10.5 12v.8M16 13.5v.8M16 16.5v.8"/>'
});
certs = function planetCertList() {
  const studentPending = Boolean(authStates.student);
  const officialKey = authStates.school ? 'school' : authStates.company ? 'company' : '';
  const officialRole = officialKey ? certMeta[officialKey].role : '高校';
  const officialChannels = ['school', 'company'];
  return `<div class="ac-page ac-cert-page">
    ${accountHead('身份认证')}
    <header class="ac-cert-intro">
      <h2>身份认证中心</h2>
      <p>在校学生完成基础身份核验即可发布作品；高校与合作企业可申请官方蓝标认证。</p>
    </header>

    <section class="ac-cert-group" aria-label="在校学生基础身份认证">
      <div class="ac-cert-group-head">
        <h3>基础创作身份</h3>
        <span>发作品必备 · 无蓝标</span>
      </div>
      <button class="ac-cert-student-card${studentPending?' is-pending':''}" type="button" data-act="cert" data-id="student">
        <div class="ac-cert-student-main">
          <span class="ac-cert-student-ic" aria-hidden="true">${ic('idcard',22)}</span>
          <div class="ac-cert-student-copy">
            <strong>学生身份认证</strong>
            <p>${e(studentPending ? authStates.student : '核验学校与学院信息，通过后即可发布与管理个人作品')}</p>
          </div>
          <span class="ac-cert-action-pill${studentPending?' is-pending':' is-ink'}">${studentPending?'待审核':'去认证'}</span>
        </div>
        <div class="ac-cert-student-meta">
          <span>解锁作品发布与组队</span>
          <i aria-hidden="true"></i>
          <span>不展示官方蓝标</span>
        </div>
      </button>
    </section>

    <section class="ac-cert-group" aria-label="高校与企业官方蓝标认证">
      <div class="ac-cert-group-head">
        <h3>官方蓝标认证</h3>
        <span>仅限高校与机构</span>
      </div>
      <div class="ac-cert-official-card">
        <div class="ac-cert-specimen">
          <div class="ac-cert-specimen-copy">
            <div class="ac-cert-specimen-row">
              <span class="ac-cert-specimen-avatar" aria-hidden="true">${e(officialKey ? me.initial : '校')}</span>
              <div class="ac-cert-specimen-text">
                <div class="ac-cert-specimen-name">
                  <strong>${e(officialKey ? me.name : '高校 / 合作机构')}</strong>
                  ${verifiedMark('me', false, officialRole)}
                  <em class="ac-cert-specimen-tag${officialKey?' is-pending':''}">${officialKey?'审核中':'蓝标示意'}</em>
                </div>
                <p>${e(officialKey ? authStates[officialKey] : '通过审核后，官方蓝标将在主页、帖子、评论与私信全站展示')}</p>
              </div>
            </div>
          </div>
          <span class="ac-cert-specimen-gem" aria-hidden="true">${planetIcon3d('cert-badge-3d', 40)}</span>
        </div>
        <div class="ac-cert-official-list">
          ${officialChannels.map(id=>{
            const m = certMeta[id];
            const pending = Boolean(authStates[id]);
            return `<button class="ac-cert-official-row${pending?' is-pending':''}" type="button" data-act="cert" data-id="${e(id)}">
              <span class="ac-cert-official-art" aria-hidden="true">${planetIcon3d(m.icon, 36)}</span>
              <div class="ac-cert-official-copy">
                <div class="ac-cert-official-head"><strong>${e(m.title)}</strong>${verifiedMark('me', false, m.role)}</div>
                <small>${e(pending ? authStates[id] : m.desc)}</small>
              </div>
              <span class="ac-cert-row-cta${pending?' is-pending':''}">${pending?'待审核':'去申请'}</span>
              <span class="ac-cert-row-chevron" aria-hidden="true">${ic('chevron',15)}</span>
            </button>`;
          }).join('')}
        </div>
      </div>
    </section>

    <p class="ac-cert-footnote">认证信息仅用于核验真实身份，本机预览不上传或留存任何证件照片。</p>
  </div>`;
};
cert = function planetCert(id) {
  const m=certMeta[id]||certMeta.student;
  const label=m.title||certKinds[id]||'身份认证', submitted=authStates[id], isBlue=Boolean(m.isBlue);
  if(submitted)return `<div class="ac-page ac-cert-page">
    ${accountHead(label)}
    <section class="ac-state ac-cert-submitted">
      <div class="ac-cert-submitted-art${isBlue?'':' is-student'}" aria-hidden="true">${isBlue ? planetIcon3d('cert-badge-3d', 64) : ic('idcard',30)}</div>
      <span class="ac-cert-status-badge is-pending">审核中</span>
      <h2>待审核</h2>
      <p class="ac-cert-submitted-org">${e(submitted)}</p>
      <div class="ac-cert-steps${isBlue?'':' is-two'}" aria-label="审核进度">
        <span class="done"><b>1</b>提交信息</span>
        <span class="active"><b>2</b>${isBlue?'人工复核':'核验身份'}</span>
        ${isBlue?'<span><b>3</b>点亮蓝标</span>':''}
      </div>
      <small>${isBlue ? '审核通过后将自动点亮官方蓝标；当前为本机预览，不上传外部系统。' : '核验通过后即可发布与管理个人作品（不含官方蓝标）；当前为本机预览。'}</small>
      ${btn('back','返回认证中心','','','secondary')}
    </section>
  </div>`;
  return `<div class="ac-page ac-cert-page">
    ${accountHead(label)}
    <div class="ac-cert-steps${isBlue?'':' is-two'}" aria-label="申请流程">
      <span class="active"><b>1</b>${isBlue?'填写机构信息':'填写在校信息'}</span>
      <span><b>2</b>${isBlue?'人工复核':'解锁发作品'}</span>
      ${isBlue?'<span><b>3</b>点亮蓝标</span>':''}
    </div>
    <section class="ac-cert-type-banner">
      <span class="${isBlue?'ac-cert-official-art':'ac-cert-student-ic'}" aria-hidden="true">${isBlue ? planetIcon3d(m.icon, 38) : ic('idcard',22)}</span>
      <div class="ac-cert-type-copy">
        <div class="ac-cert-official-head"><h2>${e(label)}</h2>${isBlue ? verifiedMark('me', false, m.role) : '<span class="ac-cert-plain-tag">基础身份</span>'}</div>
        <p>${e(m.desc)}</p>
      </div>
    </section>
    <form class="stack ac-form ac-cert-form" data-form="cert">
      <div class="ac-cert-form-card">
        <label class="field">${e(m.orgLabel)}<input name="org" required maxlength="48" placeholder="${e(m.orgPh)}"></label>
        <label class="field">${e(m.unitLabel)}<input name="unit" required maxlength="48" placeholder="${e(m.unitPh)}"></label>
        <label class="field"><span class="ac-field-label">${e(m.extraLabel)}<small class="ac-field-opt">选填</small></span><input name="badgeTitle" maxlength="32" placeholder="${e(m.extraPh)}"></label>
        <p class="ac-cert-form-note">${isBlue ? '本机预览申请 · 不收集证件照片，提交后可查看蓝标待审核状态。' : '仅核验在校信息以开放作品发布权限，不展示蓝标，也不收集学生证照片。'}</p>
      </div>
      <p class="formerror" role="alert"></p>
      <button class="ac-cert-submit${isBlue?' is-blue':' is-ink'}" type="submit">${e(m.submitText)}${ic('chevron',16)}</button>
    </form>
  </div>`;
};
function accountRow(action,label,symbol,end=''){
  return `<button type="button" class="ac-row sheetrow" data-act="${e(action)}">${ic(symbol,20)}<strong>${e(label)}</strong><small>${e(end)}</small>${ic('chevron',15)}</button>`;
}
function accountPasswordField(name,label,autocomplete){
  return `<div class="ac-password-field"><label class="field" for="ac-${name}">${e(label)}</label><div>
    <input id="ac-${name}" type="password" name="${name}" autocomplete="${autocomplete}" required maxlength="128">
    <button type="button" data-visibility="${name}" aria-label="显示${e(label)}" aria-pressed="false" data-label="${e(label)}">${ic('eye',20)}</button></div></div>`;
}
Object.assign(glyph,{eye:'<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12s-3.5 6.5-9.5 6.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>'});
root.addEventListener('click',ev=>{
  const b=ev.target.closest('button[data-visibility]');
  if(!b)return;
  const input=b.parentElement.querySelector('input'),show=input.type==='password';
  input.type=show?'text':'password';b.setAttribute('aria-pressed',String(show));
  b.setAttribute('aria-label',(show?'隐藏':'显示')+b.dataset.label);
});
settingsPage = function planetSettings(page) {
  let content,title;
  if(page==='settings'){
    title='设置';content=`<div class="ac-setting-scene" aria-hidden="true">${accountArt('hero')}</div><div class="settings-wrap ac-groups">
      <section class="settings-block"><h2>账号与通知</h2>
      ${accountRow('password','修改密码','lock',localSession.verifier?'已设置':'设置本机密码')}${accountRow('preferences','通知设置','bell')}</section>
      <section class="settings-block"><h2>帮助与反馈</h2>${accountRow('opinion','意见反馈','note')}</section>
      ${btn('session','退出登录','logout','','logout-button')}</div>`;
  }else if(page==='preferences'){
    title='通知设置';const icons={message:'chat',reply:'forum',news:'trend'};
    content=`${accountSummary('接收哪些提醒','','discussion')}<section class="settings-block ac-switches">${Object.entries(preferenceNames).map(([k,name])=>
      `<button type="button" class="switch-row" role="switch" aria-checked="${preferences[k]}" data-act="preference" data-id="${k}">${ic(icons[k],20)}<span>${e(name)}</span><i aria-hidden="true"></i></button>`).join('')}
      <p class="form-note">偏好保存在本机。系统推送待接入。</p></section>`;
  }else if(page==='password'){
    const exists=Boolean(localSession.verifier);title=exists?'修改密码':'设置本机密码';
    content=`${accountSummary('本机账号','用于重新进入这台设备。','hero')}<form class="stack ac-panel ac-form" data-form="password">
      ${exists?accountPasswordField('current','当前密码','current-password'):''}${accountPasswordField('next','新密码（至少 8 位）','new-password')}${accountPasswordField('repeat','再次输入新密码','new-password')}
      <p class="formerror" role="alert"></p><button type="submit" class="primary">保存密码</button></form>`;
  }else if(page==='opinion'){
    title='意见反馈';content=`${accountSummary('给灵感星球留言','','scribe')}<div class="ac-groups"><form class="stack ac-form ac-panel" data-form="opinion"><label class="field">意见内容<textarea name="text" required maxlength="800" placeholder="哪里用起来不顺手？"></textarea></label>
      <div class="ac-feedback-foot"><small>反馈记录保存在本机。</small><button type="submit" class="primary">保存反馈</button></div><p class="formerror" role="alert"></p></form>
      ${opinions.length?`<section class="ac-panel"><h2>我的反馈</h2>${opinions.map(x=>`<div class="opinion-row"><small>${e(shortTime(x.time))} · 已保存</small><p>${e(x.text)}</p></div>`).join('')}</section>`:''}</div>`;
  }else{
    title='退出登录';content=`<section class="ac-state ac-panel ac-confirm">${accountArt('pose-wave')}<h2>退出 ${e(me.name)} 的本机会话？</h2><p>重新进入后，可以继续查看你的作品和草稿。</p>
    <div class="detail-tools">${btn('back','取消','','','secondary')}${btn('confirm-logout','退出登录','logout','','primary')}</div></section>`;
  }
  return `<div class="ac-page">${accountHead(title)}${content}</div>`;
};
guidancePage=function planetGuidance(p){
  const item=candidates.get(p.id);
  return `<div class="ac-page">${accountHead('指导记录')}<div class="ac-workstage">${readingWorkContext(p)}${accountArt('reader')}</div>
  <form class="stack ac-form" data-form="guidance"><div class="ac-panel"><label class="field">指导意见<textarea name="note" required maxlength="800" placeholder="写下需要改进或复测的地方">${e(item.note)}</textarea></label>
  <div class="ac-fields-pair"><label class="field">复测日期<input type="date" name="due" value="${e(item.due)}"></label><label class="field">跟进状态<select name="status">${selectOpts(guidanceStates,item.status)}</select></label></div></div>
  <p class="formerror" role="alert"></p><button type="submit" class="primary">保存指导记录</button>${btn('remove-candidate','移出候选夹','',p.id,'ghost')}</form></div>`;
};
const accountOriginalProject=projectCard;
projectCard=function planetProjectCard(p){
  const doc=document.createElement('template');doc.innerHTML=accountOriginalProject(p);doc.content.querySelector('.bar')?.remove();
  const paper=doc.content.querySelector('.project-paper');
  if(paper){
    paper.querySelector('.meta').textContent='河北地质大学 · 灵感星球';
    const title=paper.querySelector('h2');title.insertAdjacentHTML('beforebegin',`<div class="ac-paper-cover">${cover(p,true)}</div>`);
  }
  return `<div class="ac-page ac-project">${accountHead('校内项目卡')}${doc.innerHTML}</div>`;
};
const loginIcons={
  user:'<svg class="ac-login-ic" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8.2" r="3.7"/><path d="M5.2 19.4c1.3-3.1 4-4.7 6.8-4.7s5.5 1.6 6.8 4.7"/></svg>',
  shield:'<svg class="ac-login-ic" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.2 19 6v5.4c0 4.5-2.9 7.8-7 9.4-4.1-1.6-7-4.9-7-9.4V6l7-2.8Z"/><path d="m9.1 11.9 2.1 2.1 3.9-4.1"/></svg>'
};
const loginUi={mode:'password',account:'',code:'',agree:true,countdown:0,codeSent:false,notice:'',timer:0};
function clearLoginTimer(){
  if(loginUi.timer){clearInterval(loginUi.timer);loginUi.timer=0;}
}
function syncLoginSendButton(){
  const sendBtn=body.querySelector('button[data-login-send]');
  if(!sendBtn){clearLoginTimer();return;}
  sendBtn.disabled=loginUi.countdown>0;
  sendBtn.textContent=loginUi.countdown>0?`${loginUi.countdown}s 后重发`:'获取验证码';
}
function loginNoticeCopy(kind){
  if(kind==='terms')return '《用户协议》说明：灵感星球当前为本机预览环境，账号会话与作品草稿均仅保存在当前浏览器本地。';
  if(kind==='privacy')return '《隐私政策》说明：本机预览不上传账号、密码或个人创作数据，可随时在“设置”中管理本机会话。';
  if(kind==='register')return localSession.verifier?`本机预览已内置账号“${me.name}”，输入当前本机密码即可进入灵感星球。`:`本机预览已内置演示账号“${me.name}”，无需单独注册，直接点击“登录”即可进入。`;
  return localSession.verifier?'当前密码仅保存在本机浏览器存储中，如需重置可清除当前站点本地数据后重新预览。':'当前本机预览账号尚未设置密码，直接点击“登录”即可进入灵感星球。';
}
function mountLoginMarkup(){
  const isCode=loginUi.mode==='code';
  body.innerHTML=`<div class="ac-page ac-login">
  <section class="ac-login-hero" aria-label="灵感星球欢迎横幅">
    <div class="ac-login-slogan"><span>让每一次创作</span><span>都被看见</span></div>
    <div class="ac-login-mascot">${accountArt('pose-login-welcome')}</div>
  </section>
  <section class="ac-login-sheet login-card">
    <header class="ac-login-heading">
      <h1><span>嗨！</span><span>欢迎来到灵感星球</span></h1>
      <span class="ac-login-accent" aria-hidden="true"></span>
    </header>
    <form data-form="login" data-login-mode="${isCode?'code':'password'}" class="ac-form ac-login-form" novalidate>
      <label class="ac-login-pill">
        <span class="ac-login-icon" aria-hidden="true">${loginIcons.user}</span>
        <input type="text" name="account" autocomplete="username" maxlength="48" placeholder="请输入校园账号 / 手机号" aria-label="校园账号或手机号" value="${e(loginUi.account)}">
      </label>
      <div class="ac-login-pill ac-login-pill-auth">
        <span class="ac-login-icon" aria-hidden="true">${loginIcons.shield}</span>
        ${isCode
          ?`<input type="text" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="请输入验证码" aria-label="登录验证码" value="${e(loginUi.code)}">
            <button type="button" class="ac-login-inline-btn" data-login-send ${loginUi.countdown>0?'disabled':''}>${loginUi.countdown>0?`${loginUi.countdown}s 后重发`:'获取验证码'}</button>`
          :`<input type="password" name="current" autocomplete="current-password" maxlength="128" placeholder="请输入登录密码" aria-label="登录密码">
            <button type="button" class="ac-login-inline-btn" data-login-mode-toggle="code">验证码登录</button>`}
      </div>
      ${isCode
        ?`<div class="ac-login-mode-row">
            <span class="ac-login-mode-tip">${loginUi.codeSent?'本机演示码：123456（仅本地）':'本机预览不发送真实短信'}</span>
            <button type="button" class="ac-login-inline-link" data-login-mode-toggle="password">密码登录</button>
          </div>`:''}
      <p class="formerror ac-login-error" role="alert"></p>
      <button type="submit" class="primary ac-login-submit">登录</button>
      <div class="ac-login-agree-row">
        <label class="ac-login-agree-check">
          <input type="checkbox" name="agree" ${loginUi.agree?'checked':''}>
          <span class="ac-login-radio" aria-hidden="true"></span>
          <span class="ac-login-agree-text">我已阅读并同意</span>
        </label>
        <button type="button" class="ac-login-doc-link" data-login-notice="terms">《用户协议》</button>
        <span class="ac-login-agree-sep">和</span>
        <button type="button" class="ac-login-doc-link" data-login-notice="privacy">《隐私政策》</button>
      </div>
      <p class="ac-login-notice" role="status"${loginUi.notice?'':' hidden'}>${e(loginUi.notice)}</p>
    </form>
    <footer class="ac-login-foot">
      <button type="button" class="ac-login-foot-btn" data-login-notice="register">注册账号</button>
      <span class="ac-login-foot-sep" aria-hidden="true">|</span>
      <button type="button" class="ac-login-foot-btn" data-login-notice="forgot">忘记密码</button>
    </footer>
  </section></div>`;
}
renderLogin=function planetLogin(){
  clearLoginTimer();
  loginUi.mode='password';loginUi.code='';loginUi.agree=true;loginUi.countdown=0;loginUi.codeSent=false;loginUi.notice='';
  root.dataset.page='login';actionBar.hidden=true;body.dataset.viewKey='login';body.scrollTop=0;
  planetRouteShell.sync();
  mountLoginMarkup();
};
body.addEventListener('input',ev=>{
  const form=ev.target.closest('form[data-form="login"]');
  if(!form)return;
  if(ev.target.name==='account')loginUi.account=ev.target.value;
  if(ev.target.name==='code')loginUi.code=ev.target.value;
  err('');
});
body.addEventListener('change',ev=>{
  const form=ev.target.closest('form[data-form="login"]');
  if(!form||ev.target.name!=='agree')return;
  loginUi.agree=ev.target.checked;
  if(loginUi.agree)err('');
});
body.addEventListener('click',ev=>{
  const loginBox=ev.target.closest('.ac-login');
  if(!loginBox)return;
  const toggle=ev.target.closest('button[data-login-mode-toggle]');
  if(toggle){
    loginUi.mode=toggle.dataset.loginModeToggle==='code'?'code':'password';
    if(loginUi.mode==='password')clearLoginTimer();
    loginUi.notice='';
    mountLoginMarkup();
    body.querySelector(`form[data-form="login"] [name="${loginUi.mode==='code'?'code':'current'}"]`)?.focus();
    return;
  }
  const send=ev.target.closest('button[data-login-send]');
  if(send){
    if(loginUi.countdown>0)return;
    loginUi.codeSent=true;loginUi.countdown=60;
    const tip=body.querySelector('.ac-login-mode-tip');
    if(tip)tip.textContent='本机演示码：123456（仅本地）';
    syncLoginSendButton();
    clearLoginTimer();
    loginUi.timer=setInterval(()=>{
      loginUi.countdown=Math.max(0,loginUi.countdown-1);
      if(loginUi.countdown===0)clearLoginTimer();
      syncLoginSendButton();
    },1000);
    err('');
    return;
  }
  const noticeBtn=ev.target.closest('button[data-login-notice]');
  if(noticeBtn){
    loginUi.notice=loginNoticeCopy(noticeBtn.dataset.loginNotice);
    const box=body.querySelector('.ac-login-notice');
    if(box){box.textContent=loginUi.notice;box.hidden=false;}
  }
});
mentorPage=function planetMentors(){
  if(!candidates.size)return `<div class="ac-page">${accountHead('导师候选夹')}<section class="ac-state mentor-empty">${accountArt('folder')}<h2>还没有候选作品</h2><p>从作品档案加入候选，开始第一条指导记录。</p>${btn('profile-plaza','浏览作品广场','arrow','','primary')}</section></div>`;
  return `<div class="ac-page">${accountHead('导师候选夹')}<div class="ac-mentor-intro"><span>指导意见、复测日期和授权项目卡</span>${accountArt('hero')}</div>
    <div class="candidate-list">${[...candidates].reverse().map(([id,rec])=>{const work=getP(id);if(!work)return '';return `<article class="candidate-card">
    <div class="ac-candidate-work"><span class="ac-candidate-cover">${cover(work)}</span><div><span class="version-tag">${e(rec.status)}</span><h2>${e(work.title)}</h2><small>${e(work.college)} · v${e(versionOf(work))}</small></div></div>
    <div class="ac-candidate-note"><p>${ic('note',18)} ${e(rec.note||'还没有指导意见')}</p><p>${ic('clock',17)} ${e(rec.due?'复测日期 '+rec.due:'尚未约定复测日期')}</p></div>
    <div class="detail-tools">${btn('guidance','编辑指导意见','note',id,'secondary')}${btn('open','作品档案','folder',id,'ghost')}${work.exportAllowed?btn('project-card','预览项目卡','file',id,'ghost'):'<span>待作者授权导出</span>'}</div></article>`}).join('')}</div></div>`;
};
