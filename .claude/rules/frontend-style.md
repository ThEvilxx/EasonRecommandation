---
description: 前端 HTML/CSS/JS 编码规范
globs: templates/**/*.html,static/css/**/*.css,static/js/**/*.js
alwaysApply: false
---

# 前端编码规范

## 技术边界
- 原生 JavaScript，无 React/Vue/jQuery
- 无构建工具 (webpack/vite/npm)
- 外部库通过 CDN 引入
- 字体: Noto Sans SC (Google Fonts)

## HTML 模板
- 所有页面继承 base.html: {% extends 'base.html' %}
- 页面内容放在命名 block: title / content / extra_js
- 静态资源用 {% static '...' %}
- CSRF token 在 JS 中通过 getCookie('csrftoken') 读取

## CSS 设计系统
- 主色: 紫色渐变 #4a1a6b -> #6b3fa0
- 强调色: #ff6b6b
- 面板: 毛玻璃 backdrop-filter: blur(10px) + 半透明背景
- 圆角: 面板 16px, 卡片 12px, 按钮 8px
- Chat Widget 样式独立在 chat-widget.css
- 禁用 !important (改选择器优先级)
- @media (max-width: 768px) 放在各区块末尾

## JavaScript
### 已有全局函数
- getCookie(name) — 读取 CSRF token
- authFetch(url, options) — 带 CSRF 的 fetch, 自动处理 401
- showToast(message) — 浮动提示
- openModal(song) / closeModal() — 歌曲详情模态框
- window.authReady — 认证就绪 Promise

### 约定
- 每页面一个 JS 文件: app.js / game.js / stats.js / chat-widget.js
- DOM 操作用原生 API
- 异步用 async/await, 错误用 try/catch + showToast()
- 不修改 staticfiles/ 下的文件 (build 产物)
