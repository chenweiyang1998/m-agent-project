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
│   ├── prompts/         # Agent 角色定义
│   └── workflow-demo.md # 工作流演示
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
