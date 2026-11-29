# 手机交互复核 · 2026-11-23

本轮沿用上传的首页母版、已选小龙双参考和第一轮已审的逐页三选一稿。修改的是内容占位、真实按钮和滚动逻辑。稿件和每页提示词见 `gallery/index.html`。

| 成熟产品的组件或做法 | 本次如何用，以及如何判断有效 |
| --- | --- |
| Android Material 的 [HideViewOnScrollBehavior](https://developer.android.com/reference/com/google/android/material/behavior/HideViewOnScrollBehavior) | 只让首页、广场、论坛的底栏随阅读收起。向回拖一点、停顿后重新轻划都可唤回。通过手势与真实滚动共同判断意图；导航须让出实际高度，最后一条内容不能落在透明点击层下。 |
| IBM Carbon 的 [productive motion、standard easing](https://carbondesignsystem.com/elements/motion/overview/) | 普通控件把结果立即呈现出来，动效只负责解释变化。首页分段选择保留真实按钮，在蓝色选中块经过文字时切换字色；连续点三个选项从正在显示的位置接续。平级导航淡入，详情进入与返回有相反方向。 |
| X 的 [时间线帖子、图片和回复](https://help.x.com/en/using-x/types-of-posts) | 论坛把作者、正文、媒体、引用、回复各归一层。去掉每帖的重复卡片边框；缩小视觉间隔，同时保留指尖操作面积。这里借鉴内容结构，不把 X 或微博的原生尺寸当成测试数据。 |
| 观猹的[产品发现与社区使用指南](https://watcha.cn/discuss/9559) | 保留从讨论中的作品引用返回同一件作品、从详情继续试用的路径。封面负责展示作品，分类和简介各有自己的排版位置；沿用本项目的字标和小龙。 |
| Google [Web 动画性能指南](https://web.dev/articles/animations-guide)，W3C [减少动态 C39](https://www.w3.org/WAI/WCAG22/Techniques/css/C39) | 尽量只在小范围做按压反馈和透明度过渡。减少动态时仍要即时看到选中态，页面与操作不能等待动画完成；滑动取消不能留下按下样式。底栏因需要还出布局高度，另测内容区大小。 |

诊断记录：旧版三种宽度的首页「热门」压住封面 1,069 平方 CSS 像素；390 宽论坛首帖高 271 像素，帖间相隔 11 像素；390×844 的三个主信息流向下滚动后，导航仍占 80 像素。以上是修改前的浏览器测量。栏目过渡 215 毫秒、平级切换 140 毫秒、按压取消距离等都是本项目实现值，不是引用规范的统一要求。
