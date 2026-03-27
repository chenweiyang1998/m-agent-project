#!/usr/bin/env python3
"""
Magent Harness CLI - 使用 Loop Engine
通过 Harness 循环引擎驱动 Agent Team 自动执行
"""
import sys
import io
from pathlib import Path

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, str(Path(__file__).parent))

from harness import HarnessLoop, LoopState, LoopStatus


class HarnessCLI:
    """Harness CLI - 使用 Loop Engine"""

    def __init__(self):
        self.loop: HarnessLoop = None
        self.project_path: Path = None

    def print_banner(self):
        print("=" * 60)
        print("  MAGENT - 24/7 Automated Development")
        print("  Loop Engine + Agent Team")
        print("=" * 60)
        print()

    def handle_run(self, requirement: str):
        """运行项目"""
        # 提取项目名称
        words = requirement.split()[:3]
        project_id = "".join(w.capitalize() for w in words if w.isascii()) or "UntitledProject"

        print(f"\n*** Starting Project: {project_id} ***\n")

        # 创建 Harness Loop
        self.project_path = Path("./projects") / project_id
        self.loop = HarnessLoop(self.project_path)

        # 设置回调
        def on_iteration(state: LoopStatus):
            print(f"[Iter {state.iteration}] {state.current_task}")
            print(f"  Progress: {state.completed_p0}/{state.total_p0} P0 tasks")

        def on_complete(state: LoopStatus):
            print(f"\n*** Project Complete ***")
            print(f"Total iterations: {state.iteration}")
            print(f"Completed: {state.completed_p0} P0 tasks")

        self.loop.on_iteration = on_iteration
        self.loop.on_complete = on_complete

        # 运行
        result = self.loop.run(requirement)

        if result.get("success"):
            print(f"\nMode: {result.get('mode', 'claude')}")
        else:
            print(f"\nError: {result.get('error')}")

    def handle_status(self):
        """查看状态"""
        if self.loop:
            status = self.loop.get_status()
            print(f"\n--- Status ---")
            for k, v in status.items():
                print(f"  {k}: {v}")
        else:
            print("\nNo active project")

    def handle_log(self):
        """查看日志"""
        if self.project_path:
            log_file = self.project_path / ".team" / "log.md"
            if log_file.exists():
                print("\n--- Execution Log ---")
                print(log_file.read_text(encoding="utf-8"))
            else:
                print("No log file")
        else:
            print("\nNo active project")

    def print_help(self):
        print("Commands:")
        print("  <requirement>  - Start new project")
        print("  :status        - Show project status")
        print("  :log           - Show execution log")
        print("  :state         - Show state.json")
        print("  :quit          - Quit")
        print()

    def interactive_loop(self):
        """交互循环"""
        self.print_banner()
        self.print_help()

        while True:
            try:
                user_input = input("\n[magent] ").strip()

                if not user_input:
                    continue

                if user_input.startswith(":"):
                    cmd = user_input[1:].strip()
                    if cmd == "quit":
                        print("Goodbye!")
                        break
                    elif cmd == "status":
                        self.handle_status()
                    elif cmd == "log":
                        self.handle_log()
                    elif cmd == "state":
                        self.handle_state()
                    else:
                        print(f"Unknown command: {cmd}")
                else:
                    self.handle_run(user_input)

            except KeyboardInterrupt:
                print("\n\nUse :quit to exit")
                continue
            except EOFError:
                break

        print("\nSession ended.")

    def handle_state(self):
        """查看 state.json"""
        if self.project_path:
            state_file = self.project_path / ".team" / "state.json"
            if state_file.exists():
                import json
                print("\n--- state.json ---")
                print(json.dumps(json.loads(state_file.read_text(encoding="utf-8")), indent=2))
            else:
                print("No state file")
        else:
            print("\nNo active project")


def main():
    cli = HarnessCLI()
    cli.interactive_loop()


if __name__ == "__main__":
    main()
