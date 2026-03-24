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
✅ 已记录，等待修复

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
✅ 已记录，等待修复
