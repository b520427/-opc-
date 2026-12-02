(() => {
  const TOKEN_KEY = "planet_admin_token";

  const VIEW_META = {
    dashboard: { title: "总览看板", desc: "平台核心运营指标、分布统计与待办事项一览" },
    works: { title: "作品审核管理", desc: "审核学生提交的作品，管理精选、提名与上下架状态" },
    certifications: { title: "身份认证审核", desc: "区分学生基础发布认证（无蓝标）与高校/企业官方蓝标认证" },
    posts: { title: "论坛帖子治理", desc: "管理社区发帖、置顶、首页热议推荐与违规隐藏" },
    users: { title: "用户与权限管理", desc: "查看账号角色、认证状态与蓝标配置，支持禁言与封禁" },
    announcements: { title: "首页公告配置", desc: "配置原生 App 与多端首页公告轮播内容与跳转动作" },
    governance: { title: "举报与意见处理", desc: "处理用户举报并支持联动下架目标内容，回复平台建议" },
    audit: { title: "操作审计日志", desc: "全量管理员操作留痕，支持追溯变更前后的关键参数" },
  };

  const state = {
    token: localStorage.getItem(TOKEN_KEY) || "",
    admin: null,
    view: "dashboard",
    dashboard: null,
    filters: {
      worksStatus: "",
      worksQ: "",
      certsStatus: "",
      postsStatus: "",
      postsQ: "",
      usersQ: "",
      govTab: "reports",
    },
    cache: {
      works: [],
      certs: [],
      posts: [],
      users: [],
      announcements: [],
      reports: [],
      opinions: [],
      audits: [],
    },
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const loginView = $("#login-view");
  const consoleShell = $("#console-shell");
  const workspace = $("#workspace");
  const pageTitle = $("#page-title");
  const pageDesc = $("#page-desc");
  const modalBackdrop = $("#modal-backdrop");
  const modalTitle = $("#modal-title");
  const modalBody = $("#modal-body");
  const modalFoot = $("#modal-foot");
  const toastRoot = $("#toast-root");

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtTime(ms) {
    if (!ms) return "-";
    const d = new Date(Number(ms));
    if (Number.isNaN(d.getTime())) return "-";
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  }

  function toast(message, isError = false) {
    const el = document.createElement("div");
    el.className = `toast${isError ? " is-error" : ""}`;
    el.textContent = message;
    toastRoot.appendChild(el);
    setTimeout(() => el.remove(), 3000);
  }

  function blueBadgeIcon() {
    return `<span class="blue-v-icon" title="官方蓝标认证"><svg viewBox="0 0 16 16" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m3.5 8.2 3 3 6-6.2"/></svg></span>`;
  }

  function openModal({ title, bodyHtml, actions }) {
    modalTitle.textContent = title;
    modalBody.innerHTML = bodyHtml;
    modalFoot.innerHTML = "";
    actions.forEach((act) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `btn ${act.cls || "btn-secondary"}`;
      btn.textContent = act.label;
      btn.addEventListener("click", async () => {
        if (!act.onClick) {
          closeModal();
          return;
        }
        btn.disabled = true;
        try {
          const keepOpen = await act.onClick();
          if (keepOpen !== true) closeModal();
        } finally {
          btn.disabled = false;
        }
      });
      modalFoot.appendChild(btn);
    });
    modalBackdrop.hidden = false;
  }

  function closeModal() {
    modalBackdrop.hidden = true;
    modalBody.innerHTML = "";
    modalFoot.innerHTML = "";
  }

  $("#modal-close").addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !modalBackdrop.hidden) closeModal();
  });

  async function api(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    if (options.body && !(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }
    const res = await fetch(path, {
      method: options.method || "GET",
      headers,
      body: options.body && !(options.body instanceof FormData) ? JSON.stringify(options.body) : options.body,
    });
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 || res.status === 403) {
      if (path !== "/api/v1/auth/login") {
        clearSession();
        toast(data.detail || "登录状态已失效，请重新登录", true);
      }
      throw new Error(data.detail || "无访问权限");
    }
    if (!res.ok) {
      const detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || "请求失败");
      throw new Error(detail);
    }
    return data;
  }

  function clearSession() {
    state.token = "";
    state.admin = null;
    localStorage.removeItem(TOKEN_KEY);
    consoleShell.hidden = true;
    loginView.hidden = false;
  }

  function showConsole() {
    loginView.hidden = true;
    consoleShell.hidden = false;
  }

  function updateOperatorBar() {
    if (!state.admin) return;
    $("#operator-avatar").textContent = state.admin.initial || (state.admin.name || "管").slice(0, 1);
    $("#operator-name").textContent = state.admin.name || state.admin.username;
    $("#operator-sub").textContent = `${state.admin.school || "平台运营"} · 管理员`;
  }

  function updateSidebarBadges(kpis) {
    if (!kpis) return;
    const setBadge = (id, count) => {
      const el = $(id);
      if (!el) return;
      el.textContent = String(count);
      el.hidden = !count;
    };
    setBadge("#badge-works", kpis.pendingWorks || 0);
    setBadge("#badge-certs", kpis.pendingCerts || 0);
    setBadge("#badge-governance", (kpis.openReports || 0) + (kpis.openOpinions || 0));
  }

  function setActiveNav(view) {
    state.view = view;
    $$(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === view);
    });
    const meta = VIEW_META[view] || VIEW_META.dashboard;
    pageTitle.textContent = meta.title;
    pageDesc.textContent = meta.desc;
  }

  async function refreshDashboardMeta() {
    const data = await api("/api/v1/admin/dashboard");
    state.dashboard = data;
    state.admin = data.admin;
    updateOperatorBar();
    updateSidebarBadges(data.kpis);
    return data;
  }

  async function navigate(view) {
    setActiveNav(view);
    workspace.innerHTML = `<div class="loading-box">正在加载数据...</div>`;
    try {
      if (view === "dashboard") await renderDashboard();
      else if (view === "works") await renderWorks();
      else if (view === "certifications") await renderCertifications();
      else if (view === "posts") await renderPosts();
      else if (view === "users") await renderUsers();
      else if (view === "announcements") await renderAnnouncements();
      else if (view === "governance") await renderGovernance();
      else if (view === "audit") await renderAudit();
    } catch (err) {
      workspace.innerHTML = `<div class="card"><div class="empty-box">加载失败：${esc(err.message)}</div></div>`;
    }
  }

  /* ==================== 1. Dashboard ==================== */
  async function renderDashboard() {
    const data = await refreshDashboardMeta();
    const k = data.kpis;
    const maxCollege = Math.max(1, ...(data.byCollege || []).map((x) => x.count));
    const maxType = Math.max(1, ...(data.byType || []).map((x) => x.count));

    workspace.innerHTML = `
      <section class="kpi-grid">
        <button type="button" class="kpi-card" data-jump="users">
          <div class="kpi-label"><span>注册用户</span><span class="pill pill-blue">蓝标 ${k.blueBadges}</span></div>
          <div class="kpi-value">${k.totalUsers}</div>
          <div class="kpi-sub">含学生、导师与企业账号</div>
        </button>
        <button type="button" class="kpi-card" data-jump="works">
          <div class="kpi-label"><span>已发布作品</span><span class="pill pill-green">总计 ${k.totalWorks}</span></div>
          <div class="kpi-value">${k.publishedWorks}</div>
          <div class="kpi-sub">原生 App 与广场展示池</div>
        </button>
        <button type="button" class="kpi-card ${k.pendingWorks ? "is-alert" : ""}" data-jump="works" data-status="pending">
          <div class="kpi-label"><span>待审核作品</span><span class="pill ${k.pendingWorks ? "pill-amber" : "pill-gray"}">待处理</span></div>
          <div class="kpi-value">${k.pendingWorks}</div>
          <div class="kpi-sub">点击前往审核发布</div>
        </button>
        <button type="button" class="kpi-card ${k.pendingCerts ? "is-alert" : ""}" data-jump="certifications" data-status="pending">
          <div class="kpi-label"><span>待审身份认证</span><span class="pill ${k.pendingCerts ? "pill-amber" : "pill-gray"}">待处理</span></div>
          <div class="kpi-value">${k.pendingCerts}</div>
          <div class="kpi-sub">学生认证与官方蓝标</div>
        </button>
        <button type="button" class="kpi-card ${k.openReports ? "is-danger" : ""}" data-jump="governance">
          <div class="kpi-label"><span>待处理举报</span><span class="pill ${k.openReports ? "pill-red" : "pill-gray"}">风控</span></div>
          <div class="kpi-value">${k.openReports}</div>
          <div class="kpi-sub">另有待回复意见 ${k.openOpinions} 条</div>
        </button>
        <button type="button" class="kpi-card" data-jump="posts">
          <div class="kpi-label"><span>近 7 日试用</span><span class="pill pill-blue">帖子 ${k.totalPosts}</span></div>
          <div class="kpi-value">${k.trials7d}</div>
          <div class="kpi-sub">来自已发布作品热度汇总</div>
        </button>
      </section>

      <section class="two-col">
        <div class="card">
          <div class="card-head">
            <div>
              <h2>学院作品分布</h2>
              <p>当前已发布作品在各学院的占比</p>
            </div>
          </div>
          <div class="card-body">
            <div class="bar-list">
              ${(data.byCollege || []).map((item) => `
                <div class="bar-row">
                  <span class="bar-name" title="${esc(item.college)}">${esc(item.college)}</span>
                  <div class="bar-track"><div class="bar-fill" style="width:${Math.round((item.count / maxCollege) * 100)}%"></div></div>
                  <span class="bar-num">${item.count}</span>
                </div>
              `).join("") || `<div class="empty-box">暂无统计数据</div>`}
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <div>
              <h2>作品类型分布</h2>
              <p>智能体、网页、工作流、Skill 与原生应用分布</p>
            </div>
          </div>
          <div class="card-body">
            <div class="bar-list">
              ${(data.byType || []).map((item) => `
                <div class="bar-row">
                  <span class="bar-name">${esc(item.type)}</span>
                  <div class="bar-track"><div class="bar-fill" style="width:${Math.round((item.count / maxType) * 100)}%"></div></div>
                  <span class="bar-num">${item.count}</span>
                </div>
              `).join("") || `<div class="empty-box">暂无统计数据</div>`}
            </div>
          </div>
        </div>
      </section>

      <section class="two-col">
        <div class="card">
          <div class="card-head">
            <div>
              <h2>待办工作台</h2>
              <p>优先处理影响内容上线与账号权益的事项</p>
            </div>
          </div>
          <div class="card-body">
            <div class="todo-list">
              <div class="todo-row">
                <div><strong>待审核作品（${k.pendingWorks} 件）</strong><span>审核通过后立即同步至 App 推荐与广场列表</span></div>
                <button type="button" class="btn btn-secondary btn-sm" data-jump="works" data-status="pending">前往审核</button>
              </div>
              <div class="todo-row">
                <div><strong>待审身份认证（${k.pendingCerts} 条）</strong><span>审批学生发布权限或高校/企业官方蓝标</span></div>
                <button type="button" class="btn btn-secondary btn-sm" data-jump="certifications" data-status="pending">前往审批</button>
              </div>
              <div class="todo-row">
                <div><strong>待处理举报与意见（${k.openReports + k.openOpinions} 条）</strong><span>处置社区风险内容并回复用户反馈</span></div>
                <button type="button" class="btn btn-secondary btn-sm" data-jump="governance">立即处理</button>
              </div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <div>
              <h2>最近操作审计</h2>
              <p>实时记录管理端关键变更动作</p>
            </div>
            <button type="button" class="btn btn-ghost btn-sm" data-jump="audit">查看全部</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>操作人</th><th>动作</th><th>目标</th><th>时间</th></tr></thead>
              <tbody>
                ${(data.recentAudits || []).slice(0, 6).map((a) => `
                  <tr>
                    <td>${esc(a.actorName || a.actorId || "系统")}</td>
                    <td><span class="code-chip">${esc(a.action)}</span></td>
                    <td class="cell-meta">${esc(a.targetType)} / ${esc(a.targetId)}</td>
                    <td class="cell-meta">${fmtTime(a.createdAt)}</td>
                  </tr>
                `).join("") || `<tr><td colspan="4" class="empty-box">暂无审计记录，执行审核或配置后将自动记录</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    `;

    $$("[data-jump]", workspace).forEach((el) => {
      el.addEventListener("click", () => {
        const target = el.dataset.jump;
        if (target === "works" && el.dataset.status) state.filters.worksStatus = el.dataset.status;
        if (target === "certifications" && el.dataset.status) state.filters.certsStatus = el.dataset.status;
        navigate(target);
      });
    });
  }

  /* ==================== 2. Works ==================== */
  function workStatusPill(status) {
    const map = {
      published: ["pill-green", "已发布"],
      pending: ["pill-amber", "待审核"],
      rejected: ["pill-red", "已驳回"],
      offline: ["pill-gray", "已下架"],
    };
    const [cls, text] = map[status] || ["pill-gray", status];
    return `<span class="pill ${cls}">${text}</span>`;
  }

  async function renderWorks() {
    const qs = new URLSearchParams();
    if (state.filters.worksStatus) qs.set("status", state.filters.worksStatus);
    if (state.filters.worksQ) qs.set("q", state.filters.worksQ);
    const data = await api(`/api/v1/admin/works?${qs.toString()}`);
    state.cache.works = data.items || [];

    const statuses = [
      ["", "全部"],
      ["pending", "待审核"],
      ["published", "已发布"],
      ["rejected", "已驳回"],
      ["offline", "已下架"],
    ];

    workspace.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div class="seg-tabs">
            ${statuses.map(([val, label]) => `
              <button type="button" class="seg-tab ${state.filters.worksStatus === val ? "active" : ""}" data-work-status="${val}">${label}</button>
            `).join("")}
          </div>
          <form id="works-search-form" class="search-row">
            <input id="works-q" class="input" type="search" placeholder="搜索作品名、学院或作者" value="${esc(state.filters.worksQ)}" />
            <button type="submit" class="btn btn-secondary btn-sm">搜索</button>
          </form>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>作品信息</th>
                <th>作者</th>
                <th>学院 / 类型</th>
                <th>状态</th>
                <th>互动数据</th>
                <th>运营标记</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${state.cache.works.map((w) => `
                <tr>
                  <td>
                    <span class="cell-title">${esc(w.title)}</span>
                    <span class="cell-sub">${esc(w.short_desc || "")}</span>
                    ${w.review_note ? `<span class="cell-sub">审核备注：${esc(w.review_note)}</span>` : ""}
                  </td>
                  <td>
                    <span class="cell-title">
                      ${esc(w.author_name || w.author_id)}
                      ${w.author_badge && w.author_badge !== "none" ? blueBadgeIcon() : ""}
                    </span>
                    <span class="cell-sub">${esc(w.author_school || "")}</span>
                  </td>
                  <td>
                    <span class="cell-title">${esc(w.college)}</span>
                    <span class="cell-sub">${esc(w.work_type)} · ${w.delivery === "android" ? "安卓应用" : "网页"}</span>
                  </td>
                  <td>${workStatusPill(w.status)}</td>
                  <td class="cell-meta">7日热 ${w.heat_7d || 0} · 试用 ${w.trial_count || 0} · 赞 ${w.like_count || 0} · 藏 ${w.save_count || 0}</td>
                  <td>
                    <div class="actions-cell">
                      <button type="button" class="btn btn-sm ${w.featured ? "btn-primary" : "btn-secondary"}" data-work-toggle="featured" data-id="${esc(w.id)}" data-val="${w.featured ? "0" : "1"}">${w.featured ? "已精选" : "设精选"}</button>
                      <button type="button" class="btn btn-sm ${w.nominated ? "btn-primary" : "btn-secondary"}" data-work-toggle="nominated" data-id="${esc(w.id)}" data-val="${w.nominated ? "0" : "1"}">${w.nominated ? "已提名" : "设提名"}</button>
                    </div>
                  </td>
                  <td>
                    <div class="actions-cell">
                      ${w.status === "pending" ? `
                        <button type="button" class="btn btn-success btn-sm" data-work-act="approve" data-id="${esc(w.id)}">通过</button>
                        <button type="button" class="btn btn-danger btn-sm" data-work-act="reject" data-id="${esc(w.id)}">驳回</button>
                      ` : w.status === "published" ? `
                        <button type="button" class="btn btn-danger btn-sm" data-work-act="offline" data-id="${esc(w.id)}">下架</button>
                      ` : `
                        <button type="button" class="btn btn-success btn-sm" data-work-act="approve" data-id="${esc(w.id)}">重新发布</button>
                      `}
                    </div>
                  </td>
                </tr>
              `).join("") || `<tr><td colspan="7" class="empty-box">当前筛选条件下暂无作品</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $$("[data-work-status]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.worksStatus = btn.dataset.workStatus;
        renderWorks();
      });
    });
    $("#works-search-form").addEventListener("submit", (e) => {
      e.preventDefault();
      state.filters.worksQ = $("#works-q").value.trim();
      renderWorks();
    });
    $$("[data-work-toggle]", workspace).forEach((btn) => {
      btn.addEventListener("click", async () => {
        const field = btn.dataset.workToggle;
        const nextVal = btn.dataset.val === "1";
        try {
          await api(`/api/v1/admin/works/${encodeURIComponent(btn.dataset.id)}`, {
            method: "PATCH",
            body: { [field]: nextVal },
          });
          toast("作品运营标记已更新");
          await renderWorks();
        } catch (err) {
          toast(err.message, true);
        }
      });
    });
    $$("[data-work-act]", workspace).forEach((btn) => {
      btn.addEventListener("click", async () => {
        const act = btn.dataset.workAct;
        const workId = btn.dataset.id;
        const targetWork = state.cache.works.find((x) => x.id === workId);
        if (act === "approve") {
          try {
            await api(`/api/v1/admin/works/${encodeURIComponent(workId)}`, {
              method: "PATCH",
              body: { status: "published", reviewNote: "审核通过，已上线展示" },
            });
            toast(`作品「${targetWork?.title || workId}」已通过并上线`);
            await refreshDashboardMeta();
            await renderWorks();
          } catch (err) {
            toast(err.message, true);
          }
          return;
        }
        const isReject = act === "reject";
        openModal({
          title: isReject ? "驳回作品审核" : "下架已发布作品",
          bodyHtml: `
            <div class="form-stack">
              <p style="margin:0;color:var(--ink-secondary)">作品：<strong>${esc(targetWork?.title || workId)}</strong></p>
              <label class="field">
                <span>审核 / 处理备注</span>
                <textarea id="work-review-note" placeholder="请填写原因，便于创作者修改或申诉"></textarea>
              </label>
            </div>
          `,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: isReject ? "确认驳回" : "确认下架",
              cls: "btn-danger",
              onClick: async () => {
                const note = $("#work-review-note").value.trim() || (isReject ? "信息不完整，请完善后重新提交" : "管理员已下架该作品");
                await api(`/api/v1/admin/works/${encodeURIComponent(workId)}`, {
                  method: "PATCH",
                  body: { status: isReject ? "rejected" : "offline", reviewNote: note },
                });
                toast(isReject ? "已驳回该作品" : "已下架该作品");
                await refreshDashboardMeta();
                await renderWorks();
              },
            },
          ],
        });
      });
    });
  }

  /* ==================== 3. Certifications ==================== */
  function certKindPill(kind) {
    if (kind === "student") return `<span class="pill pill-gray">学生基础认证 · 无蓝标</span>`;
    if (kind === "school") return `<span class="pill pill-blue">${blueBadgeIcon()}高校官方蓝标</span>`;
    return `<span class="pill pill-blue">${blueBadgeIcon()}企业官方蓝标</span>`;
  }

  function certStatusPill(status) {
    if (status === "approved") return `<span class="pill pill-green">已通过</span>`;
    if (status === "rejected") return `<span class="pill pill-red">已驳回</span>`;
    return `<span class="pill pill-amber">待审核</span>`;
  }

  async function renderCertifications() {
    const qs = new URLSearchParams();
    if (state.filters.certsStatus) qs.set("status", state.filters.certsStatus);
    const data = await api(`/api/v1/admin/certifications?${qs.toString()}`);
    state.cache.certs = data.items || [];

    const statuses = [
      ["", "全部申请"],
      ["pending", "待审核"],
      ["approved", "已通过"],
      ["rejected", "已驳回"],
    ];

    workspace.innerHTML = `
      <div class="info-banner">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" style="flex-shrink:0;margin-top:2px"><circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>
        <div>
          <strong>认证权益规则：</strong>学生基础认证通过后仅开放作品发布权限，<strong>不展示蓝标</strong>；高校/企业认证通过后自动授予官方蓝标及对应机构身份标签（用于评论区、作品卡片与私信会话展示）。
        </div>
      </div>
      <div class="card">
        <div class="card-head">
          <div class="seg-tabs">
            ${statuses.map(([val, label]) => `
              <button type="button" class="seg-tab ${state.filters.certsStatus === val ? "active" : ""}" data-cert-status="${val}">${label}</button>
            `).join("")}
          </div>
          <span class="cell-meta">共 ${state.cache.certs.length} 条记录</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>申请人</th>
                <th>认证类型</th>
                <th>机构 / 学院信息</th>
                <th>申请说明</th>
                <th>状态</th>
                <th>提交时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${state.cache.certs.map((c) => `
                <tr>
                  <td>
                    <span class="cell-title">${esc(c.user_name)}</span>
                    <span class="cell-sub">@${esc(c.username)} · ${esc(c.user_school || "未填单位")}</span>
                  </td>
                  <td>${certKindPill(c.kind)}</td>
                  <td>
                    <span class="cell-title">${esc(c.org_name)}</span>
                    <span class="cell-sub">${esc(c.unit_name || "")}</span>
                  </td>
                  <td>
                    <span class="cell-sub" style="margin-top:0">${esc(c.remark || "无补充说明")}</span>
                    ${c.review_note ? `<span class="cell-sub">审批意见：${esc(c.review_note)}</span>` : ""}
                  </td>
                  <td>${certStatusPill(c.status)}</td>
                  <td class="cell-meta">${fmtTime(c.created_at)}</td>
                  <td>
                    ${c.status === "pending" ? `
                      <div class="actions-cell">
                        <button type="button" class="btn btn-success btn-sm" data-cert-act="approved" data-id="${esc(c.id)}">通过</button>
                        <button type="button" class="btn btn-danger btn-sm" data-cert-act="rejected" data-id="${esc(c.id)}">驳回</button>
                      </div>
                    ` : `<span class="cell-meta">${fmtTime(c.reviewed_at)}</span>`}
                  </td>
                </tr>
              `).join("") || `<tr><td colspan="7" class="empty-box">暂无认证申请</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $$("[data-cert-status]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.certsStatus = btn.dataset.certStatus;
        renderCertifications();
      });
    });
    $$("[data-cert-act]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const decision = btn.dataset.certAct;
        const certId = btn.dataset.id;
        const cert = state.cache.certs.find((x) => x.id === certId);
        const isApprove = decision === "approved";
        openModal({
          title: isApprove ? "通过认证申请" : "驳回认证申请",
          bodyHtml: `
            <div class="form-stack">
              <p style="margin:0;color:var(--ink-secondary)">
                申请人：<strong>${esc(cert?.user_name || "")}</strong>（${esc(cert?.org_name || "")} / ${esc(cert?.unit_name || "")}）
              </p>
              <p style="margin:0;font-size:12.5px;color:var(--ink-muted)">
                ${isApprove
                  ? cert?.kind === "student"
                    ? "通过后将开启该学生的作品发布权限（不授予官方蓝标）。"
                    : `通过后将自动授予官方蓝标，并将认证名称设为「${esc(cert?.org_name || "")}」。`
                  : "驳回后用户可在端内修改资料重新提交。"}
              </p>
              <label class="field">
                <span>审批备注</span>
                <textarea id="cert-review-note" placeholder="可选填写审批说明">${isApprove ? "材料核验通过" : ""}</textarea>
              </label>
            </div>
          `,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: isApprove ? "确认通过" : "确认驳回",
              cls: isApprove ? "btn-primary" : "btn-danger",
              onClick: async () => {
                const note = $("#cert-review-note").value.trim();
                await api(`/api/v1/admin/certifications/${encodeURIComponent(certId)}/review`, {
                  method: "POST",
                  body: { decision, reviewNote: note },
                });
                toast(isApprove ? "认证申请已通过" : "认证申请已驳回");
                await refreshDashboardMeta();
                await renderCertifications();
              },
            },
          ],
        });
      });
    });
  }

  /* ==================== 4. Posts ==================== */
  async function renderPosts() {
    const qs = new URLSearchParams();
    if (state.filters.postsStatus) qs.set("status", state.filters.postsStatus);
    if (state.filters.postsQ) qs.set("q", state.filters.postsQ);
    const data = await api(`/api/v1/admin/posts?${qs.toString()}`);
    state.cache.posts = data.items || [];

    const statuses = [
      ["", "全部帖子"],
      ["published", "正常展示"],
      ["hidden", "已隐藏"],
    ];

    workspace.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div class="seg-tabs">
            ${statuses.map(([val, label]) => `
              <button type="button" class="seg-tab ${state.filters.postsStatus === val ? "active" : ""}" data-post-status="${val}">${label}</button>
            `).join("")}
          </div>
          <form id="posts-search-form" class="search-row">
            <input id="posts-q" class="input" type="search" placeholder="搜索标题、正文或作者" value="${esc(state.filters.postsQ)}" />
            <button type="submit" class="btn btn-secondary btn-sm">搜索</button>
          </form>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>帖子内容</th>
                <th>类型</th>
                <th>作者</th>
                <th>互动</th>
                <th>状态</th>
                <th>运营与治理</th>
              </tr>
            </thead>
            <tbody>
              ${state.cache.posts.map((p) => `
                <tr>
                  <td>
                    <span class="cell-title">${esc(p.title)}</span>
                    <span class="cell-sub">${esc((p.content || "").slice(0, 90))}${(p.content || "").length > 90 ? "..." : ""}</span>
                  </td>
                  <td><span class="pill pill-gray">${esc(p.kind)}</span></td>
                  <td>
                    <span class="cell-title">${esc(p.author_name || p.author_id)}${p.author_badge && p.author_badge !== "none" ? blueBadgeIcon() : ""}</span>
                    <span class="cell-sub">${fmtTime(p.created_at)}</span>
                  </td>
                  <td class="cell-meta">赞 ${p.like_count} · 评 ${p.comment_count || 0}</td>
                  <td>
                    ${p.status === "published" ? `<span class="pill pill-green">正常</span>` : `<span class="pill pill-red">已隐藏</span>`}
                  </td>
                  <td>
                    <div class="actions-cell">
                      <button type="button" class="btn btn-sm ${p.is_pinned ? "btn-primary" : "btn-secondary"}" data-post-patch="isPinned" data-id="${esc(p.id)}" data-val="${p.is_pinned ? "0" : "1"}">${p.is_pinned ? "已置顶" : "置顶"}</button>
                      <button type="button" class="btn btn-sm ${p.is_hot ? "btn-primary" : "btn-secondary"}" data-post-patch="isHot" data-id="${esc(p.id)}" data-val="${p.is_hot ? "0" : "1"}">${p.is_hot ? "热议中" : "设热议"}</button>
                      <button type="button" class="btn btn-sm ${p.status === "published" ? "btn-danger" : "btn-success"}" data-post-vis="${p.status === "published" ? "hidden" : "published"}" data-id="${esc(p.id)}">${p.status === "published" ? "隐藏" : "恢复"}</button>
                    </div>
                  </td>
                </tr>
              `).join("") || `<tr><td colspan="6" class="empty-box">暂无符合条件的帖子</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $$("[data-post-status]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.postsStatus = btn.dataset.postStatus;
        renderPosts();
      });
    });
    $("#posts-search-form").addEventListener("submit", (e) => {
      e.preventDefault();
      state.filters.postsQ = $("#posts-q").value.trim();
      renderPosts();
    });
    $$("[data-post-patch]", workspace).forEach((btn) => {
      btn.addEventListener("click", async () => {
        const field = btn.dataset.postPatch;
        try {
          await api(`/api/v1/admin/posts/${encodeURIComponent(btn.dataset.id)}`, {
            method: "PATCH",
            body: { [field]: btn.dataset.val === "1" },
          });
          toast("帖子标记已更新");
          await renderPosts();
        } catch (err) {
          toast(err.message, true);
        }
      });
    });
    $$("[data-post-vis]", workspace).forEach((btn) => {
      btn.addEventListener("click", async () => {
        const nextStatus = btn.dataset.postVis;
        try {
          await api(`/api/v1/admin/posts/${encodeURIComponent(btn.dataset.id)}`, {
            method: "PATCH",
            body: { status: nextStatus, note: nextStatus === "hidden" ? "管理员隐藏帖子" : "管理员恢复帖子" },
          });
          toast(nextStatus === "hidden" ? "帖子已隐藏" : "帖子已恢复展示");
          await renderPosts();
        } catch (err) {
          toast(err.message, true);
        }
      });
    });
  }

  /* ==================== 5. Users ==================== */
  function roleLabel(role) {
    return { student: "学生", mentor: "高校导师", enterprise: "企业成员", admin: "平台管理员" }[role] || role;
  }

  function userStatusPill(status) {
    if (status === "active") return `<span class="pill pill-green">正常</span>`;
    if (status === "muted") return `<span class="pill pill-amber">已禁言</span>`;
    return `<span class="pill pill-red">已封禁</span>`;
  }

  async function renderUsers() {
    const qs = new URLSearchParams();
    if (state.filters.usersQ) qs.set("q", state.filters.usersQ);
    const data = await api(`/api/v1/admin/users?${qs.toString()}`);
    state.cache.users = data.items || [];

    workspace.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <h2>全部平台用户</h2>
            <p>共 ${state.cache.users.length} 个账号，可管理角色、认证权益与账号风控状态</p>
          </div>
          <form id="users-search-form" class="search-row">
            <input id="users-q" class="input" type="search" placeholder="搜索姓名、账号或学院" value="${esc(state.filters.usersQ)}" />
            <button type="submit" class="btn btn-secondary btn-sm">搜索</button>
          </form>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>用户</th>
                <th>角色</th>
                <th>学生认证</th>
                <th>官方蓝标</th>
                <th>账号状态</th>
                <th>注册时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              ${state.cache.users.map((u) => `
                <tr>
                  <td>
                    <span class="cell-title">${esc(u.name)} <span class="code-chip">@${esc(u.username)}</span></span>
                    <span class="cell-sub">${esc(u.school || "未填单位")}</span>
                  </td>
                  <td><span class="pill pill-gray">${roleLabel(u.role)}</span></td>
                  <td>${u.studentVerified ? `<span class="pill pill-green">已认证</span>` : `<span class="pill pill-gray">未认证</span>`}</td>
                  <td>
                    ${u.verifiedBadge !== "none"
                      ? `<span class="pill pill-blue">${blueBadgeIcon()}${esc(u.verifiedLabel || (u.verifiedBadge === "school" ? "高校认证" : "企业认证"))}</span>`
                      : `<span class="cell-meta">无蓝标</span>`}
                  </td>
                  <td>${userStatusPill(u.status)}</td>
                  <td class="cell-meta">${fmtTime(u.createdAt)}</td>
                  <td>
                    <button type="button" class="btn btn-secondary btn-sm" data-user-edit="${esc(u.id)}">调整权限</button>
                  </td>
                </tr>
              `).join("") || `<tr><td colspan="7" class="empty-box">未找到匹配用户</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;

    $("#users-search-form").addEventListener("submit", (e) => {
      e.preventDefault();
      state.filters.usersQ = $("#users-q").value.trim();
      renderUsers();
    });

    $$("[data-user-edit]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const user = state.cache.users.find((x) => x.id === btn.dataset.userEdit);
        if (!user) return;
        openModal({
          title: `调整用户权限 · ${user.name}`,
          bodyHtml: `
            <div class="form-stack">
              <div class="form-grid-2">
                <label class="field">
                  <span>平台角色</span>
                  <select id="u-role">
                    <option value="student" ${user.role === "student" ? "selected" : ""}>学生 (student)</option>
                    <option value="mentor" ${user.role === "mentor" ? "selected" : ""}>高校导师 (mentor)</option>
                    <option value="enterprise" ${user.role === "enterprise" ? "selected" : ""}>企业成员 (enterprise)</option>
                    <option value="admin" ${user.role === "admin" ? "selected" : ""}>管理员 (admin)</option>
                  </select>
                </label>
                <label class="field">
                  <span>账号状态</span>
                  <select id="u-status">
                    <option value="active" ${user.status === "active" ? "selected" : ""}>正常</option>
                    <option value="muted" ${user.status === "muted" ? "selected" : ""}>禁言</option>
                    <option value="banned" ${user.status === "banned" ? "selected" : ""}>封禁（立即踢下线）</option>
                  </select>
                </label>
              </div>
              <div class="form-grid-2">
                <label class="field">
                  <span>官方蓝标</span>
                  <select id="u-badge">
                    <option value="none" ${user.verifiedBadge === "none" ? "selected" : ""}>无蓝标</option>
                    <option value="school" ${user.verifiedBadge === "school" ? "selected" : ""}>高校蓝标</option>
                    <option value="company" ${user.verifiedBadge === "company" ? "selected" : ""}>企业蓝标</option>
                  </select>
                </label>
                <label class="field">
                  <span>蓝标展示名称（如高校名）</span>
                  <input id="u-badge-label" class="input" type="text" value="${esc(user.verifiedLabel || "")}" placeholder="如：河北地质大学" />
                </label>
              </div>
              <label class="checkbox-row">
                <input id="u-student-ver" type="checkbox" ${user.studentVerified ? "checked" : ""} />
                <span>已通过学生基础认证（解锁作品发布权限，不显示蓝标）</span>
              </label>
            </div>
          `,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: "保存更改",
              cls: "btn-primary",
              onClick: async () => {
                await api(`/api/v1/admin/users/${encodeURIComponent(user.id)}`, {
                  method: "PATCH",
                  body: {
                    role: $("#u-role").value,
                    status: $("#u-status").value,
                    verifiedBadge: $("#u-badge").value,
                    verifiedLabel: $("#u-badge-label").value.trim(),
                    studentVerified: $("#u-student-ver").checked,
                  },
                });
                toast("用户权限与状态已更新");
                await refreshDashboardMeta();
                await renderUsers();
              },
            },
          ],
        });
      });
    });
  }

  /* ==================== 6. Announcements ==================== */
  function openAnnouncementModal(ann = null) {
    const isEdit = Boolean(ann);
    openModal({
      title: isEdit ? "编辑首页公告" : "新建首页公告",
      bodyHtml: `
        <div class="form-stack">
          <label class="field">
            <span>公告内部名称</span>
            <input id="ann-title" class="input" type="text" value="${esc(ann?.title || "")}" placeholder="例如：发现校园里的真实 AI 作品" />
          </label>
          <div class="form-grid-2">
            <label class="field">
              <span>主标题第一行</span>
              <input id="ann-line1" class="input" type="text" value="${esc(ann?.line1 || "")}" placeholder="例如：发现校园里的" />
            </label>
            <label class="field">
              <span>主标题第二行</span>
              <input id="ann-line2" class="input" type="text" value="${esc(ann?.line2 || "")}" placeholder="例如：真实 AI 作品" />
            </label>
          </div>
          <label class="field">
            <span>说明文案（每行一条）</span>
            <textarea id="ann-copy" placeholder="输入展示在公告卡上的短句，每行一条">${esc((ann?.copyLines || []).join("\n"))}</textarea>
          </label>
          <div class="form-grid-2">
            <label class="field">
              <span>视觉主题</span>
              <select id="ann-theme">
                <option value="discover" ${(ann?.theme || "discover") === "discover" ? "selected" : ""}>发现蓝 (discover)</option>
                <option value="create" ${ann?.theme === "create" ? "selected" : ""}>创作青 (create)</option>
                <option value="discuss" ${ann?.theme === "discuss" ? "selected" : ""}>社区紫蓝 (discuss)</option>
              </select>
            </label>
            <label class="field">
              <span>排序权重（越小越靠前）</span>
              <input id="ann-sort" class="input" type="number" min="0" max="999" value="${esc(ann?.sort_order ?? 10)}" />
            </label>
          </div>
          <div class="form-grid-2">
            <label class="field">
              <span>跳转动作</span>
              <select id="ann-action-type">
                <option value="profile-plaza" ${(ann?.action_type || "profile-plaza") === "profile-plaza" ? "selected" : ""}>进入作品广场</option>
                <option value="publish" ${ann?.action_type === "publish" ? "selected" : ""}>打开发布作品</option>
                <option value="forum" ${ann?.action_type === "forum" ? "selected" : ""}>进入校园论坛</option>
              </select>
            </label>
            <label class="field">
              <span>按钮文案</span>
              <input id="ann-action-label" class="input" type="text" value="${esc(ann?.action_label || "立即查看")}" />
            </label>
          </div>
          <label class="checkbox-row">
            <input id="ann-active" type="checkbox" ${ann ? (ann.isActive ? "checked" : "") : "checked"} />
            <span>立即上线展示在 App 首页轮播中</span>
          </label>
        </div>
      `,
      actions: [
        { label: "取消", cls: "btn-secondary" },
        {
          label: isEdit ? "保存修改" : "创建公告",
          cls: "btn-primary",
          onClick: async () => {
            const payload = {
              title: $("#ann-title").value.trim(),
              line1: $("#ann-line1").value.trim(),
              line2: $("#ann-line2").value.trim(),
              copyLines: $("#ann-copy").value.split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
              artKey: ann?.art_key || "hero",
              coverUrl: ann?.cover_url || "",
              actionType: $("#ann-action-type").value,
              actionLabel: $("#ann-action-label").value.trim() || "立即查看",
              theme: $("#ann-theme").value,
              sortOrder: Number($("#ann-sort").value || 10),
              isActive: $("#ann-active").checked,
            };
            if (!payload.title || !payload.line1 || !payload.line2) {
              toast("请填写公告标题与双行主标题", true);
              return true;
            }
            if (isEdit) {
              await api(`/api/v1/admin/announcements/${encodeURIComponent(ann.id)}`, { method: "PATCH", body: payload });
              toast("公告已更新");
            } else {
              await api("/api/v1/admin/announcements", { method: "POST", body: payload });
              toast("新公告已创建");
            }
            await renderAnnouncements();
          },
        },
      ],
    });
  }

  async function renderAnnouncements() {
    const data = await api("/api/v1/admin/announcements");
    state.cache.announcements = data.items || [];

    workspace.innerHTML = `
      <div class="toolbar">
        <div class="cell-meta">共 ${state.cache.announcements.length} 条公告，按排序权重升序下发给原生 App 首页轮播</div>
        <button id="create-ann-btn" type="button" class="btn btn-primary">+ 新建公告</button>
      </div>
      <div class="ann-grid">
        ${state.cache.announcements.map((a) => `
          <article class="ann-card">
            <div class="ann-card-top">
              <span class="pill ${a.isActive ? "pill-green" : "pill-gray"}">${a.isActive ? "已启用" : "已停用"}</span>
              <span class="code-chip">排序 #${a.sort_order} · ${esc(a.theme)}</span>
            </div>
            <h3>${esc(a.line1)}<br/>${esc(a.line2)}</h3>
            <ul class="ann-copy">
              ${(a.copyLines || []).map((line) => `<li>${esc(line)}</li>`).join("") || "<li>暂无补充文案</li>"}
            </ul>
            <div class="ann-meta">
              <span>动作：${esc(a.action_label)}</span>
              <div class="actions-cell">
                <button type="button" class="btn btn-secondary btn-sm" data-ann-edit="${esc(a.id)}">编辑</button>
                <button type="button" class="btn btn-danger btn-sm" data-ann-del="${esc(a.id)}">删除</button>
              </div>
            </div>
          </article>
        `).join("") || `<div class="card"><div class="empty-box">暂无公告，请点击右上角新建</div></div>`}
      </div>
    `;

    $("#create-ann-btn").addEventListener("click", () => openAnnouncementModal(null));
    $$("[data-ann-edit]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const ann = state.cache.announcements.find((x) => x.id === btn.dataset.annEdit);
        if (ann) openAnnouncementModal(ann);
      });
    });
    $$("[data-ann-del]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const ann = state.cache.announcements.find((x) => x.id === btn.dataset.annDel);
        openModal({
          title: "删除首页公告",
          bodyHtml: `<p style="margin:0;color:var(--ink-secondary)">确定删除公告「<strong>${esc(ann?.title || "")}</strong>」？删除后将不再下发到端侧首页。</p>`,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: "确认删除",
              cls: "btn-danger",
              onClick: async () => {
                await api(`/api/v1/admin/announcements/${encodeURIComponent(btn.dataset.annDel)}`, { method: "DELETE" });
                toast("公告已删除");
                await renderAnnouncements();
              },
            },
          ],
        });
      });
    });
  }

  /* ==================== 7. Governance (Reports & Opinions) ==================== */
  async function renderGovernance() {
    const [repData, opData] = await Promise.all([
      api("/api/v1/admin/reports"),
      api("/api/v1/admin/opinions"),
    ]);
    state.cache.reports = repData.items || [];
    state.cache.opinions = opData.items || [];
    const tab = state.filters.govTab;

    workspace.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div class="seg-tabs">
            <button type="button" class="seg-tab ${tab === "reports" ? "active" : ""}" data-gov-tab="reports">内容举报 (${state.cache.reports.length})</button>
            <button type="button" class="seg-tab ${tab === "opinions" ? "active" : ""}" data-gov-tab="opinions">平台意见 (${state.cache.opinions.length})</button>
          </div>
        </div>
        <div class="table-wrap">
          ${tab === "reports" ? `
            <table class="data-table">
              <thead><tr><th>被举报对象</th><th>原因与详情</th><th>举报人</th><th>状态</th><th>提交时间</th><th>操作</th></tr></thead>
              <tbody>
                ${state.cache.reports.map((r) => `
                  <tr>
                    <td><span class="code-chip">${esc(r.target_type)}</span> <span class="cell-meta">${esc(r.target_id)}</span></td>
                    <td>
                      <span class="cell-title">${esc(r.reason)}</span>
                      <span class="cell-sub">${esc(r.detail || "")}</span>
                      ${r.handle_note ? `<span class="cell-sub">处理记录：${esc(r.handle_note)}</span>` : ""}
                    </td>
                    <td>${esc(r.reporter_name || r.reporter_id)}</td>
                    <td>
                      ${r.status === "open" ? `<span class="pill pill-red">待处理</span>` : r.status === "resolved" ? `<span class="pill pill-green">已受理</span>` : `<span class="pill pill-gray">已驳回</span>`}
                    </td>
                    <td class="cell-meta">${fmtTime(r.created_at)}</td>
                    <td>
                      ${r.status === "open"
                        ? `<button type="button" class="btn btn-primary btn-sm" data-rep-handle="${esc(r.id)}">处置举报</button>`
                        : `<span class="cell-meta">${fmtTime(r.handled_at)}</span>`}
                    </td>
                  </tr>
                `).join("") || `<tr><td colspan="6" class="empty-box">暂无举报记录</td></tr>`}
              </tbody>
            </table>
          ` : `
            <table class="data-table">
              <thead><tr><th>分类</th><th>反馈内容</th><th>提交人 / 联系方式</th><th>状态</th><th>时间</th><th>操作</th></tr></thead>
              <tbody>
                ${state.cache.opinions.map((o) => `
                  <tr>
                    <td><span class="pill pill-blue">${esc(o.category)}</span></td>
                    <td>
                      <span class="cell-title">${esc(o.content)}</span>
                      ${o.reply_note ? `<span class="cell-sub">官方回复：${esc(o.reply_note)}</span>` : ""}
                    </td>
                    <td>
                      <span class="cell-title">${esc(o.user_name || "匿名用户")}</span>
                      <span class="cell-sub">${esc(o.contact || o.user_school || "未留联系方式")}</span>
                    </td>
                    <td>
                      ${o.status === "open" ? `<span class="pill pill-amber">待回复</span>` : o.status === "replied" ? `<span class="pill pill-green">已回复</span>` : `<span class="pill pill-gray">已阅</span>`}
                    </td>
                    <td class="cell-meta">${fmtTime(o.created_at)}</td>
                    <td>
                      <button type="button" class="btn btn-secondary btn-sm" data-op-reply="${esc(o.id)}">${o.reply_note ? "修改回复" : "回复"}</button>
                    </td>
                  </tr>
                `).join("") || `<tr><td colspan="6" class="empty-box">暂无用户意见</td></tr>`}
              </tbody>
            </table>
          `}
        </div>
      </div>
    `;

    $$("[data-gov-tab]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        state.filters.govTab = btn.dataset.govTab;
        renderGovernance();
      });
    });

    $$("[data-rep-handle]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const rep = state.cache.reports.find((x) => x.id === btn.dataset.repHandle);
        openModal({
          title: `处置举报 · ${rep?.target_type} / ${rep?.target_id}`,
          bodyHtml: `
            <div class="form-stack">
              <p style="margin:0;color:var(--ink-secondary)"><strong>举报原因：</strong>${esc(rep?.reason || "")} — ${esc(rep?.detail || "")}</p>
              <label class="field">
                <span>处置结论</span>
                <select id="rep-status">
                  <option value="resolved">受理举报（确认违规）</option>
                  <option value="dismissed">驳回举报（未发现违规）</option>
                </select>
              </label>
              <label class="checkbox-row">
                <input id="rep-takedown" type="checkbox" checked />
                <span>受理时联动下架/隐藏目标内容（若目标为账号则执行禁言）</span>
              </label>
              <label class="field">
                <span>处理备注</span>
                <textarea id="rep-note" placeholder="记录核实过程与处置说明"></textarea>
              </label>
            </div>
          `,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: "提交处置",
              cls: "btn-primary",
              onClick: async () => {
                await api(`/api/v1/admin/reports/${encodeURIComponent(rep.id)}/resolve`, {
                  method: "POST",
                  body: {
                    status: $("#rep-status").value,
                    takedownTarget: $("#rep-takedown").checked,
                    handleNote: $("#rep-note").value.trim() || "已完成人工核实并处理",
                  },
                });
                toast("举报已处置");
                await refreshDashboardMeta();
                await renderGovernance();
              },
            },
          ],
        });
      });
    });

    $$("[data-op-reply]", workspace).forEach((btn) => {
      btn.addEventListener("click", () => {
        const op = state.cache.opinions.find((x) => x.id === btn.dataset.opReply);
        openModal({
          title: "回复平台意见",
          bodyHtml: `
            <div class="form-stack">
              <p style="margin:0;color:var(--ink-secondary)">${esc(op?.content || "")}</p>
              <label class="field">
                <span>回复内容</span>
                <textarea id="op-reply-text" placeholder="请输入给用户的回复或内部跟进记录">${esc(op?.reply_note || "")}</textarea>
              </label>
            </div>
          `,
          actions: [
            { label: "取消", cls: "btn-secondary" },
            {
              label: "保存回复",
              cls: "btn-primary",
              onClick: async () => {
                await api(`/api/v1/admin/opinions/${encodeURIComponent(op.id)}`, {
                  method: "PATCH",
                  body: { status: "replied", replyNote: $("#op-reply-text").value.trim() || "已收到建议，感谢反馈" },
                });
                toast("意见回复已保存");
                await refreshDashboardMeta();
                await renderGovernance();
              },
            },
          ],
        });
      });
    });
  }

  /* ==================== 8. Audit Logs ==================== */
  async function renderAudit() {
    const data = await api("/api/v1/admin/audit-logs?limit=80");
    state.cache.audits = data.items || [];
    workspace.innerHTML = `
      <div class="card">
        <div class="card-head">
          <div>
            <h2>管理操作审计记录</h2>
            <p>按时间倒序展示最近 80 条不可变审计日志</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>时间</th>
                <th>操作人</th>
                <th>动作</th>
                <th>目标对象</th>
                <th>变更明细</th>
              </tr>
            </thead>
            <tbody>
              ${state.cache.audits.map((a) => `
                <tr>
                  <td class="cell-meta">${fmtTime(a.createdAt)}</td>
                  <td>${esc(a.actorName || a.actorId)}</td>
                  <td><span class="code-chip">${esc(a.action)}</span></td>
                  <td class="cell-meta">${esc(a.targetType)} / ${esc(a.targetId)}</td>
                  <td><span class="cell-sub" style="margin-top:0">${esc(JSON.stringify(a.detail || {}))}</span></td>
                </tr>
              `).join("") || `<tr><td colspan="5" class="empty-box">暂无操作审计日志</td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  /* ==================== Auth & Boot ==================== */
  $("#fill-demo-btn").addEventListener("click", () => {
    $("#login-username").value = "admin";
    $("#login-password").value = "admin123456";
    $("#login-error").hidden = true;
  });

  $("#login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = $("#login-error");
    errBox.hidden = true;
    const submitBtn = $("#login-submit");
    submitBtn.disabled = true;
    try {
      const res = await api("/api/v1/auth/login", {
        method: "POST",
        body: {
          username: $("#login-username").value.trim(),
          password: $("#login-password").value,
        },
      });
      if (res.user?.role !== "admin") {
        throw new Error("该账号不是管理员，无法进入运营管理后台");
      }
      state.token = res.accessToken;
      state.admin = res.user;
      localStorage.setItem(TOKEN_KEY, res.accessToken);
      showConsole();
      toast(`欢迎回来，${res.user.name}`);
      await navigate("dashboard");
    } catch (err) {
      errBox.textContent = err.message;
      errBox.hidden = false;
    } finally {
      submitBtn.disabled = false;
    }
  });

  $("#logout-btn").addEventListener("click", async () => {
    try {
      await api("/api/v1/auth/logout", { method: "POST" });
    } catch (_) {
      // ignore logout error
    }
    clearSession();
    toast("已安全退出管理后台");
  });

  $("#refresh-btn").addEventListener("click", () => navigate(state.view));

  $$(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.view));
  });

  async function boot() {
    if (!state.token) {
      clearSession();
      return;
    }
    try {
      showConsole();
      await navigate("dashboard");
    } catch (_) {
      clearSession();
    }
  }

  boot();
})();
