# 标准技巧重生成与 UI 调整 · 总检查点

更新：2026-11-29。**状态：素材和局部实现已完成；底栏发生外部并行写入，尚未完成整合验收。本任务不再覆盖产品源码或发布运行页，待明确唯一写入方。**

## 当前用户要求

使用已更新的 `ai-icon-generation` Skill 重新生成并调整当前 UI，特别是输入框、图标、分类、字体和交互细节。最新已确认功能继续保留，不能把生成图中的虚构功能当需求。

## 已交付

- 规格：`ui/design/20261128-icon-standard/BRIEF.md`。
- 图册：`ui/design/20261128-icon-standard/index.html`。
- 审查：`ui/design/20261128-icon-standard/REVIEW.md`。
- 提示词：同目录 `prompts/`，3 份首版、2 份定向修正版。
- 生成：`output/imagegen/20261128-icon-standard/`。5 次直连请求、4 张有效 1440×3120 PNG、1 次 `upstream_text_reply` 无图；完整 SHA 与结论在 `manifest.json`，旧图不覆盖。
- 修改前真实服务截图：`verification/visual-before/`，390/320 共 22 张，0 pageerror、无横溢。

## 已落源码、已独立验证

### 控件与文本修正

`events.js` 的 IME Escape guard、`planet-type-r7.css` 现有中文补集、`ux-search.css` 排序 44×44px、`planet-account.css` 帮助文字对比度 4.895:1。证据：`verification/ui-controls/controls-report.json`，12 项通过。该报告绑定独立构建 SHA `7d7b84ce9858c53ed9b4c672fcc6286ac2fc008740c512277e855e2dc955ec74`。

### 四组局部视觉

`planet-community.js/css`：发布类型/学院标签与必填说明分层、46px/12px 选择器，论坛 18px/1.8 图标和 44px 浅蓝写作按钮。

`planet-account.css`：私信任务底色/白卡、个人空态轻图标/44px/12px 无重阴影主操作。证据：`verification/visual-after/visual-verification.json`、16 张截图，320/390 无溢出、0 pageerror；焦点、键盘和按下几何检查通过。绑定构建 SHA `769d0209d4ac2f4ca33f22fc5eecae95d5fa78a364ef493af1ce213f61c93142`。

`planet-reading.js`：搜索改“历史搜索／试试这些”，建议去掉重复放大镜，提示改为“作品名、作者或一句需求”。文字已在源码；没有完成最终联合浏览器回归。

## 未完成与冲突

首页轻标签、讨论卡装饰减法、搜索单层焦点和分类延续提示尚未实施。一次组合视觉补丁失败后核实没有写入，不能算完成。

底栏曾由本任务实现 24px/1.8 同族 SVG 和 160ms 透明度反馈；随后来源未确认的并行任务持续修改 `planet-dock.js`、`planet-dock.css`、`planet-insets-r7.css`、`events.js` 和 `planet-compose.js`。曾出现 56px 按钮/64px 导航栏/29px 加号及发布文字重叠 9px。后续文件又变化：最新只读观察中 `planet-dock.js` 回到原始哈希，`events.js` 的“发布”文字已被移除。不能把早期实现或通过项算作当前版本通过。

底栏证据：`verification/dock-visual/CONFLICT-CHECKPOINT.md`、`dock-report.json`、`parallel-snapshot/`。原始测试为 24 通过、8 失败，只绑定它记录的测试构建。冲突后没有再重建或重跑覆盖这些证据，恢复补丁未应用且已移除。

## 最近只读文件记录

以下仅是 2026-11-29 最后一次只读观察，不保证并行任务之后不再改写：

| 文件 | SHA-256 |
| --- | --- |
| events.js | `10380264B28ECB7D51B92A7894895A36C29BA8E57B487C74A8BC837FF2F4A878` |
| planet-reading.js | `2E5A23C2295259D138A5D58E9E1983F2A11F4AB6F17F297EE344615116F04D0D` |
| planet-dock.js | `49D31C5BC2E701FFC236941996CA5E617733553BFD8DC8EE1E83BEF58AABEB64` |
| planet-dock.css | `E9AD3E87968211E2882B7CE4F6ADE236B5A1C45F6A02B7EC7789CF80659FCC76` |
| planet-insets-r7.css | `03D8A31391B764EEAE7658DCB5436958B330A73635023BA0AB86FECEED822F6B` |
| planet-community.js | `AF5138E919451FEE38C48BDAE29796E7BE5674CFBB5B6272D86191B393282CE0` |
| planet-community.css | `39621365F7B7B4C89C1DC01B72C52BF29E7A28031F68BE832E93F49F5224FB9E` |
| planet-account.css | `02846AE10061DD03A30E1CCE5CF2540A50FE826B8D16B1E22BF32754655FB26A` |

当前观察到的 `events.js`、`planet-reading.js`、`planet-community.js`、`planet-dock.js` 均通过 `node --check`。语法通过不等于运行和视觉通过。

## 安全恢复与继续

项目无 Git；修改前备份位于 `before/src/` 和 `before-visual/src/`，不要整目录覆盖后续改动。本任务没有构建根目录/运行服务的最终整合版，没有清理用户数据。

继续时先协调另一处 UI 写入，明确底栏方向和唯一写入方；只读比较当前文件与快照，再按差异合并。随后在新证据目录构建、重测搜索/返回/草稿/底栏/表单、实际复拍，最后核对运行服务响应哈希。不要沿用旧报告宣称当前服务已通过。

边界：字库补集外汉字仍使用系统字体；IME 为合成事件检查；真实手机键盘、硬件返回、进程回收、屏幕阅读器和正式联网业务未测。
