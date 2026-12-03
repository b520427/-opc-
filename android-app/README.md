# 灵感星球 · 纯原生 Android 客户端 (`android-app`)

面向校园创作者的 **100% 纯原生 Kotlin + Jetpack Compose Android App**（严格零 `WebView` 套壳），直接对接 `server/` v2.0 统一后端 API (`/api/v1/*`)，在视觉、色彩、3D 吉祥物资产与交互细节上完整对齐冻结版 App 规范，同时不修改 `ui/` 与 `灵感星球-首页预览.html`。

## 技术栈与约束

- **语言与 UI**：Kotlin `2.1.0` + Jetpack Compose (`compose-bom:2024.10.01`) + Material 3
- **架构**：单 Activity + `StateFlow` / `AndroidViewModel` + 独立二级页面返回栈（保活广场搜索与筛选状态）
- **网络与序列化**：OkHttp `4.12.0`（Bearer JWT 注入 + Multipart 图片上传 + 内存 `LruCache` 远端图片加载）+ Gson `2.11.0` + Kotlin Coroutines `1.9.0`
- **本地持久化**：`SharedPreferences` 封装 `SessionStore`（登录令牌、后端服务地址、搜索历史、发布作品与发帖本地草稿自动保存）
- **原生美术资产**：从 `ui/assets/` 无损复制 43 项 WebP 资产至 `app/src/main/res/drawable-nodpi/`（3D 小龙吉祥物姿态、3D 功能图标、公告主视觉、作品封面与头像）
- **SDK 与包信息**：`applicationId = com.inspirationplanet.app`、`minSdk = 24`、`compileSdk / targetSdk = 34`

## 功能模块一览

| 模块 | 对应源码 | 对接后端接口 |
| --- | --- | --- |
| 首页（推荐/最新/排行、5s 公告轮播、动态火苗 3s 热议条、双列作品卡） | `ui/screens/HomeScreen.kt` | `GET /api/v1/home/feed` |
| 广场与独立搜索（热门词、本地历史、分类/排序/学院多维筛选） | `ui/screens/PlazaScreen.kt` | `GET /api/v1/works`、`GET /api/v1/search/hot` |
| 作品详情（去冗余输入输出样例、外部浏览器体验跳转、点赞/收藏/评分/复测反馈/举报） | `ui/screens/WorkDetailScreen.kt` | `GET /api/v1/works/{id}`、`POST /api/v1/works/{id}/{like\|save\|trial\|reviews\|feedback}` |
| 论坛（社区/私信/互动三栏、关联作品卡、点赞/收藏/分享） | `ui/screens/ForumScreen.kt` | `GET /api/v1/posts`、`POST /api/v1/posts/{id}/{like\|save}` |
| 帖子详情（两级嵌套评论、@回复目标、评论点赞与举报） | `ui/screens/PostDetailScreen.kt` | `GET /api/v1/posts/{id}`、`POST /api/v1/posts/{id}/comments`、`POST /api/v1/comments/{id}/like` |
| 私信聊天（极简蓝标 + 学校顶栏、消息气泡、相册发图） | `ui/screens/ChatScreen.kt` | `GET /api/v1/messages/threads/{peer_id}`、`POST /api/v1/messages/threads/{peer_id}`、`POST /api/v1/uploads` |
| 个人中心（小龙伴侣卡、3D 快捷入口、点赞/收藏/足迹货架、3D 吉祥物空状态） | `ui/screens/MineScreen.kt` | `GET /api/v1/me/overview`、`GET /api/v1/me/shelf/{kind}` |
| 发布作品与发帖讨论（相册上传封面/配图、草稿自动保存与恢复） | `ui/screens/PublishScreens.kt` | `POST /api/v1/uploads`、`POST /api/v1/works`、`POST /api/v1/posts` |
| 分级身份认证（学生基础认证无蓝标解锁发布 / 高校与企业官方蓝标认证） | `ui/screens/SubScreens.kt` | `GET /api/v1/certifications/me`、`POST /api/v1/certifications` |
| 登录/注册与服务地址切换（含演示账号一键填充与连接检测） | `ui/screens/AuthScreen.kt` | `POST /api/v1/auth/{login\|register\|logout}`、`GET /api/v1/health` |

## 本地构建与测试

1. 启动后端 API 服务（仓库根目录）：
   ```powershell
   & 'C:/Program Files/AutoClaw/resources/python/python.exe' server/run.py
   ```
2. 编译 Debug APK 并运行单元测试（含真后端接口联调验证）：
   ```powershell
   cd E:\opc项目\android-app
   $env:JAVA_HOME = 'E:\Java'
   $env:ANDROID_HOME = 'E:\android-sdk'
   .\gradlew.bat testDebugUnitTest assembleDebug
   ```
3. 输出产物：`android-app/app/build/outputs/apk/debug/app-debug.apk`

## 真机 / 模拟器联调说明

- **Android 模拟器（AVD）**：默认后端地址已预设为 `http://10.0.2.2:8000`（直通宿主机 `127.0.0.1:8000`）。
- **USB 真机调试**：推荐先执行端口反向代理，再在 App 登录页/设置页点击「服务地址」切换为 `http://127.0.0.1:8000`：
  ```powershell
  adb reverse tcp:8000 tcp:8000
  adb install -r app\build\outputs\apk\debug\app-debug.apk
  ```
- **同局域网真机**：将后端监听在局域网地址或反代端口，在 App 内将后端地址改为 `http://<宿主机局域网IP>:8000`。
- **默认测试账号**：学生端 `xiaoman` / `student123`（已完成学生基础认证，可直接测试发布与互动）。
