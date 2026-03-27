"""
Activity Logger - 活动日志
结构化记录 agent 所有操作，支持决策链路追踪
"""
import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any
from enum import Enum
from collections import deque


class AgentType(Enum):
    """Agent 类型"""
    CEO = "CEO"
    CPO = "CPO"
    CTO = "CTO"
    ENGINEER = "Engineer"
    TESTER = "Tester"
    RESEARCHER = "Researcher"
    HARNESS = "Harness"
    UNKNOWN = "Unknown"


class ActionType(Enum):
    """操作类型"""
    # Agent Actions
    RECEIVE_REQUIREMENT = "receive_requirement"
    DISPATCH = "dispatch"
    EXECUTE = "execute"
    REVIEW = "review"
    ACCEPT = "accept"
    REJECT = "reject"

    # Iteration Actions
    ITERATION_START = "iteration_start"
    ITERATION_COMPLETE = "iteration_complete"
    ITERATION_FAILED = "iteration_failed"
    ITERATION_PAUSED = "iteration_paused"

    # Project Actions
    PROJECT_START = "project_start"
    PROJECT_COMPLETE = "project_complete"
    PROJECT_FAILED = "project_failed"

    # Testing Actions
    TEST_RUN = "test_run"
    TEST_PASS = "test_pass"
    TEST_FAIL = "test_fail"
    COVERAGE_CHECK = "coverage_check"

    # Code Actions
    CODE_IMPLEMENT = "code_implement"
    CODE_COMMIT = "code_commit"
    CODE_REVIEW = "code_review"
    CODE_MERGE = "code_merge"

    # System Actions
    CHECKPOINT_SAVE = "checkpoint_save"
    CHECKPOINT_LOAD = "checkpoint_load"
    BUDGET_CHECK = "budget_check"
    BUDGET_EXCEEDED = "budget_exceeded"
    HEALTH_CHECK = "health_check"
    ERROR_RECOVERY = "error_recovery"

    # Defect Actions
    DEFECT_FOUND = "defect_found"
    DEFECT_FIXED = "defect_fixed"
    SELF_IMPROVEMENT = "self_improvement"

    # Communication
    QUESTION = "question"
    ANSWER = "answer"
    CLARIFICATION = "clarification"


@dataclass
class ActivityRecord:
    """活动记录"""
    timestamp: str
    agent: str
    action: str
    iteration: int = 0
    project_id: str = ""
    target: str = ""           # 操作目标
    feature: str = ""           # 相关功能
    result: str = ""            # 操作结果
    details: dict = field(default_factory=dict)  # 额外详情
    tokens: int = 0            # 本次 token 消耗
    duration_ms: int = 0      # 耗时（毫秒）

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json_line(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "ActivityRecord":
        return cls(**data)

    @classmethod
    def from_json_line(cls, line: str) -> "ActivityRecord":
        return cls.from_dict(json.loads(line))


class ActivityLogger:
    """
    活动日志记录器

    功能：
    - 结构化 JSON 日志格式
    - 完整决策链路追踪
    - 支持按 agent/iteration/project 查询
    - 自动写入文件
    """

    def __init__(
        self,
        log_path: str | Path,
        project_id: Optional[str] = None,
        buffer_size: int = 100,
    ):
        self.log_path = Path(log_path)
        self.project_id = project_id or "global"
        self.buffer_size = buffer_size
        self.buffer: deque[ActivityRecord] = deque(maxlen=buffer_size)

        # 创建日志目录
        self.log_path.mkdir(parents=True, exist_ok=True)

        # 当前 iteration
        self._current_iteration = 0

    def set_iteration(self, iteration: int) -> None:
        """设置当前 iteration"""
        self._current_iteration = iteration

    def set_project(self, project_id: str) -> None:
        """设置当前项目"""
        self.project_id = project_id

    def log(
        self,
        agent: str | AgentType,
        action: str | ActionType,
        iteration: Optional[int] = None,
        target: str = "",
        feature: str = "",
        result: str = "",
        details: Optional[dict] = None,
        tokens: int = 0,
        duration_ms: int = 0,
    ) -> ActivityRecord:
        """
        记录活动

        Args:
            agent: Agent 名称或类型
            action: 操作类型
            iteration: 迭代编号（可选，自动使用当前 iteration）
            target: 操作目标
            feature: 相关功能
            result: 操作结果
            details: 额外详情
            tokens: token 消耗
            duration_ms: 耗时

        Returns:
            活动记录
        """
        if isinstance(agent, AgentType):
            agent = agent.value
        if isinstance(action, ActionType):
            action = action.value

        record = ActivityRecord(
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent=agent,
            action=action,
            iteration=iteration if iteration is not None else self._current_iteration,
            project_id=self.project_id,
            target=target,
            feature=feature,
            result=result,
            details=details or {},
            tokens=tokens,
            duration_ms=duration_ms,
        )

        self.buffer.append(record)

        # 达到 buffer 大小时写入文件
        if len(self.buffer) >= self.buffer_size:
            self._flush()

        return record

    def _flush(self) -> None:
        """将 buffer 写入文件"""
        if not self.buffer:
            return

        log_file = self.log_path / f"{self.project_id}.jsonl"
        with open(log_file, "a", encoding="utf-8") as f:
            for record in self.buffer:
                f.write(record.to_json_line() + "\n")

        self.buffer.clear()

    def flush(self) -> None:
        """手动刷新 buffer"""
        self._flush()

    def query(
        self,
        agent: Optional[str] = None,
        action: Optional[str] = None,
        iteration: Optional[int] = None,
        limit: int = 100,
    ) -> list[ActivityRecord]:
        """
        查询活动记录

        Args:
            agent: 按 agent 过滤
            action: 按 action 过滤
            iteration: 按 iteration 过滤
            limit: 返回数量限制

        Returns:
            符合条件的活动记录
        """
        records = []
        log_file = self.log_path / f"{self.project_id}.jsonl"

        if not log_file.exists():
            return records

        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                if limit and len(records) >= limit:
                    break
                try:
                    record = ActivityRecord.from_json_line(line.strip())
                    if agent and record.agent != agent:
                        continue
                    if action and record.action != action:
                        continue
                    if iteration is not None and record.iteration != iteration:
                        continue
                    records.append(record)
                except json.JSONDecodeError:
                    continue

        return records

    def get_iteration_summary(self, iteration: int) -> dict:
        """获取指定 iteration 的摘要"""
        records = self.query(iteration=iteration, limit=1000)

        if not records:
            return {
                "iteration": iteration,
                "total_actions": 0,
                "agents": [],
                "actions": {},
                "tokens": 0,
                "duration_ms": 0,
            }

        agents = set(r.agent for r in records)
        actions = {}
        tokens = 0
        duration_ms = 0

        for r in records:
            actions[r.action] = actions.get(r.action, 0) + 1
            tokens += r.tokens
            duration_ms += r.duration_ms

        return {
            "iteration": iteration,
            "total_actions": len(records),
            "agents": list(agents),
            "actions": actions,
            "tokens": tokens,
            "duration_ms": duration_ms,
        }

    def get_recent_activities(self, count: int = 50) -> list[ActivityRecord]:
        """获取最近的活动"""
        records = []
        log_file = self.log_path / f"{self.project_id}.jsonl"

        if not log_file.exists():
            # 从 buffer 获取
            return list(self.buffer)[-count:]

        # 从文件末尾读取
        with open(log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            for line in lines[-count:]:
                try:
                    records.append(ActivityRecord.from_json_line(line.strip()))
                except json.JSONDecodeError:
                    continue

        return records

    def print_timeline(self, iteration: Optional[int] = None) -> str:
        """打印活动时间线"""
        records = self.query(iteration=iteration, limit=500)

        if not records:
            return "No activities recorded."

        lines = []
        for r in records:
            ts = r.timestamp[11:19]  # HH:MM:SS
            lines.append(
                f"[{ts}] {r.agent:12} | {r.action:25} | {r.result or '-':30} | "
                f"+{r.tokens:6} tokens | {r.duration_ms:6}ms"
            )

        return "\n".join(lines)

    def close(self) -> None:
        """关闭日志器，确保 buffer 写入"""
        self._flush()
