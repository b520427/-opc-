# 灵感星球移动交互修订依据

2026 年 11 月 23 日。三项诊断分别检查输入、栏目切换和创作入口。以下几何数据使用 CSS 像素，来自 Chrome 视口。官方文档用于确定交互原则，尺寸、触发距离、品牌配色和资源选稿由本项目决定。

## 搜索作品

**诊断。** 438 × 533 视口打开搜索时，输入框的直角蓝边叠在胶囊外环之内。原字号为 14px，提交按钮高 40px。输入“石迹”并回车可找到 1 件作品，但焦点落到 `BODY`。有文字时按 Esc 会直接退回首页。[修订前实拍](../../previews/planet-search/before-438.png)

**官方原则。** IBM Carbon 将放大镜、输入区和有内容时出现的清空按钮分开定义。占位文字简短说明可搜索的对象，Enter 提交，Esc 清空。清空按钮也支持键盘操作。[IBM Carbon · Search，Anatomy / Behaviors](https://carbondesignsystem.com/components/search/usage/)

**本项目选择。** 让整个输入区共用一个圆角焦点轮廓；有输入时才显示可聚焦的清空按钮。使用 16px 输入文字，清空与提交的触控高度至少 44px。按 Enter 提交后仍可从原光标位置继续编辑；中文候选期间先交由输入法处理。清空关键词保留已选筛选条件，取消筛选保留未提交草稿。专项测试以 Chrome 的原生 IME 接口模拟预编辑和确认，覆盖 320、360、390、438、480px 五种宽度；实际手机输入法候选窗另需真机验证。[搜索回归与截图](../../previews/planet-search/search.json)

## 切换栏目时的定位

**诊断。** 438 × 533 视口从“我的”依次切换作品、点赞、收藏、足迹，旧版栏目栏的上缘依次位于 349.02、77、101、101px，宽度从 383.59 变为 405.59px。论坛从社区切到私信再到互动，上缘也从 73 变为 117.11、80px。用户原来点按的位置因此变成其他内容。

**官方原则。** Apple HIG 将底部标签栏用于切换顶层目的地，并强调各区域各自保留导航状态。W3C APG 的 Tabs 指选项与其内容面板的关联，也描述水平标签间的方向键交互。这里的底部四个目的地、页面内栏目和搜索条件分别承担导航、内容切换、筛选三种职责。[Apple HIG · Tab bars](https://developer.apple.com/design/human-interface-guidelines/tab-bars) · [W3C APG · Tabs](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/)

**本项目选择。** 同组栏目共享标题区高度和栏宽，列表长短只改变下面的内容。列表吸顶后再切到短列表，补足保持当前上缘所需的高度；横向滚动的分类保留原偏移。只在真实阅读手势中播放底栏收起动画，回到目的地时恢复其正常位置。局部验收以切换前后栏目左、上、宽、高分别相差不超过 1px 为准。修订后上述个人页四栏上缘均为 349.02px，论坛三栏均为 73px；深滚切换长、短、长列表时吸顶栏均为 0px。四种测试视口及逐项坐标见报告。[导航几何实测](../../previews/planet-release/regression/dock-stability.json)

## 中央加号与发布选择

**诊断。** 旧版源码把加号直接绑定到作品发布页，按钮还显示“发布”文字。同一入口没有写文章的选择。这一条来自修订前的事件绑定。[历史源码](../../checkpoints/mobile-polish-r3/src/events.js)

**官方原则。** Apple HIG 建议在用户主动发起某个操作后，用操作表列出相关选项，标题简短，说明按需提供，并尽量让所有选项一次可见。W3C APG 建议模态对话框打开时把焦点移入，Tab 和 Shift+Tab 在内部循环，Esc 关闭，取消后焦点通常归还触发控件。[Apple HIG · Action sheets](https://developer.apple.com/design/human-interface-guidelines/action-sheets) · [W3C APG · Dialog (Modal)](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)

**本项目选择。** 保留底栏中央圆形加号，给它可读的按钮名称。点击后在原页上显示“发布”面板，两个平级入口分别进入“发布作品”和“写文章”。使用发布菜单候选 2 的布局，两枚透明图标来自另行生成的双图标原画候选 2。关闭按钮、遮罩和返回操作只关闭面板，焦点回到加号。Chrome 的 438 × 533 触控测试中，下拉 36px 时面板移动约 29.26px 并回弹，底页内容位置稳定；下拉 80px 可关闭。在 320 × 360 减少动态效果设置下，测试中回弹位移为 0。以上数值是本项目的手感与验收记录。[独立图标选稿](compose-icons-v1/selection.md) · [弹层回归脚本](../../tools/verify_planet_compose.py)
