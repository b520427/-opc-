# 聊天与分享独立验收

最终结论：28 个独立尺寸／场景组合通过。最终覆盖清单是 `correspondence-final.json`，每项引用真实运行日志。页面来自本地 `http://127.0.0.1:8791/`；主代理负责后续公网部署与复验。

最终受影响模块重建后的包 SHA-256：
`bffc7a444a6dfefb3f4ae13390958f4c6e2f005862a320ea439d1ca6402ce1c4`

## 尺寸与业务覆盖

| 尺寸 | 文字/表情 | 图片 | 作品卡 | 聊天滚动 | 站内分享 | 外部分享/深链 | 正常动画竞态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 320×425 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| 441×544 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| 588×693 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| 1366×880 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

- 文字：本机存储写入失败保留草稿，重试仅保存一次；表情插入，刷新恢复。
- 图片：真实文件选择器；两张可识别色块图片在压缩、发送和刷新后像素对应；非图片、坏 JPEG 和超过三张均拒绝；预览翻页、删除重选；关闭后保留未发送选择；存储失败后两图与附言一起保留，重试一次原子写入。
- 作品：我的作品空态／全部作品／搜索空态；公开作品卡和自己的作品卡；真实发布表单创建并上传封面；卡片打开详情、返回聊天、刷新保存；源作品移除后显示失效状态；本机作品只复制介绍，不产生虚假公开链接。
- 滚动：十条真实多行发送，消息区独立滚动；头尾固定；返回会话保留阅读位置；发送后滚至最新；300px 高度下输入和发送控件仍命中。
- 站内分享：联系人搜索、空态、确认留言、配额失败回滚、重试、查看会话、作品回跳、引用到论坛。
- 外部分享：系统分享取消安静返回；剪贴板拒绝时手动复制；清洁 URL 无邀请查询；隔离上下文打开公开作品并刷新；无效链接反馈；首页同页深链和实际退出登录→冷启动深链→登录两条路径，详情返回广场后 `aria-current` 与 `--dock-position=1` 一致。
- 微信演示：取消／失败／成功返回与重试。成功文案明确“演示成功，未实际发送”。失败提示在弹层滚动区域完整可见，背景滚动值不变。
- 正常动画：跨分享子页的旧延迟回调不会污染新面板；系统分享和复制延迟返回不会修改新面板；分享关闭归还原触发器；图片查看器关闭归还预览按钮；附件页关闭归还可见“更多发送方式”按钮。

## 证据与测试边界

脚本：`ui/team-review-deploy/qa/test_nov25_correspondence.py`。

执行完整矩阵：

```powershell
python ui/team-review-deploy/qa/test_nov25_correspondence.py http://127.0.0.1:8791/ --screens ui/previews/feedback-20261125-round3/correspondence
```

最终两个受影响回归命令：

```powershell
python ui/team-review-deploy/qa/test_nov25_correspondence.py http://127.0.0.1:8791/ --only share external --screens ui/previews/feedback-20261125-round3/correspondence
python ui/team-review-deploy/qa/test_nov25_correspondence.py http://127.0.0.1:8791/ --devices compact --only motion --screens ui/previews/feedback-20261125-round3/correspondence
```

日志：

- `correspondence-share-final.log`：最终分享／深链八项全部通过。
- `correspondence-motion-final.log`：最终小屏正常动画／错误可视性通过。
- `correspondence-motion.log`：四尺寸正常动画全部通过。
- `correspondence-large-desktop.log`：大手机／桌面十二项业务通过。
- `correspondence-attempt-1.log`：最初的小屏七项、手机前六项通过；随后自动化三次点击超过 320ms 导致测试未命中时间窗口，该测试现已使用可控延迟回调，原日志保留。
- `correspondence-selector-attempt.log`、`correspondence-login-fixture-attempt.log`：新增测试选择器与存储 fixture 的失败记录。前者已限定底栏，后者已移除 fixture，改用真实退出登录入口。

截图目录：`ui/previews/feedback-20261125-round3/correspondence/`。独立亲看了小屏图片选择、消息滚动、作品卡，以及修复后的微信失败状态。

配额、剪贴板、系统分享返回使用明确的测试替身；正常动画的第一条微信旧回调被单次控制延后，以消除自动化速度影响。其余页面操作通过实际控件完成。300px 视口调整仅验证缩小后的几何布局，不代表已在真实手机系统键盘上验收。

聊天仍是本机预览，不代表远端用户真实收到。微信演示未向微信发消息。所有评审数据库操作均为只读，没有新增／解决团队批注，没有更改评审昵称。

## 本轮实证修复

1. 图片／作品附件关闭后焦点曾留在隐藏按钮，现回到可见附件工具按钮。
2. 同页无效深链与浏览器历史事件竞争导致缺失错误提示，现同页保留当前路由并提示，冷启动回首页提示。
3. 正常动画中微信旧延迟回调可能关闭重入面板，现跨子页作业失效。
4. 小屏分享失败原因曾被 `.ps-content` 裁切，现只滚动弹层内容以完整显示，背景保持原位。
5. 首页同页深链及登录后返回详情的底栏位置同步，由主代理修复；新增业务回归已通过。
