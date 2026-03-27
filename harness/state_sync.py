"""
State Sync - Harness 与 Agent Team 状态同步
负责读写 .team/ 目录下的文件，保持状态同步
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .context_store import WorkingMemory
from .self_improvement import Defect


@dataclass
class IterationState:
    """迭代状态"""
    iteration: int
    status: str  # running/completed/failed/paused
    completed_tasks: list[str]
    pending_tasks: list[str]
    defects_found: list[dict]
    tokens_used: int
    notes: str = ""


class StateSync:
    """
    状态同步器

    功能：
    - 从 Agent Team 加载状态（backlog.md, tasks/active.md 等）
    - 保存 Harness 上下文供 Agent 读取
    - 从 ITERATION_ISSUES.md 提取缺陷
    """

    def __init__(self, project_path: str | Path):
        self.project_path = Path(project_path)
        self.team_dir = self.project_path / ".team"

    # ============ Harness 上下文读写 ============

    def save_harness_context(
        self,
        iteration: int,
        tokens_used: int,
        recent_defects: list[str],
        current_task: str = "",
        status: str = "running",
    ) -> None:
        """
        保存 Harness 上下文到 JSON 文件

        Agent Team 会在执行前读取此文件
        """
        context = {
            "harness_version": "2.8",
            "iteration": iteration,
            "tokens_used": tokens_used,
            "recent_defects": recent_defects,
            "current_task": current_task,
            "status": status,
        }

        context_file = self.team_dir / "harness_context.json"
        with open(context_file, "w", encoding="utf-8") as f:
            json.dump(context, f, ensure_ascii=False, indent=2)

    def load_harness_context(self) -> dict:
        """加载 Harness 上下文"""
        context_file = self.team_dir / "harness_context.json"
        if not context_file.exists():
            return {
                "iteration": 0,
                "tokens_used": 0,
                "recent_defects": [],
                "current_task": "",
                "status": "init",
            }

        with open(context_file, "r", encoding="utf-8") as f:
            return json.load(f)

    # ============ Agent Team 状态读取 ============

    def load_backlog(self) -> dict:
        """加载 backlog"""
        backlog_file = self.team_dir / "backlog.md"
        if not backlog_file.exists():
            return {"items": [], "raw": ""}

        with open(backlog_file, "r", encoding="utf-8") as f:
            content = f.read()

        return self._parse_backlog(content)

    def load_active_tasks(self) -> list[str]:
        """加载当前任务"""
        active_file = self.team_dir / "tasks" / "active.md"
        if not active_file.exists():
            return []

        with open(active_file, "r", encoding="utf-8") as f:
            content = f.read()

        # 解析任务列表
        tasks = []
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("- [ ]") or line.startswith("- [x]"):
                task = line.replace("- [ ]", "").replace("- [x]", "").strip()
                tasks.append(task)

        return tasks

    def load_vision(self) -> str:
        """加载项目愿景"""
        vision_file = self.team_dir / "vision.md"
        if not vision_file.exists():
            return ""
        with open(vision_file, "r", encoding="utf-8") as f:
            return f.read()

    def load_product_spec(self) -> str:
        """加载产品规格"""
        spec_file = self.team_dir / "SPEC.md"
        if not spec_file.exists():
            return ""
        with open(spec_file, "r", encoding="utf-8") as f:
            return f.read()

    # ============ 缺陷提取 ============

    def extract_defects(self) -> list[Defect]:
        """从 ITERATION_ISSUES.md 提取缺陷"""
        issues_file = self.team_dir / "ITERATION_ISSUES.md"
        if not issues_file.exists():
            return []

        with open(issues_file, "r", encoding="utf-8") as f:
            content = f.read()

        defects = []
        # 简单解析：查找 ## 缺陷 N: 格式
        pattern = r"## 缺陷 #(\d+):\s+(.+?)(?:\n###|\n##|\Z)"
        matches = re.findall(pattern, content, re.DOTALL)

        for num, desc in matches:
            defects.append(Defect(
                id=f"defect-{num}",
                description=desc.strip(),
                severity="medium",  # 默认中等
                source="Agent",
                affected_component="unknown",
            ))

        return defects

    def append_issue(self, issue_text: str) -> None:
        """追加问题到 ITERATION_ISSUES.md"""
        issues_file = self.team_dir / "ITERATION_ISSUES.md"
        self.team_dir.mkdir(parents=True, exist_ok=True)

        # 读取现有编号
        existing_num = 0
        if issues_file.exists():
            with open(issues_file, "r", encoding="utf-8") as f:
                content = f.read()
            matches = re.findall(r"缺陷 #(\d+)", content)
            if matches:
                existing_num = max(int(m) for m in matches)

        new_num = existing_num + 1
        new_issue = f"\n## 缺陷 #{new_num}: {issue_text}\n"
        new_issue += f"- 发现时间: 迭代过程中\n"
        new_issue += f"- 来源: Agent Team\n"

        with open(issues_file, "a", encoding="utf-8") as f:
            f.write(new_issue)

    # ============ 状态保存 ============

    def save_iteration_state(self, state: IterationState) -> None:
        """保存迭代状态"""
        state_file = self.team_dir / "iteration_state.json"
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump({
                "iteration": state.iteration,
                "status": state.status,
                "completed_tasks": state.completed_tasks,
                "pending_tasks": state.pending_tasks,
                "defects_found": state.defects_found,
                "tokens_used": state.tokens_used,
                "notes": state.notes,
            }, f, ensure_ascii=False, indent=2)

    def load_iteration_state(self) -> Optional[IterationState]:
        """加载迭代状态"""
        state_file = self.team_dir / "iteration_state.json"
        if not state_file.exists():
            return None

        with open(state_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        return IterationState(**data)

    # ============ 辅助方法 ============

    def _parse_backlog(self, content: str) -> dict:
        """解析 backlog.md"""
        items = []
        current_priority = "P2"

        for line in content.split("\n"):
            line = line.strip()

            if line.startswith("### P"):
                current_priority = line.replace("###", "").strip()
            elif line.startswith("|") and "-" not in line and "功能" not in line:
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 3:
                    items.append({
                        "priority": current_priority,
                        "feature": parts[1] if len(parts) > 1 else "",
                        "status": parts[2] if len(parts) > 2 else "",
                    })

        return {"items": items, "raw": content}

    def ensure_team_dir(self) -> None:
        """确保 .team 目录存在"""
        self.team_dir.mkdir(parents=True, exist_ok=True)
        (self.team_dir / "tasks").mkdir(exist_ok=True)

    def is_project_ready(self) -> bool:
        """检查项目是否准备好（是否有 vision.md）"""
        return (self.team_dir / "vision.md").exists()

    def get_project_name(self) -> str:
        """获取项目名称"""
        # 尝试从 README 或 vision 读取
        readme = self.project_path / "README.md"
        if readme.exists():
            with open(readme, "r", encoding="utf-8") as f:
                first_line = f.readline().strip()
                if first_line.startswith("# "):
                    return first_line[2:].strip()

        return self.project_path.name
