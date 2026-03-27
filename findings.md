# Findings: Magent Harness Design

## Harness 核心能力（来自 Anthropic 文章）

### 1. Session Management
- Agent 无状态，重启后丢失上下文
- 需要 Checkpoint 持久化
- 支持崩溃后 Resume

### 2. Memory Hierarchy
```
Working Memory → Episodic Memory → Semantic Memory → Self Memory
```
- Working: 当前 iteration (~2-4k tokens)
- Episodic: 历史迭代摘要
- Semantic: 项目知识
- Self: Magent 学会的经验

### 3. Error Recovery
- Transient Error: 指数退避重试
- Logic Error: 回滚 checkpoint
- Fatal Error: 暂停等待人工

### 4. Token Budget
- 每小时/每天限额
- 严格模式：超预算立即暂停

### 5. Observability
- 结构化 JSON 日志
- 决策链路追踪
- 指标收集

## Karpathy AutoResearch 启示

### 核心思想
- Agent 可以自我改进
- 实验循环：执行 → 分析 → 修改
- Minimal harness：thin wrapper + LLM + compute

### Magent 的应用
- 自我改进循环是核心能力
- 通过测试项目发现问题
- 立即修复 prompt，不等外部干预

## 当前 Magent 架构

### 现状
- 基于 Claude Code Agent Teams
- 通过 prompt 定义角色职责
- 文件通信（.team/ 目录）

### 差距
- 无会话持久化
- 无结构化状态
- 无错误恢复
- 无 Token 控制

## CPO 角色强化

### 问题
测试项目（Team Kanban）功能简单，说明需求阶段没有深度考虑

### 解决方案
CPO 苏格拉底式沟通：
1. 用户是谁？痛点？
2. 核心使用流程？
3. 完成标志？
4. UI 最重要的信息？
5. 明确不做什么？

### CPO 交付物
- target_users, user_journeys
- features（含优先级）
- ui_goals
- acceptance_criteria
- anti_features
