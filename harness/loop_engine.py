"""
Harness Loop Engine - 循环执行引擎
驱动 Agent Team 自动循环执行
"""
import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable
from enum import Enum


class LoopState(Enum):
    """循环状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
    ERROR = "error"


@dataclass
class LoopStatus:
    """循环状态信息"""
    state: LoopState
    iteration: int
    current_task: str
    last_action: str
    completed_p0: int
    total_p0: int
    issues_count: int
    started_at: str
    last_updated: str


class HarnessLoop:
    """
    Harness 循环引擎

    功能：
    - 初始化项目结构
    - 启动 Claude Code 并注入 Loop CEO prompt
    - 监控循环状态
    - 处理循环信号
    - 支持暂停/恢复/停止
    """

    def __init__(
        self,
        project_path: str | Path,
        claude_path: str = "claude",
    ):
        self.project_path = Path(project_path)
        self.claude_path = claude_path
        self.team_dir = self.project_path / ".team"

        # 状态
        self.state: LoopStatus = self._default_state()
        self.process: Optional[subprocess.Popen] = None

        # 回调
        self.on_iteration: Optional[Callable] = None
        self.on_complete: Optional[Callable] = None
        self.on_error: Optional[Callable] = None

    def _default_state(self) -> LoopStatus:
        """默认状态"""
        now = datetime.now().isoformat()
        return LoopStatus(
            state=LoopState.IDLE,
            iteration=0,
            current_task="",
            last_action="",
            completed_p0=0,
            total_p0=0,
            issues_count=0,
            started_at=now,
            last_updated=now,
        )

    def init_project(self, requirement: str) -> None:
        """初始化项目结构"""
        self.project_path.mkdir(parents=True, exist_ok=True)
        self.team_dir.mkdir(parents=True, exist_ok=True)

        # 创建 README
        readme = self.project_path / "README.md"
        if not readme.exists():
            readme.write_text(f"# Project\n\nRequirement: {requirement}\n", encoding="utf-8")

        # 创建 state.json
        self._save_state()

        # 创建初始文件
        self._create_initial_files()

    def _create_initial_files(self) -> None:
        """创建初始文件"""
        # Backlog
        backlog = self.team_dir / "backlog.md"
        if not backlog.exists():
            backlog.write_text("# Backlog\n\n## P0 - 必须完成\n\n", encoding="utf-8")

        # Vision
        vision = self.team_dir / "vision.md"
        if not vision.exists():
            vision.write_text("# Project Vision\n\n", encoding="utf-8")

        # Issues
        issues = self.team_dir / "ITERATION_ISSUES.md"
        if not issues.exists():
            issues.write_text("# Iteration Issues\n\n", encoding="utf-8")

        # Log
        log = self.team_dir / "log.md"
        if not log.exists():
            log.write_text(f"# Execution Log\n\n## Started: {datetime.now().isoformat()}\n\n", encoding="utf-8")

    def _save_state(self) -> None:
        """保存状态到文件"""
        state_file = self.team_dir / "state.json"
        self.state.last_updated = datetime.now().isoformat()

        data = {
            "status": self.state.state.value,
            "iteration": self.state.iteration,
            "current_task": self.state.current_task,
            "last_action": self.state.last_action,
            "progress": {
                "completed_p0": self.state.completed_p0,
                "total_p0": self.state.total_p0,
            },
            "issues_count": self.state.issues_count,
            "started_at": self.state.started_at,
            "last_updated": self.state.last_updated,
        }

        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_state(self) -> LoopStatus:
        """从文件加载状态"""
        state_file = self.team_dir / "state.json"
        if not state_file.exists():
            return self._default_state()

        with open(state_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        return LoopStatus(
            state=LoopState(data.get("status", "idle")),
            iteration=data.get("iteration", 0),
            current_task=data.get("current_task", ""),
            last_action=data.get("last_action", ""),
            completed_p0=data.get("progress", {}).get("completed_p0", 0),
            total_p0=data.get("progress", {}).get("total_p0", 0),
            issues_count=data.get("issues_count", 0),
            started_at=data.get("started_at", ""),
            last_updated=data.get("last_updated", ""),
        )

    def _load_loop_ceo_prompt(self) -> str:
        """加载 Loop CEO prompt"""
        prompt_file = Path(__file__).parent.parent / ".team" / "prompts" / "ceo-loop.md"
        if prompt_file.exists():
            return prompt_file.read_text(encoding="utf-8")

        # Fallback: 返回基础 prompt
        return """# Loop CEO

你是一个自动循环执行器。持续执行直到完成。
"""

    def run(self, requirement: str, max_iterations: int = 100) -> dict:
        """
        运行项目

        Args:
            requirement: 项目需求
            max_iterations: 最大迭代次数

        Returns:
            执行结果
        """
        # 初始化
        self.init_project(requirement)
        self.state.state = LoopState.RUNNING
        self.state.started_at = datetime.now().isoformat()
        self._save_state()

        # 加载 Loop CEO prompt
        ceo_prompt = self._load_loop_ceo_prompt()

        # 构造初始消息
        initial_message = f"""{ceo_prompt}

---

# 新项目任务

## 需求
{requirement}

## 项目路径
{self.project_path}

## 启动

请立即开始执行：

1. 读取 .team/backlog.md 了解任务
2. 开始循环执行
3. 持续执行直到完成

【开始执行】
"""

        # 启动 Claude Code
        try:
            return self._run_with_claude(initial_message, max_iterations)
        except Exception as e:
            self.state.state = LoopState.ERROR
            self._save_state()
            if self.on_error:
                self.on_error(e)
            return {"success": False, "error": str(e)}

    def _run_with_claude(self, initial_message: str, max_iterations: int) -> dict:
        """
        使用 Claude Code 运行

        注意：这是简化版，实际需要根据 Claude Code CLI 的接口调整
        """
        print(f"[Harness] 启动 Claude Code...")
        print(f"[Harness] 项目: {self.project_path}")

        # 方法 1: 使用 claude -p (prompt 模式)
        # claude -p "prompt" --model sonnet

        # 方法 2: 使用 claude (交互模式)
        # claude --continue

        # 这里使用 subprocess，实际需要根据 Claude Code CLI 接口调整
        try:
            # 尝试调用 Claude Code
            result = subprocess.run(
                [self.claude_path, "-p", initial_message],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=str(self.project_path),
            )

            if result.returncode == 0:
                output = result.stdout
            else:
                output = result.stderr or "Claude CLI not available"

            # 解析输出
            return self._parse_output(output)

        except FileNotFoundError:
            # Claude CLI 不可用，返回模拟结果
            return self._simulate_run(initial_message, max_iterations)

        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Timeout"}

    def _simulate_run(self, initial_message: str, max_iterations: int) -> dict:
        """
        模拟运行（当 Claude CLI 不可用时）

        实际部署时应使用真实 CLI
        """
        print("[Harness] Claude CLI 不可用，使用模拟模式")

        # 模拟循环执行
        for i in range(1, min(max_iterations + 1, 6)):
            self.state.iteration = i
            self.state.current_task = f"Task-{i}"
            self.state.last_action = f"Iteration {i} completed"
            self._save_state()

            print(f"[Harness] 迭代 {i}/{max_iterations}")

            # 模拟回调
            if self.on_iteration:
                self.on_iteration(self.state)

            # 模拟完成条件
            if i >= 5:
                break

            time.sleep(0.5)

        self.state.state = LoopState.DONE
        self._save_state()

        if self.on_complete:
            self.on_complete(self.state)

        return {
            "success": True,
            "iterations": self.state.iteration,
            "state": self.state,
            "mode": "simulated",
        }

    def _parse_output(self, output: str) -> dict:
        """解析 Claude Code 输出"""
        # 检查是否完成
        done = "[DONE]" in output

        # 更新状态
        if done:
            self.state.state = LoopState.DONE
        else:
            self.state.state = LoopState.RUNNING

        self._save_state()

        if done and self.on_complete:
            self.on_complete(self.state)

        return {
            "success": done,
            "output": output,
            "state": self.state,
        }

    def pause(self) -> None:
        """暂停循环"""
        self.state.state = LoopState.PAUSED
        self._save_state()
        print("[Harness] 暂停")

    def resume(self) -> None:
        """恢复循环"""
        self.state.state = LoopState.RUNNING
        self._save_state()
        print("[Harness] 恢复")

    def stop(self) -> None:
        """停止循环"""
        self.state.state = LoopState.DONE
        self._save_state()
        if self.process:
            self.process.terminate()
        print("[Harness] 停止")

    def get_status(self) -> dict:
        """获取状态"""
        state = self.load_state()
        return {
            "state": state.state.value,
            "iteration": state.iteration,
            "current_task": state.current_task,
            "progress": f"{state.completed_p0}/{state.total_p0}",
            "issues": state.issues_count,
            "started_at": state.started_at,
        }
