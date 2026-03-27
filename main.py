#!/usr/bin/env python3
"""
Magent Main Entry - 主入口
接收需求，启动 Agent Team，自动迭代直到交付
"""
import argparse
import sys
import json
from pathlib import Path
from datetime import datetime

# 添加当前目录到 path
sys.path.insert(0, str(Path(__file__).parent))

from harness import (
    CheckpointManager,
    TokenBudget,
    TokenBudgetManager,
    ActivityLogger,
    ContextStore,
    AgentType,
    ActionType,
)
from harness.agent_runner import AgentRunner, RunnerConfig
from harness.state_sync import StateSync


def setup_harness(project_id: str, storage_path: str = "./harness_data") -> dict:
    """
    初始化 Harness

    Args:
        project_id: 项目 ID
        storage_path: 存储路径

    Returns:
        Harness 组件字典
    """
    storage = Path(storage_path) / project_id
    storage.mkdir(parents=True, exist_ok=True)

    # Activity Logger
    activity_logger = ActivityLogger(
        log_path=storage / "logs",
        project_id=project_id,
    )
    activity_logger.log(
        agent=AgentType.HARNESS,
        action=ActionType.PROJECT_START,
        result=f"Harness 初始化",
    )

    # Checkpoint Manager
    checkpoint_manager = CheckpointManager(
        storage_path=storage / "checkpoints",
    )

    # Token Budget (disabled)
    token_budget = TokenBudgetManager(
        budget=TokenBudget(),
        storage_path=storage / "budget",
        enabled=False,
    )

    # Context Store
    context_store = ContextStore(
        storage_path=storage / "context",
    )

    return {
        "project_id": project_id,
        "storage": storage,
        "activity_logger": activity_logger,
        "checkpoint_manager": checkpoint_manager,
        "token_budget": token_budget,
        "context_store": context_store,
    }


def run_project(
    project_id: str,
    requirement: str,
    project_path: str = "./projects",
    max_iterations: int = 10,
) -> dict:
    """
    运行项目

    Args:
        project_id: 项目 ID
        requirement: 项目需求
        project_path: 项目路径
        max_iterations: 最大迭代次数

    Returns:
        执行结果
    """
    print(f"\n{'='*60}")
    print(f"Magent - 24/7 无人值守迭代系统")
    print(f"{'='*60}\n")

    # 初始化 Harness
    harness = setup_harness(project_id)
    activity_logger = harness["activity_logger"]

    # 创建项目路径
    project_dir = Path(project_path) / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    # 配置 Agent Runner
    config = RunnerConfig(
        timeout_seconds=1800,  # 30 分钟
        max_retries=3,
    )

    # 创建 Runner
    runner = AgentRunner(
        project_path=project_dir,
        config=config,
        activity_logger=activity_logger,
    )

    # 设置回调
    def on_iteration_start(iteration: int):
        print(f"\n[迭代 {iteration}] 开始...")

    def on_iteration_complete(iteration: int, result):
        print(f"[迭代 {iteration}] 完成 - 任务: {len(result.completed_tasks)}, "
              f"缺陷: {len(result.defects_found)}")

        if result.error:
            print(f"  错误: {result.error}")

    runner.on_iteration_start = on_iteration_start
    runner.on_iteration_complete = on_iteration_complete

    # 运行项目
    print(f"项目: {project_id}")
    print(f"需求: {requirement}")
    print(f"最大迭代: {max_iterations}")
    print(f"项目路径: {project_dir}\n")

    activity_logger.log(
        agent=AgentType.HARNESS,
        action=ActionType.PROJECT_START,
        result=f"开始执行项目",
        details={
            "project_id": project_id,
            "requirement": requirement[:200],
        },
    )

    start_time = datetime.now()

    try:
        results = runner.run_full_project(
            requirement=requirement,
            max_iterations=max_iterations,
            project_name=project_id,
        )

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        # 统计
        total_iterations = len(results)
        successful = sum(1 for r in results if r.success)
        total_tasks = sum(len(r.completed_tasks) for r in results)
        total_defects = sum(len(r.defects_found) for r in results)

        # 输出结果
        print(f"\n{'='*60}")
        print(f"项目执行完成")
        print(f"{'='*60}")
        print(f"总迭代: {total_iterations}")
        print(f"成功: {successful}")
        print(f"完成任务: {total_tasks}")
        print(f"发现缺陷: {total_defects}")
        print(f"耗时: {duration/60:.1f} 分钟")
        print(f"项目路径: {project_dir}")

        activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.PROJECT_COMPLETE,
            result=f"项目完成",
            details={
                "total_iterations": total_iterations,
                "successful": successful,
                "total_tasks": total_tasks,
                "total_defects": total_defects,
                "duration_seconds": duration,
            },
        )

        activity_logger.close()

        return {
            "success": True,
            "project_id": project_id,
            "project_path": str(project_dir),
            "iterations": total_iterations,
            "successful": successful,
            "duration": duration,
        }

    except KeyboardInterrupt:
        print("\n\n用户中断")
        activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ITERATION_PAUSED,
            result="用户中断",
        )
        activity_logger.close()
        return {
            "success": False,
            "reason": "interrupted",
        }

    except Exception as e:
        print(f"\n\n错误: {e}")
        activity_logger.log(
            agent=AgentType.HARNESS,
            action=ActionType.ERROR_RECOVERY,
            result=f"执行错误: {e}",
        )
        activity_logger.close()
        raise


def interactive_mode():
    """交互式模式"""
    print("Magent 交互式模式")
    print("=" * 40)

    project_id = input("项目名称: ").strip()
    if not project_id:
        project_id = f"project-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    print("\n请输入项目需求（完成后输入空行）:")
    lines = []
    while True:
        line = input()
        if not line and lines:
            break
        lines.append(line)

    requirement = "\n".join(lines)

    max_iterations = input("\n最大迭代次数 [默认: 10]: ").strip()
    max_iterations = int(max_iterations) if max_iterations else 10

    run_project(
        project_id=project_id,
        requirement=requirement,
        max_iterations=max_iterations,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Magent - 24/7 无人值守迭代系统"
    )
    parser.add_argument(
        "--project", "-p",
        help="项目名称",
    )
    parser.add_argument(
        "--requirement", "-r",
        help="项目需求",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="交互式模式",
    )
    parser.add_argument(
        "--max-iterations", "-n",
        type=int,
        default=10,
        help="最大迭代次数 [默认: 10]",
    )
    parser.add_argument(
        "--project-path",
        default="./projects",
        help="项目存储路径 [默认: ./projects]",
    )
    parser.add_argument(
        "--storage-path",
        default="./harness_data",
        help="Harness 数据路径 [默认: ./harness_data]",
    )

    args = parser.parse_args()

    if args.interactive or not (args.project and args.requirement):
        interactive_mode()
    else:
        run_project(
            project_id=args.project,
            requirement=args.requirement,
            project_path=args.project_path,
            max_iterations=args.max_iterations,
        )


if __name__ == "__main__":
    main()
