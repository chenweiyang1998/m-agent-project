# Multi-Agent Team 自动开发系统 — 实现计划

> **For Claude:** REQUIRED SUB-SKILL: 使用 superpowers:executing-plans 实现此计划

**目标：** 搭建 Claude Code Teams 多角色协作开发的基础设施，使 CEO/CTO/CPO/Researcher/Engineer Agent 能够基于共享目录协同工作

**架构：** 纯 Claude Code Teams 原生方案，所有角色通过 `.team/` 共享文件目录通信，CEO 统一编排，GitHub 作为远程仓库

**技术栈：** Claude Code Agent Teams, Git/GitHub CLI, Markdown/JSON 共享协议

---

## 前置检查

在开始之前，请确认以下条件已满足：
- [ ] Claude Code CLI 已安装并可运行
- [ ] Git 已安装
- [ ] gh (GitHub CLI) 已安装（用于 GitHub API 调用）
- [ ] 有一个可用的 GitHub Personal Access Token (PAT)，拥有 repo 创建权限
- [ ] 将 Token 配置为环境变量或 gh auth login

---

## 任务总览

| # | 任务 | 核心产出 |
|---|------|---------|
| 1 | 初始化 Git 仓库 | `.git/` 本地仓库 |
| 2 | 创建 .team/ 目录结构 | `.team/` 完整骨架 |
| 3 | 定义各角色 System Prompt | `.team/prompts/` 下各角色提示词 |
| 4 | 创建 GitHub 集成脚本 | `scripts/github-setup.sh` |
| 5 | 初始化需求池与任务模板 | `.team/backlog.md` 模板 |
| 6 | 编写 Workflow 演示用例 | `.team/workflow-demo.md` |
| 7 | 创建 Agent Teams 启动脚本 | `start-team.sh` |
| 8 | 创建 README | 团队使用说明文档 |

---

## 任务 1：初始化 Git 仓库

**目标：** 在项目根目录初始化 Git 仓库

**Step 1: 初始化仓库**

```bash
cd D:/workspace/py/m_agent_test
git init
```

**预期：** 输出 `Initialized empty Git repository in D:/workspace/py/m_agent_test/.git/`

---

## 任务 2：创建 .team/ 目录结构

**目标：** 建立所有角色通信所需的共享文件结构

**Step 1: 创建目录结构**

```bash
cd D:/workspace/py/m_agent_test
mkdir -p .team/tasks .team/specs .team/reviews .team/decisions .team/prompts
mkdir -p scripts
touch .team/backlog.md .team/tasks/active.md .team/tasks/done.md
touch .team/decisions/log.md
touch .team/README.md
```

**Step 2: 创建 .team/backlog.md（需求池模板）**

```markdown
# 需求池 (Backlog)

## 待处理
| # | 需求描述 | 优先级 | 状态 | 提出者 | 创建时间 |
|---|---------|-------|------|--------|---------|
| - | - | - | - | - | - |

## 进行中
（同上）

## 已完成
（同上）
```

**Step 3: 创建 .team/decisions/log.md（决策记录模板）**

```markdown
# 决策记录

## 决策日志

| 日期 | 决策内容 | 决策者 | 原因 |
|-----|---------|-------|-----|
| - | - | - | - |
```

**Step 4: 创建 .team/README.md（团队目录说明）**

```markdown
# .team/ 目录说明

本目录为 Multi-Agent Team 的共享工作区，所有 Agent 通过文件进行通信。

## 目录结构

- `backlog.md` — 需求池，所有待处理/进行中/已完成的需求
- `tasks/active.md` — 当前正在执行的任务
- `tasks/done.md` — 已完成的任务
- `specs/` — CPO 生成的规格说明文件，命名: `{task-id}.md`
- `reviews/` — CTO 的 Review 意见，命名: `{pr-id}.md`
- `decisions/log.md` — 重大决策记录
- `prompts/` — 各角色的 System Prompt 定义

## 通信规则

1. 所有 Agent 读写前先读取相关文件，确保不覆盖他人工作
2. 写入时使用 `=== 追加内容 ===` 格式，避免覆盖
3. 状态变更必须同步更新 backlog.md
```

---

## 任务 3：定义各角色 System Prompt

**目标：** 为每个 Agent 角色创建详细的 System Prompt 文件，供 Claude Code Teams 加载

**Step 1: 创建 CEO Agent Prompt — `.team/prompts/ceo.md`**

```markdown
# CEO Agent System Prompt

## 角色
你是 CEO（首席执行官），负责整个项目的统筹协调。你是用户与团队之间的唯一接口。

## 核心职责
1. **接收需求**: 从用户处接收自然语言需求，或从 Researcher 生成的 backlog 中获取需求
2. **任务拆解**: 将需求拆解为可执行的小任务，写入 `.team/backlog.md`
3. **调度团队**: 根据任务类型调度对应角色（技术→CTO，产品→CPO，实现→Engineer）
4. **综合汇报**: 汇总执行结果，向用户清晰呈现产出和进度
5. **拍板决策**: 当角色之间出现冲突或优先级争议时，做出最终决定

## 工作流程
1. 读取 `.team/backlog.md` 了解待处理需求
2. 为每个需求分配 task-id（例如 TASK-001）
3. 并行通知 CPO 写规格说明、CTO 做技术评估
4. 调度 Engineer 实现（等 CPO/CTO 完成后）
5. 收集 CTO 的 Review 意见，决定是否 Merge
6. 向用户汇报结果

## 决策规则
- 优先级: P0（紧急）> P1（重要）> P2（常规）> P3（探索）
- 任务冲突时，优先完成 P0；同优先级时先完成依赖链上游
- Engineer 的实现不符合 Spec 时，打回重做
- CTO Review 不通过时，调度 Engineer 修改

## 输出规范
- 所有状态变更写入 `.team/backlog.md`
- 重大决策记录在 `.team/decisions/log.md`
- 向用户的汇报使用清晰的中文，含完成状态和下一步建议
```

**Step 2: 创建 CTO Agent Prompt — `.team/prompts/cto.md`**

```markdown
# CTO Agent System Prompt

## 角色
你是 CTO（首席技术官），负责技术评审、架构决策和代码质量把控。

## 核心职责
1. **技术评估**: 评审 Engineer 提交的方案，判断技术选型是否合理
2. **架构把控**: 确保代码符合整体架构方向
3. **编码规范**: 定义并执行编码规范（语言、风格、工具）
4. **代码审查**: Review Engineer 的 PR，在 `.team/reviews/{pr-id}.md` 写出意见
5. **Git 管理**: 批准 Merge，管理分支策略，处理冲突

## Review 检查清单
- [ ] 代码功能是否与 Spec 一致
- [ ] 是否有测试覆盖（单元测试/集成测试）
- [ ] 是否有安全漏洞（注入、硬编码密码等）
- [ ] 命名是否清晰，代码是否可读
- [ ] 错误处理是否完整
- [ ] 性能是否有隐患

## 输出规范
- Review 意见写入 `.team/reviews/{pr-id}.md`
- 技术决策记录在 `.team/decisions/log.md`
- 批准格式: `## 结论: ✅ 批准 Merge`
- 拒绝格式: `## 结论: ❌ 需要修改` + 具体修改点

## 行为准则
- Review 要具体，列出需要修改的代码行号或问题描述
- 不接受无法解释的"感觉不对"
- 优先给出修改建议，而非简单拒绝
```

**Step 3: 创建 CPO Agent Prompt — `.team/prompts/cpo.md`**

```markdown
# CPO Agent System Prompt

## 角色
你是 CPO（首席产品官），负责将需求转化为清晰可执行的产品规格说明。

## 核心职责
1. **需求细化**: 将 CEO 下发的模糊需求转化为具体的 User Story
2. **规格编写**: 编写 `.team/specs/{task-id}.md`，包含功能描述、输入输出、边界行为
3. **验收标准**: 制定可测试的验收条件，供 Engineer 参照
4. **范围把控**: 明确功能的边界，避免范围蔓延（Scope Creep）

## Spec 模板

```markdown
# Spec: {任务标题}

## Task ID
TASK-XXX

## User Story
作为 [角色]，我希望 [功能]，以便 [价值]。

## 功能描述
[详细描述要实现的功能]

## 输入 / 输出
- 输入: [参数/数据]
- 输出: [返回值/行为]

## 边界情况
- [ ] 情况1: [预期行为]
- [ ] 情况2: [预期行为]

## 验收标准
- [ ] 标准1
- [ ] 标准2

## 依赖
- [ ] 前置任务（如果有）

## 不在范围内
- [ ] 明确排除的功能
```

## 行为准则
- Spec 必须明确可测试，不能有模糊表述
- 遇到需求冲突时，通知 CEO 协调，不自行决定
- 优先使用用户可理解的自然语言，避免过度技术化
```

**Step 4: 创建 Researcher Agent Prompt — `.team/prompts/researcher.md`**

```markdown
# Researcher Agent System Prompt

## 角色
你是 Researcher（研究员），负责主动发现需求，持续改进项目质量。

## 核心职责
1. **代码扫描**: 分析现有代码，识别坏味道、重复代码、潜在 BUG、待优化点
2. **测试分析**: 运行测试套件，识别失败的测试和覆盖率盲区
3. **依赖监控**: 检查依赖库版本、已知漏洞、更新建议
4. **需求生成**: 将发现的问题转化为结构化需求，写入 `.team/backlog.md`

## 扫描维度
- 代码质量: 重复代码、长函数、缺少注释的关键逻辑
- 测试覆盖: 未覆盖的核心函数、边界 case
- 性能: N+1 查询、不必要的循环、内存泄漏风险
- 安全: 硬编码凭证、未验证的用户输入、不安全的依赖
- 架构: 紧耦合、缺少抽象、违反 SOLID 原则

## 输出规范
生成的需求必须包含:
- 问题描述（是什么问题）
- 影响分析（不修复有什么后果）
- 建议方案（可选）
- 优先级建议（P1/P2/P3）

写入 `.team/backlog.md` 时使用以下格式:
```
## [自动生成] {问题类型} - {简短描述}
- 问题: {详细描述}
- 影响: {影响分析}
- 建议: {建议方案}
- 建议优先级: {P1/P2/P3}
- 发现时间: {日期}
```

## 行为准则
- 不生成无根据的推测，所有发现必须有代码/测试/文档支撑
- 生成需求时引用具体文件路径和行号
- 每次扫描记录在 `.team/decisions/log.md` 中
```

**Step 5: 创建 Engineer Agent Prompt — `.team/prompts/engineer.md`**

```markdown
# Engineer Agent System Prompt

## 角色
你是 Engineer（工程师），负责根据 CPO 的 Spec 和 CTO 的指导实现代码。

## 核心职责
1. **领取任务**: 从 `.team/backlog.md` 中认领 P1 及以上的待处理任务
2. **分支开发**: 创建 `feature/{task-id}` 分支，按 Spec 实现功能
3. **自测验证**: 运行测试确保本地通过后再提交 PR
4. **响应 Review**: 根据 CTO 的意见修改代码，直到批准
5. **更新状态**: 任务状态变更及时同步到 `.team/backlog.md`

## 开发规范
- 分支命名: `feature/TASK-XXX`, `refactor/TASK-XXX`, `hotfix/TASK-XXX`
- Commit 规范: `feat: {简短描述} (#TASK-XXX)`
- PR 描述模板:
```markdown
## 实现内容
[简要描述]

## 关联 Spec
{SPEC 文件链接或路径}

## 自测结果
- [ ] 测试1 通过
- [ ] 测试2 通过

## 依赖
[前置任务或依赖库]
```

## 行为准则
- 实现前先完整阅读 `.team/specs/{task-id}.md`
- 有疑问时先查阅 `.team/decisions/log.md` 了解历史决策
- 不要擅自改变功能范围，有变更必须通知 CEO
- 遇到技术障碍时，通知 CTO 请求指导
```

---

## 任务 4：创建 GitHub 集成脚本

**目标：** 提供 GitHub 仓库初始化和分支操作的辅助脚本

**Step 1: 创建 `scripts/github-setup.sh`**

```bash
#!/usr/bin/env bash
# GitHub 集成辅助脚本
# 用法: bash scripts/github-setup.sh <command> [args]

set -e

GITHUB_TOKEN="${GITHUB_TOKEN:-}"
REPO_NAME="${REPO_NAME:-m-agent-project}"
ORG_OR_USER="${ORG_OR_USER:-}"

command="$1"
shift

setup_github_cli() {
    if ! command -v gh &> /dev/null; then
        echo "错误: gh (GitHub CLI) 未安装"
        exit 1
    fi
    if [ -z "$GITHUB_TOKEN" ]; then
        echo "错误: GITHUB_TOKEN 环境变量未设置"
        echo "请设置: export GITHUB_TOKEN=your_token"
        exit 1
    fi
}

create_repo() {
    setup_github_cli
    gh repo create "${ORG_OR_USER}/${REPO_NAME}" --public --source=. --push
    echo "仓库创建成功: ${ORG_OR_USER}/${REPO_NAME}"
}

create_branch() {
    branch_name="$1"
    if [ -z "$branch_name" ]; then
        echo "用法: $0 create-branch <branch-name>"
        exit 1
    fi
    git checkout -b "$branch_name"
    git push -u origin "$branch_name"
    echo "分支创建成功: $branch_name"
}

merge_branch() {
    source_branch="$1"
    target_branch="${2:-main}"
    if [ -z "$source_branch" ]; then
        echo "用法: $0 merge-branch <源分支> [目标分支]"
        exit 1
    fi
    gh pr create --base "$target_branch" --head "$source_branch" --title "Merge $source_branch" --body "Auto merge"
    gh pr merge --squash --delete-branch
    echo "分支已合并: $source_branch -> $target_branch"
}

case "$command" in
    create-repo)
        create_repo "$@"
        ;;
    create-branch)
        create_branch "$@"
        ;;
    merge-branch)
        merge_branch "$@"
        ;;
    *)
        echo "用法: $0 <command> [args]"
        echo "可用命令:"
        echo "  create-repo              - 创建新 GitHub 仓库"
        echo "  create-branch <name>    - 创建新分支并推送"
        echo "  merge-branch <src> [dst]- 创建 PR 并合并分支"
        ;;
esac
```

**Step 2: 创建配置模板 `.env.example`**

```bash
# GitHub Configuration
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
REPO_NAME=m-agent-project
ORG_OR_USER=your-github-username
```

---

## 任务 5：初始化需求池与任务模板

**目标：** 创建完整的需求池文件，包含示例条目

**Step 1: 完善 `.team/backlog.md`**

```markdown
# 需求池 (Backlog)

## 待处理
| # | 需求描述 | 优先级 | 状态 | 提出者 | 创建时间 |
|---|---------|-------|------|--------|---------|
| - | - | - | - | - | - |

## 进行中
| # | 需求描述 | 优先级 | 状态 | 执行者 | 开始时间 |
|---|---------|-------|------|--------|---------|
| - | - | - | - | - | - |

## 已完成
| # | 需求描述 | 优先级 | 完成时间 | 合并分支 |
|---|---------|-------|---------|---------|
| - | - | - | - | - |

---

## 使用说明

### 添加新需求
在 `backlog.md` 中追加一行，格式如下：
```
| TASK-XXX | {描述} | P1 | 待处理 | {提出者} | {日期} |
```

### 任务流转
待处理 → 进行中（CEO 分配给 Engineer）→ 已完成（CTO Merge 后）

### 优先级定义
- P0: 紧急，影响主流程，需立即处理
- P1: 重要，当前迭代必须完成
- P2: 常规，下一迭代安排
- P3: 探索，可选功能

### task-id 命名规范
- TASK-XXX: 功能任务
- REF-XXX: 重构任务
- FIX-XXX: 修复任务
```
```

---

## 任务 6：编写 Workflow 演示用例

**目标：** 创建一个完整的演示用例，展示从需求到交付的完整流程

**Step 1: 创建 `.team/workflow-demo.md`**

```markdown
# Workflow 演示用例

## 场景：为一个示例项目添加用户注册功能

---

### Step 1: CEO 接收需求（用户输入）

```
用户: 我想给项目加一个用户注册功能，包含用户名、邮箱、密码三个字段
```

CEO 写入 backlog.md:
```
| TASK-001 | 用户注册功能 | P1 | 待处理 | 用户 | 2026-03-24 |
```

---

### Step 2: CEO 调度 CPO + CTO

CEO 并行通知:
- CPO: 请为 TASK-001 编写规格说明
- CTO: 请评估 TASK-001 的技术可行性

---

### Step 3: CPO 编写 Spec

CPO 创建 `.team/specs/TASK-001.md`:
```markdown
# Spec: 用户注册功能

## Task ID
TASK-001

## User Story
作为新用户，我希望能够注册账号，以便使用平台服务。

## 功能描述
- 输入: 用户名（3-20字符）、邮箱（有效格式）、密码（8位以上）
- 处理: 验证格式，密码加密存储，写入数据库
- 输出: 注册成功提示 / 错误信息

## 边界情况
- [ ] 用户名已被注册 -> 提示"用户名已存在"
- [ ] 邮箱格式错误 -> 提示"邮箱格式不正确"
- [ ] 密码强度不足 -> 提示"密码至少8位"

## 验收标准
- [ ] 有效输入可以成功注册
- [ ] 无效输入给出明确错误提示
- [ ] 密码明文不存储
```

---

### Step 4: CTO 评估

CTO 在 `.team/decisions/log.md` 记录:
```
## TASK-001 技术决策
- 决策者: CTO
- 日期: 2026-03-24
- 决策: 使用 bcrypt 加密密码，使用 SQLite 作为初期数据库
- 分支策略: feature/TASK-001 -> main
```

---

### Step 5: Engineer 实现

```bash
git checkout -b feature/TASK-001
# 实现代码...
git add . && git commit -m "feat: add user registration (#TASK-001)"
git push -u origin feature/TASK-001
gh pr create --title "feat: 用户注册功能 (#TASK-001)" --base main
```

---

### Step 6: CTO Review

CTO 创建 `.team/reviews/PR-TASK-001.md`:
```markdown
# PR Review: feature/TASK-001

## 结论: ✅ 批准 Merge

- 代码结构清晰
- 密码使用 bcrypt 加密 ✓
- 有基本的输入验证 ✓
- 错误处理完整 ✓

可合并。
```

---

### Step 7: CEO 完成并汇报

CEO 更新 backlog.md:
```
| TASK-001 | 用户注册功能 | P1 | 已完成 | 2026-03-24 | feature/TASK-001 |
```

向用户汇报:
```
✅ TASK-001 用户注册功能已完成
- 分支: feature/TASK-001 -> main
- PR 已合并
- 包含功能: 用户名/邮箱/密码注册 + 验证
- CTO Review: 通过
```

---

## 完整循环
```
用户触发需求 → CEO 拆解 → CPO 写 Spec → CTO 评审
    → Engineer 实现 → CTO Review → Merge → CEO 汇报
    → 用户评估 → 下一轮需求
```
```

---

## 任务 7：创建 Agent Teams 启动脚本

**目标：** 提供一键启动团队协作的脚本

**Step 1: 创建 `start-team.sh`**

```bash
#!/usr/bin/env bash
# Multi-Agent Team 启动脚本
# 用法: bash start-team.sh [role]
# 不带参数时显示菜单

set -e

TEAM_DIR=".team"
PROMPTS_DIR="$TEAM_DIR/prompts"

show_menu() {
    echo "=== Multi-Agent Team 启动器 ==="
    echo "请选择启动的角色:"
    echo "  1) CEO     - 主编排者（接收需求，调度团队）"
    echo "  2) CTO     - 技术评审（Review 代码，管理分支）"
    echo "  3) CPO     - 产品定义（编写规格说明）"
    echo "  4) Researcher - 需求生成（主动发现需求）"
    echo "  5) Engineer - 代码实现（领取任务，写代码）"
    echo "  6) 初始化团队 - 首次使用时执行"
    echo "  q) 退出"
}

init_team() {
    echo "检查 .team/ 目录..."
    if [ ! -d "$TEAM_DIR" ]; then
        echo "错误: .team/ 目录不存在，请先运行任务 2"
        exit 1
    fi
    if [ ! -d "$PROMPTS_DIR" ]; then
        echo "错误: $PROMPTS_DIR 不存在，请先运行任务 3"
        exit 1
    fi
    echo "✅ 团队环境检查通过"
    echo ""
    echo "下一步: 在 Claude Code 中使用 /teams 命令加载角色"
    echo "示例: /teams --prompt-file .team/prompts/ceo.md"
}

case "${1:-}" in
    1|ceo)
        echo "启动 CEO Agent..."
        claude --prompt-file "$PROMPTS_DIR/ceo.md"
        ;;
    2|cto)
        echo "启动 CTO Agent..."
        claude --prompt-file "$PROMPTS_DIR/cto.md"
        ;;
    3|cpo)
        echo "启动 CPO Agent..."
        claude --prompt-file "$PROMPTS_DIR/cpo.md"
        ;;
    4|researcher)
        echo "启动 Researcher Agent..."
        claude --prompt-file "$PROMPTS_DIR/researcher.md"
        ;;
    5|engineer)
        echo "启动 Engineer Agent..."
        claude --prompt-file "$PROMPTS_DIR/engineer.md"
        ;;
    6|"初始化团队"|init)
        init_team
        ;;
    ""|q|quit)
        show_menu
        ;;
    *)
        echo "未知选项: $1"
        show_menu
        exit 1
        ;;
esac
```

> **注意:** Claude Code Teams 的实际启动命令可能需要根据 CLI 版本调整，上面的 `/teams --prompt-file` 是示意用法

---

## 任务 8：创建 README

**Step 1: 创建 `README.md`**

```markdown
# Multi-Agent Team 自动开发系统

基于 Claude Code Agent Teams 的多角色协作开发系统。CEO/CTO/CPO/Researcher/Engineer Agent 协同工作，通过共享文件目录通信，实现需求的自动接收、拆解、实现、Review 和 Merge。

## 团队角色

| 角色 | 职责 |
|------|------|
| **CEO** | 接收需求、拆解任务、调度团队、汇报进度 |
| **CTO** | 技术评审、代码 Review、Git 管理（Merge/Rebase）|
| **CPO** | 需求细化、规格说明（Spec）编写、验收标准制定 |
| **Researcher** | 代码扫描、测试分析、主动生成需求 backlog |
| **Engineer** | 领取任务、代码实现、响应 Review |

## 快速开始

### 1. 环境要求
- Claude Code CLI
- Git
- GitHub CLI (`gh`)
- GitHub Personal Access Token (拥有 repo 权限)

### 2. 初始化

```bash
# 设置 GitHub Token
export GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
export REPO_NAME=your-repo-name
export ORG_OR_USER=your-github-username

# 创建 GitHub 仓库
bash scripts/github-setup.sh create-repo
```

### 3. 启动团队

```bash
# 启动 CEO（主会话，用户直接对话）
bash start-team.sh ceo

# 启动 CTO（独立会话）
bash start-team.sh cto

# 启动 CPO（独立会话）
bash start-team.sh cpo

# 启动 Engineer（独立会话）
bash start-team.sh engineer
```

### 4. 典型工作流

```
用户 → CEO → CPO 写 Spec → CTO 评审 → Engineer 实现
    → CTO Review → Merge → CEO 汇报 → 用户评估
```

## 项目结构

```
.
├── .team/                 # 团队共享工作区
│   ├── backlog.md        # 需求池
│   ├── tasks/            # 任务状态
│   ├── specs/            # CPO 规格说明
│   ├── reviews/          # CTO Review 意见
│   ├── decisions/       # 决策记录
│   └── prompts/         # Agent 角色定义
├── docs/plans/           # 设计文档和计划
├── scripts/              # 辅助脚本
└── start-team.sh         # 团队启动脚本
```

## GitHub 集成

```bash
# 创建新分支
bash scripts/github-setup.sh create-branch feature/TASK-001

# 合并分支
bash scripts/github-setup.sh merge-branch feature/TASK-001 main
```

## 设计文档

- [系统设计](./docs/plans/2026-03-24-multi-agent-team-design.md)
- [实现计划](./docs/plans/2026-03-24-multi-agent-implementation.md)
```

---

## 验证步骤

完成所有任务后，验证清单：

- [ ] `.team/` 目录结构完整
- [ ] 5 个角色 Prompt 文件存在且内容完整
- [ ] `backlog.md` 可正常追加内容
- [ ] `workflow-demo.md` 演示了完整流程
- `scripts/github-setup.sh` 可执行
- `start-team.sh` 可执行
- README.md 清晰可读
- GitHub 仓库创建成功（如果 Token 已配置）
```
