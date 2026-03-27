"""
Health Monitor - 健康检测
监控 Agent 运行状态，检测卡死/超时等问题
"""
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Callable

from .activity_logger import ActivityLogger, AgentType, ActionType


class HealthIssue(Enum):
    """健康问题类型"""
    TIMEOUT = "timeout"                    # 迭代超时
    NO_PROGRESS = "no_progress"           # 连续迭代无进展
    MEMORY_EXCEEDED = "memory_exceeded"    # 内存超限
    API_ERROR = "api_error"                # API 错误
    CHECKPOINT_FAILED = "checkpoint_failed"  # 检查点保存失败


class HealthLevel(Enum):
    """健康级别"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    DEAD = "dead"


@dataclass
class HealthReport:
    """健康报告"""
    level: str
    healthy: bool
    issues: list
    consecutive_timeouts: int = 0
    consecutive_no_progress: int = 0
    last_healthy_check: str = ""
    suggestions: list = field(default_factory=list)


class HealthMonitor:
    """
    健康监控器

    功能：
    - 监控迭代是否超时
    - 检测是否有进展
    - 连续超时/无进展时触发告警
    - 提供健康报告
    """

    def __init__(
        self,
        activity_logger: ActivityLogger,
        timeout_seconds: int = 1800,  # 30 分钟
        max_consecutive_timeouts: int = 3,
        max_no_progress_iterations: int = 3,
        check_interval_seconds: int = 60,
    ):
        self.activity_logger = activity_logger
        self.timeout_seconds = timeout_seconds
        self.max_consecutive_timeouts = max_consecutive_timeouts
        self.max_no_progress_iterations = max_no_progress_iterations
        self.check_interval_seconds = check_interval_seconds

        # 健康状态
        self._consecutive_timeouts = 0
        self._consecutive_no_progress = 0
        self._last_healthy_check = ""
        self._issues: list[dict] = []
        self._iteration_start_time: Optional[float] = None
        self._last_progress_iteration = 0
        self._is_healthy = True

        # 回调函数
        self.on_critical: Optional[Callable[[HealthReport], None]] = None
        self.on_warning: Optional[Callable[[HealthReport], None]] = None

    def start_iteration(self, iteration: int) -> None:
        """开始监控迭代"""
        self._iteration_start_time = time.time()
        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.HEALTH_CHECK,
            iteration=iteration,
            result="开始监控",
        )

    def check_health(self, current_iteration: int) -> HealthReport:
        """
        检查健康状态

        Args:
            current_iteration: 当前迭代编号

        Returns:
            健康报告
        """
        self._last_healthy_check = datetime.now(timezone.utc).isoformat()
        issues = []
        suggestions = []
        level = HealthLevel.HEALTHY

        # 1. 检查超时
        if self._iteration_start_time:
            elapsed = time.time() - self._iteration_start_time
            if elapsed > self.timeout_seconds:
                issues.append({
                    "type": HealthIssue.TIMEOUT.value,
                    "message": f"迭代已超时: {elapsed:.1f}s > {self.timeout_seconds}s",
                    "iteration": current_iteration,
                })
                self._consecutive_timeouts += 1
                level = HealthLevel.CRITICAL
                suggestions.append("建议：终止当前迭代，从上一个检查点恢复")

                self.activity_logger.log(
                    agent=AgentType.HARNESS,
                    action=ActionType.HEALTH_CHECK,
                    iteration=current_iteration,
                    result="超时",
                    details={
                        "elapsed_seconds": elapsed,
                        "timeout_seconds": self.timeout_seconds,
                    },
                )

        # 2. 检查无进展
        if current_iteration > 0:
            progress_iterations = current_iteration - self._last_progress_iteration
            if progress_iterations >= self.max_no_progress_iterations:
                issues.append({
                    "type": HealthIssue.NO_PROGRESS.value,
                    "message": f"连续 {progress_iterations} 次迭代无进展",
                    "iteration": current_iteration,
                })
                self._consecutive_no_progress += 1
                if level == HealthLevel.HEALTHY:
                    level = HealthLevel.WARNING
                suggestions.append("建议：检查迭代是否陷入死循环，或目标是否已达成")

        # 3. 检查连续超时
        if self._consecutive_timeouts >= 2:
            issues.append({
                "type": HealthIssue.TIMEOUT.value,
                "message": f"连续 {self._consecutive_timeouts} 次超时",
                "iteration": current_iteration,
            })
            suggestions.append("严重：连续超时次数过多，建议检查系统状态")
            level = HealthLevel.DEAD

        # 判断健康级别
        if self._consecutive_timeouts >= self.max_consecutive_timeouts:
            level = HealthLevel.DEAD
            issues.append({
                "type": HealthIssue.TIMEOUT.value,
                "message": f"达到最大连续超时次数: {self.max_consecutive_timeouts}",
                "iteration": current_iteration,
            })
            suggestions.append("致命：已达到最大连续超时次数，必须人工介入")

        # 记录健康问题
        self._issues.extend(issues)

        # 触发回调
        report = HealthReport(
            level=level.value,
            healthy=level == HealthLevel.HEALTHY,
            issues=issues,
            consecutive_timeouts=self._consecutive_timeouts,
            consecutive_no_progress=self._consecutive_no_progress,
            last_healthy_check=self._last_healthy_check,
            suggestions=suggestions,
        )

        if level == HealthLevel.CRITICAL or level == HealthLevel.DEAD:
            self._is_healthy = False
            if self.on_critical:
                self.on_critical(report)
        elif level == HealthLevel.WARNING:
            if self.on_warning:
                self.on_warning(report)

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.HEALTH_CHECK,
            iteration=current_iteration,
            result=level.value,
            details={
                "issues": len(issues),
                "consecutive_timeouts": self._consecutive_timeouts,
                "consecutive_no_progress": self._consecutive_no_progress,
            },
        )

        return report

    def mark_iteration_complete(
        self,
        iteration: int,
        had_progress: bool = True,
        improvements: float = 0.0,
    ) -> None:
        """
        标记迭代完成

        Args:
            iteration: 迭代编号
            had_progress: 是否有进展
            improvements: 改进幅度
        """
        # 如果有进展，重置无进展计数
        if had_progress or improvements > 0:
            if self._consecutive_no_progress > 0:
                self._consecutive_no_progress = 0
                self._last_progress_iteration = iteration

        # 重置超时计数
        self._consecutive_timeouts = 0
        self._iteration_start_time = None
        self._is_healthy = True

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.HEALTH_CHECK,
            iteration=iteration,
            result="迭代完成",
            details={
                "had_progress": had_progress,
                "improvements": improvements,
            },
        )

    def mark_progress(self, iteration: int) -> None:
        """标记有进展"""
        self._last_progress_iteration = iteration
        self._consecutive_no_progress = 0

    def is_healthy(self) -> bool:
        """检查是否健康"""
        return self._is_healthy

    def get_status(self) -> dict:
        """获取健康状态"""
        return {
            "healthy": self._is_healthy,
            "consecutive_timeouts": self._consecutive_timeouts,
            "consecutive_no_progress": self._consecutive_no_progress,
            "last_healthy_check": self._last_healthy_check,
            "recent_issues": self._issues[-10:],  # 最近 10 个问题
        }

    def reset(self) -> None:
        """重置健康状态"""
        self._consecutive_timeouts = 0
        self._consecutive_no_progress = 0
        self._issues = []
        self._iteration_start_time = None
        self._is_healthy = True
        self._last_progress_iteration = 0

    def add_issue(
        self,
        issue_type: str,
        message: str,
        iteration: int,
        details: Optional[dict] = None,
    ) -> None:
        """手动添加问题"""
        issue = {
            "type": issue_type,
            "message": message,
            "iteration": iteration,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": details or {},
        }
        self._issues.append(issue)

        if issue_type == HealthIssue.TIMEOUT.value:
            self._consecutive_timeouts += 1
            self._is_healthy = False
        elif issue_type == HealthIssue.NO_PROGRESS.value:
            self._consecutive_no_progress += 1
