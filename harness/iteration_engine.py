"""
Iteration Engine - 迭代引擎
自动驱动项目交付循环
"""
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional, Callable, Any

from .checkpoint import Checkpoint, CheckpointManager, CheckpointStatus
from .token_budget import TokenBudget, TokenBudgetManager, BudgetCheckResult, BudgetExceededAction
from .activity_logger import ActivityLogger, ActivityRecord, AgentType, ActionType
from .context_store import ContextStore, WorkingMemory


class IterationDecision(Enum):
    """迭代决策"""
    CONTINUE = "continue"       # 继续下一轮
    COMPLETE = "complete"       # 完成交付
    PAUSE = "pause"            # 暂停（等待）
    STOP = "stop"              # 停止


@dataclass
class IterationResult:
    """迭代结果"""
    iteration: int
    decision: IterationDecision
    improvements: float = 0.0   # 改进幅度
    defects_found: list = field(default_factory=list)
    tokens_used: int = 0
    duration_seconds: int = 0
    details: dict = field(default_factory=dict)


@dataclass
class HealthStatus:
    """健康状态"""
    healthy: bool = True
    consecutive_timeouts: int = 0
    last_check: str = ""
    issues: list = field(default_factory=list)


class IterationEngine:
    """
    迭代引擎

    功能：
    - 自动驱动迭代循环
    - 评估 → 决策 → 执行 → 检查
    - 支持暂停/恢复
    - 错误自动处理
    """

    def __init__(
        self,
        checkpoint_manager: CheckpointManager,
        token_budget_manager: TokenBudgetManager,
        activity_logger: ActivityLogger,
        context_store: ContextStore,
        max_iterations: int = 100,
        iteration_timeout_seconds: int = 1800,  # 30 分钟
        max_consecutive_timeouts: int = 3,
    ):
        self.checkpoint_manager = checkpoint_manager
        self.token_budget_manager = token_budget_manager
        self.activity_logger = activity_logger
        self.context_store = context_store

        self.max_iterations = max_iterations
        self.iteration_timeout_seconds = iteration_timeout_seconds
        self.max_consecutive_timeouts = max_consecutive_timeouts

        # 当前状态
        self.project_id: Optional[str] = None
        self.current_iteration: int = 0
        self.health_status = HealthStatus()

        # 回调函数（由外部设置）
        self.on_iteration_start: Optional[Callable] = None
        self.on_iteration_end: Optional[Callable] = None
        self.on_decision: Optional[Callable] = None
        self.on_budget_exceeded: Optional[Callable] = None
        self.on_health_warning: Optional[Callable] = None
        self.on_project_complete: Optional[Callable] = None

        # 迭代开始时间
        self._iteration_start_time: float = 0

    def set_project(self, project_id: str) -> None:
        """设置当前项目"""
        self.project_id = project_id
        self.activity_logger.set_project(project_id)
        self.token_budget_manager.init_project(project_id)

        # 尝试恢复检查点
        checkpoint = self.checkpoint_manager.load_latest(project_id)
        if checkpoint:
            self.current_iteration = checkpoint.iteration
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.CHECKPOINT_LOAD,
                iteration=self.current_iteration,
                result="恢复成功",
                details={"checkpoint_iteration": checkpoint.iteration},
            )
        else:
            self.current_iteration = 0
            # 创建初始检查点
            self.checkpoint_manager.create_initial(project_id)

    def run(
        self,
        project_id: str,
        execute_callback: Callable[[int, WorkingMemory], IterationResult],
    ) -> IterationResult:
        """
        运行迭代循环

        Args:
            project_id: 项目 ID
            execute_callback: 执行回调，接收 (iteration, working_memory) 返回 IterationResult

        Returns:
            最终结果
        """
        self.set_project(project_id)

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.PROJECT_START,
            iteration=0,
            result="开始",
            details={
                "max_iterations": self.max_iterations,
                "timeout_seconds": self.iteration_timeout_seconds,
            },
        )

        while self.current_iteration < self.max_iterations:
            # 1. 检查 Token 预算
            budget_check = self.token_budget_manager.check_budget()
            if not budget_check.allowed:
                self.activity_logger.log(
                    agent=AgentType.HARNESS,
                    action=ActionType.BUDGET_EXCEEDED,
                    iteration=self.current_iteration,
                    result="预算超限",
                    details={
                        "reason": budget_check.reason,
                        "usage_percent": budget_check.usage_percent,
                    },
                )
                if self.on_budget_exceeded:
                    self.on_budget_exceeded(budget_check)
                return IterationResult(
                    iteration=self.current_iteration,
                    decision=IterationDecision.STOP,
                    details={"reason": budget_check.reason},
                )

            # 2. 重置迭代 Token 计数
            self.token_budget_manager.reset_iteration()

            # 3. 开始迭代
            self._iteration_start_time = time.time()
            self.current_iteration += 1

            self.activity_logger.set_iteration(self.current_iteration)
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.ITERATION_START,
                iteration=self.current_iteration,
                result="开始",
            )

            if self.on_iteration_start:
                self.on_iteration_start(self.current_iteration)

            # 4. 加载工作记忆
            working_memory = self.context_store.load_working_memory(project_id)
            if not working_memory:
                working_memory = WorkingMemory(iteration=self.current_iteration)

            # 5. 执行迭代
            try:
                result = self._execute_iteration_with_timeout(
                    execute_callback,
                    working_memory,
                )
            except TimeoutError:
                result = self._handle_timeout()
            except Exception as e:
                result = self._handle_error(e)

            # 6. 更新 Token 使用
            if result.tokens_used > 0:
                self.token_budget_manager.add_usage(result.tokens_used, project_id)

            # 7. 保存工作记忆
            self.context_store.save_working_memory(
                project_id,
                working_memory,
                result.duration_seconds,
            )

            # 8. 保存检查点
            checkpoint = self._create_checkpoint(result)
            self.checkpoint_manager.save(checkpoint)

            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.ITERATION_COMPLETE,
                iteration=self.current_iteration,
                result=result.decision.value,
                tokens=result.tokens_used,
                duration_ms=result.duration_seconds * 1000,
                details={
                    "improvements": result.improvements,
                    "defects_found": len(result.defects_found),
                },
            )

            # 9. 迭代结束回调
            if self.on_iteration_end:
                self.on_iteration_end(self.current_iteration, result)

            # 10. 决策
            decision = self._decide_next_action(result)
            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.REVIEW,
                iteration=self.current_iteration,
                result=f"决策: {decision.value}",
            )

            if decision == IterationDecision.COMPLETE:
                checkpoint = self.checkpoint_manager.mark_completed(checkpoint)
                self.activity_logger.log(
                    agent=AgentType.HARNESS,
                    action=ActionType.PROJECT_COMPLETE,
                    iteration=self.current_iteration,
                    result="完成",
                )
                if self.on_project_complete:
                    self.on_project_complete(checkpoint)
                return result

            elif decision == IterationDecision.PAUSE:
                checkpoint = self.checkpoint_manager.mark_paused(checkpoint)
                return result

            elif decision == IterationDecision.STOP:
                checkpoint = self.checkpoint_manager.mark_failed(checkpoint)
                return result

            # 继续下一轮迭代

        # 达到最大迭代次数
        return IterationResult(
            iteration=self.current_iteration,
            decision=IterationDecision.STOP,
            details={"reason": "达到最大迭代次数"},
        )

    def _execute_iteration_with_timeout(
        self,
        execute_callback: Callable[[int, WorkingMemory], IterationResult],
        working_memory: WorkingMemory,
    ) -> IterationResult:
        """带超时的执行迭代"""
        start_time = time.time()

        # 在子线程中执行（简化版，实际应该用 asyncio）
        result = execute_callback(self.current_iteration, working_memory)

        # 检查超时
        elapsed = time.time() - start_time
        if elapsed > self.iteration_timeout_seconds:
            result.duration_seconds = int(elapsed)
            raise TimeoutError(f"Iteration exceeded timeout: {elapsed:.1f}s")

        result.duration_seconds = int(elapsed)
        return result

    def _handle_timeout(self) -> IterationResult:
        """处理超时"""
        self.health_status.consecutive_timeouts += 1
        self.health_status.healthy = False
        self.health_status.issues.append(
            f"迭代 {self.current_iteration} 超时"
        )

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.HEALTH_CHECK,
            iteration=self.current_iteration,
            result="超时",
            details={
                "consecutive_timeouts": self.health_status.consecutive_timeouts,
            },
        )

        if self.health_status.consecutive_timeouts >= self.max_consecutive_timeouts:
            return IterationResult(
                iteration=self.current_iteration,
                decision=IterationDecision.STOP,
                duration_seconds=self.iteration_timeout_seconds,
                details={"reason": "连续超时，停止"},
            )

        return IterationResult(
            iteration=self.current_iteration,
            decision=IterationDecision.CONTINUE,
            duration_seconds=self.iteration_timeout_seconds,
            details={"reason": "超时，继续下一轮"},
        )

    def _handle_error(self, error: Exception) -> IterationResult:
        """处理错误"""
        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ERROR_RECOVERY,
            iteration=self.current_iteration,
            result="错误",
            details={
                "error_type": type(error).__name__,
                "error_message": str(error),
            },
        )

        return IterationResult(
            iteration=self.current_iteration,
            decision=IterationDecision.CONTINUE,
            details={
                "error_type": type(error).__name__,
                "error_message": str(error),
            },
        )

    def _create_checkpoint(self, result: IterationResult) -> Checkpoint:
        """创建检查点"""
        budget_check = self.token_budget_manager.check_budget()

        return Checkpoint(
            project_id=self.project_id,
            iteration=self.current_iteration,
            status=CheckpointStatus.ACTIVE.value,
            tokens_used=budget_check.current_usage.tokens_used,
            pending_tasks=[],  # 由外部填充
        )

    def _decide_next_action(self, result: IterationResult) -> IterationDecision:
        """决定下一步行动"""
        # 检查是否完成
        if result.decision == IterationDecision.COMPLETE:
            return IterationDecision.COMPLETE

        # 检查是否停止
        if result.decision == IterationDecision.STOP:
            return IterationDecision.STOP

        # 检查健康状态
        if not self.health_status.healthy:
            if self.health_status.consecutive_timeouts >= self.max_consecutive_timeouts:
                return IterationDecision.STOP

        # 检查 Token 预算
        budget_check = self.token_budget_manager.check_budget()
        if budget_check.action == BudgetExceededAction.PAUSE:
            return IterationDecision.PAUSE
        if budget_check.action == BudgetExceededAction.STOP:
            return IterationDecision.STOP

        # 检查收敛（最近 3 次改进都小于阈值）
        # TODO: 实现收敛检测

        # 默认继续
        return IterationDecision.CONTINUE

    def pause(self) -> None:
        """暂停迭代"""
        checkpoint = self.checkpoint_manager.load_latest(self.project_id)
        if checkpoint:
            self.checkpoint_manager.mark_paused(checkpoint)

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ITERATION_PAUSED,
            iteration=self.current_iteration,
            result="暂停",
        )

    def resume(
        self,
        execute_callback: Callable[[int, WorkingMemory], IterationResult],
    ) -> IterationResult:
        """恢复迭代"""
        if not self.project_id:
            raise ValueError("No project set")

        checkpoint = self.checkpoint_manager.load_latest(self.project_id)
        if not checkpoint:
            raise ValueError("No checkpoint found to resume from")

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ITERATION_START,
            iteration=self.current_iteration,
            result="恢复",
        )

        return self.run(self.project_id, execute_callback)

    def get_status(self) -> dict:
        """获取引擎状态"""
        budget_check = self.token_budget_manager.check_budget()
        return {
            "project_id": self.project_id,
            "current_iteration": self.current_iteration,
            "max_iterations": self.max_iterations,
            "health": {
                "healthy": self.health_status.healthy,
                "consecutive_timeouts": self.health_status.consecutive_timeouts,
                "issues": self.health_status.issues,
            },
            "budget": {
                "tokens_used": budget_check.current_usage.tokens_used,
                "usage_percent": budget_check.usage_percent,
                "allowed": budget_check.allowed,
            },
        }
