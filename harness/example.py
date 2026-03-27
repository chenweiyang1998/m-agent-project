"""
Magent Harness Example - 使用示例
演示如何使用 Harness 核心组件
"""
from pathlib import Path

from harness import (
    # 核心组件
    CheckpointManager,
    TokenBudget,
    TokenBudgetManager,
    ActivityLogger,
    ContextStore,
    WorkingMemory,
    IterationEngine,
    IterationDecision,
    IterationResult,
    # 可靠性组件
    SelfImprovementLoop,
    HealthMonitor,
    ErrorRecovery,
    ConvergenceDetector,
    # 类型
    AgentType,
    ActionType,
    DefectSeverity,
)


def create_harness(
    project_id: str,
    storage_path: str = "./harness_data",
) -> dict:
    """
    创建 Harness 实例

    Args:
        project_id: 项目 ID
        storage_path: 存储路径

    Returns:
        Harness 组件字典
    """
    storage = Path(storage_path) / project_id
    storage.mkdir(parents=True, exist_ok=True)

    # 1. Checkpoint Manager
    checkpoint_manager = CheckpointManager(
        storage_path=storage / "checkpoints",
        max_checkpoints=5,
    )

    # 2. Token Budget Manager
    budget = TokenBudget(
        hourly_limit=100_000,
        daily_limit=500_000,
        per_iteration_soft=5_000,
        per_iteration_hard=10_000,
        global_limit=5_000_000,
    )
    token_budget_manager = TokenBudgetManager(
        budget=budget,
        storage_path=storage / "budget",
        enabled=False,  # 默认禁用，后续有需要再开启
    )

    # 3. Activity Logger
    activity_logger = ActivityLogger(
        log_path=storage / "logs",
        project_id=project_id,
    )

    # 4. Context Store
    context_store = ContextStore(
        storage_path=storage / "context",
    )

    # 5. Self-Improvement Loop
    self_improvement = SelfImprovementLoop(
        context_store=context_store,
        activity_logger=activity_logger,
    )

    # 6. Health Monitor
    health_monitor = HealthMonitor(
        activity_logger=activity_logger,
        timeout_seconds=1800,  # 30 分钟
    )

    # 7. Error Recovery
    error_recovery = ErrorRecovery(
        checkpoint_manager=checkpoint_manager,
        activity_logger=activity_logger,
        max_retries=3,
    )

    # 8. Convergence Detector
    convergence_detector = ConvergenceDetector(
        activity_logger=activity_logger,
        window_size=5,
        improvement_threshold=0.01,
    )

    # 9. Iteration Engine
    iteration_engine = IterationEngine(
        checkpoint_manager=checkpoint_manager,
        token_budget_manager=token_budget_manager,
        activity_logger=activity_logger,
        context_store=context_store,
        max_iterations=100,
    )

    return {
        "project_id": project_id,
        "checkpoint_manager": checkpoint_manager,
        "token_budget_manager": token_budget_manager,
        "activity_logger": activity_logger,
        "context_store": context_store,
        "self_improvement": self_improvement,
        "health_monitor": health_monitor,
        "error_recovery": error_recovery,
        "convergence_detector": convergence_detector,
        "iteration_engine": iteration_engine,
    }


def example_usage():
    """使用示例"""
    # 创建 Harness
    harness = create_harness(
        project_id="todo-forest",
        storage_path="./harness_data",
    )

    # 设置回调
    def on_budget_exceeded(result):
        print(f"预算超限: {result.reason}")

    def on_project_complete(checkpoint):
        print(f"项目完成: {checkpoint.iteration} 次迭代")

    harness["iteration_engine"].on_budget_exceeded = on_budget_exceeded
    harness["iteration_engine"].on_project_complete = on_project_complete

    # 示例：报告缺陷
    defect = harness["self_improvement"].report_defect(
        description="CPO 未进行任务拆解",
        severity="high",
        source="Tester",
        affected_component="CEO",
        suggested_fix="在 CEO 工作流中增加任务拆解步骤",
    )
    print(f"报告缺陷: {defect.id}")

    # 示例：检查预算
    result = harness["token_budget_manager"].add_usage(5000, "todo-forest")
    print(f"预算检查: {result.reason}")

    # 示例：记录活动
    harness["activity_logger"].log(
        agent=AgentType.CEO,
        action=ActionType.DISPATCH,
        iteration=1,
        target="Tester",
        result="分配任务 TASK-1.1",
    )

    # 示例：打印时间线
    timeline = harness["activity_logger"].print_timeline(iteration=1)
    print(timeline)

    # 示例：检查健康状态
    health = harness["health_monitor"].check_health(current_iteration=1)
    print(f"健康状态: {health.level}")

    # 示例：使用迭代引擎
    def execute_iteration(iteration: int, working_memory: WorkingMemory) -> IterationResult:
        """执行迭代的回调"""
        # 这里会调用实际的 Agent Team
        # 返回迭代结果
        return IterationResult(
            iteration=iteration,
            decision=IterationDecision.CONTINUE,
            improvements=0.1,
            tokens_used=5000,
        )

    # 运行迭代循环
    # result = harness["iteration_engine"].run("todo-forest", execute_iteration)
    # print(f"最终结果: {result.decision}")

    # 获取状态报告
    print("\n=== Token 使用报告 ===")
    print(harness["token_budget_manager"].get_usage_report())

    print("\n=== 缺陷摘要 ===")
    print(harness["self_improvement"].get_defect_summary())

    print("\n=== 错误摘要 ===")
    print(harness["error_recovery"].get_error_summary())

    # 关闭日志
    harness["activity_logger"].close()


if __name__ == "__main__":
    example_usage()
