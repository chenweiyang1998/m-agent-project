"""pytest 全局配置和 fixtures"""
import pytest
import sys
from pathlib import Path

# 确保 src 目录在 Python 路径中
src_path = Path(__file__).parent.parent / "src"
if src_path.exists():
    sys.path.insert(0, str(src_path))


@pytest.fixture
def sample_data():
    """示例 fixture，供测试使用"""
    return {"key": "value"}


@pytest.fixture
def empty_data():
    """空数据 fixture"""
    return {}
