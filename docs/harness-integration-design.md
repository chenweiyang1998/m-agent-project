# Harness 与 Agent Team 集成设计

## 当前架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Claude Code CLI                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Agent Team (.team/prompts/)             │   │
│  │  CEO → CPO → Tester → Engineer → CTO               │   │
│  └─────────────────────────────────────────────────────┘   │
│                          ↓                                  │
│                    文件通信 (.team/)                         │
└─────────────────────────────────────────────────────────────┘
```

## 集成后架构

```
┌─────────────────────────────────────────────────────────────┐
│                    Magent Runtime (Python)                   │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐    │
│  │              Harness Core                            │    │
│  │  Checkpoint | Token Budget | Activity Logger        │    │
│  │  Context Store | Iteration Engine                   │    │
│  └──────────────────────────────────────────────────────┘    │
│                          ↓                                   │
│  ┌──────────────────────────────────────────────────────┐    │
│  │              Agent Team Runner                       │    │
│  │  启动 Claude Code → 注入 Harness 上下文 → 捕获结果   │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                          ↓
        ┌───────────────────────────────────────┐
        │         Claude Code CLI                │
        │  CEO → CPO → Tester → Engineer → CTO  │
        └───────────────────────────────────────┘
```

## 集成方案

### 方案 1：Harness 状态注入到 Agent（推荐）

通过 prompt 注入，让 Agent Team 自管理 Harness 状态：

```
Python Harness                          Agent Team
     │                                       │
     ├── 生成 context 文件 ─────────────────→│ 读取上下文
     │                                       │ 执行迭代
     ├── 监控活动 ────────────────────────→│ 记录活动
     │                                       │
     └── 恢复/保存状态 ←───────────────────│ 写入状态
```

### 方案 2：Subprocess 控制 Claude Code

Python 完全控制 Claude CLI 生命周期：

```
Python Runtime                           Claude Code
     │                                       │
     ├── subprocess.run("claude ...")        │
     │                                       │
     ├── 注入 system prompt + context        │
     │                                       │
     ├── 捕获 stdout/stderr                  │
     │                                       │
     └── 解析结果 → 更新 Harness 状态        │
```

---

## 实施步骤

### Step 1: 创建 Harness Agent Runner

```python
# harness/agent_runner.py

class AgentRunner:
    """在 Harness 控制下运行 Agent Team"""

    def __init__(
        self,
        project_id: str,
        harness_context: dict,
    ):
        self.project_id = project_id
        self.harness_context = harness_context
        self.activity_logger = ...

    def run_iteration(
        self,
        instruction: str,
    ) -> IterationResult:
        """运行一次迭代"""

        # 1. 构建 prompt（注入 Harness 上下文）
        prompt = self._build_prompt(instruction)

        # 2. 调用 Claude Code
        result = self._execute_claude(prompt)

        # 3. 解析结果
        parsed = self._parse_result(result)

        # 4. 记录活动
        self.activity_logger.log(...)

        # 5. 更新状态
        return IterationResult(...)

    def _build_prompt(self, instruction: str) -> str:
        """构建包含 Harness 上下文的 prompt"""
        return f"""
[运行上下文]
项目: {self.project_id}
当前迭代: {self.harness_context['iteration']}
Token 使用: {self.harness_context['tokens_used']}
近期缺陷: {self.harness_context['recent_defects']}

{instruction}

[完成后]
1. 更新 .team/backlog.md
2. 更新 .team/ITERATION_ISSUES.md（如有缺陷）
3. 报告迭代结果
"""
```

### Step 2: 创建状态同步机制

```python
# harness/state_sync.py

class StateSync:
    """Harness 与 Agent Team 状态同步"""

    def __init__(self, project_path: str):
        self.project_path = project_path

    def load_agent_state(self) -> dict:
        """从 Agent Team 加载状态"""
        return {
            "backlog": self._read_file(".team/backlog.md"),
            "active_tasks": self._read_file(".team/tasks/active.md"),
            "iteration_issues": self._read_file(".team/ITERATION_ISSUES.md"),
        }

    def save_harness_context(self, context: dict):
        """保存 Harness 上下文供 Agent 读取"""
        context_file = f"{self.project_path}/.team/harness_context.json"
        with open(context_file, "w") as f:
            json.dump(context, f, ensure_ascii=False, indent=2)

    def extract_defects(self) -> list[Defect]:
        """从 ITERATION_ISSUES.md 提取缺陷"""
        issues = self._read_file(".team/ITERATION_ISSUES.md")
        return self._parse_defects(issues)
```

### Step 3: 创建主入口

```python
# main.py

from harness import (
    CheckpointManager,
    ActivityLogger,
    ContextStore,
    TokenBudgetManager,
    TokenBudget,
)
from harness.agent_runner import AgentRunner

def main(project_id: str, requirement: str):
    # 初始化 Harness
    storage = Path(f"./harness_data/{project_id}")

    checkpoint_mgr = CheckpointManager(storage / "checkpoints")
    logger = ActivityLogger(storage / "logs", project_id=project_id)
    context_store = ContextStore(storage / "context")
    token_budget = TokenBudgetManager(
        TokenBudget(),
        storage / "budget",
        enabled=False,  # 已禁用
    )

    # 创建 Agent Runner
    runner = AgentRunner(
        project_id=project_id,
        harness_context={
            "iteration": 0,
            "tokens_used": 0,
            "recent_defects": [],
        },
    )

    # 运行项目
    print(f"开始项目: {project_id}")
    print(f"需求: {requirement}")

    result = runner.run_iteration(f"""
请开发项目: {requirement}

流程：
1. CEO 接收需求 → 转交 CPO
2. CPO 苏格拉底式沟通 → 完善 ProductSpec
3. CEO 分配任务 → Tester → Engineer → CTO
4. 迭代直到交付
5. CPO 最终验收
""")

    print(f"项目完成: {result}")
```

---

## 文件结构（集成后）

```
m_agent_test/
├── .team/
│   ├── prompts/           # Agent 角色定义
│   ├── tasks/             # 任务管理
│   ├── harness_context.json  # Harness 上下文（运行时生成）
│   └── ITERATION_ISSUES.md   # 缺陷记录
│
├── harness/
│   ├── agent_runner.py    # Agent 执行器（新增）
│   ├── state_sync.py       # 状态同步（新增）
│   ├── ...
│
├── main.py                # 主入口（新增）
└── start-harness.sh        # 启动脚本（新增）
```

---

## 运行方式（集成后）

```bash
# 方式 1：命令行
python main.py --project "我的博客系统" --requirement "一个 Markdown 博客系统"

# 方式 2：交互式
python main.py --interactive

# 方式 3：持续运行
python main.py --daemon --project "待办森林"
```

---

## 实现优先级

| 优先级 | 组件 | 工作量 |
|--------|------|--------|
| P0 | AgentRunner | 2h |
| P0 | StateSync | 1h |
| P0 | main.py | 1h |
| P1 | start-harness.sh | 0.5h |
| P2 | 完整测试 | 2h |
