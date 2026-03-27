"""
Context Store - 分层记忆存储
管理 Working/Episodic/Semantic/Self 四层记忆
"""
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any
from collections import deque


# ============ 数据模型 ============

@dataclass
class WorkingMemory:
    """工作记忆 - 当前 iteration"""
    iteration: int
    current_task: str = ""
    recent_actions: list = field(default_factory=list)  # 最近 N 个动作
    pending_questions: list = field(default_factory=list)  # 等待确认的问题
    discovered_defects: list = field(default_factory=list)  # 本次发现的问题
    context_snapshot: str = ""  # 当前上下文快照
    tokens_used: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "WorkingMemory":
        return cls(**data)


@dataclass
class Episode:
    """情景记忆 - 单次迭代"""
    iteration: int
    summary: str  # 迭代总结（压缩后）
    defects_found: list = field(default_factory=list)
    improvements: float = 0.0  # 改进幅度
    tokens_used: int = 0
    duration_seconds: int = 0
    created_at: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Episode":
        return cls(**data)


@dataclass
class SemanticMemory:
    """语义记忆 - 项目知识"""
    project_type: str = ""  # CLI/Web/API/...
    tech_stack: list = field(default_factory=list)  # 技术栈
    conventions: list = field(default_factory=list)  # 项目规范
    api_contracts: dict = field(default_factory=dict)  # API 约定
    ui_patterns: list = field(default_factory=list)  # UI 模式

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SemanticMemory":
        return cls(**data)


@dataclass
class DefectPattern:
    """缺陷模式"""
    pattern: str  # 模式描述
    severity: str  # high/medium/low
    fix_suggestion: str  # 修复建议
    occurrences: int = 0  # 出现次数

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "DefectPattern":
        return cls(**data)


@dataclass
class FixRecord:
    """修复记录"""
    defect_pattern: str
    fix_description: str
    fix_result: str  # success/partial/failed
    project_id: str = ""
    timestamp: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "FixRecord":
        return cls(**data)


@dataclass
class SelfMemory:
    """自我记忆 - Magent 学会的经验"""
    defect_patterns: list = field(default_factory=list)  # 常见缺陷模式
    successful_fixes: list = field(default_factory=list)  # 成功的修复
    team_workflow_notes: list = field(default_factory=list)  # 工作流经验
    general_patterns: list = field(default_factory=list)  # 通用的代码模式
    anti_patterns: list = field(default_factory=list)  # 需要避免的模式

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SelfMemory":
        # 处理空字典或空列表
        if not data:
            data = {}
        return cls(
            defect_patterns=[DefectPattern.from_dict(p) for p in data.get("defect_patterns", [])],
            successful_fixes=[FixRecord.from_dict(f) for f in data.get("successful_fixes", [])],
            team_workflow_notes=data.get("team_workflow_notes", []),
            general_patterns=data.get("general_patterns", []),
            anti_patterns=data.get("anti_patterns", []),
        )


@dataclass
class MagentContext:
    """Magent 的完整上下文状态"""
    project_id: str
    iteration: int = 0
    working_memory: Optional[WorkingMemory] = None
    episodic_memory: list = field(default_factory=list)  # 历史迭代摘要
    semantic_memory: SemanticMemory = field(default_factory=SemanticMemory)
    self_memory: SelfMemory = field(default_factory=SelfMemory)
    tokens_used: int = 0
    started_at: str = ""
    last_updated: str = ""

    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "iteration": self.iteration,
            "working_memory": self.working_memory.to_dict() if self.working_memory else None,
            "episodic_memory": [e.to_dict() for e in self.episodic_memory],
            "semantic_memory": self.semantic_memory.to_dict(),
            "self_memory": self.self_memory.to_dict(),
            "tokens_used": self.tokens_used,
            "started_at": self.started_at,
            "last_updated": self.last_updated,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MagentContext":
        return cls(
            project_id=data["project_id"],
            iteration=data.get("iteration", 0),
            working_memory=WorkingMemory.from_dict(data["working_memory"]) if data.get("working_memory") else None,
            episodic_memory=[Episode.from_dict(e) for e in data.get("episodic_memory", [])],
            semantic_memory=SemanticMemory.from_dict(data.get("semantic_memory", {})),
            self_memory=SelfMemory.from_dict(data.get("self_memory", {})),
            tokens_used=data.get("tokens_used", 0),
            started_at=data.get("started_at", ""),
            last_updated=data.get("last_updated", ""),
        )


# ============ 上下文压缩器 ============

class ContextCompressor:
    """
    上下文压缩器

    将工作记忆压缩为情景记忆
    """

    def compress(
        self,
        working: WorkingMemory,
        duration_seconds: int = 0,
    ) -> Episode:
        """
        将工作记忆压缩为情景记忆

        Args:
            working: 工作记忆
            duration_seconds: 迭代耗时

        Returns:
            情景记忆
        """
        # 生成摘要
        summary_parts = []
        if working.current_task:
            summary_parts.append(f"任务: {working.current_task}")
        if working.recent_actions:
            action_count = len(working.recent_actions)
            summary_parts.append(f"执行了 {action_count} 个操作")
        if working.discovered_defects:
            defect_count = len(working.discovered_defects)
            summary_parts.append(f"发现 {defect_count} 个缺陷")

        summary = "; ".join(summary_parts) if summary_parts else "无特殊活动"

        # 限制摘要长度
        if len(summary) > 500:
            summary = summary[:497] + "..."

        return Episode(
            iteration=working.iteration,
            summary=summary,
            defects_found=working.discovered_defects,
            improvements=0.0,  # 需要外部计算
            tokens_used=working.tokens_used,
            duration_seconds=duration_seconds,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def expand_context(
        self,
        episodes: list[Episode],
        max_tokens: int = 4000,
    ) -> str:
        """
        从情景记忆中恢复上下文

        Args:
            episodes: 情景记忆列表
            max_tokens: 最大 token 数

        Returns:
            压缩后的上下文字符串
        """
        if not episodes:
            return ""

        # 优先保留：最近的 + 有缺陷的 + 改进大的
        prioritized = sorted(
            episodes,
            key=lambda e: (
                e.defects_found and 1 or 0,  # 有缺陷优先
                e.iterations and 1 or 0,  # 有后续迭代优先
                e.iteration,  # 最近的优先
            ),
            reverse=True,
        )

        context_parts = []
        total_chars = 0
        max_chars = max_tokens * 4  # 粗略估算：1 token ≈ 4 chars

        for episode in prioritized:
            if episode.defects_found:
                part = f"[迭代 {episode.iteration}] {episode.summary}"
                if len(part) + total_chars > max_chars:
                    break
                context_parts.append(part)
                total_chars += len(part)

        return "\n".join(context_parts) if context_parts else ""


# ============ 上下文存储 ============

class ContextStore:
    """
    持久化存储 Magent 上下文

    功能：
    - 保存/加载工作记忆
    - 保存/加载情景记忆
    - 更新自我记忆
    - 上下文压缩
    """

    def __init__(
        self,
        storage_path: str | Path,
        max_episodes: int = 50,
    ):
        self.storage_path = Path(storage_path)
        self.max_episodes = max_episodes
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.compressor = ContextCompressor()

        # 文件路径
        self.context_file = self.storage_path / "context.json"
        self.episodes_file = self.storage_path / "episodes.json"
        self.self_memory_file = self.storage_path / "self_memory.json"

        # 内存缓存
        self._context_cache: Optional[MagentContext] = None

    def _load_json(self, file: Path) -> Any:
        """加载 JSON 文件"""
        if not file.exists():
            return None
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_json(self, file: Path, data: Any) -> None:
        """保存 JSON 文件"""
        with open(file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ===== 工作记忆 =====

    def save_working_memory(
        self,
        project_id: str,
        working: WorkingMemory,
        duration_seconds: int = 0,
    ) -> Episode:
        """
        保存工作记忆（并压缩为情景记忆）

        Args:
            project_id: 项目 ID
            working: 工作记忆
            duration_seconds: 迭代耗时

        Returns:
            压缩后的情景记忆
        """
        # 压缩为 Episode
        episode = self.compressor.compress(working, duration_seconds)

        # 保存到 episodes
        self._append_episode(project_id, episode)

        # 更新/创建上下文
        context = self.load_context(project_id)
        if not context:
            context = MagentContext(
                project_id=project_id,
                started_at=datetime.now(timezone.utc).isoformat(),
            )

        context.working_memory = working
        context.iteration = working.iteration
        context.last_updated = datetime.now(timezone.utc).isoformat()
        self._context_cache = context
        self._save_json(self.context_file, context.to_dict())

        return episode

    def load_working_memory(self, project_id: str) -> Optional[WorkingMemory]:
        """加载当前工作记忆"""
        context = self.load_context(project_id)
        return context.working_memory if context else None

    # ===== 情景记忆 =====

    def _append_episode(self, project_id: str, episode: Episode) -> None:
        """追加情景记忆"""
        episodes_data = self._load_json(self.episodes_file) or []
        episodes = [Episode.from_dict(e) for e in episodes_data]

        # 添加新 episode
        episodes.append(episode)

        # 限制数量
        if len(episodes) > self.max_episodes:
            episodes = episodes[-self.max_episodes :]

        self._save_json(
            self.episodes_file,
            [e.to_dict() for e in episodes],
        )

    def load_episodes(
        self,
        project_id: str,
        limit: int = 10,
    ) -> list[Episode]:
        """加载最近的上下文"""
        episodes_data = self._load_json(self.episodes_file) or []
        episodes = [Episode.from_dict(e) for e in episodes_data]

        # 按 iteration 降序排列，取前 N 个
        episodes.sort(key=lambda e: e.iteration, reverse=True)
        return episodes[:limit]

    def get_episode(self, project_id: str, iteration: int) -> Optional[Episode]:
        """获取指定 iteration 的情景记忆"""
        episodes = self.load_episodes(project_id, limit=self.max_episodes)
        for e in episodes:
            if e.iteration == iteration:
                return e
        return None

    # ===== 语义记忆 =====

    def save_semantic_memory(
        self,
        project_id: str,
        semantic: SemanticMemory,
    ) -> None:
        """保存语义记忆"""
        context = self.load_context(project_id)
        if not context:
            context = MagentContext(project_id=project_id)
        context.semantic_memory = semantic
        context.last_updated = datetime.now(timezone.utc).isoformat()
        self._save_json(self.context_file, context.to_dict())

    def load_semantic_memory(self, project_id: str) -> Optional[SemanticMemory]:
        """加载语义记忆"""
        context = self.load_context(project_id)
        return context.semantic_memory if context else None

    # ===== 自我记忆 =====

    def save_self_memory(self, memory: SelfMemory) -> None:
        """保存自我记忆（跨项目共享）"""
        self._save_json(self.self_memory_file, memory.to_dict())

    def load_self_memory(self) -> SelfMemory:
        """加载自我记忆（跨项目共享）"""
        data = self._load_json(self.self_memory_file)
        return SelfMemory.from_dict(data) if data else SelfMemory()

    def add_defect_pattern(
        self,
        pattern: str,
        severity: str,
        fix_suggestion: str,
    ) -> None:
        """添加缺陷模式"""
        memory = self.load_self_memory()

        # 检查是否已存在
        existing = None
        for p in memory.defect_patterns:
            if p.pattern == pattern:
                existing = p
                break

        if existing:
            existing.occurrences += 1
        else:
            memory.defect_patterns.append(
                DefectPattern(
                    pattern=pattern,
                    severity=severity,
                    fix_suggestion=fix_suggestion,
                    occurrences=1,
                )
            )

        self.save_self_memory(memory)

    def add_fix_record(
        self,
        defect_pattern: str,
        fix_description: str,
        fix_result: str,
        project_id: str = "",
    ) -> None:
        """添加修复记录"""
        memory = self.load_self_memory()
        memory.successful_fixes.append(
            FixRecord(
                defect_pattern=defect_pattern,
                fix_description=fix_description,
                fix_result=fix_result,
                project_id=project_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        )
        self.save_self_memory(memory)

    # ===== 完整上下文 =====

    def load_context(self, project_id: str) -> Optional[MagentContext]:
        """加载完整上下文"""
        if self._context_cache and self._context_cache.project_id == project_id:
            return self._context_cache

        data = self._load_json(self.context_file)
        if not data:
            return None
        context = MagentContext.from_dict(data)
        self._context_cache = context
        return context

    def delete_context(self, project_id: str) -> None:
        """删除项目的所有上下文"""
        if self.context_file.exists():
            self.context_file.unlink()
        self._context_cache = None

    def expand_for_prompt(
        self,
        project_id: str,
        max_tokens: int = 4000,
    ) -> str:
        """
        扩展上下文用于 prompt

        返回格式化的上下文字符串
        """
        episodes = self.load_episodes(project_id, limit=20)
        semantic = self.load_semantic_memory(project_id)

        parts = ["## 近期迭代摘要"]

        for ep in episodes[-5:]:  # 最近 5 次
            parts.append(f"- 迭代 {ep.iteration}: {ep.summary}")
            if ep.defects_found:
                parts.append(f"  缺陷: {', '.join(ep.defects_found)}")

        if semantic:
            parts.append("\n## 项目知识")
            if semantic.project_type:
                parts.append(f"- 项目类型: {semantic.project_type}")
            if semantic.tech_stack:
                parts.append(f"- 技术栈: {', '.join(semantic.tech_stack)}")
            if semantic.conventions:
                parts.append(f"- 规范: {', '.join(semantic.conventions[:3])}")

        context_str = "\n".join(parts)

        # 如果太长，压缩
        if len(context_str) > max_tokens * 4:
            episodes_data = self.load_episodes(project_id, limit=10)
            context_str = self.compressor.expand_context(episodes_data, max_tokens)

        return context_str
