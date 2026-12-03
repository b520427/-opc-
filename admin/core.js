(function () {
  'use strict';

  const TOKEN_KEY = 'planet_admin_token_v2';
  const DENSITY_KEY = 'planet_admin_density';

  const ICONS = {
    dashboard: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="3" width="8" height="5" rx="1.5"/><rect x="13" y="10" width="8" height="11" rx="1.5"/><rect x="3" y="13" width="8" height="8" rx="1.5"/></svg>',
    analytics: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/></svg>',
    works: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2L3 7l9 5 9-5-9-5z"/><path d="M3 12l9 5 9-5"/><path d="M3 17l9 5 9-5"/></svg>',
    certifications: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2l7 4v5c0 5-3.2 8.7-7 10-3.8-1.3-7-5-7-10V6l7-4z"/><path d="m9 12 2 2 4-4"/></svg>',
    community: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    announcements: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11v2a2 2 0 0 0 2 2h2l5 4V5L7 9H5a2 2 0 0 0-2 2z"/><path d="M16 8.5a4 4 0 0 1 0 7"/><path d="M19 6a7.5 7.5 0 0 1 0 12"/></svg>',
    governance: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/></svg>',
    organizations: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="10" height="17" rx="1"/><path d="M13 9h7a1 1 0 0 1 1 1v11h-8"/><path d="M7 8h2M7 12h2M7 16h2M16 13h2M16 17h2"/></svg>',
    users: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    rbac: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="15" r="4"/><path d="M10.85 12.15 19 4"/><path d="m18 5 2 2"/><path d="m15 8 2 2"/></svg>',
    ops: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="22 12 18 12 15 20 9 4 6 12 2 12"/></svg>',
    ops_db_jobs: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 11v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/></svg>',
    security: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/><circle cx="12" cy="16" r="1"/></svg>',
    settings: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
    audit: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>',
  };

  const NAV_GROUPS = [
    {
      title: '概览与数据',
      items: [
        { id: 'dashboard', label: '工作台总览', perm: 'dashboard:view', pinned: true },
        { id: 'analytics', label: 'BI 数据分析', perm: 'analytics:view' },
      ],
    },
    {
      title: '内容与运营',
      items: [
        { id: 'works', label: '作品审核与管理', perm: 'works:view', badgeKey: 'pendingWorks' },
        { id: 'certifications', label: '身份与蓝标认证', perm: 'certs:review', badgeKey: 'pendingCerts' },
        { id: 'community', label: '论坛与评论治理', perm: 'community:moderate' },
        { id: 'announcements', label: '首页公告配置', perm: 'announcements:manage' },
        { id: 'governance', label: '举报与意见工单', perm: 'governance:handle', badgeKey: 'openGov' },
      ],
    },
    {
      title: '组织与权限',
      items: [
        { id: 'organizations', label: '多租户组织管理', perm: 'orgs:manage' },
        { id: 'users', label: '用户与账号中心', perm: 'users:manage' },
        { id: 'rbac', label: '角色与权限矩阵', perm: 'rbac:manage' },
      ],
    },
    {
      title: '系统运维 SRE',
      items: [
        { id: 'ops', label: '服务监控与遥测', perm: 'ops:view' },
        { id: 'ops_db_jobs', label: '数据库备份与作业', perm: 'ops:view' },
      ],
    },
    {
      title: '安全与配置',
      items: [
        { id: 'security', label: '端口与安全核查', perm: 'security:view' },
        { id: 'settings', label: '系统参数与开关', perm: 'settings:manage' },
        { id: 'audit', label: '不可变审计日志', perm: 'audit:view' },
      ],
    },
  ];

  const state = {
    token: localStorage.getItem(TOKEN_KEY) || '',
    admin: null,
    adminRole: { code: '', name: '', description: '' },
    permissions: [],
    badges: { pendingWorks: 0, pendingCerts: 0, openReports: 0, openOpinions: 0 },
    currentView: 'dashboard',
    openTabs: ['dashboard'],
    density: localStorage.getItem(DENSITY_KEY) || 'default',
    collapsed: false,
  };

  function getNavMeta(viewId) {
    for (const grp of NAV_GROUPS) {
      for (const item of grp.items) {
        if (item.id === viewId) return { ...item, groupTitle: grp.title };
      }
    }
    return null;
  }

  function hasPerm(code) {
    if (!code) return true;
    return state.permissions.includes(code);
  }

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function fmtTime(ms) {
    if (!ms) return '-';
    const d = new Date(Number(ms));
    if (Number.isNaN(d.getTime())) return '-';
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function fmtDate(ms) {
    if (!ms) return '-';
    const d = new Date(Number(ms));
    if (Number.isNaN(d.getTime())) return '-';
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function fmtBytes(bytes) {
    const num = Number(bytes || 0);
    if (num < 1024) return `${num} B`;
    if (num < 1024 * 1024) return `${(num / 1024).toFixed(1)} KB`;
    if (num < 1024 ** 3) return `${(num / (1024 * 1024)).toFixed(2)} MB`;
    return `${(num / (1024 ** 3)).toFixed(2)} GB`;
  }

  function fmtDuration(seconds) {
    const sec = Math.max(0, Math.floor(Number(seconds || 0)));
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    if (h > 0) return `${h}h ${m}m`;
    if (m > 0) return `${m}m ${s}s`;
    return `${s}s`;
  }

  function tag(label, tone = 'muted') {
    return `<span class="tag tag-${tone}">${esc(label)}</span>`;
  }

  function toast(message, tone = 'info') {
    const stack = document.getElementById('toast-stack');
    if (!stack) return;
    const el = document.createElement('div');
    el.className = `toast is-${tone}`;
    const dotTone = tone === 'ok' ? 'ok' : tone === 'danger' ? 'danger' : tone === 'warn' ? 'warn' : 'muted';
    el.innerHTML = `<span class="status-dot status-dot-${dotTone}"></span><span>${esc(message)}</span>`;
    stack.appendChild(el);
    window.setTimeout(() => {
      el.remove();
    }, 3200);
  }

  function setToken(token) {
    state.token = token || '';
    if (state.token) {
      localStorage.setItem(TOKEN_KEY, state.token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  async function api(path, opts = {}) {
    const headers = Object.assign({ Accept: 'application/json' }, opts.headers || {});
    if (state.token && !opts.noAuth) {
      headers.Authorization = `Bearer ${state.token}`;
    }
    let body = opts.body;
    if (body && typeof body === 'object' && !(body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify(body);
    }
    const resp = await fetch(path, {
      method: opts.method || 'GET',
      headers,
      body,
    });
    const contentType = resp.headers.get('content-type') || '';
    let data = null;
    if (contentType.includes('application/json')) {
      data = await resp.json().catch(() => null);
    } else {
      data = await resp.text().catch(() => '');
    }
    if (!resp.ok) {
      const detail = (data && typeof data === 'object' && data.detail) ? data.detail : `请求失败 (${resp.status})`;
      if (resp.status === 401 && !opts.noAuth && window.PlanetAdmin && window.PlanetAdmin.onUnauthorized) {
        window.PlanetAdmin.onUnauthorized(detail);
      }
      const err = new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
      err.status = resp.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  async function downloadFile(path, fallbackFilename) {
    const resp = await fetch(path, {
      headers: state.token ? { Authorization: `Bearer ${state.token}` } : {},
    });
    if (!resp.ok) {
      const txt = await resp.text().catch(() => '');
      toast(`下载失败 (${resp.status})${txt ? ': ' + txt.slice(0, 80) : ''}`, 'danger');
      return;
    }
    const blob = await resp.blob();
    const disp = resp.headers.get('content-disposition') || '';
    const m = disp.match(/filename="?([^";]+)"?/i);
    const filename = (m && m[1]) || fallbackFilename || 'export.dat';
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    toast(`已导出 ${filename}`, 'ok');
  }

  function buildQuery(params) {
    const sp = new URLSearchParams();
    for (const [k, v] of Object.entries(params || {})) {
      if (v !== '' && v !== null && v !== undefined) sp.set(k, String(v));
    }
    const qs = sp.toString();
    return qs ? `?${qs}` : '';
  }

  function renderPager(total, page, pageSize) {
    const totalPages = Math.max(1, Math.ceil((total || 0) / (pageSize || 20)));
    const start = total ? (page - 1) * pageSize + 1 : 0;
    const end = Math.min(total || 0, page * pageSize);
    return `
      <div class="pager">
        <div class="tabular">共 <strong>${total || 0}</strong> 条记录 · 当前显示 ${start}-${end}</div>
        <div class="pager-controls">
          <button type="button" class="btn btn-sm" data-page="${page - 1}" ${page <= 1 ? 'disabled' : ''}>上一页</button>
          <span class="tabular" style="padding:0 6px;">第 ${page} / ${totalPages} 页</span>
          <button type="button" class="btn btn-sm" data-page="${page + 1}" ${page >= totalPages ? 'disabled' : ''}>下一页</button>
        </div>
      </div>
    `;
  }

  /* ---------- Drawer & Modal Helpers ---------- */
  function openDrawer({ title, subtitle = '', bodyHtml = '', footerHtml = '' }) {
    document.getElementById('drawer-title').textContent = title || '详情';
    document.getElementById('drawer-subtitle').textContent = subtitle || '';
    const body = document.getElementById('drawer-body');
    body.innerHTML = bodyHtml;
    const foot = document.getElementById('drawer-footer');
    if (footerHtml) {
      foot.innerHTML = footerHtml;
      foot.classList.remove('hidden');
    } else {
      foot.innerHTML = '';
      foot.classList.add('hidden');
    }
    document.getElementById('drawer-backdrop').classList.remove('hidden');
    document.getElementById('drawer').classList.remove('hidden');
    return body;
  }

  function closeDrawer() {
    document.getElementById('drawer-backdrop').classList.add('hidden');
    document.getElementById('drawer').classList.add('hidden');
  }

  function openModal({ title, bodyHtml = '', footerHtml = '' }) {
    document.getElementById('modal-title').textContent = title || '操作';
    const body = document.getElementById('modal-body');
    body.innerHTML = bodyHtml;
    const foot = document.getElementById('modal-footer');
    if (footerHtml) {
      foot.innerHTML = footerHtml;
      foot.classList.remove('hidden');
    } else {
      foot.innerHTML = '';
      foot.classList.add('hidden');
    }
    document.getElementById('modal-backdrop').classList.remove('hidden');
    document.getElementById('modal').classList.remove('hidden');
    return { body, foot };
  }

  function closeModal() {
    document.getElementById('modal-backdrop').classList.add('hidden');
    document.getElementById('modal').classList.add('hidden');
  }

  function confirmAction({ title = '确认操作', message, confirmText = '确认执行', danger = false }) {
    return new Promise((resolve) => {
      const { foot } = openModal({
        title,
        bodyHtml: `<p style="color:var(--text-2);line-height:1.65;">${esc(message)}</p>`,
        footerHtml: `
          <button type="button" class="btn" data-confirm-act="cancel">取消</button>
          <button type="button" class="btn ${danger ? 'btn-danger-solid' : 'btn-primary'}" data-confirm-act="ok">${esc(confirmText)}</button>
        `,
      });
      foot.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-confirm-act]');
        if (!btn) return;
        closeModal();
        resolve(btn.dataset.confirmAct === 'ok');
      }, { once: true });
    });
  }

  /* ---------- Pure Enterprise SVG Chart Builders ---------- */
  function svgLineChart({ labels, series, height = 190 }) {
    if (!labels || !labels.length) {
      return '<div class="empty-state">暂无时序趋势数据</div>';
    }
    const W = 620;
    const H = height;
    const padL = 38;
    const padR = 14;
    const padT = 14;
    const padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    let maxVal = 4;
    for (const s of series) {
      for (const v of s.data) maxVal = Math.max(maxVal, Number(v || 0));
    }
    const stepY = Math.ceil(maxVal / 4);
    const yMax = stepY * 4;
    const xAt = (i) => padL + (labels.length === 1 ? plotW / 2 : (i / (labels.length - 1)) * plotW);
    const yAt = (v) => padT + plotH - (Number(v || 0) / yMax) * plotH;

    let grid = '';
    for (let g = 0; g <= 4; g += 1) {
      const val = stepY * g;
      const y = yAt(val);
      grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#E5E6EB" stroke-dasharray="${g === 0 ? '' : '3 3'}" />`;
      grid += `<text x="${padL - 6}" y="${y + 3}" text-anchor="end" font-size="10" fill="#86909C">${val}</text>`;
    }

    const labelStep = Math.max(1, Math.ceil(labels.length / 7));
    let xAxis = '';
    labels.forEach((lb, i) => {
      if (i % labelStep === 0 || i === labels.length - 1) {
        const shortLb = String(lb).length === 10 ? String(lb).slice(5) : String(lb);
        xAxis += `<text x="${xAt(i)}" y="${H - 6}" text-anchor="middle" font-size="10" fill="#86909C">${esc(shortLb)}</text>`;
      }
    });

    let paths = '';
    for (const s of series) {
      const pts = s.data.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`);
      if (s.area) {
        const areaPts = `${padL},${padT + plotH} ${pts.join(' ')} ${xAt(labels.length - 1).toFixed(1)},${padT + plotH}`;
        paths += `<polygon points="${areaPts}" fill="${s.color}" fill-opacity="0.08" />`;
      }
      paths += `<polyline fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${pts.join(' ')}" />`;
      if (labels.length <= 16) {
        s.data.forEach((v, i) => {
          paths += `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v).toFixed(1)}" r="2.6" fill="#FFFFFF" stroke="${s.color}" stroke-width="1.6"><title>${esc(s.name)} ${esc(labels[i])}: ${v}</title></circle>`;
        });
      }
    }

    const legend = series
      .map((s) => `<span class="legend-item"><span class="legend-swatch" style="background:${s.color}"></span>${esc(s.name)}</span>`)
      .join('');

    return `
      <div class="chart-legend" style="margin-bottom:8px;">${legend}</div>
      <div class="svg-chart-wrap">
        <svg class="svg-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="趋势折线图">
          ${grid}${xAxis}${paths}
        </svg>
      </div>
    `;
  }

  function svgHBarList(items, { valueKey = 'count', labelKey = 'label', subFormatter = null, tone = '' } = {}) {
    if (!items || !items.length) return '<div class="empty-state">暂无统计分布</div>';
    const maxVal = Math.max(1, ...items.map((x) => Number(x[valueKey] || 0)));
    return `<div class="hbar-list">${items
      .map((item) => {
        const val = Number(item[valueKey] || 0);
        const pct = Math.max(2, Math.round((val / maxVal) * 100));
        const sub = subFormatter ? subFormatter(item) : String(val);
        return `
          <div class="hbar-row">
            <div class="hbar-top">
              <span class="truncate" style="max-width:68%;">${esc(item[labelKey])}</span>
              <span class="tabular text-secondary">${esc(sub)}</span>
            </div>
            <div class="hbar-track"><div class="hbar-fill ${tone ? 'is-' + tone : ''}" style="width:${pct}%"></div></div>
          </div>
        `;
      })
      .join('')}</div>`;
  }

  function svgScoreGauge(score) {
    const s = Math.max(0, Math.min(100, Number(score || 0)));
    const r = 54;
    const circ = 2 * Math.PI * r;
    const offset = circ * (1 - s / 100);
    const color = s >= 90 ? '#00B42A' : s >= 75 ? '#165DFF' : s >= 60 ? '#FF7D00' : '#F53F3F';
    const label = s >= 90 ? '安全合规良好' : s >= 75 ? '基线基本合规' : '存在整改项';
    return `
      <div class="gauge-wrap">
        <svg viewBox="0 0 132 132" width="128" height="128" role="img" aria-label="安全合规评分 ${s} 分">
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="#E5E6EB" stroke-width="10" />
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="${color}" stroke-width="10"
                  stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
                  stroke-linecap="round" transform="rotate(-90 66 66)" />
          <text x="66" y="64" text-anchor="middle" font-size="28" font-weight="600" fill="#1D2129">${s}</text>
          <text x="66" y="84" text-anchor="middle" font-size="11" fill="#86909C">合规分 / 100</text>
        </svg>
        <div style="margin-top:4px;font-size:12px;font-weight:500;color:${color};">${label}</div>
      </div>
    `;
  }

  window.PlanetAdmin = {
    ICONS,
    NAV_GROUPS,
    state,
    views: {},
    getNavMeta,
    hasPerm,
    esc,
    fmtTime,
    fmtDate,
    fmtBytes,
    fmtDuration,
    tag,
    toast,
    setToken,
    api,
    downloadFile,
    buildQuery,
    renderPager,
    openDrawer,
    closeDrawer,
    openModal,
    closeModal,
    confirmAction,
    svgLineChart,
    svgHBarList,
    svgScoreGauge,
    DENSITY_KEY,
    TOKEN_KEY,
  };
})();
