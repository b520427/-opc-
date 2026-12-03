# 灵感星球 · 多端分离架构与原生 Android 演进方案

## 1. 仓库四端边界（核心约束）

为了保证 App 端视觉基准不被破坏、桌面端独立设计、同时共享统一数据层，仓库严格按职责拆分为四个独立层次：

| 目录 | 定位与职责 | 当前状态 |
| --- | --- | --- |
| `ui/` 与 `灵感星球-首页预览.html` | **移动端 App 视觉与交互基准原型**。保持原样冻结，不改作桌面网页，也不作为 WebView 套壳产物发布。 | 已定稿，冻结保留 |
| `server/` | **企业级 SaaS 统一后端 API 服务 v2.0**（FastAPI + SQLite WAL 31 表 + HS256 JWT/jti + 17 项细粒度 RBAC + SRE 遥测与热备 + 全端口安全核查）。 | 已实现并通过 18/18 测试 |
| `admin/` | **企业级 SaaS 运营管理后台 SPA v2.0**（托管于 `/admin`，对标 Arco/Vben Pro，零内联脚本 CSP 合规，5 大域 15 个核心模块）。 | 已实现并通过 E2E 验收 |
| `android-app/` *(下一阶段)* | **纯原生 Android 客户端**（Kotlin + Jetpack Compose + Retrofit/OkHttp），严格**不使用 WebView 嵌套网页**，按 `ui/` 定稿视觉 1:1 原生实现并直连 `/api/v1/*`。 | 待启动开发 |
| `web/` *(后续阶段)* | **独立重构的桌面端 Web 应用**。重新设计宽屏信息架构与多栏交互，不复用移动端竖屏原型布局。 | 规划中 |

> 注：历史目录 `android-preview/` 仅为早期 WebView 验证产物，不作为正式原生 Android App 的底座。

## 2. 总体数据流与权限模型

```text
  [原生 Android App]          [独立桌面 Web 端]          [企业级 SaaS 后台 /admin]
  (Kotlin / Compose)           (桌面重构前端)            (admin/ 5 大域 15 模块 SPA)
          \                         |                         /
           +------------------------+------------------------+
                                    | HTTPS JSON + Bearer JWT (HS256 + jti)
                                    v
                 +-----------------------------------------+
                 |  server/ FastAPI 企业级统一 API (103 路由) |
                 |  安全中间件: 限流 / IP规则 / 安全头 / 遥测 |
                 |  业务域: auth / home / works / posts / im |
                 |  管理域: 运营 / BI / 组织 / RBAC / SRE / 安全 |
                 +-----------------------------------------+
                                    |
                                    v
                 +-----------------------------------------+
                 | SQLite (WAL, FK=ON) + 热备 + 沙箱 uploads |
                 | 31 张规范化表（含租户/RBAC/会话/遥测/作业）|
                 +-----------------------------------------+
```

### 关键业务铁律（前后端一致）

1. **分级认证机制**：
   - **学生基础认证（`kind = "student"`）**：审批通过后设置 `student_verified = 1`，用于解锁发布作品权限，**绝不授予官方蓝标**（`verified_badge` 保持 `'none'`）。
   - **高校/企业官方认证（`kind = "school" | "company"`）**：审批通过后设置 `verified_badge` 与 `verified_label`（如 `河北地质大学`），在作品、评论与私信列表展示蓝标与机构名。
2. **认证与会话安全**：
   - 密码使用 PBKDF2-HMAC-SHA256（260,000 次迭代 + 随机盐），并针对未知用户名执行恒定时间哑哈希校验防用户枚举。
   - JWT 严格校验 `alg/typ/iss/aud/token_version` 与数据库活跃会话 `jti`，支持单设备强踢与全端即时失效；登录接口内置 5 次失败自动锁定。
3. **无“输入示例/预期输出”冗余字段**：
   - 作品接口已去除冗余的 `输入样例` / `预期输出` 契约，聚焦作品简介、体验地址、版本记录、评分与复测反馈。

## 2.1 企业级 SaaS 运营后台 (`admin/`) 模块划分

后台前端模块化拆分为 `index.html`、`styles.css`、`core.js`、`views_business.js`、`views_enterprise.js`、`app.js`，支持可折叠导航、多标签工作区、3 档密度切换、`Ctrl+K` 全局命令面板与动态权限裁剪，覆盖 **5 大管理域共 15 个功能视图**：

| 管理域 | 视图模块 | 核心能力 |
| --- | --- | --- |
| 概览与数据 | `dashboard`（工作台总览）、`analytics`（BI 数据分析） | 核心 KPI 趋势、学院/分类分布、活跃漏斗、CSV 导出（含公式注入防护） |
| 内容与运营 | `works`、`certifications`、`community`、`announcements`、`governance` | 作品审核与右侧详情抽屉、学生/官方蓝标分流审批、帖子/评论双 Tab 治理、首页公告轮播配置、举报联动下架与意见回复 |
| 组织与权限 | `organizations`、`users`、`rbac` | 高校/院系/企业多租户组织与配额、用户 360° 抽屉与强踢/重置密码、17 项细粒度 RBAC 权限矩阵配置 |
| 系统运维 SRE | `ops`（服务监控与遥测）、`ops_db_jobs`（数据库备份与作业） | 24h 请求吞吐与 P50/P95/P99 延迟、慢接口 Top 10、实时请求流、SQLite 在线热备份与安全下载、WAL 压缩与 5 项运维作业手动触发 |
| 安全与配置 | `security`（端口与安全核查）、`settings`（系统参数与开关）、`audit`（不可变审计日志） | 103 端点鉴权与本机端口实时实扫、登录风控解锁、在线会话踢出、IP/CIDR 规则与 API Key 签发、运行期维护/注册开关、审计 JSON 抽屉与导出 |

> 安全审计明细、全端口核查结论及生产上线 Checklist 见 `docs/SECURITY_AUDIT.md`。

## 3. 原生 Android App 实现（纯 Kotlin + Jetpack Compose，非 WebView）

纯原生 Android 客户端已落地于 `android-app/`（零 `WebView`），并已通过 `gradlew.bat testDebugUnitTest assembleDebug` 打包与全接口联调验收。

本机已核验的 Android 原生构建工具链：

- **JDK 17**：`E:/Java/bin/javac.exe`（`17.0.12`）
- **Android SDK 34**：`E:/android-sdk/platforms/android-34/android.jar`、`build-tools/34.0.0`
- **ADB**：`E:\platform-tools-latest-windows\platform-tools\adb.exe`

当前 `android-app/` 纯原生架构实现：

- **UI 层**：Jetpack Compose + Material 3 定制主题（`ui/theme/Theme.kt`），1:1 对齐冻结版 App 视觉（天空蓝光晕 `#236CF6`、通透浅色卡片、弧形中部凸起 `+` 悬浮 Dock、动态火苗 3 秒热议轮播、5 秒公告轮播与 43 项原生 WebP 3D 吉祥物/图标/封面资产）。
- **网络与状态层**：`PlanetApiClient`（OkHttp `4.12.0` + Bearer JWT + Multipart 图片上传 + Gson `2.11.0`）+ `PlanetViewModel`（`StateFlow` + 二级页返回栈与搜索筛选保活）。
- **本地存储**：`SessionStore`（令牌、可切换后端服务地址、搜索历史、发布作品与发帖本地草稿箱自动持久化）。
- **页面模块与 API 映射**：
  - 首页（推荐 / 最新 / 排行 + 公告轮播 + 热议滚动）：`GET /api/v1/home/feed`
  - 广场与搜索：`GET /api/v1/works`、`GET /api/v1/search/hot`
  - 作品详情、试用、点赞、收藏、评价：`GET /api/v1/works/{id}`、`POST /api/v1/works/{id}/{like|save|trial|reviews|feedback}`
  - 社区论坛与两级评论点赞：`GET/POST /api/v1/posts`、`POST /api/v1/posts/{id}/comments`、`POST /api/v1/comments/{id}/like`
  - 私信会话与已读同步：`GET /api/v1/messages/threads`、`GET/POST /api/v1/messages/threads/{peer_id}`
  - 个人中心与货架：`GET /api/v1/me/overview`、`GET /api/v1/me/shelf/{works|articles|liked|saved|recent}`
  - 发布作品/文章与图片上传：`POST /api/v1/uploads`、`POST /api/v1/works`、`POST /api/v1/posts`
  - 构建与真机/模拟器联调指南见 `android-app/README.md`。

## 4. 独立桌面 Web 端重构方向（后续阶段）

- 不直接拉伸移动端页面，独立建设 `web/`（建议桌面端顶部导航 + 左中右/双栏网格布局）。
- 聚焦大屏体验：高密度作品发现网格、键盘快捷键搜索、富文本/Markdown 长文发帖编辑器、大屏作品体验分栏与双栏私信工作台。
- 与原生 Android App 完全共享 `server/` 的 `/api/v1/*` 接口，无需重复开发后端逻辑。
