(function () {
  'use strict';

  const PA = window.PlanetAdmin;
  const {
    api, esc, fmtTime, fmtDate, tag, toast, hasPerm, buildQuery, renderPager,
    openDrawer, closeDrawer, openModal, closeModal, confirmAction, downloadFile,
    svgLineChart, svgHBarList,
  } = PA;

  const WORK_STATUS_MAP = {
    published: ['已发布', 'ok'],
    pending: ['待审核', 'warn'],
    rejected: ['已驳回', 'danger'],
    offline: ['已下架', 'muted'],
  };
  const CERT_KIND_MAP = {
    student: ['学生认证 · 无蓝标', 'muted'],
    school: ['高校官方蓝标', 'brand'],
    company: ['合作企业蓝标', 'brand'],
  };
  const CERT_STATUS_MAP = {
    pending: ['待审批', 'warn'],
    approved: ['已通过', 'ok'],
    rejected: ['已驳回', 'danger'],
  };
  const POST_STATUS_MAP = {
    published: ['正常显示', 'ok'],
    hidden: ['已隐藏', 'warn'],
    deleted: ['已删除', 'danger'],
  };
  const COLLEGES = ['地球科学学院', '艺术学院', '信息工程学院', '管理学院', '宝石与材料学院'];
  const WORK_TYPES = ['智能体', '网页', '工作流', 'Skill', '安卓应用'];

  function statusBadge(val, map) {
    const entry = map[val] || [val || '-', 'muted'];
    return tag(entry[0], entry[1]);
  }

  /* ==================== 1. Dashboard ==================== */
  PA.views.dashboard = async function renderDashboard(root) {
    const data = await api('/api/v1/admin/dashboard');
    const k = data.kpis || {};
    const trend = data.trend7d || [];
    const pendingTotal = (k.pendingWorks || 0) + (k.pendingCerts || 0) + (k.openReports || 0) + (k.openOpinions || 0);

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">工作台总览</h1>
          <div class="page-sub">平台业务增长、待审运营队列、API 服务健康与审计动态一览</div>
        </div>
        <div class="page-actions">
          ${hasPerm('works:view') ? `<button type="button" class="btn" data-nav="works">待审作品 (${k.pendingWorks || 0})</button>` : ''}
          ${hasPerm('certs:review') ? `<button type="button" class="btn" data-nav="certifications">待审认证 (${k.pendingCerts || 0})</button>` : ''}
          ${hasPerm('security:view') ? '<button type="button" class="btn btn-primary" data-nav="security">全端口安全核查</button>' : ''}
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label"><span>注册用户总量</span>${tag('7日 +' + (k.newUsers7d || 0), 'brand')}</div>
          <div class="kpi-value">${k.totalUsers || 0}</div>
          <div class="kpi-meta"><span>活跃租户 ${k.activeOrgs || 0}</span><span>·</span><span>蓝标 ${k.blueBadges || 0}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>已发布作品</span>${k.pendingWorks ? tag('待审 ' + k.pendingWorks, 'warn') : tag('队列清空', 'ok')}</div>
          <div class="kpi-value">${k.publishedWorks || 0}</div>
          <div class="kpi-meta"><span>作品总库 ${k.totalWorks || 0}</span><span>·</span><span>7日热度 ${k.trials7d || 0}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>社区内容规模</span>${tag('实时', 'muted')}</div>
          <div class="kpi-value">${k.totalPosts || 0}</div>
          <div class="kpi-meta"><span>帖子 ${k.totalPosts || 0}</span><span>·</span><span>评论 ${k.totalComments || 0}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>待治理与审批</span>${pendingTotal > 0 ? tag('需关注', 'warn') : tag('正常', 'ok')}</div>
          <div class="kpi-value">${pendingTotal}</div>
          <div class="kpi-meta"><span>认证 ${k.pendingCerts || 0}</span><span>·</span><span>举报 ${k.openReports || 0}</span><span>·</span><span>意见 ${k.openOpinions || 0}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>24h API 吞吐</span>${(k.errors24h || 0) > 0 ? tag('5xx ' + k.errors24h, 'danger') : tag('0 错误', 'ok')}</div>
          <div class="kpi-value">${k.requests24h || 0}</div>
          <div class="kpi-meta"><span>均值延迟 ${k.avgLatency24h || 0} ms</span><span>·</span><span>在线会话 ${k.activeSessions || 0}</span></div>
        </div>
      </div>

      <div class="grid-2-1">
        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">近 7 日业务与接口活跃趋势</div>
              <div class="card-sub">按 UTC 自然日聚合新增作品、帖子与接口请求量</div>
            </div>
            ${hasPerm('analytics:view') ? '<button type="button" class="btn btn-sm" data-nav="analytics">进入 BI 分析</button>' : ''}
          </div>
          <div class="card-body">
            ${svgLineChart({
              labels: trend.map((d) => d.date),
              series: [
                { name: 'API 请求', color: '#165DFF', data: trend.map((d) => d.requests), area: true },
                { name: '新增作品', color: '#00B42A', data: trend.map((d) => d.works) },
                { name: '新增用户', color: '#FF7D00', data: trend.map((d) => d.users) },
                { name: '社区发帖', color: '#722ED1', data: trend.map((d) => d.posts) },
              ],
            })}
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">学院作品产出分布</div>
              <div class="card-sub">已发布作品数与 7 日综合热度</div>
            </div>
          </div>
          <div class="card-body">
            ${svgHBarList(data.byCollege || [], {
              labelKey: 'college',
              valueKey: 'count',
              subFormatter: (x) => `${x.count} 件 · 热度 ${x.heat || 0}`,
            })}
          </div>
        </section>
      </div>

      <div class="grid-2">
        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">运维作业与系统巡检状态</div>
              <div class="card-sub">内置 5 项例行维护、备份与安全巡检任务</div>
            </div>
            ${hasPerm('ops:view') ? '<button type="button" class="btn btn-sm" data-nav="ops_db_jobs">运维作业台</button>' : ''}
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>作业名称</th><th>最近状态</th><th>摘要</th><th>最近执行</th></tr></thead>
              <tbody>
                ${(data.opsJobs || []).map((j) => `
                  <tr>
                    <td class="cell-title">${esc(j.name)}</td>
                    <td>${j.last_status === 'success' ? tag('成功', 'ok') : tag(j.last_status || 'idle', 'muted')}</td>
                    <td class="text-secondary" style="max-width:240px;">${esc(j.last_summary || '-')}</td>
                    <td class="mono text-muted">${fmtTime(j.last_run_at)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="4" class="empty-state">暂无作业记录</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">近期操作审计流水</div>
              <div class="card-sub">不可变管理员操作追踪（含来源 IP）</div>
            </div>
            ${hasPerm('audit:view') ? '<button type="button" class="btn btn-sm" data-nav="audit">全部日志</button>' : ''}
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>时间</th><th>操作人</th><th>动作</th><th>目标</th><th>IP</th></tr></thead>
              <tbody>
                ${(data.recentAudits || []).slice(0, 8).map((a) => `
                  <tr>
                    <td class="mono text-muted">${fmtTime(a.createdAt)}</td>
                    <td>${esc(a.actorName || '-')}</td>
                    <td><span class="mono">${esc(a.action)}</span></td>
                    <td class="text-secondary">${esc(a.targetType)}:${esc(a.targetId)}</td>
                    <td class="mono text-muted">${esc(a.clientIp || '-')}</td>
                  </tr>
                `).join('') || '<tr><td colspan="5" class="empty-state">暂无审计记录</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    `;

    root.addEventListener('click', (e) => {
      const navBtn = e.target.closest('[data-nav]');
      if (navBtn && PA.navigate) PA.navigate(navBtn.dataset.nav);
    });
  };

  /* ==================== 2. BI Analytics ==================== */
  let analyticsDays = 14;
  PA.views.analytics = async function renderAnalytics(root) {
    const data = await api(`/api/v1/admin/analytics?days=${analyticsDays}`);
    const series = data.series || [];
    const funnel = data.funnel || [];
    const funnelBase = Math.max(1, (funnel[0] && funnel[0].count) || 1);

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">BI 数据分析</h1>
          <div class="page-sub">多周期业务增长趋势、作品转化漏斗、学院效能矩阵与热门检索词</div>
        </div>
        <div class="page-actions">
          ${[7, 14, 30].map((d) => `<button type="button" class="btn btn-sm ${analyticsDays === d ? 'btn-primary' : ''}" data-days="${d}">近 ${d} 天</button>`).join('')}
          ${hasPerm('works:view') ? '<button type="button" class="btn btn-sm" data-export="works">导出作品 CSV</button>' : ''}
        </div>
      </div>

      <div class="grid-2-1">
        <section class="card">
          <div class="card-head">
            <div class="card-title">近 ${analyticsDays} 天核心增长曲线</div>
            <div class="card-sub">用户、作品、社区帖子、评论与 API 请求趋势</div>
          </div>
          <div class="card-body">
            ${svgLineChart({
              labels: series.map((s) => s.date),
              height: 210,
              series: [
                { name: 'API 请求', color: '#165DFF', data: series.map((s) => s.requests), area: true },
                { name: '新增用户', color: '#00B42A', data: series.map((s) => s.users) },
                { name: '新增作品', color: '#FF7D00', data: series.map((s) => s.works) },
                { name: '帖子与评论', color: '#722ED1', data: series.map((s) => (s.posts || 0) + (s.comments || 0)) },
              ],
            })}
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div class="card-title">作品生命周期转化漏斗</div>
            <div class="card-sub">相对提交总量的各阶段留存率</div>
          </div>
          <div class="card-body">
            ${svgHBarList(funnel, {
              labelKey: 'stage',
              valueKey: 'count',
              subFormatter: (x) => `${x.count} (${Math.round((x.count / funnelBase) * 100)}%)`,
            })}
          </div>
        </section>
      </div>

      <div class="grid-2">
        <section class="card">
          <div class="card-head">
            <div class="card-title">学院效能矩阵</div>
            <div class="card-sub">各学院作品产出、7 日热度、30 日触达与平均评分</div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>学院</th><th class="col-num">总提交</th><th class="col-num">已发布</th><th class="col-num">7日热度</th><th class="col-num">30日触达</th><th class="col-num">均分</th></tr></thead>
              <tbody>
                ${(data.byCollege || []).map((c) => `
                  <tr>
                    <td class="cell-title">${esc(c.college)}</td>
                    <td class="col-num">${c.totalWorks}</td>
                    <td class="col-num">${c.publishedWorks}</td>
                    <td class="col-num">${c.heat7d}</td>
                    <td class="col-num">${c.users30d}</td>
                    <td class="col-num">${Number(c.avgRating || 0).toFixed(2)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无数据</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div class="card-title">交付形态与热门检索词</div>
            <div class="card-sub">已发布作品交付渠道及用户搜索热词</div>
          </div>
          <div class="card-body stack-14">
            <div>
              ${svgHBarList(data.byDelivery || [], {
                labelKey: 'delivery',
                valueKey: 'count',
                subFormatter: (x) => `${x.count} 件 · 热度 ${x.heat7d}`,
                tone: 'ok',
              })}
            </div>
            <div>
              <div class="section-divider"><span>热门搜索关键词</span><span class="text-muted">Top 12</span></div>
              <div style="display:flex;flex-wrap:wrap;gap:6px;">
                ${(data.searchTerms || []).map((t) => `<span class="tag tag-brand">${esc(t.keyword)} · ${t.count}</span>`).join('') || '<span class="text-muted">暂无搜索记录</span>'}
              </div>
            </div>
          </div>
        </section>
      </div>

      <div class="grid-2">
        <section class="card">
          <div class="card-head"><div class="card-title">热门作品 Top 10</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>作品</th><th>学院 / 类型</th><th class="col-num">7日热度</th><th class="col-num">点赞</th><th class="col-num">收藏</th><th class="col-num">评分</th></tr></thead>
              <tbody>
                ${(data.topWorks || []).map((w) => `
                  <tr>
                    <td><div class="cell-title">${esc(w.title)}</div><div class="cell-sub">${esc(w.author_name || '-')}</div></td>
                    <td>${esc(w.college)} · ${tag(w.work_type, 'muted')}</td>
                    <td class="col-num">${w.heat_7d}</td>
                    <td class="col-num">${w.likes}</td>
                    <td class="col-num">${w.saves}</td>
                    <td class="col-num">${Number(w.rating_avg || 0).toFixed(1)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无热门作品</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><div class="card-title">高产创作者排行</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>创作者</th><th>学院/机构</th><th>标识</th><th class="col-num">已发布</th><th class="col-num">总热度</th></tr></thead>
              <tbody>
                ${(data.topAuthors || []).map((a) => `
                  <tr>
                    <td class="cell-title">${esc(a.name)}</td>
                    <td class="text-secondary">${esc(a.school || '-')}</td>
                    <td>${a.verified_badge && a.verified_badge !== 'none' ? tag(a.verified_badge === 'school' ? '高校蓝标' : '企业蓝标', 'brand') : tag('普通/学生', 'muted')}</td>
                    <td class="col-num">${a.work_count}</td>
                    <td class="col-num">${a.total_heat}</td>
                  </tr>
                `).join('') || '<tr><td colspan="5" class="empty-state">暂无创作者排行</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    `;

    root.addEventListener('click', (e) => {
      const dBtn = e.target.closest('[data-days]');
      if (dBtn) {
        analyticsDays = Number(dBtn.dataset.days);
        PA.renderCurrentView();
        return;
      }
      const exp = e.target.closest('[data-export="works"]');
      if (exp) downloadFile('/api/v1/admin/works/export', 'works_export.csv');
    });
  };

  /* ==================== 3. Works Review & Lifecycle (ProTable + Drawer) ==================== */
  const workFilter = { status: '', college: '', workType: '', featured: '', q: '', page: 1, pageSize: 15 };

  async function openWorkDrawer(workId) {
    const data = await api(`/api/v1/admin/works/${encodeURIComponent(workId)}`);
    const w = data.work;
    const canReview = hasPerm('works:review');
    const body = openDrawer({
      title: w.title,
      subtitle: `ID: ${w.id} · 作者: ${w.author_name || '-'} (${w.author_school || '-'})`,
      bodyHtml: `
        <dl class="kv-grid">
          <div class="kv-item"><dt>当前状态</dt><dd>${statusBadge(w.status, WORK_STATUS_MAP)}</dd></div>
          <div class="kv-item"><dt>所属学院 / 类型</dt><dd>${esc(w.college)} · ${esc(w.work_type)} (${esc(w.delivery)})</dd></div>
          <div class="kv-item"><dt>互动数据</dt><dd class="tabular">7日热度 ${w.heat_7d} · 点赞 ${w.like_count} · 收藏 ${w.save_count} · 试用 ${w.trial_count}</dd></div>
          <div class="kv-item"><dt>创建时间</dt><dd class="mono">${fmtTime(w.created_at)}</dd></div>
          <div class="kv-item" style="grid-column:1 / -1;"><dt>访问入口</dt><dd class="mono">${w.entry_url ? `<a href="${esc(w.entry_url)}" target="_blank" rel="noopener noreferrer">${esc(w.entry_url)}</a>` : '-'}</dd></div>
          <div class="kv-item" style="grid-column:1 / -1;"><dt>一句话简介</dt><dd>${esc(w.short_desc || '-')}</dd></div>
          <div class="kv-item" style="grid-column:1 / -1;"><dt>作品详细介绍</dt><dd style="white-space:pre-wrap;">${esc(w.description || '-')}</dd></div>
          <div class="kv-item" style="grid-column:1 / -1;"><dt>标签</dt><dd>${(w.tags || []).map((t) => tag(t, 'brand')).join(' ') || '-'}</dd></div>
        </dl>

        ${canReview ? `
          <div class="section-divider"><span>审核与运营处置</span></div>
          <form id="work-review-form" class="stack-14">
            <div class="form-grid-2">
              <div class="field">
                <label for="wf-status">发布状态</label>
                <select id="wf-status" name="status">
                  <option value="published" ${w.status === 'published' ? 'selected' : ''}>已发布 (published)</option>
                  <option value="pending" ${w.status === 'pending' ? 'selected' : ''}>待审核 (pending)</option>
                  <option value="rejected" ${w.status === 'rejected' ? 'selected' : ''}>已驳回 (rejected)</option>
                  <option value="offline" ${w.status === 'offline' ? 'selected' : ''}>已下架 (offline)</option>
                </select>
              </div>
              <div class="field">
                <label>首页曝光位</label>
                <div style="display:flex;gap:14px;padding-top:6px;">
                  <label class="switch-wrap"><input type="checkbox" name="featured" ${w.featured ? 'checked' : ''} /> 首页精选</label>
                  <label class="switch-wrap"><input type="checkbox" name="nominated" ${w.nominated ? 'checked' : ''} /> 评优提名</label>
                </div>
              </div>
            </div>
            <div class="field">
              <label for="wf-note">审核意见 / 变更备注（写入审计日志）</label>
              <input id="wf-note" name="reviewNote" type="text" placeholder="例如：合规核验通过，加入首页精选" />
            </div>
            <div style="display:flex;justify-content:flex-end;gap:8px;">
              <button type="submit" class="btn btn-primary">保存审核状态</button>
            </div>
          </form>
        ` : ''}

        <div class="section-divider"><span>版本记录 (${(data.versions || []).length})</span></div>
        ${(data.versions || []).length ? (data.versions || []).map((v) => `
          <div style="padding:8px 0;border-bottom:1px solid var(--border);font-size:12px;">
            <strong>${esc(v.version_tag)}</strong> · <span class="text-muted mono">${fmtTime(v.created_at)}</span>
            <div class="text-secondary" style="margin-top:2px;">${esc(v.changelog || '-')}</div>
          </div>
        `).join('') : '<div class="text-muted" style="font-size:12px;">暂无版本更新记录</div>'}

        <div class="section-divider"><span>用户评价 (${(data.reviews || []).length}) 与反馈 (${(data.feedbacks || []).length})</span></div>
        ${(data.reviews || []).map((r) => `
          <div style="padding:8px 0;border-bottom:1px solid var(--border);font-size:12px;">
            <strong>${esc(r.user_name || '-')}</strong> · ${tag(r.score + ' 分', 'brand')} · <span class="text-muted mono">${fmtTime(r.created_at)}</span>
            <div style="margin-top:2px;">${esc(r.comment || '-')}</div>
          </div>
        `).join('') || '<div class="text-muted" style="font-size:12px;">暂无用户评价</div>'}
      `,
    });

    const form = body.querySelector('#work-review-form');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        await api(`/api/v1/admin/works/${encodeURIComponent(w.id)}`, {
          method: 'PATCH',
          body: {
            status: fd.get('status'),
            featured: form.querySelector('[name="featured"]').checked,
            nominated: form.querySelector('[name="nominated"]').checked,
            reviewNote: String(fd.get('reviewNote') || ''),
          },
        });
        toast('作品状态已更新并写入审计日志', 'ok');
        closeDrawer();
        await PA.refreshBadges();
        await PA.renderCurrentView();
      });
    }
  }

  PA.views.works = async function renderWorks(root) {
    const qs = buildQuery(workFilter);
    const data = await api(`/api/v1/admin/works${qs}`);
    const items = data.items || [];
    const selected = new Set();
    const canReview = hasPerm('works:review');

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">作品审核与管理</h1>
          <div class="page-sub">全生命周期状态流转、批量审批与精选配置；点击标题打开右侧详情抽屉</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn" data-act="export">导出 CSV</button>
        </div>
      </div>

      <section class="card">
        <form class="filter-bar" id="works-filter-form">
          <select name="status">
            <option value="">全部状态</option>
            <option value="pending" ${workFilter.status === 'pending' ? 'selected' : ''}>待审核</option>
            <option value="published" ${workFilter.status === 'published' ? 'selected' : ''}>已发布</option>
            <option value="rejected" ${workFilter.status === 'rejected' ? 'selected' : ''}>已驳回</option>
            <option value="offline" ${workFilter.status === 'offline' ? 'selected' : ''}>已下架</option>
          </select>
          <select name="college">
            <option value="">全部学院</option>
            ${COLLEGES.map((c) => `<option value="${esc(c)}" ${workFilter.college === c ? 'selected' : ''}>${esc(c)}</option>`).join('')}
          </select>
          <select name="workType">
            <option value="">全部类型</option>
            ${WORK_TYPES.map((t) => `<option value="${esc(t)}" ${workFilter.workType === t ? 'selected' : ''}>${esc(t)}</option>`).join('')}
          </select>
          <select name="featured">
            <option value="">全部精选态</option>
            <option value="true" ${workFilter.featured === 'true' ? 'selected' : ''}>仅看精选</option>
            <option value="false" ${workFilter.featured === 'false' ? 'selected' : ''}>非精选</option>
          </select>
          <input type="text" name="q" value="${esc(workFilter.q)}" placeholder="搜索作品名 / ID / 作者" />
          <button type="submit" class="btn btn-primary">查询</button>
          <button type="button" class="btn" data-act="reset">重置</button>
        </form>

        <div id="works-batch-bar" class="batch-bar hidden">
          <div class="batch-info">已选择 <strong id="works-sel-count">0</strong> 件作品</div>
          <div class="batch-actions">
            <button type="button" class="btn btn-sm btn-ok" data-batch="approve">批量通过</button>
            <button type="button" class="btn btn-sm btn-danger" data-batch="reject">批量驳回</button>
            <button type="button" class="btn btn-sm" data-batch="feature">设为精选</button>
            <button type="button" class="btn btn-sm" data-batch="unfeature">取消精选</button>
            <button type="button" class="btn btn-sm btn-danger" data-batch="offline">批量下架</button>
          </div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                ${canReview ? '<th class="col-check"><input type="checkbox" id="works-check-all" aria-label="全选作品" /></th>' : ''}
                <th>作品名称 / ID</th>
                <th>作者 / 学院</th>
                <th>类型</th>
                <th>状态</th>
                <th class="col-num">热度 / 互动</th>
                <th>更新时间</th>
                <th class="col-actions">操作</th>
              </tr>
            </thead>
            <tbody>
              ${items.map((w) => `
                <tr>
                  ${canReview ? `<td class="col-check"><input type="checkbox" class="work-row-check" value="${esc(w.id)}" aria-label="选择 ${esc(w.title)}" /></td>` : ''}
                  <td>
                    <button type="button" class="btn-link" data-open-work="${esc(w.id)}" style="padding:0;text-align:left;">${esc(w.title)}</button>
                    ${w.featured ? tag('精选', 'brand') : ''}
                    <div class="cell-sub mono">${esc(w.id)}</div>
                  </td>
                  <td>
                    <div>${esc(w.author_name || '-')}</div>
                    <div class="cell-sub">${esc(w.college)}</div>
                  </td>
                  <td>${tag(w.work_type, 'muted')} <span class="text-muted">${esc(w.delivery)}</span></td>
                  <td>${statusBadge(w.status, WORK_STATUS_MAP)}</td>
                  <td class="col-num">
                    <div>${w.heat_7d} 热度</div>
                    <div class="cell-sub">${w.like_count} 赞 · ${w.save_count} 藏</div>
                  </td>
                  <td class="mono text-muted">${fmtTime(w.updated_at)}</td>
                  <td class="col-actions">
                    <button type="button" class="btn-link" data-open-work="${esc(w.id)}">详情</button>
                    ${canReview && w.status !== 'published' ? `<button type="button" class="btn-link is-ok" data-quick-work="published" data-id="${esc(w.id)}">通过</button>` : ''}
                    ${canReview && w.status === 'published' ? `<button type="button" class="btn-link is-danger" data-quick-work="offline" data-id="${esc(w.id)}">下架</button>` : ''}
                  </td>
                </tr>
              `).join('') || `<tr><td colspan="${canReview ? 8 : 7}" class="empty-state">未找到符合条件的作品</td></tr>`}
            </tbody>
          </table>
        </div>
        ${renderPager(data.total, data.page, data.pageSize)}
      </section>
    `;

    const updateBatchUI = () => {
      const bar = root.querySelector('#works-batch-bar');
      const cnt = root.querySelector('#works-sel-count');
      if (!bar || !cnt) return;
      cnt.textContent = String(selected.size);
      bar.classList.toggle('hidden', selected.size === 0);
    };

    root.querySelector('#works-filter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.currentTarget);
      workFilter.status = String(fd.get('status') || '');
      workFilter.college = String(fd.get('college') || '');
      workFilter.workType = String(fd.get('workType') || '');
      workFilter.featured = String(fd.get('featured') || '');
      workFilter.q = String(fd.get('q') || '').trim();
      workFilter.page = 1;
      PA.renderCurrentView();
    });

    root.addEventListener('change', (e) => {
      if (e.target.id === 'works-check-all') {
        const checked = e.target.checked;
        root.querySelectorAll('.work-row-check').forEach((cb) => {
          cb.checked = checked;
          if (checked) selected.add(cb.value); else selected.delete(cb.value);
        });
        updateBatchUI();
      } else if (e.target.classList.contains('work-row-check')) {
        if (e.target.checked) selected.add(e.target.value); else selected.delete(e.target.value);
        updateBatchUI();
      }
    });

    root.addEventListener('click', async (e) => {
      const resetBtn = e.target.closest('[data-act="reset"]');
      if (resetBtn) {
        Object.assign(workFilter, { status: '', college: '', workType: '', featured: '', q: '', page: 1 });
        PA.renderCurrentView();
        return;
      }
      if (e.target.closest('[data-act="export"]')) {
        downloadFile(`/api/v1/admin/works/export${buildQuery({ status: workFilter.status })}`, 'works_export.csv');
        return;
      }
      const pageBtn = e.target.closest('[data-page]');
      if (pageBtn && !pageBtn.disabled) {
        workFilter.page = Number(pageBtn.dataset.page);
        PA.renderCurrentView();
        return;
      }
      const openBtn = e.target.closest('[data-open-work]');
      if (openBtn) {
        await openWorkDrawer(openBtn.dataset.openWork);
        return;
      }
      const quickBtn = e.target.closest('[data-quick-work]');
      if (quickBtn) {
        const nextStatus = quickBtn.dataset.quickWork;
        await api(`/api/v1/admin/works/${encodeURIComponent(quickBtn.dataset.id)}`, {
          method: 'PATCH',
          body: { status: nextStatus, reviewNote: nextStatus === 'published' ? '快捷审核通过' : '运营快捷下架' },
        });
        toast(nextStatus === 'published' ? '作品已通过发布' : '作品已下架', 'ok');
        await PA.refreshBadges();
        await PA.renderCurrentView();
        return;
      }
      const batchBtn = e.target.closest('[data-batch]');
      if (batchBtn && selected.size > 0) {
        const act = batchBtn.dataset.batch;
        const ok = await confirmAction({
          title: '批量处理作品',
          message: `确定对已选中的 ${selected.size} 件作品执行「${batchBtn.textContent.trim()}」吗？操作将记入审计日志。`,
          danger: act === 'reject' || act === 'offline',
        });
        if (!ok) return;
        const res = await api('/api/v1/admin/works/batch', {
          method: 'POST',
          body: { ids: Array.from(selected), action: act, reviewNote: `批量操作:${act}` },
        });
        toast(`已批量更新 ${res.affected} 件作品`, 'ok');
        await PA.refreshBadges();
        await PA.renderCurrentView();
      }
    });
  };

  /* ==================== 4. Identity & Blue-Badge Certifications ==================== */
  const certFilter = { status: '', kind: '', q: '', page: 1, pageSize: 15 };

  PA.views.certifications = async function renderCertifications(root) {
    const data = await api(`/api/v1/admin/certifications${buildQuery(certFilter)}`);
    const items = data.items || [];
    const selected = new Set();

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">身份与官方蓝标认证</h1>
          <div class="page-sub">学生身份认证仅解锁作品发布权限（不授予蓝标）；高校与合作企业认证通过后自动授予官方蓝标</div>
        </div>
      </div>

      <section class="card">
        <form class="filter-bar" id="cert-filter-form">
          <select name="status">
            <option value="">全部审批态</option>
            <option value="pending" ${certFilter.status === 'pending' ? 'selected' : ''}>待审批</option>
            <option value="approved" ${certFilter.status === 'approved' ? 'selected' : ''}>已通过</option>
            <option value="rejected" ${certFilter.status === 'rejected' ? 'selected' : ''}>已驳回</option>
          </select>
          <select name="kind">
            <option value="">全部认证类型</option>
            <option value="student" ${certFilter.kind === 'student' ? 'selected' : ''}>学生身份认证（无蓝标）</option>
            <option value="school" ${certFilter.kind === 'school' ? 'selected' : ''}>高校官方蓝标</option>
            <option value="company" ${certFilter.kind === 'company' ? 'selected' : ''}>合作企业蓝标</option>
          </select>
          <input type="text" name="q" value="${esc(certFilter.q)}" placeholder="搜索姓名 / 账号 / 院校机构" />
          <button type="submit" class="btn btn-primary">查询</button>
          <button type="button" class="btn" data-act="reset">重置</button>
        </form>

        <div id="cert-batch-bar" class="batch-bar hidden">
          <div class="batch-info">已选择 <strong id="cert-sel-count">0</strong> 条待审申请</div>
          <div class="batch-actions">
            <button type="button" class="btn btn-sm btn-ok" data-batch="approved">批量通过</button>
            <button type="button" class="btn btn-sm btn-danger" data-batch="rejected">批量驳回</button>
          </div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th class="col-check"><input type="checkbox" id="cert-check-all" aria-label="全选待审认证" /></th>
                <th>申请人</th>
                <th>认证类别</th>
                <th>所属机构 / 院系</th>
                <th>备注与材料说明</th>
                <th>状态</th>
                <th>提交时间</th>
                <th class="col-actions">操作</th>
              </tr>
            </thead>
            <tbody>
              ${items.map((c) => `
                <tr>
                  <td class="col-check">${c.status === 'pending' ? `<input type="checkbox" class="cert-row-check" value="${esc(c.id)}" aria-label="选择 ${esc(c.user_name)}" />` : ''}</td>
                  <td><div class="cell-title">${esc(c.user_name)}</div><div class="cell-sub mono">@${esc(c.username)}</div></td>
                  <td>${statusBadge(c.kind, CERT_KIND_MAP)}</td>
                  <td><div>${esc(c.org_name)}</div><div class="cell-sub">${esc(c.unit_name || '-')}</div></td>
                  <td style="max-width:220px;"><div class="truncate" title="${esc(c.remark || '')}">${esc(c.remark || '-')}</div>${c.review_note ? `<div class="cell-sub">审核：${esc(c.review_note)}</div>` : ''}</td>
                  <td>${statusBadge(c.status, CERT_STATUS_MAP)}</td>
                  <td class="mono text-muted">${fmtTime(c.created_at)}</td>
                  <td class="col-actions">
                    ${c.status === 'pending' ? `
                      <button type="button" class="btn-link is-ok" data-review="approved" data-id="${esc(c.id)}">通过</button>
                      <button type="button" class="btn-link is-danger" data-review="rejected" data-id="${esc(c.id)}">驳回</button>
                    ` : '<span class="text-muted">已办结</span>'}
                  </td>
                </tr>
              `).join('') || '<tr><td colspan="8" class="empty-state">暂无认证申请记录</td></tr>'}
            </tbody>
          </table>
        </div>
        ${renderPager(data.total, data.page, data.pageSize)}
      </section>
    `;

    const syncSel = () => {
      root.querySelector('#cert-sel-count').textContent = String(selected.size);
      root.querySelector('#cert-batch-bar').classList.toggle('hidden', selected.size === 0);
    };

    root.querySelector('#cert-filter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.currentTarget);
      certFilter.status = String(fd.get('status') || '');
      certFilter.kind = String(fd.get('kind') || '');
      certFilter.q = String(fd.get('q') || '').trim();
      certFilter.page = 1;
      PA.renderCurrentView();
    });

    root.addEventListener('change', (e) => {
      if (e.target.id === 'cert-check-all') {
        root.querySelectorAll('.cert-row-check').forEach((cb) => {
          cb.checked = e.target.checked;
          if (e.target.checked) selected.add(cb.value); else selected.delete(cb.value);
        });
        syncSel();
      } else if (e.target.classList.contains('cert-row-check')) {
        if (e.target.checked) selected.add(e.target.value); else selected.delete(e.target.value);
        syncSel();
      }
    });

    root.addEventListener('click', async (e) => {
      if (e.target.closest('[data-act="reset"]')) {
        Object.assign(certFilter, { status: '', kind: '', q: '', page: 1 });
        PA.renderCurrentView();
        return;
      }
      const pBtn = e.target.closest('[data-page]');
      if (pBtn && !pBtn.disabled) {
        certFilter.page = Number(pBtn.dataset.page);
        PA.renderCurrentView();
        return;
      }
      const rBtn = e.target.closest('[data-review]');
      if (rBtn) {
        const decision = rBtn.dataset.review;
        const cid = rBtn.dataset.id;
        const { body, foot } = openModal({
          title: decision === 'approved' ? '确认通过认证申请' : '确认驳回认证申请',
          bodyHtml: `
            <div class="field">
              <label for="cert-note-input">审核备注</label>
              <input id="cert-note-input" type="text" value="${decision === 'approved' ? '信息核验通过' : ''}" placeholder="输入通过或驳回原因" />
            </div>
          `,
          footerHtml: `
            <button type="button" class="btn" data-mact="cancel">取消</button>
            <button type="button" class="btn ${decision === 'approved' ? 'btn-primary' : 'btn-danger-solid'}" data-mact="submit">${decision === 'approved' ? '确认通过' : '确认驳回'}</button>
          `,
        });
        foot.addEventListener('click', async (ev) => {
          const b = ev.target.closest('[data-mact]');
          if (!b) return;
          if (b.dataset.mact === 'submit') {
            const note = body.querySelector('#cert-note-input').value.trim();
            await api(`/api/v1/admin/certifications/${encodeURIComponent(cid)}/review`, {
              method: 'POST',
              body: { decision, reviewNote: note },
            });
            toast(decision === 'approved' ? '认证已通过' : '认证已驳回', 'ok');
            closeModal();
            await PA.refreshBadges();
            await PA.renderCurrentView();
          } else {
            closeModal();
          }
        }, { once: true });
        return;
      }
      const bBtn = e.target.closest('[data-batch]');
      if (bBtn && selected.size > 0) {
        const decision = bBtn.dataset.batch;
        const res = await api('/api/v1/admin/certifications/batch', {
          method: 'POST',
          body: { ids: Array.from(selected), decision, reviewNote: decision === 'approved' ? '批量审核通过' : '批量审核驳回' },
        });
        toast(`已处理 ${res.processed} 条（跳过 ${res.skipped} 条）`, 'ok');
        await PA.refreshBadges();
        await PA.renderCurrentView();
      }
    });
  };

  /* ==================== 5. Community Moderation (Posts + Comments) ==================== */
  let commTab = 'posts';
  const postFilter = { status: '', kind: '', q: '', page: 1, pageSize: 15 };
  const commentFilter = { status: '', q: '', page: 1, pageSize: 20 };

  PA.views.community = async function renderCommunity(root) {
    if (commTab === 'posts') {
      const data = await api(`/api/v1/admin/posts${buildQuery(postFilter)}`);
      const items = data.items || [];
      const selected = new Set();

      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">论坛与评论治理</h1>
            <div class="page-sub">管理社区主题帖置顶、热议标记、隐藏处置与全站评论审核</div>
          </div>
        </div>
        <section class="card">
          <div class="subtabs">
            <button type="button" class="subtab-btn is-active" data-ctab="posts">帖子管理 (${data.total || 0})</button>
            <button type="button" class="subtab-btn" data-ctab="comments">评论治理</button>
          </div>
          <form class="filter-bar" id="post-filter-form">
            <select name="status">
              <option value="">全部状态</option>
              <option value="published" ${postFilter.status === 'published' ? 'selected' : ''}>正常显示</option>
              <option value="hidden" ${postFilter.status === 'hidden' ? 'selected' : ''}>已隐藏</option>
              <option value="deleted" ${postFilter.status === 'deleted' ? 'selected' : ''}>已删除</option>
            </select>
            <select name="kind">
              <option value="">全部讨论类型</option>
              ${['观点评价', '比赛组队', '经验分享'].map((k) => `<option value="${k}" ${postFilter.kind === k ? 'selected' : ''}>${k}</option>`).join('')}
            </select>
            <input type="text" name="q" value="${esc(postFilter.q)}" placeholder="搜索标题 / 正文 / 作者" />
            <button type="submit" class="btn btn-primary">查询</button>
          </form>
          <div id="post-batch-bar" class="batch-bar hidden">
            <div class="batch-info">已选择 <strong id="post-sel-count">0</strong> 条帖子</div>
            <div class="batch-actions">
              <button type="button" class="btn btn-sm" data-pbatch="pin">批量置顶</button>
              <button type="button" class="btn btn-sm" data-pbatch="hot">标为热议</button>
              <button type="button" class="btn btn-sm btn-ok" data-pbatch="publish">批量恢复</button>
              <button type="button" class="btn btn-sm btn-danger" data-pbatch="hide">批量隐藏</button>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="col-check"><input type="checkbox" id="post-check-all" aria-label="全选帖子" /></th>
                  <th>帖子标题与摘要</th>
                  <th>作者 / 分类</th>
                  <th>标签与状态</th>
                  <th class="col-num">互动</th>
                  <th>发布时间</th>
                  <th class="col-actions">操作</th>
                </tr>
              </thead>
              <tbody>
                ${items.map((p) => `
                  <tr>
                    <td class="col-check"><input type="checkbox" class="post-row-check" value="${esc(p.id)}" /></td>
                    <td style="max-width:300px;">
                      <div class="cell-title truncate">${esc(p.title)}</div>
                      <div class="cell-sub truncate">${esc((p.content || '').slice(0, 72))}</div>
                    </td>
                    <td><div>${esc(p.author_name || '-')}</div><div class="cell-sub">${esc(p.kind)}</div></td>
                    <td>
                      ${statusBadge(p.status, POST_STATUS_MAP)}
                      ${p.is_pinned ? tag('置顶', 'brand') : ''}
                      ${p.is_hot ? tag('热议', 'warn') : ''}
                    </td>
                    <td class="col-num">${p.like_count} 赞 · ${p.comment_count} 评</td>
                    <td class="mono text-muted">${fmtTime(p.created_at)}</td>
                    <td class="col-actions">
                      <button type="button" class="btn-link" data-pact="pin" data-id="${esc(p.id)}" data-val="${p.is_pinned ? '0' : '1'}">${p.is_pinned ? '取消置顶' : '置顶'}</button>
                      <button type="button" class="btn-link" data-pact="hot" data-id="${esc(p.id)}" data-val="${p.is_hot ? '0' : '1'}">${p.is_hot ? '取消热议' : '热议'}</button>
                      <button type="button" class="btn-link ${p.status === 'published' ? 'is-danger' : 'is-ok'}" data-pact="status" data-id="${esc(p.id)}" data-val="${p.status === 'published' ? 'hidden' : 'published'}">${p.status === 'published' ? '隐藏' : '恢复'}</button>
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="7" class="empty-state">暂无帖子数据</td></tr>'}
              </tbody>
            </table>
          </div>
          ${renderPager(data.total, data.page, data.pageSize)}
        </section>
      `;

      const syncPostSel = () => {
        root.querySelector('#post-sel-count').textContent = String(selected.size);
        root.querySelector('#post-batch-bar').classList.toggle('hidden', selected.size === 0);
      };
      root.querySelector('#post-filter-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        postFilter.status = String(fd.get('status') || '');
        postFilter.kind = String(fd.get('kind') || '');
        postFilter.q = String(fd.get('q') || '').trim();
        postFilter.page = 1;
        PA.renderCurrentView();
      });
      root.addEventListener('change', (e) => {
        if (e.target.id === 'post-check-all') {
          root.querySelectorAll('.post-row-check').forEach((cb) => {
            cb.checked = e.target.checked;
            if (e.target.checked) selected.add(cb.value); else selected.delete(cb.value);
          });
          syncPostSel();
        } else if (e.target.classList.contains('post-row-check')) {
          if (e.target.checked) selected.add(e.target.value); else selected.delete(e.target.value);
          syncPostSel();
        }
      });
      root.addEventListener('click', async (e) => {
        const tabBtn = e.target.closest('[data-ctab]');
        if (tabBtn) { commTab = tabBtn.dataset.ctab; PA.renderCurrentView(); return; }
        const pBtn = e.target.closest('[data-page]');
        if (pBtn && !pBtn.disabled) { postFilter.page = Number(pBtn.dataset.page); PA.renderCurrentView(); return; }
        const actBtn = e.target.closest('[data-pact]');
        if (actBtn) {
          const body = {};
          if (actBtn.dataset.pact === 'pin') body.isPinned = actBtn.dataset.val === '1';
          if (actBtn.dataset.pact === 'hot') body.isHot = actBtn.dataset.val === '1';
          if (actBtn.dataset.pact === 'status') body.status = actBtn.dataset.val;
          await api(`/api/v1/admin/posts/${encodeURIComponent(actBtn.dataset.id)}`, { method: 'PATCH', body });
          toast('帖子状态已更新', 'ok');
          PA.renderCurrentView();
          return;
        }
        const bBtn = e.target.closest('[data-pbatch]');
        if (bBtn && selected.size > 0) {
          const res = await api('/api/v1/admin/posts/batch', {
            method: 'POST',
            body: { ids: Array.from(selected), action: bBtn.dataset.pbatch },
          });
          toast(`已批量更新 ${res.affected} 条帖子`, 'ok');
          PA.renderCurrentView();
        }
      });
    } else {
      const data = await api(`/api/v1/admin/comments${buildQuery(commentFilter)}`);
      const items = data.items || [];
      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">论坛与评论治理</h1>
            <div class="page-sub">全站评论内容检索、违规删除与误删恢复</div>
          </div>
        </div>
        <section class="card">
          <div class="subtabs">
            <button type="button" class="subtab-btn" data-ctab="posts">帖子管理</button>
            <button type="button" class="subtab-btn is-active" data-ctab="comments">评论治理 (${data.total || 0})</button>
          </div>
          <form class="filter-bar" id="comment-filter-form">
            <select name="status">
              <option value="">全部状态</option>
              <option value="published" ${commentFilter.status === 'published' ? 'selected' : ''}>正常</option>
              <option value="deleted" ${commentFilter.status === 'deleted' ? 'selected' : ''}>已删除</option>
            </select>
            <input type="text" name="q" value="${esc(commentFilter.q)}" placeholder="搜索评论内容 / 作者 / 所属帖子" />
            <button type="submit" class="btn btn-primary">查询</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>评论内容</th><th>评论人</th><th>所属帖子</th><th>状态</th><th class="col-num">赞</th><th>时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${items.map((c) => `
                  <tr>
                    <td style="max-width:300px;">${esc(c.content)}</td>
                    <td>${esc(c.author_name || '-')}</td>
                    <td class="text-secondary truncate" style="max-width:180px;">${esc(c.post_title || '-')}</td>
                    <td>${c.status === 'published' ? tag('正常', 'ok') : tag('已删除', 'danger')}</td>
                    <td class="col-num">${c.like_count}</td>
                    <td class="mono text-muted">${fmtTime(c.created_at)}</td>
                    <td class="col-actions">
                      <button type="button" class="btn-link ${c.status === 'published' ? 'is-danger' : 'is-ok'}" data-cact="${c.status === 'published' ? 'deleted' : 'published'}" data-id="${esc(c.id)}">${c.status === 'published' ? '删除' : '恢复'}</button>
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="7" class="empty-state">暂无评论数据</td></tr>'}
              </tbody>
            </table>
          </div>
          ${renderPager(data.total, data.page, data.pageSize)}
        </section>
      `;

      root.querySelector('#comment-filter-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        commentFilter.status = String(fd.get('status') || '');
        commentFilter.q = String(fd.get('q') || '').trim();
        commentFilter.page = 1;
        PA.renderCurrentView();
      });
      root.addEventListener('click', async (e) => {
        const tabBtn = e.target.closest('[data-ctab]');
        if (tabBtn) { commTab = tabBtn.dataset.ctab; PA.renderCurrentView(); return; }
        const pBtn = e.target.closest('[data-page]');
        if (pBtn && !pBtn.disabled) { commentFilter.page = Number(pBtn.dataset.page); PA.renderCurrentView(); return; }
        const actBtn = e.target.closest('[data-cact]');
        if (actBtn) {
          await api(`/api/v1/admin/comments/${encodeURIComponent(actBtn.dataset.id)}`, {
            method: 'PATCH',
            body: { status: actBtn.dataset.cact, note: '管理员评论治理' },
          });
          toast('评论状态已更新', 'ok');
          PA.renderCurrentView();
        }
      });
    }
  };

  /* ==================== 6. Homepage Announcements ==================== */
  function openAnnouncementModal(ann) {
    const isEdit = Boolean(ann);
    const { body, foot } = openModal({
      title: isEdit ? '编辑首页公告' : '新建首页公告',
      bodyHtml: `
        <form id="ann-form" class="stack-14">
          <div class="field"><label>公告标题</label><input name="title" type="text" required value="${esc(ann ? ann.title : '')}" placeholder="如：2026 校园 AI 创作赛开启" /></div>
          <div class="form-grid-2">
            <div class="field"><label>主视觉首行文案</label><input name="line1" type="text" required value="${esc(ann ? ann.line1 : '')}" placeholder="如：发现校园" /></div>
            <div class="field"><label>主视觉次行文案</label><input name="line2" type="text" required value="${esc(ann ? ann.line2 : '')}" placeholder="如：原生 AI 作品" /></div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>主题配色</label>
              <select name="theme">
                ${['discover', 'create', 'discuss'].map((t) => `<option value="${t}" ${ann && ann.theme === t ? 'selected' : ''}>${t}</option>`).join('')}
              </select>
            </div>
            <div class="field"><label>排序值（越小越靠前）</label><input name="sortOrder" type="number" min="0" max="999" value="${ann ? ann.sort_order : 10}" /></div>
          </div>
          <div class="form-grid-2">
            <div class="field"><label>跳转动作类型</label><input name="actionType" type="text" value="${esc(ann ? ann.action_type : 'profile-plaza')}" /></div>
            <div class="field"><label>按钮文案</label><input name="actionLabel" type="text" value="${esc(ann ? ann.action_label : '探索精选作品')}" /></div>
          </div>
          <div class="field"><label>补充说明（每行一条）</label><textarea name="copyLines">${esc(ann ? (ann.copyLines || []).join('\n') : '')}</textarea></div>
          <label class="switch-wrap"><input type="checkbox" name="isActive" ${!ann || ann.isActive ? 'checked' : ''} /> 立即启用并在客户端轮播展示</label>
        </form>
      `,
      footerHtml: `
        <button type="button" class="btn" data-mact="cancel">取消</button>
        <button type="button" class="btn btn-primary" data-mact="save">${isEdit ? '保存更改' : '创建公告'}</button>
      `,
    });
    foot.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-mact]');
      if (!b) return;
      if (b.dataset.mact === 'cancel') { closeModal(); return; }
      const form = body.querySelector('#ann-form');
      const fd = new FormData(form);
      const payload = {
        title: String(fd.get('title') || '').trim(),
        line1: String(fd.get('line1') || '').trim(),
        line2: String(fd.get('line2') || '').trim(),
        theme: String(fd.get('theme') || 'discover'),
        sortOrder: Number(fd.get('sortOrder') || 10),
        actionType: String(fd.get('actionType') || 'profile-plaza').trim(),
        actionLabel: String(fd.get('actionLabel') || '探索精选作品').trim(),
        copyLines: String(fd.get('copyLines') || '').split('\n').map((s) => s.trim()).filter(Boolean),
        isActive: form.querySelector('[name="isActive"]').checked,
      };
      if (!payload.title || !payload.line1 || !payload.line2) {
        toast('请完整填写公告标题及两行主文案', 'warn');
        return;
      }
      if (isEdit) {
        await api(`/api/v1/admin/announcements/${encodeURIComponent(ann.id)}`, { method: 'PATCH', body: payload });
        toast('公告已更新', 'ok');
      } else {
        await api('/api/v1/admin/announcements', { method: 'POST', body: payload });
        toast('公告已创建', 'ok');
      }
      closeModal();
      PA.renderCurrentView();
    });
  }

  PA.views.announcements = async function renderAnnouncements(root) {
    const data = await api('/api/v1/admin/announcements');
    const items = data.items || [];
    const byId = new Map(items.map((x) => [x.id, x]));

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">首页公告配置</h1>
          <div class="page-sub">控制原生 Android 客户端与后续 Web 端首页顶栏 5 秒自动轮播的运营公告卡片</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn btn-primary" data-ann-new="1">新建公告</button>
        </div>
      </div>
      <section class="card">
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th class="col-num">排序</th><th>标题与主文案</th><th>主题</th><th>跳转动作</th><th>状态</th><th>更新时间</th><th class="col-actions">操作</th></tr></thead>
            <tbody>
              ${items.map((a) => `
                <tr>
                  <td class="col-num mono">${a.sort_order}</td>
                  <td><div class="cell-title">${esc(a.title)}</div><div class="cell-sub">${esc(a.line1)} / ${esc(a.line2)}</div></td>
                  <td>${tag(a.theme, 'brand')}</td>
                  <td><div>${esc(a.action_label)}</div><div class="cell-sub mono">${esc(a.action_type)}</div></td>
                  <td>${a.isActive ? tag('启用中', 'ok') : tag('已停用', 'muted')}</td>
                  <td class="mono text-muted">${fmtTime(a.updated_at)}</td>
                  <td class="col-actions">
                    <button type="button" class="btn-link" data-ann-edit="${esc(a.id)}">编辑</button>
                    <button type="button" class="btn-link is-danger" data-ann-del="${esc(a.id)}">删除</button>
                  </td>
                </tr>
              `).join('') || '<tr><td colspan="7" class="empty-state">暂无公告配置</td></tr>'}
            </tbody>
          </table>
        </div>
      </section>
    `;

    root.addEventListener('click', async (e) => {
      if (e.target.closest('[data-ann-new]')) { openAnnouncementModal(null); return; }
      const ed = e.target.closest('[data-ann-edit]');
      if (ed) { openAnnouncementModal(byId.get(ed.dataset.annEdit)); return; }
      const dl = e.target.closest('[data-ann-del]');
      if (dl) {
        const ok = await confirmAction({ title: '删除公告', message: '删除后客户端将不再展示该轮播卡片，确认删除？', danger: true });
        if (!ok) return;
        await api(`/api/v1/admin/announcements/${encodeURIComponent(dl.dataset.annDel)}`, { method: 'DELETE' });
        toast('公告已删除', 'ok');
        PA.renderCurrentView();
      }
    });
  };

  /* ==================== 7. Governance (Reports + Opinions) ==================== */
  let govTab = 'reports';
  const repFilter = { status: '', page: 1, pageSize: 15 };
  const opFilter = { status: '', page: 1, pageSize: 15 };

  PA.views.governance = async function renderGovernance(root) {
    if (govTab === 'reports') {
      const data = await api(`/api/v1/admin/reports${buildQuery(repFilter)}`);
      const items = data.items || [];
      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">举报与意见工单</h1>
            <div class="page-sub">受理违规举报并支持一键联动下架目标内容，集中答复师生功能建议</div>
          </div>
        </div>
        <section class="card">
          <div class="subtabs">
            <button type="button" class="subtab-btn is-active" data-gtab="reports">举报工单 (${data.total || 0})</button>
            <button type="button" class="subtab-btn" data-gtab="opinions">意见反馈</button>
          </div>
          <form class="filter-bar" id="rep-filter-form">
            <select name="status">
              <option value="">全部状态</option>
              <option value="open" ${repFilter.status === 'open' ? 'selected' : ''}>待处置</option>
              <option value="resolved" ${repFilter.status === 'resolved' ? 'selected' : ''}>已处置</option>
              <option value="dismissed" ${repFilter.status === 'dismissed' ? 'selected' : ''}>已驳回</option>
            </select>
            <button type="submit" class="btn btn-primary">筛选</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>目标对象</th><th>举报原因与说明</th><th>举报人</th><th>状态</th><th>提交时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${items.map((r) => `
                  <tr>
                    <td>${tag(r.target_type, 'brand')} <span class="mono">${esc(r.target_id)}</span></td>
                    <td style="max-width:280px;"><div class="cell-title">${esc(r.reason)}</div><div class="cell-sub">${esc(r.detail || '-')}</div></td>
                    <td>${esc(r.reporter_name || '-')}</td>
                    <td>${r.status === 'open' ? tag('待处置', 'warn') : r.status === 'resolved' ? tag('已处置', 'ok') : tag('已驳回', 'muted')}</td>
                    <td class="mono text-muted">${fmtTime(r.created_at)}</td>
                    <td class="col-actions">
                      ${r.status === 'open' ? `<button type="button" class="btn-link" data-resolve-rep="${esc(r.id)}">处置工单</button>` : `<span class="text-muted">${esc(r.handle_note || '已办结')}</span>`}
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无举报工单</td></tr>'}
              </tbody>
            </table>
          </div>
          ${renderPager(data.total, data.page, data.pageSize)}
        </section>
      `;

      root.querySelector('#rep-filter-form').addEventListener('submit', (e) => {
        e.preventDefault();
        repFilter.status = String(new FormData(e.currentTarget).get('status') || '');
        repFilter.page = 1;
        PA.renderCurrentView();
      });
      root.addEventListener('click', (e) => {
        const t = e.target.closest('[data-gtab]');
        if (t) { govTab = t.dataset.gtab; PA.renderCurrentView(); return; }
        const p = e.target.closest('[data-page]');
        if (p && !p.disabled) { repFilter.page = Number(p.dataset.page); PA.renderCurrentView(); return; }
        const rb = e.target.closest('[data-resolve-rep]');
        if (rb) {
          const rid = rb.dataset.resolveRep;
          const { body, foot } = openModal({
            title: '处置违规举报工单',
            bodyHtml: `
              <div class="stack-14">
                <div class="field">
                  <label>处置结论</label>
                  <select id="rep-res-status">
                    <option value="resolved">确认违规并办结</option>
                    <option value="dismissed">核查不属实，驳回举报</option>
                  </select>
                </div>
                <label class="switch-wrap"><input type="checkbox" id="rep-res-takedown" /> 同步联动下架/隐藏/删除目标对象</label>
                <div class="field"><label>处理说明</label><textarea id="rep-res-note" placeholder="记录核查依据与处置措施"></textarea></div>
              </div>
            `,
            footerHtml: `
              <button type="button" class="btn" data-mact="cancel">取消</button>
              <button type="button" class="btn btn-primary" data-mact="ok">提交处置</button>
            `,
          });
          foot.addEventListener('click', async (ev) => {
            const b = ev.target.closest('[data-mact]');
            if (!b) return;
            if (b.dataset.mact === 'ok') {
              await api(`/api/v1/admin/reports/${encodeURIComponent(rid)}/resolve`, {
                method: 'POST',
                body: {
                  status: body.querySelector('#rep-res-status').value,
                  takedownTarget: body.querySelector('#rep-res-takedown').checked,
                  handleNote: body.querySelector('#rep-res-note').value.trim(),
                },
              });
              toast('举报工单已办结', 'ok');
              closeModal();
              await PA.refreshBadges();
              await PA.renderCurrentView();
            } else {
              closeModal();
            }
          }, { once: true });
        }
      });
    } else {
      const data = await api(`/api/v1/admin/opinions${buildQuery(opFilter)}`);
      const items = data.items || [];
      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">举报与意见工单</h1>
            <div class="page-sub">跟踪师生提交的平台建议与产品问题并记录官方回复</div>
          </div>
        </div>
        <section class="card">
          <div class="subtabs">
            <button type="button" class="subtab-btn" data-gtab="reports">举报工单</button>
            <button type="button" class="subtab-btn is-active" data-gtab="opinions">意见反馈 (${data.total || 0})</button>
          </div>
          <form class="filter-bar" id="op-filter-form">
            <select name="status">
              <option value="">全部状态</option>
              <option value="open" ${opFilter.status === 'open' ? 'selected' : ''}>待回复</option>
              <option value="read" ${opFilter.status === 'read' ? 'selected' : ''}>已阅</option>
              <option value="replied" ${opFilter.status === 'replied' ? 'selected' : ''}>已回复</option>
            </select>
            <button type="submit" class="btn btn-primary">筛选</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>分类</th><th>反馈内容</th><th>提交人</th><th>状态</th><th>时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${items.map((o) => `
                  <tr>
                    <td>${tag(o.category || '建议', 'brand')}</td>
                    <td style="max-width:320px;"><div>${esc(o.content)}</div>${o.reply_note ? `<div class="cell-sub text-ok">回复：${esc(o.reply_note)}</div>` : ''}</td>
                    <td><div>${esc(o.user_name || '-')}</div><div class="cell-sub">${esc(o.contact || o.user_school || '')}</div></td>
                    <td>${o.status === 'open' ? tag('待回复', 'warn') : o.status === 'replied' ? tag('已回复', 'ok') : tag('已阅', 'muted')}</td>
                    <td class="mono text-muted">${fmtTime(o.created_at)}</td>
                    <td class="col-actions"><button type="button" class="btn-link" data-reply-op="${esc(o.id)}">答复</button></td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无意见反馈</td></tr>'}
              </tbody>
            </table>
          </div>
          ${renderPager(data.total, data.page, data.pageSize)}
        </section>
      `;

      root.querySelector('#op-filter-form').addEventListener('submit', (e) => {
        e.preventDefault();
        opFilter.status = String(new FormData(e.currentTarget).get('status') || '');
        opFilter.page = 1;
        PA.renderCurrentView();
      });
      root.addEventListener('click', (e) => {
        const t = e.target.closest('[data-gtab]');
        if (t) { govTab = t.dataset.gtab; PA.renderCurrentView(); return; }
        const p = e.target.closest('[data-page]');
        if (p && !p.disabled) { opFilter.page = Number(p.dataset.page); PA.renderCurrentView(); return; }
        const ob = e.target.closest('[data-reply-op]');
        if (ob) {
          const oid = ob.dataset.replyOp;
          const { body, foot } = openModal({
            title: '回复平台建议意见',
            bodyHtml: `
              <div class="stack-14">
                <div class="field">
                  <label>工单状态</label>
                  <select id="op-res-status">
                    <option value="replied">已回复 (replied)</option>
                    <option value="read">已阅待评估 (read)</option>
                  </select>
                </div>
                <div class="field"><label>答复内容</label><textarea id="op-res-note" placeholder="输入答复或排期说明"></textarea></div>
              </div>
            `,
            footerHtml: `
              <button type="button" class="btn" data-mact="cancel">取消</button>
              <button type="button" class="btn btn-primary" data-mact="ok">提交答复</button>
            `,
          });
          foot.addEventListener('click', async (ev) => {
            const b = ev.target.closest('[data-mact]');
            if (!b) return;
            if (b.dataset.mact === 'ok') {
              await api(`/api/v1/admin/opinions/${encodeURIComponent(oid)}`, {
                method: 'PATCH',
                body: { status: body.querySelector('#op-res-status').value, replyNote: body.querySelector('#op-res-note').value.trim() },
              });
              toast('意见工单已更新', 'ok');
              closeModal();
              await PA.refreshBadges();
              await PA.renderCurrentView();
            } else {
              closeModal();
            }
          }, { once: true });
        }
      });
    }
  };
})();
