"""
Convergence Detector - 收敛检测
判断迭代是否已经收敛，可以停止
"""
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from .activity_logger import ActivityLogger, AgentType, ActionType


@dataclass
class ConvergenceResult:
    """收敛结果"""
    converged: bool
    confidence: float  # 0-1
    reason: str
    recent_improvements: list = field(default_factory=list)
    avg_improvement: float = 0.0
    iterations_since_improvement: int = 0


class ConvergenceDetector:
    """
    收敛检测器

    功能：
    - 跟踪历史迭代的改进幅度
    - 判断是否已经收敛
    - 防止无限迭代
    """

    def __init__(
        self,
        activity_logger: ActivityLogger,
        window_size: int = 5,          # 滑动窗口大小
        improvement_threshold: float = 0.01,  # 改进幅度阈值 (1%)
        confidence_threshold: float = 0.8,    # 收敛置信度阈值
        min_iterations: int = 3,        # 最少迭代次数
    ):
        self.activity_logger = activity_logger
        self.window_size = window_size
        self.improvement_threshold = improvement_threshold
        self.confidence_threshold = confidence_threshold
        self.min_iterations = min_iterations

        # 改进历史
        self._improvement_history: deque[float] = deque(maxlen=window_size)
        self._iteration_history: deque[int] = deque(maxlen=window_size)
        self._last_significant_iteration = 0

    def record_improvement(
        self,
        iteration: int,
        improvement: float,
    ) -> None:
        """
        记录迭代改进幅度

        Args:
            iteration: 迭代编号
            improvement: 改进幅度 (0-1, 0 表示无改进)
        """
        self._improvement_history.append(improvement)
        self._iteration_history.append(iteration)

        if improvement > self.improvement_threshold:
            self._last_significant_iteration = iteration

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.REVIEW,
            iteration=iteration,
            result=f"改进: {improvement*100:.2f}%",
        )

    def check_convergence(self, current_iteration: int) -> ConvergenceResult:
        """
        检查是否收敛

        Args:
            current_iteration: 当前迭代编号

        Returns:
            收敛结果
        """
        # 如果迭代次数太少，不判定为收敛
        if len(self._improvement_history) < self.min_iterations:
            return ConvergenceResult(
                converged=False,
                confidence=0.0,
                reason=f"迭代次数不足 ({len(self._improvement_history)}/{self.min_iterations})",
                recent_improvements=list(self._improvement_history),
            )

        # 计算平均改进幅度
        improvements = list(self._improvement_history)
        avg_improvement = sum(improvements) / len(improvements)

        # 计算收敛置信度
        # 置信度 = 连续低改进的次数 / 窗口大小
        low_improvement_count = sum(
            1 for i in improvements if i < self.improvement_threshold
        )
        confidence = low_improvement_count / len(improvements)

        # 迭代无改进次数
        iterations_since_improvement = current_iteration - self._last_significant_iteration

        # 判断收敛
        converged = (
            confidence >= self.confidence_threshold and
            len(self._improvement_history) >= self.min_iterations
        )

        reason = ""
        if converged:
            reason = (
                f"连续 {low_improvement_count} 次迭代改进幅度低于阈值 "
                f"({self.improvement_threshold*100}%), "
                f"平均改进: {avg_improvement*100:.2f}%"
            )
        elif iterations_since_improvement >= self.window_size:
            reason = (
                f"连续 {iterations_since_improvement} 次迭代无显著改进, "
                f"但置信度不足 ({confidence:.2f}/{self.confidence_threshold})"
            )

        return ConvergenceResult(
            converged=converged,
            confidence=confidence,
            reason=reason,
            recent_improvements=improvements,
            avg_improvement=avg_improvement,
            iterations_since_improvement=iterations_since_improvement,
        )

    def reset(self) -> None:
        """重置检测器"""
        self._improvement_history.clear()
        self._iteration_history.clear()
        self._last_significant_iteration = 0

    def get_status(self) -> dict:
        """获取状态"""
        return {
            "window_size": self.window_size,
            "improvement_threshold": self.improvement_threshold,
            "samples_count": len(self._improvement_history),
            "recent_improvements": list(self._improvement_history),
            "last_significant_iteration": self._last_significant_iteration,
        }
