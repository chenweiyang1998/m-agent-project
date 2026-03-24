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
