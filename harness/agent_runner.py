"""
Agent Runner - 在 Harness 控制下运行 Agent Team
通过 Claude Code CLI 执行 Agent 协作
"""
import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Callable

from .activity_logger import ActivityLogger, AgentType, ActionType
from .context_store import WorkingMemory
from .state_sync import StateSync, IterationState


@dataclass
class RunnerConfig:
    """Runner 配置"""
    claude_path: str = "claude"  # Claude CLI 路径
    model: str = "sonnet"        # 使用模型
    timeout_seconds: int = 1800   # 单次迭代超时（30分钟）
    max_retries: int = 3         # 最大重试次数


@dataclass
class IterationResult:
    """迭代执行结果"""
    iteration: int
    success: bool
    completed_tasks: list[str] = field(default_factory=list)
    pending_tasks: list[str] = field(default_factory=list)
    defects_found: list[dict] = field(default_factory=list)
    tokens_used: int = 0
    duration_seconds: int = 0
    output: str = ""
    error: str = ""


class AgentRunner:
    """
    Agent Team 执行器

    功能：
    - 通过 Claude Code CLI 运行 Agent Team
    - 注入 Harness 上下文到 prompt
    - 捕获执行结果和状态
    - 自动重试失败的迭代
    """

    def __init__(
        self,
        project_path: str | Path,
        config: Optional[RunnerConfig] = None,
        activity_logger: Optional[ActivityLogger] = None,
    ):
        self.project_path = Path(project_path)
        self.config = config or RunnerConfig()
        self.activity_logger = activity_logger
        self.state_sync = StateSync(project_path)

        # 回调函数
        self.on_iteration_start: Optional[Callable] = None
        self.on_iteration_complete: Optional[Callable] = None
        self.on_error: Optional[Callable] = None

    def initialize_project(self, project_name: str) -> None:
        """
        初始化项目结构

        Args:
            project_name: 项目名称
        """
        # 确保目录存在
        self.project_path.mkdir(parents=True, exist_ok=True)
        self.state_sync.ensure_team_dir()

        # 创建初始 README
        readme = self.project_path / "README.md"
        if not readme.exists():
            with open(readme, "w", encoding="utf-8") as f:
                f.write(f"# {project_name}\n\n")

        # 初始化 Harness 上下文
        self.state_sync.save_harness_context(
            iteration=0,
            tokens_used=0,
            recent_defects=[],
            current_task="",
            status="init",
        )

        if self.activity_logger:
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.PROJECT_START,
                result=f"项目初始化: {project_name}",
                details={"project_path": str(self.project_path)},
            )

    def run_iteration(
        self,
        iteration: int,
        instruction: str,
    ) -> IterationResult:
        """
        运行一次迭代

        Args:
            iteration: 迭代编号
            instruction: 迭代指令

        Returns:
            迭代结果
        """
        start_time = time.time()
        self.state_sync.ensure_team_dir()

        # 回调
        if self.on_iteration_start:
            self.on_iteration_start(iteration)

        if self.activity_logger:
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.ITERATION_START,
                iteration=iteration,
                result="开始迭代",
                details={"instruction": instruction[:100]},
            )

        try:
            # 构建 prompt
            prompt = self._build_iteration_prompt(iteration, instruction)

            # 执行
            result = self._execute_claude(prompt)

            # 解析结果
            iteration_result = self._parse_result(
                iteration,
                result,
                time.time() - start_time,
            )

            # 更新状态
            self.state_sync.save_harness_context(
                iteration=iteration,
                tokens_used=iteration_result.tokens_used,
                recent_defects=[d["description"] for d in iteration_result.defects_found],
                current_task=",".join(iteration_result.pending_tasks),
                status="running",
            )

            # 保存迭代状态
            self.state_sync.save_iteration_state(IterationState(
                iteration=iteration,
                status="completed" if iteration_result.success else "failed",
                completed_tasks=iteration_result.completed_tasks,
                pending_tasks=iteration_result.pending_tasks,
                defects_found=iteration_result.defects_found,
                tokens_used=iteration_result.tokens_used,
            ))

            if self.activity_logger:
                self.activity_logger.log(
                    agent=AgentType.HARNESS,
                    action=ActionType.ITERATION_COMPLETE,
                    iteration=iteration,
                    result="成功" if iteration_result.success else "失败",
                    tokens=iteration_result.tokens_used,
                    duration_ms=int(iteration_result.duration_seconds * 1000),
                    details={
                        "completed": len(iteration_result.completed_tasks),
                        "pending": len(iteration_result.pending_tasks),
                        "defects": len(iteration_result.defects_found),
                    },
                )

            # 回调
            if self.on_iteration_complete:
                self.on_iteration_complete(iteration, iteration_result)

            return iteration_result

        except Exception as e:
            error_result = IterationResult(
                iteration=iteration,
                success=False,
                error=str(e),
                duration_seconds=int(time.time() - start_time),
            )

            if self.activity_logger:
                self.activity_logger.log(
                    agent=AgentType.HARNESS,
                    action=ActionType.ITERATION_FAILED,
                    iteration=iteration,
                    result=f"错误: {str(e)}",
                )

            if self.on_error:
                self.on_error(iteration, e)

            return error_result

    def run_full_project(
        self,
        requirement: str,
        max_iterations: int = 10,
        project_name: Optional[str] = None,
    ) -> list[IterationResult]:
        """
        运行完整项目

        Args:
            requirement: 项目需求
            max_iterations: 最大迭代次数
            project_name: 项目名称（可选）

        Returns:
            所有迭代结果列表
        """
        # 初始化
        if project_name is None:
            project_name = self._extract_project_name(requirement)

        self.initialize_project(project_name)

        if self.activity_logger:
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.PROJECT_START,
                result=f"开始项目: {project_name}",
                details={"requirement": requirement[:200]},
            )

        # 运行迭代
        results = []
        for i in range(1, max_iterations + 1):
            # 检查是否准备好
            if not self.state_sync.is_project_ready():
                instruction = f"初始化项目并开始开发"
            else:
                instruction = self._generate_next_instruction(i)

            result = self.run_iteration(i, instruction)
            results.append(result)

            # 如果失败，重试
            if not result.success:
                retry_count = 0
                while retry_count < self.config.max_retries and not result.success:
                    retry_count += 1
                    if self.activity_logger:
                        self.activity_logger.log(
                            agent=AgentType.HARNESS,
                            action=ActionType.RETRY,
                            iteration=i,
                            result=f"重试 {retry_count}/{self.config.max_retries}",
                        )
                    result = self.run_iteration(i, f"{instruction} [重试]")
                    results[-1] = result

            # 检查是否完成（通过 CPO 验收）
            if self._check_completion():
                if self.activity_logger:
                    self.activity_logger.log(
                        agent=AgentType.HARNESS,
                        action=ActionType.PROJECT_COMPLETE,
                        iteration=i,
                        result="CPO 验收通过",
                    )
                break

        return results

    def _build_iteration_prompt(
        self,
        iteration: int,
        instruction: str,
    ) -> str:
        """构建迭代 prompt"""
        # 加载 Harness 上下文
        context = self.state_sync.load_harness_context()

        # 加载当前状态
        active_tasks = self.state_sync.load_active_tasks()
        vision = self.state_sync.load_vision()

        prompt = f"""# Harness 上下文

当前迭代: {iteration}
Token 使用: {context.get('tokens_used', 0)}
状态: {context.get('status', 'running')}

## 近期发现的问题
{self._format_defects(context.get('recent_defects', []))}

## 当前任务
{self._format_list(active_tasks)}

## 项目愿景
{vision or '(未定义 - 请先定义项目愿景)'}

---

# 本次迭代指令

{instruction}

---

# 执行要求

1. **开始前**：阅读 `.team/vision.md`（如果存在）了解项目愿景
2. **执行**：按照 Agent Team 流程执行
3. **记录**：如有发现缺陷，立即记录到 `.team/ITERATION_ISSUES.md`
4. **完成后**：
   - 更新 `.team/backlog.md`
   - 更新 `.team/tasks/active.md`
   - 报告本次完成的任务和发现的问题
"""

        return prompt

    def _execute_claude(self, prompt: str) -> str:
        """执行 Claude Code"""
        # 方法1：使用 claude-code CLI（如果可用）
        # 注意：这需要 Claude Code CLI 安装并配置

        # 构造命令
        cmd = [
            self.config.claude_path,
            "-p",  # 使用 prompt 模式
            "--model", self.config.model,
        ]

        try:
            # 尝试执行
            result = subprocess.run(
                cmd,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=self.config.timeout_seconds,
                cwd=str(self.project_path),
            )

            if result.returncode != 0:
                raise RuntimeError(f"Claude CLI error: {result.stderr}")

            return result.stdout

        except FileNotFoundError:
            # Claude CLI 不可用，返回模拟结果
            # 实际使用时应该使用真实 CLI
            return self._simulate_execution(prompt)

        except subprocess.TimeoutExpired:
            raise TimeoutError(f"Iteration timeout after {self.config.timeout_seconds}s")

    def _simulate_execution(self, prompt: str) -> str:
        """
        模拟执行（当 Claude CLI 不可用时）

        实际部署时应使用真实 CLI
        """
        # 简单的模拟返回
        return json.dumps({
            "status": "simulated",
            "message": "Claude CLI not available - simulation mode",
            "completed_tasks": [],
            "pending_tasks": [],
            "defects": [],
        })

    def _parse_result(
        self,
        iteration: int,
        raw_output: str,
        duration: float,
    ) -> IterationResult:
        """解析执行结果"""
        try:
            # 尝试 JSON 解析
            data = json.loads(raw_output)

            return IterationResult(
                iteration=iteration,
                success=True,
                completed_tasks=data.get("completed_tasks", []),
                pending_tasks=data.get("pending_tasks", []),
                defects_found=data.get("defects", []),
                tokens_used=data.get("tokens", 0),
                duration_seconds=int(duration),
                output=raw_output[:5000],
            )

        except json.JSONDecodeError:
            # 非 JSON 输出，尝试从文本提取
            return IterationResult(
                iteration=iteration,
                success=True,
                completed_tasks=self._extract_tasks(raw_output),
                duration_seconds=int(duration),
                output=raw_output[:5000],
            )

    def _generate_next_instruction(self, iteration: int) -> str:
        """生成下一步指令"""
        state = self.state_sync.load_iteration_state()
        backlog = self.state_sync.load_backlog()

        if state and state.pending_tasks:
            pending = state.pending_tasks[0]
            return f"继续开发：{pending}"

        if backlog["items"]:
            next_item = backlog["items"][0]
            return f"实现功能：{next_item.get('feature', '')}"

        return "继续迭代直到交付"

    def _check_completion(self) -> bool:
        """检查是否完成"""
        # 检查 CPO 是否验收通过
        issues = self.state_sync.extract_defects()
        pending_tasks = self.state_sync.load_active_tasks()

        # 没有活跃任务且没有未解决的缺陷，认为完成
        return len(pending_tasks) == 0 and all(
            d.get("status") == "fixed" for d in issues
        )

    def _extract_tasks(self, text: str) -> list[str]:
        """从文本提取任务列表"""
        tasks = []
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith("- [x]") or "完成" in line:
                task = line.replace("- [x]", "").replace("- ", "").strip()
                if task:
                    tasks.append(task)
        return tasks

    def _format_defects(self, defects: list) -> str:
        """格式化缺陷列表"""
        if not defects:
            return "(无)"

        return "\n".join(f"- {d}" for d in defects)

    def _format_list(self, items: list) -> str:
        """格式化列表"""
        if not items:
            return "(无)"

        return "\n".join(f"- {item}" for item in items)

    def _extract_project_name(self, requirement: str) -> str:
        """从需求提取项目名称"""
        # 简单策略：取前几个词
        words = requirement.split()[:3]
        return "".join(w.capitalize() for w in words) or "UntitledProject"

    def get_status(self) -> dict:
        """获取当前状态"""
        context = self.state_sync.load_harness_context()
        active_tasks = self.state_sync.load_active_tasks()
        defects = self.state_sync.extract_defects()

        return {
            "project_path": str(self.project_path),
            "iteration": context.get("iteration", 0),
            "tokens_used": context.get("tokens_used", 0),
            "active_tasks": active_tasks,
            "pending_defects": len(defects),
            "status": context.get("status", "unknown"),
        }
