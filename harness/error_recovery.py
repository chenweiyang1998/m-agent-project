"""
Error Recovery - 错误恢复
处理各种错误并自动恢复
"""
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Callable, Any

from .checkpoint import CheckpointManager
from .activity_logger import ActivityLogger, AgentType, ActionType


class ErrorCategory(Enum):
    """错误类别"""
    TRANSIENT = "transient"      # 瞬时错误（超时、限流）- 重试
    LOGIC = "logic"             # 逻辑错误（测试失败）- 回滚
    FATAL = "fatal"             # 致命错误（无法恢复）- 暂停
    USER = "user"               # 用户介入（用户取消）- 停止


@dataclass
class ErrorRecord:
    """错误记录"""
    timestamp: str
    error_type: str
    error_message: str
    category: str
    iteration: int
    recovery_action: str = ""
    recovery_result: str = ""
    traceback: str = ""
    context: dict = field(default_factory=dict)


class ErrorRecovery:
    """
    错误恢复处理器

    功能：
    - 分类错误类型
    - 自动选择恢复策略
    - 支持重试、回滚、暂停
    - 记录错误历史
    """

    def __init__(
        self,
        checkpoint_manager: CheckpointManager,
        activity_logger: ActivityLogger,
        max_retries: int = 3,
        retry_backoff_seconds: list = None,
    ):
        self.checkpoint_manager = checkpoint_manager
        self.activity_logger = activity_logger
        self.max_retries = max_retries
        self.retry_backoff_seconds = retry_backoff_seconds or [1, 5, 30, 120]

        # 错误历史
        self._error_history: list[ErrorRecord] = []
        self._current_retry_count = 0
        self._last_error: Optional[ErrorRecord] = None

        # 回调函数
        self.on_retry: Optional[Callable[[ErrorRecord], None]] = None
        self.on_rollback: Optional[Callable[[ErrorRecord, Any], None]] = None
        self.on_pause: Optional[Callable[[ErrorRecord], None]] = None
        self.on_fatal: Optional[Callable[[ErrorRecord], None]] = None

    def handle_error(
        self,
        error: Exception,
        iteration: int,
        context: Optional[dict] = None,
    ) -> "RecoveryAction":
        """
        处理错误

        Args:
            error: 异常对象
            iteration: 当前迭代
            context: 错误上下文

        Returns:
            恢复动作
        """
        error_type = type(error).__name__
        error_message = str(error)

        # 分类错误
        category = self._categorize_error(error, error_type, error_message)

        # 记录错误
        record = ErrorRecord(
            timestamp=datetime.now(timezone.utc).isoformat(),
            error_type=error_type,
            error_message=error_message,
            category=category.value,
            iteration=iteration,
            traceback=traceback.format_exc(),
            context=context or {},
        )
        self._error_history.append(record)
        self._last_error = record

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ERROR_RECOVERY,
            iteration=iteration,
            result=f"错误: {error_type}",
            details={
                "category": category.value,
                "message": error_message,
            },
        )

        # 根据类别选择恢复策略
        if category == ErrorCategory.TRANSIENT:
            return self._handle_transient_error(record)
        elif category == ErrorCategory.LOGIC:
            return self._handle_logic_error(record)
        elif category == ErrorCategory.FATAL:
            return self._handle_fatal_error(record)
        else:
            return self._handle_user_error(record)

    def _categorize_error(
        self,
        error: Exception,
        error_type: str,
        error_message: str,
    ) -> ErrorCategory:
        """分类错误"""
        error_msg_lower = error_message.lower()
        error_type_lower = error_type.lower()

        # 瞬时错误：超时、限流、网络
        transient_keywords = [
            "timeout", "timed out", "rate limit", "too many requests",
            "connection", "network", "temporary", "unavailable",
            "service unavailable", "503", "429", "502", "504",
        ]
        for keyword in transient_keywords:
            if keyword in error_msg_lower or keyword in error_type_lower:
                return ErrorCategory.TRANSIENT

        # 逻辑错误：测试失败、断言错误
        logic_keywords = [
            "assertion", "assert", "test failed", "assertionerror",
            "valueerror", "typeerror", "attributeerror",
            "keyerror", "indexerror", "validation",
        ]
        for keyword in logic_keywords:
            if keyword in error_msg_lower or keyword in error_type_lower:
                return ErrorCategory.LOGIC

        # 致命错误：内存、磁盘、权限
        fatal_keywords = [
            "memory", "out of memory", "oom", "disk", "no space",
            "permission", "access denied", "not found",
            "import", "module not found", "syntax",
        ]
        for keyword in fatal_keywords:
            if keyword in error_msg_lower or keyword in error_type_lower:
                return ErrorCategory.FATAL

        # 默认按逻辑错误处理
        return ErrorCategory.LOGIC

    def _handle_transient_error(self, record: ErrorRecord) -> "RecoveryAction":
        """处理瞬时错误 - 重试"""
        self._current_retry_count += 1

        if self._current_retry_count <= self.max_retries:
            # 计算退避时间
            backoff_idx = min(self._current_retry_count - 1, len(self.retry_backoff_seconds) - 1)
            backoff_seconds = self.retry_backoff_seconds[backoff_idx]

            record.recovery_action = f"RETRY (attempt {self._current_retry_count}/{self.max_retries})"
            record.recovery_result = f"等待 {backoff_seconds}s 后重试"

            self.activity_logger.log(
                agent=AgentType.HARNESS,
                action=ActionType.ERROR_RECOVERY,
                iteration=record.iteration,
                result=f"重试 ({self._current_retry_count}/{self.max_retries})",
                details={"backoff_seconds": backoff_seconds},
            )

            if self.on_retry:
                self.on_retry(record)

            return RecoveryAction(
                action="retry",
                wait_seconds=backoff_seconds,
                retry_count=self._current_retry_count,
                record=record,
            )
        else:
            # 超过最大重试次数，标记为失败
            record.recovery_action = "MAX_RETRIES_EXCEEDED"
            record.recovery_result = "超过最大重试次数，停止"

            self._current_retry_count = 0

            return RecoveryAction(
                action="stop",
                wait_seconds=0,
                retry_count=self._current_retry_count,
                record=record,
            )

    def _handle_logic_error(self, record: ErrorRecord) -> "RecoveryAction":
        """处理逻辑错误 - 回滚"""
        record.recovery_action = "ROLLBACK"

        # 尝试回滚到上一个稳定检查点
        if record.context.get("project_id"):
            checkpoint = self.checkpoint_manager.load_latest(record.context["project_id"])
            if checkpoint:
                record.recovery_result = f"回滚到迭代 {checkpoint.iteration}"
                if self.on_rollback:
                    self.on_rollback(record, checkpoint)

                return RecoveryAction(
                    action="rollback",
                    wait_seconds=0,
                    checkpoint=checkpoint,
                    record=record,
                )

        record.recovery_result = "无法回滚，继续执行"
        return RecoveryAction(
            action="continue",
            wait_seconds=0,
            record=record,
        )

    def _handle_fatal_error(self, record: ErrorRecord) -> "RecoveryAction":
        """处理致命错误 - 暂停"""
        record.recovery_action = "PAUSE"
        record.recovery_result = "致命错误，需要人工介入"

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ERROR_RECOVERY,
            iteration=record.iteration,
            result="致命错误",
            details={"error": record.error_message},
        )

        if self.on_fatal:
            self.on_fatal(record)

        return RecoveryAction(
            action="pause",
            wait_seconds=0,
            record=record,
        )

    def _handle_user_error(self, record: ErrorRecord) -> "RecoveryAction":
        """处理用户介入错误 - 停止"""
        record.recovery_action = "STOP"
        record.recovery_result = "用户取消"

        return RecoveryAction(
            action="stop",
            wait_seconds=0,
            record=record,
        )

    def reset_retry_count(self) -> None:
        """重置重试计数"""
        self._current_retry_count = 0

    def get_last_error(self) -> Optional[ErrorRecord]:
        """获取最后错误"""
        return self._last_error

    def get_error_history(
        self,
        limit: int = 50,
        category: Optional[str] = None,
    ) -> list[ErrorRecord]:
        """获取错误历史"""
        history = self._error_history[-limit:]
        if category:
            history = [e for e in history if e.category == category]
        return history

    def get_error_summary(self) -> dict:
        """获取错误摘要"""
        categories = {}
        for e in self._error_history:
            categories[e.category] = categories.get(e.category, 0) + 1

        return {
            "total_errors": len(self._error_history),
            "by_category": categories,
            "last_error": {
                "type": self._last_error.error_type if self._last_error else None,
                "message": self._last_error.error_message if self._last_error else None,
                "category": self._last_error.category if self._last_error else None,
                "timestamp": self._last_error.timestamp if self._last_error else None,
            },
            "current_retry_count": self._current_retry_count,
        }


@dataclass
class RecoveryAction:
    """恢复动作"""
    action: str  # retry/rollback/pause/stop/continue
    wait_seconds: int = 0
    retry_count: int = 0
    checkpoint: Any = None
    record: ErrorRecord = None
