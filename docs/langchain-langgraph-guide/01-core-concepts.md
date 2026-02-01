# 01. 核心概念：LangChain & LangGraph 架构

## 目录

- [1.1 什么是 LangChain](#11-什么是-langchain)
- [1.2 什么是 LangGraph](#12-什么是-langgraph)
- [1.3 AI Agent 设计模式](#13-ai-agent-设计模式)
- [1.4 GeneCode 架构概览](#14-genecode-架构概览)

---

## 1.1 什么是 LangChain

### 定义

**LangChain** 是一个用于开发由语言模型驱动应用程序的框架，提供了标准化的接口和组件。

### 核心理念

```python
# 传统方式：直接调用 API
import anthropic

client = anthropic.Anthropic()
message = client.messages.create(
    model="claude-3-sonnet-20240229",
    messages=[{"role": "user", "content": "Hello"}]
)
print(message.content)

# LangChain 方式：使用抽象接口
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

llm = ChatAnthropic(model="claude-3-sonnet-20240229")
response = llm.invoke([HumanMessage(content="Hello")])
print(response.content)
```

### LangChain 六大核心模块

```
┌────────────────────────────────────────────────────────────────┐
│                      LangChain 架构图                            │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │
│  │   Models    │    │   Prompts   │    │  Memory     │        │
│  │   (模型)    │◄──►│  (提示词)   │◄──►│  (记忆)     │        │
│  └─────────────┘    └─────────────┘    └─────────────┘        │
│         │                  │                   │               │
│         └──────────────────┼───────────────────┘               │
│                            ▼                                   │
│                    ┌─────────────┐                             │
│                    │   Chains    │                             │
│                    │   (链)      │                             │
│                    └─────────────┘                             │
│                            │                                   │
│                            ▼                                   │
│                    ┌─────────────┐     ┌─────────────┐        │
│                    │    Agents   │◄──►│   Tools     │        │
│                    │   (代理)    │     │   (工具)    │        │
│                    └─────────────┘     └─────────────┘        │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

| 模块 | 功能 | GeneCode 中的实现 |
|------|------|-------------------|
| **Models** | 统一不同 LLM 提供商接口 | `genecode/core/llm/` |
| **Prompts** | 管理和优化提示词模板 | `AgentConfig.system_prompt` |
| **Memory** | 维护对话历史和上下文 | `genecode/session/` |
| **Chains** | 组合多个 LLM 调用 | `Agent.run()` 方法 |
| **Agents** | 智能决策和工具调用 | `genecode/core/agent/` |
| **Tools** | 外部功能接口 | `genecode/core/tool/` |

---

## 1.2 什么是 LangGraph

### 定义

**LangGraph** 是 LangChain 的扩展，专门用于构建有状态、多行为的 AI 应用，使用**图**来定义工作流。

### 为什么需要 LangGraph？

```
┌─────────────────────────────────────────────────────────────────┐
│                   LangChain vs LangGraph                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LangChain Chains（线性流程）                                   │
│  ────────────────────────                                       │
│  Input → LLM → Tool → LLM → Output                             │
│                                                                 │
│  问题：只能处理简单线性流程                                      │
│                                                                 │
│  LangGraph States（图状态流程）                                 │
│  ──────────────────────────────                                 │
│                    ┌─────────┐                                 │
│            ┌───────│  Start  │───────┐                         │
│            │       └─────────┘       │                         │
│            ▼                         │                         │
│      ┌─────────┐                     │                         │
│      │   LLM   │─────────────────────┤                         │
│      └─────────┘                     │                         │
│            │                         ▼                         │
│            │                   ┌─────────┐                     │
│            │                   │  Tool   │                     │
│            │                   └─────────┘                     │
│            │                         │                         │
│            └─────────────────────────┘                         │
│                      (循环直到完成)                              │
│                                                                 │
│  优势：支持循环、条件分支、多路径                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### LangGraph 核心概念

#### 1. State（状态）

```python
from typing import TypedDict, Annotated
from langgraph.graph import add_messages

class AgentState(TypedDict):
    """代理状态定义"""
    messages: Annotated[list, add_messages]  # 消息历史
    current_task: str | None                  # 当前任务
    next_action: str | None                   # 下一步动作
```

#### 2. Nodes（节点）

```python
def llm_node(state: AgentState) -> AgentState:
    """LLM 节点：生成响应"""
    response = llm.invoke(state["messages"])
    return {"messages": [response]}

def tool_node(state: AgentState) -> AgentState:
    """工具节点：执行工具"""
    result = tool.invoke(state["tool_input"])
    return {"messages": [result]}
```

#### 3. Edges（边）

```python
from langgraph.graph import StateGraph

workflow = StateGraph(AgentState)
workflow.add_node("llm", llm_node)
workflow.add_node("tool", tool_node)

# 条件边
def should_continue(state):
    return "tool" if state["needs_tool"] else "end"

workflow.add_conditional_edges(
    "llm",
    should_continue,
    {"tool": "tool", "end": END}
)
```

### LangGraph 工作流示例

```python
from langgraph.graph import StateGraph, END

# 创建工作流
workflow = StateGraph(AgentState)

# 添加节点
workflow.add_node("agent", agent_node)
workflow.add_node("tools", tool_node)

# 设置入口
workflow.set_entry_point("agent")

# 添加边
workflow.add_conditional_edges(
    "agent",
    should_continue,
    {"continue": "tools", "end": END}
)
workflow.add_edge("tools", "agent")

# 编译为可运行图
app = workflow.compile()
```

---

## 1.3 AI Agent 设计模式

### Agent 循环

```
┌─────────────────────────────────────────────────────────────────┐
│                    AI Agent 执行循环                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌─────────┐      ┌─────────┐      ┌─────────┐               │
│   │  用户   │─────►│  Agent  │─────►│   LLM   │               │
│   │ 输入    │      │  接收    │      │  推理   │               │
│   └─────────┘      └─────────┘      └────┬────┘               │
│                                         │                      │
│                              ┌──────────┴──────────┐           │
│                              ▼                     ▼           │
│                        ┌─────────┐         ┌─────────┐         │
│                        │ 需要工具? │         │ 直接响应 │         │
│                        └────┬────┘         └────┬────┘         │
│                             │                    │             │
│                        是   ▼                否  │             │
│                    ┌─────────┐                 │             │
│                    │  Tool  │                 │             │
│                    │ 执行   │                 │             │
│                    └────┬────┘                 │             │
│                         │                      │             │
│                         └──────────┬───────────┘             │
│                                    ▼                         │
│                            ┌─────────┐                       │
│                            │ 返回用户 │                       │
│                            └─────────┘                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### GeneCode 中的实现

```python
# genecode/core/agent/__init__.py

class BuildAgent(Agent):
    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """Agent 主循环"""
        # 1. 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 2. 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 3. 调用 LLM
        async for chunk in provider.generate(messages, tools):
            if chunk.type == "text":
                yield chunk  # 流式返回文本
            elif chunk.type == "tool_call":
                # 4. 执行工具
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args
                )
                # 将工具结果返回给 LLM 继续处理
```

### CLI 客户端中的调用

```python
# client/cli/__init__.py

async def send_message(session: Session, agent_name: str, message: str):
    """发送消息到 Agent

    【设计模式】命令模式
        将用户消息封装为命令

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建 Agent (工厂模式)                             ║
        ║ Step 2: 遍历响应流                                         ║
        ║   - text 块: 直接输出                                     ║
        ║   - tool_call 块: 显示并执行                             ║
        ║ Step 3: 输出完成提示                                      ║
        ╚════════════════════════════════════════════════════════════╝
    """
    # 工厂模式：创建 Agent
    agent = AgentFactory().create(agent_name)

    # 流式处理响应
    async for chunk in agent.run(session.id, message):
        if chunk.type == "text":
            # 外观模式：简化输出
            print_markdown(chunk.content, end="")
        elif chunk.type == "tool_call":
            print_info(f"调用工具: {chunk.tool_name}")
```

---

## 1.4 GeneCode 架构概览

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        GeneCode 架构                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    CLI 客户端                            │   │
│  │                  (client/cli/)                           │   │
│  └────────────────────────┬────────────────────────────────┘   │
│                           │                                     │
│                           ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   Agent 工厂                             │   │
│  │                (core/agent/)                             │   │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐                  │   │
│  │  │  Build  │  │  Plan   │  │ Explore │  (Phase 2+)       │   │
│  │  │ Agent   │  │ Agent   │  │ Agent   │                    │   │
│  │  └────┬────┘  └────┬────┘  └────┬────┘                  │   │
│  │       └─────────────┼─────────────┘                     │   │
│  └─────────────────────┼─────────────────────────────────┘   │
│                        │                                       │
│        ┌───────────────┼───────────────┐                      │
│        ▼               ▼               ▼                      │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐                   │
│  │   LLM    │   │  Tools   │   │ Session  │                   │
│  │ Provider │   │ Registry │   │ Manager  │                   │
│  └─────┬────┘   └─────┬────┘   └─────┬────┘                   │
│        │               │               │                       │
│        ▼               ▼               ▼                       │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐                   │
│  │Anthropic │   │ read     │   │ Memory   │                   │
│  │OpenAI    │   │ write    │   │ Storage  │                   │
│  │...       │   │ bash     │   │ (Phase1: │                   │
│  │          │   │ grep     │   │  内存)   │                   │
│  └──────────┘   └──────────┘   └──────────┘                   │
│                                                         ▲       │
│  ┌──────────────────────────────────────────────────────┘       │
│  │              Permission Engine                             │
│  │           (permission/)                                    │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐                  │   │
│  │  │ ALLOW   │  │   DENY  │  │   ASK   │                   │   │
│  │  └─────────┘  └─────────┘  └─────────┘                  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  Config Manager                          │   │
│  │            (config/)                                     │   │
│  │  YAML 配置  ──►  环境变量  ──►  默认值                   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 核心设计决策

| 决策点 | 选择 | 原因 |
|--------|------|------|
| **LLM 集成** | 抽象提供商接口 | 支持多云，避免厂商锁定 |
| **工具系统** | 基于 Pydantic 的类型安全 | 自动验证，减少运行时错误 |
| **会话存储** | Phase 1 内存，Phase 2 持久化 | 简化初始实现，渐进增强 |
| **权限控制** | 规则引擎 + 模式匹配 | 灵活性与安全性的平衡 |
| **工作流** | Phase 1 简化实现，Phase 2 LangGraph | 降低初始复杂度 |

---

## 小结与思考

### 关键要点

1. **LangChain** 提供 LLM 应用的标准化组件
2. **LangGraph** 通过图结构处理复杂工作流
3. **AI Agent** 核心是「感知 → 决策 → 行动」的循环
4. **GeneCode** 采用了分层架构，易于扩展

### 面试准备要点

- 能画出 LangChain 的六大模块关系图
- 理解 Chain 与 Graph 的区别
- 掌握 Agent 的执行循环
- 了解状态机在 LangGraph 中的应用

---

**[下一章：02. LLM 抽象层实现](./02-llm-implementation.md)**
