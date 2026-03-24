# Multi-Agent Team 自动开发系统设计

**日期：** 2026-03-24
**方案：** 方案 A — 纯 Claude Code Teams 原生架构
**版本：** v1.0

---

## 一、整体架构

```
┌─────────────────────────────────────────────────┐
│           用户 (Human) - 触发者 & 评估者          │
└──────────────────────┬──────────────────────────┘
                       │ 自然语言 / 任务输入
                       ▼
┌─────────────────────────────────────────────────┐
│          CEO Agent (主会话 - Orchestrator)       │
│  · 接收用户需求                                  │
│  · 拆解任务，下发给各角色                         │
│  · 综合结果，向用户汇报进度                       │
│  · 调度 Researcher 生成需求                      │
└──────┬────────┬──────────┬───────────┬──────────┘
       │        │          │           │
  下发  │   下发 │      下发 │       下发│
       ▼        ▼          ▼           ▼
 ┌─────────┐ ┌──────┐ ┌──────────┐ ┌───────────┐
 │  CTO    │ │ CPO  │ │Researcher│ │ Engineer  │
 │ Agent   │ │Agent │ │  Agent   │ │  Agent(s) │
 │         │ │      │ │          │ │           │
 │技术评审  │ │产品定义│ │需求生成  │ │代码实现   │
 └────┬────┘ └──┬───┘ └────┬─────┘ └─────┬─────┘
      │        │          │             │
      └────────┴──────────┴─────────────┘
                     │ 决策记录 + 状态回传
                     ▼
            ┌──────────────────┐
            │  共享工作目录      │
            │  (当前项目根目录)   │
            └──────────────────┘
                     │
                     ▼ (Git 操作)
              ┌──────────────┐
              │   GitHub     │
              │ (远程仓库)     │
              └──────────────┘
```

**核心原则：**
- 所有 Agent 的工作目录指向同一项目根目录
- Agent 之间通过文件（Markdown/JSON）传递决策和状态，不依赖内存
- CEO 是唯一的用户接口，其他 Agent 不直接与用户通信

---

## 二、各角色职责

### CEO Agent（主编排者）
- 接收用户自然语言需求、Researcher 生成的 backlog
- 将需求拆解为可执行的任务单元，打上优先级标签
- 根据任务类型调度对应角色（技术→CTO，产品→CPO，执行→Engineer）
- 汇总各角色执行结果，向用户呈现进度和产出
- 决策点：优先级排序、冲突拍板

### CTO Agent（技术评审）
- 代码架构评估，Review Engineer 提交的方案
- 决定分支策略：创建 feature 分支、Merge、Rebase 时机
- 代码审查：检查代码质量、规范、潜在风险
- 定义编码规范和技术边界
- 决策点：代码合并的最终技术批准

### CPO Agent（产品定义）
- 将 CEO 下发的任务转化为 User Story
- 编写功能规格说明（输入/输出/边界行为）
- 制定可测试的验收标准
- 决策点：功能范围的最终定义（与 CEO 协商）

### Researcher Agent（需求生成器）
- 代码扫描：识别坏味道、重复代码、潜在 BUG
- 测试分析：运行测试套件，识别失败和覆盖率盲区
- 行业观察：监控外部变化（依赖库更新、竞品动态）
- 需求输出：生成结构化 Feature Request 或 Refactor 需求
- 触发方式：用户主动触发（非定时）

### Engineer Agent（执行者）
- 根据 CPO Spec 和 CTO 指导编写代码
- 在独立分支开发，完成后提交 PR
- 运行基本测试确保本地通过
- 响应 CTO Review 反馈修改代码

### 决策流
```
用户 → CEO → [CPO 写 Spec] + [CTO 评审方案]
            ↓
       Engineer 实现
            ↓
       CTO Review PR
            ↓ (通过)
       Merge 到主分支
            ↓
       CEO 向用户汇报
```

---

## 三、通信协议

### 文件结构约定
```
project/
├── .team/
│   ├── backlog.md          # 需求池（Researcher/CEO 写入）
│   ├── tasks/
│   │   ├── active.md       # 当前正在执行的任务
│   │   └── done.md         # 已完成的任务
│   ├── specs/
│   │   └── {task-id}.md    # CPO 生成的规格说明
│   ├── reviews/
│   │   └── {pr-id}.md      # CTO 的 Review 意见
│   └── decisions/
│       └── log.md          # 重大决策记录（CEO拍板）
```

### 标准工作流（需求到交付）

**Step 1：需求输入**
用户向 CEO 主会话描述需求
例: "我想给项目加一个用户登录功能"

**Step 2：任务拆解 (CEO)**
CEO 分析需求 → 写入 backlog.md → 通知 CPO 写 Spec，通知 CTO 做技术评估

**Step 3：规格定义 (CPO)**
CPO 阅读需求 → 编写 {task-id}.md (User Story + 验收标准) → 写入 .team/specs/

**Step 4：技术评审 (CTO)**
CTO 评审方案 → 检查架构合理性 → 在 decisions/log.md 记录决策

**Step 5：代码实现 (Engineer)**
Engineer 领取任务 → 创建 feature/{task-id} 分支 → 按 Spec 实现 → 提交 PR

**Step 6：代码审查 (CTO)**
CTO Review PR → 在 reviews/{pr-id}.md 写意见 → 通过则批准，否则打回

**Step 7：合并 (CTO)**
CTO 批准 → Merge PR → 删除 feature 分支

**Step 8：汇报 (CEO)**
CEO 汇总结果 → 向用户呈现 → 用户评估 → 触发下一轮

### 分支命名规范
```
main                    # 主分支（保护分支）
├── feature/{task-id}   # 功能分支（Engineer 创建）
├── refactor/{task-id}  # 重构分支
└── hotfix/{task-id}    # 紧急修复分支
```

---

## 四、错误处理

### 常见异常及处理策略

| 场景 | 处理策略 |
|------|---------|
| Engineer 提交代码无法 merge（冲突） | Engineer 自行 rebase main，解决冲突后重新 push；复杂冲突通知 CTO 介入 |
| CTO Review 不通过 | CTO 在 reviews/{pr-id}.md 写下问题，CEO 调度 Engineer 修复并重新提交 PR；超过 N 轮后 CEO 介入 |
| 多 Engineer 同时处理关联任务 | CEO 标注任务依赖关系，有依赖的任务串行执行，CTO 判断技术依赖 |
| 用户需求模糊/不完整 | CEO 向用户发问澄清；不阻塞其他已清晰的任务 |
| Researcher 生成大量需求，backlog 溢出 | CEO 优先排序，激活 Top N 条，其余存入 backlog-archive.md |
| GitHub API 限流/网络错误 | Agent 自动重试（指数退避，最多 3 次）；失败超阈值通知用户手动干预 |

### 循环终止条件

以下任一条件满足时，CEO 停止当前任务循环：
- 用户输入"停止"或"暂停"
- 所有 backlog 中的任务已完成
- 某任务连续 3 次 Review 失败
- 用户触发了更高优先级的新需求

---

## 五、系统演进阶段

### 第一阶段（当前目标）：单线流程验证
- 多角色分工跑通，暂不追求真正的并行
- Review 和 Merge 阶段可接受人工兜底
- GitHub 集成：创建 Repo、Branch、PR、Review、Merge 全流程

### 第二阶段：并行扩展
- 支持多个 Engineer Agent 同时处理独立任务
- 引入共享状态中心（.team/ 目录结构化）
- 完善冲突检测与自动 rebase 能力

### 第三阶段：全自动化
- 全流程无人值守，包括 Review 和 Merge
- Researcher Agent 定时/事件驱动自动生成需求
- 对外开放接收用户需求
