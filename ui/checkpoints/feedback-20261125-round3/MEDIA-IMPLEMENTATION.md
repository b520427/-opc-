# 聊天媒体实现与局部验收

2026-11-25。主代理负责构建、全局路由集成和部署。本子任务没有部署服务器。

## 参考核对

已通过 view_image 亲自查看本轮 `references/douyin-share-flow.png`、`douyin-chat-card.png`。采用独立聊天输入区、附件与表情图标、预览后确认、嵌入作品卡片。没有引入示例图的在线、已送达或通话状态。动效为本站设计，不据截图推断官方时长。

## 修改

- `ui/src/planet-account.js`：inbox 类型摘要、text/image/work 消息渲染；附件、表情、作品入口；简短演示会话说明。
- `ui/src/planet-message-media.js`：统一事务写入、旧消息清洗、图片选择/压缩/预览/批量保存、表情插入、作品搜索与确认、全屏图片画廊、键盘与触摸翻页。
- `ui/src/planet-message-media.css`：工具区、作品卡片、发送面板、全屏图片、响应式、减弱动态效果。
- 修改前备份位于 `before/planet-account.js`、`before/planet-account.css`。account.css 本轮没有改动，新增样式独立在 media.css。

## 对外接口

- `appendChatMessages(peer, entries)` → boolean。失败回滚 threads；`lastError` 为具体失败提示；成功才请求聊天滚到底。
- `chatWorkSnapshot(p)` → id/title/short/type/authorName/art/coverData。
- `chatMessagePreview(msg)` → 文字、[图片]、[作品] 标题。
- `sanitizeChatMessages()` → 过滤未知联系人、无效形状与无效图片；兼容没有 kind/time 的历史文本。
- `planetMessages.dismiss()`、`isOpen()`、`collapseTools()`。

原生 dialog 使用固定 `.mm-content` 容器更新自己的内容，保留由评审适配器插入的第三方节点。

## 已实际验证

1. Node 语法检查 account.js/media.js 通过。
2. 隔离 VM 执行真实媒体 helper：配额失败恢复原数组引用且不请求滚到底；图像加附言同批成功；无效联系人拒绝；损坏消息过滤；历史记录不补造时间。
3. Chromium 触摸模拟 320×425、441×544：进入私信→附件→选择文件→图片预览→保存→作品列表→确认→保存，全流程无 pageerror。
4. 320×425、441×544、588×693：图片面板发送/关闭/删除按钮中心实际命中；尺寸均至少44px；聊天与已发作品卡无横向溢出。
5. 亲自打开稳定态截图检查 composer、图片选择、作品确认、已发卡片；初期抓到过入场动画中间帧，后续 `animations="disabled"` 截图为稳定态，文件名带 `-settled`。

证据：

- `ui/previews/feedback-20261125-round3/media/320-chat.png`
- `ui/previews/feedback-20261125-round3/media/441-tools.png`
- `ui/previews/feedback-20261125-round3/media/320-images-settled.png`
- `ui/previews/feedback-20261125-round3/media/441-works.png`
- `ui/previews/feedback-20261125-round3/media/320-work-confirm.png`
- `ui/previews/feedback-20261125-round3/media/320-card-settled.png`
- `ui/previews/feedback-20261125-round3/media/588-card-settled.png`
- `ui/previews/feedback-20261125-round3/media/geometry.json`

## 仍需主流程确认

独立业务 QA、带评审工具栏的公网回归、真实手机软键盘尚不由上述截图证明。消息与媒体是本机 Demo 保存，没有跨用户送达服务；不能据此声称对方收到。
