# 团队评审站 · 2026-12-02 最新前端版本同步

日期：2026-12-02。已将本地 `http://127.0.0.1:8792/app` 展示的最新前端版本（包含第二批 3D 图标/蓝龙氛围背景、首页对称顶栏、身份认证与发布画布重构、个人中心模块化卡片与圆形 3D 吉祥物空态）同步至团队评审站。

## 发布身份

- 前端源：`E:/opc项目/灵感星球-首页预览.html`（与 `ui/design/20261126-figma-current-ui/build/灵感星球-首页预览.html` 哈希一致），SHA-256 `9F56D65FBE42B884A888B4540E96D993468F679D40254525952B7811DB436791`。
- 干净多资源包：`ui/dist/planet/planet-web.zip`（归档副本 `ui/team-review-deploy/build/site-sync-20261202.zip`），78 个文件。
- 团队评审包：`ui/team-review-deploy/build/site-sync-20261202-review.zip`，79 个文件（含 `assets/a2197b7e3a384fb7a2d90736cd2f96e042a9c46dc13b9e24c07b65814a71650a.js` 弹窗评审适配）。
- 评审包 SHA-256：`ba6d7533783616177f14283d3118ac18c7bf6973cb495d7909c3952fdffcc212`。
- 旧线上入口 SHA-256：`1949754714108c2efe83724bee3fbf63379f1e43a5174e08c4e5fd66cd42ac6e`。
- 新线上入口 SHA-256：`e81aa6b4238927380da1f75f85acc608464d88dd9ad17d8f1868e5c050467ea3`。

## 远端状态与回退

- 团队入口：`https://121.41.207.73:17991/team/join?t=…`；前端入口：`https://121.41.207.73:17990/`。
- 发布快照：`/root/opc-review-ops/snapshots/sync-20261202-ba6d7533/`。
- 回退入口：`/root/opc-review-ops/snapshots/sync-20261202-ba6d7533/old-index.html`。
- 批注快照：`/root/opc-review-ops/snapshots/sync-20261202-ba6d7533/review-before.json`。发布前后均为 12 条，`review.json` SHA-256 保持 `3a10d65822170cacc22d9a9dbbdc4327cdd1279e05c06e81607374bb23ec1eab` 未变。
- 五项服务 `opc-review-network`、`opc-review-static`、`opc-review-harness`、`opc-review-gateway`、`ds-relay` 均为 `active`。

## 伴随修复

1. **多资源模式 CSS 背景路径修复**：`ui/src/planet.js` 通过 `new URL(src, document.baseURI).href` 解析 `--planet-bg-aura` 与 `--planet-bg-mine`，避免在独立 `assets/*.css` 中触发 `/assets/assets/*.webp` 404，并同步重建了根目录与 `8792` 预览构建。
2. **远端 IPv4 TLS 证书自动续签修复**：原短生命周期证书已于 `2026-11-30 23:59:58 GMT` 过期，因 `/etc/systemd/system/opc-review-cert-renew.service` 设置 `UMask=0077` 导致 `www` 用户运行的 nginx 读取 ACME HTTP-01 文件报 403。已备份原配置至 `/root/opc-review-ops/opc-review-cert-renew.service.bak-20261202`，改为 `UMask=0022` 后完成 `lego run` 续签并平滑 `reload opc-review-gateway`（证书目录保持 `0700`、密钥文件保持 `0600`，新有效期 `2026-12-02 06:01:29 GMT` 至 `2026-12-08 22:01:28 GMT`）。

## 验证记录

- 本地解包预检：390×844 移动端全标签页（首页/广场/论坛/我的）与发布弹窗无 JS 错误、无 4xx/5xx、视口内图片全部正常加载。
- 公网移动端实测（Pixel 7）：通过邀请链接进入引导页与 `https://121.41.207.73:17990/`，四个主导航页视口内图片全部加载完成（14 / 6 / 2 / 8 张），中央发布弹窗可正常打开/关闭，`data-team-review-modal` 与评审宿主存在，无 JS 错误或 4xx/5xx。
- 公网桌面端实测（1280×800）：点击底部中央发布按钮打开原生 `<dialog>` 时，`PAGE-HARNESS-ROOT` 自动从 `HTML` 迁移至 `DIALOG` 内，关闭后复位回 `HTML`；个人中心最新模块（「我的点赞」「我的收藏」「身份认证」「暂无」空态）确认上线，无 JS 错误或 4xx/5xx。

## 旧意见清空记录（2026-12-02 16:51）

- 按用户确认，已清空 12 条历史已处理意见。
- 清空前备份：`/root/opc-review-ops/snapshots/clear-review-20261202/review-before.json`（SHA-256 `3a10d65822170cacc22d9a9dbbdc4327cdd1279e05c06e81607374bb23ec1eab`）。
- 清空后状态：`/var/lib/opc-team-review/.page-harness/review.json` 为 `{"items":[],"approvals":[]}`（SHA-256 `958129b1295013561849f39b10959c427ae9d08efeccbc6bd3af8cd96c81110a`）；`team.json` 未变动（SHA-256 `03ec2865ed9d43ef8798013c231375677b2b0ab4a7d14c2fe1688dab2454c2dd`）。
- 服务与公网验收：停启 `opc-review-harness` 并重新拉起联动停止的 `opc-review-gateway` 后，五项服务均 `active`；公网访问确认页面加载正常、评审条零标记且磁盘 `review.json` 保持为空。
