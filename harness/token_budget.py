"""
Token Budget Manager - Token 预算（严格模式）
超预算立即暂停，确保成本可控
"""
import time
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional
from enum import Enum


class BudgetExceededAction(Enum):
    """预算超限时的动作"""
    WARN = "warn"       # 发警告日志，继续执行
    PAUSE = "pause"     # 暂停迭代
    STOP = "stop"       # 立即停止


@dataclass
class TokenBudget:
    """Token 预算配置"""
    hourly_limit: int = 100_000      # 每小时限制
    daily_limit: int = 500_000        # 每天限制
    per_iteration_soft: int = 5_000   # 单次迭代软限制（警告）
    per_iteration_hard: int = 10_000  # 单次迭代硬限制（暂停）
    global_limit: int = 5_000_000     # 全局总限制
    warning_threshold: float = 0.8    # 警告阈值（80%）

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TokenBudget":
        return cls(**data)


@dataclass
class TokenUsage:
    """Token 使用记录"""
    project_id: str
    tokens_used: int = 0
    hourly_tokens: int = 0           # 当前小时使用量
    daily_tokens: int = 0            # 当天使用量
    iteration_tokens: int = 0        # 当前迭代使用量
    last_reset_hour: str = ""        # 上次小时重置时间
    last_reset_day: str = ""         # 上次天重置时间
    last_reset_iteration: int = 0    # 上次迭代重置时的 iteration
    session_start: str = ""
    total_cost_usd: float = 0.0      # 估算成本（USD）

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TokenBudget":
        return cls(**data)


@dataclass
class BudgetCheckResult:
    """预算检查结果"""
    allowed: bool
    action: BudgetExceededAction
    reason: str
    usage_percent: dict  # 各维度使用百分比
    current_usage: TokenUsage


class TokenBudgetManager:
    """
    Token 预算管理器（严格模式）

    功能：
    - 严格控制 Token 消耗，超预算立即暂停
    - 支持多维度预算（hourly/daily/global/per-iteration）
    - 自动重置周期计量
    - 估算成本
    - 支持禁用（enabled=False）跳过所有限制检查
    """

    # Claude API 定价（输入/输出平均值，USD per 1M tokens）
    COST_PER_MILLION = 15.0  # Sonnet 4 默认价格

    def __init__(
        self,
        budget: TokenBudget,
        storage_path: str | Path,
        enabled: bool = True,
    ):
        self.budget = budget
        self.storage_path = Path(storage_path)
        self.enabled = enabled  # 屏蔽开关
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.usage_file = self.storage_path / "token_usage.json"
        self._load_usage()

    def enable(self) -> None:
        """启用 Token 预算限制"""
        self.enabled = True

    def disable(self) -> None:
        """禁用 Token 预算限制（暂时屏蔽）"""
        self.enabled = False

    def is_enabled(self) -> bool:
        """检查是否启用"""
        return self.enabled

    def _load_usage(self) -> None:
        """加载使用记录"""
        if self.usage_file.exists():
            with open(self.usage_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.usage = TokenUsage(**data)
        else:
            self.usage = TokenUsage(
                project_id="",
                session_start=datetime.now(timezone.utc).isoformat(),
            )

    def _save_usage(self) -> None:
        """保存使用记录"""
        with open(self.usage_file, "w", encoding="utf-8") as f:
            json.dump(self.usage.to_dict(), f, ensure_ascii=False, indent=2)

    def init_project(self, project_id: str) -> None:
        """初始化项目预算记录"""
        self.usage = TokenUsage(
            project_id=project_id,
            session_start=datetime.now(timezone.utc).isoformat(),
            last_reset_hour=datetime.now(timezone.utc).isoformat(),
            last_reset_day=datetime.now(timezone.utc).isoformat(),
        )
        self._save_usage()

    def _check_period_reset(self) -> None:
        """检查是否需要重置周期计量"""
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        now_hour = now.strftime("%Y-%m-%dT%H")
        now_day = now.strftime("%Y-%m-%d")

        # 检查小时重置
        if self.usage.last_reset_hour:
            last_hour = self.usage.last_reset_hour[:13]  # YYYY-MM-DDTHH
            if now_hour != last_hour:
                self.usage.hourly_tokens = 0
                self.usage.last_reset_hour = now_iso

        # 检查天重置
        if self.usage.last_reset_day:
            last_day = self.usage.last_reset_day[:10]  # YYYY-MM-DD
            if now_day != last_day:
                self.usage.daily_tokens = 0
                self.usage.last_reset_day = now_iso

    def add_usage(
        self,
        tokens: int,
        project_id: Optional[str] = None,
    ) -> BudgetCheckResult:
        """
        添加 Token 使用量并检查预算

        Args:
            tokens: 本次使用的 token 数量
            project_id: 项目 ID

        Returns:
            预算检查结果
        """
        # 如果禁用预算检查，直接返回允许
        if not self.enabled:
            self._check_period_reset()
            self.usage.tokens_used += tokens
            self.usage.hourly_tokens += tokens
            self.usage.daily_tokens += tokens
            self.usage.iteration_tokens += tokens
            self.usage.total_cost_usd = self.usage.tokens_used * self.COST_PER_MILLION / 1_000_000
            self._save_usage()
            return BudgetCheckResult(
                allowed=True,
                action=BudgetExceededAction.WARN,
                reason="预算检查已禁用",
                usage_percent={"hourly": 0, "daily": 0, "global": 0, "iteration": 0},
                current_usage=self.usage,
            )

        self._check_period_reset()

        if project_id:
            self.usage.project_id = project_id

        # 更新使用量
        self.usage.tokens_used += tokens
        self.usage.hourly_tokens += tokens
        self.usage.daily_tokens += tokens
        self.usage.iteration_tokens += tokens

        # 估算成本
        self.usage.total_cost_usd = self.usage.tokens_used * self.COST_PER_MILLION / 1_000_000

        # 计算使用百分比
        usage_percent = {
            "hourly": self.usage.hourly_tokens / self.budget.hourly_limit,
            "daily": self.usage.daily_tokens / self.budget.daily_limit,
            "global": self.usage.tokens_used / self.budget.global_limit,
            "iteration": self.usage.iteration_tokens / self.budget.per_iteration_hard,
        }

        # 检查各维度预算
        reasons = []

        # 1. 检查单次迭代软限制（警告）
        if self.usage.iteration_tokens >= self.budget.per_iteration_soft:
            if usage_percent["iteration"] >= 1.0:
                reasons.append(f"迭代 Token 超硬限制: {self.usage.iteration_tokens}/{self.budget.per_iteration_hard}")
                self._save_usage()
                return BudgetCheckResult(
                    allowed=False,
                    action=BudgetExceededAction.STOP,
                    reason=reasons[0],
                    usage_percent=usage_percent,
                    current_usage=self.usage,
                )

        # 2. 检查小时预算
        if usage_percent["hourly"] >= 1.0:
            reasons.append(f"小时 Token 超限: {self.usage.hourly_tokens}/{self.budget.hourly_limit}")
            self._save_usage()
            return BudgetCheckResult(
                allowed=False,
                action=BudgetExceededAction.PAUSE,
                reason=reasons[0],
                usage_percent=usage_percent,
                current_usage=self.usage,
            )
        elif usage_percent["hourly"] >= self.budget.warning_threshold:
            reasons.append(f"小时 Token 接近限制: {usage_percent['hourly']*100:.1f}%")

        # 3. 检查天预算
        if usage_percent["daily"] >= 1.0:
            reasons.append(f"天 Token 超限: {self.usage.daily_tokens}/{self.budget.daily_limit}")
            self._save_usage()
            return BudgetCheckResult(
                allowed=False,
                action=BudgetExceededAction.PAUSE,
                reason=reasons[0],
                usage_percent=usage_percent,
                current_usage=self.usage,
            )
        elif usage_percent["daily"] >= self.budget.warning_threshold:
            reasons.append(f"天 Token 接近限制: {usage_percent['daily']*100:.1f}%")

        # 4. 检查全局预算
        if usage_percent["global"] >= 1.0:
            reasons.append(f"全局 Token 超限: {self.usage.tokens_used}/{self.budget.global_limit}")
            self._save_usage()
            return BudgetCheckResult(
                allowed=False,
                action=BudgetExceededAction.STOP,
                reason=reasons[0],
                usage_percent=usage_percent,
                current_usage=self.usage,
            )
        elif usage_percent["global"] >= self.budget.warning_threshold:
            reasons.append(f"全局 Token 接近限制: {usage_percent['global']*100:.1f}%")

        # 保存使用记录
        self._save_usage()

        # 确定动作
        if reasons and usage_percent["iteration"] >= self.budget.warning_threshold:
            return BudgetCheckResult(
                allowed=True,
                action=BudgetExceededAction.WARN,
                reason="; ".join(reasons),
                usage_percent=usage_percent,
                current_usage=self.usage,
            )

        return BudgetCheckResult(
            allowed=True,
            action=BudgetExceededAction.WARN if reasons else BudgetExceededAction.WARN,
            reason="预算正常" if not reasons else "; ".join(reasons),
            usage_percent=usage_percent,
            current_usage=self.usage,
        )

    def check_budget(self) -> BudgetCheckResult:
        """检查当前预算状态（不添加使用量）"""
        # 如果禁用预算检查，直接返回允许
        if not self.enabled:
            return BudgetCheckResult(
                allowed=True,
                action=BudgetExceededAction.WARN,
                reason="预算检查已禁用",
                usage_percent={"hourly": 0, "daily": 0, "global": 0, "iteration": 0},
                current_usage=self.usage,
            )

        self._check_period_reset()

        usage_percent = {
            "hourly": self.usage.hourly_tokens / self.budget.hourly_limit,
            "daily": self.usage.daily_tokens / self.budget.daily_limit,
            "global": self.usage.tokens_used / self.budget.global_limit,
            "iteration": self.usage.iteration_tokens / self.budget.per_iteration_hard,
        }

        # 找出超限的维度
        exceeded = []
        if usage_percent["hourly"] >= 1.0:
            exceeded.append("hourly")
        if usage_percent["daily"] >= 1.0:
            exceeded.append("daily")
        if usage_percent["global"] >= 1.0:
            exceeded.append("global")
        if usage_percent["iteration"] >= 1.0:
            exceeded.append("iteration")

        if exceeded:
            return BudgetCheckResult(
                allowed=False,
                action=BudgetExceededAction.STOP if "iteration" in exceeded or "global" in exceeded
                    else BudgetExceededAction.PAUSE,
                reason=f"预算超限: {', '.join(exceeded)}",
                usage_percent=usage_percent,
                current_usage=self.usage,
            )

        return BudgetCheckResult(
            allowed=True,
            action=BudgetExceededAction.WARN,
            reason="预算正常",
            usage_percent=usage_percent,
            current_usage=self.usage,
        )

    def reset_iteration(self) -> None:
        """重置迭代 Token 计数（开始新迭代时调用）"""
        self.usage.iteration_tokens = 0
        self._save_usage()

    def get_usage_report(self) -> str:
        """获取使用报告"""
        self._check_period_reset()
        return (
            f"=== Token 使用报告 ===\n"
            f"项目: {self.usage.project_id or '未设置'}\n"
            f"总使用: {self.usage.tokens_used:,} / {self.budget.global_limit:,} "
            f"({self.usage.tokens_used/self.budget.global_limit*100:.1f}%)\n"
            f"小时使用: {self.usage.hourly_tokens:,} / {self.budget.hourly_limit:,} "
            f"({self.usage.hourly_tokens/self.budget.hourly_limit*100:.1f}%)\n"
            f"天使用: {self.usage.daily_tokens:,} / {self.budget.daily_limit:,} "
            f"({self.usage.daily_tokens/self.budget.daily_limit*100:.1f}%)\n"
            f"迭代使用: {self.usage.iteration_tokens:,} / {self.budget.per_iteration_hard:,} "
            f"({self.usage.iteration_tokens/self.budget.per_iteration_hard*100:.1f}%)\n"
            f"估算成本: ${self.usage.total_cost_usd:.2f}\n"
            f"开始时间: {self.usage.session_start}"
        )
