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
