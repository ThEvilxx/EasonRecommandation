# 系统架构设计

> 本文档基于 [REQUIREMENTS.md](REQUIREMENTS.md) 的需求分析，阐述如何将 25 项功能需求转化为可落地的技术架构。

---

## 一、从需求到架构

### 1.1 需求驱动的技术决策

架构设计需为每项核心需求选择合适的实现路径：

| 需求 | 架构决策 | 理由 |
|------|----------|------|
| F1-F6 多维歌曲检索 | 服务端筛选 + ORM 查询，前端仅负责展示 | 1834 条数据量级，服务端过滤比前端过滤更可靠，且支持歌词全文搜索 |
| F5 风格标签多选 | 多对多关系（Song ↔ StyleTag），ORM `filter(__in=)` | 标签维度固定（5 类 21 个标签），M2M 天然支持多选交集查询 |
| F7-F8 外链播放 | 网易云外链播放器 iframe 嵌入 + 官方页面跳转兜底 | 不自行分发音频，不触碰版权红线 |
| F9 相似推荐 | 基于风格标签重叠度的加权排序 | 标签越重叠越相似，算法简单可解释，无需协同过滤 |
| F10 每日推荐 | `date → 整数种子 → 歌曲索引` 确定性映射 | 每天每人看到同一首歌，无需存储推荐记录 |
| F11-F14 猜歌游戏 | 前端状态机管理游戏流程，后端仅提供题目和计分 | 无实时多人交互，后端只需 REST API |
| F15-F18 数据可视化 | 后端预计算聚合数据 + Chart.js/wordcloud2.js 渲染 | 数据量不大（1834 首），可实时聚合；前端图表库成熟 |
| F19-F23 用户与社交 | Django 内置 User + 自建 Profile/Favorite/Playlist 模型 | Django 认证体系开箱即用，自建模型满足个性化需求 |
| F24 数据抓取 | Django 管理命令，调用外部 API，`update_or_create` 幂等写入 | 可重复执行不产生重复数据，适合定期更新 |
| F25 AI 风格标注 | Django 管理命令，调用大模型 API 分析歌词后打标 | 批量离线处理，不影响在线服务响应速度 |

### 1.2 技术选型

| 层级 | 选择 | 备选方案 | 选型理由 |
|------|------|----------|----------|
| Web 框架 | Django 5.1 | Flask, FastAPI | ORM 成熟、管理命令内建、模板系统适合多页面应用 |
| 数据库 | SQLite | PostgreSQL, MySQL | 数据量 < 2000 条，单机部署零配置，个人项目无需独立数据库服务 |
| 前端 | 原生 HTML/CSS/JS | React, Vue | 交互复杂度中等，无需 SPA；避免构建工具链，降低项目复杂度 |
| 图表 | Chart.js (CDN) | ECharts, D3.js | 轻量、中文友好、CDN 引入零配置 |
| 词云 | wordcloud2.js (CDN) | Python wordcloud | 前端渲染交互更好，减少后端计算压力 |
| 分词 | jieba | pkuseg, hanlp | 安装简单（pip install）、中文分词准确率高、社区活跃 |
| AI 打标 | DeepSeek API | 本地模型 | 成本极低（¥0.01/次）、API 兼容 OpenAI SDK、中文能力强 |
| 字体 | Noto Sans SC (fonts.loli.net) | 系统默认字体 | 中英文混排美观，使用国内可访问的镜像 CDN |
| 部署 | PythonAnywhere (免费版) + WhiteNoise | VPS, 云服务器 | 免费、WSGI 原生支持、静态文件自托管 |

---

## 二、系统架构

### 2.1 分层架构

```
┌─────────────────────────────────────────────────┐
│                 表示层                            │
│  templates/ (7 个 HTML) + static/ (CSS + JS)     │
│  原生渲染 · Chart.js 图表 · wordcloud2.js 词云    │
├─────────────────────────────────────────────────┤
│                 路由层                            │
│  songs/urls.py  ·  43 条路由映射                  │
├─────────────────────────────────────────────────┤
│                 业务层                            │
│  ┌────────┬────────┬─────────┬────────┬───────┐ │
│  │ views  │  auth  │  game   │recommend│social │ │
│  │ 歌曲CRUD│ 用户系统│ 猜歌逻辑 │推荐算法│收藏歌单│ │
│  └────────┴────────┴─────────┴────────┴───────┘ │
│  utils.py  ·  llm_client.py  ·  management/     │
├─────────────────────────────────────────────────┤
│                 数据层                            │
│  models.py (9 个模型)  ·  Django ORM  ·  SQLite  │
└─────────────────────────────────────────────────┘
```

### 2.2 请求数据流

```
浏览器                      Django                       SQLite
  │                           │                            │
  │  GET /api/songs/?style=粤语&year_start=2005            │
  │ ─────────────────────────►│                            │
  │                           │  Song.objects.filter(      │
  │                           │    style_tags__name__in=    │
  │                           │    ['粤语'],                │
  │                           │    album__publish_time__    │
  │                           │    year__gte=2005           │
  │                           │  ).select_related('album')  │
  │                           │  .prefetch_related(         │
  │                           │    'style_tags')            │
  │                           │ ──────────────────────────►│
  │                           │                            │ 执行 SQL 查询
  │                           │ ◄──────────────────────────│
  │                           │                            │ 返回结果集
  │                           │  序列化为 JSON               │
  │ ◄─────────────────────────│                            │
  │                           │                            │
  │  JS 遍历 JSON 生成 DOM                                   │
  │  渲染歌曲卡片到页面                                       │
```

### 2.3 前端模块划分

每页面一个独立 JS 文件，全局共用函数在 `base.html` 内联脚本中定义：

```
base.html
├── 内联 <script>
│   ├── getCookie()         — CSRF Token 读取
│   ├── authFetch()         — 带认证的 fetch 封装
│   ├── updateNav()         — 导航栏登录状态更新
│   ├── doLogout()          — 退出登录
│   ├── window.authReady    — 认证就绪 Promise
│   └── showToast()         — 全局浮动提示
│
├── static/js/app.js        — 首页：筛选/搜索/弹窗/相似歌曲
├── static/js/game.js       — 游戏页：自由模式/每日挑战/排行榜
├── static/js/stats.js      — 数据页：词云/时间线/风格分布/专辑热度
└── static/css/style.css    — 全局样式：紫色毛玻璃主题
```

---

## 三、数据模型设计

从需求追溯数据实体：

| 需求 | 对应实体 | 关系 |
|------|----------|------|
| F1-F6 歌曲检索 | Song, Album | Song N:1 Album |
| F5 风格标签 | StyleTag | Song M:N StyleTag |
| F19 用户系统 | User (Django), Profile | User 1:1 Profile |
| F21 收藏 | Favorite | User 1:N Favorite N:1 Song |
| F22 歌单 | Playlist, PlaylistSong | User 1:N Playlist 1:N PlaylistSong N:1 Song |
| F11-F14 游戏 | GameRound, GameScore, DailyChallenge | Song 1:N GameRound 1:N GameScore N:1 User |

### ER 图

```
   ┌──────────┐        ┌──────────────┐
   │  Album   │        │  StyleTag    │
   │··········│        │··············│
   │ name     │        │ name         │
   │ cover    │        │ category     │
   │ year     │        └──────┬───────┘
   └────┬─────┘               │ M:M
        │ 1:N                 │
        ▼                     ▼
   ┌─────────────────────────────────────┐
   │               Song                   │
   │  name · netease_id · duration       │
   │  popularity · lyrics · language     │
   └──┬────────┬────────┬────────┬──────┘
      │1:N     │1:N     │1:N     │1:N
      ▼        ▼        ▼        ▼
┌──────────┐ ┌───────┐ ┌───────┐ ┌───────────┐
│ Favorite │ │GameRnd│ │Playlst│ │ DailyChal │
│ user(FK) │ │snippet│ │userFK │ │ date(unq) │
│ song(FK) │ │diff   │ │name   │ │ round(FK) │
└──────────┘ └──┬────┘ └──┬────┘ └───────────┘
                │1:N      │1:N
                ▼         ▼
          ┌──────────┐ ┌──────────────┐
          │GameScore │ │ PlaylistSong │
          │user  (FK)│ │ playlist(FK) │
          │round (FK)│ │ song    (FK) │
          │correct   │ │ order        │
          │time_ms   │ └──────────────┘
          └──────────┘

   ┌──────────┐     ┌──────────┐
   │   User   │────▶│ Profile  │
   │ (Django) │ 1:1 │ nickname │
   └──────────┘     │ avatar   │
                    │ bio      │
                    └──────────┘
```

---

## 四、路由设计

### 4.1 页面路由（TemplateView）

| 路径 | 模板 | 说明 |
|------|------|------|
| `/` | index.html | 首页：筛选 + 搜索结果 |
| `/game/` | game.html | 猜歌游戏 |
| `/stats/` | stats.html | 数据可视化 |
| `/login/` | auth/login.html | 登录 |
| `/register/` | auth/register.html | 注册 |
| `/profile/` | auth/profile.html | 个人主页 |
| `/favorites/` | favorites.html | 我的收藏 |
| `/playlists/` | playlists.html | 我的歌单 |

### 4.2 API 路由

| 模块 | 方法 | 路径 | 对应需求 |
|------|------|------|----------|
| 歌曲 | GET | `/api/songs/` | F1-F5 筛选 |
| 歌曲 | GET | `/api/songs/<id>/` | F6 歌曲详情 |
| 歌曲 | GET | `/api/albums/` | F4 专辑补全 |
| 歌曲 | GET | `/api/styles/` | F5 标签列表 |
| 用户 | POST | `/api/auth/register/` | F19 注册 |
| 用户 | POST | `/api/auth/login/` | F19 登录 |
| 用户 | POST | `/api/auth/logout/` | F19 退出 |
| 用户 | GET | `/api/auth/me/` | F19 当前用户 |
| 用户 | PATCH | `/api/auth/me/update/` | F20 个人信息 |
| 游戏 | GET | `/api/game/question/` | F11 出题 |
| 游戏 | POST | `/api/game/answer/` | F12 作答计分 |
| 游戏 | POST | `/api/game/cancel/` | F11 中途退出 |
| 游戏 | GET | `/api/game/score/` | F12 个人统计 |
| 游戏 | GET | `/api/game/leaderboard/` | F14 排行榜 |
| 游戏 | GET | `/api/game/daily/` | F13 每日挑战 |
| 游戏 | POST | `/api/game/daily/submit/` | F13 每日提交 |
| 推荐 | GET | `/api/recommend/similar/<id>/` | F9 相似推荐 |
| 推荐 | GET | `/api/recommend/daily/` | F10 每日推荐 |
| 统计 | GET | `/api/stats/wordcloud/` | F15 词云 |
| 统计 | GET | `/api/stats/timeline/` | F16 时间线 |
| 统计 | GET | `/api/stats/styles/` | F17 风格分布 |
| 统计 | GET | `/api/stats/album-popularity/` | F18 专辑热度 |
| 收藏 | GET | `/api/favorites/` | F21 收藏列表 |
| 收藏 | POST | `/api/favorites/add/` | F21 添加收藏 |
| 收藏 | POST | `/api/favorites/remove/` | F21 取消收藏 |
| 收藏 | GET | `/api/favorites/check/<id>/` | F21 收藏状态 |
| 歌单 | GET/POST | `/api/playlists/` | F22 列表/创建 |
| 歌单 | GET/PATCH/DELETE | `/api/playlists/<id>/` | F22 详情/编辑/删除 |
| 歌单 | POST | `/api/playlists/<id>/add-song/` | F22 添加歌曲 |
| 歌单 | DELETE | `/api/playlists/<id>/remove-song/<sid>/` | F22 移除歌曲 |
| 分享 | GET | `/song/<id>/` | F23 分享链接 |

---

## 五、安全设计

| 防护点 | 实现方式 | 对应非功能需求 |
|--------|----------|---------------|
| CSRF | 前端 `authFetch` 自动附加 `X-CSRFToken`；后端 `CsrfViewMiddleware` | 安全 |
| XSS | Django 模板默认转义；JS 中 `escHtml()` 处理 LLM 输出；`innerHTML` 前先转义 | 安全 |
| 注册滥用 | IP 级别限流——同一 IP 每小时最多 5 次注册（Django Cache + LocMem） | 安全 |
| 密钥泄露 | `SECRET_KEY` 从环境变量读取，不存在源码中；DEBUG 模式下自动生成随机密钥 | 安全 |
| 越权访问 | 收藏/歌单操作绑定 `user=request.user`；对话/数据所有权校验 | 安全 |
| 输入校验 | 后端对所有 `int()` 转换使用 `safe_int()` 防崩溃；歌单名称长度校验 | 安全 + 可靠性 |

---

## 六、部署架构

```
                         ┌──────────────┐
                         │   用户浏览器   │
                         └──────┬───────┘
                                │ HTTPS
                                ▼
                    ┌───────────────────────┐
                    │  PythonAnywhere        │
                    │  (免费版 WSGI 容器)      │
                    │                        │
                    │  ┌───────────────────┐ │
                    │  │ WhiteNoise         │ │
                    │  │ (静态文件自托管)     │ │
                    │  └───────────────────┘ │
                    │  ┌───────────────────┐ │
                    │  │ Django 5.x (WSGI)  │ │
                    │  │ ↓ Django ORM       │ │
                    │  │ ↓ SQLite           │ │
                    │  └───────────────────┘ │
                    └───────────────────────┘
```

---

## 七、项目文件结构

```
EasonRecommendation/
├── eason_project/            # Django 配置
│   ├── settings.py           # 环境变量驱动的配置
│   ├── urls.py               # 根路由
│   └── wsgi.py               # 部署入口
├── songs/                    # 核心应用（单应用架构）
│   ├── models.py             # 9 个数据模型
│   ├── views.py              # 歌曲/专辑/风格 API
│   ├── auth_views.py         # 注册/登录/个人信息
│   ├── game_views.py         # 猜歌 + 每日挑战 + 排行榜
│   ├── recommend_views.py    # 相似推荐 + 每日推荐
│   ├── social_views.py       # 收藏 + 歌单 CRUD
│   ├── stats_views.py        # 词云/时间线/分布统计
│   ├── urls.py               # 43 条路由
│   ├── utils.py              # 计分/歌词解析/随机出题
│   ├── llm_client.py         # 大模型 API 适配（风格标注用）
│   └── management/commands/  # 数据抓取 + AI 打标命令
├── templates/                # Django 模板（8 个页面）
│   └── base.html             # 基础布局 + 全局 JS 函数
├── static/                   # 前端资源
│   ├── css/style.css         # 全局样式
│   └── js/                   # 每页一个独立 JS 文件
├── requirements.txt          # Python 依赖
└── .env                      # 环境变量（不入版本控制）
```
