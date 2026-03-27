#!/bin/bash
# start-harness.sh - 启动 Magent Harness

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}"
echo "=========================================="
echo "  Magent Harness - 24/7 无人值守迭代系统"
echo "=========================================="
echo -e "${NC}"

# 检查 Python
if ! command -v python &> /dev/null; then
    echo -e "${RED}错误: 需要 Python 3.8+${NC}"
    exit 1
fi

# 检查依赖
echo -e "${YELLOW}检查依赖...${NC}"
python -c "from harness import *" 2>/dev/null || {
    echo -e "${RED}错误: Harness 模块未安装或导入失败${NC}"
    echo "请确保在项目根目录运行"
    exit 1
}

echo -e "${GREEN}依赖检查通过${NC}"

# 解析参数
if [ "$1" == "--interactive" ] || [ "$1" == "-i" ]; then
    echo -e "${YELLOW}启动交互式模式...${NC}"
    python main.py --interactive
elif [ -n "$1" ] && [ -n "$2" ]; then
    PROJECT="$1"
    REQUIREMENT="$2"
    MAX_ITER="${3:-10}"

    echo -e "${YELLOW}启动项目: ${PROJECT}${NC}"
    echo -e "需求: ${REQUIREMENT}"
    echo -e "最大迭代: ${MAX_ITER}"
    echo ""

    python main.py --project "$PROJECT" --requirement "$REQUIREMENT" --max-iterations "$MAX_ITER"
else
    echo -e "${YELLOW}用法:${NC}"
    echo "  ./start-harness.sh --interactive"
    echo "  ./start-harness.sh \"项目名称\" \"需求描述\" [最大迭代次数]"
    echo ""
    echo -e "${YELLOW}示例:${NC}"
    echo "  ./start-harness.sh --interactive"
    echo "  ./start-harness.sh \"博客系统\" \"一个 Markdown 博客系统，支持标签和分类\" 20"
    echo ""
    echo -e "${GREEN}启动交互式模式...${NC}"
    python main.py --interactive
fi
