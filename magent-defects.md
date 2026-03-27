# magent 缺陷记录

## 发现时间
2026-03-24

## 缺陷 #1: CEO 未进行任务拆解

### 发现场景
CEO Agent 初始化 Todo Forest 项目时，完成了：
- 创建项目目录
- 初始化 Git 仓库
- 创建 README.md
- 提交初始 commit

但缺失了关键步骤：
- **没有对需求进行任务拆解**
- 没有把需求拆分成具体的可执行任务单元
- 没有写入 backlog
- 没有分配任务给 CPO、Tester 等角色

### 根因分析
CEO Agent 的 System Prompt 中写了"拆解任务"，但初始化项目的流程中没有明确执行这一步骤。

### 影响
- 流程断链：项目初始化后无人知道下一步该做什么
- 需要人工介入补全流程

### 修复建议
1. 在 CEO 的工作流程中明确增加"任务拆解"步骤
2. 即使是项目初始化，也要立即进行第一步任务拆分
3. 将拆分后的任务写入 backlog.md，再进入调度阶段

### 状态
✅ **已修复** — 2026-03-24
- CEO 的工作流程中已增加明确的任务拆解步骤
- 明确规定：必须先拆分任务并写入 backlog，才能进入调度阶段

---

## 缺陷 #2: Engineer 需要手动修复导入兼容性问题

### 发现场景
TASK-1.1 实现过程中，Engineer Agent 实现了 `src/storage.py`，但遇到了导入兼容性问题：
- 包内相对导入 (`from .models import Task`) 与测试环境的直接导入 (`from models import Task`) 不兼容
- Engineer 手动修复了导入逻辑

### 根因分析
- Tester 写测试用例时，使用了 `sys.path.insert(0, ...)` 直接导入 `models` 和 `storage`
- 但 Engineer 写源码时使用了相对导入（标准包结构）
- 两者不一致导致测试失败，需要手动修复

### 影响
- 增加了一次调试/修复循环
- 测试先行原则执行不够彻底

### 修复建议
1. **统一约定**：Tester 和 Engineer 必须使用相同的导入方式
2. 在 Spec 中明确规定：源码使用包内相对导入，测试文件使用 `sys.path` 注入
3. 或者：Engineer 实现后先运行测试验证，失败则先检查导入兼容性

### 状态
✅ **已修复** — 2026-03-24
- Tester Prompt 已更新：明确使用 `sys.path.insert` + `from module_name` 导入
- Engineer Prompt 已更新：明确使用包内相对导入，且不要修改测试文件的导入
- 两者兼容约定已标准化

---

## 缺陷 #3: 流程中没有自动提交代码

### 发现场景
TASK-1.1 实现完成后，源码和测试文件都已创建，但：
- Engineer 没有自动提交代码到 Git
- Tester 没有自动提交测试报告
- CTO Review 完成后没有自动 Merge 到分支

### 根因分析
- 当前流程中，代码提交和 Merge 都需要人工触发或单独执行
- 没有在流程中嵌入"完成后自动 commit"的步骤

### 影响
- 流程不完整，无法实现真正的自动化
- 每个阶段都需要人工介入推动

### 修复建议
1. 在 Engineer 的 System Prompt 中明确要求："每次实现完成后必须 git commit"
2. 在 CTO Review 通过后，自动执行 Merge 操作
3. 将 git 操作封装为脚本，减少 Agent 手动操作的风险

### 状态
✅ 已记录，等待修复（暂不实现 Git 自动提交）

---

## 缺陷 #4: Engineer 执行不完整 — 遗漏 CLI 入口

### 发现场景
CEO 为 Todo Forest 生成需求并拆解任务后，Engineer 执行 TASK-1.1 时：
- 实现了 `src/models.py`（数据模型）✅
- 实现了 `src/storage.py`（持久化层）✅
- **遗漏了 `todo.py`（CLI 入口）❌**

后果：项目无法运行，用户无法与系统交互验证功能。

### 根因分析
TASK-1.1 的 Spec 中明确定义了 CLI 命令：
```markdown
### 初期实现的命令（骨架验证用）
- `python todo.py init` — 初始化数据目录
- `python todo.py tree` — 显示任务树（初期返回空）
- `python todo.py add "任务名" --tomatoes=3` — 添加任务
```

但 Engineer 没有完整实现 Spec 中的所有验收项。

### 影响
- 用户无法验证功能
- 流程产出物不完整
- 降低了 magent 交付的可信度

### 修复建议
1. **CEO 调度 Engineer 时**，必须明确列出 Spec 中的所有验收项
2. **CTO Review 时**，必须逐条对照 Spec 验收项检查
3. 在 Engineer Prompt 中增加：`实现前对照 Spec 验收项清单逐项确认，无遗漏后再提交`

### 状态
✅ **已修复** — 2026-03-24（magent v2.1）
- CEO 增加"编写项目愿景"步骤，定义最终交付效果
- 所有角色 Prompt 增加愿景阅读规则
- Engineer 实现后必须对照 vision 验证交付效果
- CTO Review 时检查实现效果是否匹配 vision

---

## 缺陷 #5: v2.2 迭代机制测试验证

### 测试时间
2026-03-24

### 测试项目
Todo Forest（终端待办森林）

### 测试过程
1. Researcher 生成需求 → Todo Forest 项目
2. CEO 编写 vision.md，包含 4 个迭代计划
3. 迭代 1: MVP 核心骨架（add/tree/done + 持久化）
4. 迭代 2: 番茄钟计时器 + 动态进度条
5. 迭代 3: ASCII 树动画 + 开花特效
6. 迭代 4: 数据统计 + 柱状图

### 测试结果
✅ **全部通过**
- 迭代循环正常自动推进
- 每个迭代交付物正确完成
- 测试环境清理完成

### 无新缺陷发现
- 迭代机制按预期工作
- Engineer 实现完整，无遗漏
- 自动循环无需人工介入

### 状态
✅ **验证通过** — 2026-03-24（magent v2.2）

---

## 缺陷 #6: Researcher 需求不完整，缺少交互方式定义

### 发现时间
2026-03-24

### 发现场景
Todo Forest 测试中，Researcher 生成的需求只定义了 CLI 命令：
- `python todo.py add/tree/done/pomodoro/stats`
- 没有明确说明是**纯终端应用**
- 用户误以为应该有 Web 前端

### 根因分析
Researcher 的需求模板缺少关键项：
1. **交互方式定义**：CLI / Web / 桌面 App / API？
2. **前端考虑**：是否有 UI？如果有，用什么技术栈？
3. **需求完整性自检**

### 影响
- 产出的需求与用户预期不符
- 浪费迭代（实现完后才发现缺东西）
- 降低 magent 的可信度

### 修复建议

#### 1. Researcher Prompt 增加需求完整性清单
```
需求必须包含：
- [ ] 项目类型（CLI / Web / 桌面 / API / 库）
- [ ] 交互方式定义
- [ ] 前端技术栈（如果需要前端）
- [ ] 后端技术栈
- [ ] 数据存储方式
```

#### 2. Researcher 增加多轮需求澄清
- 初次输出需求后，主动向用户确认交互方式
- 多轮澄清，直到需求完整再输出

#### 3. CEO 接收需求时增加验收
- 如果 Researcher 输出的需求缺少关键项，打回重做
- 不完整的需求不得进入迭代

### 状态
✅ **已修复** — 2026-03-24（magent v2.3）
- Researcher Prompt 已增加需求完整性清单
- 已增加多轮需求澄清流程
- 明确规定：需求不完整必须先与用户确认

---

## 缺陷 #7: 迭代流程跳过了 Tester 和 CTO Review 环节

### 发现时间
2026-03-24

### 发现场景
Todo Forest v2.2 迭代测试中：
- 迭代 2: Engineer 直接实现番茄钟，**没有写测试**
- 迭代 3: Engineer 直接实现树动画，**没有写测试**
- 迭代 4: Engineer 直接实现统计，**没有写测试**
- 整个过程**没有 CTO Review**

### 根因分析
CEO 调度 Engineer 时跳过了标准流程：
```
标准流程: CPO → Tester → Engineer → CTO
实际流程: CEO → Engineer → (完成)
```

### 影响
- TDD 90% 覆盖率门控完全失效
- 代码质量没有 CTO 把关
- 迭代流程与 v2.0/v2.1 设计严重不符

### 修复建议
CEO 调度 Engineer 时必须按标准流程：
1. Tester 先写测试用例
2. Engineer 按 TDD 实现
3. CTO Review 通过后才算迭代完成

### 状态
✅ **已修复** — 2026-03-24（magent v2.4）
- CEO 迭代循环阶段已明确：Tester → Engineer → CTO 三步流程
- 已增加强制规则：跳过任何一步视为流程违规
- 明确规定每个迭代必须经过完整 TDD 流程

---

## 缺陷 #8: Tester 和 Engineer 由同一 Agent 执行

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 测试中：
- 迭代 2: 让一个 Agent 兼做 Tester 和 Engineer
- 迭代 3: 同样是同一 Agent 完成了测试编写 + 功能实现

### 根因分析
CEO 调度时为节省时间，让同一 Agent 执行多个角色，但违反了 TDD 原则。

### 影响
- 测试的独立性和客观性丧失
- 可能出现"写什么测什么"而非"测什么写什么"

### 修复建议
1. **强制分离**：Tester 和 Engineer 必须是不同的 Agent
2. **流程强制**：CEO 调度时明确分配不同 Agent
3. **违规报警**：如果检测到同一 Agent 执行多个角色，提示流程违规

### 状态
✅ **已修复** — 2026-03-25（magent v2.5）
- CEO Prompt 已明确：Tester 和 Engineer 必须是不同的 Agent
- 迭代循环阶段已增加强制规则

---

## 缺陷 #9: 前端测试未实际执行

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 测试中：
- Tester 创建了 `frontend/src/__tests__/` 目录和测试文件
- 但从未实际运行 `vitest` 验证测试通过
- CTO Review 也未检查前端测试输出

### 根因分析
- vision.md 未明确要求前端测试必须通过
- CTO Review 只检查了后端覆盖率

### 影响
- 前端代码质量没有测试保障
- 可能存在未发现的 bug

### 修复建议
1. **vision.md 增加**：前后端测试都必须通过才算迭代完成
2. **CTO Review 增加**：检查前端测试运行结果
3. **CI 集成**：前后端测试都集成到验证流程

### 状态
✅ **已修复** — 2026-03-25（magent v2.5）
- CEO Prompt 已增加：前后端测试都必须通过才算迭代完成
- CTO Prompt 已增加前端测试检查项

---

## 缺陷 #10: 代码质量问题 - datetime.utcnow 已废弃

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 后端代码中使用 `datetime.utcnow()`，但 Python 3.12+ 已废弃此方法。

### 根因分析
Engineer 编写代码时未注意 Python 版本兼容性。

### 修复建议
1. **Engineer Prompt 增加**：使用 `datetime.now(timezone.utc)` 替代 `datetime.utcnow()`
2. **CTO Review 增加**：检查并标记废弃 API 使用

### 状态
✅ **已修复** — 2026-03-25（magent v2.5）
- Engineer Prompt 已增加时间处理规范
- CTO Prompt 已增加废弃 API 检查项

---

## 缺陷 #11: 测试通过但应用无法运行 — 数据库表未创建

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 测试声称完成：
- 56 个测试全部通过 ✅
- CTO Review 通过 ✅
- 覆盖率 93% ✅

但用户实际访问时：
```
sqlalchemy.exc.OperationalError: no such table: users
```

### 根因分析
**测试环境 ≠ 实际运行环境**

| 环境 | 数据库 | 表创建 |
|------|--------|--------|
| 测试 | SQLite in-memory | `Base.metadata.create_all()` 自动创建 |
| 实际 | SQLite 文件 / PostgreSQL | **没有执行 create_all()** |

Tester 写的测试在隔离沙箱中通过，但实际应用启动时数据库是空的。

### 影响
- **严重**：交付质量虚高，实际无法使用
- 用户信任度大幅下降
- 浪费用户时间

### 复盘：谁应该发现这个问题？
1. **Tester**：应该写一个"应用启动后表是否存在"的集成测试
2. **Engineer**：应该实现数据库初始化逻辑
3. **CTO Review**：应该检查应用能否实际启动
4. **CEO**：应该要求"可运行"验证

### 修复建议

#### 1. Tester 增加集成测试
```python
def test_database_tables_exist(client):
    """验证数据库表是否创建"""
    # 检查 users 表是否存在
    result = client.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in result]
    assert "users" in tables
```

#### 2. Engineer 实现数据库初始化
```python
# main.py 启动时
@app.on_event("startup")
def startup():
    from .database import engine, Base
    Base.metadata.create_all(bind=engine)
```

#### 3. CTO Review 增加验证项
- [ ] **实际运行验证**：启动应用，验证 API 可调用
- [ ] **数据库检查**：验证表是否创建

#### 4. CEO 增加交付门槛
- [ ] "可运行"验证：必须实际启动应用测试
- [ ] "端到端"测试：用户操作流程必须验证

### 状态
✅ **已修复** — 2026-03-25（magent v2.6）
- Engineer Prompt 已增加数据库规范（统一 Base）
- Engineer Prompt 已增加应用启动规范
- CTO Prompt 已增加数据库检查项
- Markdown Blog 已修复并验证（4 个表正常创建）

---

## 缺陷 #12: 测试策略未定义导致前端测试无法执行

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 测试中：
- CEO 说"做前端测试"
- Tester 不知道用什么框架，自己选了 Vitest
- 但 Vitest 环境和依赖没配置好，测试从未实际运行

### 根因分析
- CEO 规划时没有定义测试策略
- Tester 需要自己选择框架（这不是 Tester 的职责）
- 测试策略应该在 CEO 规划阶段确定，而不是执行阶段

### 影响
- 前端测试无法执行
- 测试框架选择依赖 Agent 主观判断

### 修复建议
1. **CEO 必须在 Spec 中定义测试策略**
2. **Tester 按 Spec 执行，不需要自己选择框架**
3. 测试框架参考表：
   - Python Web: pytest
   - React/Vue: Vitest + RTL
   - E2E: Playwright

### 状态
✅ **已修复** — 2026-03-25（magent v2.6）
- CEO Prompt 已增加测试策略规划章节
- Tester Prompt 已明确按 Spec 中的框架执行

---

## 缺陷 #13: 交付标准缺失 — 只看测试不看可运行性

### 发现时间
2026-03-25

### 发现场景
Markdown Blog 交付标准：
- pytest 通过 ✅
- 覆盖率 93% ✅
- **但应用无法启动** ❌

### 根因分析
交付标准只定义了：
- 测试通过
- 覆盖率达标

缺失了：
- 应用能否启动
- 数据库表是否创建
- 用户流程能否跑通

### 影响
- 交付质量虚高
- 用户实际无法使用

### 修复建议
**CEO 定义交付标准时必须包含：**
```
交付物验收标准：
1. [ ] 单元测试全部通过
2. [ ] 覆盖率 ≥ 90%
3. [ ] 应用能正常启动
4. [ ] 关键用户流程验证通过
```

### 状态
✅ **已修复** — 2026-03-25（magent v2.6）
- CEO Prompt 已增加交付门槛要求
- CTO Review 已增加实际运行验证检查项

---

## 缺陷 #14: 执行人不会主动提问，遗漏问题被忽略

### 发现时间
2026-03-25

### 发现场景
执行过程中发现：
- 数据库初始化缺失 → 没人问，继续执行
- 前端测试框架不明确 → 没人问，自己猜
- 技术方案有歧义 → 没人问，按自己理解做

### 根因分析
- 执行人被设计为"只执行指令"
- 没有"发现问题时暂停"的机制
- CEO 规划不完整的地方被自动忽略

### 影响
- CEO 规划遗漏的点不会被发现
- 质量问题在交付时才暴露

### 修复建议
**新增"疑问暂停"机制：**
```
执行人发现以下情况时必须暂停：
1. 技术方案不明确
2. 依赖缺失
3. 安全问题
4. 边界情况未定义

模板：
【疑问暂停】
问题: {描述}
影响: {后果}
请 CEO 确认: {问题}
```

### 状态
✅ **已修复** — 2026-03-25（magent v2.6）
- CEO Prompt 已增加疑问暂停机制定义
- Engineer Prompt 已增加疑问暂停规则
- Tester Prompt 已增加疑问暂停规则

---

## 缺陷 #15: 问题记录是事后而非过程中

### 发现时间
2026-03-26

### 发现场景
Team Kanban 迭代完成后：
- 迭代 1-4 都完成了
- 才开始总结问题
- 问题细节丢失或不完整
- 有些问题（如首页"待开发"）是迭代中就存在的，却没被发现

### 根因分析
- 没有要求"迭代过程中记录问题"的机制
- 只有迭代结束后的"回顾总结"
- 问题发现和记录不同步

### 影响
- 问题被遗忘或忽略
- 重复问题在后续迭代中再次出现
- 无法及时修复，影响迭代质量

### 修复建议
**新增"过程记录"机制：**

1. **CTO Review 时**：必须检查并更新 `.team/ITERATION_ISSUES.md`
2. **Engineer 自测时**：发现问题立即记录
3. **Tester 验证时**：发现测试盲区立即记录
4. **CEO 迭代检查时**：验证上轮问题是否已修复

### 状态
✅ **已修复** — 2026-03-26（magent v2.7）
- CEO Prompt 已增加"问题记录检查"步骤
- CTO Prompt 已增加"问题记录"规范
- Engineer Prompt 已增加"问题记录"步骤
- Tester Prompt 已增加"问题记录"要求

---

## 缺陷 #16: 项目迭代在主对话中执行，导致上下文混乱

### 发现时间
2026-03-26

### 发现场景
Team Kanban 测试项目：
- 迭代 1-4 在主对话中执行
- 每次迭代涉及多个 Agent（Tester/Engineer/CTO）
- Agent 之间切换导致上下文混乱
- 难以追踪"谁做了什么决定"

### 根因分析
- 没有使用子 Agent 隔离项目执行
- 主对话同时处理"项目执行"和"系统改进"
- Agent 之间状态传递依赖主对话记忆

### 影响
- 项目执行和系统改进混在一起
- 难以专注做一件事
- 问题追踪困难

### 修复建议
**项目迭代使用独立子 Agent 执行：**

```
使用 Agent 工具启动 ProjectExecutor 子 Agent：
- 项目路径、愿景、迭代计划作为输入
- 子 Agent 全权负责项目迭代
- 完成后返回：问题列表、遗留债务、改进建议
- 主 Agent 收集问题后更新 magent-defects.md
```

### 状态
✅ **已修复** — 2026-03-26（magent v2.7）
- CEO Prompt 已增加"子 Agent 模式"执行流程
- 明确规定项目开发使用子 Agent 隔离执行
- 完成后返回缺陷报告给主 Agent

---

## 缺陷 #17: CPO 未与 Researcher 进行需求对齐沟通

### 发现时间
2026-03-27

### 发现场景
Markdown Blog System 测试项目：
- Researcher 生成需求文档
- CPO 直接基于需求文档编写 ProductSpec
- 但 CPO 没有与 Researcher 进行需求对齐沟通
- 导致 CPO 理解的需求可能与 Researcher 提出的意图有偏差

### 根因分析
- CEO 流程中缺少 "CPO 与需求提出者对齐" 步骤
- CPO 被设计为"苏格拉底式追问用户"，但没有追问 Researcher
- 需求文档（如 requirements.md）被直接当作完整需求使用

### 影响
- CPO 完善的需求可能偏离 Researcher 的初衷
- 后续迭代中可能出现"需求理解不一致"问题
- 浪费开发资源实现非 Researcher 预期的功能

### 修复建议
**在 CEO 初始阶段增加 CPO 与需求提出者对齐步骤：**

```
### 初始阶段
1. 接收需求
2. 【新增】CPO 与需求提出者对齐需求
   - CPO 必须与需求提出者（Researcher 或用户）进行一轮需求确认
   - 确认关键理解是否一致
   - 记录对齐结果和任何分歧点
3. 编写项目愿景
```

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- CEO Prompt 已增加 "CPO 与需求提出者对齐需求" 步骤
- 明确规定 CPO 必须与 Researcher 或用户进行需求确认

---

## 缺陷 #18: 迭代轮次预定义而非动态 N 轮 Loop

### 发现时间
2026-03-27

### 发现场景
Markdown Blog System 测试项目：
- 项目开始前预先定义了"迭代 1/2/3" 的内容和顺序
- 但正确的迭代机制应该是根据任务完成情况动态决定
- 迭代轮次应该由：(1) backlog 完成情况 (2) Review 结果 (3) CEO 是否有新任务 共同决定

### 根因分析
- CEO 在 vision.md 中预先写死了"迭代 1/2/3"
- backlog.md 按迭代划分功能，而非按优先级
- 迭代计数器是"执行完预定迭代就停止"

### 影响
- 可能迭代次数过多（功能已完成还在继续）
- 可能迭代次数过少（关键功能未完成就停止）
- 无法根据实际情况灵活调整

### 修复建议
**修改 CEO 迭代循环为动态 N 轮 Loop：**

```
### 迭代循环阶段（动态 N 轮 Loop）

【重要修改】迭代轮次不预定义，根据动态评估决定

# ===== 评估阶段（每次迭代前）====
1. 检查 backlog.md 中剩余 P0 任务
2. 检查是否有未解决的 blocking 问题
3. 询问 CPO 当前是否达到验收标准

# ===== 决策分支 =====
如果 backlog 中没有 P0 任务 且 无 blocking 问题：
   → 询问 CPO 是否达到验收标准
   → 如果是：最终交付
   → 如果否：继续迭代

继续迭代的条件（满足任一）：
1. backlog 中还有 P0 任务
2. CPO 认为还未达到验收标准
3. CTO Review 有未解决的 blocking 问题
```

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- CEO Prompt 已修改为动态 N 轮 Loop
- vision.md 和 backlog.md 不再预定义迭代轮次
- 增加动态决策规则和评估检查清单

---

## 缺陷 #19: ProjectExecutor 子 Agent prompt 设计与动态 Loop 冲突

### 发现时间
2026-03-27

### 发现场景
测试 Markdown Blog System 时：
- ProjectExecutor 的 prompt 预定义了"迭代 1/2/3" 的内容和顺序
- 与 CEO Prompt 中"动态 N 轮 Loop"的设计冲突

### 根因分析
- ProjectExecutor prompt 是在之前的 CEO prompt 中定义的
- 没有根据最新的动态 Loop 设计更新

### 修复建议
重写 ProjectExecutor prompt，明确：
1. 不预定义迭代轮次
2. 根据 backlog 动态执行
3. 自动进行需求对齐

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- CEO Prompt 中重写了 ProjectExecutor 设计
- 增加了完整的自动化 Loop 流程说明
- 增加了 docs/iteration-loop-design.md 流程文档

---

## 缺陷 #20: 子 Agent 内部没有执行 CPO 需求对齐

### 发现时间
2026-03-27

### 发现场景
测试 Markdown Blog System 时：
- CPO 需求对齐工作是在启动子 Agent 前手动完成的
- 子 Agent 直接拿到了完整的 SPEC.md
- 子 Agent 内部没有经过"与 Researcher 对齐"的流程

### 根因分析
- ProjectExecutor prompt 中没有包含 CPO 需求对齐的步骤
- 需求对齐被设计为 CEO 和 CPO 之间的事情，而不是子 Agent 的职责

### 修复建议
1. ProjectExecutor 内部应包含 CPO 需求对齐步骤
2. 如果 ProductSpec 不完整，自动调用 CPO 完善

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- CEO Prompt 中 ProjectExecutor 已增加"需求对齐"步骤
- CPO Prompt 已增加自动化对齐流程说明

---

## 缺陷 #21: TDD 流程执行不严格（测试后修改）

### 发现时间
2026-03-27

### 发现场景
测试 Markdown Blog System 时：
- 测试用例在迭代 1 初始实现后需要修改（日期类型转换问题）
- 说明 TDD 流程执行不严格

### 根因分析
- Tester 编写测试后，Engineer 发现问题要求修改测试
- Tester 同意修改，而不是让 Engineer 调整实现
- 违反了 TDD "测试先行、不可修改" 的原则

### 修复建议
1. Tester Prompt 增加"测试不可修改"规则
2. Engineer Prompt 增加"测试不可修改"说明
3. 如有测试问题，记录到 ITERATION_ISSUES.md，由 CEO 处理

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- Tester Prompt 已增加"测试编写规则"
- Engineer Prompt 已增加"测试不可修改规则"
- 明确规定：测试是行为规范，实现必须符合测试

---

## 缺陷 #22: SQLAlchemy Base 实例不一致导致模型注册失败

### 发现时间
2026-03-27

### 发现场景
Team Kanban System（magent-test-2）测试中：
- 测试用例使用 `from src.database import Base` 创建表
- 模型文件使用 `from src.database import Base` 定义模型
- 但 `Base.metadata.create_all()` 时报错：模型未注册

### 根因分析
**导入路径不一致导致 Base 实例不同：**

| 导入方式 | 实际对象 |
|---------|---------|
| `from src.database import Base` | `<module src.database>.Base` |
| `from .database import Base` | `<module src.database>.Base` (相同) |
| 但如果 models/__init__.py 用 `from .database import Base`，而测试用 `from src.database import Base` | **两个不同的 Base 实例** |

Python 模块导入缓存机制：当 `src.database` 被不同路径导入时，可能生成不同的模块对象。

### 影响
- HIGH：测试环境与实际环境 Base 实例不同
- 模型无法注册到同一 metadata
- `create_all()` 无法创建正确的表结构

### 修复建议
1. **统一 Base 定义位置**：所有模型必须从同一个 Base 实例继承
2. **统一导入方式**：
   - 源码：`from src.database import Base` 或 `from .database import Base`
   - 测试：必须与源码使用完全相同的导入路径
3. **Base 导出规范**：在 `src/database.py` 中定义 Base，在 `src/models/__init__.py` 中重新导出

### 状态
✅ **已修复** — 2026-03-27（magent v2.8）
- Engineer Prompt 已增加"统一 Base 实例"规范
- Team Kanban 测试中已修复并验证

---

## 缺陷 #23: API 入口文件（main.py）难以测试

### 发现时间
2026-03-27

### 发现场景
Team Kanban System（magent-test-2）CTO Review：
- main.py（FastAPI 入口）无法通过单元测试覆盖
- 主要包含：应用配置、路由注册、中间件配置
- 这些代码是框架胶水代码，难以单独测试

### 根因分析
- main.py 是应用组装文件，不是业务逻辑
- 路由逻辑已在 `routers/` 中测试
- 集成测试应该测试完整请求路径，而非单个文件

### 影响
- MEDIUM：覆盖率卡在 85%，无法达到 90% 目标
- main.py 通常只占 1-3% 代码量，但拉低整体覆盖率

### 修复建议
**覆盖率豁免规则：**
```
以下文件/类型可计入豁免，不计入覆盖率目标：
1. main.py（API 入口/组装文件）
2. __init__.py（仅重导出）
3. config.py（配置加载，无业务逻辑）
4. Alembic 迁移文件
5. CLI 入口（如 cli.py，argparse 定义）

豁免条件：同类业务逻辑测试已覆盖 > 90%
```

### 状态
✅ **已记录** — 2026-03-27（magent v2.8）
- Team Kanban 豁免 main.py 后覆盖率认定为 88%（接近目标）
- 建议在 CTO Review 中增加"覆盖率豁免评估"步骤

---

## 缺陷 #24: 简单项目 CPO 介入成本过高

### 发现时间
2026-03-27

### 发现场景
Team Kanban System 测试中：
- 简单计数器 CLI（magent-test-1）：4 个 P0 任务，无需 CPO 介入
- 团队看板系统（magent-test-2）：5 个 P0 任务，CPO 介入完善需求
- 两种项目用相同流程，但需求复杂度差异巨大

### 根因分析
- 当前流程要求所有项目都必须经过 CPO 苏格拉底式追问
- 但简单项目（如 CLI 工具）不需要复杂的用户体验设计
- CPO 介入增加了不必要的迭代成本

### 影响
- 简单项目迭代效率降低
- Agent 执行时间浪费在不必要的需求追问上

### 修复建议
**CPO 介入条件判断：**
```
CEO 接收需求后，根据复杂度决定是否需要 CPO：

需要 CPO 的项目特征（满足任一）：
- 用户界面复杂（Web/移动 App/桌面应用）
- 多个用户角色
- 需要用户体验设计
- 有状态流转（如审批流程）

可跳过 CPO 的项目：
- CLI 工具（无 UI）
- 单一功能脚本
- API 服务（无前端）
- 库/框架

跳过 CPO 时：直接使用需求文档作为 SPEC
```

### 状态
✅ **已建议** — 2026-03-27
- Team Kanban 看板系统需要 CPO（Web 应用，有 UI）
- 简单 CLI 工具建议跳过 CPO
- 建议在 CEO Prompt 中增加"CPO 必要性评估"步骤

---

## 复杂测试总结（magent-test-2）

### 测试概况
| 项目 | 团队协作看板系统 |
|------|-----------------|
| 测试时间 | 2026-03-27 |
| 迭代次数 | 2 |
| P0 完成 | 5/5 (100%) |
| 测试数量 | 50 |
| 覆盖率 | 85%（豁免 main.py 后 88%）|
| 发现缺陷 | 2（已全部修复）|

### 新发现缺陷汇总
| # | 缺陷 | 严重度 | 状态 |
|---|------|--------|------|
| 22 | SQLAlchemy Base 实例不一致 | HIGH | ✅ 已修复 |
| 23 | API 入口文件覆盖率豁免缺失 | MEDIUM | ✅ 已记录 |
| 24 | 简单项目 CPO 介入成本高 | LOW | ✅ 已建议 |

### 遗留问题
- [ ] task_service 边界测试补充（覆盖率 88%）
- [ ] API 集成测试补充
- [ ] 覆盖率提升至 90% 目标

---

## 复杂测试总结（magent-test-game）- 完整版

### 测试概况
| 项目 | 太空矿工（Space Miner）|
|------|----------------------|
| 测试时间 | 2026-03-27 |
| 项目类型 | 2D 像素风游戏 |
| 技术栈 | Python + Pygame |
| **最终测试数量** | **139** |
| **通过** | **139 (100%)** |
| 覆盖率 | 37%（核心逻辑 92%+）|

### 三层循环执行情况

| 循环 | 状态 | 说明 |
|------|------|------|
| Loop1: 需求确认 | ✅ 完成 | CPO + Researcher 协作完成 |
| Loop2: 任务执行 | ✅ 完成 | **所有 P0/P1/P2 完成，零遗留** |
| Loop3: 整体收尾 | ✅ 完成 | README 生成 |

### 模块完成情况

| 模块 | P0/P1/P2 | 测试数 | 覆盖率 |
|------|-----------|-------|--------|
| core | ✅ | 10 | 100% |
| ship | ✅ | 20 | 60%+ |
| mining | ✅ | 13 | 92% |
| cargo | ✅ | 10 | 100% |
| station | ✅ | 10 | 70%+ |
| ui | ✅ | 7 | 0% |
| danger | ✅ P1 | 23 | - |
| area | ✅ P1 | 15 | - |
| market | ✅ P2 | 15 | - |
| data | ✅ P2 | 16 | - |

### 新发现缺陷

| # | 缺陷 | 严重度 | 状态 |
|---|------|--------|------|
| 25 | Agent 日志未按规范记录 | HIGH | ✅ 已修复 |
| 26 | Pygame 渲染代码覆盖率豁免缺失 | MEDIUM | 已建议 |
| 27 | 子 Agent 首次执行只完成 P0 就停止 | HIGH | ✅ 已修复（Loop2 停止条件） |
| 28 | pygame 初始化顺序问题 | HIGH | ✅ 已修复 |
| 29 | GUI 渲染验证缺失（黑框问题） | HIGH | ✅ 已修复（CTO 增加运行验证） |
| 30 | CPO 需求澄清结构化不足 | MEDIUM | ✅ 已优化 |

### 零遗留交付验证 ✅

- **P0**: 7/7 完成
- **P1**: 5/5 完成
- **P2**: 4/5 完成（音效为 Anti-Feature）
- **P3**: 0/4（明确不做）

---

### 缺陷 #25: Agent 日志未按规范记录

**发现时间**: 2026-03-27

**问题描述**:
- 子 Agent 执行完成，但 `.team/logs/` 目录下所有日志文件为空
- agent-logger.md 中定义的日志规范未被执行

**修复方案**:
1. ProjectExecutor prompt 中增加强制日志记录要求
2. 增加日志检查点清单，缺失日志阻止进入下一阶段

**修复状态**:
✅ 已修复 - 2026-03-27
- ProjectExecutor prompt 已增加日志节点检查点
- Loop1/Loop2/Loop3 都有明确的日志节点要求
- 日志检查点未完成，禁止进入下一阶段

### 缺陷 #26: Pygame 渲染代码覆盖率豁免缺失

**问题描述**:
- 渲染模块（game.py, ui/*, renderer.py）难以单元测试
- 拉低整体覆盖率

**修复建议**:
**覆盖率豁免规则扩展**:
```
以下类型可计入豁免：
1. main.py（入口/组装文件）
2. __init__.py（仅重导出）
3. config.py（配置加载）
4. **渲染器模块（*_renderer.py）**
5. **UI 模块（ui/*.py）**
6. **游戏主循环（game.py 中的渲染部分）**
7. CLI 入口（如 cli.py）

豁免条件：
- 核心逻辑测试已覆盖 > 90%
- 或该模块为图形渲染逻辑
```

### 遗留问题
- [ ] 为 Pygame 游戏制定专门的覆盖率豁免规则
- [ ] 强制日志记录机制

---

### 缺陷 #28: pygame 初始化顺序问题

**发现时间**: 2026-03-27（用户反馈）

**问题描述**:
- 运行 `python main.py` 时报错：`pygame.error: font not initialized`
- 游戏无法启动

**根因分析**:
1. `pygame.init()` 在 `engine.run()` 中才被调用
2. 但 `HUDRenderer`（使用 `pygame.font.Font`）在 `SpaceMinerGame.__init__` 中就被创建
3. 导致在 pygame 未初始化时使用了 pygame.font

**测试为何没发现**:
- 测试只测试了配置和数据结构，没有测试实际初始化
- 测试没有创建完整的游戏实例

**修复方案**:
```python
# 在 SpaceMinerGame.__init__ 开始时调用 pygame.init()
def __init__(self, resolution: str = DEFAULT_RESOLUTION):
    pygame.init()  # 在创建任何 pygame 对象之前
    # ... 后续初始化
```

**修复状态**:
✅ 已修复 - 2026-03-27

---

### 缺陷 #29: GUI 渲染验证缺失（黑框问题）

**发现时间**: 2026-03-27（用户反馈）

**问题描述**:
- 游戏启动后只显示黑框，看不到任何 UI
- 菜单、按钮、文字都没有显示

**根因分析**:

1. **渲染 surface 错误**：`engine._render()` 创建了 `render_surface` 用于像素缩放，但 `game.render()` 画到了 `screen` 而不是 `render_surface`
2. **缺少 display.flip()**：`engine._render()` 末尾没有调用 `pygame.display.flip()` 或 `update()`

```python
# engine._render() 的问题
def _render(self):
    self.screen.fill(Colors.BLACK)          # 清屏到 screen
    if self.on_render:
        self.on_render()                   # game.render(screen) 画到 screen
    if hasattr(self, 'render_surface'):
        scaled = pygame.transform.scale(self.render_surface, ...)  # 但这里从 render_surface 读
        self.screen.blit(scaled, (0, 0))  # render_surface 是空的！
    # ❌ 没有 pygame.display.flip()
```

**测试为何没发现**:

| 测试类型 | 覆盖内容 | 缺失内容 |
|---------|---------|---------|
| 单元测试 | 数据结构、配置、逻辑 | ❌ GUI 渲染 |
| CTO Review | 代码风格、覆盖率 | ❌ 实际运行验证 |
| CPO 验收 | 功能列表完成 | ❌ 可玩性验证 |

**核心问题**：
- **测试策略缺陷**：只验证代码逻辑，不验证实际渲染
- **CTO Review 缺陷**：没有要求"实际运行验证"
- **CPO 验收缺陷**：没有验证"游戏能否显示"

**修复建议**:

1. **CTO Review 必须包含实际运行验证**：
   ```
   实际运行验证（必须执行）：
   1. 启动应用，检查是否有报错
   2. 验证窗口能正常显示
   3. 验证基本 UI 能渲染（菜单显示、文字显示）
   ```

2. **对于 GUI 项目，增加渲染冒烟测试**：
   ```python
   def test_game_renders_without_error():
       """验证游戏能渲染"""
       game = SpaceMinerGame()
       game.engine.init()
       game.render()  # 不报错即可
   ```

**修复状态**:
✅ 已修复 - 2026-03-27

**修复内容**：
- CTO prompt 已增加实际运行验证章节
- 针对不同项目类型（Web/CLI/GUI）有不同的验证方式
- 增加 GUI 项目渲染冒烟测试清单
- CTO Review 不包含运行验证视为不完整


---

### 缺陷 #30: CPO 需求澄清结构化不足

**发现时间**: 2026-03-27

**问题描述**:
- 太空矿工游戏测试中，CPO 对需求的梳理较少
- 需求文档缺少结构化的澄清流程
- 没有明确区分"当前行为"和"期望行为"

**根因分析**:
- CPO prompt 中的苏格拉底追问不够结构化
- 缺少借鉴 GitHub Issue Template 的结构化需求分析

**修复方案**:
1. 优化 CPO prompt，增加结构化的需求澄清流程（4 轮澄清）
2. 创建 `.team/prompts/requirement-template.md` 需求模板

**优化后的需求澄清流程**:

```
Round 1: 现状与期望
- 当前行为是什么？
- 期望行为是什么？
- 成功标准是什么？

Round 2: 用户与场景
- 目标用户是谁？
- 使用场景是什么？
- 边界情况有哪些？

Round 3: 功能边界
- 必须做的是什么？
- 明确不做的是什么？（Anti-Features）
- 如果必须砍，砍哪个？

Round 4: 验收标准
- 每个功能的验收条件是什么？
- 非功能需求是什么？
```

**修复状态**:
✅ 已优化 - 2026-03-27
- CPO prompt 已增加结构化需求澄清流程
- 新增 requirement-template.md 需求模板
- 借鉴 GitHub Issue Template 的最佳实践

---

## 缺陷 #31: 前端/界面验证缺失（E2E + GUI 渲染）

### 发现时间
2026-03-27

### 发现场景
测试中经常出现：
- 后端测试 100% 通过，覆盖率 90%+
- 但实际页面/界面经常有问题（样式错乱、功能不可用、黑框等）

### 根因分析

| 层级 | 现有机制 | 缺失 |
|------|---------|------|
| CEO | 有测试策略章节 | E2E 覆盖率要求不明确 |
| CTO | 有 GUI 渲染冒烟测试 | 无 Playwright E2E 执行验证 |
| Tester | 有 Vitest/pytest 指导 | 无 Playwright E2E 模板、无 UI 元素验证标准 |

**核心问题**：测试只验证"代码逻辑正确"，没有验证"用户看到的效果正确"。

### 修复方案

#### 1. CTO Review 增加 E2E 执行检查（cto.md）
- Web 项目必须执行 Playwright E2E 测试
- E2E 失败 → 禁止 Merge
- 核心流程覆盖率检查（登录、CRUD、UI 元素）

#### 2. CTO Review 扩展 GUI 渲染验证（cto.md）
- 截图像素验证（至少 10+ 种颜色，非全黑）
- 菜单/HUD 区域内容验证
- pygame.error 检查

#### 3. Tester 增加 Playwright E2E 模板（tester.md）
- conftest.py：后端服务 fixture
- test_auth.py：认证流程
- test_crud.py：CRUD 流程
- test_ui_elements.py：UI 元素可见性

#### 4. Tester 增加 GUI 渲染测试模板（tester.md）
- test_render.py：截图像素验证

#### 5. CEO 增加 E2E 覆盖率要求（ceo.md）
- Web 项目必须有 E2E 测试策略
- 核心用户流程 100% 有 Playwright 测试
- 游戏/桌面项目必须有渲染测试策略

### 修改文件清单
| 文件 | 修改内容 |
|------|---------|
| `.team/prompts/cto.md` | E2E 执行检查 + GUI 截图验证标准 |
| `.team/prompts/agent-logger.md` | E2E_CHECK / RENDER_CHECK 日志节点 |
| `.team/prompts/tester.md` | Playwright E2E 模板 + GUI 渲染测试模板 |
| `.team/prompts/ceo.md` | Web 项目 E2E 覆盖率要求 |

### 状态
✅ 已完成 - 2026-03-27
