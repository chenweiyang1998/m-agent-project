# Harness 循环引擎设计

## 目标

让 Magent 实现**自动循环执行**，无需人工一步步触发。

---

## 三层循环架构（核心设计）

```
┌─────────────────────────────────────────────────────────────────┐
│                      Loop1: 需求确认循环                          │
│   接收需求 → CPO 挖掘 → 任务拆分 → 模块划分 → 输出 backlog        │
│                                                                 │
│   CEO + CPO 执行                                                 │
│   输出: vision.md, SPEC.md, backlog.md, modules/                 │
└──────────────────────────┬──────────────────────────────────────┘
                           │ Loop1 产物：按模块组织的 backlog
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│              Loop2: 任务执行循环（针对单个模块）                    │
│                                                                 │
│   选择模块 → [Tester → Engineer → CTO] → CPO 需求对齐            │
│       ↑                                        ↓                │
│       └──────── 有新需求？ ──→ Loop1 处理新需求 ──┘               │
│                                                                 │
│   模块完善 → 下一模块                                             │
│                                                                 │
│   CEO 调度，Tester/Engineer/CTO 执行                             │
└──────────────────────────┬──────────────────────────────────────┘
                           │ 所有模块完成
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Loop3: 整体收尾                                │
│              所有模块 → CPO 整体验收 → CTO 整体 Review → 最终交付  │
└─────────────────────────────────────────────────────────────────┘
```

### Loop1: 需求确认循环

**目的**: 将需求拆解为可执行的模块化任务

**执行角色**: CEO + CPO + Researcher（需求提出者）

**协作流程**:
```
1. CEO 接收需求（用户/Researcher）
2. CEO 启动 Loop1，协调 CPO 和 Researcher 协作
3. CPO 开始苏格拉底式追问
4. CEO 协调 Researcher 响应 CPO 的追问（多轮循环）
5. 直到 CPO 认为需求清晰
6. CPO 输出 ProductSpec
7. Researcher 确认 ProductSpec 是否符合原始意图
8. 如有偏差 → 返回步骤 3
9. Loop1 完成
```

**各角色职责**:

| 角色 | 职责 |
|------|------|
| CEO | 协调 CPO 和 Researcher 的协作，主持 Loop1 |
| CPO | 苏格拉底追问，挖掘真实需求，输出 ProductSpec |
| Researcher | 作为需求提出者，响应追问，确认 ProductSpec 符合意图 |

**步骤**:
1. 接收需求（用户/Researcher）
2. **CPO 需求挖掘**
   - 苏格拉底式追问，理解真实需求
   - 识别目标用户、核心价值、使用流程
3. **Researcher 响应追问**
   - CEO 协调 Researcher 积极响应每个问题
   - 提供需求背后的背景和原因
4. **CPO 需求对齐**
   - 与 Researcher 确认关键理解
   - 记录对齐结果和分歧点
5. **Researcher 确认**
   - CPO 输出 ProductSpec 后，Researcher 确认是否符合原始意图
6. **任务拆分 + 模块划分**
   - 将需求拆分为多个模块
   - 确定模块依赖关系
   - 确定模块交付顺序

**输出产物**:
```
.team/
├── vision.md              # 项目愿景
├── SPEC.md                # 整体产品规格
├── backlog.md             # 任务列表（按模块组织）
└── modules/
    ├── auth/              # 认证模块
    │   └── SPEC.md        # 模块规格
    ├── core/              # 核心业务模块
    │   └── SPEC.md
    └── ...
```

**CPO 必要性判断**:
```
需要 CPO 的项目：
- 用户界面复杂（Web/移动 App/桌面应用）
- 多个用户角色
- 需要用户体验设计
- 有状态流转

可跳过 CPO 的项目：
- CLI 工具（无 UI）
- 单一功能脚本
- API 服务（无前端）
```

### Loop2: 任务执行循环

**目的**: 逐个模块完成开发和验收

**执行角色**: CEO 调度，Tester + Engineer + CTO 执行

**针对单个模块的执行流程**:
```
模块选择 → [循环直到模块完善] → 模块验收 → 下一模块

# 模块内循环
1. 从模块 backlog 选择任务（P0 优先）
2. **Tester Agent**: 编写测试用例（TDD）
3. **Engineer Agent**: 基于测试实现代码
4. **CTO Agent**: Review 代码质量和覆盖率
5. **验证**: 测试通过 + 覆盖率达标 + 应用可启动

# 模块内循环终止条件
- 模块内所有 P0 任务完成
- 无 blocking 问题
- CPO 确认模块需求满足
```

**Loop1 与 Loop2 的交集**:
```
执行过程中发现新需求？
    ↓
是 → 触发 Loop1（新需求处理）：
      1. CEO 协调 CPO 重新分析新需求
      2. CEO 协调 Researcher 响应追问
      3. CPO 更新模块 SPEC
      4. Researcher 确认更新后的 SPEC
      5. 继续 Loop2
否 → 模块验收完成
```

> **注意**: Loop2 中发现新需求时，同样需要 Researcher 参与 Loop1 的需求对齐过程。

### Loop3: 整体收尾

**目的**: 所有模块完成后进行整体验收

**执行角色**: CEO + CPO + CTO

**步骤**:
1. 检查所有模块是否完成 Loop2
2. **CPO 整体验收**
   - 验证模块间集成是否正常
   - 验证整体用户体验是否符合 vision
   - 验证 ProductSpec 所有条目
3. **CTO 整体 Review**
   - 代码质量
   - 测试覆盖率（整体）
   - 文档完整性
4. **最终交付**

---

## Loop CEO Prompt 设计

核心是让 CEO prompt 包含**三层循环执行逻辑**：

```markdown
# Loop CEO Agent

## 核心指令

**你将持续循环执行三层架构，直到项目完全交付。**

### Loop1: 需求确认

当收到需求时：
1. 调用 CPO 挖掘需求
2. 调用 CPO 与需求提出者对齐
3. 进行模块划分
4. 输出 vision.md, SPEC.md, backlog.md, modules/

### Loop2: 任务执行

针对每个模块执行：
```
当 存在未完成模块：
    # 模块内循环
    当 模块未完善：
        1. 从模块 backlog 选择 P0 任务
        2. 调用 Tester → Engineer → CTO
        3. 检查是否有新需求
        4. 如果有新需求 → 触发 Loop1
        5. 如果无新需求 + P0 完成 → 模块验收
    # 模块切换
    当前模块 = 下一未完成模块
```

### Loop3: 整体收尾

所有模块完成后：
1. 调用 CPO 进行整体验收
2. 调用 CTO 进行整体 Review
3. 输出 [DONE]
```

---

## 状态文件

```
.team/
├── state.json          # 当前状态
│   {
│     "loop": "loop2",       # loop1/loop2/loop3
│     "current_module": "auth",
│     "modules": ["auth", "core", "api"],
│     "module_status": {
│       "auth": "completed",
│       "core": "in_progress",
│       "api": "pending"
│     },
│     "iteration": 5
│   }
├── vision.md           # 项目愿景
├── SPEC.md             # 产品规格
├── backlog.md          # 任务列表（按模块组织）
├── modules/
│   ├── auth/
│   │   ├── SPEC.md
│   │   └── backlog.md
│   └── ...
└── ITERATION_ISSUES.md # 问题记录
```

---

## 循环控制信号

```markdown
[CONTINUE]       - 继续下一迭代
[MODULE_DONE]    - 当前模块完成
[ALL_MODULES_DONE] - 所有模块完成，进入 Loop3
[DONE]           - 项目完成
[PAUSE]          - 暂停等待
[NEW_REQUIREMENT] - 发现新需求，触发 Loop1
[ERROR]          - 出错需要处理
```

---

## 与 Claude Code Teams 的关系

当前 `.team/prompts/` 定义的是**Agent 角色**，Loop CEO 让这些角色**按三层循环协作**。

```
.team/prompts/          Loop CEO
─────────────────      ──────────────
CEO.md          →      三层循环调度
Researcher.md   →      Loop1 需求源头 + 响应 CPO 追问
CPO.md          →      Loop1 需求挖掘 + Loop2 对齐 + Loop3 整体验收
Tester.md       →      Loop2 测试
Engineer.md     →      Loop2 实现
CTO.md          →      Loop2 模块 Review + Loop3 整体 Review
```

---

## 执行流程图

```
用户启动 Magent
       │
       ▼
┌──────────────────┐
│     Loop1        │
│  需求确认循环     │
│                  │
│  CEO + CPO       │
│  - 需求挖掘       │
│  - 模块划分       │
│  - 输出 backlog   │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│     Loop2        │
│  任务执行循环     │
│                  │
│  逐个模块执行     │
│  ┌────────────┐  │
│  │ 模块内循环 │  │
│  │ T → E → C │  │
│  │ 验收/对齐 │  │
│  └────────────┘  │
│                  │
│  有新需求？      │
│    ↓ 是          │
│  Loop1 处理      │
│    ↓ 否          │
│  下一模块        │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│     Loop3        │
│  整体收尾         │
│                  │
│  CEO + CPO + CTO │
│  - 整体验收       │
│  - 最终 Review    │
│  - 项目交付       │
└────────┬─────────┘
         │
         ▼
      [DONE]
```

---

## Agent 执行日志

### 日志规范
每个 Agent 执行时必须记录关键节点日志，详见 `.team/prompts/agent-logger.md`

### 日志文件结构
```
.team/logs/
├── ceo/
│   └── ceo-2026-03-27.log
├── cpo/
│   └── cpo-2026-03-27.log
├── tester/
│   └── tester-2026-03-27.log
├── engineer/
│   └── engineer-2026-03-27.log
└── cto/
    └── cto-2026-03-27.log
```

### 日志节点速查表

| Agent | 日志节点 | 说明 |
|-------|---------|------|
| CEO | `RECEIVE` | 接收需求 |
| CEO | `LOOP1_START` | Loop1 开始 |
| CEO | `MODULE_SWITCH` | 模块切换 |
| CEO | `NEW_REQUIREMENT` | 发现新需求 |
| CEO | `LOOP2_COMPLETE` | Loop2 完成 |
| CEO | `COMPLETE` | 项目完成 |
| Researcher | `REQUIREMENT_OUTPUT` | 原始需求输出 |
| Researcher | `CPO_QUESTION` | 响应 CPO 追问 |
| Researcher | `ALIGN_CONFIRM` | 需求对齐确认 |
| CPO | `ALIGN` | 需求对齐 |
| CPO | `EXPLORE` | 需求挖掘 |
| CPO | `SPEC_OUTPUT` | Spec 输出 |
| CPO | `MODULE_ACCEPT` | 模块验收 |
| CPO | `FINAL_ACCEPT` | 整体验收 |
| Tester | `TEST_PLAN` | 测试计划 |
| Tester | `TEST_WRITE` | 用例编写 |
| Tester | `TEST_RUN` | 测试执行 |
| Tester | `COVERAGE` | 覆盖率报告 |
| Tester | `DEFECT_FOUND` | 问题发现 |
| Engineer | `TASK_CLAIM` | 任务领取 |
| Engineer | `IMPL_START` | 实现开始 |
| Engineer | `IMPL_COMPLETE` | 实现完成 |
| Engineer | `ISSUE_LOG` | 问题记录 |
| CTO | `REVIEW_START` | Review 开始 |
| CTO | `REVIEW_FINDING` | 发现问题 |
| CTO | `COV_CHECK` | 覆盖率检查 |
| CTO | `RUN_CHECK` | 运行验证 |
| CTO | `REVIEW_CONCLUSION` | Review 结论 |

### 日志分析用途

1. **流程追踪**: 追踪每个 Agent 的执行顺序和耗时
2. **问题定位**: 通过日志快速定位问题发生的环节
3. **效率分析**: 分析哪些模块/任务耗时最长
4. **协作分析**: 分析 Agent 之间的协作效率
5. **缺陷关联**: 将缺陷与对应的执行日志关联

## 下一步

1. ✅ 重写 CEO.md 为三层循环架构（已完成）
2. ✅ 重写 CPO.md 增加模块化验收（已完成）
3. ✅ 重写 CTO.md 增加模块化 Review（已完成）
4. ✅ 制定 Agent 日志规范（已完成）
5. 测试三层循环执行
