# 灵感星球 · 多端分离架构与原生 Android 演进方案

## 1. 仓库四端边界（核心约束）

为了保证 App 端视觉基准不被破坏、桌面端独立设计、同时共享统一数据层，仓库严格按职责拆分为四个独立层次：

| 目录 | 定位与职责 | 当前状态 |
| --- | --- | --- |
| `ui/` 与 `灵感星球-首页预览.html` | **移动端 App 视觉与交互基准原型**。保持原样冻结，不改作桌面网页，也不作为 WebView 套壳产物发布。 | 已定稿，冻结保留 |
| `server/` | **统一后端 API 服务**（FastAPI + SQLite WAL + HS256 JWT + RBAC + 审计日志）。为所有端提供一致的数据模型与业务规则。 | 已实现并验证 |
| `admin/` | **商业级运营管理后台 SPA**（由 `server/` 托管于 `/admin`）。负责审核、认证、公告、社区风控与审计。 | 已实现并验证 |
| `android-app/` *(下一阶段)* | **纯原生 Android 客户端**（Kotlin + Jetpack Compose + Retrofit/OkHttp），严格**不使用 WebView 嵌套网页**，按 `ui/` 定稿视觉 1:1 原生实现并直连 `/api/v1/*`。 | 待启动开发 |
| `web/` *(后续阶段)* | **独立重构的桌面端 Web 应用**。重新设计宽屏信息架构与多栏交互，不复用移动端竖屏原型布局。 | 规划中 |

> 注：历史目录 `android-preview/` 仅为早期 WebView 验证产物，不作为正式原生 Android App 的底座。

## 2. 总体数据流与权限模型

```text
  [原生 Android App]          [独立桌面 Web 端]          [运营管理后台 /admin]
  (Kotlin / Compose)           (桌面重构前端)             (admin/ 商业级 SPA)
          \                         |                         /
           +------------------------+------------------------+
                                    | HTTPS JSON + Bearer JWT
                                    v
                 +-------------------------------------+
                 |   server/ FastAPI 统一 RESTful API   |
                 |  /api/v1/auth   /api/v1/home/feed   |
                 |  /api/v1/works  /api/v1/posts       |
                 |  /api/v1/messages /api/v1/admin/*   |
                 +-------------------------------------+
                                    |
                                    v
                 +-------------------------------------+
                 | SQLite (WAL, FK=ON) + server/uploads |
                 | 21 张规范化业务表 + 不可变审计日志     |
                 +-------------------------------------+
```

### 关键业务铁律（前后端一致）

1. **分级认证机制**：
   - **学生基础认证（`kind = "student"`）**：审批通过后设置 `student_verified = 1`，用于解锁发布作品权限，**绝不授予官方蓝标**（`verified_badge` 保持 `'none'`）。
   - **高校/企业官方认证（`kind = "school" | "company"`）**：审批通过后设置 `verified_badge` 与 `verified_label`（如 `河北地质大学`），在作品、评论与私信列表展示蓝标与机构名。
2. **认证与会话安全**：
   - 密码使用 PBKDF2-SHA256（120,000 次迭代 + 随机盐）。
   - JWT 载荷内含 `token_version`，登出、修改密码或后台封禁账号时自增 `token_version`，旧令牌立即失效。
3. **无“输入示例/预期输出”冗余字段**：
   - 作品接口已去除冗余的 `输入样例` / `预期输出` 契约，聚焦作品简介、体验地址、版本记录、评分与复测反馈。

## 3. 原生 Android App 开发蓝图（非 WebView）

本机已核验的 Android 原生构建工具链：

- **JDK 17**：`E:/Java/bin/javac.exe`（`17.0.12`）
- **Android SDK 34**：`E:/android-sdk/platforms/android-34/android.jar`、`build-tools/34.0.0`
- **ADB**：`E:\platform-tools-latest-windows\platform-tools\adb.exe`

后续创建 `android-app/` 时采用纯原生架构：

- **UI 层**：Jetpack Compose + Material 3 定制主题（对齐 `ui/` 的天空蓝 `#2F7CF6`、通透浅色卡片、底部悬浮 Dock、3D 吉祥物 PNG 资源与动效）。
- **网络与状态层**：Retrofit 2 + OkHttp 4（自动注入 `Authorization: Bearer <token>` 拦截器）+ Kotlinx Serialization + StateFlow / ViewModel。
- **本地存储**：DataStore Preferences（令牌与轻量偏好）+ Room（离线草稿箱与浏览缓存）。
- **页面模块与 API 映射**：
  - 首页（推荐 / 最新 / 排行 + 公告轮播 + 热议滚动）：`GET /api/v1/home/feed`
  - 广场与搜索：`GET /api/v1/works`、`GET /api/v1/search/hot`
  - 作品详情、试用、点赞、收藏、评价：`GET /api/v1/works/{id}`、`POST /api/v1/works/{id}/{like|save|trial|reviews|feedback}`
  - 社区论坛与两级评论点赞：`GET/POST /api/v1/posts`、`POST /api/v1/posts/{id}/comments`、`POST /api/v1/comments/{id}/like`
  - 私信会话与已读同步：`GET /api/v1/messages/threads`、`GET/POST /api/v1/messages/threads/{peer_id}`
  - 个人中心与货架：`GET /api/v1/me/overview`、`GET /api/v1/me/shelf/{works|articles|liked|saved|recent}`
  - 发布作品/文章与图片上传：`POST /api/v1/uploads`、`POST /api/v1/works`、`POST /api/v1/posts`

## 4. 独立桌面 Web 端重构方向（后续阶段）

- 不直接拉伸移动端页面，独立建设 `web/`（建议桌面端顶部导航 + 左中右/双栏网格布局）。
- 聚焦大屏体验：高密度作品发现网格、键盘快捷键搜索、富文本/Markdown 长文发帖编辑器、大屏作品体验分栏与双栏私信工作台。
- 与原生 Android App 完全共享 `server/` 的 `/api/v1/*` 接口，无需重复开发后端逻辑。
