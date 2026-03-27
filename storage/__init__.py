"""
Storage - 状态持久化存储
基于 JSON 的轻量级存储层
"""
import json
from pathlib import Path
from typing import Optional, Any, Dict
from datetime import datetime, timezone


class Storage:
    """
    轻量级 JSON 存储

    功能：
    - 简单的 key-value 存储
    - 自动保存/加载
    - 支持复杂数据结构
    """

    def __init__(self, storage_path: str | Path):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.data_file = self.storage_path / "store.json"
        self._data: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """从文件加载数据"""
        if self.data_file.exists():
            with open(self.data_file, "r", encoding="utf-8") as f:
                self._data = json.load(f)

    def _save(self) -> None:
        """保存数据到文件"""
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default: Any = None) -> Any:
        """获取值"""
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """设置值"""
        self._data[key] = value
        self._save()

    def delete(self, key: str) -> None:
        """删除值"""
        if key in self._data:
            del self._data[key]
            self._save()

    def clear(self) -> None:
        """清空所有数据"""
        self._data.clear()
        self._save()

    def keys(self) -> list:
        """获取所有键"""
        return list(self._data.keys())

    def items(self) -> dict:
        """获取所有数据"""
        return self._data.copy()

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.set(key, value)


class ProjectStore(Storage):
    """
    项目状态存储

    专门用于存储项目相关状态
    """

    def __init__(self, storage_path: str | Path):
        super().__init__(storage_path)

    def save_project_state(
        self,
        project_id: str,
        state: dict,
    ) -> None:
        """保存项目状态"""
        projects = self.get("projects", {})
        projects[project_id] = {
            **state,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self.set("projects", projects)

    def load_project_state(self, project_id: str) -> Optional[dict]:
        """加载项目状态"""
        projects = self.get("projects", {})
        return projects.get(project_id)

    def list_projects(self) -> list[str]:
        """列出所有项目"""
        return list(self.get("projects", {}).keys())

    def delete_project(self, project_id: str) -> None:
        """删除项目"""
        projects = self.get("projects", {})
        if project_id in projects:
            del projects[project_id]
            self.set("projects", projects)
