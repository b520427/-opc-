(function () {
  'use strict';

  const PA = window.PlanetAdmin;
  const {
    ICONS, NAV_GROUPS, state, getNavMeta, hasPerm, esc, toast, api,
    setToken, closeDrawer, closeModal, DENSITY_KEY,
  } = PA;

  const elLoginView = document.getElementById('login-view');
  const elAppShell = document.getElementById('app-shell');
  const elNavMenu = document.getElementById('nav-menu');
  const elTabList = document.getElementById('tab-list');
  const elBreadcrumb = document.getElementById('breadcrumb');
  const elWorkspace = document.getElementById('workspace');
  const elAlertsBtn = document.getElementById('alerts-btn');
  const elAlertsPop = document.getElementById('alerts-popover');
  const elCmdBackdrop = document.getElementById('cmd-backdrop');
  const elCmdPalette = document.getElementById('cmd-palette');
  const elCmdInput = document.getElementById('cmd-input');
  const elCmdList = document.getElementById('cmd-list');

  function setDensity(mode) {
    const valid = ['compact', 'default', 'comfortable'].includes(mode) ? mode : 'default';
    state.density = valid;
    document.body.setAttribute('data-density', valid);
    localStorage.setItem(DENSITY_KEY, valid);
    document.querySelectorAll('[data-density-set]').forEach((btn) => {
      btn.classList.toggle('is-active', btn.dataset.densitySet === valid);
    });
  }

  function getPermittedItems() {
    const out = [];
    for (const grp of NAV_GROUPS) {
      for (const item of grp.items) {
        if (hasPerm(item.perm)) out.push({ ...item, groupTitle: grp.title });
      }
    }
    return out;
  }

  function badgeCountFor(key) {
    const b = state.badges || {};
    if (key === 'pendingWorks') return Number(b.pendingWorks || 0);
    if (key === 'pendingCerts') return Number(b.pendingCerts || 0);
    if (key === 'openGov') return Number(b.openReports || 0) + Number(b.openOpinions || 0);
    return 0;
  }

  function renderSidebar() {
    let html = '';
    for (const grp of NAV_GROUPS) {
      const visible = grp.items.filter((it) => hasPerm(it.perm));
      if (!visible.length) continue;
      html += `<div class="nav-group"><div class="nav-group-title">${esc(grp.title)}</div>`;
      for (const item of visible) {
        const active = state.currentView === item.id ? 'is-active' : '';
        const cnt = item.badgeKey ? badgeCountFor(item.badgeKey) : 0;
        html += `
          <button type="button" class="nav-item ${active}" data-nav-id="${esc(item.id)}" title="${esc(item.label)}">
            <span class="nav-icon">${ICONS[item.id] || ''}</span>
            <span class="nav-label">${esc(item.label)}</span>
            ${cnt > 0 ? `<span class="nav-badge">${cnt}</span>` : ''}
          </button>
        `;
      }
      html += '</div>';
    }
    elNavMenu.innerHTML = html;
  }

  function renderTabbar() {
    elTabList.innerHTML = state.openTabs.map((id) => {
      const meta = getNavMeta(id);
      if (!meta) return '';
      const active = state.currentView === id ? 'is-active' : '';
      const closeBtn = meta.pinned ? '' : `<span class="tab-close" role="button" tabindex="0" data-close-tab="${esc(id)}" aria-label="关闭 ${esc(meta.label)}">×</span>`;
      return `<button type="button" class="tab-chip ${active}" data-open-tab="${esc(id)}"><span>${esc(meta.label)}</span>${closeBtn}</button>`;
    }).join('');
  }

  function renderBreadcrumb() {
    const meta = getNavMeta(state.currentView);
    if (!meta) return;
    elBreadcrumb.innerHTML = `
      <span class="crumb-group">${esc(meta.groupTitle)}</span>
      <span class="crumb-sep">/</span>
      <span class="crumb-page">${esc(meta.label)}</span>
    `;
  }

  function renderAlerts() {
    const b = state.badges || {};
    const rows = [
      { label: '待审核作品', count: Number(b.pendingWorks || 0), view: 'works', perm: 'works:view' },
      { label: '待审批身份/蓝标认证', count: Number(b.pendingCerts || 0), view: 'certifications', perm: 'certs:review' },
      { label: '待处置违规举报', count: Number(b.openReports || 0), view: 'governance', perm: 'governance:handle' },
      { label: '待回复平台意见', count: Number(b.openOpinions || 0), view: 'governance', perm: 'governance:handle' },
    ].filter((r) => hasPerm(r.perm));
    const total = rows.reduce((acc, r) => acc + r.count, 0);
    const badgeEl = document.getElementById('alerts-badge');
    badgeEl.textContent = String(total);
    badgeEl.classList.toggle('hidden', total === 0);
    document.getElementById('alerts-total-text').textContent = `${total} 项待处理`;
    document.getElementById('alerts-list').innerHTML = rows.map((r) => `
      <button type="button" class="alert-row" data-alert-nav="${esc(r.view)}">
        <span>${esc(r.label)}</span>
        <span class="tag ${r.count > 0 ? 'tag-warn' : 'tag-ok'} tabular">${r.count}</span>
      </button>
    `).join('') || '<div class="empty-state" style="padding:16px;">暂无待办权限项</div>';
  }

  function syncProfileHeader() {
    const admin = state.admin || {};
    const role = state.adminRole || {};
    document.getElementById('user-avatar').textContent = admin.initial || (admin.name ? admin.name[0] : '管');
    document.getElementById('user-name').textContent = admin.name || admin.username || '管理员';
    document.getElementById('user-role-tag').textContent = role.name || role.code || '管理员';
    document.getElementById('sidebar-role-name').textContent = role.name || role.code || '管理员';
    document.getElementById('sidebar-perm-count').textContent = `${state.permissions.length} 项权限已授权`;
  }

  async function refreshBadges() {
    if (!state.token) return;
    try {
      const ctx = await api('/api/v1/admin/me/permissions');
      state.admin = ctx.admin;
      state.adminRole = ctx.adminRole || {};
      state.permissions = ctx.permissions || [];
      state.badges = ctx.badges || {};
      syncProfileHeader();
      renderSidebar();
      renderAlerts();
    } catch (_err) {
      // handled by api() onUnauthorized if 401
    }
  }

  let renderSeq = 0;
  async function renderCurrentView() {
    const mySeq = ++renderSeq;
    const viewId = state.currentView;
    const meta = getNavMeta(viewId);
    if (!meta || !hasPerm(meta.perm)) {
      elWorkspace.innerHTML = `<div class="card"><div class="empty-state">当前角色（${esc(state.adminRole.name || '')}）无权访问模块「${esc(meta ? meta.label : viewId)}」</div></div>`;
      return;
    }
    renderSidebar();
    renderTabbar();
    renderBreadcrumb();

    elWorkspace.innerHTML = '<div class="card"><div class="empty-state">正在加载业务与实时数据...</div></div>';
    const renderer = PA.views[viewId];
    if (!renderer) {
      elWorkspace.innerHTML = `<div class="card"><div class="empty-state">未注册视图：${esc(viewId)}</div></div>`;
      return;
    }
    const root = document.createElement('div');
    root.className = 'view-root';
    try {
      await renderer(root);
      if (mySeq !== renderSeq) return;
      elWorkspace.innerHTML = '';
      elWorkspace.appendChild(root);
      elWorkspace.scrollTop = 0;
    } catch (err) {
      if (mySeq !== renderSeq) return;
      elWorkspace.innerHTML = `
        <div class="card">
          <div class="card-body">
            <div style="font-weight:600;color:var(--danger);margin-bottom:6px;">加载「${esc(meta.label)}」失败</div>
            <div class="text-secondary" style="margin-bottom:12px;">${esc(err && err.message ? err.message : '未知错误')}</div>
            <button type="button" class="btn btn-primary btn-sm" id="btn-retry-view">重试加载</button>
          </div>
        </div>
      `;
      const retry = document.getElementById('btn-retry-view');
      if (retry) retry.addEventListener('click', () => renderCurrentView());
    }
  }

  function navigate(viewId) {
    const meta = getNavMeta(viewId);
    if (!meta) return;
    if (!hasPerm(meta.perm)) {
      toast(`当前角色缺少权限 ${meta.perm}，无法打开「${meta.label}」`, 'warn');
      return;
    }
    state.currentView = viewId;
    if (!state.openTabs.includes(viewId)) {
      state.openTabs.push(viewId);
    }
    window.location.hash = viewId;
    elAlertsPop.classList.add('hidden');
    renderCurrentView();
  }

  function closeTab(viewId) {
    const meta = getNavMeta(viewId);
    if (meta && meta.pinned) return;
    const idx = state.openTabs.indexOf(viewId);
    if (idx === -1) return;
    state.openTabs.splice(idx, 1);
    if (state.currentView === viewId) {
      const fallback = state.openTabs[Math.max(0, idx - 1)] || 'dashboard';
      state.currentView = fallback;
      window.location.hash = fallback;
      renderCurrentView();
    } else {
      renderTabbar();
    }
  }

  /* ---------- Command Palette (Ctrl+K) ---------- */
  function getCommandItems(query) {
    const q = (query || '').trim().toLowerCase();
    const items = getPermittedItems().map((it) => ({
      type: 'nav',
      id: it.id,
      title: it.label,
      sub: `${it.groupTitle} · ${it.perm}`,
    }));
    if (hasPerm('ops:maintain')) {
      items.push({ type: 'action', id: 'hot_backup', title: '执行 SQLite 在线热备份', sub: 'SRE 快捷运维动作' });
    }
    if (hasPerm('security:view')) {
      items.push({ type: 'action', id: 'sec_scan', title: '打开全端口与全路由安全核查', sub: '实时扫描端口与端点鉴权' });
    }
    items.push({ type: 'action', id: 'refresh', title: '刷新当前页面数据', sub: '重新拉取最新状态' });
    if (!q) return items;
    return items.filter((it) => it.title.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q) || it.id.includes(q));
  }

  function renderCommandList(query) {
    const list = getCommandItems(query);
    elCmdList.innerHTML = list.map((it, idx) => `
      <button type="button" class="cmd-item ${idx === 0 ? 'is-selected' : ''}" data-cmd-type="${esc(it.type)}" data-cmd-id="${esc(it.id)}">
        <span>${esc(it.title)}</span>
        <span class="cmd-item-sub mono">${esc(it.sub)}</span>
      </button>
    `).join('') || '<div class="empty-state" style="padding:20px;">未匹配到可用模块或运维命令</div>';
  }

  function openCmdPalette() {
    elCmdBackdrop.classList.remove('hidden');
    elCmdPalette.classList.remove('hidden');
    elCmdInput.value = '';
    renderCommandList('');
    elCmdInput.focus();
  }

  function closeCmdPalette() {
    elCmdBackdrop.classList.add('hidden');
    elCmdPalette.classList.add('hidden');
  }

  async function executeCommand(type, id) {
    closeCmdPalette();
    if (type === 'nav') {
      navigate(id);
      return;
    }
    if (id === 'refresh') {
      await refreshBadges();
      await renderCurrentView();
    } else if (id === 'sec_scan') {
      navigate('security');
    } else if (id === 'hot_backup') {
      const res = await api('/api/v1/admin/ops/database/backup', { method: 'POST' });
      toast(`热备份完成：${res.filename}`, 'ok');
      if (state.currentView === 'ops_db_jobs') renderCurrentView();
    }
  }

  /* ---------- Auth & Session Lifecycle ---------- */
  function showLogin(errorMsg) {
    closeDrawer();
    closeModal();
    closeCmdPalette();
    elAppShell.classList.add('hidden');
    elLoginView.classList.remove('hidden');
    const errBox = document.getElementById('login-error');
    if (errorMsg) {
      errBox.textContent = errorMsg;
      errBox.classList.remove('hidden');
    } else {
      errBox.classList.add('hidden');
    }
  }

  async function enterConsole() {
    const ctx = await api('/api/v1/admin/me/permissions');
    state.admin = ctx.admin;
    state.adminRole = ctx.adminRole || {};
    state.permissions = ctx.permissions || [];
    state.badges = ctx.badges || {};

    elLoginView.classList.add('hidden');
    elAppShell.classList.remove('hidden');
    syncProfileHeader();
    renderAlerts();

    const hashView = window.location.hash.replace(/^#/, '').trim();
    const permitted = getPermittedItems();
    const initial = (hashView && permitted.some((i) => i.id === hashView))
      ? hashView
      : (permitted[0] ? permitted[0].id : 'dashboard');
    state.openTabs = ['dashboard'];
    if (initial !== 'dashboard') state.openTabs.push(initial);
    state.currentView = initial;
    await renderCurrentView();
  }

  PA.navigate = navigate;
  PA.renderCurrentView = renderCurrentView;
  PA.refreshBadges = refreshBadges;
  PA.onUnauthorized = function (reason) {
    setToken('');
    showLogin(reason || '登录会话已失效，请重新登录');
  };

  async function checkApiHealth() {
    const loginTxt = document.getElementById('login-health-text');
    const pill = document.getElementById('api-status-pill');
    try {
      const res = await api('/api/v1/health', { noAuth: true });
      if (loginTxt) loginTxt.textContent = `服务运行正常 · v${res.version || '2.0.0'}`;
      if (pill) pill.innerHTML = `<span class="status-dot status-dot-ok" aria-hidden="true"></span><span class="mono">API 正常 · v${esc(res.version || '2.0')}</span>`;
    } catch (_err) {
      if (loginTxt) loginTxt.textContent = '无法连接后端 API，请检查 8000 端口';
      if (pill) pill.innerHTML = '<span class="status-dot status-dot-danger" aria-hidden="true"></span><span class="mono">API 异常</span>';
    }
  }

  /* ---------- Event Wiring ---------- */
  document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('login-username').value.trim();
    const password = document.getElementById('login-password').value;
    const errBox = document.getElementById('login-error');
    const submitBtn = document.getElementById('login-submit');
    errBox.classList.add('hidden');
    submitBtn.disabled = true;
    submitBtn.textContent = '正在校验身份与权限...';
    try {
      const res = await api('/api/v1/auth/login', {
        method: 'POST',
        body: { username, password },
        noAuth: true,
      });
      if (!res.user || res.user.role !== 'admin') {
        throw new Error('该账号无后台管理员角色，无法进入控制台');
      }
      setToken(res.accessToken);
      await enterConsole();
      toast(`欢迎回来，${res.user.name}`, 'ok');
    } catch (err) {
      errBox.textContent = err.message || '登录失败';
      errBox.classList.remove('hidden');
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = '登录控制台';
    }
  });

  document.getElementById('toggle-password').addEventListener('click', (e) => {
    const inp = document.getElementById('login-password');
    const isPw = inp.type === 'password';
    inp.type = isPw ? 'text' : 'password';
    e.currentTarget.textContent = isPw ? '隐藏' : '显示';
  });

  document.querySelectorAll('[data-demo-user]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.getElementById('login-username').value = btn.dataset.demoUser;
      document.getElementById('login-password').value = btn.dataset.demoPass;
      toast(`已填充演示账号：${btn.dataset.demoUser}`, 'info');
    });
  });

  elNavMenu.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-nav-id]');
    if (btn) navigate(btn.dataset.navId);
  });

  elTabList.addEventListener('click', (e) => {
    const closeEl = e.target.closest('[data-close-tab]');
    if (closeEl) {
      e.stopPropagation();
      closeTab(closeEl.dataset.closeTab);
      return;
    }
    const chip = e.target.closest('[data-open-tab]');
    if (chip) navigate(chip.dataset.openTab);
  });

  document.getElementById('tab-refresh').addEventListener('click', async () => {
    await refreshBadges();
    await renderCurrentView();
    toast('已刷新当前页面数据', 'info');
  });

  document.getElementById('tab-close-others').addEventListener('click', () => {
    const keep = ['dashboard'];
    if (state.currentView !== 'dashboard') keep.push(state.currentView);
    state.openTabs = keep;
    renderTabbar();
  });

  document.getElementById('sidebar-toggle').addEventListener('click', () => {
    state.collapsed = !state.collapsed;
    elAppShell.classList.toggle('is-collapsed', state.collapsed);
  });

  document.querySelectorAll('[data-density-set]').forEach((btn) => {
    btn.addEventListener('click', () => setDensity(btn.dataset.densitySet));
  });

  elAlertsBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    elAlertsPop.classList.toggle('hidden');
  });

  elAlertsPop.addEventListener('click', (e) => {
    const row = e.target.closest('[data-alert-nav]');
    if (row) navigate(row.dataset.alertNav);
  });

  document.addEventListener('click', (e) => {
    if (!elAlertsPop.classList.contains('hidden') && !e.target.closest('.popover-anchor')) {
      elAlertsPop.classList.add('hidden');
    }
  });

  document.getElementById('logout-btn').addEventListener('click', async () => {
    try {
      await api('/api/v1/auth/logout', { method: 'POST' });
    } catch (_err) {
      // ignore logout error
    }
    setToken('');
    showLogin('');
    toast('已安全退出当前管理会话', 'info');
  });

  document.getElementById('drawer-close').addEventListener('click', closeDrawer);
  document.getElementById('drawer-backdrop').addEventListener('click', closeDrawer);
  document.getElementById('modal-close').addEventListener('click', closeModal);
  document.getElementById('modal-backdrop').addEventListener('click', closeModal);

  document.getElementById('cmd-trigger').addEventListener('click', openCmdPalette);
  elCmdBackdrop.addEventListener('click', closeCmdPalette);
  elCmdInput.addEventListener('input', () => renderCommandList(elCmdInput.value));
  elCmdInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      const first = elCmdList.querySelector('.cmd-item');
      if (first) executeCommand(first.dataset.cmdType, first.dataset.cmdId);
    }
  });
  elCmdList.addEventListener('click', (e) => {
    const item = e.target.closest('.cmd-item');
    if (item) executeCommand(item.dataset.cmdType, item.dataset.cmdId);
  });

  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      if (!elAppShell.classList.contains('hidden')) {
        e.preventDefault();
        if (elCmdPalette.classList.contains('hidden')) openCmdPalette();
        else closeCmdPalette();
      }
    } else if (e.key === 'Escape') {
      if (!elCmdPalette.classList.contains('hidden')) closeCmdPalette();
      else if (!document.getElementById('modal').classList.contains('hidden')) closeModal();
      else if (!document.getElementById('drawer').classList.contains('hidden')) closeDrawer();
    }
  });

  /* ---------- Bootstrap ---------- */
  (async function init() {
    setDensity(state.density);
    checkApiHealth();
    if (state.token) {
      try {
        await enterConsole();
        return;
      } catch (_err) {
        setToken('');
      }
    }
    showLogin('');
  })();
})();
