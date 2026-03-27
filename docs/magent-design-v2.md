# Magent 架构设计 v2

## 核心定位

**Magent 是一个多 Agent 协作系统，通过 Agent 之间的自动循环执行实现自动化开发。**

## 架构

```
当前会话（用户）
    │
    ├── Agent Team (.team/prompts/)
    │   ├── CEO (Loop CEO)     ← 循环执行器
    │   ├── CPO                 ← 需求挖掘
    │   ├── Tester              ← TDD 测试
    │   ├── Engineer            ← 代码实现
    │   ├── CTO                 ← 代码审查
    │   └── Researcher          ← 需求调研
    │
    └── Harness (状态管理)
        ├── state.json          ← 循环状态
        ├── backlog.md          ← 任务列表
        └── ITERATION_ISSUES.md ← 问题记录
```

## 工作流程

```
用户输入需求
      ↓
Loop CEO (自动循环)
      ↓
┌─────────────────────────────────────────┐
│  while True:                            │
│    1. 读取 backlog                      │
│    2. Tester → Engineer → CTO           │
│    3. 更新状态                         │
│    4. 检查停止条件                     │
│    5. 如完成 → 输出报告               │
└─────────────────────────────────────────┘
```

## 核心文件

| 文件 | 作用 |
|------|------|
| `.team/prompts/ceo-loop.md` | Loop CEO，含循环逻辑 |
| `.team/prompts/cpo.md` | CPO，需求挖掘 |
| `.team/prompts/tester.md` | Tester，TDD |
| `.team/prompts/engineer.md` | Engineer，代码实现 |
| `.team/prompts/cto.md` | CTO，代码审查 |
| `.team/state.json` | 循环状态 |
| `.team/backlog.md` | 任务列表 |
| `.team/ITERATION_ISSUES.md` | 问题记录 |

## 停止条件

1. 所有 P0 任务完成
2. CPO 验收通过
3. 用户说"停止"
4. 连续 3 次无进展
