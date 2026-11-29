# 2026-11-25 第三轮检查点

继承第二轮全部已上线修改，本轮新增四页无标题工具栏、图片/作品卡片聊天和作品分享。
公开研究与代理实施指令见 `IMPLEMENTATION.md`、`research-share.md`、`architecture.md`。
用户补充：当前是 Demo，微信需可测试的成功/取消/失败模拟返回，不等待正式 SDK 接入。

已确认：

- 四主导航页头已完成本地 320/441/588 宽度检查，见 `HEADERS.md`。
- 第三轮已原子发布；入口 `313f0341aaf1e69a03bed53ab20684952b1c64592ba453eff35fd273a2d8e0eb`。
- 发布前批注 SHA-256 `485fe7cb562ac4a729cf2d3e15205e9a8536ac5cfb80996e2f249b2980f694b7`，未改动批注。
- 五项服务均 active。443 的 ds-relay 不受本轮影响。
- 源码修改前备份在 `before/`。

本地已完成：

- 构建和部署包校验通过，旧业务桌面/手机共 12 组回归通过，记录在 `local-business-test.log`。
- 图片、作品卡片、分享首层与微信演示均已实现；320/441/588 宽度已看截图和实测。
- 现有批注的只读回归通过，记录在 `public-modal-readonly.log`，没有写入批注或修改昵称。
- `2026-11-25` 发布前 SSH 复查仍是上述第二轮入口和批注哈希，五项服务均 active。

独立验收发现并已修复：

- 同标签页 hash 导航先触发 popstate，旧返回处理抢先清空作品 hash。已改为先处理作品深链并去重后续 hashchange。
- 微信演示的延迟回调跨步骤后仍可影响新面板。分享模块已增加步骤失效令牌，正常动效竞态回归已通过。
- 关闭附件面板后原触发器已隐藏。现在检查触发器可见性，必要时回到聊天附件按钮。
- 未登录时打开深链、同页切换到作品深链，底栏选中状态没有同步。登录和深链入口均改为同步实际 active。
- 320×425 分享失败反馈被内容区裁切。现仅滚动面板内容区，使成功/失败反馈进入可视区域。

进行中：

- 新 correspondence 全流程、正常动效竞态 7×4 共 28 组已通过；最后分享反馈和导航修正 8 组针对性复测通过。详见 `CORRESPONDENCE-QA.md`。
- 最新评审 ZIP SHA-256 `bffc7a444a6dfefb3f4ae13390958f4c6e2f005862a320ea439d1ca6402ce1c4` 已发布，见 `release-receipt.json`。
- 54 个文件核验后只替换入口，没有重启服务；回退入口 `/root/opc-review-ops/snapshots/feedback-20261125-r3-bffc7a44/old-index.html`。
- 公网新旧业务、五尺寸工具栏避让与新弹窗评审只读验收正在运行。
- 弹窗使用固定内容容器，阶段切换保留评审工具 host。
- 私信和自己发布的作品仍在本机存储；多人共享的是评审意见。微信演示不能当实际外发。

公网第三轮补验：

- 旧业务 12 组、原五尺寸工具栏检查、新弹窗只读评审 52 阶段均通过。
- 新业务 compact works 发现真实遮挡：旧批注 #2 数字圆点覆盖中间发布按钮；不能算新业务全通过。
- 同时确认移动端 body 外边距塌陷，产生额外 64px 整页滚动。已将评审留白改为 body 内边距。
- 浏览态隐藏数字标记，意见列表/意见弹层显示，取点态优先隐藏。没有更改批注数据。
- 修复后隔离浏览器替换 adapter：五尺寸发布中心、意见开关、页面滚动边界检查通过；compact/phone 两组完整作品卡片路径通过。
- 对应备份 `before-review-clearance/`，QA 记录 `review-adapter-fix.log`、`adapter-work-cards.log`。原失败记录保留为 `public-correspondence.log`、`review-before-fix.log`。
- 待发修复包 `site-feedback-20261125-r3-reviewfix.zip`，SHA-256 `7173a5b73fbf31043d8e26ab1cc403d0e5ce811dd64df4f724c4ebc62adfcad2`。

最终状态：第三轮及评审层修复均已上线，公网验收收尾完成。

- 当前入口 SHA-256 `8391e917ba9ea78cf4b29b8b0ad805b33129f6d1b95adecaa2013754f489d994`。
- 最终回执 `release-reviewfix-receipt.json`；当前版本回退入口 `/root/opc-review-ops/snapshots/feedback-20261125-r3-reviewfix-7173a5b7/old-index.html`。回退到本轮之前使用首次第三轮回执内的旧入口；两者都不覆盖批注数据。
- 新业务四尺寸 × 七场景共 28 项覆盖通过；旧业务 12 组、评审新弹窗 52 阶段、五尺寸发布与滚动避让、旧批注 #3 只读复验通过。
- 第一批新业务测试发生一次浏览器 TargetClosedError，剩余 large-phone/desktop 独立重跑通过；旧批注脚本曾有一次移动端点击超时，诊断版及原版独立复跑通过。原始日志保留，两个异常原因未确定，未通过延长等待、偏移点击或改变产品代码掩盖。
- `public-final-state.json`：批注仍 12 条、SHA-256 与本轮前完全相同，五项服务 active；未重启服务。
- 机器可读结果 `public-final-qa.json`；人工摘要 `FINAL-QA.md`；用户路径 `DEMO-TESTING.md`。
- 仍未验证真实手机软键盘和真实微信外发；聊天/自有作品为本机 Demo 数据。

下一步：用户刷新现有公网标签，按测试说明试用；后续修改应基于当前入口哈希并保留评审适配。
