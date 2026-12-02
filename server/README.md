# 灵感星球 · 后端 API 服务 (`server/`)

统一为**原生 Android App**、**运营管理后台 (`admin/`)** 以及后续**独立桌面 Web 端**提供 RESTful JSON 接口、认证鉴权、媒体上传与持久化数据存储。

## 快速启动

在仓库根目录 `E:\opc项目` 下执行：

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' server/run.py
```

默认监听 `http://127.0.0.1:8000`：

- 运营管理后台：`http://127.0.0.1:8000/admin`
- 交互式 OpenAPI 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/api/v1/health`

可通过环境变量调整配置：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PLANET_HOST` | `127.0.0.1` | 服务监听地址 |
| `PLANET_PORT` | `8000` | 服务监听端口 |
| `PLANET_DATA_DIR` | `server/data` | SQLite 数据库与 `.jwt_secret` 存放目录（已加入 `.gitignore`） |
| `PLANET_DB_PATH` | `server/data/planet.db` | SQLite 数据库文件路径 |
| `PLANET_UPLOAD_DIR` | `server/uploads` | 上传图片存储目录（已加入 `.gitignore`） |
| `PLANET_JWT_SECRET` | 自动生成 | HS256 JWT 签名密钥 |

## 初始演示账号

首次启动时 `server/seed.py` 会自动读取 `ui/src/authors.json` 与 `ui/src/catalog.json` 生成初始数据（幂等，仅在空库执行）：

- 平台管理员：`admin` / `admin123456`（可登录 `/admin` 后台）
- 学生创作者（小满）：`xiaoman` / `student123`

## 核心接口分组

- **认证与个人中心 (`/api/v1/auth/*`, `/api/v1/me*`)**：注册、登录、登出失效（`token_version`）、改密、个人资料、`/me/overview` 统计看板、`/me/shelf/{works|articles|liked|saved|recent}`。
- **首页与作品 (`/api/v1/home/feed`, `/api/v1/works*`)**：首页聚合流（公告、热议、推荐/最新/排行）、作品 CRUD、点赞/收藏/试用足迹、评分与复测反馈、热搜词、导师备选清单。
- **社区、私信与认证 (`/api/v1/posts*`, `/api/v1/messages*`, `/api/v1/certifications*`)**：发帖与互动、两级嵌套评论及评论点赞、私信会话与已读同步、学生基础认证（无蓝标）与高校/企业官方蓝标认证申请、举报与平台意见。
- **安全上传 (`/api/v1/uploads`)**：PNG/JPG/WEBP/GIF 魔数校验与 5MB 大小限制。
- **后台管理 (`/api/v1/admin/*`)**：严格要求 `role == "admin"`，覆盖总览看板、作品审核与精选提名、认证审批、帖子治理、用户权限与禁言封禁、首页公告 CRUD、举报联动下架、意见回复与不可变审计日志。

## 运行自动化测试

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' server/tests/test_api.py -v
```
