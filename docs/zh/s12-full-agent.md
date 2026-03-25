# s12: 完整智能体 (Full Agent)

`s01 > s02 > s03 > s04 > s05 > s06 > s07 > s08 > s09 > s10 > s11 > [ s12 ]`

> *"所有机制整合，才是完整智能体"* -- 从简单循环到完整系统，12 个机制协同工作。

## 问题

单个机制不够用：只有循环没有工具，只有工具没有权限，只有权限没有会话... 真正的智能体需要所有机制协同工作。

关键洞察: **系统整合**。12 个机制不是孤立的，它们相互配合，形成一个完整的智能体系统。

## 解决方案

```
┌─────────────────────────────────────────────────────────────────┐
│                        完整智能体架构                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    外部接口层                            │   │
│  │  CLI Client  │  ACP REST API  │  WebSocket Events       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌───────────────────────────▼─────────────────────────────┐   │
│  │                    代理层 (Agent)                        │   │
│  │  BuildAgent │ PlanAgent │ DebugAgent │ AgentFactory     │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌───────────────────────────▼─────────────────────────────┐   │
│  │                    核心循环 (s01-s02)                    │   │
│  │  Agent Loop  │  Tool Dispatch  │  Tool Registry         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌───────────────────────────▼─────────────────────────────┐   │
│  │                    支撑系统 (s03-s06)                    │   │
│  │  Config  │  Permission  │  LLM Provider  │  Session     │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌───────────────────────────▼─────────────────────────────┐   │
│  │                    扩展系统 (s09-s11)                    │   │
│  │  Plugin System  │  ACP Protocol  │  LSP/MCP             │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 工作原理

### 1. 完整执行流程

```
用户输入: "帮我修复这个 bug"
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. CLI 接收请求                                             │
│    → genecode run -a debug "帮我修复这个 bug"              │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. 加载配置 (s03)                                           │
│    → get_config() 加载全局/项目配置                         │
│    → 获取 API Key、模型、权限规则                           │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 创建/恢复会话 (s06)                                      │
│    → session_manager.get_session(session_id)                │
│    → 或创建新会话                                           │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. 创建代理 (s07-s08)                                       │
│    → agent = AgentFactory.create("debug")                   │
│    → DebugAgent 有特定的权限和工具配置                      │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. 智能体循环 (s01)                                         │
│    while iteration < max_iterations:                        │
│        → 调用 LLM (s05)                                     │
│        → 检查 stop_reason                                  │
│        → 处理工具调用 (s02)                                 │
│            → 权限检查 (s04)                                 │
│            → 执行工具                                       │
│            → 返回结果                                       │
│        → 追加消息到历史                                     │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. 插件钩子 (s09)                                           │
│    → on_message() 事件触发                                  │
│    → on_tool_execute_*() 钩子调用                          │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 7. 可选: LSP 诊断 (s11)                                     │
│    → 如果涉及代码，调用 LSP 获取诊断                        │
│    → 提供更准确的错误信息                                   │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│ 8. 流式输出结果                                             │
│    → 通过 ACP 协议 (s10) 或 CLI 输出                        │
│    → WebSocket 广播事件                                     │
└─────────────────────────────────────────────────────────────┘
```

### 2. 机制协同关系

| 机制 | 依赖 | 被依赖 | 协同方式 |
|------|------|--------|---------|
| s01 循环 | - | s02-s12 | 核心骨架 |
| s02 工具 | s01 | s04, s09 | 循环调用工具 |
| s03 配置 | - | s01-s12 | 全局配置源 |
| s04 权限 | s03 | s02 | 工具调用前检查 |
| s05 LLM | s03 | s01 | 循环调用 LLM |
| s06 会话 | - | s01 | 存储消息历史 |
| s07 代理 | s04, s05 | s08 | 定义代理类型 |
| s08 工厂 | s07 | CLI, API | 创建代理 |
| s09 插件 | s02 | s01 | 扩展工具和钩子 |
| s10 ACP | s01, s06 | 外部 | 标准化 API |
| s11 LSP/MCP | - | s02 | 外部工具集成 |

### 3. 完整代码示例

```python
# 完整智能体使用示例

import asyncio
from genecode.config import get_config
from genecode.session import get_session_manager, Message
from genecode.core.agent import AgentFactory
from genecode.permission import PermissionEngine, PermissionAction
from genecode.plugin import get_plugin_manager

async def run_full_agent():
    # 1. 加载配置
    config = get_config()
    print(f"使用模型: {config.model}")

    # 2. 加载插件
    plugin_manager = get_plugin_manager()
    await plugin_manager.load_plugins({"plugins": []})

    # 3. 创建会话
    session_manager = get_session_manager()
    session = session_manager.create_session(
        project_path="/path/to/project",
        agent_name="debug"
    )
    print(f"会话 ID: {session.id}")

    # 4. 创建代理
    agent = AgentFactory.create("debug")
    print(f"代理: {agent.config.name}")

    # 5. 运行代理
    user_message = "帮我修复 test.py 中的 bug"
    session.add_message(Message(role="user", content=user_message))

    print("AI: ", end="")
    async for chunk in agent.run(session.id, user_message):
        if chunk.type == "text":
            print(chunk.content, end="")

        # 6. 插件钩子
        await plugin_manager.trigger_hook("on_message", chunk)

    print()

    # 7. 查看会话历史
    print(f"\n会话历史 ({len(session.messages)} 条消息):")
    for msg in session.messages:
        print(f"  {msg.role}: {msg.content[:50]}...")

# 运行
asyncio.run(run_full_agent())
```

### 4. CLI 完整使用

```bash
# 使用不同代理
genecode run -a build "添加一个新函数"
genecode run -a plan "分析这个项目的架构"
genecode run -a explore "找到所有 TODO 注释"
genecode run -a debug "为什么这个测试失败"

# 恢复会话
genecode run -s <session-id> "继续之前的对话"

# 列出会话
genecode session -l

# 查看配置
genecode config -s
```

### 5. ACP API 完整调用

```python
# 完整 ACP 客户端示例
import httpx
import json

async def acp_client():
    async with httpx.AsyncClient() as client:
        base_url = "http://localhost:8000/acp"

        # 1. 初始化
        resp = await client.post(f"{base_url}/initialize", json={})
        print("能力:", resp.json()["capabilities"])

        # 2. 创建会话
        resp = await client.post(f"{base_url}/sessions", json={
            "cwd": "/path/to/project",
            "agent": "build"
        })
        session_id = resp.json()["sessionId"]

        # 3. 发送消息（流式）
        async with client.stream(
            "POST",
            f"{base_url}/sessions/{session_id}/prompt",
            json={"prompt": "分析这个项目"},
            timeout=60
        ) as resp:
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    event = json.loads(line[6:])
                    if event["type"] == "text":
                        print(event["content"], end="")
```

## 从 s01 到 s12 的演进

```
s01: 智能体循环    → 核心骨架
s02: 工具分发      → 能力扩展
s03: 配置系统      → 灵活配置
s04: 权限引擎      → 安全控制
s05: LLM 提供商    → 多云支持
s06: 会话管理      → 上下文保持
s07: 代理类型      → 职责分离
s08: 代理工厂      → 统一创建
s09: 插件系统      → 可扩展性
s10: ACP 协议      → 标准化通信
s11: LSP/MCP       → 外部集成
s12: 完整智能体    → 系统整合
```

## 试一试

```bash
cd genecode

# 运行完整测试
pytest tests/ -v

# 运行智能体
genecode run "分析这个项目的架构"

# 启动服务器
genecode server

# 查看覆盖率
pytest --cov=genecode --cov-report=html
```

## 常见陷阱

### 陷阱 1: 机制未初始化

```python
# 错误示例
agent = BuildAgent()
async for chunk in agent.run(session_id, message):
    pass
# 错误：会话不存在，因为没有通过 session_manager 创建
```

**问题**: 跳过了初始化步骤
**解决**: 按正确顺序初始化所有组件

### 陷阱 2: 配置不完整

```python
# 错误示例
# 只配置了 API Key，没有配置权限
export ANTHROPIC_API_KEY=xxx
genecode run "执行 rm -rf /"
# 权限检查失败
```

**问题**: 配置不完整导致运行时错误
**解决**: 确保所有必要配置都已设置

### 陷阱 3: 会话 ID 不一致

```python
# 错误示例
session = session_manager.create_session(...)
agent = AgentFactory.create("build")
async for chunk in agent.run("wrong-session-id", message):  # 错误的 ID
    pass
```

**问题**: 会话 ID 不匹配
**解决**: 使用 `session.id` 而不是硬编码

---

## 总结

恭喜你完成了 GeneCode 渐进式学习！

从 s01 的简单循环，到 s12 的完整智能体，你已经学习了：

1. **核心原理**: 智能体循环、工具分发、消息管理
2. **支撑系统**: 配置、权限、LLM 提供商、会话
3. **扩展能力**: 插件、协议、外部集成
4. **系统思维**: 如何将多个机制整合为完整系统

现在你可以：
- 理解 AI 编程智能体的工作原理
- 扩展 GeneCode 添加新功能
- 构建自己的智能体系统

继续学习：
- 阅读源代码: `genecode/` 目录
- 查看测试: `tests/` 目录
- 参考文档: `docs/` 目录
