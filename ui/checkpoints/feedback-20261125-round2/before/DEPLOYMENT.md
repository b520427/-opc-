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

前端版本和批注数据分开维护。发布新版本前，将站点包及 SHA-256 存到 `/root/opc-review-ops/snapshots/` 的独立版本目录，并对评审状态另做私有快照。预解压到全新的目录，检查入口、资源、文件权限后再切换静态服务的工作目录并重启评审静态服务；检查依赖它的 `opc-review-harness` 与 `opc-review-gateway` 也已启动，最后用实际邀请回归。

回退前端时可使用 `snapshots/first-public/site.zip` 依同样方式切换。保留当前 `.page-harness`，以免覆盖上线后的批注。首发快照可用于恢复评审数据，但应先备份现状，只有明确要恢复旧数据才替换。前端更新若改动组件结构，应手动核对旧批注的定位。

## 2026-11-24 · 弹窗取点修复

团队评审专用的 `ops/modal-review.js` 在原生弹窗打开期间，将原来的评审工具栏放到当前弹窗内的浏览器顶层，关闭后放回原处。在窄屏上，工具栏位于弹窗上方，避免盖住筛选和发布按钮。适配依赖浏览器支持 Popover API；验收浏览器为 Chromium（桌面和模拟 Pixel 7）。普通前端的原生弹窗及应用资源不变。

后续发布应使用 `python ui/team-review-deploy/ops/package_review.py <前端ZIP> <新评审ZIP>` 从干净的前端包生成评审包，避免覆盖这项修复。线上为 `build/site-modal-review.zip`，SHA-256 `46df639f6070a0c28504334a10ef4fdca65d23cf959e02044715f3bf483461d1`。部署时只新增带哈希的脚本、原子替换入口；没有修改邀请或批注数据库。服务器上本次版本文件在 `/root/opc-review-ops/snapshots/modal-14022d01/`；对应完整归档为 `/root/opc-review-ops/site-modal-14022d01.zip`。

公网验证：筛选弹窗展开时桌面与触摸均能打开意见、点中「地球科学学院」、输入中文；取点不会选中筛选项，原批注 `b672778b0069` 刷新以及换一个评审者后仍可在同一弹窗读回。首页及广场的筛选、发布菜单的「写文章」、关闭弹窗后工具栏复位均已复验。设置 `REVIEW_URL` 后，用 `qa/test_modal_review.py --existing-marker b672778b0069` 复验此条记录，不新增意见；`--probe` 只检查按钮命中。
