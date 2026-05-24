# 陈奕迅歌曲推荐系统

基于 Django + 网易云音乐 API 的陈奕迅歌曲推荐 Web 应用。用户通过 LLM 驱动的多维风格标签（情感基调、主题题材、曲风倾向、词人流派、语种语境）以及歌词关键词、热度、专辑、年份等维度筛选歌曲，点击歌曲卡片可查看歌词详情。支持用户登录、歌词猜歌游戏、数据可视化、收藏歌单、反馈墙等丰富功能。

---

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Django>=4.2,<5.1, SQLite |
| 数据源 | pyncm>=1.6.8（网易云音乐 Python API） |
| LLM | OpenAI 兼容 SDK，支持 DeepSeek / Qwen(通义千问) / Gemini 多 Provider |
| 前端 | 原生 HTML/CSS/JS（无框架），Noto Sans SC 字体 |
| 图表 | Chart.js（折线图、雷达图、散点图）、wordcloud2.js（词云） |
| 截图 | html2canvas（歌词金句卡片生成） |
| 分词 | jieba（中文分词，用于词云数据） |
| 环境 | python-dotenv（.env 环境变量管理） |
| 部署 | WhiteNoise 静态文件服务，支持 PythonAnywhere / 任意 WSGI 平台 |

## 项目结构

```
EasonRecommendation/
├── eason_project/              # Django 项目配置
│   ├── settings.py             # DEBUG/ALLOWED_HOSTS 通过环境变量控制
│   ├── urls.py                 # 包含 songs.urls
│   └── wsgi.py                 # WSGI 入口（部署用）
├── songs/                      # 核心应用
│   ├── models.py               # 11 个模型: Album, StyleTag, Song, Profile, Favorite, Playlist, PlaylistSong, GameRound, GameScore, DailyChallenge, Feedback
│   ├── views.py                # 歌曲 API 视图 + 分享页视图 + 反馈 API
│   ├── auth_views.py           # 用户认证 API（注册/登录/登出/个人资料）
│   ├── recommend_views.py      # 智能推荐 API（相似/每日）
│   ├── stats_views.py          # 数据统计 API（词云/时间线/风格/热度）
│   ├── social_views.py         # 社交功能 API（收藏/歌单）
│   ├── game_views.py           # 猜歌游戏 API（题目/答案/取消/清除/排行榜/每日挑战）
│   ├── llm_client.py           # LLM Provider 抽象层（DeepSeek / Qwen / Gemini）
│   ├── utils.py                # LRC 解析、游戏工具函数
│   ├── signals.py              # 自动创建用户 Profile
│   ├── urls.py                 # 路由: 页面 + 全部 API 端点
│   ├── admin.py                # Admin 注册
│   └── management/
│       └── commands/
│           ├── fetch_eason_songs.py        # 数据抓取（含自动分类）
│           ├── classify_styles_llm.py      # LLM 多维度风格标签分类
│           └── generate_word_freq.py       # 生成词频数据（词云用）
├── templates/
│   ├── base.html               # 公共布局（导航栏、认证逻辑）
│   ├── index.html              # 首页（筛选 + 每日推荐）
│   ├── game.html               # 猜歌游戏页面
│   ├── stats.html              # 数据可视化页面
│   ├── playlists.html          # 歌单管理页面
│   ├── favorites.html          # 收藏歌曲页面
│   ├── feedback.html           # 用户反馈墙页面
│   └── auth/
│       ├── login.html          # 登录页
│       ├── register.html       # 注册页
│       └── profile.html        # 个人资料页
├── static/
│   ├── css/style.css           # 紫色渐变主题，毛玻璃面板
│   ├── js/
│   │   ├── app.js              # 首页逻辑（筛选、推荐、收藏、分享、金句卡片）
│   │   ├── game.js             # 猜歌游戏逻辑
│   │   ├── stats.js            # 数据可视化逻辑（Chart.js + wordcloud2.js）
│   │   └── feedback.js         # 反馈墙逻辑
│   └── data/
│       └── word_freq.json      # 预计算的词频数据（generate_word_freq 生成）
├── scripts/
│   ├── check_api.py            # API 端点排查脚本
│   └── verify.sh               # 快速验证脚本
├── Makefile                    # 项目工具入口（install/run/migrate/fetch/setup）
├── db.sqlite3                  # SQLite 数据库
├── requirements.txt            # Django + pyncm + whitenoise + jieba + openai + python-dotenv
├── ARCHITECTURE.md             # 系统架构设计文档
├── REQUIREMENTS.md             # 需求分析文档
├── plan.md                     # 功能升级计划文档
└── CLAUDE.md                   # AI 协作指南
```

## 数据模型

```
Album (专辑)
├── name, netease_id (唯一), publish_time, cover_url, description
└── 1:N → Song

Song (歌曲)
├── name, netease_id (唯一), duration (毫秒), popularity (0-100), lyrics_text (LRC格式歌词)
├── language (粤语/国语，由 fetch 阶段从 API 获取，fallback 到粤语字符检测)
├── FK → Album (可空)
└── M:N → StyleTag

StyleTag (风格标签)
├── name (唯一), category (5 类: emotion/theme/genre/lyricist/language)
├── 共 ~21 个标签，由 classify_styles_llm 命令通过 LLM 分析歌词自动分配
└── 5 个维度：情感基调(6) + 主题题材(5) + 曲风倾向(5) + 词人流派(3) + 语种语境(2)

Profile (用户资料)
├── user (OneToOne → User), nickname, avatar_url, bio (max 200), created_at
└── 由 post_save 信号自动创建

Favorite (收藏)
├── user (FK → User), song (FK → Song), created_at
└── unique_together: (user, song)

Playlist (歌单)
├── user (FK → User), name, description, created_at, updated_at
└── M:N → Song (through PlaylistSong)

PlaylistSong (歌单歌曲)
├── playlist (FK), song (FK), order
└── unique_together: (playlist, song)

GameRound (游戏题目)
├── song (FK → Song), snippet (歌词片段), difficulty (easy/medium/hard), created_at
└── 1:N → GameScore

GameScore (游戏得分)
├── user (FK → User), round (FK → GameRound), is_correct, answer_time_ms, answered_at

DailyChallenge (每日挑战)
└── date (唯一), round (FK → GameRound)

Feedback (用户反馈)
├── user (FK → User), content (max 1000), is_approved (审核开关), created_at
└── 仅已审核通过的反馈公开展示
```

## API 端点

### 歌曲 API

| 方法 | 路径 | 功能 | 参数 |
|------|------|------|------|
| GET | `/api/songs/` | 歌曲列表 + 筛选 | `keyword`, `popularity_min`, `popularity_max`, `year_start`, `year_end`, `album` (ID), `album_name` (模糊搜索), `style`（可多个，5 维度 ~21 种风格标签） |
| GET | `/api/songs/<id>/` | 歌曲详情（含歌词、封面） | — |
| GET | `/api/albums/` | 专辑列表 | — |
| GET | `/api/styles/` | 风格标签列表 | — |

**筛选示例：**
- 搜歌词：`/api/songs/?keyword=十年`
- 按热度：`/api/songs/?popularity_min=80`
- 按年份：`/api/songs/?year_start=2000&year_end=2010`
- 搜专辑名：`/api/songs/?album_name=认了吧`
- 组合筛选：`/api/songs/?keyword=快乐&popularity_min=50&style=伤感/释怀`
- 多风格筛选：`/api/songs/?style=不插电/民谣&style=林夕`

### 认证 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| POST | `/api/auth/register/` | 否 | 注册 `{username, password, nickname?}` |
| POST | `/api/auth/login/` | 否 | 登录 `{username, password}` |
| POST | `/api/auth/logout/` | 是 | 登出 |
| GET | `/api/auth/me/` | 是 | 获取当前用户信息 |
| PATCH | `/api/auth/me/update/` | 是 | 更新个人资料 `{nickname?, avatar_url?, bio?}` |

### 智能推荐 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| GET | `/api/recommend/similar/<id>/` | 否 | 相似歌曲（基于风格标签重叠度） |
| GET | `/api/recommend/daily/` | 否 | 每日推荐（每天固定一首） |

### 数据统计 API

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/stats/wordcloud/` | Top 100 高频歌词词汇 |
| GET | `/api/stats/timeline/` | 专辑时间线 + 平均热度 |
| GET | `/api/stats/styles/` | 各风格标签歌曲数量 |
| GET | `/api/stats/album-popularity/` | 专辑热度趋势 |

### 收藏 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| GET | `/api/favorites/` | 是 | 收藏列表 |
| POST | `/api/favorites/add/` | 是 | 添加收藏 `{song_id}` |
| POST | `/api/favorites/remove/` | 是 | 取消收藏 `{song_id}` |
| GET | `/api/favorites/check/<song_id>/` | 是 | 检查是否已收藏 |

### 歌单 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| GET | `/api/playlists/` | 是 | 歌单列表 |
| POST | `/api/playlists/create/` | 是 | 创建歌单 `{name, description?}` |
| GET | `/api/playlists/<id>/` | 是 | 歌单详情（含歌曲列表） |
| PATCH | `/api/playlists/<id>/update/` | 是 | 更新歌单 `{name?, description?}` |
| DELETE | `/api/playlists/<id>/delete/` | 是 | 删除歌单 |
| POST | `/api/playlists/<id>/add-song/` | 是 | 添加歌曲 `{song_id}` |
| DELETE | `/api/playlists/<id>/remove-song/<song_id>/` | 是 | 移除歌曲 |

### 猜歌游戏 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| GET | `/api/game/question/` | 是 | 获取随机题目 `?difficulty=easy\|medium\|hard` |
| POST | `/api/game/answer/` | 是 | 提交答案 `{round_id, answer_song_id, time_ms}` |
| POST | `/api/game/cancel/` | 是 | 取消游戏会话 `{round_ids}` — 删除指定轮次得分 |
| POST | `/api/game/clear/` | 是 | 清除所有得分 — 开始新游戏时调用 |
| GET | `/api/game/score/` | 是 | 用户游戏统计（总分、正确率、连胜、排名） |
| GET | `/api/game/leaderboard/` | 否 | 排行榜 Top 20 |
| GET | `/api/game/daily/` | 是 | 每日挑战题目 |
| POST | `/api/game/daily/submit/` | 是 | 提交每日挑战答案 `{answer_song_id, time_ms}` |

### 反馈 API

| 方法 | 路径 | 需登录 | 功能 |
|------|------|--------|------|
| POST | `/api/feedback/submit/` | 是 | 提交反馈 `{content}` — 限频 1 次/60 秒/IP |
| GET | `/api/feedback/list/` | 否 | 获取已审核通过的公开反馈（最新 20 条） |

## 前端功能

### 首页
- **导航栏**：顶部固定导航，显示登录状态、首页、猜歌、数据、歌单、收藏、反馈墙链接
- **每日推荐**：Hero 下方横幅，每天推荐一首固定歌曲
- **居中布局**：Hero 横幅 + 毛玻璃筛选面板 + 歌曲卡片网格
- **双滑块**：热度范围和年份范围各有两个滑块头，可独立拖动
- **专辑搜索**：输入专辑名自动补全，支持模糊匹配
- **风格标签卡片**：~21 个标签，分 5 个维度 — 情感基调(伤感/释怀、温暖/治愈、孤独/疏离、癫狂/神经质、戏谑/嘲讽、虚无/淡然)、主题题材(爱情百态、人生哲理/宿命、社会观察/讽刺、市井群像/小人物、自我探索/心理学)、曲风倾向(都市抒情、英伦摇滚、复古/电子、百老汇/戏剧化、不插电/民谣)、词人流派(林夕、黄伟文、其他)、语种语境(粤语、国语)，多选
- **歌曲卡片**：显示歌名、专辑、热度条、风格标签（多维度展示）
- **歌词模态框**：点击歌曲卡片弹出详情（封面、专辑、歌词），Esc 或点击遮罩关闭
- **模态框操作按钮**：收藏、加入歌单、生成金句卡片、分享链接、相似歌曲推荐

### 猜歌游戏 (`/game/`)
- **登录检测**：等待异步认证完成后检查登录状态，避免误显示"请先登录"
- **自由模式**：选择难度（简单/中等/困难），10 轮猜歌挑战
- **歌词片段展示**：根据难度显示 1-4 行随机歌词片段
- **四选一**：从 4 个歌曲名称中选择正确答案
- **计时系统**：实时计时，答题速度影响得分加成
- **计分规则**：基础 100 分 × 难度系数(1/2/3) × 速度加成(5s 内 1.5x, 10s 内 1.2x)
- **每日挑战**：每天一题，所有用户相同题目，不可重复作答
- **排行榜**：展示 Top 20 玩家的总分和正确题数
- **个人统计**：总分、正确率、连胜、排名

### 数据可视化 (`/stats/`)
- **歌词词云**：陈奕迅歌词中出现最多的词汇，用 wordcloud2.js 渲染（已过滤 LRC 元数据词如"作词""作曲"等）
- **职业生涯时间线**：各专辑发布年份与平均热度的散点图（全宽卡片，数据点清晰可读）
- **风格分布雷达图**：5 维度 ~21 种风格标签的歌曲数量分布
- **专辑热度趋势**：各专辑平均热度的折线图

### 反馈墙 (`/feedback/`)
- **公开反馈**：用户提交的反馈经审核后公开展示
- **提交限制**：同一 IP 每 60 秒仅可提交一次，内容上限 1000 字
- **审核机制**：`is_approved` 字段控制，默认不公开

### 用户系统
- **注册/登录**：支持用户名注册，可选填昵称
- **个人资料**：编辑昵称、头像链接、个人简介
- **收藏歌曲**：歌曲详情中点击心形按钮收藏，收藏页面（`/favorites/`）查看所有已收藏歌曲，支持取消收藏
- **歌单管理**：创建歌单、添加/移除歌曲、删除歌单

### 社交分享
- **歌词金句卡片**：选择歌词行，生成紫色渐变风格的分享图片，支持下载 PNG
- **歌曲分享链接**：`/song/<id>/` 格式的链接，打开后自动显示歌曲详情

### 通用
- **响应式**：移动端单列布局，适配各种屏幕尺寸
- **Toast 提示**：操作反馈的浮动提示消息
- **毛玻璃主题**：紫色渐变背景 + 玻璃拟态面板，视觉风格统一
- **异步认证**：`window.authReady` Promise 确保页面在认证完成后再执行需要登录状态的逻辑

## 启动步骤

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 数据库迁移
python manage.py makemigrations songs
python manage.py migrate

# 3. 配置 LLM API Key（风格分类需要，在项目根目录 .env 文件中）
#    LLM_API_KEY=你的APIKey
#    LLM_PROVIDER=deepseek    # 可选: deepseek / qwen / gemini

# 4. 抓取网易云数据（需要网络，约 5-10 分钟）
#    会自动抓取专辑、歌曲、热度、歌词，并自动调用 LLM 分类风格标签
python manage.py fetch_eason_songs

# 5. 生成词频数据（可选，用于词云功能）
python manage.py generate_word_freq

# 6. 创建管理员账号（可选，用于 Admin 后台）
python manage.py createsuperuser

# 7. 启动开发服务器
python manage.py runserver
```

> **提示**：项目提供了 `Makefile` 工具入口，可一键完成全量初始化：
> ```bash
> make setup    # install → migrate → fetch → wordfreq → static
> make run      # 启动开发服务器
> ```
> 运行 `make help` 查看所有可用命令。

访问 `http://localhost:8000` 即可使用。

### 页面路由

| 路径 | 功能 |
|------|------|
| `/` | 首页（筛选 + 每日推荐） |
| `/login/` | 登录 |
| `/register/` | 注册 |
| `/profile/` | 个人资料编辑 |
| `/game/` | 歌词猜歌游戏 |
| `/stats/` | 数据可视化 |
| `/playlists/` | 歌单管理 |
| `/favorites/` | 我的收藏 |
| `/feedback/` | 用户反馈墙 |
| `/song/<id>/` | 歌曲分享链接（自动打开详情） |
| `/admin/` | Django 管理后台 |

## 管理命令

### `generate_word_freq` — 生成词频数据

从所有歌词中提取高频词汇，用于词云可视化。

```bash
python manage.py generate_word_freq
```

使用 jieba 分词，过滤停用词和 LRC 元数据词（作词、作曲、编曲、监制等），输出 Top 200 高频词到 `static/data/word_freq.json`。

### `fetch_eason_songs` — 数据抓取

从网易云音乐抓取陈奕迅所有歌曲数据，共 6 步：

1. 搜索"陈奕迅"获取 `artist_id`
2. 分页获取所有专辑 → `Album` 表
3. 分页获取所有歌曲 → `Song` 表
4. 逐首获取 `popularity`（热度分数）
5. 逐首获取 LRC 格式歌词
6. 自动调用 `classify_styles_llm` 通过 LLM 分类风格标签

命令是幂等的（`update_or_create`），可重复运行。API 调用间隔 0.3 秒防限流。

### `classify_styles_llm` — LLM 多维度风格分类

使用大模型（DeepSeek / Qwen / Gemini）分析歌词，自动为歌曲打上多维度风格标签。词人流派和语种通过 LRC 元数据 + 字符检测自动提取，无需 LLM。

```bash
# 追加模式（默认）：只为无标签的歌曲分配
python manage.py classify_styles_llm

# 清除模式：清除所有已有标签后重新分配
python manage.py classify_styles_llm --clear

# 预览模式：只输出分类结果，不保存数据库
python manage.py classify_styles_llm --dry-run

# 指定歌曲或限制数量（用于测试）
python manage.py classify_styles_llm --song-ids 1,2,3 --limit 10

# 调整批次大小（默认每批 5 首）
python manage.py classify_styles_llm --batch-size 10
```

标签体系（5 个维度，共 ~21 个标签）：

**情感基调（emotion，6 个，每首歌 1 个 primary + 可选 1 个 secondary）**：

| 标签 | 说明 |
|------|------|
| 伤感/释怀 | 失恋、离别、放下、遗憾 |
| 温暖/治愈 | 陪伴、鼓励、温馨、感动 |
| 孤独/疏离 | 独处、隔阂、疏远、空虚 |
| 癫狂/神经质 | 夸张、极端、歇斯底里（如《浮夸》） |
| 戏谑/嘲讽 | 调侃、黑色幽默、反讽（如《谢谢侬》） |
| 虚无/淡然 | 看透、无所谓、时间流逝（如《陀飞轮》《沙龙》） |

**主题题材（theme，5 个，0-3 个）**：

| 标签 | 说明 |
|------|------|
| 爱情百态 | 恋爱、分手、暗恋、婚姻 |
| 人生哲理/宿命 | 命运、时间、生死、因果 |
| 社会观察/讽刺 | 阶级、媒体、消费主义 |
| 市井群像/小人物 | 普通人、街头、职业、日常 |
| 自我探索/心理学 | 成长、回忆、身份、潜意识 |

**曲风倾向（genre，5 个，0-2 个，从歌词/歌名/专辑语境推断）**：

| 标签 |
|------|
| 都市抒情 |
| 英伦摇滚 |
| 复古/电子 |
| 百老汇/戏剧化 |
| 不插电/民谣 |

**词人流派（lyricist，3 个，LRC 元数据自动提取）**：林夕、黄伟文、其他

**语种语境（language，2 个，粤语字符检测）**：粤语、国语

## 部署到 PythonAnywhere

### 1. 注册
访问 [pythonanywhere.com](https://www.pythonanywhere.com)，选择 Beginner（免费）。

### 2. 上传项目
在 **Files** 页面上传整个项目，或用 Bash 终端：
```bash
cd ~
git clone <仓库地址>
```

### 3. 安装依赖
```bash
cd ~/EasonRecommendation
pip install --user -r requirements.txt
```

### 4. 创建 Web 应用
- **Web** 标签 → Add a new web app → Manual configuration → Python 3.10
- Source code 设为 `/home/你的用户名/EasonRecommendation`

### 5. 配置 WSGI
编辑 WSGI configuration file，内容：
```python
import os, sys

project_home = '/home/你的用户名/EasonRecommendation'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

os.environ['DJANGO_SETTINGS_MODULE'] = 'eason_project.settings'
os.environ['DJANGO_SECRET_KEY'] = '你的随机密钥'
os.environ['DJANGO_DEBUG'] = 'False'
os.environ['DJANGO_ALLOWED_HOSTS'] = '你的用户名.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

### 6. 配置 Static Files
Web 页面 → Static files：
- URL: `/static/`
- Directory: `/home/你的用户名/EasonRecommendation/staticfiles`

### 7. 收集静态文件 & 启动
```bash
cd ~/EasonRecommendation
python manage.py collectstatic --noinput
python manage.py migrate
```
回到 Web 页面点击 **Reload**，访问 `https://你的用户名.pythonanywhere.com`。

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DJANGO_SECRET_KEY` | 开发用默认值 | 生产环境必须设置随机密钥 |
| `DJANGO_DEBUG` | `True` | 生产环境设为 `False` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | 逗号分隔的允许域名 |
| `LLM_API_KEY` | — | LLM API Key（风格分类必填） |
| `LLM_PROVIDER` | `deepseek` | LLM Provider: `deepseek` / `qwen` / `gemini` |
| `LLM_MODEL` | `deepseek-chat` | LLM 模型名 |
| `LLM_BASE_URL` | Provider 默认 URL | 自定义 API 端点（如 DashScope） |
| `LLM_PROXY` | — | HTTP 代理（如 `http://127.0.0.1:7890`） |
| `STYLE_CLASSIFY_PROVIDER` | `deepseek` | 风格分类专用 Provider |
| `STYLE_CLASSIFY_API_KEY` | 取 `LLM_API_KEY` | 风格分类专用 API Key |

## 使用流程

1. 访问首页 → 看到每日推荐、筛选面板和风格标签卡片
2. 输入关键词 / 拖动热度和年份滑块 / 搜索专辑 / 选择风格标签
3. 点击"搜索" → 下方显示匹配歌曲卡片
4. 点击任意歌曲卡片 → 弹出模态框查看封面、专辑信息和歌词
5. 在模态框中可以：收藏歌曲、加入歌单、生成金句卡片、分享链接、查看相似歌曲
6. 访问 `/game/` → 参加歌词猜歌游戏或每日挑战
7. 访问 `/stats/` → 查看歌词词云、职业生涯时间线、风格分布、热度趋势
8. 访问 `/playlists/` → 管理个人歌单
9. 访问 `/favorites/` → 查看所有已收藏歌曲，可取消收藏
10. 访问 `/feedback/` → 查看公开反馈，提交自己的反馈
11. 访问 `/admin/` → 管理后台（需 createsuperuser）
