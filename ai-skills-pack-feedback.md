# ai-skills-pack 使用反馈

## 基本信息
- 项目语言/框架：Python Django 5.x + 原生 HTML/CSS/JS
- 项目之前是否已有 AI 配置：有（`CLAUDE.md` + `.claude/settings.local.json`）
- bootstrap 诊断结果：宪法 需补齐 | 规范 缺失 | 上下文 需补齐 | 工具 需补齐 | 护栏 已具备 | 验证 缺失 | 技能 缺失

## 七层体检（ai-config-check）

| 层级 | 脚本原始分 | 校准后 | 说明 |
|------|-----------|--------|------|
| 宪法 | 64 | **82** | 脚本未读取 supplement，实际已补齐事实源/边界/目录/交付 |
| 规范 | 70 | **78** | 脚本固定给 Claude Code 70 分，实际 `.claude/rules/` 已有 2 个规则 |
| 上下文 | 60 | **70** | 有详尽 README.md，supplement 已补文档路由表 |
| 工具 | 0 | **45** | 脚本只认 Makefile/npm，不认 Django manage.py，已补 Makefile |
| 护栏 | 15 | **45** | 脚本漏检 `.claude/settings.local.json`（48 条权限白名单），已补 pre-commit |
| 验证 | 68 | **68** | tests.py 为空，无 CI |
| 技能 | 70 | **70** | Claude Code 技能在用户级 `~/.claude/skills/` |
| **总分** | **49.6 (D)** | **~65 (C)** | 主要扣分：工具层和护栏层的脚本盲区 |

## 生成物

- **AGENTS.md / CLAUDE.md**：已补充 `CLAUDE.md.supplement.md`（项目事实、上下文路由、命令速查、边界禁令、验证矩阵）
- **Rules**：生成 2 个（`django-style.md` + `frontend-style.md`），采纳 2 个，跳过 0 个
- **Skills**：候选清单未生成（用户选择先完成体检和工具层），已安装 3 个分发包 skill
- **工具层**：生成 `Makefile`（13 个 target）+ `scripts/check_api.py` + `scripts/verify.sh` + `.pre-commit-config.yaml` + `.github/workflows/ci.yml.draft`

## 好用的地方

- **七层模型**：诊断框架清晰，每层有具体的"已具备/需补齐/缺失/冲突"判断标准
- **draft 机制**：不覆盖现有文件的设计避免了误操作
- **Phase 分步执行**：Bootstrap → Check → Insight 三步闭环，每一步都有用户确认点
- **CLAUDE.md.supplement**：精准补充了原有 CLAUDE.md 的盲区（项目事实、命令、文档路由）

## 不好用 / 不准的地方

1. **脚本盲区严重**（ai-config-check）：只认 Makefile/npm/CI，不认 Django 的 `manage.py` 命令；漏检 `.claude/settings.local.json` 护栏；Claude Code 的规范/技能层直接给固定分
2. **路径匹配 bug**（ai-usage-insight）：`_project_markers()` 生成的单横线 `c-Users-` 无法匹配 Claude Code 实际目录的 `C--Users-`（双横线），导致采集返回空数组
3. **编码问题**：Windows 终端下脚本输出的中文全部乱码，需用 Anaconda Python 才能正常输出
4. **分类器依赖**：Phase 2 写入阶段因 `claude-opus-4-7[1m]` 分类器不可用中断了 10+ 次，持续约 10 分钟

## 使用洞察（Phase 4）

- **11 个会话，~4MB**（2026-05-09），单次最长 2.2MB（5 条用户消息 = 大量工具调用链）
- **上下文溢出**是最突出的问题——多个会话因上下文耗尽中断续接，用户反馈"之前的改动丢失了"
- **重复模式**："更新 readme.md"出现 3+ 次；UI 迭代循环修复 3 轮才稳定
- **优先优化层**：上下文（拆分大任务）> 工具（Makefile 已补）> 验证（测试仍为空）

## 没覆盖到的需求

- **浏览器自动化**（用户图片推荐第 1 层）：Playwright/browser-use 截图和交互验证未安装（Django 无前端框架，优先级低于 API 检查）
- **httpie/Postman 级别 CLI**：`scripts/check_api.py` 覆盖了基础验证，但无交互式 API 调试工具
- **项目 skill 沉淀**：`fetch_eason_songs` 数据抓取流程（6 步、易出错）和 PythonAnywhere 部署流程（8 步）适合沉淀为 skill，尚未生成
