# Magent 总结文档

> 最后更新：2026-03-27

---

## 一、Magent 目标

**愿景**：接收需求后 **24h 无人干预迭代**，直到交付完美产物。

```
用户需求 → 24h 自动迭代 → 完美交付
```

**核心问题**：当前软件交付依赖人工协调（PM/架构师/测试/开发），magent 用 multi-agent 协作来替代：

| 角色 | 类比 | 职责 |
|------|------|------|
| CEO | 项目经理 | 统筹协调、任务调度、决策拍板 |
| CPO | 产品经理 | 需求挖掘、产品设计、验收把关 |
| CTO | 技术负责人 | 技术评审、架构把控、代码质量 |
| Engineer | 开发工程师 | 代码实现 |
| Tester | 测试工程师 | 测试验证、TDD 驱动 |
| Researcher | 需求研究员 | 需求提出、背景澄清 |

---

## 二、如何使用 Magent

### 1. 项目结构

```
D:\workspace\py\m_agent_test\
├── .team/
│   ├── prompts/           # Agent 定义
│   │   ├── ceo.md
│   │   ├── cpo.md
│   │   ├── cto.md
│   │   ├── engineer.md
│   │   ├── tester.md
│   │   ├── researcher.md
│   │   └── agent-logger.md
│   ├── plan/              # Planner 产物
│   │   └── product-plan-template.md
│   └── logs/              # 执行日志
├── projects/              # 测试项目
├── docs/                  # 文档
│   └── magent-summary.md  # 本文档
└── magent-defects.md     # 缺陷记录
```

### 2. 启动方式

用户向 Claude Code（Magent 主控）发送需求：

```
请帮我做一个「XXX」项目
```

Magent 自动触发 Loop1 → Loop2 → Loop3 迭代流程。

### 3. Agent 配置说明

| 文件 | 作用 |
|------|------|
| `ceo.md` | CEO System Prompt，包含三层循环和 Planner 规划 |
| `cpo.md` | CPO System Prompt，包含苏格拉底式追问和验收 |
| `cto.md` | CTO System Prompt，包含 Review 清单和 E2E/渲染验证 |
| `engineer.md` | Engineer System Prompt，包含实现规范 |
| `tester.md` | Tester System Prompt，包含 TDD 和 E2E 模板 |
| `researcher.md` | Researcher System Prompt，需求来源 |
| `agent-logger.md` | 日志规范，定义所有日志节点 |

---

## 三、当前测试模型

### 1. 分层测试策略

| 层级 | 框架 | 命令 | 覆盖率目标 | 验证内容 |
|------|------|------|-----------|---------|
| 后端单元测试 | pytest | `pytest tests/ -v --cov=src` | ≥ 90% | 代码逻辑 |
| 前端测试 | Vitest + RTL | `vitest run --coverage` | ≥ 80% | 组件行为 |
| E2E 测试 | Playwright | `pytest tests/e2e/ -v` | 核心流程 100% | 浏览器行为 |
| GUI 渲染 | pytest + PIL | `pytest tests/test_render.py` | 冒烟通过 | 截图非全黑 |

### 2. CTO Review 门控

```
通过条件（全部满足）：
✅ pytest 全部通过
✅ 覆盖率 ≥ 90%
✅ Playwright E2E 全部通过（Web 项目）
✅ GUI 渲染截图非全黑（游戏项目）
✅ 实际运行验证通过
```

### 3. 覆盖率豁免规则

```
可豁免：
- main.py（API 入口/组装文件）
- __init__.py（仅重导出）
- config.py（配置加载）
- 迁移文件（Alembic）
- 渲染模块（*_renderer.py, ui/*.py）
- CLI 入口（cli.py）

豁免条件：同类业务逻辑测试已覆盖 > 90%
```

### 4. E2E 测试结构（Web 项目）

```
tests/
├── e2e/
│   ├── conftest.py          # Playwright 配置 + 后端服务 fixture
│   ├── test_auth.py         # 认证流程（登录/注册/错误处理）
│   ├── test_crud.py         # CRUD 操作（新建/查看/编辑/删除）
│   └── test_ui_elements.py  # UI 元素可见性（导航/按钮/表单）
```

### 5. GUI 渲染测试结构（游戏项目）

```
tests/
└── test_render.py          # 渲染冒烟测试
    ├── 导入测试              # import 不报错
    ├── 初始化测试            # engine.init() + render() 不报错
    ├── 截图像素验证          # 非全黑（≥ 10 种颜色）
    └── HUD 区域验证         # 菜单/HUD 有内容（≥ 5 种颜色）
```

---

## 四、迭代模式

### 1. 三层循环架构

```
┌─────────────────────────────────────────────────┐
│  Loop1: 需求确认循环                              │
│                                                  │
│  Phase 1: CEO Planner 规划扩张                   │
│    └── 生成 .team/plan/product-plan.md           │
│                                                  │
│  Phase 2: CPO 产品完善                          │
│    └── 苏格拉底式追问（4 轮）                    │
│    └── 输出 ProductSpec + vision.md             │
│                                                  │
│  Phase 3: 需求对齐 + 模块划分                    │
│    └── Researcher 确认 → backlog 生成            │
└────────────────────┬────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────┐
│  Loop2: 任务执行循环                              │
│                                                  │
│  模块内循环（直到完善）：                        │
│  1. 选择 P0 任务                                │
│  2. Tester 编写测试用例（TDD）                  │
│  3. Engineer 基于测试实现                        │
│  4. CTO Review（代码 + 覆盖率 + 运行验证）      │
│  5. CPO 模块验收                                │
│                                                  │
│  模块切换：当前模块 完善 → 下一模块              │
│  停止条件：所有 P0/P1/P2 完成 + CPO 确认可交付  │
└────────────────────┬────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────┐
│  Loop3: 整体收尾                                 │
│                                                  │
│  1. CPO 整体验收                               │
│  2. CTO 整体 Review                            │
│  3. 生成文档（README.md）                       │
│  4. 向用户汇报                                  │
│  5. 收集缺陷报告                                │
└─────────────────────────────────────────────────┘
```

### 2. Loop1 详细流程（Planner 增强版）

```
原始需求（1-4 句话）
       ↓
【Phase 1】CEO Planner 规划扩张
       ├── 项目概述（2-3 句话扩张）
       ├── 目标用户
       ├── 核心功能（Ambitious Scope）
       ├── 用户旅程
       ├── AI 功能整合机会
       ├── 高层次技术设计
       └── MVP vs 完整版本
       ↓
【Phase 2】CPO 产品完善
       ├── 阅读 Planner 产物
       ├── 苏格拉底式追问（4 轮）
       └── 输出 ProductSpec + vision.md
       ↓
【Phase 3】需求对齐 + 模块划分
       ├── Researcher 确认
       └── backlog 生成
```

### 3. Loop2 详细流程

```
模块内循环（直到完善）：
  1. 选择 P0 任务
  2. Tester 编写测试用例（TDD）
  3. Engineer 基于测试实现
  4. CTO Review（代码 + 覆盖率 + 运行验证）
  5. 验证通过 → CPO 模块验收

模块切换：
  当前模块完善 → 下一模块
  所有模块完善 → 进入 Loop3

停止条件（零遗留）：
  ✅ 所有 P0/P1/P2 完成
  ✅ 无 blocking 问题
  ✅ CPO 确认可交付
```

### 4. 关键约束

| 约束 | 说明 |
|------|------|
| **零遗留停止** | Loop2 必须完成所有 P0/P1/P2，不能有"后续开发" |
| **日志强制** | 每个节点必须记录日志，缺失阻止进入下一阶段 |
| **E2E 门控** | Web 项目 E2E 失败 → 禁止 Merge |
| **GUI 渲染验证** | 游戏项目截图验证失败 → 禁止 Merge |
| **疑问暂停** | 执行人发现规划缺失必须暂停询问 |

---

## 五、测试执行时机

| 阶段 | 执行测试 | 验证内容 |
|------|---------|---------|
| Loop2 Engineer 实现后 | pytest | 代码逻辑正确 |
| Loop2 CTO Review | pytest + Playwright | 覆盖率 + 实际运行 |
| Loop3 整体交付 | 全部测试 + GUI 验证 | 零遗留交付 |

---

## 六、版本演进

| 版本 | 特性 | 状态 |
|------|------|------|
| v2.0 | 基础 Agent 协作 | ✅ |
| v2.1 | 项目愿景机制 | ✅ |
| v2.2 | 迭代交付机制 | ✅ |
| v2.6 | 自我改进循环、疑问暂停机制 | ✅ |
| v2.7 | 子 Agent 隔离执行 | ✅ |
| v2.8 | 三层循环 + Planner 增强 | ✅ |
| **当前** | E2E + GUI 渲染验证增强 | ✅ |

---

## 七、快速开始

```bash
# 1. 进入项目目录
cd D:\workspace\py\m_agent_test

# 2. 启动 Magent
# 直接向 Claude Code 发送需求：
请帮我做一个「待办清单应用」

# 3. Magent 自动执行：
#    Loop1: Planner → CPO → 生成 SPEC
#    Loop2: Tester → Engineer → CTO → CPO 验收
#    Loop3: 整体验收 → 交付
```

---

## 八、缺陷记录

所有发现的缺陷记录在 `magent-defects.md`，包含：

- 缺陷编号（#1 - #31）
- 发现时间和场景
- 根因分析
- 修复方案
- 修复状态

**最新缺陷**：

| # | 缺陷 | 严重度 | 状态 |
|---|------|--------|------|
| 25 | Agent 日志未按规范记录 | HIGH | ✅ 已修复 |
| 27 | 子 Agent 只完成 P0 就停止 | HIGH | ✅ 已修复 |
| 28 | pygame 初始化顺序问题 | HIGH | ✅ 已修复 |
| 29 | GUI 渲染验证缺失（黑框）| HIGH | ✅ 已修复 |
| 30 | CPO 需求澄清结构化不足 | MEDIUM | ✅ 已优化 |
| 31 | 前端/界面验证缺失 | HIGH | ✅ 已完成 |

---

## 九、多 Agent 协作模式

### 1. 协作架构

```
用户 → 主控（我/CEO）
           │
           ├──→ ProjectExecutor（子 Agent）
           │         │
           │         ├──→ Tester（测试）
           │         ├──→ Engineer（实现）
           │         └──→ CTO（Review）
           │
           └──→ 收集反馈 → 分析缺陷 → 修复 prompt → 迭代
```

### 2. 协作流程

#### Loop1：需求确认
```
用户: "做一个太空矿工游戏"
    ↓
主控作为 CEO：
    ├── 启动 ProjectExecutor 子 Agent
    ├── 子 Agent 执行 Loop1
    │   ├── Researcher 生成需求
    │   ├── CPO 苏格拉底追问
    │   └── 输出 vision.md + SPEC.md
    └── 确认 Loop1 产物
```

#### Loop2：任务执行（核心）
```
ProjectExecutor:
    │
    ├── 选择模块（auth → core → ship → ...）
    │         │
    │         ├──→ Tester: 编写测试用例（TDD）
    │         │
    │         ├──→ Engineer: 基于测试实现
    │         │
    │         └──→ CTO: Review
    │                   ├── pytest 覆盖率检查
    │                   ├── 实际运行验证
    │                   └── GUI 渲染检查（如游戏）
    │
    ├── CPO 模块验收
    └── 模块切换
```

#### 问题发现 → 修复
```
发现问题（测试失败/界面问题）
    ↓
分析根因：
├── "是代码问题" → Engineer 修复代码
├── "是 prompt 问题" → 主控修复 agent prompt
└── "是测试问题" → Tester 修复测试
    ↓
继续迭代
```

### 3. 主控协调职责

```
主控的协调工作：
1. 任务分配：把需求拆解给不同 agent
2. 进度追踪：检查每个 agent 的输出
3. 问题识别：发现测试失败/Review 不通过
4. 修复决策：判断是代码问题还是 prompt 问题
5. prompt 迭代：根据发现的问题改进 agent 定义
```

### 4. 典型问题处理

| 问题 | 发现方式 | 根因分析 | 修复方式 |
|------|---------|---------|---------|
| pygame 黑框 | 用户反馈 | 测试没覆盖渲染 | 增加 GUI 截图测试 |
| 只完成 P0 | Review 发现 | Engineer 提前停止 | 约束零遗留停止条件 |
| 日志未记录 | 检查目录 | 子 Agent 没执行日志 | 增加日志检查点门控 |
| 前端经常有问题 | 用户反馈 | 只有后端测试 | 增加 Playwright E2E |

### 5. 自我改进循环

```
测试项目执行
    ↓
发现问题（用户反馈/Review 发现）
    ↓
分析根因
    ↓
修复 agent prompt
    ↓
重新执行测试
    ↓
验证修复效果
```

### 6. 协作教训

1. **子 Agent 需要明确约束**：如"必须完成所有 P0/P1/P2"才能停止
2. **测试不能只覆盖代码**：GUI 项目必须有渲染验证
3. **Review 门控要强制**：失败就不能进入下一阶段
4. **日志是追踪依据**：没有日志就无法分析协作问题
5. **prompt 需要持续迭代**：根据测试发现的问题不断改进 agent 定义

---

## 十、Planner 增强（借鉴 Anthropic）

### 核心思想

接收简单的 1-4 句话需求 → 扩张为完整产品规划

### Planner 原则

- **保持野心**：不要保守！主动扩展需求边界
- **高层次设计**：关注产品上下文，不要陷入实现细节
- **约束交付物**：明确要产出的内容，让 CPO/Engineer 自己找路径
- **发现 AI 机会**：主动思考 AI 能如何增强产品

### Planner 输出示例

| 输入（1-4 句话） | Planner 扩张产出 |
|-----------------|----------------|
| "做个待办清单" | 核心功能 + 团队协作 + AI 分类推荐 |
| "浏览器插件总结网页" | 智能摘要 + 多语言 + 历史记录 + 云同步 |
| "CLI 日志分析工具" | 实时流处理 + 可视化 + 告警规则 + API |
