# 团队评审站 · 中央发布按钮版本同步

日期：2026-11-29。已将通过最终验收的中央发布按钮/平滑隆起版本同步到团队评审站。

## 发布身份

- 前端源：`E:/opc项目/灵感星球-首页预览.html`，SHA-256 `89FDE3751419C33B235006D6CC153A13D8C977FEFC85E1ACE8B6C72944E6BAEB`。
- 干净多资源包：`ui/dist/planet/planet-web.zip`，53 个文件。
- 团队评审包：`ui/team-review-deploy/build/site-dock-20261129-review.zip`，54 个文件。
- 评审包 SHA-256：`29d260a6f697b56208115735998e6d7e2ddcd5a3409a9b6dd02f3c8b8b8b95f2`。
- 旧线上入口 SHA-256：`8391e917ba9ea78cf4b29b8b0ad805b33129f6d1b95adecaa2013754f489d994`。
- 新线上入口 SHA-256：`1949754714108c2efe83724bee3fbf63379f1e43a5174e08c4e5fd66cd42ac6e`。

## 远端状态

- 团队入口：`https://121.41.207.73:17991/team/join?t=…`；前端入口：`https://121.41.207.73:17990/`。
- 发布快照：`/root/opc-review-ops/snapshots/dock-20261129-29d260a6/`。
- 回退入口：`/root/opc-review-ops/snapshots/dock-20261129-29d260a6/old-index.html`。
- 发布前后评审均 12 条，目录 `review-before.json` 保留发布前私有快照。
- 未重启 `opc-review-network`、`opc-review-static`、`opc-review-harness`、`opc-review-gateway`、`ds-relay`；发布后均 active。

## 验证记录

- 本地解包评审 ZIP 后，320×685、390×844、473×685、1018×685 四视口通过中央按钮、四个原按钮、导航、滚动和布局检查。
- 公网真实邀请新会话移动端通过：进入团队评审、进入前端、首页无搜索框、左边星球与右边笑脸保持原样、56px 中央按钮打开/关闭发布菜单、广场跳转、评审批注工具可见，无页面错误、资源失败或 4xx/5xx。
- 公网独立桌面会话通过：原生发布弹窗打开时，评审宿主迁移到当前 dialog 内，关闭后恢复，证明 `data-team-review-modal` 适配未丢失。
- 本地右侧预览 `http://127.0.0.1:8792/app` 已恢复运行，仍指向相同单页版本。

## 打包兼容

底栏平滑轮廓使用仅约一行长度的 `data:image/svg+xml` CSS 背景。`ui/tools/package_planet_web.py` 已允许该静态矢量格式留在外部 CSS 中；WebP 与 WOFF2 仍必须拆为哈希命名的不可变资源。团队评审 ZIP 继续由 `ops/package_review.py` 在原包上增加弹窗评审适配。
