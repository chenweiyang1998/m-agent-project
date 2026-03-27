"""
Self-Improvement Loop - 自我改进引擎
内层循环：发现缺陷 → 立即修复
"""
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Callable, Any

from .context_store import ContextStore, DefectPattern, SelfMemory
from .activity_logger import ActivityLogger, AgentType, ActionType


class DefectSeverity(Enum):
    """缺陷严重级别"""
    HIGH = "high"       # 立即修复
    MEDIUM = "medium"   # 记录，稍后修复
    LOW = "low"        # 记录，不阻塞


@dataclass
class Defect:
    """缺陷"""
    id: str
    description: str
    severity: str
    source: str  # 来源：Tester/CTO/CEO
    affected_component: str  # 影响组件：CEO/CPO/Engineer 等
    suggested_fix: str = ""
    status: str = "pending"  # pending/fixing/fixed/ignored
    created_at: str = ""
    fixed_at: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "severity": self.severity,
            "source": self.source,
            "affected_component": self.affected_component,
            "suggested_fix": self.suggested_fix,
            "status": self.status,
            "created_at": self.created_at,
            "fixed_at": self.fixed_at,
        }


class SelfImprovementLoop:
    """
    自我改进引擎

    功能：
    - 接收来自 Tester/CTO/CEO 的缺陷报告
    - 根据严重级别决定修复策略
    - 高严重度缺陷立即修复
    - 低/中严重度缺陷记录到 backlog
    - 修复后验证并更新自我记忆
    """

    def __init__(
        self,
        context_store: ContextStore,
        activity_logger: ActivityLogger,
        auto_fix_threshold: str = "high",
    ):
        self.context_store = context_store
        self.activity_logger = activity_logger
        self.auto_fix_threshold = auto_fix_threshold  # 自动修复的阈值

        # 缺陷存储
        self._pending_fixes: list[Defect] = []
        self._fixed_fixes: list[Defect] = []
        self._defect_counter = 0

        # 修复回调（由外部设置，调用 Agent 修复）
        self.on_fix_required: Optional[Callable[[Defect], bool]] = None
        self.on_fix_applied: Optional[Callable[[Defect, bool], None]] = None

    def report_defect(
        self,
        description: str,
        severity: str,
        source: str,
        affected_component: str,
        suggested_fix: str = "",
    ) -> Defect:
        """
        报告缺陷

        Args:
            description: 缺陷描述
            severity: 严重级别 (high/medium/low)
            source: 来源 (Tester/CTO/CEO)
            affected_component: 影响组件
            suggested_fix: 建议修复方案

        Returns:
            创建的缺陷对象
        """
        self._defect_counter += 1
        defect = Defect(
            id=f"defect-{self._defect_counter:04d}",
            description=description,
            severity=severity,
            source=source,
            affected_component=affected_component,
            suggested_fix=suggested_fix,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.DEFECT_FOUND,
            target=affected_component,
            result=description,
            details={
                "defect_id": defect.id,
                "severity": severity,
                "source": source,
            },
        )

        # 根据严重级别处理
        if severity == DefectSeverity.HIGH.value:
            # 高严重度：立即修复
            self._immediate_fix(defect)
        else:
            # 中/低严重度：加入待修复队列
            self._pending_fixes.append(defect)

        return defect

    def _immediate_fix(self, defect: Defect) -> None:
        """立即修复高严重度缺陷"""
        defect.status = "fixing"
        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.SELF_IMPROVEMENT,
            target=defect.affected_component,
            result="开始立即修复",
            details={
                "defect_id": defect.id,
                "suggested_fix": defect.suggested_fix,
            },
        )

        # 调用外部修复回调
        if self.on_fix_required:
            success = self.on_fix_required(defect)
        else:
            success = False

        if success:
            self._mark_fixed(defect)
        else:
            defect.status = "pending"
            self._pending_fixes.append(defect)

    def _mark_fixed(self, defect: Defect) -> None:
        """标记缺陷已修复"""
        defect.status = "fixed"
        defect.fixed_at = datetime.now(timezone.utc).isoformat()
        self._fixed_fixes.append(defect)

        # 移除待修复队列中的副本
        self._pending_fixes = [d for d in self._pending_fixes if d.id != defect.id]

        # 更新自我记忆
        self.context_store.add_defect_pattern(
            pattern=defect.description,
            severity=defect.severity,
            fix_suggestion=defect.suggested_fix,
        )
        self.context_store.add_fix_record(
            defect_pattern=defect.description,
            fix_description=defect.suggested_fix,
            fix_result="success",
            project_id="",
        )

        self.activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.DEFECT_FIXED,
            target=defect.affected_component,
            result="修复成功",
            details={
                "defect_id": defect.id,
            },
        )

        if self.on_fix_applied:
            self.on_fix_applied(defect, True)

    def process_pending_fixes(
        self,
        max_fixes_per_batch: int = 3,
    ) -> list[Defect]:
        """
        处理待修复队列中的缺陷

        Args:
            max_fixes_per_batch: 每批最多修复数量

        Returns:
            修复的缺陷列表
        """
        fixed = []
        to_fix = self._pending_fixes[:max_fixes_per_batch]

        for defect in to_fix:
            if self.on_fix_required:
                success = self.on_fix_required(defect)
                if success:
                    self._mark_fixed(defect)
                    fixed.append(defect)
                    if self.on_fix_applied:
                        self.on_fix_applied(defect, True)
                elif self.on_fix_applied:
                    self.on_fix_applied(defect, False)

        return fixed

    def get_pending_defects(
        self,
        severity: Optional[str] = None,
    ) -> list[Defect]:
        """获取待修复的缺陷"""
        if severity:
            return [d for d in self._pending_fixes if d.severity == severity]
        return self._pending_fixes.copy()

    def get_fixed_defects(self) -> list[Defect]:
        """获取已修复的缺陷"""
        return self._fixed_fixes.copy()

    def get_defect_summary(self) -> dict:
        """获取缺陷摘要"""
        return {
            "total_pending": len(self._pending_fixes),
            "total_fixed": len(self._fixed_fixes),
            "by_severity": {
                "high": len([d for d in self._pending_fixes if d.severity == "high"]),
                "medium": len([d for d in self._pending_fixes if d.severity == "medium"]),
                "low": len([d for d in self._pending_fixes if d.severity == "low"]),
            },
            "recent_fixes": [
                {
                    "id": d.id,
                    "description": d.description,
                    "fixed_at": d.fixed_at,
                }
                for d in self._fixed_fixes[-5:]
            ],
        }

    def suggest_fixes_from_history(self) -> list[str]:
        """
        从历史缺陷模式中建议修复方案

        基于自我记忆中的缺陷模式，给出可能的修复建议
        """
        self_memory = self.context_store.load_self_memory()
        suggestions = []

        for pattern in self_memory.defect_patterns:
            if pattern.occurrences >= 2:  # 出现多次的缺陷模式
                suggestions.append(
                    f"历史缺陷 [{pattern.pattern}]: {pattern.fix_suggestion}"
                )

        return suggestions

    def load_from_storage(self) -> None:
        """从存储加载缺陷状态"""
        # TODO: 从文件加载缺陷状态
        pass

    def save_to_storage(self) -> None:
        """保存缺陷状态到存储"""
        # TODO: 保存缺陷状态到文件
        pass
