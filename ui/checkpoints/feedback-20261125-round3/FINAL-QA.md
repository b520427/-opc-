# 第三轮最终公网验收 · 2026-11-25

已发布至 `https://121.41.207.73:17990/`。刷新已经获得评审访问权限的浏览器即可测试。微信演示路径见 `DEMO-TESTING.md`。

## 已交付

- 首页、广场、论坛、我的四个主导航页移除左上角重复图标、页名和描述，重排搜索、通知及个人设置入口；保留不可见的语义标题。
- 聊天支持文字、表情、图片预览与发送、作品卡片、独立消息滚动、返回保持位置、失败保留待发送内容。
- 分享支持联系人搜索、附言确认、本机会话、系统分享、复制/手动复制、论坛引用；微信 Demo 可测试好友/朋友圈、成功/取消/失败与重试。
- 修复旧批注数字标记遮挡中间发布按钮、评审留白引起整页多滚动 64px。新附件、分享与图片预览弹窗可继续取点和查看意见。

## 验证结果

| 范围 | 结果 | 证据 |
| --- | --- | --- |
| 新业务 | 320×425、441×544、588×693、1366×880，七场景共 28 项覆盖通过 | `public-correspondence-final.log` + `public-correspondence-completion.log` |
| 原业务 | 桌面/手机各六组，共 12 组通过 | `public-business-final.log` |
| 新弹窗评审 | 四尺寸各 13 阶段，共 52 阶段通过；无批注写入 | `public-review-final.log` |
| 评审与业务避让 | 五尺寸，包含发布按钮中心命中、意见开关恢复、顶部留白及整页滚动边界 | `public-clearance-final.log` |
| 旧批注 | #3 原文字、作者、引用和 selector；刷新后、两个匿名会话、筛选/发布弹窗取点通过 | `public-existing-review-isolated.log` |
| 外部状态 | 12 条批注哈希未变，五项服务 active | `public-final-state.json` |

机器可读汇总：`public-final-qa.json`。公网截图在 `ui/previews/feedback-20261125-round3/public-correspondence-final/`、`public-correspondence-completion/`、`public-business-final/`、`public-review-final/`。

新业务是分批覆盖通过，不是一轮不间断全通过：第一批在大屏手机图片阶段发生浏览器关闭，原始 `TargetClosedError` 记录保留，随后大屏手机和桌面全场景重跑通过。旧批注验收也曾发生一次移动端意见按钮点击超时，诊断版和原版单独复验均通过，未改成偏移点击或增加固定等待。两次测试异常原因仍未确定。

## 部署与回退

- 评审包 SHA-256：`7173a5b73fbf31043d8e26ab1cc403d0e5ce811dd64df4f724c4ebc62adfcad2`。
- 当前入口 SHA-256：`8391e917ba9ea78cf4b29b8b0ad805b33129f6d1b95adecaa2013754f489d994`。
- 回执：`release-reviewfix-receipt.json`。前端 54 个文件核验，无服务重启。
- 当前版本回退入口：`/root/opc-review-ops/snapshots/feedback-20261125-r3-reviewfix-7173a5b7/old-index.html`。
- 第三轮之前入口：`/root/opc-review-ops/snapshots/feedback-20261125-r3-bffc7a44/old-index.html`。
- 批注哈希：`485fe7cb562ac4a729cf2d3e15205e9a8536ac5cfb80996e2f249b2980f694b7`，与改动前相同。

## 参考与边界

公开参考记录在 `research-share.md`，代理实施指令在 `IMPLEMENTATION.md`，聊天结构在 `architecture.md`。不把静态参考图当作原厂动效的实测依据。

聊天和自有作品是当前浏览器、当前站点的本机数据；团队批注才是共享数据。微信入口模拟返回，不启动微信或发送消息。系统分享和剪贴板失败分支使用明确的测试替身，不能据此宣称实际设备外发成功。300px 高度和移动视口验收不等于真实手机软键盘验收。

本机没有 Git 仓库，本轮使用源码备份、版本 ZIP 和服务器入口快照记录与回退，没有 Git 提交。
