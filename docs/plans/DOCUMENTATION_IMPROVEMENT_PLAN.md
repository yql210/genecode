# GeneCode 文档改进计划

## 概述

**目标**: 参考 `learn-claude-code/docs/zh/` 的模式，全面改进 `genecode` 项目的教学文档

**参考项目**: `/home/yuanql/code/jupyter/learn-claude-code/docs/zh/`
**目标项目**: `/home/yuanql/code/jupyter/genecode/`

---

## 参考模式分析 (learn-claude-code)

### 文档结构模板

```markdown
# sXX: 主题 (中文)

`s01 > s02 > ... > [ sXX ] > ...`

> *"格言式核心洞察"* -- 一句话概括本章核心思想

## 问题
（描述痛点，为什么需要这个机制）

## 解决方案
（ASCII 架构图，展示组件关系）

## 工作原理
1. 步骤一
   ```python
   # 代码示例
   ```
2. 步骤二
   ...

## 相对 sXX-1 的变更
| 组件 | 之前 (sXX-1) | 之后 (sXX) |
|------|-------------|------------|

## 试一试
```sh
# 运行命令
```

试试这些 prompt:
1. `示例 prompt 1`
2. `示例 prompt 2`
```

### 章节递进逻辑

```
Phase 1: THE LOOP (基础循环)
├── s01: 智能体循环    *"一个工具 + 一个循环 = 一个智能体"*
└── s02: 工具使用      *"加一个工具, 只加一个 handler"*

Phase 2: PLANNING & KNOWLEDGE (规划与知识)
├── s03: TodoWrite     *"没有计划的 agent 走哪算哪"*
├── s04: 子智能体      *"大任务拆小，每个小任务干净的上下文"*
├── s05: 技能加载      *"用到什么知识，临时加载什么知识"*
└── s06: 上下文压缩    *"上下文总会满，要有办法腾地方"*

Phase 3: PERSISTENCE (持久化)
├── s07: 任务系统      *"大目标要拆成小任务，排好序，记在磁盘上"*
└── s08: 后台任务      *"慢操作丢后台，agent 继续想下一步"*

Phase 4: TEAMS (多智能体协作)
├── s09: 智能体团队    *"任务太大一个人干不完，要能分给队友"*
├── s10: 团队协议      *"队友之间要有统一的沟通规矩"*
├── s11: 自治智能体    *"队友自己看看板，有活就认领"*
└── s12: Worktree隔离  *"各干各的目录，互不干扰"*
```

---

## Phase 1: 创建渐进式学习系列

### 目标目录结构

```
docs/zh/
├── README.md              # 系列总览
├── s01-agent-loop.md      # 智能体循环
├── s02-tool-dispatch.md   # 工具分发
├── s03-config-system.md   # 配置系统
├── s04-permission.md      # 权限引擎
├── s05-llm-provider.md    # LLM 提供商
├── s06-session.md         # 会话管理
├── s07-agent-types.md     # 代理类型
├── s08-agent-factory.md   # 代理工厂
├── s09-plugin-system.md   # 插件系统
├── s10-acp-protocol.md    # ACP 协议
├── s11-lsp-mcp.md         # LSP/MCP 集成
└── s12-full-agent.md      # 完整智能体
```

---

### Task 1.1: 创建 docs/zh/README.md

```markdown
# GeneCode 渐进式学习指南

> **从零构建 AI 编程智能体**：12 个渐进式章节

## 学习路径

\`\`\`
┌─────────────────────────────────────────────────────────────────┐
│  Phase 1: 基础循环                                              │
│  ══════════════════                                            │
│  s01 智能体循环 ──> s02 工具分发                                │
│       │              │                                         │
│       └──────┬───────┘                                         │
│              │                                                 │
│              v                                                 │
│  Phase 2: 核心模块                                              │
│  ══════════════════                                            │
│  s03 配置系统 ──> s04 权限引擎 ──> s05 LLM ──> s06 会话         │
│              │                                                 │
│              v                                                 │
│  Phase 3: 代理编排                                              │
│  ══════════════════                                            │
│  s07 代理类型 ──> s08 代理工厂                                  │
│              │                                                 │
│              v                                                 │
│  Phase 4: 高级扩展                                              │
│  ══════════════════                                            │
│  s09 插件 ──> s10 ACP ──> s11 LSP/MCP ──> s12 完整智能体       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
\`\`\`

## 章节概览

| 章节 | 主题 | 核心概念 | 预计时间 |
|------|------|---------|---------|
| s01 | 智能体循环 | while True + stop_reason | 15 min |
| s02 | 工具分发 | dispatch map + handler | 20 min |
| s03 | 配置系统 | 多源配置 + 优先级 | 20 min |
| s04 | 权限引擎 | ALLOW/DENY/ASK + 模式匹配 | 25 min |
| s05 | LLM 提供商 | 抽象接口 + 流式响应 | 30 min |
| s06 | 会话管理 | 消息历史 + 存储 | 25 min |
| s07 | 代理类型 | 5种代理 + 权限差异 | 30 min |
| s08 | 代理工厂 | 工厂模式 + 注册 | 25 min |
| s09 | 插件系统 | 钩子 + 生命周期 | 35 min |
| s10 | ACP 协议 | REST API + 事件驱动 | 35 min |
| s11 | LSP/MCP | 语言服务器 + 上下文协议 | 40 min |
| s12 | 完整智能体 | 所有机制整合 | 45 min |

## 快速开始

\`\`\`bash
# 1. 安装依赖
cd genecode
pip install -e ".[dev]"

# 2. 配置 API Key
export ANTHROPIC_API_KEY=sk-ant-xxx

# 3. 运行测试
pytest tests/unit/test_agent.py -v

# 4. 开始学习
# 从 s01-agent-loop.md 开始
\`\`\`

## 代码对应

| 章节 | 代码路径 |
|------|---------|
| s01-s02 | \`genecode/core/agent/__init__.py\` |
| s03 | \`genecode/config/__init__.py\` |
| s04 | \`genecode/permission/__init__.py\` |
| s05 | \`genecode/core/llm/\` |
| s06 | \`genecode/session/__init__.py\` |
| s07-s08 | \`genecode/core/agent/__init__.py\` |
| s09 | \`genecode/plugin/\` |
| s10 | \`genecode/acp/\` |
| s11 | \`genecode/extensions/\` |

---

**[开始学习 → s01. 智能体循环](./s01-agent-loop.md)**
```

---

### Task 1.2: 创建 s01-agent-loop.md

**格言**: *"一个工具 + 一个循环 = 一个智能体"*

**对应代码**: `genecode/core/agent/__init__.py` 中的 `Agent._run_llm()` 方法

**核心内容**:
- 问题：LLM 能推理但不能行动
- 解决方案：while 循环 + stop_reason 判断
- 代码：展示最简循环结构
- 变更表：无 → 循环
- 试一试：运行简单对话

---

### Task 1.3: 创建 s02-tool-dispatch.md

**格言**: *"加一个工具，只加一个 handler"*

**对应代码**: `genecode/core/tool/` 目录

**核心内容**:
- 问题：只有 bash 不够用，需要专用工具
- 解决方案：dispatch map 模式
- 代码：TOOL_HANDLERS 字典
- 变更表：1 个工具 → N 个工具
- 试一试：添加 echo 工具

---

### Task 1.4: 创建 s03-config-system.md

**格言**: *"配置要分层，优先级要清晰"*

**对应代码**: `genecode/config/__init__.py`

**核心内容**:
- 问题：硬编码配置不灵活
- 解决方案：全局 → 项目 → 环境变量 三层配置
- 代码：ConfigManager 加载流程
- 变更表：无 → 多源配置
- 试一试：修改配置验证加载

---

### Task 1.5: 创建 s04-permission.md

**格言**: *"不是所有操作都应该自动执行"*

**对应代码**: `genecode/permission/__init__.py`

**核心内容**:
- 问题：bash 命令可能危险
- 解决方案：ALLOW/DENY/ASK 三级权限
- 代码：PermissionEngine.check()
- 变更表：无 → 权限引擎
- 试一试：创建权限规则

---

### Task 1.6: 创建 s05-llm-provider.md

**格言**: *"抽象是应对多云的武器"*

**对应代码**: `genecode/core/llm/`

**核心内容**:
- 问题：不同厂商 API 不同
- 解决方案：LLMProvider 抽象基类
- 代码：AnthropicProvider 实现
- 变更表：单一厂商 → 多厂商
- 试一试：切换 LLM 提供商

---

### Task 1.7: 创建 s06-session.md

**格言**: *"对话需要记忆，记忆需要管理"*

**对应代码**: `genecode/session/__init__.py`

**核心内容**:
- 问题：多轮对话需要保存历史
- 解决方案：Session + SessionManager
- 代码：Session.add_message()
- 变更表：无 → 会话管理
- 试一试：创建/恢复会话

---

### Task 1.8: 创建 s07-agent-types.md

**格言**: *"不同任务需要不同能力的代理"*

**对应代码**: `genecode/core/agent/__init__.py` 中的 5 种 Agent

**核心内容**:
- 问题：一种代理不能满足所有场景
- 解决方案：5 种代理类型（build/plan/explore/debug/general）
- 代码：BuildAgent vs PlanAgent 差异
- 变更表：单一代理 → 多类型代理
- 试一试：使用不同代理

---

### Task 1.9: 创建 s08-agent-factory.md

**格言**: *"创建代理的逻辑应该集中管理"*

**对应代码**: `genecode/core/agent/__init__.py` 中的 `AgentFactory`

**核心内容**:
- 问题：手动创建代理容易出错
- 解决方案：工厂模式
- 代码：AgentFactory.create()
- 变更表：手动创建 → 工厂创建
- 试一试：注册自定义代理

---

### Task 1.10: 创建 s09-plugin-system.md

**格言**: *"扩展功能不需要修改核心代码"*

**对应代码**: `genecode/plugin/`

**核心内容**:
- 问题：硬编码功能难以扩展
- 解决方案：插件 + 钩子系统
- 代码：Plugin 基类 + hooks
- 变更表：硬编码 → 插件化
- 试一试：创建简单插件

---

### Task 1.11: 创建 s10-acp-protocol.md

**格言**: *"标准化通信让集成更简单"*

**对应代码**: `genecode/acp/`

**核心内容**:
- 问题：客户端-服务端通信不规范
- 解决方案：ACP 协议（REST + 事件）
- 代码：ACP Agent 接口
- 变更表：自定义 API → 标准协议
- 试一试：调用 ACP API

---

### Task 1.12: 创建 s11-lsp-mcp.md

**格言**: *"连接外部工具需要标准协议"*

**对应代码**: `genecode/extensions/`

**核心内容**:
- 问题：需要代码诊断、外部工具
- 解决方案：LSP + MCP 协议
- 代码：LSP Client / MCP Server
- 变更表：无 → 协议集成
- 试一试：启用 LSP 诊断

---

### Task 1.13: 创建 s12-full-agent.md

**格言**: *"所有机制整合，才是完整智能体"*

**对应代码**: 完整 `genecode/` 项目

**核心内容**:
- 问题：单个机制不够用
- 解决方案：整合所有机制
- 代码：完整执行流程
- 变更表：s01 → s12 完整对比
- 试一试：运行完整智能体

---

## Phase 2: 改进现有文档

### 目标文件

`docs/langchain-langgraph-guide/` 目录下的 9 个文件

### 修改模板

为每个文件添加：

```markdown
# XX. 主题

`01 > 02 > ... > [ XX ] > ...`

> *"格言"*

## 为什么需要 X？

（问题驱动开头）

... 原有内容 ...

## 试一试

（新增实践环节）

## 常见陷阱

（新增陷阱小节）
```

### Task 2.1 ~ 2.9

| Task | 文件 | 添加内容 |
|------|------|---------|
| 2.1 | 01-core-concepts.md | +格言 +导航 +问题驱动 |
| 2.2 | 02-llm-implementation.md | +格言 +导航 +问题驱动 +试一试 |
| 2.3 | 03-tool-system.md | +格言 +导航 +问题驱动 +试一试 |
| 2.4 | 04-agent-orchestration.md | +格言 +导航 +问题驱动 +试一试 |
| 2.5 | 05-session-permission.md | +格言 +导航 +问题驱动 +试一试 |
| 2.6 | 06-design-patterns.md | +格言 +导航 |
| 2.7 | 07-interview-questions.md | +格言 +导航 |
| 2.8 | 08-cli-client.md | +格言 +导航 +试一试 |
| 2.9 | 09-advanced-extensions.md | +格言 +导航 +试一试 |

---

## Phase 3: 添加"试一试"环节

### 格式模板

```markdown
## 试一试

### 运行命令
\`\`\`sh
cd genecode
# 具体命令
\`\`\`

### 示例 Prompt
1. \`第一个测试 prompt\`
2. \`第二个测试 prompt\`

### 预期输出
\`\`\`
# 预期的输出内容
\`\`\`

### 验证方法
- 检查点 1
- 检查点 2
```

### Task 3.1 ~ 3.12

为 s01-s12 每个章节添加"试一试"环节

---

## Phase 4: 添加"常见陷阱"小节

### 格式模板

```markdown
## 常见陷阱

### 陷阱 1: 陷阱名称
\`\`\`python
# 错误示例
\`\`\`
**问题**: 描述问题
**解决**: 解决方案

### 陷阱 2: 陷阱名称
...
```

### Task 4.1 ~ 4.12

为 s01-s12 每个章节添加"常见陷阱"小节

---

## 执行清单

### Phase 1: 新建渐进式系列 ✅ 已完成 (2026-03-25)
- [x] Task 1.1: 创建 docs/zh/README.md
- [x] Task 1.2: 创建 s01-agent-loop.md
- [x] Task 1.3: 创建 s02-tool-dispatch.md
- [x] Task 1.4: 创建 s03-config-system.md
- [x] Task 1.5: 创建 s04-permission.md
- [x] Task 1.6: 创建 s05-llm-provider.md
- [x] Task 1.7: 创建 s06-session.md
- [x] Task 1.8: 创建 s07-agent-types.md
- [x] Task 1.9: 创建 s08-agent-factory.md
- [x] Task 1.10: 创建 s09-plugin-system.md
- [x] Task 1.11: 创建 s10-acp-protocol.md
- [x] Task 1.12: 创建 s11-lsp-mcp.md
- [x] Task 1.13: 创建 s12-full-agent.md

**说明**: 所有章节已包含"试一试"和"常见陷阱"小节，Phase 3 和 Phase 4 针对 s01-s12 部分已完成。

### Phase 2: 改进现有文档 ✅ 已完成 (2026-03-25)
- [x] Task 2.1: 改进 01-core-concepts.md (+格言 +导航 +问题驱动)
- [x] Task 2.2: 改进 02-llm-implementation.md (+格言 +导航 +问题驱动 +试一试)
- [x] Task 2.3: 改进 03-tool-system.md (+格言 +导航 +问题驱动 +试一试)
- [x] Task 2.4: 改进 04-agent-orchestration.md (+格言 +导航 +问题驱动 +试一试)
- [x] Task 2.5: 改进 05-session-permission.md (+格言 +导航 +问题驱动 +试一试)
- [x] Task 2.6: 改进 06-design-patterns.md (+格言 +导航)
- [x] Task 2.7: 改进 07-interview-questions.md (+格言 +导航)
- [x] Task 2.8: 改进 08-cli-client.md (+格言 +导航 +试一试)
- [x] Task 2.9: 改进 09-advanced-extensions.md (+格言 +导航 +试一试)

### Phase 3: 添加"试一试" ✅ 已完成
- [x] Task 3.1 ~ 3.12: 为 s01-s12 添加实践环节 (已在 Phase 1 中完成)

### Phase 4: 添加"常见陷阱" ✅ 已完成
- [x] Task 4.1 ~ 4.12: 为 s01-s12 添加陷阱小节 (已在 Phase 1 中完成)

---

## 预计工作量

| Phase | 任务数 | 预计时间 | 实际状态 |
|-------|--------|---------|---------|
| Phase 1 | 13 | 4-6 小时 | ✅ 已完成 |
| Phase 2 | 9 | 2-3 小时 | ✅ 已完成 (2026-03-25) |
| Phase 3 | 12 | 2-3 小时 | ✅ 已完成 (合并到 Phase 1) |
| Phase 4 | 12 | 1-2 小时 | ✅ 已完成 (合并到 Phase 1) |
| **总计** | **46** | **10-14 小时** | **✅ 全部完成** |

## 进度摘要

**已完成**:
- ✅ 创建 13 个渐进式学习文档 (docs/zh/)
- ✅ 每个章节包含格言、问题、解决方案、工作原理、变更表
- ✅ 每个章节包含"试一试"实践环节
- ✅ 每个章节包含"常见陷阱"小节
- ✅ 改进 docs/langchain-langgraph-guide/ 下的 9 个现有文档 (2026-03-25)
  - 所有文件添加导航行、格言、问题驱动开头
  - 6 个文件添加"试一试"实践环节

**项目状态**: 全部完成 ✅

---

## 审核报告修复记录 (2026-03-25)

根据三 agent 综合审核报告，已修复以下问题：

| 问题 | 位置 | 状态 |
|------|------|------|
| 路径不一致: builtin/ → tools/ | s02 | ✅ 已修复 |
| Phase 6 高级功能未描述 | s06 | ✅ 已补充 (回滚、分叉、压缩、共享) |
| PTY 扩展未提及 | s11 | ✅ 已补充 |
| 测试路径错误 | s02 | ✅ 已修复 (tests/core → tests/unit) |

**剩余建议**:
- 考虑新增 s13: 详细描述 LangGraph 集成和 GraphAgent 实现 (低优先级)
- AgentRouter 自动路由描述 (低优先级)

---

## 文件路径汇总

### 新建文件
- `/home/yuanql/code/jupyter/genecode/docs/zh/README.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s01-agent-loop.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s02-tool-dispatch.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s03-config-system.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s04-permission.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s05-llm-provider.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s06-session.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s07-agent-types.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s08-agent-factory.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s09-plugin-system.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s10-acp-protocol.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s11-lsp-mcp.md`
- `/home/yuanql/code/jupyter/genecode/docs/zh/s12-full-agent.md`

### 修改文件
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/01-core-concepts.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/02-llm-implementation.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/03-tool-system.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/04-agent-orchestration.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/05-session-permission.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/06-design-patterns.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/07-interview-questions.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/08-cli-client.md`
- `/home/yuanql/code/jupyter/genecode/docs/langchain-langgraph-guide/09-advanced-extensions.md`
