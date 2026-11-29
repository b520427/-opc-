# Figma 当前 UI 可编辑导入检查点

日期：2026-11-26。项目源码不作改版。

## 目标与目的文件

- 将当前网页 UI 转为 Figma 原生设计图层，而非上传整页截图。
- 文件：OPC · UI 改版参考板
- fileKey：`eDp4gFV7M1omz0mf0M9ewU`
- URL：`https://www.figma.com/design/eDp4gFV7M1omz0mf0M9ewU`
- session：`df2bc6cd-8345-4913-8ea7-e150a2afdda6`
- prompt：`39d39774-dc78-4d99-9dbe-a1edfd09024a`
- capture：`c4803277-a9de-4de3-802d-a5db938c2b5a`

## 已确认

- 通过 `build.build(output_dir)` 生成最新源码独立副本，不覆盖根目录预览与 dist。
- 本目录的 `serve_import.py` 仅监听 `127.0.0.1:8792`。
- `import.html` / `import.js` 准备 20 个真实应用页面及状态，保持原 SVG、文本和图片。
- 已修复静态审查发现的根 CSS 变量、vw 内外边距、搜索未聚焦状态问题。
- 原导入脚本备份为 `import.before-fidelity-fix.js`。

## 阻塞与未验收

- Figma get_metadata 返回 Starter MCP 调用额度耗尽；不能宣称已经读回图层。
- whoami 确认当前账号所属团队 Starter、View seat、admin role。
- 官方 capture 任务仍为 pending；pending 不代表已捕获或已导入。
- 上一轮 Computer Use 因无法校验浏览器当前 URL 而停止；没有绕过该限制。
- 20 个状态尚未经浏览器运行验证；导入脚本加载成功也不等于 Figma 导入成功。
- Figma 文字字体映射、图标路径、页面截图对照、组件化及原型连线尚未验收。

## 恢复

1. 用户在正常浏览器打开本地导入地址（附官方 capture 参数）。
2. 页面先运行实际应用状态，仅在 20/20 就绪时加载官方 capture 脚本。
3. 读取 `/report` 或 `runtime-report.json` 检查各状态与错误。
4. 对同一 captureId 轮询，只有 `completed` 才表示服务器完成导入。
5. 记录返回的 Figma 页面/节点 ID；随后核验 TEXT、VECTOR、FRAME 等原生层。
6. 吉祥物和封面保留位图；网页状态集不自动成为可点击原型。
