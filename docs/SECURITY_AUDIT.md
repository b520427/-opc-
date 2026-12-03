# 灵感星球 · 企业级 SaaS 后端全端口与接口安全审计报告

> 审计版本：`inspiration-planet-api v2.0.0`  
> 审计时间：`2026-12-03`（实时接口扫描 + 本机 TCP 监听核查 + 18 项安全与业务自动化回归测试）  
> 核查引擎：`server/security_audit.py`（对应后台实时视图 `端口与安全核查` / `GET /api/v1/admin/security/audit`）

## 1. 审计结论总览

| 核查维度 | 实测结果 | 判定 |
| --- | --- | --- |
| 实时安全合规评分 | **94 / 100** | 良好（仅剩 2 项本机开发态提醒） |
| FastAPI 已注册业务端点扫描 | **103 / 103**（受保护 **93**，公开白名单 **10**，违规暴露 **0**） | 通过 |
| 管理端细粒度 RBAC 覆盖 | **62 / 62** 全部绑定 `require_permission(...)` 或显式管理员鉴权 | 通过 |
| 12 项企业安全基线控制 | **10 通过 · 2 提醒 · 0 失败** | 通过 |
| 工作区服务端口暴露面 | `:8000` 仅绑定 `127.0.0.1`；`:8791` / `:8792` 默认仅绑定回环 | 安全 |
| 自动化安全与业务回归测试 | `unittest discover -s server/tests -v` **18 / 18 PASS** | 通过 |

## 2. 全端口监听与暴露面核查

### 2.1 工作区项目服务端口

| 端口 | 绑定地址 | 实测状态 | 归属服务 | 风险评估 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `:8000` | `127.0.0.1` | 监听中 (`python.exe`) | 灵感星球后端 API + 运营后台 (`/admin`) | 安全 | 仅监听本机回环地址，不直接对局域网或公网裸露 |
| `:8791` | `127.0.0.1` | 未启动 | UI 静态预览端口 | 安全 | 仅按需本地启动，默认绑定 `127.0.0.1` |
| `:8792` | `127.0.0.1` | 未启动 | App 视觉原型预览 (`serve_import.py`) | 安全 | 仅用于冻结原型的本地回环预览，不对外开放 |

### 2.2 宿主通配监听端口提醒（非本项目进程）

在 Windows 开发宿主机上，系统与第三方基础服务存在 **16 个** `0.0.0.0` / `::` 通配监听端口（含 Windows RPC/SMB 与系统动态高位端口：`135, 445, 1309, 5040, 18888, 19528, 49664, 49665, 49668, 49669, 49670, 49673, 49688, 49689, 49691, 49731`），均不属于灵感星球项目进程。

- 生产部署时应运行在隔离的 Linux 容器或专用云主机中，由 Nginx / Caddy / 云负载均衡终结 TLS，后端服务继续监听 `127.0.0.1:8000` 或容器内网。
- 防火墙/安全组仅对外放行 `80/443`，严禁直接暴露 `8000` 或数据库/宿主管理端口。

## 3. 全量 103 个 API 端点鉴权分层矩阵

通过 `server/security_audit.py` 递归解析 FastAPI 路由依赖树（`Dependant`），实测 103 个 API 端点分布如下，**零未授权越权暴露**：

| 鉴权层级 (`authLevel`) | 端点数量 | 守卫机制 (`guard`) | 说明 |
| --- | ---: | --- | --- |
| `admin_rbac` | **62** | `require_permission("...")` / `require_admin` | 管理后台全量业务运营、多租户组织、用户中心、RBAC、SRE 运维、数据库热备、安全风控与审计接口；均校验 `role == "admin"` + 角色权限码 + 活跃会话 `jti` |
| `user` | **16** | `require_user` | 登录用户个人中心、点赞/收藏/试用、删除本人作品/帖子、私信会话查看与已读等 |
| `active_user` | **12** | `require_active_user` | 额外拦截 `muted` 禁言账号的写接口：发布/编辑作品、评分、复测反馈、发帖、评论、私信发送、举报、提交意见、发起认证与图片上传 |
| `mentor` | **3** | `require_mentor` | 导师备选清单接口：`GET /api/v1/mentors/candidates`、`PUT/DELETE /api/v1/mentors/candidates/{work_id}`（仅限导师/官方认证教职工或管理员） |
| `public` | **10** | `public` / `optional_user` | 最小化公开只读与认证入口白名单（见下表） |
| **合计** | **103** | **违规 0** | 全部端点符合最小权限访问边界 |

### 公开白名单端点明细（10 个）

1. `GET /api/v1/health` — 健康探针（不泄露敏感配置）
2. `GET /api/v1/meta/options` — 学院/作品类型/帖子分类公共字典
3. `POST /api/v1/auth/login` — 登录入口（带 `25/min` 滑动限流 + 连续 5 次失败锁定 15 分钟 + 恒定时间哑哈希防用户枚举）
4. `POST /api/v1/auth/register` — 注册入口（受 `registration_enabled` 系统开关与 `25/min` 限流控制）
5. `GET /api/v1/home/feed` — 首页聚合流（仅返回已发布公开作品与启用的公告）
6. `GET /api/v1/works` — 作品广场（严格过滤非 `published` 状态作品，未发布/待审/下架作品不可见）
7. `GET /api/v1/works/{work_id}` — 作品详情（非 `published` 作品仅作者本人与管理员可见，匿名与他方返回 `404`）
8. `GET /api/v1/search/hot` — 热搜词只读聚合
9. `GET /api/v1/posts` — 校园论坛公开帖子列表（隐藏/删除帖不可见）
10. `GET /api/v1/posts/{post_id}` — 帖子详情（隐藏/删除帖仅作者与管理员可见）

## 4. 12 项企业安全基线核查明细

| 编号 | 控制项 | 状态 | 实测基线细节 |
| --- | --- | --- | --- |
| `endpoint_rbac` | 全接口鉴权与细粒度 RBAC 覆盖 | PASS | 扫描 103 个端点，违规 0 个 |
| `cors_allowlist` | CORS 来源白名单收敛 | PASS | 仅允许 `http://127.0.0.1:8000`、`http://localhost:8000`、`http://127.0.0.1:8792`、`http://localhost:8792`（可通过 `PLANET_CORS_ORIGINS` 覆盖） |
| `jwt_hardening` | JWT HS256 强头校验与会话 `jti` 吊销 | PASS | 严格校验 `alg == "HS256"`、`typ == "JWT"`、`iss`、`aud`、`token_version` 与 `user_sessions.jti`；拦截 `alg: none` |
| `password_kdf` | 密码哈希与防计时探测 | PASS | `PBKDF2-HMAC-SHA256` 260,000 次迭代 + 未知账号恒定时间哑校验，防止账号枚举 |
| `rate_limit_lockout` | 滑动窗口限流与暴力破解锁定 | PASS | 默认 `240/min`、认证 `25/min`、上传 `30/min`；单账号/IP 连续失败 5 次自动锁定 900s，支持后台人工解锁 |
| `security_headers` | CSP / X-Frame / no-store / `/uploads` 沙箱头 | PASS | 全局启用 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy`、严格 CSP（零内联脚本 `script-src 'self'`）；API 强制 `Cache-Control: no-store`；`/uploads` 独立沙箱 CSP |
| `upload_sanitization` | 图片魔数校验与 Pillow 重编码剥离 EXIF | PASS | 仅放行 PNG/JPG/WEBP/GIF，经 Pillow 解析重编码剥离 EXIF 元数据与文件尾部隐藏载荷，上限 5MB |
| `url_ssrf_xss` | URL 协议与内网 SSRF/XSS 拦截 | PASS | 全局拦截 `javascript:` / `data:` / `file:` 及回环、RFC1918 私网、链路本地（`169.254.x.x`）与未指定地址 |
| `db_integrity` | SQLite WAL 模式与外键约束 | PASS | `PRAGMA journal_mode = WAL`，`PRAGMA foreign_keys = ON`，支持在线热备份与防目录穿越校验 |
| `ip_access_rules` | IP 访问控制规则引擎 | PASS | 支持单 IP 与 CIDR 网段封禁（作用域 `all` / `admin` / `auth`），并阻止管理员添加命中自身 IP 的自锁规则 |
| `secret_storage` | JWT 签名密钥隔离与权限保护 | WARN | 本机 `.jwt_secret` 已收紧当前用户 ACL；**生产环境需通过 `PLANET_JWT_SECRET` 环境变量注入** |
| `demo_credentials` | 演示初始密码提醒 | WARN | 开发环境使用默认演示密码；**生产部署前需设置 `PLANET_ADMIN_PASSWORD` 并关闭 `PLANET_ENABLE_DEMO_SEED=0`** |

## 5. 审计期间发现并已闭环修复的安全缺陷

1. **失败登录事件事务回滚缺陷（`server/routers/auth.py`）**：修复了原先在 `with get_conn() as conn:` 内写入 `login_events` 失败记录后直接抛出 `HTTPException` 导致 SQLite 自动回滚的问题；现将异常延迟到事务提交后抛出，连续 5 次失败暴力破解锁定与管理员解锁均已通过自动化实测。
2. **`X-Request-ID` 头部注入防护（`server/main.py`）**：新增正则 `^[A-Za-z0-9._-]{1,48}$` 严格校验客户端传入的 `X-Request-ID`，非法字符或超长头一律丢弃并重新生成安全随机 ID。
3. **JWT 强声明校验（`server/security.py`）**：强制校验 `iss` 与 `aud` 字段不可缺失，杜绝跨服务令牌重放与无声明伪造令牌。
4. **CIDR 规则自锁防护（`server/routers/admin_enterprise.py` & `server/security.py`）**：`POST /api/v1/admin/security/ip-rules` 改用 `ip_matches(my_ip, pattern)` 完整匹配单 IP 与 CIDR 网段，避免运维误配如 `127.0.0.0/8` 将管理端自身锁定。
5. **编辑重审、未发布隔离与 CSV 公式注入防护**：
   - 普通用户编辑已发布作品的核心字段（标题、简介、体验链接、封面等）自动回退为 `pending` 重新审核；
   - 未发布/已下架作品对匿名及他方严格返回 `404`；
   - 全部后台 CSV 导出统一转义 `=`, `+`, `-`, `@`, `\t`, `\r` 开头单元格，阻断 Excel/WPS 公式注入。
6. **全后台零内联脚本 CSP 合规（`admin/`）**：彻底移除 `onclick="..."` 等内联事件处理器与内联 `<script>`，统一通过事件委托与外部脚本模块满足 `script-src 'self'`。

## 6. 自动化安全回归验证

执行全量测试套件（`server/tests/test_api.py` 8 项 + `server/tests/test_enterprise_security.py` 10 项）：

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' -m unittest discover -s server/tests -v
```

覆盖范围包括：安全响应头与 `X-Request-ID` 清洗、`/security/audit` 103 端点零违规、细粒度 RBAC 角色隔离（`auditor` / `ops` / 自定义角色）、暴力破解锁定与解锁、JWT `alg:none` 拦截与单会话 `jti` 强踢、SSRF/XSS URL 拦截、导师路由鉴权、未发布作品隔离、编辑重审、CSV 公式转义、Pillow 重编码剥离尾部载荷、禁言写拦截、IP CIDR 自锁防护、API Key 仅显一次、多租户组织 CRUD、关闭注册/维护模式开关、SRE 遥测、SQLite 热备份与防目录穿越下载、WAL 维护及 5 项运维作业触发。

## 7. 生产上线前安全 Checklist

- [ ] 通过环境变量注入至少 32 字节强随机 `PLANET_JWT_SECRET`，移除磁盘 `.jwt_secret` 依赖。
- [ ] 设置强密码 `PLANET_ADMIN_PASSWORD`，并在首次登录后立即轮换密码；设置 `PLANET_ENABLE_DEMO_SEED=0` 禁止初始化演示账号。
- [ ] 设置 `PLANET_ENABLE_DOCS=0` 关闭生产环境 `/docs` 与 `/redoc` 暴露面。
- [ ] 将 `PLANET_CORS_ORIGINS` 收敛为正式 HTTPS 域名白名单。
- [ ] 在 Nginx / Caddy 反代层开启 HTTPS（TLS 1.2+）、HSTS 与真实客户端 IP 透传，后端进程保持仅监听本机回环或私有容器网络。
- [ ] 配置定期异地归档 `server/data/backups/` 热备份快照，并接入告警巡检 `GET /api/v1/health` 与 `GET /api/v1/admin/ops/overview`。
