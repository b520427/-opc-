# 灵感星球 · 团队评审

2026-11-24 首次上线。团队日常使用管理员转发的 HTTPS 邀请：保存昵称，进入前端，选「取点」后点击组件写意见；在「意见」里查看、回复和标记解决。邀请可以转发，只发给参与本项目的人。站点用于前端评审，批注不会自动修改代码。

## 上线版本和服务

- `121.41.207.73:17990` 提供评审前端，`121.41.207.73:17991` 提供团队加入、批注和实时连接。两个入口都校验邀请会话；只提供 IP 和端口无法加入。
- 前端目录 `/opt/opc-team-review/site`；腾讯 `page-harness@0.1.14`，不启用代码代理。原有 `ds-relay` 使用 443，本次未改变其配置。
- 首发站点包 `build/site.zip`，SHA-256 `dbc16aa885a5cc85001e2b8fb0d336ef909d676ef00420e6623fe19f1fa647f1`。远端首发归档 `/root/opc-review-ops/snapshots/first-public/site.zip`，同一哈希。
- 批注与身份保存在 `/var/lib/opc-team-review/.page-harness`；批注文件为 `review.json`。该目录和首发快照只供运维，不能作为静态资源发布。首次部署已生成状态快照，未配置自动历史备份。
- 通过已配置的 `ssh aliyun` 管理；用 `cat /root/opc-review-ops/team-invite.txt` 领取团队链接。不要把邀请提交到 Git。
- `systemctl is-active opc-review-network opc-review-static opc-review-harness opc-review-gateway ds-relay` 检查运行状态。`systemctl list-timers opc-review-cert-renew.timer` 查看续签检查。首次签发的 IP 证书已通过公网客户端正常校验；定时器每天检查两次。续签依赖 80 端口的 ACME 验证目录；勿移动它。

## 上线验收

- 公网 Chromium 两个独立会话（桌面、模拟 Pixel 7）：分别加入并设置评审身份；鼠标和触摸切换前端信息流；桌面点选首页标题创建留言；手机实时读取、回复并解决；桌面刷新确认回复和解决状态。运行编号 `261124-090201-51e3d1`。
- 从实际分发的 `/team/join` 链接用新的手机模拟会话验证：跳至中文引导、填写昵称、保存后刷新、进入首页切换内容、点选组件并打开可编辑的意见框。
- 空会话访问前端、控制面板、批注状态和 WebSocket 均被拒绝；错误邀请不发放通行 Cookie。
- 首次快照后重启批注服务，从新的公网浏览器会话在「意见」中打开上面的原留言，确认原回复及已解决状态保留。
- 再验收时通过环境变量传入邀请：`qa/test_team_invite.py` 用 `REVIEW_TEAM_URL`（实际引导链接）；`qa/test_team_review.py` 用 `REVIEW_URL`（相同邀请参数，路径换为 `/__ph/join`）。不要把链接或 Cookie 打进日志。

## 更新和回退

前端版本和批注数据分开维护。先用 `ops/package_review.py` 给干净前端 ZIP 加入评审适配，再上传到 `/root/opc-review-ops/`。通过 `ops/deploy_frontend.py` 提供 ZIP SHA-256、当前线上入口 SHA-256 和发布标签执行原子部署。脚本核对路径、内容哈希及当前版本，保存旧入口和批注私有快照，写入新的不可变资源，最后原子替换 `index.html`。保留旧资源，不重启服务；若当前入口被其他人更新则拒绝覆盖。发布后用实际邀请验证业务和评审工具。

每次发布回执的 `rollback_entry` 指向该次更新前的入口。回退时先核对当前版本，再把旧入口通过同目录临时文件原子替换至站点 `index.html`；旧资源仍在，因此无需回退批注数据或重启服务。保留当前 `.page-harness`，以免覆盖上线后的批注。只有明确要恢复旧批注数据时才使用评审快照。前端更新若改动组件结构，应核对旧批注的定位。

## 2026-11-24 · 弹窗取点修复

团队评审专用的 `ops/modal-review.js` 在原生弹窗打开期间，将原来的评审工具栏放到当前弹窗内的浏览器顶层，关闭后放回原处。在窄屏上，工具栏位于弹窗上方，避免盖住筛选和发布按钮。适配依赖浏览器支持 Popover API；验收浏览器为 Chromium（桌面和模拟 Pixel 7）。普通前端的原生弹窗及应用资源不变。

后续发布应使用 `python ui/team-review-deploy/ops/package_review.py <前端ZIP> <新评审ZIP>` 从干净的前端包生成评审包，避免覆盖这项修复。该次版本为 `build/site-modal-review.zip`，SHA-256 `46df639f6070a0c28504334a10ef4fdca65d23cf959e02044715f3bf483461d1`。部署时只新增带哈希的脚本、原子替换入口；没有修改邀请或批注数据库。服务器上该次版本文件在 `/root/opc-review-ops/snapshots/modal-14022d01/`；对应完整归档为 `/root/opc-review-ops/site-modal-14022d01.zip`。

公网验证：筛选弹窗展开时桌面与触摸均能打开意见、点中「地球科学学院」、输入中文；取点不会选中筛选项，原批注 `b672778b0069` 刷新以及换一个评审者后仍可在同一弹窗读回。首页及广场的筛选、发布菜单的「写文章」、关闭弹窗后工具栏复位均已复验。设置 `REVIEW_URL` 后，用 `qa/test_modal_review.py --existing-marker b672778b0069` 复验此条记录，不新增意见；`--probe` 只检查按钮命中。

## 2026-11-25 · 四页顶部、聊天与分享第三轮

当前版本包 `build/site-feedback-20261125-r3-reviewfix.zip`，SHA-256 `7173a5b73fbf31043d8e26ab1cc403d0e5ce811dd64df4f724c4ebc62adfcad2`；线上入口 SHA-256 `8391e917ba9ea78cf4b29b8b0ad805b33129f6d1b95adecaa2013754f489d994`。54 个文件验证后原子替换入口，没有重启服务。回执在 `ui/checkpoints/feedback-20261125-round3/release-reviewfix-receipt.json`。

四个主导航页移除重复可见标题与图标。聊天支持文字、表情、图片及作品卡片；作品分享支持本机会话、系统分享、复制及微信演示的成功/取消/失败返回。私信和自有作品仍为浏览器本机数据，微信演示不会实际外发。

评审适配新增两项修复：浏览态隐藏旧数字标记，仅在意见列表/意见弹层中显示，取点态优先隐藏；移动端将顶部评审留白放到 body 内边距，防止外边距塌陷产生额外 64px 整页滚动。产品弹窗切换步骤时保留同一个评审宿主。

公网覆盖 28 个新业务场景、12 组旧业务、52 个新弹窗评审阶段、5 种尺寸避让与旧批注只读复验。两次测试异常（浏览器关闭、单次移动点击超时）原始日志已保留，独立重跑通过，原因未确定。详见 `ui/checkpoints/feedback-20261125-round3/FINAL-QA.md`。最终批注文件仍有 12 条，哈希 `485fe7cb562ac4a729cf2d3e15205e9a8536ac5cfb80996e2f249b2980f694b7` 与改动前一致，五项服务 active。

当前修复版的回退入口为 `/root/opc-review-ops/snapshots/feedback-20261125-r3-reviewfix-7173a5b7/old-index.html`，对应第三轮业务版。若要退回第三轮之前，使用 `/root/opc-review-ops/snapshots/feedback-20261125-r3-bffc7a44/old-index.html`。两种回退都只替换前端入口，保留所有评审批注和旧资源。

## 2026-11-29 · 中央发布按钮与平滑隆起同步

当前版本包 `build/site-dock-20261129-review.zip`，SHA-256 `29d260a6f697b56208115735998e6d7e2ddcd5a3409a9b6dd02f3c8b8b8b95f2`；线上入口 SHA-256 `1949754714108c2efe83724bee3fbf63379f1e43a5174e08c4e5fd66cd42ac6e`。远端发布目录 `/root/opc-review-ops/snapshots/dock-20261129-29d260a6/`，回退入口为该目录下 `old-index.html`。

发布共校验 54 个文件，原子替换入口，没有重启服务。旧入口为第三轮 `8391e917ba9ea78cf4b29b8b0ad805b33129f6d1b95adecaa2013754f489d994`，评审数据保持 12 条。公网移动端和桌面端分别通过邀请进入、首页、中央发布弹窗、广场跳转、评审批注工具和弹窗内批注宿主迁移验收。

## 2026-12-02 · 最新前端版本同步（3D 图标、认证与个人中心改版）

当前版本包 `build/site-sync-20261202-review.zip`，SHA-256 `ba6d7533783616177f14283d3118ac18c7bf6973cb495d7909c3952fdffcc212`；线上入口 SHA-256 `e81aa6b4238927380da1f75f85acc608464d88dd9ad17d8f1868e5c050467ea3`。远端发布目录 `/root/opc-review-ops/snapshots/sync-20261202-ba6d7533/`，回退入口为该目录下 `old-index.html`。

发布共校验 79 个文件，原子替换入口，未重启评审或静态服务。旧入口为 `1949754714108c2efe83724bee3fbf63379f1e43a5174e08c4e5fd66cd42ac6e`，评审数据保持 12 条（`review.json` SHA-256 `3a10d65822170cacc22d9a9dbbdc4327cdd1279e05c06e81607374bb23ec1eab` 未变）。

同步过程中一并修复两处问题：（1）`ui/src/planet.js` 在设置 `--planet-bg-aura` 与 `--planet-bg-mine` 时改用 `new URL(src, document.baseURI).href`，修复多资源拆分后外部 `assets/*.css` 将相对路径解析成 `/assets/assets/*.webp` 404 的问题；（2）远端 `opc-review-cert-renew.service` 原 `UMask=0077` 导致 `www` 用户的 nginx 无法读取 ACME HTTP-01 校验文件返回 403，已改为 `UMask=0022`（备份在 `/root/opc-review-ops/opc-review-cert-renew.service.bak-20261202`）并完成证书续签与 `opc-review-gateway` 平滑重载（证书有效期 `2026-12-02 06:01:29 GMT` 至 `2026-12-08 22:01:28 GMT`，私钥权限维持 `0600`）。公网移动端与桌面端均已通过邀请进入、全标签页图片加载、个人中心新布局、发布弹窗与弹窗内评审宿主迁移验收。

同日按团队确认清空旧版 12 条已处理意见：先将原 `review.json`（SHA-256 `3a10d65822170cacc22d9a9dbbdc4327cdd1279e05c06e81607374bb23ec1eab`）备份至 `/root/opc-review-ops/snapshots/clear-review-20261202/review-before.json`，停止 `opc-review-harness` 后原子写入 `{"items":[],"approvals":[]}`（SHA-256 `958129b1295013561849f39b10959c427ae9d08efeccbc6bd3af8cd96c81110a`，保持 `opc-review:opc-review` `0600`），未改动 `team.json`；随后拉起 `opc-review-harness` 与联动停止的 `opc-review-gateway`，五项服务均恢复 `active`，公网会话复核意见数为 0。
