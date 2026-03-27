# Task Plan: Magent Harness v2.8 - 24/7 无人值守迭代系统

## Goal
以 Harness 概念打造 magent，使系统能接收需求后 24h 无人干预迭代，直到交付完美产物。

## Current Phase
Phase 1: Requirements & Discovery (已完成)

## Background
用户目标：magent 在测试项目过程中能自我迭代（发现缺陷立即修复），不需要人工干预直到交付完美产物。

已完成的调研：
- 分析了 Harness Design 参考资料
- 确定了 8 个核心能力
- 明确了双层循环架构（外层：项目交付；内层：自我改进）
- 确认了 CPO 驱动需求工程的重要性

## Phases

### Phase 1: Requirements & Discovery
- [x] 分析 Harness 设计原则（Session Management, Memory Hierarchy, Error Recovery 等）
- [x] 理解 magent 当前架构（基于 Claude Code Agent Teams）
- [x] 确定核心需求：双层循环、自我改进、上下文分层
- [x] 用户确认：严格 Token 预算、单项目并发
- **Status:** complete

### Phase 2: CPO Prompt 强化
- [x] 更新 CPO prompt，增加苏格拉底式沟通能力
- [x] 定义 CPO 最终交付物结构（ProductSpec）
- [x] 增加 CPO 验收检查机制
- **Status:** complete (2026-03-27)

### Phase 3: Harness 核心组件实现
- [x] 创建 harness/ 目录结构
- [x] 实现 Checkpoint Manager（断点续行）
- [x] 实现 Token Budget Manager（严格模式）
- [x] 实现 Activity Logger（活动日志）
- [x] 实现 Context Store（分层记忆）
- **Status:** complete (2026-03-27)

### Phase 4: 迭代引擎实现
- [x] 实现 Iteration Engine（自动驱动循环）
- [x] 实现 Self-Improvement Loop（内层循环）
- [x] 实现 Health Monitor（健康检测）
- [x] 实现 Error Recovery（错误恢复）
- [x] 实现 Convergence Detector（收敛检测）
- **Status:** complete (2026-03-27)

### Phase 5: 集成测试
- [x] 创建 agent_runner.py - Agent 执行器
- [x] 创建 state_sync.py - 状态同步
- [x] 创建 main.py - 主入口
- [x] 创建 start-harness.sh - 启动脚本
- [x] 执行 Markdown Blog System 测试项目
- [x] 发现并修复缺陷 #17 (#5): CPO 未与 Researcher 对齐
- [x] 发现并修复缺陷 #18 (#6): 迭代轮次应动态 Loop
- **Status:** in_progress

## Key Questions
1. Harness 实现应该基于 Python 还是继续用 Claude Code Agent Teams？ (当前架构基于 Claude Code CLI)
2. Checkpoint 应该存储在哪里？(文件系统 vs 数据库)
3. Token 预算具体数值？(需要根据实际成本调整)

## Decisions Made

| Decision | Rationale |
|----------|-----------|
| 双层循环架构 | 外层交付项目，内层自我改进，符合用户需求 |
| Token Budget 严格模式 | 超预算立即暂停，避免无限消耗 |
| 单项目并发 | 简化架构，确保稳定性 |
| 基于 Claude Code Agent Teams | 复用现有架构，逐步增强 |
| CPO 主导需求工程 | 解决"功能简单"问题，强化产品和用户体验 |

## Errors Encountered

| Error | Attempt | Resolution |
|-------|---------|------------|
| 无 | - | - |

## Notes
- 完整的架构设计已保存在 C:\Users\dell\.claude\plans\generic-hugging-cherny.md
- 实施时参考该文件中的详细设计
