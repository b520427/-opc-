# 私信列表和会话页检查点

本目录的 `planet-account.js`、`planet-account.css` 是改动前的完整副本。当前实现位于 `ui/src/` 下的同名文件，复核结果保存在 `ui/previews/private-messages-20261125/verification.json`，四张手机视口实拍位于同目录。HTML 仅在系统临时目录构建。

## 设计依据

抖音开放平台[《互动经营工作台》](https://developer.open-douyin.com/docs/resource/zh-CN/mini-app/open-capacity/operation/operating-workbench) 的“高效主动私信”用户路径包含实际的移动端业务场景。观察到列表使用圆头像、昵称和单行摘要，同时显示消息时间和未读标记。[查看列表原图](https://p9-arcosite.byteimg.com/tos-cn-i-goo7wpa0wc/dcb6af4f7de64887834b526c4060ccf4~tplv-goo7wpa0wc-quality:q75.image)

会话图中，经营账号的昵称右侧紧邻认证图形，消息之间有时间提示。这是一个经营账号的公开样例。校园版使用自有蓝盾，认证角色取自校园演示资料，自己的待审申请不产生认证标记。[查看会话原图](https://p9-arcosite.byteimg.com/tos-cn-i-goo7wpa0wc/5f1f67e49bce480e8bf34a3c983dc5ce~tplv-goo7wpa0wc-quality:q75.image)

已逐一对照项目的 `ui/art-direction/rendered/inbox-v2` 和 `chat-v2` 各三张原图以及对应选稿记录，两组均为 2 号。页面沿用校园字体、头像配色与本地输入框，列表和会话复用同一认证标记。

## 验收范围

Chrome 本地隔离预览覆盖首页和论坛入口、开会话消除未读、发送时间与实际毫秒记录一致、跨刷新保留、缺失或无效时间的历史消息、昨天和跨年分组。通过了 320、390、430 像素宽度和 21 条长对话的检查。320 × 425 输入框聚焦时，页面滚动量为 0，发送栏底边为 416 像素，记录区停在最后一条。本地发送测试均在隔离的浏览器上下文进行。

## 修改后的 SHA-256

- `planet-account.js` 8f01c7d64a9c62e1d11f5c3c5c12856c3e00d51fc4bffbca6424a24b26a51a30
- `planet-account.css` 092e3c2846c9595c478637f6104a5a842e2292976a02ffaf3a28b0c1c8f49e21
