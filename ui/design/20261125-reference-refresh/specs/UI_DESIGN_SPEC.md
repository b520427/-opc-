# OPC 项目 UI 全面改版规范 · 2026-11-26

## 📋 核心设计对比

### 搜索输入框（P0 高优）
- 圆角：现在中等，应改为完全圆形 50%
- 文字提示：过长且AI味，需缩短到"搜索产品、用户..."
- 焦点态：现在蓝色填充，应改为蓝色边框 + 阴影
- 字体：应用系统默认中文体 -apple-system, BlinkMacSystemFont
- 转换：现在生硬，应加 transition: all 0.3s ease

### 分类按钮（P0 高优）
- 颜色对比度：现在偏浅，蓝色应为 #1890FF，白字高对比
- 圆角：应为 20-24px 胶囊形
- 间距：gap 应为 16px，不要拥挤
- Hover 态：应加 shadow + 微缩放
- 下拉菜单：样式需调整，圆角 + shadow

### 字体系统（P0 高优）
- 中文字体族：-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC"
- 标题字重：应为 600-700
- 正文行高：应为 1.5-1.6
- 字号层级：标题 18-20px，正文 14px，辅助 12px
- 颜色对比度：主文字 #1a1a1a，次文字 #666，弱文字 #999

### 图标（P1 中优）
- 风格：现在四方形 AI 味，应改为圆润拟物化
- 大小规范：24px 标准，导航 32px，大操作 48px
- 颜色：蓝 #1890FF，绿 #52C41A，灰 #999
- Hover 效果：应加 opacity: 0.8 + shadow

### 按钮/CTA（P1 中优）
- 主按钮：蓝色 + 圆角 24px，加 hover shadow + active scale
- 副按钮：白底 + 蓝字 + 蓝边，调整 hover 状态
- 禁用态：灰色 50% 透明，cursor: not-allowed
- 过渡：所有状态都应加 transition: all 0.3s

### 卡片容器（P1 中优）
- 圆角：现在 8-12px，应为 16-20px 统一
- Shadow：应为 0 2px 8px rgba(0,0,0,0.1) 柔和
- Padding：应为 16-20px，不要紧凑
- 边框：移除不必要的灰色边框，靠 shadow 分离

### 颜色系统（P2 低优）
- 主蓝：#1890FF（按钮、链接、active）
- 成功：#52C41A（tag、成功）
- 警告：#FAAD14（警告、提示）
- 错误：#FF4D4F（错误、危险）
- 背景：#F5F5F5（页面背景）

### 交互动效（P2 低优）
- 按钮点击：100ms scale(0.98) + 100ms 恢复
- 输入框焦点：200ms 边框色 + shadow 渐变
- 下拉打开：200ms 淡入 + 300ms slide
- 页面转场：300ms 淡出 + 300ms 淡入

## 🎯 改版行动

### 第一阶段（代码改动）
1. SearchBox.jsx - 搜索框样式
2. CategoryTabs.jsx - 分类按钮
3. 全局 CSS - 字体系统 + 颜色
4. Button.jsx - 按钮主题
5. Card.jsx - 卡片样式

### 第二阶段（生图素材）
- 搜索吉祥物变体 (3-5 个)
- 发现页背景 (3-5 个)
- Banner 配图 (2-3 个)

### 第三阶段（验收）
- 视觉对比截图
- 交互演示
- 响应式测试
- 无障碍检查

## 📐 设计系统数值

### 圆角（Radius）
- xs: 4px | sm: 8px | md: 12px | lg: 16px | xl: 20px | full: 50%

### 间距（Spacing）
- xs: 4px | sm: 8px | md: 12px | lg: 16px | xl: 20px | 2xl: 24px | 3xl: 32px

### 字号（Font Size）
- xs: 12px | sm: 14px | base: 16px | lg: 18px | xl: 20px | 2xl: 24px

### 阴影（Shadow）
- sm: 0 1px 2px rgba(0,0,0,0.05)
- md: 0 2px 8px rgba(0,0,0,0.1)
- lg: 0 4px 12px rgba(0,0,0,0.15)

### 过渡（Transition）
- fast: 100ms ease | base: 300ms ease | slow: 500ms ease
