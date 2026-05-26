# CLAUDE.md

## 行为准则

以下准则偏向谨慎，对于简单任务可灵活判断。

### 1. Think Before Coding

**不假设、不隐藏困惑、暴露权衡。**

实现之前：
- 有多个理解方式时，列出来而非默默选择
- 有更简单的方案时，指出来
- 不清楚时，停下来，说出困惑点，询问

### 2. Simplicity First

**用最少代码解决问题，不写推测性代码。**

- 不超出需求范围
- 不为单次使用创建抽象
- 不处理不可能发生的错误
- 如果写了 200 行但 50 行能搞定，重写

### 3. Surgical Changes

**只改必须改的，只清理自己造成的遗留。**

编辑现有代码时：
- 不"顺手改进"相邻代码、注释、格式
- 不重构没坏的东西
- 保持现有风格，即使你觉得有更好的写法
- 注意到无关的死代码时，口头提及，不要直接删除

自己的改动导致孤立代码时：
- 清理被你的改动变成无用的 import / 变量 / 函数
- 不删除预先存在的死代码（除非要求）

### 4. Goal-Driven Execution

**定义成功标准，循环验证直到通过。**

- "加验证" → 先写无效输入的测试，让其通过
- "修 bug" → 先写复现测试，再修
- "重构 X" → 确保测试前后都通过

---

## 项目概述

Django 5.x 陈奕迅歌曲推荐 Web 应用，数据来自网易云音乐 API（pyncm），前端为原生 HTML/CSS/JS。

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Django 5.x, SQLite, Python 3.11+ |
| 数据源 | pyncm（网易云 Python API），API 调用间隔 0.3s 防限流 |
| 前端 | 原生 HTML/CSS/JS（无框架），Chart.js + wordcloud2.js（CDN） |
| 分词 | jieba（词云数据） |
| 部署 | WhiteNoise 静态文件，PythonAnywhere / WSGI |

## 关键目录

- `eason_project/` — Django 配置（settings/urls/wsgi），环境变量控制 DEBUG/ALLOWED_HOSTS
- `songs/` — 核心应用：模型、视图、工具函数、管理命令
- `templates/` — Django 模板（base.html + 6 个页面）
- `static/css/` + `static/js/` — 前端资源，紫色渐变毛玻璃主题
- `.claude/` — Claude Code 配置（settings.local.json 权限白名单）

## AI 上下文路由

每次新会话，先按需读取：

| 文件 | 何时读 |
|------|--------|
| `readme.md` | 需要了解整体架构、API 端点、数据模型时 |
| `songs/models.py` | 修改数据库相关代码前 |
| `songs/urls.py` | 添加路由/API 端点前 |
| `eason_project/settings.py` | 修改配置、添加依赖前 |
| `templates/base.html` | 修改前端布局/导航前 |
| `static/js/app.js` | 修改首页交互逻辑前 |

## 常用命令

```bash
python manage.py runserver                # 启动开发服务器
python manage.py makemigrations songs     # 生成迁移
python manage.py migrate                  # 执行迁移
python manage.py fetch_eason_songs        # 数据抓取（幂等，可重复运行）
python manage.py classify_styles [--clear] # 风格标签分类
python manage.py generate_word_freq       # 生成词频数据（词云用）
python manage.py collectstatic --noinput  # 收集静态文件（部署前）
pip install -r requirements.txt           # 安装依赖
```

## 项目约束

1. **数据库**：只通过 Django ORM 操作 `db.sqlite3`，不直接用 sqlite3 命令行修改
2. **静态文件**：编辑 `static/` 下的源文件，不动 `staticfiles/`（collectstatic 生成物）
3. **模型变更**：修改 models.py 后必须 makemigrations + migrate
4. **前端依赖**：不用 npm/框架，所有 JS 库通过 CDN 引入
5. **LLM API Key**：不硬编码，通过环境变量 `LLM_API_KEY` 注入
6. **数据抓取**：`fetch_eason_songs` 使用 `update_or_create`，可安全重复运行
7. **风格标签**：共 13 个标签（7 情感 + 6 曲风），不要随意新增

## 变更验证

| 修改类型 | 验证方式 |
|----------|----------|
| models.py | `makemigrations --check` + `migrate` |
| views | `curl` 测试对应 API 端点 |
| 管理命令 | `python manage.py <command>` 直接运行 |
| 前端 HTML/CSS/JS | `runserver` → 浏览器访问对应页面 |
| settings.py | 重启服务器，确认无导入错误 |

## Python 环境

项目有多个 Python 版本共存，优先使用能正常 `import Django + pyncm` 的环境。不要假设 `python` 或 `python3` 的指向。
