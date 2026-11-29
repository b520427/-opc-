# 最新集成版 · 只读独立复核

日期：2026-11-28。复核对象：`ui/previews/ux-flow-20261128/integration/灵感星球-首页预览.html`。

SHA256：`CD98E77FBD9C73508AEE04F4C07DB1BA6940D61DBE8D419902BED05ADA0E8E44`。

结论：本次定向复核未发现需要阻止部署的新缺陷。没有修改产品源码、重新生成构建、变更服务或操作用户现有右侧浏览器。最终服务是否与该集成哈希一致，仍由主审部署后核对。

## 实际复核

- 新建隔离 Chrome context、减弱动效。320/390 两种宽度检查设置、密码、搜索输入、搜索结果、作品详情、评价，共12个视图。
- 上述视图 `main.scrollWidth <= main.clientWidth + 1px`，未发现横向溢出。设置、结果和评价页没有占位的展示型吉祥物；评价标题可见，返回命中区为44×44px。
- 视觉查看设置、320px搜索结果及评价截图：任务页已采用安静背景、紧凑导航、明确输入区域与主操作，没有发现新重叠或标题丢失。
- 集成版评价页浏览器后退/前进在两种宽度通过。其他20项导航、筛选、结果条件/滚动、草稿、资料guard和作品深链已在上一轮回归通过；本次不重复扩测。

## iframe 最终可访问判断

三种真实 iframe 加载均显示首页，且可以点击广场→搜索输入，0 pageerror：

1. 临时 loopback HTTP wrapper，同源加载最新集成版 `/app`。
2. 同一集成版使用 `sandbox="allow-scripts allow-forms allow-popups allow-modals"`，未授予 `allow-same-origin`，仍能显示并进入搜索。
3. 临时父页跨端口嵌入当前 `http://127.0.0.1:8792/app`，真实页面加载和搜索入口可达。

8792本次读取为HTTP200且无X-Frame-Options/CSP限制头，但以上结论依据实际iframe运行，不只依据响应头。第3项只证明当前服务嵌入可达，不证明当前服务已更新至目标构建哈希。

## 产物

- 只读脚本：`ui/tools/review_ux_integration_readonly_20261128.py`
- 原始观测与构建哈希：`ui/previews/ux-flow-20261128/final-readonly/observations.json`
- 12份页面截图及3份iframe截图：同目录PNG。
- 历史详细回归：`ui/checkpoints/ux-flow-20261128/NAVIGATION-CHECKPOINT.md`。

测试首轮曾因iframe内两个同名搜索入口导致严格选择器冲突；限定到`main [data-act=global-search]`后完整重跑退出码0，不是产品点击异常。没有将失败尝试列为通过。

限制：本轮不重复主审创作联合验收，不提交业务表单；未宣称真实手机软键盘、Android硬件返回、长列表性能或跨刷新完整导航任务恢复已经验收。带sandbox的iframe只核查显示与导航，未将受限origin下的持久存储能力判作通过。
