# GeneCode 渐进式学习指南

> **从零构建 AI 编程智能体**：12 个渐进式章节

## 学习路径

```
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
```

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

```bash
# 1. 安装依赖
cd genecode
pip install -e ".[dev]"

# 2. 配置 API Key
export ANTHROPIC_API_KEY=sk-ant-xxx

# 3. 运行测试
pytest tests/unit/test_agent.py -v

# 4. 开始学习
# 从 s01-agent-loop.md 开始
```

## 代码对应

| 章节 | 代码路径 |
|------|---------|
| s01-s02 | `genecode/core/agent/__init__.py` |
| s03 | `genecode/config/__init__.py` |
| s04 | `genecode/permission/__init__.py` |
| s05 | `genecode/core/llm/` |
| s06 | `genecode/session/__init__.py` |
| s07-s08 | `genecode/core/agent/__init__.py` |
| s09 | `genecode/plugin/` |
| s10 | `genecode/acp/` |
| s11 | `genecode/extensions/` |

---

**[开始学习 → s01. 智能体循环](./s01-agent-loop.md)**
