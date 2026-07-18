---
name: github-daily-digest
description: |-
  每日 GitHub 项目精准推荐。每个项目独立一页 Obsidian 笔记，长期维护。新推送追加到已有项目页面末尾。
  触发词：/github-digest、触发推送、GitHub 每日推送、跑一次推荐
---

# GitHub Daily Digest

每天中午 12:07 自动触发，或手动说"触发推送"立即运行。

## 核心原则

1. **一个项目一个文件** — 同个 GitHub 项目永远写到同一个 Obsidian 笔记里
2. **追加不覆盖** — 如果项目之前推送过，新内容追加到已有文件末尾（写「更新：YYYY-MM-DD」）
3. **详细描述** — 每个项目写清楚：做什么、怎么用、跟用户的关系、安装方式
4. **状态追踪** — 每个项目标注状态：`#待研究` / `#已安装` / `#已忽略`，状态变化时更新

## 执行流程

### Step 1: 运行核心引擎

```bash
node F:/Claude_Base/github-digest/github-digest.js
```

### Step 2: 读取结果

```bash
cat F:/Claude_Base/github-digest/digest-result.json
```

### Step 3: 对每个推荐项目，执行 Obsidian 写入

**首先检查 `F:/Obsidian/data/ai/20-项目库/` 下是否已有同名笔记：**

#### 3a. 如果项目**没有**独立笔记（首次推送）

创建 `F:/Obsidian/data/ai/20-项目库/<owner>-<repo>.md`：

```markdown
---
date: YYYY-MM-DD
stars: 当前star数
tags:
  - github
  - <分类标签>
status: 待研究
---

# <owner/repo>

**GitHub:** [<owner/repo>](https://github.com/<owner/repo>)
**分类：** <AI Agent / 理财金融 / AI 应用 / Vibe Coding / SaaS 工具 / 电商工具链>
**语言：** <语言>
**首次推送：** YYYY-MM-DD（⭐ <当前stars>）

---

## 是什么

<2-3句话描述这个项目做什么，用白话解释>

## 能解决什么问题

- 具体问题1
- 具体问题2
- 跟用户的技术栈/方向有什么关系

## 怎么用

<安装步骤，如果有多种方式都写出来>
\`\`\`bash
# 安装命令
\`\`\`

## 推送记录

### YYYY-MM-DD

<本次推送时的补充说明、为什么推荐、匹配原因>
```

#### 3b. 如果项目**已有**独立笔记（之前推送过）

在文件末尾**追加**更新记录，同时更新 frontmatter 的 `stars`：

```markdown

---

### 更新：YYYY-MM-DD

⭐ stars 变化：<上次> → <当前>（+<增量>）

<本次新发现的内容：新功能、新版本、新特性、为什么再次推荐>
```

同时更新 frontmatter：
- `stars: <当前star数>`
- 如果有了新功能/版本，在正文中补充

#### 3c. 如果项目已安装

更新 frontmatter `status: 已安装`，并在文件末尾追加安装记录：

```markdown

---

### 已安装：YYYY-MM-DD

安装方式：<pip install / git clone / npm install 等>
安装路径：<F盘路径>
```

### Step 4: 创建每日推送索引

在 `F:/Obsidian/data/ai/10-GitHub推送/YYYY-MM-DD.md` 写当天的汇总，内容为当天 3 个推荐项目的链接列表 + 热榜 Top 5。

### Step 5: 更新去重

引擎自动更新 `tracked.json`。如果是手动推送，需要手动维护。

## 目录结构

```
F:/Obsidian/data/ai/
├── 10-GitHub推送/           ← 每日汇总（索引页，列出当天推了什么）
│   ├── 2026-07-12.md
│   └── 2026-07-13.md
├── 20-项目库/               ← 每个项目独立一页（长期维护）
│   ├── Dicklesworthstone-destructive_command_guard.md
│   ├── HKUDS-Vibe-Trading.md
│   ├── Shubhamsaboo-awesome-llm-apps.md
│   └── ...
```

## 状态标签说明

| 标签 | 含义 |
|------|------|
| `#待研究` | 已推送但用户还没决定 |
| `#已安装` | 用户已安装，记录安装路径和时间 |
| `#已忽略` | 用户表示不感兴趣 |

## 去重规则

- 推送前检查 `F:/Claude_Base/github-digest/tracked.json`
- 推送后自动追加到 tracked.json
- 用户说"忽略这个项目" → 更新 Obsidian 笔记 status 为 `已忽略`，加到 tracked.json

## 已装项目记录（不再推）

以下项目已安装，推送时遇到直接跳过：
- laurigates/claude-plugins（路径：F:/Claude_Base/skills-repos/laurigates-claude-plugins）
- Alpha-Dojo/DojoAgents（路径：venv F:/Claude_Base/SDKs/dojoagents-venv）
- iOfficeAI/OfficeCLI（路径：F:/Claude_Base/tools/officecli.exe）
- superpowers（插件市场安装）
- calesthio/OpenMontage（路径：F:/Claude_Base/skills-repos/OpenMontage）
- ccxt/ccxt（已安装 v4.5.64）
- ComposioHQ/awesome-claude-skills（路径：F:/Claude_Base/skills-repos/awesome-claude-skills）
- tinyhumansai/OpenHuman（路径：F:/Claude_Base/OpenHuman，待安装）

## 回退方案

如果 GitHub API 不可用，使用 WebSearch 手动搜索。

## Obsidian 排版规则

写入 Obsidian 时，自动调用 `obsidian-markdown` skill，遵守以下规则：

1. **不用 `- [x]` 和 `- [ ]`** — 复选框会在 Obsidian 里产生划线效果，功能列表用普通 `-` 列表
2. **Callout 优先** — 摘要用 `[!abstract]`，提示用 `[!tip]`，重要信息用 `[!info]`，警告用 `[!warning]`
3. **双链连接项目** — 用 `[[项目名]]` 连接相关笔记，构建知识图谱
4. **Frontmatter 完整** — 每个笔记必须有 `date`、`tags`、`stars`、`status`
5. **表格列对齐** — 用 `:----|:----:|----:` 控制左/中/右对齐
6. **文字简短** — 每行不超过合理长度，代码块外的文字不要拖得太长造成排版错乱
