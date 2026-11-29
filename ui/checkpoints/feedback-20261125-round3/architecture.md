# 聊天与分享实现审查

日期：2026-11-25。范围：本地源码和已有部署回执的只读审查；没有发送消息、修改批注、部署或改业务代码。公开产品参考由另一研究任务提供，本文不声称观察过外部 App。

## 结论

当前产品是本机工作区原型。图片消息、作品卡片、联系人选择、查看原图、打开对应作品可以真实落地到本机持久化流程；跨账户送达仍需要产品身份、消息和媒体服务端。现有服务器只提供前端和团队批注，不存在产品聊天 API。

四个主导航页头删改可以独立实施；聊天媒体与作品分享建议通过统一消息写入函数衔接，避免两份代码各自 push 数组和提示成功。

## 已确认源码关系

| 源码 | 现状 | 实施影响 |
| --- | --- | --- |
| `ui/src/app.js` | 全局 `works`、`people`、`threads`；`getA` 对未知用户退回林檬；内存 `routes`；`handleAction` 执行 `go('chat', id)` | 新发送入口必须先验证真实联系人，不能依赖 getA 回退 |
| `ui/src/planet-account.js` | 覆盖默认 inbox/chat；日期分组、认证盾、仅文字气泡、IME、多行输入 | 扩展为 text/image/work 消息；会话摘要也要按类型处理 |
| `ui/src/events.js` | message 分支直接 push、清草稿、saveWorkspace、render | 目前存储失败仍改变内存并丢草稿；必须接统一事务函数 |
| `ui/src/showcase.js` | `saveWorkspace()` 返回 boolean；将 own/threads 等整体写一个存储项；restoreWorkspace 粗略复制 threads | 要验证恢复消息结构，兼容旧 text 消息，过滤损坏数据 |
| `ui/src/studio.js` | `compressPhoto(file, signal)`，`validCover`，作品封面上传状态和保存回滚 | 可复用压缩，不另写一套；调用前检查文件类型与大小 |
| `ui/src/views.js` | go/back/render；表单文字草稿；路由栈与浏览器 marker；chat 每次 render 滚到底 | 没有作品 URL 深链；新的弹窗/图片查看/分享返回必须协调导航 |
| `ui/src/planet-reading.js` | 详情头部“引用到论坛”，介绍下收藏、点赞、复制简介、编辑 | 可增加真正“分享”入口；不能用复制简介冒充作品链接 |
| `ui/src/controls.js` | Clipboard API 与旧复制回退；失败提示；筛选 dialog 的关闭/焦点/拖动模式 | 可复用复制函数，必须捕获拒绝；不要复制任何邀请参数 |
| `ui/src/social.js` | 论坛图片压缩、最多三张、图片 route；账号只是本机会话 | 现有 photo route 只支持帖子/草稿，不能原样传聊天图片 |
| `ui/src/planet-compose.js` | 原生发布 dialog；焦点归还、手势关闭、背景点击、Escape | 分享/媒体 dialog 应同样保证返回闭环和评审工具可用 |
| `ui/src/planet-loader.js` | 单个全局任务；render() 会 cancel | 媒体任务必须持有 AbortSignal/序号，防止切页后误写另一会话 |
| `ui/tools/build.py` | 脚本拼接同一 IIFE；模块在 events.js 前加载 | 新模块需登记；初始化深链应在 restoreWorkspace 后、首 render 前 |

## 建议接口契约

消息兼容版本不必立即升级整个 workspace 版本；旧记录没有 kind/id 时按 text 读取。仅新发记录使用完整字段。

```js
// 保持 mine/time；不添加“已送达”“已读”等虚构服务器状态。
{
  id: 'msg-<random>',
  kind: 'text' | 'image' | 'work',
  mine: true,
  time: Date.now(),
  text: '可选文字',
  image: {data: '<validated jpeg data URL>', name: '文件名'}, // kind=image
  work: {
    id: '<work id>',
    title: '发送时标题',
    short: '发送时简介',
    author: '<known author id>',
    college: '学院',
    type: '类型',
    version: '1.0'
  } // kind=work
}
```

- 卡片用 work.id 解析当前作品并打开；可保留发送时标题等快照，以免历史记录随编辑改变含义。
- 封面优先通过 getP/work.art 解析现有资源。不要为每条卡片重复写入同一大张封面；需要本机作品移除后仍显示封面时，给出专用小缩略图预算。
- work.id 已不存在时，显示卡片快照并给“作品已不可用”，不进入 detail(undefined)。
- 图片消息必须只接受 `validCover` 验证通过的数据，文件名以 e() 转义。不要把任意 localStorage 字符串直接设为 src。
- 旧消息 `{mine,text,time?}` 保持原展示。未知 kind、无效图像、非数组 threads 不能使列表崩溃。

统一入口建议：

```js
appendLocalMessages(peerId, records) -> {ok, error}
messagePreview(record) -> '文字' | '[图片]' | '[作品] 标题'
openMessageImage(peerId, messageId)
workSharePayload(work) -> {mode, title, text, url, note}
```

appendLocalMessages 的事务约束：

1. peerId 必须属于 people，排除 me 与原型键；records 验证并生成稳定 id。
2. 保存原数组引用/内容，记录原键是否存在。
3. 新数组替换 threads[peerId] 后只调用一次 saveWorkspace。
4. false 时还原旧数组；原来没有此键就 delete。不得清文本/附件草稿，不得切页，不得展示成功。
5. true 后才清对应草稿、更新会话列表、定位新消息并提示本机保存。
6. 多张图片/附言/卡片同批提交时应全部保存或全部撤回，不能部分成功而 UI 显示全部成功。
7. 发送按钮必须防双击；异步图片处理中禁提交；重试不重复创建已成功记录。

## 图片处理和草稿

现有 compressPhoto：

- 使用 object URL 解码，finally 释放。
- 最长边 760px，不放大。
- 依次降低 JPEG 质量与尺寸；白底合成透明通道。
- 单张结果必须小于 420000 个字符串字符（validCover 上限）。
- 接收 AbortSignal，但不负责检查用户文件 MIME 和 8MB 上传限制。

新增消息照片建议最多三张，选择后先预览、可单张移除，再发送；说明“压缩图片”，不能宣称发送原图。高细节图必须做解码和颜色识别测试，不能仅检查 img 元素存在。旋转照片/透明 PNG 应目视确认方向及白底可接受。

附件草稿与 formDrafts 分开，以会话 ID 为键；routeKey 含 active，不能让同一联系人从首页/论坛打开产生相互串用的附件。切页中止正在解码的任务，已完成待发送内容是否保留要一致。建议同一会话内保留待发送附件与文字；刷新后未持久化附件不得假装仍在。

localStorage 采用整份工作区写入，三张图上限约 1.26MB 字符串，已有封面和帖子也占空间。必须测试 quota 失败并保留草稿。未来上线宜改媒体上传/对象存储与消息数据库，当前不要将图片传到批注接口。

## 作品分享与链接

### 站内卡片

在作品详情打开分享面板 → 最近会话/全部联系人 → 可选附言 → 明确确认 → 本机写入作品卡片 → 可进入会话或回原作品。取消不保存、不创建空会话。聊天工具栏“作品”可从“我的作品”选择，空态引导发布，返回不能丢原会话草稿。

必须标明这是本机预览；不能用“发送成功/对方已收到”或制造未读。图片和卡片都应用统一的 appendLocalMessages。

### 外部链接

代码中当前没有 location.hash/search 的作品解析；`history.pushState({spot:...}, '')` 仅管理返回 marker。

建议为预置作品引入稳定 `#work=<encoded-id>` 或 `?work=<encoded-id>`。只允许 catalog 中的公开预置 ID，从 getP 校验存在后进入 detail；无效 ID 显示明确不可用状态并能回广场。刷新、后退、登录恢复及直接链接都必须测试。不要让退出详情后 URL 仍暗示当前页面为旧作品。

实现可选策略：首次解析后把参数消费掉（保留安全路径，清理 URL，内存 route 保留详情），生成分享链接时重新显式构造目标。这样现有 marker 路由不必全面重写。若保留 URL，则必须和 popstate/back 同步，不能只加一个 hashchange 处理器。

对于本机发布作品：

- `work-...` 仅在当前浏览器存在，不能把 `#work=work-...` 当跨设备可用链接。
- 有 safeWorkUrl(p.url) 时可提供“分享体验地址/复制体验地址”，附标题，真实打开作者的 HTTPS 页面；它不是平台作品档案。
- 本机作品可发站内本机卡片；平台档案外链需以后接入作品服务端。
- 不推荐把整个作品、图像、用户信息塞到 URL 字符串，既无稳定持久性也暴露内容。

### 当前部署的额外限制

gateway.py 对 17990 的 location / 全部执行邀请 Cookie 校验。预置作品的“平台详情链接”也只对已加入团队的浏览器可访问。发到微信后未加入团队的浏览器不会直接看到作品。不得把 `team-invite.txt` 或 `?t=...` 传播进分享 URL。

外链构造从 `origin + pathname` 开始，再写 allowlisted work 参数；清除现有 search/hash/userinfo。file:// 本地预览不要输出 file URI 给手机。原生微信分享/JS SDK 的真实条件由公开资料研究任务确定，未接入前优先可验证的系统分享＋复制链接/地址，并将“取消”视为无操作。

## 交互与导航必须检查

- 图片预览关闭回到同一聊天、原滚动位置、输入内容不丢失；图片不是普通消息中的巨型无边界 img。
- 作品卡片点击进入正确作品，返回聊天应恢复上下文。
- 分享面板的联系人搜索/长昵称/无结果/未选联系人/取消都可操作；触摸目标不被评审顶栏覆盖。
- 每次 render 当前会强制聊天滚到底：只在初次进会话/本次发送且需看到新消息时贴底；打开或关闭预览不要无条件抢走用户读历史的位置。
- 发送后编辑器恢复焦点但不擅自弹出移动键盘；快捷键和中文组合输入保持。
- Escape、浏览器 Back、Android jianzBack 先关闭最上层图片/分享弹层，再退聊天。
- 原生 dialog 应用 showModal，关闭归还触发器；评审 host 必须继续进入最上层 dialog，工具栏不要被 inert。
- 减少动态效果设置下取消位移/弹跳；消息进入动画不重播所有历史；打开分享、选中、取消要有一致短反馈。

## 回归清单

1. 原有桌面/手机 shell、inputs、messages、profile、publish、legacy 保持通过。
2. shell 新增断言：四页左上角 h1 仅视觉隐藏、无品牌/功能说明；功能入口仍可点；320/441/588宽度无溢出、dock 矩形稳定。
3. text 保存成功、刷新保留；模拟 Storage.setItem 抛错后数组不变、草稿保留、不显示成功；重试只新增一条。
4. 图片：正常 JPEG/PNG/WebP，高细节压缩，损坏文件，超8MB，错误 MIME，超过数量；取消文件选择不清已有内容。
5. 解码中切会话/返回；不得将结果送到另一人；任务取消后按钮解除 disabled。
6. 图片预览、删除待发图、发送、刷新、列表摘要、点击已发图、关闭回原位置；颜色标识与实际图一致。
7. 作品：自己的新作品、预置公开作品都能站内卡片；附言、取消、重新选择、卡片点击/返回；失效 work.id 有可恢复状态。
8. 图片/卡片 batch quota 失败原子回滚；没有空会话和半批消息。
9. 深链：干净存储新上下文打开每个有效 catalog ID；无效/编码异常 ID；已有登录状态/退出状态；Back/刷新。
10. 本机作品不产生假平台外链；复制体验地址与数据一致；无URL时不给不可用外链动作。
11. 系统分享成功/取消/拒绝/不支持，Clipboard 成功/拒绝；不输出假微信成功，URL 无邀请参数。
12. 320×425、441×544、588×693、412×839、1366×880：编辑器/工具栏/选择弹层可见且中心命中；长标题/多行/长文件名。
13. 原批注只读验证与新弹层取点命中；不新增批注。

## QA 脚本现状提醒

审查时 `qa/test_modal_review.py --existing-marker` 仍会调用 start_note 并声称 Chinese input，不是纯“读已有记录”的分支。匿名评审身份下这可能失败。应改成真正只读或单独执行 --probe，报告时不能把未执行的具名输入列为 PASS。

现有 `qa/test_nov25_feedback.py` 有临时覆盖 Storage.prototype.setItem 的 quota 测试可复用；其 shell 仍要求旧标题名且检查第一 header 高度，改成视觉隐藏后应继续保留语义 heading 以减少测试退化。

## 部署边界

本次业务实现不需要改批注数据库、17991 的邀请逻辑或443的 ds-relay。构建后必须经 `package_review.py` 叠加评审适配，再用已有原子部署脚本；禁止用干净包覆盖。最后确认的 round2 入口 SHA 为 `51085fd38326622689a9183396a212bc3afc3eb40bfb9f1c6cf06d9810df73c3`，依据 `feedback-20261125-round2/release-receipt.json`，发布前还应远端复核。
