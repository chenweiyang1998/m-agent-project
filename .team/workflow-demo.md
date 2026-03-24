# Workflow 演示用例

## 场景：为一个示例项目添加用户注册功能

---

### Step 1: CEO 接收需求（用户输入）

用户向 CEO 主会话输入：
> 我想给项目加一个用户注册功能，包含用户名、邮箱、密码三个字段

CEO 写入 `.team/backlog.md`：
```
| TASK-001 | 用户注册功能 | P1 | 待处理 | 用户 | 2026-03-24 |
```

---

### Step 2: CEO 调度 CPO + CTO

CEO 并行通知：
- **CPO**: 请为 TASK-001 编写规格说明
- **CTO**: 请评估 TASK-001 的技术可行性

---

### Step 3: CPO 编写 Spec

CPO 创建 `.team/specs/TASK-001.md`：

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

CTO 在 `.team/decisions/log.md` 记录：

```markdown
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

CTO 创建 `.team/reviews/PR-TASK-001.md`：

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

CEO 更新 `.team/backlog.md`：

```
| TASK-001 | 用户注册功能 | P1 | 已完成 | 2026-03-24 | feature/TASK-001 |
```

CEO 向用户汇报：
```
✅ TASK-001 用户注册功能已完成
- 分支: feature/TASK-001 -> main
- PR 已合并
- 包含功能: 用户名/邮箱/密码注册 + 验证
- CTO Review: 通过
```

---

## 完整循环

用户触发需求 → CEO 拆解 → CPO 写 Spec → CTO 评审
    → Engineer 实现 → CTO Review → Merge → CEO 汇报
    → 用户评估 → 下一轮需求
```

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
