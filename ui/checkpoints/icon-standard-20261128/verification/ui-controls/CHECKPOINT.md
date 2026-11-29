# 输入与分类控件定向修正

日期：2026-11-28。范围：4 处源码修正，隔离构建与浏览器验证；未修改 build.py、dist、运行中服务或已有审查报告。

## 源码与备份

修改前原文件位于 `../../before/src/`，保留原文件名与目录结构。

- `ui/src/events.js:108`：全局按键导航忽略 `isComposing` 与 `keyCode === 229`，组合输入中的 Escape 不退出编辑页。
- `ui/src/planet-type-r7.css:4`：在主界面字体与系统字体之间接入已存在的 `Jianz Interface Text` 补集。
- `ui/src/ux-search.css:47`：排序与筛选控件补充 `min-width:44px`，与 44px 最小高度配套。
- `ui/src/planet-account.css:172`：资料帮助和计数字色从 `#778392` 调整为 `#5f6f80`。

已完整参考 `E:/AI-Data/dot-codex/skills/ai-icon-generation/SKILL.md`。本轮无需制作图标素材，保留项目已有 SVG 体系。

## 复跑

```powershell
python E:/opc项目/ui/checkpoints/icon-standard-20261128/verification/ui-controls/audit_controls.py
```

脚本在本目录 `build/` 生成独立 HTML，使用全新 Chrome context 运行，没有向现有服务提交业务内容。输出 `controls-report.json` 与 4 张截图。测试构建 SHA-256：`7d7b84ce9858c53ed9b4c672fcc6286ac2fc008740c512277e855e2dc955ec74`。

## 已验证结果

12 项检查全部通过，浏览器无 pageerror：

- `isComposing:true` 的 Escape 与 `keyCode:229` 的 Escape 均保留 `newpost`，普通 Escape 仍返回 `forum`。
- “校园乡冬冰亿”真实字体为 `Jianz Interface` 2 字形 + `Jianz Interface Text` 4 字形，无系统字体回退。
- 资料帮助文本在实测 `#f8f9fb` 背景上的对比度为 **4.895:1**，原值为 3.660:1。
- 320、390、473px 三个宽度下，3 个搜索排序按钮均为 **44×44px**，根页面没有横向溢出。
- 已目视查看 `search-results-320.png`，排序与筛选行保持完整。

## 边界

IME 验证为浏览器合成组合事件回归，不等同于真实手机输入法全量测试。

字体接入仅复用已有补集；“校园碳酸氢钠”中，主族提供 2 字形，Microsoft YaHei 提供 4 字形。现有两个字体范围外的汉字仍会回退。完整汉字覆盖需要单独扩充字体资产，本轮未扩展。
