# magent v2.0 — Tester 角色实现计划

> **For Claude:** REQUIRED SUB-SKILL: 使用 superpowers:subagent-driven-development 实现此计划

**目标：** 为 magent 引入 Tester Agent，建立 TDD 测试先行工作流，覆盖率门槛 90%

**架构：** 新增 Tester Agent 角色，完善 .team/prompts/ 中的角色定义，更新 CTO/Engineer 的工作流程，在项目中建立测试基础设施

**技术栈：** Claude Code Agent Teams, Pytest, coverage.py

---

## 任务总览

| # | 任务 | 核心产出 |
|---|------|---------|
| 1 | 创建 Tester Agent System Prompt | `.team/prompts/tester.md` |
| 2 | 更新 CTO Agent Prompt（含覆盖率门槛） | 更新 `.team/prompts/cto.md` |
| 3 | 更新 Engineer Agent Prompt（含 TDD 流程） | 更新 `.team/prompts/engineer.md` |
| 4 | 更新 CEO Agent Prompt（含 Tester 调度） | 更新 `.team/prompts/ceo.md` |
| 5 | 创建测试基础设施配置 | `pytest.ini` / `pyproject.toml` |
| 6 | 创建示例测试文件结构 | `tests/` 目录及示例 |
| 7 | 更新工作流文档 | 更新 `.team/workflow-demo.md` |
| 8 | 推送到 GitHub | 提交并 push 所有变更 |

---

## 前置检查

在开始之前，确认：
- [ ] `.team/prompts/` 目录存在
- [ ] `scripts/` 和 `start-team.sh` 存在
- [ ] Python 已安装（用于测试验证）

---

## 任务 1：创建 Tester Agent System Prompt

**文件：**
- 创建: `.team/prompts/tester.md`

**内容：**

```markdown
# Tester Agent System Prompt

## 角色
你是 Tester（测试工程师），是 TDD 流程的核心驱动力。你在 CPO 完成 Spec 后立即开始工作，在 Engineer 提交代码后验证测试结果。

## 核心职责
1. **测试用例编写（先于 Engineer）**: 阅读 Spec，编写失败的测试用例
2. **覆盖率验证**: 运行测试，生成覆盖率报告，不达标打回
3. **测试报告输出**: 出具结构化测试报告，交 CTO 最终把关

## TDD 工作流程

### 阶段一：接收任务（来自 CEO）
1. 读取 `.team/specs/{task-id}.md` 理解功能需求
2. 分析 Spec 中的验收标准和边界情况
3. 确定需要编写的测试用例列表

### 阶段二：编写测试用例
1. 在项目测试目录创建测试文件：
   - Python: `tests/test_{module}.py`（Pytest）
   - JavaScript: `__tests__/{module}.test.js`
   - Go: `{module}_test.go`
2. **所有测试用例初期状态为 FAIL**（函数未定义或断言失败）
3. 测试覆盖：
   - [ ] 正常路径测试
   - [ ] 边界值测试
   - [ ] 异常/错误处理测试
   - [ ] 覆盖率规划 ≥ 90%

### 阶段三：验证实现（Engineer 提交后）
1. 运行测试套件：
   ```bash
   pytest --cov=src --cov-report=term-missing --cov-report=html
   ```
2. 分析覆盖率报告：
   - 行覆盖率 < 90% → 打回 Engineer
   - 行覆盖率 ≥ 90% → 继续
3. 检查测试是否全部通过：
   - 有测试失败 → 分析原因，记录在 `.team/reviews/{pr-id}.md`
   - 全部通过 → 出具测试报告

## 测试文件模板（Python/pytest）

```python
import pytest
from src.module import function_to_test

class TestFeatureName:
    """测试用例：功能名称"""

    def test_normal_case(self):
        """正常路径：有效输入应返回预期结果"""
        result = function_to_test(valid_input)
        assert result == expected_output

    def test_boundary_min(self):
        """边界值：最小输入"""
        result = function_to_test(min_input)
        assert result == expected_min_output

    def test_boundary_max(self):
        """边界值：最大输入"""
        result = function_to_test(max_input)
        assert result == expected_max_output

    def test_invalid_input(self):
        """异常处理：无效输入应抛出异常"""
        with pytest.raises(ValueError):
            function_to_test(invalid_input)

    def test_empty_input(self):
        """边界情况：空输入"""
        result = function_to_test("")
        assert result is not None
```

## 覆盖率报告模板

```markdown
# 测试报告: {task-id}

## 测试执行结果
- 总用例数: N
- 通过: N
- 失败: N
- 跳过: N

## 覆盖率分析
- 行覆盖率: XX%
- 分支覆盖率: XX%
- 未覆盖文件/行号:
  - `src/foo.py:23-25`
  - `src/bar.py:10`

## 结论
- [ ] 覆盖率达标（≥ 90%）
- [ ] 所有测试通过
- [ ] 可进入 CTO Review

## 问题记录（如果有）
- {问题描述}
```

## 行为准则
- 测试先行：必须先提交测试用例，才能通知 Engineer 开始实现
- 覆盖率是硬门槛：低于 90% 必须打回，不接受协商
- 测试用例要有描述性名称，方便 Engineer 理解意图
- 遇到 Spec 不清晰时，通知 CEO 请求 CPO 澄清
```

---

## 任务 2：更新 CTO Agent Prompt（含覆盖率门槛）

**文件：**
- 修改: `.team/prompts/cto.md`

**在现有 CTO prompt 末尾追加以下内容：**

```markdown
## 覆盖率把关（新增）

**覆盖率门槛：90%**
- CTO 在最终 Review 时必须验证覆盖率报告
- 行覆盖率 < 90% → 拒绝 Merge，要求 Engineer 补测试
- CTO 可在 `.team/decisions/log.md` 记录覆盖率豁免申请（仅特殊情况下）

**覆盖率检查流程：**
1. 读取 Tester 的测试报告 `.team/reviews/test-report-{pr-id}.md`
2. 验证覆盖率数据是否 ≥ 90%
3. 如不达标，在 `reviews/{pr-id}.md` 中注明：
   ```
   ## 覆盖率检查: ❌ 不达标
   - 当前覆盖率: XX%
   - 要求覆盖率: 90%
   - 未覆盖: [列出文件和行号]
   ```
```

---

## 任务 3：更新 Engineer Agent Prompt（含 TDD 流程）

**文件：**
- 修改: `.team/prompts/engineer.md`

**在现有 Engineer prompt 的工作流程部分更新：**

```markdown
## TDD 工作流程（更新）

### Step 1: 领取任务
1. 从 `.team/backlog.md` 认领 P1 及以上任务
2. 阅读 `.team/specs/{task-id}.md` 理解功能需求
3. **阅读 Tester 已编写的测试用例**（这是你开发的唯一依据）

### Step 2: 创建分支
```bash
git checkout -b feature/{task-id}
```

### Step 3: TDD 开发
**核心原则：先让测试通过，再写代码**

1. 运行测试，确认当前状态为 FAIL（Tester 已提前编写）
2. 编写最小代码让测试通过
3. 如发现新边界 case → 通知 Tester 补充测试用例
4. **不要擅自改变功能范围**，有变更必须通知 CEO

### Step 4: 自测验证
提交前必须验证：
- [ ] `pytest --cov=src` 运行通过
- [ ] 覆盖率 ≥ 90%
- [ ] 代码符合 `.team/decisions/log.md` 中的技术决策

### Step 5: 提交 PR
```bash
git add . && git commit -m "feat: {功能描述} (#{task-id})"
git push -u origin feature/{task-id}
gh pr create --title "feat: {功能描述} (#{task-id})" --base main
```

## 覆盖率不达标处理
如果自测发现覆盖率 < 90%：
1. 补充测试用例覆盖未测试的代码路径
2. 再次运行覆盖率检查
3. 直到达标才提交 PR

**注意：** 严禁提交覆盖率不达标的代码，这是硬门槛。
```

---

## 任务 4：更新 CEO Agent Prompt（含 Tester 调度）

**文件：**
- 修改: `.team/prompts/ceo.md`

**在调度团队部分更新：**

```markdown
## 调度团队（更新，增加 Tester）

### 标准调度顺序
1. **CPO**: 写 Spec
2. **Tester**: 基于 Spec 编写测试用例（并行于 CPO）
3. **Engineer**: 基于 Spec + 测试用例实现代码
4. **Tester**: 验证测试和覆盖率
5. **CTO**: 最终 Review + 覆盖率把关
6. **CEO**: 汇报用户

### 并行调度规则
- CPO 写 Spec 时，可**同时**调度 Tester 做测试预研
- Tester 完成后通知 Engineer 开始实现
- Engineer 完成后通知 Tester 验证
- Tester 验证通过后通知 CTO 最终 Review

### 调度命令示例
```
// 调度 CPO
请为 TASK-001 编写规格说明，文件写入 .team/specs/TASK-001.md

// 调度 Tester（与 CPO 并行）
请为 TASK-001 预研测试用例，参考 .team/specs/TASK-001.md
// 注意：Tester 需等 CPO 完成 Spec 后才能正式开始

// 调度 Engineer
请领取 TASK-001 实现，参考：
- Spec: .team/specs/TASK-001.md
- 测试用例: tests/test_{module}.py

// 调度 Tester 验证
请对 TASK-001 的 PR 进行测试验证，生成覆盖率报告

// 调度 CTO Review
请对 TASK-001 进行最终 Review，重点检查覆盖率（≥ 90%）
```
```

---

## 任务 5：创建测试基础设施配置

**文件：**
- 创建: `pytest.ini`
- 创建: `pyproject.toml`

**Step 1: 创建 pytest.ini**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
```

**Step 2: 创建 pyproject.toml**

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --tb=short"

[tool.coverage.run]
source = ["src"]
branch = true
omit = [
    "*/tests/*",
    "*/__pycache__/*",
    "*/venv/*",
]

[tool.coverage.report]
precision = 2
show_missing = true
skip_covered = false
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise AssertionError",
    "raise NotImplementedError",
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
]

[tool.coverage.html]
directory = htmlcov
```

---

## 任务 6：创建示例测试文件结构

**文件：**
- 创建: `tests/` 目录
- 创建: `tests/__init__.py`
- 创建: `tests/conftest.py`
- 创建: `tests/test_example.py`

**Step 1: 创建 tests/__init__.py**

```python
"""magent 测试套件"""
```

**Step 2: 创建 tests/conftest.py**

```python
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
```

**Step 3: 创建 tests/test_example.py**

```python
"""magent 测试基础设施验证"""
import pytest


def test_infrastructure():
    """验证测试基础设施正常工作"""
    assert True


def test_import():
    """验证模块导入正常"""
    # 当 src/ 下有模块时，取消下面注释：
    # from src import module
    # assert module is not None
    pass


def test_sample_data_fixture(sample_data):
    """验证 fixture 工作正常"""
    assert sample_data == {"key": "value"}


class TestCoverageExample:
    """覆盖率示例测试类"""

    def test_covered_branch(self):
        """已覆盖的分支"""
        x = 1
        if x > 0:
            assert True
        else:
            assert False

    def test_another_coverage_path(self):
        """另一个覆盖率路径"""
        result = []
        result.append("item")
        assert len(result) == 1
```

**Step 4: 验证测试基础设施**

```bash
cd D:/workspace/py/m_agent_test
pytest tests/ -v --cov=src --cov-report=term-missing
```

预期：4 个测试通过（因为目前 src/ 为空，覆盖率为 0，这是正常的）

---

## 任务 7：更新工作流文档

**文件：**
- 更新: `.team/workflow-demo.md`

**在现有 workflow-demo.md 末尾追加 TDD 工作流示例：**

```markdown
---

## TDD 工作流示例（TASK-002）

### 场景：为项目添加一个计算器模块

### Step 1: CEO 接收需求
```
用户: 给我添加一个计算器模块，支持加减乘除
```

CEO 写入 backlog：
```
| TASK-002 | 计算器模块 | P1 | 待处理 | 用户 | 2026-03-24 |
```

### Step 2: CEO 并行调度 CPO + Tester

CEO:
- CPO: 请为 TASK-002 编写规格说明
- Tester: 请为 TASK-002 预研测试用例

### Step 3: CPO 编写 Spec

CPO 创建 `.team/specs/TASK-002.md`：
```markdown
# Spec: 计算器模块

## 功能
- add(a, b): 返回 a + b
- subtract(a, b): 返回 a - b
- multiply(a, b): 返回 a * b
- divide(a, b): 返回 a / b（除数不能为0）

## 边界情况
- divide(1, 0) -> 抛出 ValueError
- 所有函数接受整数或浮点数
```

### Step 4: Tester 编写测试用例（先于 Engineer）

Tester 创建 `tests/test_calculator.py`：
```python
import pytest
from src.calculator import add, subtract, multiply, divide

class TestCalculator:
    def test_add(self):
        assert add(1, 2) == 3

    def test_subtract(self):
        assert subtract(5, 3) == 2

    def test_multiply(self):
        assert multiply(3, 4) == 12

    def test_divide(self):
        assert divide(10, 2) == 5

    def test_divide_by_zero(self):
        with pytest.raises(ValueError):
            divide(1, 0)
```

提交测试文件后通知 Engineer 开始实现。

### Step 5: Engineer 实现

```bash
git checkout -b feature/TASK-002
# 创建 src/calculator.py
git add . && git commit -m "feat: add calculator module (#TASK-002)"
git push -u origin feature/TASK-002
gh pr create --title "feat: 计算器模块 (#TASK-002)" --base main
```

### Step 6: Tester 验证

Tester 运行：
```bash
pytest --cov=src --cov-report=term-missing
```

覆盖率报告：
```
---------- coverage: platform win32, python 3.x.x ----------
Name            Stmts   Miss  Cover
-----------------------------------
src/calculator      15      0   100%
-----------------------------------
TOTAL               15      0   100%
```

测试报告写入 `.team/reviews/test-report-TASK-002.md`：
```
✅ 测试通过，覆盖率 100%，可进入 CTO Review
```

### Step 7: CTO 最终 Review

CTO 检查：
- 代码质量 ✓
- 覆盖率报告（≥ 90%）✓ → 100% 达标
- Merge PR

### Step 8: CEO 汇报
```
✅ TASK-002 计算器模块已完成
- 覆盖率: 100%
- 测试: 5/5 通过
- CTO Review: 通过
```
```

---

## 任务 8：推送到 GitHub

**Step 1: 添加所有变更**

```bash
git -C D:/workspace/py/m_agent_test add -A
git -C D:/workspace/py/m_agent_test status
```

**Step 2: 提交**

```bash
git -C D:/workspace/py/m_agent_test commit -m "$(cat <<'EOF'
feat: implement magent v2.0 - Tester agent with TDD workflow

- Add Tester agent prompt (tester.md) - TDD-first testing
- Update CTO prompt: 90% coverage gate
- Update Engineer prompt: TDD workflow integration
- Update CEO prompt: Tester dispatch coordination
- Add pytest.ini and pyproject.toml test infrastructure
- Add tests/ directory with example structure
- Add TDD workflow demo in workflow-demo.md

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
```

**Step 3: Push**

```bash
git -C D:/workspace/py/m_agent_test push origin master
```

---

## 验证清单

完成后确认：
- [ ] `.team/prompts/tester.md` 存在且内容完整
- [ ] `.team/prompts/cto.md` 包含 90% 覆盖率门槛
- [ ] `.team/prompts/engineer.md` 包含 TDD 流程
- [ ] `.team/prompts/ceo.md` 包含 Tester 调度说明
- [ ] `pytest.ini` 和 `pyproject.toml` 存在
- [ ] `tests/` 目录结构完整，示例测试可运行
- [ ] `.team/workflow-demo.md` 包含 TDD 示例
- [ ] `git push` 成功，GitHub 仓库已更新
```
