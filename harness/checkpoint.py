"""
Checkpoint Manager - 断点续行
保存和恢复 agent 迭代状态，支持崩溃后自动恢复
"""
import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from enum import Enum


class CheckpointStatus(Enum):
    """检查点状态"""
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


@dataclass
class Checkpoint:
    """检查点数据"""
    project_id: str
    iteration: int
    status: str
    project_state: dict = field(default_factory=dict)
    agent_context: str = ""  # 压缩后的 agent 上下文
    pending_tasks: list = field(default_factory=list)
    tokens_used: int = 0
    started_at: str = ""
    checkpoint_at: str = ""
    version: str = "1.0"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Checkpoint":
        return cls(**data)


class CheckpointManager:
    """
    检查点管理器

    功能：
    - 每个 iteration 完成后自动保存 checkpoint
    - 支持从 last checkpoint 恢复
    - 保留最近 N 个检查点用于回滚
    """

    def __init__(
        self,
        storage_path: str | Path,
        max_checkpoints: int = 5,
    ):
        self.storage_path = Path(storage_path)
        self.max_checkpoints = max_checkpoints
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def _get_checkpoint_file(self, project_id: str, iteration: int) -> Path:
        """获取检查点文件路径"""
        return self.storage_path / f"{project_id}_iter{iteration:04d}.json"

    def _get_latest_file(self, project_id: str) -> Path:
        """获取最新的检查点文件"""
        return self.storage_path / f"{project_id}_latest.json"

    def save(self, checkpoint: Checkpoint) -> Path:
        """
        保存检查点

        Args:
            checkpoint: 检查点数据

        Returns:
            保存的文件路径
        """
        checkpoint.checkpoint_at = datetime.now(timezone.utc).isoformat()

        # 保存到 iteration 文件
        iter_file = self._get_checkpoint_file(
            checkpoint.project_id, checkpoint.iteration
        )
        with open(iter_file, "w", encoding="utf-8") as f:
            json.dump(checkpoint.to_dict(), f, ensure_ascii=False, indent=2)

        # 保存到 latest 文件
        latest_file = self._get_latest_file(checkpoint.project_id)
        with open(latest_file, "w", encoding="utf-8") as f:
            json.dump(checkpoint.to_dict(), f, ensure_ascii=False, indent=2)

        # 清理旧检查点
        self._cleanup_old_checkpoints(checkpoint.project_id)

        return iter_file

    def _cleanup_old_checkpoints(self, project_id: str) -> None:
        """清理旧的检查点，只保留最近的 N 个"""
        pattern = f"{project_id}_iter*.json"
        checkpoint_files = sorted(
            self.storage_path.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for old_file in checkpoint_files[self.max_checkpoints :]:
            old_file.unlink()

    def load_latest(self, project_id: str) -> Optional[Checkpoint]:
        """
        加载最新的检查点

        Args:
            project_id: 项目 ID

        Returns:
            检查点数据，如果不存在返回 None
        """
        latest_file = self._get_latest_file(project_id)
        if not latest_file.exists():
            return None

        with open(latest_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Checkpoint.from_dict(data)

    def load(self, project_id: str, iteration: int) -> Optional[Checkpoint]:
        """
        加载指定 iteration 的检查点

        Args:
            project_id: 项目 ID
            iteration: 迭代编号

        Returns:
            检查点数据，如果不存在返回 None
        """
        iter_file = self._get_checkpoint_file(project_id, iteration)
        if not iter_file.exists():
            return None

        with open(iter_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Checkpoint.from_dict(data)

    def exists(self, project_id: str) -> bool:
        """检查是否存在检查点"""
        return self._get_latest_file(project_id).exists()

    def delete(self, project_id: str) -> None:
        """删除项目的所有检查点"""
        pattern = f"{project_id}*.json"
        for f in self.storage_path.glob(pattern):
            f.unlink()

    def list_checkpoints(self, project_id: str) -> list[int]:
        """列出项目的所有检查点 iteration"""
        pattern = f"{project_id}_iter*.json"
        checkpoints = []
        for f in self.storage_path.glob(pattern):
            name = f.stem
            # 提取 iteration 编号
            if "_iter" in name:
                try:
                    iter_num = int(name.split("_iter")[1])
                    checkpoints.append(iter_num)
                except ValueError:
                    continue
        return sorted(checkpoints)

    def create_initial(
        self,
        project_id: str,
        project_state: Optional[dict] = None,
    ) -> Checkpoint:
        """
        创建初始检查点

        Args:
            project_id: 项目 ID
            project_state: 项目初始状态

        Returns:
            新创建的检查点
        """
        checkpoint = Checkpoint(
            project_id=project_id,
            iteration=0,
            status=CheckpointStatus.ACTIVE.value,
            project_state=project_state or {},
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        self.save(checkpoint)
        return checkpoint

    def mark_completed(self, checkpoint: Checkpoint) -> Checkpoint:
        """标记检查点为已完成"""
        checkpoint.status = CheckpointStatus.COMPLETED.value
        self.save(checkpoint)
        return checkpoint

    def mark_failed(self, checkpoint: Checkpoint) -> Checkpoint:
        """标记检查点为失败"""
        checkpoint.status = CheckpointStatus.FAILED.value
        self.save(checkpoint)
        return checkpoint

    def mark_paused(self, checkpoint: Checkpoint) -> Checkpoint:
        """标记检查点为暂停"""
        checkpoint.status = CheckpointStatus.PAUSED.value
        self.save(checkpoint)
        return checkpoint
