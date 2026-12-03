(function () {
  'use strict';

  const PA = window.PlanetAdmin;
  const {
    api, esc, fmtTime, fmtDate, fmtBytes, fmtDuration, tag, toast, hasPerm,
    buildQuery, renderPager, openDrawer, closeDrawer, openModal, closeModal,
    confirmAction, downloadFile, svgLineChart, svgScoreGauge,
  } = PA;

  const USER_STATUS_MAP = {
    active: ['正常', 'ok'],
    muted: ['已禁言', 'warn'],
    banned: ['已封禁', 'danger'],
  };
  const ROLE_MAP = {
    admin: ['管理员', 'brand'],
    mentor: ['高校导师', 'ok'],
    enterprise: ['合作企业', 'warn'],
    student: ['学生', 'muted'],
  };
  const ORG_KIND_MAP = {
    university: ['高校主体', 'brand'],
    college: ['二级学院', 'ok'],
    enterprise: ['合作企业', 'warn'],
  };
  const SETTING_GROUP_LABELS = {
    general: '基础品牌与客户端',
    access: '注册与准入策略',
    content: '内容与认证审核策略',
    security: '安全风控与登录锁定',
    ops: '运维与上传限额',
  };

  function badge(val, map) {
    const entry = map[val] || [val || '-', 'muted'];
    return tag(entry[0], entry[1]);
  }

  /* ==================== 8. Multi-Org Tenants ==================== */
  const orgFilter = { kind: '', status: '', q: '' };

  function openOrgModal(org) {
    const isEdit = Boolean(org);
    const { body, foot } = openModal({
      title: isEdit ? `编辑组织：${org.name}` : '新建高校 / 院系 / 企业组织',
      bodyHtml: `
        <form id="org-form" class="stack-14">
          <div class="form-grid-2">
            <div class="field"><label>组织编码（字母/数字/_/-）</label><input name="code" type="text" required value="${esc(org ? org.code : '')}" placeholder="如：HGU_AI_LAB" /></div>
            <div class="field"><label>组织名称</label><input name="name" type="text" required value="${esc(org ? org.name : '')}" placeholder="如：人工智能学院" /></div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>组织类型</label>
              <select name="kind">
                <option value="university" ${org && org.kind === 'university' ? 'selected' : ''}>高校主体 (university)</option>
                <option value="college" ${!org || org.kind === 'college' ? 'selected' : ''}>二级学院 (college)</option>
                <option value="enterprise" ${org && org.kind === 'enterprise' ? 'selected' : ''}>合作企业 (enterprise)</option>
              </select>
            </div>
            <div class="field">
              <label>SaaS 套餐等级</label>
              <select name="planTier">
                <option value="standard" ${!org || org.plan_tier === 'standard' ? 'selected' : ''}>标准版 (standard)</option>
                <option value="pro" ${org && org.plan_tier === 'pro' ? 'selected' : ''}>专业版 (pro)</option>
                <option value="enterprise" ${org && org.plan_tier === 'enterprise' ? 'selected' : ''}>企业版 (enterprise)</option>
              </select>
            </div>
          </div>
          <div class="form-grid-2">
            <div class="field"><label>作品发布配额</label><input name="workQuota" type="number" min="10" max="100000" value="${org ? org.work_quota : 200}" /></div>
            <div class="field"><label>成员规模配额</label><input name="memberQuota" type="number" min="10" max="200000" value="${org ? org.member_quota : 500}" /></div>
          </div>
          <div class="form-grid-2">
            <div class="field"><label>联系人姓名</label><input name="contactName" type="text" value="${esc(org ? org.contact_name : '')}" /></div>
            <div class="field"><label>联系人邮箱</label><input name="contactEmail" type="email" value="${esc(org ? org.contact_email : '')}" /></div>
          </div>
          <div class="field">
            <label>租户状态</label>
            <select name="status">
              <option value="active" ${!org || org.status === 'active' ? 'selected' : ''}>正常启用 (active)</option>
              <option value="suspended" ${org && org.status === 'suspended' ? 'selected' : ''}>已暂停 (suspended)</option>
            </select>
          </div>
        </form>
      `,
      footerHtml: `
        <button type="button" class="btn" data-mact="cancel">取消</button>
        <button type="button" class="btn btn-primary" data-mact="save">${isEdit ? '保存变更' : '创建组织'}</button>
      `,
    });
    foot.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-mact]');
      if (!b) return;
      if (b.dataset.mact === 'cancel') { closeModal(); return; }
      const fd = new FormData(body.querySelector('#org-form'));
      const payload = {
        code: String(fd.get('code') || '').trim(),
        name: String(fd.get('name') || '').trim(),
        kind: String(fd.get('kind') || 'college'),
        planTier: String(fd.get('planTier') || 'standard'),
        workQuota: Number(fd.get('workQuota') || 200),
        memberQuota: Number(fd.get('memberQuota') || 500),
        contactName: String(fd.get('contactName') || '').trim(),
        contactEmail: String(fd.get('contactEmail') || '').trim(),
        status: String(fd.get('status') || 'active'),
      };
      try {
        if (isEdit) {
          await api(`/api/v1/admin/organizations/${encodeURIComponent(org.id)}`, { method: 'PATCH', body: payload });
          toast('组织配置已更新', 'ok');
        } else {
          await api('/api/v1/admin/organizations', { method: 'POST', body: payload });
          toast('组织租户已创建', 'ok');
        }
        closeModal();
        PA.renderCurrentView();
      } catch (err) {
        toast(err.message, 'danger');
      }
    });
  }

  PA.views.organizations = async function renderOrganizations(root) {
    const data = await api(`/api/v1/admin/organizations${buildQuery(orgFilter)}`);
    const items = data.items || [];
    const byId = new Map(items.map((x) => [x.id, x]));
    const totalMembers = items.reduce((acc, x) => acc + Number(x.member_count || 0), 0);
    const totalWorks = items.reduce((acc, x) => acc + Number(x.work_count || 0), 0);

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">多租户组织管理</h1>
          <div class="page-sub">统筹高校主体、二级学院与企业合作租户，管理成员容量与作品发布配额</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn btn-primary" data-org-new="1">新建组织</button>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label"><span>已接入组织</span></div><div class="kpi-value">${items.length}</div><div class="kpi-meta">活跃 ${items.filter((x) => x.status === 'active').length} 家</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>归属成员总数</span></div><div class="kpi-value">${totalMembers}</div><div class="kpi-meta">跨高校与企业租户</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>租户已发布作品</span></div><div class="kpi-value">${totalWorks}</div><div class="kpi-meta">受租户配额统计</div></div>
      </div>

      <section class="card">
        <form class="filter-bar" id="org-filter-form">
          <select name="kind">
            <option value="">全部组织类型</option>
            <option value="university" ${orgFilter.kind === 'university' ? 'selected' : ''}>高校主体</option>
            <option value="college" ${orgFilter.kind === 'college' ? 'selected' : ''}>二级学院</option>
            <option value="enterprise" ${orgFilter.kind === 'enterprise' ? 'selected' : ''}>合作企业</option>
          </select>
          <select name="status">
            <option value="">全部状态</option>
            <option value="active" ${orgFilter.status === 'active' ? 'selected' : ''}>启用中</option>
            <option value="suspended" ${orgFilter.status === 'suspended' ? 'selected' : ''}>已暂停</option>
          </select>
          <input type="text" name="q" value="${esc(orgFilter.q)}" placeholder="搜索组织名称 / 编码 / 联系人" />
          <button type="submit" class="btn btn-primary">查询</button>
        </form>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>组织名称 / 编码</th><th>类型 / 套餐</th><th>成员配额使用</th><th>作品配额使用</th><th>负责人</th><th>状态</th><th class="col-actions">操作</th></tr></thead>
            <tbody>
              ${items.map((o) => {
                const mPct = Math.min(100, Math.round(((o.member_count || 0) / Math.max(1, o.member_quota)) * 100));
                const wPct = Math.min(100, Math.round(((o.work_count || 0) / Math.max(1, o.work_quota)) * 100));
                return `
                  <tr>
                    <td><div class="cell-title">${esc(o.name)}</div><div class="cell-sub mono">${esc(o.code)}</div></td>
                    <td>${badge(o.kind, ORG_KIND_MAP)} ${tag(o.plan_tier, 'muted')}</td>
                    <td style="min-width:140px;">
                      <div class="tabular" style="font-size:12px;">${o.member_count || 0} / ${o.member_quota} (${mPct}%)</div>
                      <div class="hbar-track" style="margin-top:4px;"><div class="hbar-fill" style="width:${Math.max(2, mPct)}%"></div></div>
                    </td>
                    <td style="min-width:140px;">
                      <div class="tabular" style="font-size:12px;">${o.work_count || 0} / ${o.work_quota} (${wPct}%)</div>
                      <div class="hbar-track" style="margin-top:4px;"><div class="hbar-fill is-ok" style="width:${Math.max(2, wPct)}%"></div></div>
                    </td>
                    <td><div>${esc(o.contact_name || '-')}</div><div class="cell-sub mono">${esc(o.contact_email || '')}</div></td>
                    <td>${o.status === 'active' ? tag('启用中', 'ok') : tag('已暂停', 'danger')}</td>
                    <td class="col-actions">
                      <button type="button" class="btn-link" data-org-edit="${esc(o.id)}">编辑</button>
                      <button type="button" class="btn-link is-danger" data-org-del="${esc(o.id)}">删除</button>
                    </td>
                  </tr>
                `;
              }).join('') || '<tr><td colspan="7" class="empty-state">暂无组织数据</td></tr>'}
            </tbody>
          </table>
        </div>
      </section>
    `;

    root.querySelector('#org-filter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.currentTarget);
      orgFilter.kind = String(fd.get('kind') || '');
      orgFilter.status = String(fd.get('status') || '');
      orgFilter.q = String(fd.get('q') || '').trim();
      PA.renderCurrentView();
    });
    root.addEventListener('click', async (e) => {
      if (e.target.closest('[data-org-new]')) { openOrgModal(null); return; }
      const ed = e.target.closest('[data-org-edit]');
      if (ed) { openOrgModal(byId.get(ed.dataset.orgEdit)); return; }
      const dl = e.target.closest('[data-org-del]');
      if (dl) {
        const org = byId.get(dl.dataset.orgDel);
        const ok = await confirmAction({ title: '删除组织租户', message: `确认删除「${org.name}」？若组织下仍有成员则会被拦截。`, danger: true });
        if (!ok) return;
        try {
          await api(`/api/v1/admin/organizations/${encodeURIComponent(org.id)}`, { method: 'DELETE' });
          toast('组织已删除', 'ok');
          PA.renderCurrentView();
        } catch (err) {
          toast(err.message, 'danger');
        }
      }
    });
  };

  /* ==================== 9. Users Directory + 360 Drawer ==================== */
  const userFilter = { role: '', status: '', q: '', page: 1, pageSize: 15 };

  async function openUserDrawer(userId) {
    const [detail, rolesRes, orgsRes] = await Promise.all([
      api(`/api/v1/admin/users/${encodeURIComponent(userId)}`),
      hasPerm('rbac:manage') ? api('/api/v1/admin/rbac/roles').catch(() => ({ items: [] })) : Promise.resolve({ items: [] }),
      hasPerm('orgs:manage') ? api('/api/v1/admin/organizations').catch(() => ({ items: [] })) : Promise.resolve({ items: [] }),
    ]);
    const u = detail.user;
    const rolesList = rolesRes.items || [];
    const orgsList = orgsRes.items || [];

    const body = openDrawer({
      title: `${u.name} (@${u.username})`,
      subtitle: `用户ID: ${u.id} · 最近登录 IP: ${u.lastLoginIp || '-'}`,
      bodyHtml: `
        <dl class="kv-grid">
          <div class="kv-item"><dt>角色 / 后台权限组</dt><dd>${badge(u.role, ROLE_MAP)} ${u.adminRole ? tag(u.adminRole, 'muted') : ''}</dd></div>
          <div class="kv-item"><dt>账号状态</dt><dd>${badge(u.status, USER_STATUS_MAP)}</dd></div>
          <div class="kv-item"><dt>学生发作品权限</dt><dd>${u.studentVerified ? tag('已认证（无蓝标）', 'ok') : tag('未认证', 'muted')}</dd></div>
          <div class="kv-item"><dt>官方蓝标</dt><dd>${u.verifiedBadge !== 'none' ? tag((u.verifiedBadge === 'school' ? '高校蓝标' : '企业蓝标') + ' · ' + (u.verifiedLabel || ''), 'brand') : tag('无蓝标', 'muted')}</dd></div>
          <div class="kv-item"><dt>注册时间</dt><dd class="mono">${fmtTime(u.createdAt)}</dd></div>
          <div class="kv-item"><dt>最近登录时间</dt><dd class="mono">${fmtTime(u.lastLoginAt)}</dd></div>
        </dl>

        <div class="section-divider"><span>账号角色、组织与风控编辑</span></div>
        <form id="user-edit-form" class="stack-14">
          <div class="form-grid-2">
            <div class="field">
              <label>平台主角色</label>
              <select name="role">
                <option value="student" ${u.role === 'student' ? 'selected' : ''}>学生 (student)</option>
                <option value="mentor" ${u.role === 'mentor' ? 'selected' : ''}>高校导师 (mentor)</option>
                <option value="enterprise" ${u.role === 'enterprise' ? 'selected' : ''}>合作企业 (enterprise)</option>
                <option value="admin" ${u.role === 'admin' ? 'selected' : ''}>后台管理员 (admin)</option>
              </select>
            </div>
            <div class="field">
              <label>账号风控状态</label>
              <select name="status">
                <option value="active" ${u.status === 'active' ? 'selected' : ''}>正常 (active)</option>
                <option value="muted" ${u.status === 'muted' ? 'selected' : ''}>禁言 (muted)</option>
                <option value="banned" ${u.status === 'banned' ? 'selected' : ''}>封禁 (banned)</option>
              </select>
            </div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>后台 RBAC 角色（管理员生效）</label>
              <select name="adminRole">
                <option value="">不分配后台角色</option>
                ${(rolesList.length ? rolesList : [{ code: 'super_admin', name: '超级管理员' }, { code: 'content_auditor', name: '内容审核员' }, { code: 'ops_engineer', name: '运维工程师' }, { code: 'data_analyst', name: '数据分析师' }]).map((r) => `<option value="${esc(r.code)}" ${u.adminRole === r.code ? 'selected' : ''}>${esc(r.name)} (${esc(r.code)})</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>所属租户组织</label>
              <select name="orgId">
                <option value="">未绑定组织</option>
                ${orgsList.map((o) => `<option value="${esc(o.id)}" ${u.orgId === o.id ? 'selected' : ''}>${esc(o.name)}</option>`).join('')}
              </select>
            </div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>官方蓝标认证</label>
              <select name="verifiedBadge">
                <option value="none" ${u.verifiedBadge === 'none' ? 'selected' : ''}>无蓝标 (none)</option>
                <option value="school" ${u.verifiedBadge === 'school' ? 'selected' : ''}>高校官方蓝标 (school)</option>
                <option value="company" ${u.verifiedBadge === 'company' ? 'selected' : ''}>合作企业蓝标 (company)</option>
              </select>
            </div>
            <div class="field"><label>蓝标展示文案（校名/企名）</label><input name="verifiedLabel" type="text" value="${esc(u.verifiedLabel || '')}" /></div>
          </div>
          <label class="switch-wrap"><input type="checkbox" name="studentVerified" ${u.studentVerified ? 'checked' : ''} /> 授予学生身份认证（允许发布作品，不授予蓝标）</label>
          <div style="display:flex;justify-content:flex-end;gap:8px;">
            <button type="submit" class="btn btn-primary">保存用户变更</button>
          </div>
        </form>

        <div class="section-divider">
          <span>活跃登录会话 (${(detail.sessions || []).length})</span>
          <button type="button" class="btn btn-xs btn-danger" id="btn-kick-all">强制全部下线</button>
        </div>
        ${(detail.sessions || []).map((s) => `
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 0;border-bottom:1px solid var(--border);font-size:12px;">
            <div style="min-width:0;">
              <div class="mono">${esc(s.jti)} · ${esc(s.client_ip || '-')}</div>
              <div class="text-muted truncate">${esc(s.user_agent || 'Unknown UA')} · 最近活跃 ${fmtTime(s.last_seen_at)}</div>
            </div>
          </div>
        `).join('') || '<div class="text-muted" style="font-size:12px;">当前无活跃在线会话</div>'}

        <div class="section-divider"><span>紧急重置密码（将同步吊销全部旧令牌）</span></div>
        <form id="user-reset-pw-form" style="display:flex;gap:8px;">
          <input type="password" name="newPassword" minlength="8" maxlength="72" placeholder="输入新密码（至少 8 位）" required />
          <button type="submit" class="btn btn-danger">重置密码</button>
        </form>

        <div class="section-divider"><span>近期登录记录 (${(detail.logins || []).length})</span></div>
        ${(detail.logins || []).slice(0, 8).map((l) => `
          <div style="display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid var(--border);font-size:12px;">
            <span>${l.success ? tag('成功', 'ok') : tag('失败', 'danger')} <span class="mono">${esc(l.client_ip)}</span> ${esc(l.reason || '')}</span>
            <span class="mono text-muted">${fmtTime(l.created_at)}</span>
          </div>
        `).join('') || '<div class="text-muted" style="font-size:12px;">暂无登录事件</div>'}
      `,
    });

    body.querySelector('#user-edit-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const fd = new FormData(form);
      const payload = {
        role: String(fd.get('role')),
        status: String(fd.get('status')),
        adminRole: String(fd.get('adminRole') || ''),
        verifiedBadge: String(fd.get('verifiedBadge')),
        verifiedLabel: String(fd.get('verifiedLabel') || '').trim(),
        studentVerified: form.querySelector('[name="studentVerified"]').checked,
      };
      const orgVal = String(fd.get('orgId') || '');
      if (orgsList.length) payload.orgId = orgVal;
      try {
        await api(`/api/v1/admin/users/${encodeURIComponent(u.id)}`, { method: 'PATCH', body: payload });
        toast('用户信息与权限已更新', 'ok');
        closeDrawer();
        PA.renderCurrentView();
      } catch (err) {
        toast(err.message, 'danger');
      }
    });

    body.querySelector('#btn-kick-all').addEventListener('click', async () => {
      const res = await api(`/api/v1/admin/users/${encodeURIComponent(u.id)}/revoke-sessions`, { method: 'POST' });
      toast(`已强制踢出 ${res.revokedCount} 个会话并递增 token_version`, 'ok');
      openUserDrawer(u.id);
    });

    body.querySelector('#user-reset-pw-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const pw = String(new FormData(e.currentTarget).get('newPassword') || '');
      await api(`/api/v1/admin/users/${encodeURIComponent(u.id)}/reset-password`, { method: 'POST', body: { newPassword: pw } });
      toast('密码已重置并失效全部旧登录会话', 'ok');
      e.currentTarget.reset();
    });
  }

  PA.views.users = async function renderUsers(root) {
    const data = await api(`/api/v1/admin/users${buildQuery(userFilter)}`);
    const items = data.items || [];
    const selected = new Set();

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">用户与账号中心</h1>
          <div class="page-sub">全平台账号治理、租户归属、后台角色分配与 360° 会话/登录审计抽屉</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn" data-act="export">导出用户 CSV</button>
        </div>
      </div>
      <section class="card">
        <form class="filter-bar" id="user-filter-form">
          <select name="role">
            <option value="">全部角色</option>
            <option value="student" ${userFilter.role === 'student' ? 'selected' : ''}>学生</option>
            <option value="mentor" ${userFilter.role === 'mentor' ? 'selected' : ''}>高校导师</option>
            <option value="enterprise" ${userFilter.role === 'enterprise' ? 'selected' : ''}>合作企业</option>
            <option value="admin" ${userFilter.role === 'admin' ? 'selected' : ''}>后台管理员</option>
          </select>
          <select name="status">
            <option value="">全部状态</option>
            <option value="active" ${userFilter.status === 'active' ? 'selected' : ''}>正常</option>
            <option value="muted" ${userFilter.status === 'muted' ? 'selected' : ''}>已禁言</option>
            <option value="banned" ${userFilter.status === 'banned' ? 'selected' : ''}>已封禁</option>
          </select>
          <input type="text" name="q" value="${esc(userFilter.q)}" placeholder="搜索昵称 / 用户名 / 学院" />
          <button type="submit" class="btn btn-primary">查询</button>
          <button type="button" class="btn" data-act="reset">重置</button>
        </form>

        <div id="user-batch-bar" class="batch-bar hidden">
          <div class="batch-info">已选择 <strong id="user-sel-count">0</strong> 个账号</div>
          <div class="batch-actions">
            <button type="button" class="btn btn-sm btn-ok" data-ubatch="activate">恢复正常</button>
            <button type="button" class="btn btn-sm" data-ubatch="mute">批量禁言</button>
            <button type="button" class="btn btn-sm btn-danger" data-ubatch="ban">批量封禁</button>
            <button type="button" class="btn btn-sm" data-ubatch="revoke_sessions">强制下线</button>
          </div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th class="col-check"><input type="checkbox" id="user-check-all" aria-label="全选用户" /></th>
                <th>用户 / 账号</th>
                <th>角色与权限组</th>
                <th>归属组织 / 认证</th>
                <th>状态</th>
                <th class="col-num">作品 / 在线会话</th>
                <th>最近登录</th>
                <th class="col-actions">操作</th>
              </tr>
            </thead>
            <tbody>
              ${items.map((u) => `
                <tr>
                  <td class="col-check"><input type="checkbox" class="user-row-check" value="${esc(u.id)}" /></td>
                  <td>
                    <button type="button" class="btn-link" data-open-user="${esc(u.id)}" style="padding:0;">${esc(u.name)}</button>
                    <div class="cell-sub mono">@${esc(u.username)}</div>
                  </td>
                  <td>${badge(u.role, ROLE_MAP)} ${u.adminRole ? tag(u.adminRole, 'muted') : ''}</td>
                  <td>
                    <div>${esc(u.orgName || u.school || '-')}</div>
                    <div class="cell-sub">
                      ${u.verifiedBadge !== 'none' ? tag((u.verifiedBadge === 'school' ? '高校蓝标' : '企业蓝标'), 'brand') : (u.studentVerified ? tag('学生认证', 'ok') : '未认证')}
                    </div>
                  </td>
                  <td>${badge(u.status, USER_STATUS_MAP)}</td>
                  <td class="col-num">${u.workCount || 0} 作品 · ${u.activeSessions || 0} 会话</td>
                  <td><div class="mono text-muted">${fmtTime(u.lastLoginAt)}</div><div class="cell-sub mono">${esc(u.lastLoginIp || '-')}</div></td>
                  <td class="col-actions"><button type="button" class="btn-link" data-open-user="${esc(u.id)}">360° 详情</button></td>
                </tr>
              `).join('') || '<tr><td colspan="8" class="empty-state">暂无用户数据</td></tr>'}
            </tbody>
          </table>
        </div>
        ${renderPager(data.total, data.page, data.pageSize)}
      </section>
    `;

    const syncU = () => {
      root.querySelector('#user-sel-count').textContent = String(selected.size);
      root.querySelector('#user-batch-bar').classList.toggle('hidden', selected.size === 0);
    };
    root.querySelector('#user-filter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.currentTarget);
      userFilter.role = String(fd.get('role') || '');
      userFilter.status = String(fd.get('status') || '');
      userFilter.q = String(fd.get('q') || '').trim();
      userFilter.page = 1;
      PA.renderCurrentView();
    });
    root.addEventListener('change', (e) => {
      if (e.target.id === 'user-check-all') {
        root.querySelectorAll('.user-row-check').forEach((cb) => {
          cb.checked = e.target.checked;
          if (e.target.checked) selected.add(cb.value); else selected.delete(cb.value);
        });
        syncU();
      } else if (e.target.classList.contains('user-row-check')) {
        if (e.target.checked) selected.add(e.target.value); else selected.delete(e.target.value);
        syncU();
      }
    });
    root.addEventListener('click', async (e) => {
      if (e.target.closest('[data-act="reset"]')) { Object.assign(userFilter, { role: '', status: '', q: '', page: 1 }); PA.renderCurrentView(); return; }
      if (e.target.closest('[data-act="export"]')) { downloadFile('/api/v1/admin/users/export', 'users_export.csv'); return; }
      const p = e.target.closest('[data-page]');
      if (p && !p.disabled) { userFilter.page = Number(p.dataset.page); PA.renderCurrentView(); return; }
      const ou = e.target.closest('[data-open-user]');
      if (ou) { await openUserDrawer(ou.dataset.openUser); return; }
      const ub = e.target.closest('[data-ubatch]');
      if (ub && selected.size > 0) {
        const act = ub.dataset.ubatch;
        const ok = await confirmAction({ title: '批量账号治理', message: `对选中的 ${selected.size} 个账号执行「${ub.textContent.trim()}」？将自动跳过自身与最后一名超级管理员。`, danger: act === 'ban' });
        if (!ok) return;
        const res = await api('/api/v1/admin/users/batch', { method: 'POST', body: { ids: Array.from(selected), action: act } });
        toast(`已处理 ${res.affected} 个账号（跳过 ${res.skipped} 个）`, 'ok');
        PA.renderCurrentView();
      }
    });
  };

  /* ==================== 10. RBAC Roles & Permission Matrix ==================== */
  function openRoleModal(role, catalog) {
    const isEdit = Boolean(role);
    const grouped = new Map();
    for (const p of catalog) {
      if (!grouped.has(p.group)) grouped.set(p.group, []);
      grouped.get(p.group).push(p);
    }
    const selectedSet = new Set(role ? role.permissions : ['dashboard:view']);

    const { body, foot } = openModal({
      title: isEdit ? `配置角色权限：${role.name}` : '新建自定义后台角色',
      bodyHtml: `
        <form id="role-form" class="stack-14">
          <div class="form-grid-2">
            <div class="field"><label>角色编码（小写字母/数字/_）</label><input name="code" type="text" required value="${esc(role ? role.code : '')}" ${isEdit ? 'readonly' : ''} placeholder="如：campus_operator" /></div>
            <div class="field"><label>角色显示名称</label><input name="name" type="text" required value="${esc(role ? role.name : '')}" placeholder="如：校园运营专员" /></div>
          </div>
          <div class="field"><label>职责说明</label><input name="description" type="text" value="${esc(role ? role.description : '')}" placeholder="简述该角色的最小权限边界" /></div>
          <div>
            <div class="section-divider"><span>细粒度权限矩阵 (${catalog.length} 项权限码)</span></div>
            ${Array.from(grouped.entries()).map(([grp, perms]) => `
              <div class="perm-group">
                <div class="perm-group-head">
                  <span>${esc(grp)}</span>
                  <button type="button" class="btn-link" data-grp-toggle="${esc(grp)}" style="font-size:11px;">切换全选</button>
                </div>
                <div class="perm-grid" data-grp-box="${esc(grp)}">
                  ${perms.map((p) => `
                    <label class="perm-check">
                      <input type="checkbox" name="perm" value="${esc(p.code)}" ${selectedSet.has(p.code) ? 'checked' : ''} />
                      <span><strong>${esc(p.label)}</strong><br/><span class="mono text-muted">${esc(p.code)}</span></span>
                    </label>
                  `).join('')}
                </div>
              </div>
            `).join('')}
          </div>
        </form>
      `,
      footerHtml: `
        <button type="button" class="btn" data-mact="cancel">取消</button>
        <button type="button" class="btn btn-primary" data-mact="save">${isEdit ? '保存权限矩阵' : '创建角色'}</button>
      `,
    });

    body.addEventListener('click', (e) => {
      const tb = e.target.closest('[data-grp-toggle]');
      if (!tb) return;
      const box = body.querySelector(`[data-grp-box="${CSS.escape(tb.dataset.grpToggle)}"]`);
      if (!box) return;
      const cbs = Array.from(box.querySelectorAll('input[type="checkbox"]'));
      const allChecked = cbs.every((c) => c.checked);
      cbs.forEach((c) => { c.checked = !allChecked; });
    });

    foot.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-mact]');
      if (!b) return;
      if (b.dataset.mact === 'cancel') { closeModal(); return; }
      const form = body.querySelector('#role-form');
      const fd = new FormData(form);
      const perms = Array.from(form.querySelectorAll('input[name="perm"]:checked')).map((c) => c.value);
      const payload = {
        code: String(fd.get('code') || '').trim(),
        name: String(fd.get('name') || '').trim(),
        description: String(fd.get('description') || '').trim(),
        permissions: perms,
      };
      try {
        if (isEdit) {
          await api(`/api/v1/admin/rbac/roles/${encodeURIComponent(role.code)}`, { method: 'PATCH', body: payload });
          toast('角色权限矩阵已保存', 'ok');
        } else {
          await api('/api/v1/admin/rbac/roles', { method: 'POST', body: payload });
          toast('自定义角色已创建', 'ok');
        }
        closeModal();
        PA.renderCurrentView();
      } catch (err) {
        toast(err.message, 'danger');
      }
    });
  }

  PA.views.rbac = async function renderRbac(root) {
    const data = await api('/api/v1/admin/rbac/roles');
    const roles = data.items || [];
    const catalog = data.catalog || [];
    const byCode = new Map(roles.map((r) => [r.code, r]));

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">角色与权限矩阵 (RBAC)</h1>
          <div class="page-sub">基于 17 项细粒度接口权限码控制后端访问鉴权与前端菜单可见性</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn btn-primary" data-role-new="1">新建角色</button>
        </div>
      </div>

      <section class="card" style="margin-bottom:14px;">
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>角色名称 / 编码</th><th>职责描述</th><th>类型</th><th class="col-num">绑定人数</th><th class="col-num">权限数</th><th>已授权权限码</th><th class="col-actions">操作</th></tr></thead>
            <tbody>
              ${roles.map((r) => `
                <tr>
                  <td><div class="cell-title">${esc(r.name)}</div><div class="cell-sub mono">${esc(r.code)}</div></td>
                  <td class="text-secondary">${esc(r.description || '-')}</td>
                  <td>${r.isSystem ? tag('内置角色', 'brand') : tag('自定义', 'muted')}</td>
                  <td class="col-num">${r.member_count || 0}</td>
                  <td class="col-num">${(r.permissions || []).length} / ${catalog.length}</td>
                  <td style="max-width:300px;">
                    <div style="display:flex;flex-wrap:wrap;gap:4px;">
                      ${(r.permissions || []).slice(0, 6).map((p) => `<span class="tag tag-muted mono">${esc(p)}</span>`).join('')}
                      ${(r.permissions || []).length > 6 ? `<span class="tag tag-brand">+${r.permissions.length - 6}</span>` : ''}
                    </div>
                  </td>
                  <td class="col-actions">
                    <button type="button" class="btn-link" data-role-edit="${esc(r.code)}">编辑权限</button>
                    ${!r.isSystem ? `<button type="button" class="btn-link is-danger" data-role-del="${esc(r.code)}">删除</button>` : ''}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </section>
    `;

    root.addEventListener('click', async (e) => {
      if (e.target.closest('[data-role-new]')) { openRoleModal(null, catalog); return; }
      const ed = e.target.closest('[data-role-edit]');
      if (ed) { openRoleModal(byCode.get(ed.dataset.roleEdit), catalog); return; }
      const dl = e.target.closest('[data-role-del]');
      if (dl) {
        const code = dl.dataset.roleDel;
        const ok = await confirmAction({ title: '删除自定义角色', message: `确认删除角色 ${code}？`, danger: true });
        if (!ok) return;
        try {
          await api(`/api/v1/admin/rbac/roles/${encodeURIComponent(code)}`, { method: 'DELETE' });
          toast('角色已删除', 'ok');
          PA.renderCurrentView();
        } catch (err) {
          toast(err.message, 'danger');
        }
      }
    });
  };

  /* ==================== 11. SRE Service Monitoring & Telemetry ==================== */
  PA.views.ops = async function renderOps(root) {
    const data = await api('/api/v1/admin/ops/overview');
    const rt = data.runtime || {};
    const tl = data.telemetry || {};
    const sb = tl.statusBuckets || { '2xx': 0, '3xx': 0, '4xx': 0, '5xx': 0 };
    const sbTotal = Math.max(1, sb['2xx'] + sb['3xx'] + sb['4xx'] + sb['5xx']);
    const hourly = tl.hourly || [];

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">服务监控与接口遥测 (SRE)</h1>
          <div class="page-sub">进程运行态、磁盘与 SQLite 存储占用、24 小时接口延迟分位 (P50/P95/P99) 及实时请求追踪</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn" data-ops-refresh="1">刷新遥测</button>
          <button type="button" class="btn btn-primary" data-nav="ops_db_jobs">数据库热备与作业</button>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label"><span>24h 接口总请求</span>${tl.error5xx24h > 0 ? tag('5xx ' + tl.error5xx24h, 'danger') : tag('可用率 100%', 'ok')}</div>
          <div class="kpi-value">${tl.total24h || 0}</div>
          <div class="kpi-meta"><span>错误率 ${tl.errorRatePct || 0}%</span><span>·</span><span>4xx ${sb['4xx'] || 0}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>接口 P95 延迟</span>${tag('均值 ' + (tl.avgMs || 0) + 'ms', 'muted')}</div>
          <div class="kpi-value">${tl.p95Ms || 0} <span style="font-size:13px;font-weight:400;color:var(--text-3);">ms</span></div>
          <div class="kpi-meta"><span>P50 ${tl.p50Ms || 0}ms</span><span>·</span><span>P99 ${tl.p99Ms || 0}ms</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>后端运行态</span>${tag('PID ' + (rt.pid || '-'), 'brand')}</div>
          <div class="kpi-value">${fmtDuration(rt.uptimeSeconds)}</div>
          <div class="kpi-meta"><span class="mono">${esc(rt.bindEndpoint || '-')}</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>SQLite & WAL</span>${tag('v' + (rt.sqliteVersion || ''), 'muted')}</div>
          <div class="kpi-value">${fmtBytes(rt.dbSizeBytes)}</div>
          <div class="kpi-meta"><span>WAL ${fmtBytes(rt.walSizeBytes)}</span><span>·</span><span>附件 ${rt.uploadCount || 0} (${fmtBytes(rt.uploadBytes)})</span></div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label"><span>宿主磁盘可用空间</span>${rt.diskUsedPct > 85 ? tag('高水位', 'warn') : tag('健康', 'ok')}</div>
          <div class="kpi-value">${rt.diskFreeGb || 0} <span style="font-size:13px;font-weight:400;color:var(--text-3);">GB</span></div>
          <div class="kpi-meta"><span>已用 ${rt.diskUsedPct || 0}% / ${rt.diskTotalGb || 0} GB</span></div>
        </div>
      </div>

      <div class="grid-2-1">
        <section class="card">
          <div class="card-head">
            <div class="card-title">近 12 小时 API 请求与异常趋势</div>
            <div class="card-sub">按小时桶聚合接口吞吐与 4xx/5xx 异常数 (UTC)</div>
          </div>
          <div class="card-body">
            ${svgLineChart({
              labels: hourly.map((h) => h.hour),
              series: [
                { name: '总请求数', color: '#165DFF', data: hourly.map((h) => h.requests), area: true },
                { name: '异常请求 (4xx/5xx)', color: '#F53F3F', data: hourly.map((h) => h.errors) },
              ],
            })}
          </div>
        </section>

        <section class="card">
          <div class="card-head"><div class="card-title">状态码分布与宿主环境</div></div>
          <div class="card-body stack-14">
            <div>
              <div class="stack-bar" style="margin-bottom:10px;">
                <div class="stack-seg" style="width:${(sb['2xx'] / sbTotal) * 100}%;background:#00B42A;" title="2xx: ${sb['2xx']}"></div>
                <div class="stack-seg" style="width:${(sb['3xx'] / sbTotal) * 100}%;background:#165DFF;" title="3xx: ${sb['3xx']}"></div>
                <div class="stack-seg" style="width:${(sb['4xx'] / sbTotal) * 100}%;background:#FF7D00;" title="4xx: ${sb['4xx']}"></div>
                <div class="stack-seg" style="width:${(sb['5xx'] / sbTotal) * 100}%;background:#F53F3F;" title="5xx: ${sb['5xx']}"></div>
              </div>
              <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;font-size:12px;" class="tabular">
                <div><span class="status-dot status-dot-ok"></span> 2xx: <strong>${sb['2xx']}</strong></div>
                <div><span class="status-dot" style="background:#165DFF;"></span> 3xx: <strong>${sb['3xx']}</strong></div>
                <div><span class="status-dot status-dot-warn"></span> 4xx: <strong>${sb['4xx']}</strong></div>
                <div><span class="status-dot status-dot-danger"></span> 5xx: <strong>${sb['5xx']}</strong></div>
              </div>
            </div>
            <dl class="kv-grid" style="margin-bottom:0;">
              <div class="kv-item"><dt>Python 运行时</dt><dd class="mono">${esc(rt.pythonVersion || '-')}</dd></div>
              <div class="kv-item"><dt>操作系统</dt><dd class="mono">${esc(rt.osPlatform || '-')}</dd></div>
              <div class="kv-item"><dt>监听地址</dt><dd class="mono">${esc(rt.bindEndpoint || '-')}</dd></div>
              <div class="kv-item"><dt>SQLite 内核</dt><dd class="mono">${esc(rt.sqliteVersion || '-')}</dd></div>
            </dl>
          </div>
        </section>
      </div>

      <div class="grid-2">
        <section class="card">
          <div class="card-head"><div class="card-title">慢接口 P95 排行 (Top 10)</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>端点</th><th class="col-num">次数</th><th class="col-num">异常</th><th class="col-num">均值(ms)</th><th class="col-num">P95(ms)</th></tr></thead>
              <tbody>
                ${(tl.topEndpoints || []).map((ep) => `
                  <tr>
                    <td class="mono truncate" style="max-width:250px;" title="${esc(ep.endpoint)}">${esc(ep.endpoint)}</td>
                    <td class="col-num">${ep.count}</td>
                    <td class="col-num ${ep.errors > 0 ? 'text-danger' : ''}">${ep.errors}</td>
                    <td class="col-num">${ep.avgMs}</td>
                    <td class="col-num">${ep.p95Ms}</td>
                  </tr>
                `).join('') || '<tr><td colspan="5" class="empty-state">暂无接口统计</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><div class="card-title">实时请求遥测流 (最近 20 条)</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Request ID</th><th>请求</th><th class="col-num">状态</th><th class="col-num">耗时</th><th>IP</th></tr></thead>
              <tbody>
                ${(tl.recentRequests || []).slice(0, 20).map((r) => `
                  <tr>
                    <td class="mono text-muted">${esc(r.requestId)}</td>
                    <td class="mono truncate" style="max-width:200px;">${esc(r.method)} ${esc(r.path)}</td>
                    <td class="col-num">${r.statusCode >= 500 ? tag(r.statusCode, 'danger') : r.statusCode >= 400 ? tag(r.statusCode, 'warn') : tag(r.statusCode, 'ok')}</td>
                    <td class="col-num mono">${r.latencyMs}ms</td>
                    <td class="mono text-muted">${esc(r.clientIp)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="5" class="empty-state">暂无请求记录</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    `;

    root.addEventListener('click', (e) => {
      if (e.target.closest('[data-ops-refresh]')) PA.renderCurrentView();
      const nav = e.target.closest('[data-nav]');
      if (nav && PA.navigate) PA.navigate(nav.dataset.nav);
    });
  };

  /* ==================== 12. DB Backup, Maintenance & Ops Jobs ==================== */
  PA.views.ops_db_jobs = async function renderOpsDbJobs(root) {
    const [dbInfo, jobsData] = await Promise.all([
      api('/api/v1/admin/ops/database'),
      api('/api/v1/admin/ops/jobs'),
    ]);
    const canMaintain = hasPerm('ops:maintain');

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">数据库备份与运维作业</h1>
          <div class="page-sub">SQLite WAL 在线无锁热备份、完整性巡检、数据表行数监控与 5 项运维作业手动触发</div>
        </div>
        <div class="page-actions">
          ${canMaintain ? '<button type="button" class="btn" data-db-act="maintain">执行 WAL 压缩与完整性校验</button>' : ''}
          ${canMaintain ? '<button type="button" class="btn btn-primary" data-db-act="backup">立即创建在线热备份</button>' : ''}
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label"><span>存储引擎模式</span>${tag(String(dbInfo.journalMode || '').toUpperCase(), 'ok')}</div><div class="kpi-value">${fmtBytes(dbInfo.sizeBytes)}</div><div class="kpi-meta mono">${dbInfo.pageCount} pages × ${dbInfo.pageSize} B</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>业务与运维数据表</span></div><div class="kpi-value">${(dbInfo.tables || []).length}</div><div class="kpi-meta">实时统计行规模</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>已归档热备快照</span></div><div class="kpi-value">${(dbInfo.backups || []).length}</div><div class="kpi-meta">支持鉴权离线下载</div></div>
        <div class="kpi-card"><div class="kpi-label"><span>已注册运维作业</span></div><div class="kpi-value">${(jobsData.jobs || []).length}</div><div class="kpi-meta">最近执行 ${(jobsData.runs || []).length} 次</div></div>
      </div>

      <div class="grid-2">
        <section class="card">
          <div class="card-head"><div class="card-title">热备份快照列表 (server/data/backups/)</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>快照文件名</th><th class="col-num">体积</th><th>生成时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${(dbInfo.backups || []).map((b) => `
                  <tr>
                    <td class="mono">${esc(b.filename)}</td>
                    <td class="col-num mono">${fmtBytes(b.sizeBytes)}</td>
                    <td class="mono text-muted">${fmtTime(b.createdAt)}</td>
                    <td class="col-actions">${canMaintain ? `<button type="button" class="btn-link" data-dl-backup="${esc(b.filename)}">下载 .db</button>` : '<span class="text-muted">只读</span>'}</td>
                  </tr>
                `).join('') || '<tr><td colspan="4" class="empty-state">尚未生成备份快照，可点击右上角「立即创建在线热备份」</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><div class="card-title">SQLite 数据表行数分布</div></div>
          <div class="card-body">
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px;">
              ${(dbInfo.tables || []).map((t) => `
                <div style="padding:8px 10px;border:1px solid var(--border);border-radius:4px;display:flex;justify-content:space-between;align-items:center;background:var(--bg-subtle);">
                  <span class="mono" style="font-size:12px;">${esc(t.name)}</span>
                  <strong class="tabular">${t.rows}</strong>
                </div>
              `).join('')}
            </div>
          </div>
        </section>
      </div>

      <section class="card" style="margin-bottom:14px;">
        <div class="card-head"><div class="card-title">运维定时与手动巡检作业</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>作业名称 / Key</th><th>计划表达式</th><th>最近状态</th><th>执行摘要</th><th class="col-num">累计次数</th><th>最近运行</th><th class="col-actions">操作</th></tr></thead>
            <tbody>
              ${(jobsData.jobs || []).map((j) => `
                <tr>
                  <td><div class="cell-title">${esc(j.name)}</div><div class="cell-sub mono">${esc(j.job_key)}</div></td>
                  <td class="mono">${esc(j.schedule_expr)}</td>
                  <td>${j.last_status === 'success' ? tag('成功', 'ok') : tag(j.last_status || 'idle', 'muted')}</td>
                  <td style="max-width:260px;">${esc(j.last_summary || j.description)}</td>
                  <td class="col-num">${j.run_count}</td>
                  <td class="mono text-muted">${fmtTime(j.last_run_at)}</td>
                  <td class="col-actions">${canMaintain ? `<button type="button" class="btn btn-sm" data-run-job="${esc(j.job_key)}">立即执行</button>` : '<span class="text-muted">无维护权</span>'}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <div class="card-head"><div class="card-title">近期作业运行历史</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>时间</th><th>作业 Key</th><th>触发人</th><th>状态</th><th class="col-num">耗时</th><th>结果摘要</th></tr></thead>
            <tbody>
              ${(jobsData.runs || []).slice(0, 12).map((r) => `
                <tr>
                  <td class="mono text-muted">${fmtTime(r.createdAt)}</td>
                  <td class="mono">${esc(r.jobKey)}</td>
                  <td>${esc(r.triggerBy)}</td>
                  <td>${tag(r.status, r.status === 'success' ? 'ok' : 'danger')}</td>
                  <td class="col-num mono">${r.durationMs}ms</td>
                  <td>${esc(r.summary)}</td>
                </tr>
              `).join('') || '<tr><td colspan="6" class="empty-state">暂无历史运行记录</td></tr>'}
            </tbody>
          </table>
        </div>
      </section>
    `;

    root.addEventListener('click', async (e) => {
      const dbAct = e.target.closest('[data-db-act]');
      if (dbAct) {
        if (dbAct.dataset.dbAct === 'backup') {
          const res = await api('/api/v1/admin/ops/database/backup', { method: 'POST' });
          toast(`热备份已生成：${res.filename} (${fmtBytes(res.sizeBytes)})`, 'ok');
          PA.renderCurrentView();
        } else if (dbAct.dataset.dbAct === 'maintain') {
          const res = await api('/api/v1/admin/ops/database/maintenance', { method: 'POST' });
          toast(`WAL 压缩完成，完整性校验：${res.integrityCheck}`, 'ok');
          PA.renderCurrentView();
        }
        return;
      }
      const dl = e.target.closest('[data-dl-backup]');
      if (dl) {
        downloadFile(`/api/v1/admin/ops/database/backups/${encodeURIComponent(dl.dataset.dlBackup)}`, dl.dataset.dlBackup);
        return;
      }
      const rj = e.target.closest('[data-run-job]');
      if (rj) {
        rj.disabled = true;
        try {
          const res = await api(`/api/v1/admin/ops/jobs/${encodeURIComponent(rj.dataset.runJob)}/run`, { method: 'POST' });
          toast(`作业执行完成 (${res.durationMs}ms)：${res.summary}`, 'ok');
          PA.renderCurrentView();
        } catch (err) {
          toast(err.message, 'danger');
          rj.disabled = false;
        }
      }
    });
  };

  /* ==================== 13. Full Port & Endpoint Security Center ==================== */
  let secTab = 'overview';
  let epFilterText = '';
  let epFilterLevel = '';
  const loginFilter = { success: '', q: '', page: 1, pageSize: 20 };

  PA.views.security = async function renderSecurity(root) {
    const canManage = hasPerm('security:manage');

    if (secTab === 'overview') {
      const audit = await api('/api/v1/admin/security/audit');
      const sum = audit.summary || {};
      const endpoints = (audit.endpoints || []).filter((ep) => {
        if (epFilterLevel && ep.authLevel !== epFilterLevel) return false;
        if (epFilterText) {
          const kw = epFilterText.toLowerCase();
          return ep.path.toLowerCase().includes(kw) || ep.guard.toLowerCase().includes(kw) || ep.method.toLowerCase().includes(kw);
        }
        return true;
      });

      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">全端口与安全合规核查中心</h1>
            <div class="page-sub">实时扫描全部已注册 API 路由鉴权覆盖率、本机 TCP 端口监听暴露面与 12 项企业安全基线</div>
          </div>
          <div class="page-actions">
            <button type="button" class="btn btn-primary" data-sec-rescan="1">重新执行实时扫描</button>
          </div>
        </div>

        <section class="card" style="margin-bottom:14px;">
          <div class="subtabs">
            <button type="button" class="subtab-btn is-active" data-stab="overview">端口与路由合规核查</button>
            <button type="button" class="subtab-btn" data-stab="sessions">登录风控与在线会话</button>
            <button type="button" class="subtab-btn" data-stab="access">IP 规则与 API Key</button>
          </div>
          <div class="card-body">
            <div class="score-panel">
              <div>${svgScoreGauge(audit.score)}</div>
              <div class="kpi-grid" style="margin-bottom:0;">
                <div class="kpi-card"><div class="kpi-label"><span>扫描接口总数</span></div><div class="kpi-value">${sum.totalEndpoints || 0}</div><div class="kpi-meta">受保护 ${sum.protectedEndpoints || 0} · RBAC ${sum.adminRbacEndpoints || 0}</div></div>
                <div class="kpi-card"><div class="kpi-label"><span>违规暴露端点</span></div><div class="kpi-value ${sum.failedEndpoints > 0 ? 'text-danger' : 'text-ok'}">${sum.failedEndpoints || 0}</div><div class="kpi-meta">零违规即全量过关</div></div>
                <div class="kpi-card"><div class="kpi-label"><span>安全基线通过</span></div><div class="kpi-value">${sum.controlsPass || 0} / ${(audit.controls || []).length}</div><div class="kpi-meta">提醒 ${sum.controlsWarn || 0} · 失败 ${sum.controlsFail || 0}</div></div>
                <div class="kpi-card"><div class="kpi-label"><span>最近扫描时间</span></div><div class="kpi-value" style="font-size:15px;padding-top:6px;">${fmtTime(audit.scannedAt)}</div><div class="kpi-meta">宿主通配端口 ${sum.hostWildcardPortCount || 0}</div></div>
              </div>
            </div>
            <div class="controls-grid">
              ${(audit.controls || []).map((c) => `
                <div class="control-item">
                  <div class="control-item-top">
                    <span>${esc(c.name)}</span>
                    ${c.status === 'pass' ? tag('通过', 'ok') : c.status === 'warn' ? tag('提醒', 'warn') : tag('失败', 'danger')}
                  </div>
                  <div class="control-item-desc">${esc(c.detail)}</div>
                </div>
              `).join('')}
            </div>
          </div>
        </section>

        <section class="card" style="margin-bottom:14px;">
          <div class="card-head">
            <div>
              <div class="card-title">工作区服务端口监听与暴露面核查</div>
              <div class="card-sub">确认项目服务仅绑定 127.0.0.1 回环接口，未意外向公网/局域网暴露</div>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>端口</th><th>绑定地址</th><th>PID</th><th>归属服务</th><th>监听状态</th><th>风险评估</th><th>核查说明</th></tr></thead>
              <tbody>
                ${(audit.ports || []).map((p) => `
                  <tr>
                    <td class="mono"><strong>:${p.port}</strong></td>
                    <td class="mono">${esc(p.bindAddress)}</td>
                    <td class="mono text-muted">${p.pid || '-'}</td>
                    <td class="cell-title">${esc(p.service)}</td>
                    <td>${p.listening ? tag('监听中', 'ok') : tag('未启动', 'muted')}</td>
                    <td>${p.risk === 'safe' ? tag('安全', 'ok') : tag('注意', 'warn')}</td>
                    <td class="text-secondary">${esc(p.note)}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">全量 REST API 端点鉴权与 RBAC 合规矩阵 (${endpoints.length} / ${sum.totalEndpoints || 0})</div>
              <div class="card-sub">程序化逐条检查 FastAPI 路由依赖树，确保无遗漏鉴权或越权入口</div>
            </div>
          </div>
          <form class="filter-bar" id="ep-filter-form">
            <select name="level">
              <option value="">全部鉴权级别</option>
              <option value="admin_rbac" ${epFilterLevel === 'admin_rbac' ? 'selected' : ''}>管理端 RBAC</option>
              <option value="mentor" ${epFilterLevel === 'mentor' ? 'selected' : ''}>导师专属</option>
              <option value="active_user" ${epFilterLevel === 'active_user' ? 'selected' : ''}>正常活跃用户</option>
              <option value="user" ${epFilterLevel === 'user' ? 'selected' : ''}>登录用户</option>
              <option value="public" ${epFilterLevel === 'public' ? 'selected' : ''}>公开白名单</option>
            </select>
            <input type="text" name="q" value="${esc(epFilterText)}" placeholder="过滤路由路径 / 权限码 / 方法" />
            <button type="submit" class="btn btn-primary">筛选</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>方法</th><th>路由路径</th><th>鉴权级别</th><th>守卫依赖 / 权限码</th><th>核查结果</th><th>说明</th></tr></thead>
              <tbody>
                ${endpoints.map((ep) => `
                  <tr>
                    <td>${tag(ep.method, ep.method === 'DELETE' ? 'danger' : ep.method === 'GET' ? 'muted' : 'brand')}</td>
                    <td class="mono">${esc(ep.path)}</td>
                    <td>${tag(ep.authLevel, ep.authLevel === 'admin_rbac' ? 'brand' : ep.authLevel === 'public' ? 'muted' : 'ok')}</td>
                    <td class="mono text-secondary">${esc(ep.guard)}</td>
                    <td>${ep.status === 'pass' ? tag('合规', 'ok') : tag('违规', 'danger')}</td>
                    <td class="text-secondary">${esc(ep.note)}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </section>
      `;

      root.querySelector('#ep-filter-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        epFilterLevel = String(fd.get('level') || '');
        epFilterText = String(fd.get('q') || '').trim();
        PA.renderCurrentView();
      });
      root.addEventListener('click', (e) => {
        const tb = e.target.closest('[data-stab]');
        if (tb) { secTab = tb.dataset.stab; PA.renderCurrentView(); return; }
        if (e.target.closest('[data-sec-rescan]')) { toast('已重新扫描全部端口与接口', 'ok'); PA.renderCurrentView(); }
      });
    } else if (secTab === 'sessions') {
      const [events, sessions] = await Promise.all([
        api(`/api/v1/admin/security/login-events${buildQuery(loginFilter)}`),
        api('/api/v1/admin/security/sessions'),
      ]);

      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">全端口与安全合规核查中心</h1>
            <div class="page-sub">监控登录成功/失败事件、解除暴力破解账号锁定与在线 JTI 会话单点踢出</div>
          </div>
          <div class="page-actions">
            ${canManage ? '<button type="button" class="btn btn-primary" data-unlock-modal="1">手动解锁受限账号</button>' : ''}
          </div>
        </div>

        <section class="card" style="margin-bottom:14px;">
          <div class="subtabs">
            <button type="button" class="subtab-btn" data-stab="overview">端口与路由合规核查</button>
            <button type="button" class="subtab-btn is-active" data-stab="sessions">登录风控与在线会话</button>
            <button type="button" class="subtab-btn" data-stab="access">IP 规则与 API Key</button>
          </div>
          <div class="card-head"><div class="card-title">当前活跃会话列表 (${(sessions.items || []).length})</div></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>用户 / 角色</th><th>会话 JTI</th><th>客户端 IP</th><th>User-Agent</th><th>最近活跃</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${(sessions.items || []).map((s) => `
                  <tr>
                    <td><div class="cell-title">${esc(s.name)} (@${esc(s.username)})</div><div class="cell-sub">${esc(s.role)} ${s.admin_role ? '· ' + esc(s.admin_role) : ''}</div></td>
                    <td class="mono">${esc(s.jti)}</td>
                    <td class="mono">${esc(s.client_ip || '-')}</td>
                    <td class="text-muted truncate" style="max-width:220px;">${esc(s.user_agent || '-')}</td>
                    <td class="mono text-muted">${fmtTime(s.last_seen_at)}</td>
                    <td class="col-actions">${canManage ? `<button type="button" class="btn-link is-danger" data-revoke-jti="${esc(s.jti)}">强制踢出</button>` : '<span class="text-muted">只读</span>'}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无在线会话</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><div class="card-title">登录风控事件日志 (${events.total || 0})</div></div>
          <form class="filter-bar" id="login-ev-form">
            <select name="success">
              <option value="">全部结果</option>
              <option value="0" ${loginFilter.success === '0' ? 'selected' : ''}>仅看失败/拦截</option>
              <option value="1" ${loginFilter.success === '1' ? 'selected' : ''}>仅看登录成功</option>
            </select>
            <input type="text" name="q" value="${esc(loginFilter.q)}" placeholder="搜索用户名 / IP / 原因" />
            <button type="submit" class="btn btn-primary">查询</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>时间</th><th>登录账号</th><th>结果</th><th>来源 IP</th><th>风控说明</th><th>客户端</th></tr></thead>
              <tbody>
                ${(events.items || []).map((ev) => `
                  <tr>
                    <td class="mono text-muted">${fmtTime(ev.created_at)}</td>
                    <td class="mono">${esc(ev.username)}</td>
                    <td>${ev.success ? tag('成功', 'ok') : tag('失败', 'danger')}</td>
                    <td class="mono">${esc(ev.client_ip)}</td>
                    <td>${esc(ev.reason || '-')}</td>
                    <td class="text-muted truncate" style="max-width:200px;">${esc(ev.user_agent || '-')}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">暂无登录记录</td></tr>'}
              </tbody>
            </table>
          </div>
          ${renderPager(events.total, events.page, events.pageSize)}
        </section>
      `;

      root.querySelector('#login-ev-form').addEventListener('submit', (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        loginFilter.success = String(fd.get('success') || '');
        loginFilter.q = String(fd.get('q') || '').trim();
        loginFilter.page = 1;
        PA.renderCurrentView();
      });
      root.addEventListener('click', async (e) => {
        const tb = e.target.closest('[data-stab]');
        if (tb) { secTab = tb.dataset.stab; PA.renderCurrentView(); return; }
        const p = e.target.closest('[data-page]');
        if (p && !p.disabled) { loginFilter.page = Number(p.dataset.page); PA.renderCurrentView(); return; }
        const rj = e.target.closest('[data-revoke-jti]');
        if (rj) {
          await api(`/api/v1/admin/security/sessions/${encodeURIComponent(rj.dataset.revokeJti)}`, { method: 'DELETE' });
          toast('指定会话已吊销下线', 'ok');
          PA.renderCurrentView();
          return;
        }
        if (e.target.closest('[data-unlock-modal]')) {
          const { body, foot } = openModal({
            title: '解除暴力破解锁定',
            bodyHtml: `
              <div class="stack-14">
                <div class="field"><label>目标用户名</label><input id="ul-user" type="text" placeholder="输入被锁定的用户名" required /></div>
                <div class="field"><label>指定 IP（留空则清除该账号全部失败计数）</label><input id="ul-ip" type="text" placeholder="如：127.0.0.1" /></div>
              </div>
            `,
            footerHtml: '<button type="button" class="btn" data-mact="cancel">取消</button><button type="button" class="btn btn-primary" data-mact="ok">立即解锁</button>',
          });
          foot.addEventListener('click', async (ev) => {
            const b = ev.target.closest('[data-mact]');
            if (!b) return;
            if (b.dataset.mact === 'ok') {
              const username = body.querySelector('#ul-user').value.trim();
              const clientIp = body.querySelector('#ul-ip').value.trim();
              if (!username) { toast('请输入用户名', 'warn'); return; }
              const res = await api('/api/v1/admin/security/unlock-login', { method: 'POST', body: { username, clientIp } });
              toast(`已清除 ${res.cleared} 条失败记录，账号已解锁`, 'ok');
              closeModal();
              PA.renderCurrentView();
            } else {
              closeModal();
            }
          }, { once: true });
        }
      });
    } else {
      const [ipData, keyData] = await Promise.all([
        api('/api/v1/admin/security/ip-rules'),
        api('/api/v1/admin/security/api-keys'),
      ]);

      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1 class="page-title">全端口与安全合规核查中心</h1>
            <div class="page-sub">管理实时生效的 IP / CIDR 黑白名单及第三方集成 API Key 凭证</div>
          </div>
        </div>

        <section class="card" style="margin-bottom:14px;">
          <div class="subtabs">
            <button type="button" class="subtab-btn" data-stab="overview">端口与路由合规核查</button>
            <button type="button" class="subtab-btn" data-stab="sessions">登录风控与在线会话</button>
            <button type="button" class="subtab-btn is-active" data-stab="access">IP 规则与 API Key</button>
          </div>
          <div class="card-head">
            <div>
              <div class="card-title">IP 访问控制规则 (${(ipData.items || []).length})</div>
              <div class="card-sub">支持单 IP 与 CIDR 网段，自动阻止封禁当前管理端 IP 以防自锁</div>
            </div>
            ${canManage ? '<button type="button" class="btn btn-primary btn-sm" data-new-ip="1">新增 IP 规则</button>' : ''}
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>IP / CIDR</th><th>策略</th><th>作用域</th><th>备注原因</th><th>过期时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${(ipData.items || []).map((r) => `
                  <tr>
                    <td class="mono"><strong>${esc(r.ip_pattern)}</strong></td>
                    <td>${r.rule_type === 'deny' ? tag('拦截黑名单', 'danger') : tag('放行白名单', 'ok')}</td>
                    <td>${r.scope === 'admin' ? tag('仅管理端', 'brand') : tag('全站', 'muted')}</td>
                    <td>${esc(r.reason || '-')}</td>
                    <td class="mono text-muted">${r.expires_at ? fmtTime(r.expires_at) : '永久'}</td>
                    <td class="col-actions">${canManage ? `<button type="button" class="btn-link is-danger" data-del-ip="${esc(r.id)}">删除</button>` : '-'}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">当前未配置自定义 IP 规则</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <div>
              <div class="card-title">服务集成 API Key 管理 (${(keyData.items || []).length})</div>
              <div class="card-sub">后端仅存储 SHA-256 哈希，明文密钥仅在签发瞬间展示一次</div>
            </div>
            ${canManage ? '<button type="button" class="btn btn-primary btn-sm" data-new-key="1">签发新 API Key</button>' : ''}
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>名称</th><th>密钥前缀</th><th>授权范围</th><th>状态</th><th>过期时间</th><th class="col-actions">操作</th></tr></thead>
              <tbody>
                ${(keyData.items || []).map((k) => `
                  <tr>
                    <td class="cell-title">${esc(k.name)}</td>
                    <td class="mono">${esc(k.key_prefix)}...</td>
                    <td>${(k.scopes || []).map((s) => tag(s, 'muted')).join(' ')}</td>
                    <td>${k.status === 'active' ? tag('有效', 'ok') : tag('已吊销', 'danger')}</td>
                    <td class="mono text-muted">${k.expires_at ? fmtDate(k.expires_at) : '永不过期'}</td>
                    <td class="col-actions">${canManage && k.status === 'active' ? `<button type="button" class="btn-link is-danger" data-revoke-key="${esc(k.id)}">吊销</button>` : '<span class="text-muted">-</span>'}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="empty-state">尚未签发外部服务 API Key</td></tr>'}
              </tbody>
            </table>
          </div>
        </section>
      `;

      root.addEventListener('click', async (e) => {
        const tb = e.target.closest('[data-stab]');
        if (tb) { secTab = tb.dataset.stab; PA.renderCurrentView(); return; }
        if (e.target.closest('[data-new-ip]')) {
          const { body, foot } = openModal({
            title: '新增 IP / CIDR 访问规则',
            bodyHtml: `
              <form id="ip-form" class="stack-14">
                <div class="field"><label>IP 或 CIDR 网段</label><input name="ipPattern" type="text" required placeholder="如：203.0.113.0/24" /></div>
                <div class="form-grid-2">
                  <div class="field"><label>规则类型</label><select name="ruleType"><option value="deny">拦截 (deny)</option><option value="allow">放行白名单 (allow)</option></select></div>
                  <div class="field"><label>生效范围</label><select name="scope"><option value="all">全站 (all)</option><option value="admin">仅管理端 (admin)</option></select></div>
                </div>
                <div class="form-grid-2">
                  <div class="field"><label>有效期（小时，留空为永久）</label><input name="ttlHours" type="number" min="1" max="8760" placeholder="24" /></div>
                  <div class="field"><label>备注原因</label><input name="reason" type="text" placeholder="如：拦截异常扫描源" /></div>
                </div>
              </form>
            `,
            footerHtml: '<button type="button" class="btn" data-mact="cancel">取消</button><button type="button" class="btn btn-primary" data-mact="save">生效规则</button>',
          });
          foot.addEventListener('click', async (ev) => {
            const b = ev.target.closest('[data-mact]');
            if (!b) return;
            if (b.dataset.mact === 'cancel') { closeModal(); return; }
            const fd = new FormData(body.querySelector('#ip-form'));
            const ttlRaw = String(fd.get('ttlHours') || '').trim();
            try {
              await api('/api/v1/admin/security/ip-rules', {
                method: 'POST',
                body: {
                  ipPattern: String(fd.get('ipPattern') || '').trim(),
                  ruleType: String(fd.get('ruleType')),
                  scope: String(fd.get('scope')),
                  reason: String(fd.get('reason') || '').trim(),
                  ttlHours: ttlRaw ? Number(ttlRaw) : null,
                },
              });
              toast('IP 访问规则已实时生效', 'ok');
              closeModal();
              PA.renderCurrentView();
            } catch (err) {
              toast(err.message, 'danger');
            }
          });
          return;
        }
        const dip = e.target.closest('[data-del-ip]');
        if (dip) {
          await api(`/api/v1/admin/security/ip-rules/${encodeURIComponent(dip.dataset.delIp)}`, { method: 'DELETE' });
          toast('IP 规则已删除', 'ok');
          PA.renderCurrentView();
          return;
        }
        if (e.target.closest('[data-new-key]')) {
          const { body, foot } = openModal({
            title: '签发服务集成 API Key',
            bodyHtml: `
              <form id="key-form" class="stack-14">
                <div class="field"><label>密钥用途名称</label><input name="name" type="text" required placeholder="如：监控告警拉取服务" /></div>
                <div class="field"><label>权限范围（逗号分隔）</label><input name="scopes" type="text" value="ops:view,analytics:view" /></div>
                <div class="field"><label>有效天数</label><input name="ttlDays" type="number" min="1" max="3650" value="90" /></div>
              </form>
            `,
            footerHtml: '<button type="button" class="btn" data-mact="cancel">取消</button><button type="button" class="btn btn-primary" data-mact="save">立即签发</button>',
          });
          foot.addEventListener('click', async (ev) => {
            const b = ev.target.closest('[data-mact]');
            if (!b) return;
            if (b.dataset.mact === 'cancel') { closeModal(); return; }
            const fd = new FormData(body.querySelector('#key-form'));
            const res = await api('/api/v1/admin/security/api-keys', {
              method: 'POST',
              body: {
                name: String(fd.get('name') || '').trim(),
                scopes: String(fd.get('scopes') || '').split(',').map((s) => s.trim()).filter(Boolean),
                ttlDays: Number(fd.get('ttlDays') || 90),
              },
            });
            openModal({
              title: 'API Key 已签发（仅此一次显示明文）',
              bodyHtml: `
                <div class="secret-reveal">
                  <strong>请立即复制并妥善保管，关闭弹窗后服务端无法再次找回明文：</strong>
                  <div class="code-box" id="created-key-text">${esc(res.plainTextKey)}</div>
                </div>
              `,
              footerHtml: '<button type="button" class="btn btn-primary" data-mact="done">我已安全保存</button>',
            }).foot.addEventListener('click', () => { closeModal(); PA.renderCurrentView(); }, { once: true });
          });
          return;
        }
        const rk = e.target.closest('[data-revoke-key]');
        if (rk) {
          await api(`/api/v1/admin/security/api-keys/${encodeURIComponent(rk.dataset.revokeKey)}`, { method: 'DELETE' });
          toast('API Key 已吊销', 'ok');
          PA.renderCurrentView();
        }
      });
    }
  };

  /* ==================== 14. System Settings & Feature Flags ==================== */
  PA.views.settings = async function renderSettings(root) {
    const data = await api('/api/v1/admin/settings');
    const items = data.items || [];
    const groups = new Map();
    for (const s of items) {
      if (!groups.has(s.group_name)) groups.set(s.group_name, []);
      groups.get(s.group_name).push(s);
    }

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">系统参数与功能开关</h1>
          <div class="page-sub">所有配置均实时持久化至 SQLite 并在中间件、认证和客户端下发接口中即时生效</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn btn-primary" id="btn-save-settings">保存全部更改</button>
        </div>
      </div>

      <form id="settings-form" class="stack-14">
        ${Array.from(groups.entries()).map(([gname, list]) => `
          <section class="card">
            <div class="card-head">
              <div class="card-title">${esc(SETTING_GROUP_LABELS[gname] || gname)}</div>
              <div class="card-sub mono">${esc(gname)}</div>
            </div>
            <div class="card-body">
              ${list.map((s) => {
                let inputHtml = '';
                if (s.value_type === 'boolean') {
                  inputHtml = `<label class="switch-wrap"><input type="checkbox" data-skey="${esc(s.key)}" data-stype="boolean" ${s.value ? 'checked' : ''} /> <span>${s.value ? '已开启' : '已关闭'}</span></label>`;
                } else if (s.value_type === 'number') {
                  inputHtml = `<input type="number" data-skey="${esc(s.key)}" data-stype="number" value="${esc(s.value)}" style="max-width:220px;" />`;
                } else if (s.value_type === 'list') {
                  inputHtml = `<input type="text" data-skey="${esc(s.key)}" data-stype="list" value="${esc(Array.isArray(s.value) ? s.value.join(', ') : s.value)}" placeholder="使用逗号分隔多个词条" />`;
                } else {
                  inputHtml = `<input type="text" data-skey="${esc(s.key)}" data-stype="string" value="${esc(s.value)}" />`;
                }
                return `
                  <div class="setting-row">
                    <div>
                      <div class="setting-label">${esc(s.label)}</div>
                      <div class="setting-desc">${esc(s.description)}</div>
                      <div class="cell-sub mono">${esc(s.key)}</div>
                    </div>
                    <div>${inputHtml}</div>
                  </div>
                `;
              }).join('')}
            </div>
          </section>
        `).join('')}
      </form>
    `;

    root.querySelector('#btn-save-settings').addEventListener('click', async () => {
      const values = {};
      root.querySelectorAll('[data-skey]').forEach((el) => {
        const k = el.dataset.skey;
        const t = el.dataset.stype;
        if (t === 'boolean') values[k] = el.checked;
        else if (t === 'number') values[k] = Number(el.value);
        else if (t === 'list') values[k] = el.value.split(/[,，]/).map((x) => x.trim()).filter(Boolean);
        else values[k] = el.value.trim();
      });
      try {
        await api('/api/v1/admin/settings', { method: 'PATCH', body: { values } });
        toast('系统配置已保存并实时生效', 'ok');
        PA.renderCurrentView();
      } catch (err) {
        toast(err.message, 'danger');
      }
    });
  };

  /* ==================== 15. Immutable Audit Logs ==================== */
  const auditFilter = { action: '', targetType: '', q: '', page: 1, limit: 25 };

  PA.views.audit = async function renderAudit(root) {
    const data = await api(`/api/v1/admin/audit-logs${buildQuery(auditFilter)}`);
    const items = data.items || [];
    const byId = new Map(items.map((a) => [String(a.id), a]));

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1 class="page-title">不可变操作审计日志</h1>
          <div class="page-sub">全量记录管理端审批、权限变更、安全策略及数据库运维操作，支持 CSV 合规导出</div>
        </div>
        <div class="page-actions">
          <button type="button" class="btn" data-act="export">导出审计 CSV</button>
        </div>
      </div>

      <section class="card">
        <form class="filter-bar" id="audit-filter-form">
          <input type="text" name="action" value="${esc(auditFilter.action)}" placeholder="动作前缀（如 work. / security.）" />
          <select name="targetType">
            <option value="">全部目标类型</option>
            ${['work', 'certification', 'post', 'comment', 'user', 'organization', 'admin_role', 'system_settings', 'database', 'ops_job', 'ip_rule', 'api_key', 'session', 'announcement', 'report', 'opinion'].map((t) => `<option value="${t}" ${auditFilter.targetType === t ? 'selected' : ''}>${t}</option>`).join('')}
          </select>
          <input type="text" name="q" value="${esc(auditFilter.q)}" placeholder="搜索操作人 / 目标 ID / 明细关键词" />
          <button type="submit" class="btn btn-primary">查询</button>
          <button type="button" class="btn" data-act="reset">重置</button>
        </form>

        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>时间</th><th>操作人</th><th>动作标识</th><th>目标对象</th><th>客户端 IP</th><th>明细摘要</th><th class="col-actions">详情</th></tr></thead>
            <tbody>
              ${items.map((a) => `
                <tr>
                  <td class="mono text-muted">${fmtTime(a.createdAt)}</td>
                  <td>${esc(a.actorName || a.actorId)}</td>
                  <td class="mono">${tag(a.action, a.action.startsWith('security.') ? 'warn' : a.action.startsWith('ops.') ? 'brand' : 'muted')}</td>
                  <td class="mono">${esc(a.targetType)}:${esc(a.targetId)}</td>
                  <td class="mono text-muted">${esc(a.clientIp || '-')}</td>
                  <td class="mono text-secondary truncate" style="max-width:220px;">${esc(JSON.stringify(a.detail || {}))}</td>
                  <td class="col-actions"><button type="button" class="btn-link" data-open-audit="${a.id}">JSON 明细</button></td>
                </tr>
              `).join('') || '<tr><td colspan="7" class="empty-state">暂无审计日志</td></tr>'}
            </tbody>
          </table>
        </div>
        ${renderPager(data.total, data.page, data.pageSize)}
      </section>
    `;

    root.querySelector('#audit-filter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const fd = new FormData(e.currentTarget);
      auditFilter.action = String(fd.get('action') || '').trim();
      auditFilter.targetType = String(fd.get('targetType') || '');
      auditFilter.q = String(fd.get('q') || '').trim();
      auditFilter.page = 1;
      PA.renderCurrentView();
    });
    root.addEventListener('click', (e) => {
      if (e.target.closest('[data-act="reset"]')) { Object.assign(auditFilter, { action: '', targetType: '', q: '', page: 1 }); PA.renderCurrentView(); return; }
      if (e.target.closest('[data-act="export"]')) { downloadFile('/api/v1/admin/audit-logs/export', 'audit_logs.csv'); return; }
      const p = e.target.closest('[data-page]');
      if (p && !p.disabled) { auditFilter.page = Number(p.dataset.page); PA.renderCurrentView(); return; }
      const oa = e.target.closest('[data-open-audit]');
      if (oa) {
        const a = byId.get(oa.dataset.openAudit);
        if (!a) return;
        openDrawer({
          title: `审计记录 #${a.id}`,
          subtitle: `${a.action} · ${fmtTime(a.createdAt)}`,
          bodyHtml: `
            <dl class="kv-grid">
              <div class="kv-item"><dt>操作管理员</dt><dd>${esc(a.actorName || a.actorId)} (${esc(a.actorId)})</dd></div>
              <div class="kv-item"><dt>客户端 IP</dt><dd class="mono">${esc(a.clientIp || '-')}</dd></div>
              <div class="kv-item"><dt>目标类型</dt><dd class="mono">${esc(a.targetType)}</dd></div>
              <div class="kv-item"><dt>目标 ID</dt><dd class="mono">${esc(a.targetId)}</dd></div>
            </dl>
            <div class="section-divider"><span>结构化审计负载 (JSON)</span></div>
            <pre class="code-box">${esc(JSON.stringify(a.detail || {}, null, 2))}</pre>
          `,
        });
      }
    });
  };
})();
