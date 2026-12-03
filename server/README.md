# 灵感星球 · 企业级 SaaS 后端 API 服务 (`server/` v2.0)

统一为**原生 Android App**、**企业级 SaaS 运营管理后台 (`admin/`)** 以及后续**独立桌面 Web 端**提供 RESTful JSON 接口、细粒度 RBAC 权限控制、多租户组织管理、SRE 运维监控与全端口安全核查能力。

## 快速启动

在仓库根目录 `E:\opc项目` 下执行：

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' server/run.py
```

默认监听 `http://127.0.0.1:8000`：

- 企业级 SaaS 运营后台：`http://127.0.0.1:8000/admin`
- 交互式 OpenAPI 文档：`http://127.0.0.1:8000/docs`（生产环境通过 `PLANET_ENABLE_DOCS=0` 关闭）
- 健康检查：`http://127.0.0.1:8000/api/v1/health`

## 环境变量配置

可通过环境变量调整配置：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PLANET_HOST` | `127.0.0.1` | 服务监听地址（默认仅绑定本机回环） |
| `PLANET_PORT` | `8000` | 服务监听端口 |
| `PLANET_DATA_DIR` | `server/data` | SQLite 数据库、热备快照 (`backups/`) 与 `.jwt_secret` 目录（已忽略） |
| `PLANET_DB_PATH` | `server/data/planet.db` | SQLite 数据库文件路径 |
| `PLANET_UPLOAD_DIR` | `server/uploads` | 上传图片存储目录（已忽略） |
| `PLANET_JWT_SECRET` | 自动生成 | HS256 JWT 签名密钥（生产环境建议必设环境变量） |
| `PLANET_ADMIN_PASSWORD` | `admin123456` | 初始超级管理员密码（生产环境务必覆盖） |
| `PLANET_ENABLE_DOCS` | `1` | 是否开放 `/docs` 与 `/redoc`（生产环境设 `0`） |
| `PLANET_ENABLE_DEMO_SEED` | `1` | 是否写入演示数据与演示运营账号（生产环境设 `0`） |
| `PLANET_CORS_ORIGINS` | 本地回环白名单 | 逗号分隔的允许跨域来源白名单 |
| `PLANET_TOKEN_TTL` | `604800` (7天) | 普通用户 JWT 有效期（秒） |
| `PLANET_ADMIN_TOKEN_TTL` | `43200` (12小时) | 后台管理员会话 JWT 有效期（秒） |
| `PLANET_RATE_WINDOW` | `60` | 滑动窗口限流周期（秒） |
| `PLANET_RATE_MAX` | `240` | 普通接口窗口内最大请求数 |
| `PLANET_RATE_AUTH_MAX` | `25` | 登录/注册等认证接口窗口内最大请求数 |
| `PLANET_RATE_UPLOAD_MAX` | `30` | 上传接口窗口内最大请求数 |
| `PLANET_LOGIN_MAX_FAILURES` | `5` | 连续登录失败触发自动锁定的阈值 |
| `PLANET_LOGIN_LOCKOUT_SECONDS` | `900` (15分钟) | 暴力破解自动锁定时长（秒） |

## 初始演示账号

首次启动时 `server/seed.py` 会自动读取 `ui/src/authors.json` 与 `ui/src/catalog.json` 幂等生成业务与企业级初始数据（`PLANET_ENABLE_DEMO_SEED=1` 时生效）：

| 账号 | 密码 | 角色 (`admin_role`) | 适用入口与权限范围 |
| --- | --- | --- | --- |
| `admin` | `admin123456` | `super_admin`（17 项全权限） | `/admin` 全部 15 个模块（业务、组织、RBAC、SRE、安全） |
| `auditor` | `Audit@2026` | `content_auditor`（7 项权限） | `/admin` 内容审核、认证审批、社区治理、公告与工单 |
| `ops` | `Ops@2026` | `ops_engineer`（8 项权限） | `/admin` 看板/BI、SRE 监控、数据库热备与作业、端口与安全核查 |
| `xiaoman` | `student123` | 普通学生创作者 | App 端接口（发布/互动/私信/个人中心） |

> 内置 4 套系统角色：`super_admin`（超级管理员，17 权限）、`content_auditor`（内容与认证审核员，7 权限）、`ops_engineer`（运维与安全工程师，8 权限）、`data_analyst`（数据分析师只读，6 权限），并支持后台自由新建与配置自定义角色。

## 细粒度 RBAC 权限码目录（17 项）

- **概览与分析**：`dashboard:view`、`analytics:view`
- **业务运营**：`works:view`、`works:review`、`certs:review`、`community:moderate`、`announcements:manage`
- **客服风控**：`governance:handle`
- **组织与权限**：`orgs:manage`、`users:manage`、`rbac:manage`
- **系统配置**：`settings:manage`
- **系统运维**：`ops:view`、`ops:maintain`
- **安全审计**：`security:view`、`security:manage`、`audit:view`

## 核心接口分组（共 103 个注册端点）

底层采用 **31 张规范化 SQLite 表**（开启 `WAL` 与 `FOREIGN KEY` 约束，涵盖业务域 + 多租户组织、RBAC 角色、在线会话、登录事件、IP 规则、API Key、系统开关、请求遥测与运维作业表）。

- **认证与个人中心 (`/api/v1/auth/*`, `/api/v1/me*`)**：注册、登录（含暴力破解锁定）、单会话 `jti` 吊销与 `token_version` 全局失效、改密、个人资料、`/me/overview` 看板与 `/me/shelf/*`。
- **首页、作品与导师 (`/api/v1/home/feed`, `/api/v1/works*`, `/api/v1/mentors/*`)**：首页聚合流、作品 CRUD（编辑核心字段自动回退待审、未发布作品严格隔离）、点赞/收藏/试用、评分与复测反馈、热搜词、导师备选清单（`require_mentor` 鉴权）。
- **社区、私信与认证 (`/api/v1/posts*`, `/api/v1/messages*`, `/api/v1/certifications*`)**：发帖与互动、两级嵌套评论与评论点赞、私信会话与已读同步、学生基础认证（无蓝标）与高校/企业蓝标认证、举报与平台意见。
- **安全媒体上传 (`/api/v1/uploads`)**：PNG/JPG/WEBP/GIF 魔数校验、5MB 上限，并经 Pillow 重编码剥离 EXIF 与文件尾部载荷；静态托管 `/uploads` 强制隔离 sandbox CSP。
- **业务运营后台 (`/api/v1/admin/*`, `server/routers/admin.py`)**：
  - `/me/permissions`、`/dashboard`、`/analytics`
  - 作品审核/详情/批量审批/CSV 导出：`/works*`
  - 认证审批/批量审批：`/certifications*`
  - 论坛帖子与评论治理：`/posts*`、`/comments*`
  - 用户中心、360° 档案、CSV 导出、强踢下线与重置密码：`/users*`
  - 首页公告 CRUD、举报联动下架、意见工单、不可变审计日志与导出：`/announcements*`、`/reports*`、`/opinions*`、`/audit-logs*`
- **企业级 SaaS、SRE 运维与安全风控 (`/api/v1/admin/*`, `server/routers/admin_enterprise.py`)**：
  - **多租户组织**：`GET/POST /organizations`、`PATCH/DELETE /organizations/{org_id}`
  - **RBAC 角色矩阵**：`GET /rbac/permissions`、`GET/POST /rbac/roles`、`PATCH/DELETE /rbac/roles/{role_code}`
  - **系统配置与开关**：`GET/PATCH /settings`（支持注册开关、维护模式、发作品需学生认证、上传上限等实时生效）
  - **SRE 遥测与数据库运维**：`GET /ops/overview`、`GET /ops/database`、`POST /ops/database/backup`、`GET /ops/database/backups/{filename}`、`POST /ops/database/maintenance`、`GET /ops/jobs`、`POST /ops/jobs/{job_key}/run`（内置 5 项运维作业：`db_hot_backup`、`db_wal_checkpoint`、`session_cleanup`、`heat_recalculate`、`security_self_audit`）
  - **全端口与安全风控**：`GET /security/audit`、`GET /security/login-events`、`POST /security/unlock-login`、`GET/DELETE /security/sessions*`、`GET/POST/DELETE /security/ip-rules*`、`GET/POST/DELETE /security/api-keys*`

完整端口暴露核查与安全基线详见 `docs/SECURITY_AUDIT.md`。

## 运行自动化测试

运行全部 **18 项**业务与企业级安全回归测试（`test_api.py` 8 项 + `test_enterprise_security.py` 10 项）：

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' -m unittest discover -s server/tests -v
```
