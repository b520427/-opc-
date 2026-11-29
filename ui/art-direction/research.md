# 灵感星球 · 移动端设计依据

2026 年 11 月 23 日。以下区分公开资料、当前源码观察与本项目的设计取舍。数值以浏览器 CSS 像素验收，生图画布单独使用 2160 × 3840。

| 场景 | 给本项目的设计取舍 | 依据 |
| --- | --- | --- |
| 找作品、看评价 | 广场优先显示分类、搜索、作品名与用途。点详情后，把「立即试用」与作者、版本放在一起。论坛文章可引用作品，引用卡直接打开同一作品。观猹的公开指南展示了分类、产品详情、试用入口、用户体验和社区讨论之间的关系。原创蓝紫小龙、底栏与校园语汇均沿用项目参考图。 | [观猹站内使用指南](https://watcha.cn/discuss/9559) |
| 点击、返回、输入 | 清晰可见的小图标使用独立点击区域。项目将导航、返回、筛选、发送与主要按钮设为至少 44 × 44 CSS px；相邻按钮的命中区域各自独立。Apple 的原生建议使用 44 × 44 pt，WCAG 2.2 AA 的 Web 目标尺寸基线为 24 × 24 CSS px，存在例外。底栏、键盘上方操作区按设备安全区留白。 | [Apple 设计要点](https://developer.apple.com/design/tips/) · [W3C 目标尺寸](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) · [WebKit 安全区](https://webkit.org/blog/7929/designing-websites-for-iphone-x/) |
| 字体与阅读 | `ui/tools/subset_type.py` 已为 Noto Sans SC 可变字重生成 `Jianz Interface` 子集。采用产品字体优先，个人昵称与未收录汉字接系统字体。建议作品名 18–20 px、650–720 字重；长文正文 16–17 px、400 字重、1.65–1.8 行高；表单标签 15–16 px；统计数字等宽，正文保持正常字距。新文案先核对字形覆盖。用中文长标题、连续英文链接、双行按钮和 200% 文字缩放验证换行。 | [Apple 排版](https://developer.apple.com/design/human-interface-guidelines/typography) · [W3C 文字缩放](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html) |
| 浅色底与渐变按钮 | 普通字号文字与背景至少 4.5∶1，大字至少 3∶1。按当前 `planet.css` 色值计算，`#93a0bc` 统计文字在白底为 2.63∶1，`#8996b2` 正文为 2.97∶1，白字在主按钮的两个渐变端点为 2.18∶1 和 3.52∶1。可先将次要正文试为 `#536785`（白底 5.76∶1）；按钮给白字留深蓝色承托面，将浅蓝高光移到边缘。最终以字下实际合成背景中对比最弱的位置复核。 | [W3C 文字对比度与计算方法](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) |

**小龙加载动作。** OpenAI 的 `hatch-pet` 逐项验收角色比例、材质、基线、剪裁和循环接缝。这里为一次吐火设计一条连续动作带。每轮生成三张候选，每张均为同一动作的完整序列。提示词固定相机、脚底锚点、头部尺度和光源，把八帧依次安排为待机、吸气、鼓腮、张嘴、吐出软质火苗、火苗收束、闭嘴、回到待机。每格预留相同右侧空间，特别检查白围领标记、眼皮、背鳍和火苗边缘。选择时把八帧实际循环播放，剔除脚底漂移、火焰串格和首尾跳动的候选。[OpenAI 精灵动画质检清单](https://github.com/openai/skills/blob/main/skills/.curated/hatch-pet/references/qa-rubric.md) · [动作帧与时序说明](https://github.com/openai/skills/blob/main/skills/.curated/hatch-pet/references/animation-rows.md)

**播放与验收。** 将入选八帧对齐到同宽的单行图集。以 96 CSS px 为单帧显示宽度，图集显示宽度为 768 px。`steps(8, end)` 配合从 `0` 至 `-768px` 的背景横移，约 1.2 秒一轮。真实异步工作开始后开启忙碌状态，短任务可以立即完成，遇到耗时操作才显示小龙。结束或失败即退出加载态，错误保留重试入口；过期请求不能清除后一个请求的状态。后台暂停播放，系统选择减少动态效果时保留静态首帧、同一条状态文本和正常操作。图形对读屏隐藏，只由状态区宣读一次。验收普通与减少动态两种环境，以及连续请求、失败、返回、缓存命中和无障碍焦点恢复。[CSS 阶跃缓动](https://www.w3.org/TR/css-easing-1/#step-easing-functions) · [W3C 减少动态效果](https://www.w3.org/WAI/WCAG22/Techniques/css/C39)

**已有实现可复用。** `ui/src/motion.js` 处理拖动、松手、取消与丢失指针捕获；`ui/src/views.js` 保留路由滚动位置并随 `visualViewport` 调整输入区；`ui/src/design.css` 已包含减少动态效果规则。检查 `ui/src/planet.css` 对 `.marker` 的隐藏与系统字体优先顺序，避免新皮肤丢失原底栏反馈或跨平台字体层级。390 × 844、430 × 932 看常见手机，320 × 568 检查边界；每页以真实按钮、文字与内容回归，在滚动到底和键盘打开时单独检查操作入口。
