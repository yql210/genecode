# LangChain & LangGraph 实战指南

> GeneCode 项目中的 AI Agent 架构设计与实现

## 文档导航

本指南通过 GeneCode 项目的实际代码，系统讲解 LangChain 和 LangGraph 的核心概念与实战应用。

### 文档结构

| 文档 | 内容 | 预计阅读时间 |
|------|------|-------------|
| [01. 核心概念](./01-core-concepts.md) | LangChain/LangGraph 架构、AI Agent 设计模式、ACP 协议 | 35 min |
| [02. LLM 抽象层](./02-llm-implementation.md) | 多提供商支持、流式响应、工具调用 | 25 min |
| [03. 工具系统](./03-tool-system.md) | 工具接口设计、权限控制、注册机制 | 30 min |
| [04. 代理编排](./04-agent-orchestration.md) | Agent 实现、工作流设计、状态管理 | 35 min |
| [05. 会话与权限](./05-session-permission.md) | 会话管理、权限引擎、配置系统 | 25 min |
| [06. 设计模式](./06-design-patterns.md) | 策略/工厂/责任链/状态机/命令/外观/适配器模式实战 | 40 min |
| [07. 面试题库](./07-interview-questions.md) | 55 道面试题（含答案解析） | 60 min |
| [08. CLI 客户端](./08-cli-client.md) | Typer + Rich CLI 实现完整指南 | 40 min |
| [示例代码](./examples/) | Jupyter Notebook 实战示例 | - |

### 学习路径

```
┌─────────────────────────────────────────────────────────────────┐
│                      学习路径图                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  入门阶段                    核心阶段                    进阶阶段 │
│  ─────────                  ─────────                  ───────── │
│                                                                 │
│  01.核心概念  ──────►  02.LLM抽象  ──────►  06.设计模式        │
│   (含ACP协议)                    │                      │           │
│       │                      ▼                      ▼           │
│       ▼                 03.工具系统  ──────►  08.CLI客户端      │
│  03.工具系统                │                      │           │
│       │                      ▼                      ▼           │
│       ▼                 04.代理编排  ──────►  ACP协议实践       │
│  05.会话权限                │                      │           │
│       │                      ▼                      ▼           │
│       ▼                 05.会话权限  ──────►  07.面试题库        │
│  示例代码实践              │                                   │
│                          ▼                                   │
│                    示例代码实践                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 快速开始

1. **从零学习**：按 01 → 02 → 03 → 04 → 05 顺序阅读
2. **面试冲刺**：重点阅读 06 + 07
3. **实战参考**：直接查看 examples/ 目录的 Jupyter Notebook

### 项目代码对应

文档中的代码示例来自 GeneCode 项目：

```
genecode/
├── genecode/core/
│   ├── agent/          → 对应 04.代理编排
│   ├── llm/            → 对应 02.LLM抽象
│   ├── tool/           → 对应 03.工具系统
│   │   ├── parser/      → 命令解析器 (Phase 4 新增)
│   │   │   ├── arity.py     → BashArity 元数系统
│   │   │   ├── bash.py      → Tree-sitter 解析器
│   │   │   └── extractor.py  → 访问模式提取器
│   │   └── tools/        → 核心工具实现
│   └── graph/          → 对应 04.代理编排
├── genecode/acp/       → 对应 01.核心概念 (ACP 协议模块)
│   ├── types.py        → ACP 类型定义
│   ├── session.py      → ACP 会话管理（装饰器模式）
│   ├── agent.py        → ACP Agent 接口
│   ├── events.py       → 事件映射系统
│   └── adapter.py      → 工具适配器（适配器模式）
├── genecode/session/   → 对应 05.会话与权限
├── genecode/permission/→ 对应 05.会话与权限
├── genecode/config/    → 对应 05.会话与权限
└── client/cli/         → 对应 06.设计模式 (CLI 客户端)
    └── __init__.py     → 命令模式、外观模式、单例模式
```

### 版本信息

- **LangChain**: v0.3+
- **LangGraph**: v0.2+
- **Python**: 3.11+
- **GeneCode**: Phase 4 Complete (含 Bash 命令解析器)

---

**[开始学习 → 01. 核心概念](./01-core-concepts.md)**
