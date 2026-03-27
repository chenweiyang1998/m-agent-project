"""
Harness Integration Test - 完整集成测试
"""
import tempfile
import shutil
from pathlib import Path

from harness import (
    # Core
    CheckpointManager, Checkpoint, CheckpointStatus,
    TokenBudget, TokenBudgetManager,
    ActivityLogger, AgentType, ActionType,
    ContextStore, WorkingMemory, Episode,
    IterationEngine, IterationDecision, IterationResult,
    # Reliability
    SelfImprovementLoop, DefectSeverity,
    HealthMonitor,
    ErrorRecovery, ErrorCategory,
    ConvergenceDetector,
)


def test_checkpoint_manager():
    """测试检查点管理器"""
    print("\n=== Test: Checkpoint Manager ===")
    tmpdir = tempfile.mkdtemp()

    try:
        cm = CheckpointManager(storage_path=tmpdir, max_checkpoints=3)

        # 创建初始检查点
        cp = cm.create_initial("test-project", {"name": "Test"})
        assert cp.iteration == 0
        print(f"  [OK] Initial checkpoint: iter {cp.iteration}")

        # 保存更新
        cp.iteration = 1
        cm.save(cp)
        cp.iteration = 2
        cm.save(cp)

        # 加载最新
        loaded = cm.load_latest("test-project")
        assert loaded.iteration == 2
        print(f"  [OK] Load latest: iter {loaded.iteration}")

        # 列表
        checkpoints = cm.list_checkpoints("test-project")
        assert len(checkpoints) == 3
        print(f"  [OK] List checkpoints: {checkpoints}")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_token_budget_disabled():
    """测试 Token 预算（禁用模式）"""
    print("\n=== Test: Token Budget (Disabled) ===")
    tmpdir = tempfile.mkdtemp()

    try:
        budget = TokenBudget(
            hourly_limit=1000,
            daily_limit=5000,
            per_iteration_hard=2000,
        )
        tbm = TokenBudgetManager(budget=budget, storage_path=tmpdir, enabled=False)
        tbm.init_project("test")

        # 添加大量 token（应该通过）
        result = tbm.add_usage(50000, "test")
        assert result.allowed == True
        assert result.reason == "预算检查已禁用"
        print(f"  [OK] 50000 tokens allowed: {result.allowed}")

        # 检查预算（应该通过）
        check = tbm.check_budget()
        assert check.allowed == True
        print(f"  [OK] Budget check: {check.allowed}")

        # 启用后应该限制
        tbm.enable()
        result2 = tbm.add_usage(50000, "test")
        assert result2.allowed == False
        print(f"  [OK] After enable: {result2.allowed}")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_activity_logger():
    """测试活动日志"""
    print("\n=== Test: Activity Logger ===")
    tmpdir = tempfile.mkdtemp()

    try:
        logger = ActivityLogger(log_path=tmpdir, project_id="test-project")

        # 记录活动
        logger.set_iteration(1)
        logger.log(agent=AgentType.CEO, action=ActionType.DISPATCH,
                   target="Tester", result="Task assigned")
        logger.log(agent=AgentType.TESTER, action=ActionType.TEST_RUN,
                   result="10 tests passed")
        logger.log(agent=AgentType.ENGINEER, action=ActionType.CODE_IMPLEMENT,
                   result="Feature complete")
        logger.flush()

        # 查询
        records = logger.query(iteration=1)
        assert len(records) == 3
        print(f"  [OK] Queried {len(records)} records")

        # 摘要
        summary = logger.get_iteration_summary(1)
        assert summary["total_actions"] == 3
        print(f"  [OK] Summary: {summary['total_actions']} actions")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_context_store():
    """测试上下文存储"""
    print("\n=== Test: Context Store ===")
    tmpdir = tempfile.mkdtemp()

    try:
        store = ContextStore(storage_path=tmpdir)

        # 保存工作记忆
        working = WorkingMemory(
            iteration=1,
            current_task="Implement login",
            recent_actions=["Setup auth", "Create model"],
            discovered_defects=["Missing validation"],
            tokens_used=5000,
        )
        episode = store.save_working_memory("test-project", working, 120)

        assert episode.iteration == 1
        assert "login" in episode.summary
        print(f"  [OK] Saved episode: {episode.summary[:50]}...")

        # 加载
        loaded = store.load_working_memory("test-project")
        assert loaded.current_task == "Implement login"
        print(f"  [OK] Loaded working memory: {loaded.current_task}")

        # 自我记忆
        store.add_defect_pattern("Test not found", "high", "Add test case")
        memory = store.load_self_memory()
        assert len(memory.defect_patterns) == 1
        print(f"  [OK] Self memory patterns: {len(memory.defect_patterns)}")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_self_improvement_loop():
    """测试自我改进循环"""
    print("\n=== Test: Self-Improvement Loop ===")
    tmpdir = tempfile.mkdtemp()

    try:
        store = ContextStore(storage_path=tmpdir)
        logger = ActivityLogger(log_path=tmpdir, project_id="test")
        loop = SelfImprovementLoop(context_store=store, activity_logger=logger)

        # 报告高严重度缺陷（应该立即处理）
        high_defect = loop.report_defect(
            description="CEO missing task breakdown",
            severity="high",
            source="Tester",
            affected_component="CEO",
            suggested_fix="Add task breakdown step",
        )
        assert high_defect.severity == "high"
        print(f"  [OK] Reported high severity defect: {high_defect.id}")

        # 报告中严重度缺陷（应该加入待处理队列）
        medium_defect = loop.report_defect(
            description="Test coverage low",
            severity="medium",
            source="CTO",
            affected_component="Tester",
            suggested_fix="Add more test cases",
        )
        pending = loop.get_pending_defects()
        assert len(pending) == 1
        print(f"  [OK] Pending defects: {len(pending)}")

        # 摘要
        summary = loop.get_defect_summary()
        assert summary["total_pending"] == 1
        print(f"  [OK] Summary: {summary['total_pending']} pending")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_health_monitor():
    """测试健康监控"""
    print("\n=== Test: Health Monitor ===")
    tmpdir = tempfile.mkdtemp()

    try:
        logger = ActivityLogger(log_path=tmpdir, project_id="test")
        monitor = HealthMonitor(activity_logger=logger, timeout_seconds=60)

        # 开始迭代
        monitor.start_iteration(1)

        # 健康检查
        report = monitor.check_health(current_iteration=1)
        assert report.healthy == True
        print(f"  [OK] Health check: {report.level}")

        # 标记完成
        monitor.mark_iteration_complete(iteration=1, had_progress=True)
        print(f"  [OK] Marked complete")

        # 开始新迭代
        monitor.start_iteration(2)
        report = monitor.check_health(current_iteration=2)
        assert report.healthy == True
        print(f"  [OK] Iteration 2: {report.level}")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_error_recovery():
    """测试错误恢复"""
    print("\n=== Test: Error Recovery ===")
    tmpdir = tempfile.mkdtemp()

    try:
        cm = CheckpointManager(storage_path=tmpdir)
        logger = ActivityLogger(log_path=tmpdir, project_id="test")
        recovery = ErrorRecovery(
            checkpoint_manager=cm,
            activity_logger=logger,
            max_retries=3,
        )

        # 测试逻辑错误（应该回滚）
        try:
            raise AssertionError("Test failed")
        except AssertionError as e:
            action = recovery.handle_error(e, iteration=1, context={"project_id": "test"})
            assert action.action in ["rollback", "continue"]
            print(f"  [OK] Logic error handled: {action.action}")

        # 测试瞬时错误（应该重试）
        try:
            raise TimeoutError("Connection timeout")
        except TimeoutError as e:
            action1 = recovery.handle_error(e, iteration=2)
            assert action1.action == "retry"
            print(f"  [OK] Transient error: retry (attempt {action1.retry_count})")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def test_convergence_detector():
    """测试收敛检测"""
    print("\n=== Test: Convergence Detector ===")
    tmpdir = tempfile.mkdtemp()

    try:
        logger = ActivityLogger(log_path=tmpdir, project_id="test")
        detector = ConvergenceDetector(
            activity_logger=logger,
            window_size=3,
            improvement_threshold=0.01,
        )

        # 记录改进
        detector.record_improvement(iteration=1, improvement=0.1)
        detector.record_improvement(iteration=2, improvement=0.05)
        detector.record_improvement(iteration=3, improvement=0.0)  # 无改进

        # 检查收敛
        result = detector.check_convergence(current_iteration=3)
        assert result.converged == True  # 连续低改进
        print(f"  [OK] Converged: {result.converged}, confidence: {result.confidence:.2f}")

        # 重置
        detector.reset()
        result2 = detector.check_convergence(current_iteration=1)
        assert result2.converged == False
        print(f"  [OK] After reset: converged={result2.converged}")

        print("  PASSED")
    finally:
        shutil.rmtree(tmpdir)


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("Harness Integration Test Suite")
    print("=" * 60)

    tests = [
        test_checkpoint_manager,
        test_token_budget_disabled,
        test_activity_logger,
        test_context_store,
        test_self_improvement_loop,
        test_health_monitor,
        test_error_recovery,
        test_convergence_detector,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"  FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"  ERROR: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
