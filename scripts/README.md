# Scripts 目录

本目录包含项目辅助脚本。

## 脚本列表

### github-setup.sh

GitHub 集成辅助脚本，提供仓库创建、分支管理和合并功能。

#### 功能

| 命令 | 说明 |
|------|------|
| `create-repo` | 创建新 GitHub 仓库 |
| `create-branch <name>` | 创建新分支并推送到远程 |
| `merge-branch <src> [dst]` | 创建 PR 并合并分支（默认目标为 main） |

#### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `GITHUB_TOKEN` | GitHub Personal Access Token（需要 repo 权限） | （必填） |
| `REPO_NAME` | 仓库名称 | `m-agent-project` |
| `ORG_OR_USER` | GitHub 组织或用户名 | （必填） |

#### 使用示例

```bash
# 设置环境变量
export GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
export REPO_NAME=my-project
export ORG_OR_USER=my-username

# 创建 GitHub 仓库
bash scripts/github-setup.sh create-repo

# 创建新分支
bash scripts/github-setup.sh create-branch feature/TASK-001

# 合并分支（将 feature/TASK-001 合并到 main）
bash scripts/github-setup.sh merge-branch feature/TASK-001 main
```

#### 前置要求

- GitHub CLI (`gh`) 已安装并认证
- `GITHUB_TOKEN` 环境变量已设置
