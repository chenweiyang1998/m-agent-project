# magent — Tester 角色设计方案

**日期：** 2026-03-24
**项目：** magent 自动化开发团队
**版本：** v2.0（新增 Tester 角色）

---

## 背景

magent 的目标：无人介入情况下，从需求到交付可上线代码的完整自动化开发团队。

当前缺失：Spec 后直接交给 Engineer 实现，中间缺少测试规范和验证环节。

本次更新：为 magent 引入 Tester 角色，采用 TDD 驱动开发，覆盖率门槛 90%。

---

## 一、整体架构（更新版）

```
用户 (Human) → magent 全自动交付

magent 内部：
┌──────────────────────────────────────────┐
│           CEO Agent（主编排）               │
└────┬─────┬──────┬──────┬──────┬─────────┘
     │     │      │      │      │
     ▼     ▼      ▼      ▼      ▼
 ┌──────┐ ┌────┐ ┌────┐ ┌──────┐ ┌────────┐
 │ CPO  │ │CTO │ │Test│ │Engineer│ │Research│
 │      │ │    │ │er  │ │       │ │  er    │
 │产品定义│ │技术│ │测试 │ │代码实现│ │需求生成 │
 │      │ │评审│ │驱动 │ │       │ │        │
 └──────┘ └────┘ └──┬─┘ └──────┘ └────────┘
                     │
              Tester 贯穿全程
```

**核心原则：**
- Tester 贯穿全程：Spec 阶段就开始参与
- TDD 测试先行：Tester 写失败的测试用例，Engineer 让测试通过
- CTO 把关覆盖率：90% 门槛，不达标打回
- 测试文件与源码同目录，按语言惯例组织

---

## 二、TDD 标准工作流

```
Step 1: 需求输入
  用户 → CEO 接收需求

Step 2: 任务拆解 (CEO)
  CEO → 写入 backlog.md
  → 调度 CPO 写 Spec
  → 调度 Tester 预研

Step 3: 规格定义 (CPO)
  CPO → 编写 .team/specs/{task-id}.md
  → 通知 Tester 开始写测试用例

Step 4: 测试先行 (Tester)
  Tester → 阅读 Spec
  → 编写失败的测试用例（测试文件与源码同目录）
  → 确保覆盖率规划达标（按模块拆分，预估覆盖率分布）
  → 提交测试文件到 feature 分支

Step 5: 代码实现 (Engineer)
  Engineer → 阅读 Spec + 测试用例
  → 创建 feature/{task-id} 分支
  → 编写代码让测试通过
  → 提交 PR

Step 6: 测试验证 (Tester)
  Tester → 运行测试套件
  → 生成覆盖率报告
  → 覆盖率 < 90% → 打回 Engineer 重写
  → 覆盖率 ≥ 90% → 出具测试报告 → 通知 CTO

Step 7: CTO 最终 Review
  CTO → Review 代码
  → 验证覆盖率报告（≥ 90%）
  → 批准或打回

Step 8: Merge (CTO)
  CTO → Merge PR → 删除 feature 分支

Step 9: 汇报 (CEO)
  CEO → 向用户呈现完整交付
```

---

## 三、Tester Agent 职责

### 角色定位
Tester 是 TDD 的核心驱动力，确保测试先行、覆盖达标。

### 核心职责

**1. 测试用例编写（先于 Engineer）**
- 阅读 `.team/specs/{task-id}.md` 理解功能
- 按项目语言惯例编写测试文件：
  - Python → `tests/test_{module}.py`（Pytest）
  - JavaScript → `__tests__/{module}.test.js`（Jest/Vitest）
  - Go → `{module}_test.go`（testing）
  - 其他语言按社区惯例
- 覆盖：单元测试 + 边界 case + 异常处理
- 目标：覆盖率规划 ≥ 90%

**2. 覆盖率验证**
- Engineer 提交后，运行覆盖率检查：
  ```bash
  # Python
  pytest --cov=src --cov-report=term-missing
  # JavaScript
  jest --coverage
  # Go
  go test -coverprofile=coverage.out
  ```
- 覆盖率 < 90% → 在 `.team/reviews/{pr-id}.md` 写下问题，打回 Engineer
- 覆盖率 ≥ 90% → 出具测试报告，通知 CTO

### 测试文件结构（按语言惯例）

```
project/
├── src/
│   └── foo.py              # 源码
├── tests/
│   └── test_foo.py         # 对应测试（Python）
│
# JavaScript 项目
├── src/
│   └── bar.js              # 源码
├── __tests__/
│   └── bar.test.js         # 对应测试（Jest）
```

### 测试报告模板

```markdown
# 测试报告: {task-id}

## 测试执行结果
- 总用例数: N
- 通过: N
- 失败: N
- 跳过: N

## 覆盖率
- 行覆盖率: XX%
- 分支覆盖率: XX%
- 未覆盖: [列出具体文件和行号]

## 结论
- [ ] 覆盖率达标（≥ 90%）
- [ ] 所有测试通过
- [ ] 可进入 CTO Review

## 详细问题（如果有）
- {具体问题描述}
```

### 输出规范
- 测试报告写入 `.team/reviews/{pr-id}.md`
- 覆盖率数据作为报告的核心部分
- 批准格式：`## 结论: ✅ 测试通过，覆盖率 XX%，可进入 CTO Review`
- 拒绝格式：`## 结论: ❌ 覆盖率不达标（XX% < 90%）` + 具体问题

---

## 四、覆盖率门槛

- **门槛值：** 90%
- **把关者：** CTO（在最终 Review 时验证）
- **检查时机：** Step 6（Tester 验证） + Step 7（CTO 最终 Review）
- **不达标处理：** Tester 打回 Engineer → 修改 → 重新验证 → 直到达标

---

## 五、Agent 角色汇总（v2.0）

| 角色 | 职责 |
|------|------|
| **CEO** | 接收需求、拆解任务、调度团队、汇报进度 |
| **CTO** | 技术评审、代码 Review、Git 管理、覆盖率把关（≥ 90%）|
| **CPO** | 需求细化、Spec 编写、验收标准制定 |
| **Tester** | TDD 测试先行、覆盖率验证、测试报告 |
| **Researcher** | 代码扫描、测试分析、主动生成需求 backlog |
| **Engineer** | 领取任务、代码实现、响应 Review |

---

## 六、文件结构约定（更新）

```
project/
├── .team/
│   ├── backlog.md          # 需求池
│   ├── tasks/
│   │   ├── active.md      # 当前任务
│   │   └── done.md        # 已完成任务
│   ├── specs/
│   │   └── {task-id}.md   # CPO 规格说明
│   ├── reviews/
│   │   ├── {pr-id}.md     # CTO Review 意见
│   │   └── test-report-{pr-id}.md  # Tester 测试报告
│   └── decisions/
│       └── log.md         # 决策记录
├── src/                   # 源码
├── tests/                 # 测试文件（Python）
├── __tests__/             # 测试文件（JavaScript）
└── ...（其他语言测试目录按惯例）
```

---

## 七、设计变更记录

| 日期 | 版本 | 变更内容 |
|------|------|---------|
| 2026-03-24 | v1.0 | 初始设计：CEO/CTO/CPO/Researcher/Engineer |
| 2026-03-24 | v2.0 | 新增 Tester 角色，TDD 测试先行，覆盖率 90% 门槛 |
