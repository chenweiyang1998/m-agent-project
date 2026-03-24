# .team/ 目录说明

本目录为 Multi-Agent Team 的共享工作区，所有 Agent 通过文件进行通信。

## 目录结构

- `backlog.md` — 需求池，所有待处理/进行中/已完成的需求
- `tasks/active.md` — 当前正在执行的任务
- `tasks/done.md` — 已完成的任务
- `specs/` — CPO 生成的规格说明文件，命名: `{task-id}.md`
- `reviews/` — CTO 的 Review 意见，命名: `{pr-id}.md`
- `decisions/log.md` — 重大决策记录
- `prompts/` — 各角色的 System Prompt 定义

## 通信规则

1. 所有 Agent 读写前先读取相关文件，确保不覆盖他人工作
2. 写入时使用 `=== 追加内容 ===` 格式，避免覆盖
3. 状态变更必须同步更新 backlog.md
