# EasonRecommendation 功能升级计划

## Context

当前项目是一个基于 Django + 原生 JS 的陈奕迅歌曲推荐系统，支持多维筛选和歌词详情查看。用户希望增加四大方向的功能：互动娱乐、智能推荐、数据可视化、社交分享，并引入完整的用户登录系统。按复杂度由难到易分阶段实现。

---

## Phase 1: 用户认证系统（基础）

**目标**：为后续功能提供用户身份基础。

### 模型
- `Profile` 模型（OneToOneField → User）：nickname, avatar_url, bio, created_at
- `post_save` 信号自动创建 Profile（`songs/signals.py`）

### 配置变更（`eason_project/settings.py`）
- 添加 `LOGIN_URL = '/login/'`
- 添加 `LOGIN_REDIRECT_URL = '/'`
- 添加 `LOGOUT_REDIRECT_URL = '/'`

### 新文件
- `songs/auth_views.py`：register/login/logout/me（GET+PATCH）视图，全部返回 JsonResponse
- `songs/signals.py`：post_save 自动创建 Profile
- `templates/base.html`：提取公共布局（head、导航栏、CSS/JS 引用）
- `templates/auth/login.html`、`register.html`、`profile.html`

### API 端点
| 端点 | 方法 | 需登录 | 功能 |
|------|------|--------|------|
| `/api/auth/register/` | POST | 否 | 注册 |
| `/api/auth/login/` | POST | 否 | 登录 |
| `/api/auth/logout/` | POST | 是 | 登出 |
| `/api/auth/me/` | GET | 是 | 获取当前用户信息 |
| `/api/auth/me/` | PATCH | 是 | 更新个人资料 |

### 前端变更
- `index.html` 改为 `{% extends 'base.html' %}`
- 导航栏：已登录显示用户名+个人主页+登出，未登录显示登录+注册
- `app.js` 添加 `getCookie('csrftoken')` 和 `authFetch()` 辅助函数
- 页面加载时调用 `/api/auth/me/` 检测登录状态

### 关键文件
- `songs/models.py`、`songs/urls.py`、`eason_project/settings.py`
- `templates/index.html`、`static/js/app.js`

---

## Phase 2: 歌词猜歌游戏（最复杂）

**目标**：互动娱乐功能，用户根据歌词片段猜歌名。

### 模型
- `GameRound`：song(FK), snippet, difficulty(easy/medium/hard), created_at
- `GameScore`：user(FK), round(FK), is_correct, answer_time_ms, answered_at
- `DailyChallenge`：date(唯一), round(FK)

### 游戏逻辑（`songs/game_views.py`）
1. 从数据库随机选一首有足够歌词的 Song
2. 解析 LRC 格式（正则去除时间戳），按难度截取片段（easy=4行, medium=2行, hard=1行）
3. 随机选 3 首其他歌曲作为干扰选项（优先选同风格标签的歌曲）
4. 计分：基础100 × 难度系数(1/2/3) × 速度加成(5s内1.5x, 10s内1.2x)

### API 端点
| 端点 | 方法 | 需登录 | 功能 |
|------|------|--------|------|
| `/api/game/question/` | GET | 是 | 获取随机题目（?difficulty=） |
| `/api/game/answer/` | POST | 是 | 提交答案 {round_id, answer_song_id, time_ms} |
| `/api/game/score/` | GET | 是 | 用户总分/连胜/排名 |
| `/api/game/leaderboard/` | GET | 否 | 排行榜 Top 20 |
| `/api/game/daily/` | GET | 是 | 每日挑战题目 |
| `/api/game/daily/submit/` | POST | 是 | 提交每日挑战答案 |

### 工具函数（`songs/utils.py`）
- `parse_lrc_lyrics(lrc_text)`：去除 LRC 时间戳，返回歌词行列表
- `extract_snippet(lyrics_text, num_lines)`：随机截取连续歌词片段

### 前端（`templates/game.html` + `static/js/game.js`）
- 难度选择界面（3 张卡片）
- 答题界面：歌词片段卡片 + 4 个选项按钮 + 计时器
- 答题反馈：正确/错误动画 + 得分
- 10 轮后汇总：总分、正确率、连胜
- 每日挑战标签页 + 排行榜

### 管理命令
- `generate_game_rounds`：预生成题库

---

## Phase 3: 智能推荐功能

**目标**：基于心情/风格相似度/每日推荐的歌曲发现。

### 心情推荐（`songs/mood.py`）
- 心情词典：happy/sad/angry/peaceful/nostalgic/motivated → 中文关键词
- `analyze_mood(text)`：统计用户输入中的心情关键词命中数
- `mood_to_style_mapping()`：心情 → 风格标签映射
- 推荐算法：分析心情 → 映射到风格标签 → 按热度排序返回 Top 10

### 相似歌曲
- 基于 StyleTag M2M 重叠度 + 热度排序的 ORM 查询
- `Song.objects.filter(style_tags__in=tag_ids).annotate(overlap=Count(...)).order_by('-overlap', '-popularity')[:6]`

### 每日推荐
- 确定性算法：`date_to_seed % song_count`，同一天所有人看到同一首歌

### API 端点
| 端点 | 方法 | 需登录 | 功能 |
|------|------|--------|------|
| `/api/recommend/mood/` | POST | 否 | {text} → 推荐歌曲 |
| `/api/recommend/similar/<pk>/` | GET | 否 | 相似歌曲 |
| `/api/recommend/daily/` | GET | 否 | 每日推荐 |

### 前端变更
- 首页添加"心情点歌"文本区域 + 提交按钮
- 歌词模态框添加"相似歌曲"按钮
- Hero 区域添加"每日推荐"卡片

---

## Phase 4: 数据可视化

**目标**：用图表展示陈奕迅音乐生涯数据。

### 外部库
- Chart.js（CDN）：折线图、雷达图、饼图
- wordcloud2.js（CDN）：客户端词云渲染

### API 端点
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/stats/wordcloud/` | GET | Top 100 高频歌词词汇 |
| `/api/stats/timeline/` | GET | 专辑时间线 + 平均热度 |
| `/api/stats/styles/` | GET | 各风格标签歌曲数量 |
| `/api/stats/album-popularity/` | GET | 专辑热度趋势 |

### 词云实现
- 新增 `jieba` 依赖（`requirements.txt`）
- 管理命令 `generate_word_freq`：用 jieba 分词 + 过滤停用词 → 存 JSON
- 前端用 wordcloud2.js 渲染 canvas

### 前端（`templates/stats.html` + `static/js/stats.js`）
- 4 个毛玻璃卡片：词云、职业生涯时间线、风格分布雷达图、专辑热度趋势
- 配色沿用紫色主题（#4a1a6b, #6b3fa0, #ff6b6b）

---

## Phase 5: 社交分享功能

**目标**：收藏、歌单、歌词卡片生成、分享链接。

### 模型
- `Favorite`：user(FK), song(FK), created_at（unique_together）
- `Playlist`：user(FK), name, description, created_at, updated_at
- `PlaylistSong`：playlist(FK), song(FK), order（unique_together）

### API 端点
| 端点 | 方法 | 需登录 | 功能 |
|------|------|--------|------|
| `/api/favorites/` | GET/POST | 是 | 收藏列表/添加收藏 |
| `/api/favorites/<pk>/` | DELETE | 是 | 取消收藏 |
| `/api/playlists/` | GET/POST | 是 | 歌单列表/创建歌单 |
| `/api/playlists/<pk>/` | GET/PATCH/DELETE | 是 | 歌单详情/编辑/删除 |
| `/api/playlists/<pk>/songs/` | POST | 是 | 添加歌曲到歌单 |
| `/api/playlists/<pk>/songs/<song_pk>/` | DELETE | 是 | 从歌单移除歌曲 |

### 歌词金句卡片（纯前端，html2canvas）
- 歌词模态框添加"生成金句卡片"按钮
- 弹出预览：紫色渐变背景 + 选中的歌词 + 歌名/专辑
- 点击歌词行可切换选中
- html2canvas 截图 → 下载 PNG

### 分享链接
- 新路由 `/song/<int:pk>/`：加载首页 + 自动打开歌曲详情模态框
- 模态框添加"复制链接"按钮

### 前端变更
- 歌曲卡片添加收藏心形图标
- 歌词模态框添加：收藏按钮、加入歌单按钮、分享按钮、金句卡片按钮
- 新页面 `templates/playlists.html`：歌单管理
- 收藏页面可集成到首页导航

---

## 实施顺序

```
Phase 1（认证）→ Phase 3（推荐）→ Phase 4（可视化）→ Phase 5（社交）→ Phase 2（游戏）
```

理由：认证先行（后续功能依赖）→ 推荐/可视化快速出效果 → 社交增加粘性 → 游戏最复杂放最后。

---

## 新增依赖

- `jieba`（中文分词，词云功能）
- 前端 CDN：Chart.js、wordcloud2.js、html2canvas

## 验证方式

每个 Phase 完成后：
1. `python manage.py makemigrations && python manage.py migrate` 无报错
2. `python manage.py runserver` 启动正常
3. 浏览器访问对应页面，手动测试核心流程
4. API 端点返回正确的 JSON 响应
