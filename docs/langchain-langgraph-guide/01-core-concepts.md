# 01. 核心概念：LangChain & LangGraph 架构

`[ 01 ] > 02 > 03 > 04 > 05 > 06 > 07 > 08 > 09`

> *"抽象是应对复杂性的武器"* —— 统一接口让开发者专注业务逻辑

---

## 为什么需要 LangChain？

**问题**：直接调用各厂商 LLM API 面临诸多挑战：

```
┌─────────────────────────────────────────────────────────────────┐
│                   直接调用 API 的痛点                            │
├─────────────────────────────────────────────────────────────────┤
│  ❌ API 碎片化：OpenAI、Anthropic、Google 格式各不相同          │
│  ❌ 上下文管理：多轮对话历史需要手动维护                         │
│  ❌ 工具集成：LLM 无法直接访问文件、执行命令                     │
│  ❌ 可复用性：缺少标准化的组件和接口                             │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：LangChain 提供统一的抽象层，让开发者专注于业务逻辑而非底层实现。

---

## 目录

- [1.1 什么是 LangChain](#11-什么是-langchain)
- [1.2 什么是 LangGraph](#12-什么是-langgraph)
- [1.3 AI Agent 设计模式](#13-ai-agent-设计模式)
- [1.4 GeneCode 架构概览](#14-genecode-架构概览)
- [1.5 ACP 协议架构](#15-acp-协议架构)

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
# Phase 2 (LangGraph 集成后) 的状态定义格式
from typing import TypedDict, Annotated
from langgraph.graph import add_messages

class AgentState(TypedDict):
    """代理状态定义 (LangGraph 格式)"""
    messages: Annotated[list, add_messages]  # 消息历史
    current_task: str | None                  # 当前任务
    next_action: str | None                   # 下一步动作
```

**注意：** 上述代码展示的是 LangGraph 要求的 TypedDict 格式，将在 Phase 2 实现。

**Phase 1 当前实现** 使用 Pydantic BaseModel：

```python
# genecode/core/agent/__init__.py:51
from pydantic import BaseModel, Field
from typing import List, Optional

class AgentState(BaseModel):
    """代理状态 (Phase 1 实现)

    【为什么用 BaseModel 而非 TypedDict】
        1. 自动验证：输入时自动检查类型
        2. 默认值：支持字段默认值
        3. 序列化：自动 JSON 序列化/反序列化
        4. IDE 支持：更好的代码提示
    """
    messages: List[LLMessage] = Field(
        default_factory=list,
        description="消息历史"
    )
    current_task: Optional[str] = Field(
        default=None,
        description="当前任务"
    )
    next_action: Optional[str] = Field(
        default=None,
        description="下一步动作"
    )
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
| **协议支持** | ACP (Agent Client Protocol) | 标准化客户端-服务端通信 |

---

## 1.5 ACP 协议架构

### 什么是 ACP？

**ACP (Agent Client Protocol)** 是一个标准化的 Agent 客户端通信协议，定义了客户端与 Agent 服务端之间的交互规范。

```
┌─────────────────────────────────────────────────────────────────┐
│                   ACP 协议架构图                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  客户端 (Client)                                                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  ACP Client (VSCode / Browser / CLI)                    │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │ HTTP/WebSocket                         │
│                       ▼                                         │
│  服务端 (Server)                                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              REST API Layer                              │   │
│  │  /acp/initialize  /acp/sessions  /acp/sessions/*/prompt  │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                         │
│                       ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              ACP Agent Layer                             │   │
│  │  GeneCodeACPAgent - 协议实现                            │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                         │
│                       ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │           ACP Session Management                         │   │
│  │  ACPSessionManager - 会话生命周期管理                   │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                         │
│                       ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         Event & Tool Adapters                            │   │
│  │  事件映射  │  工具适配  │  格式转换                      │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                         │
│                       ▼                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │            Internal Core Layer                           │   │
│  │  Agent │ Tool │ Session │ Permission                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### ACP 核心概念

#### 1. 会话 (Session)

ACP 会话是对话的上下文容器，包含：

```python
class ACPSession:
    """ACP 会话

    【设计模式】装饰器模式
        在原有 Session 基础上添加 ACP 特定属性

    【核心属性】
        - mcp_servers: MCP 服务器配置列表
        - model: 模型配置 (provider, model_name)
        - mode_id: Agent 模式选择
    """

    def __init__(self, session: Session):
        self._session = session  # 被装饰的原始会话
        self.mcp_servers: list[McpServerConfig] = []
        self.model: ModelConfig | None = None
        self.mode_id: str | None = None
```

#### 2. 事件 (Events)

ACP 使用事件驱动的通信方式：

| 事件类型 | 方向 | 说明 |
|---------|------|------|
| `initialize` | Client → Server | 初始化连接 |
| `new_session` | Client → Server | 创建新会话 |
| `session.created` | Server → Client | 会话创建成功 |
| `prompt` | Client → Server | 发送消息 |
| `message.delta` | Server → Client | 流式响应片段 |
| `permission.asked` | Server → Client | 请求权限 |
| `tool.call` | Server → Client | 工具调用通知 |

#### 3. 工具适配 (Tool Adaptation)

将内部工具转换为 ACP 标准格式：

```python
# 内部工具格式
class ReadTool(Tool):
    name = "read"
    description = "读取文件内容"

    async def execute(self, input: ReadInput, context: ToolContext):
        # ...

# ACP 工具格式
{
    "name": "read",
    "description": "读取文件内容",
    "inputSchema": {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "文件路径"
            }
        },
        "required": ["file_path"]
    },
    "kind": "read"  # ACP 工具类型分类
}
```

### ACP 设计模式应用

#### 1. 适配器模式

```python
class ACPToolAdapter:
    """工具适配器

    【设计模式】适配器模式
        将内部工具接口转换为 ACP 标准格式

    【职责】
        - 格式转换：Tool → ACP Tool
        - Schema 生成：自动生成 JSON Schema
        - 类型映射：工具 → ACP ToolKind
    """

    def to_acp_tool(self, tool: Tool) -> ACPTool:
        """转换为 ACP 工具格式"""
        return ACPTool(
            name=tool.name,
            description=tool.description,
            input_schema=self._generate_schema(tool),
            kind=self._map_tool_kind(tool)
        )
```

#### 2. 装饰器模式

```python
class ACPSession:
    """ACP 会话装饰器

    【设计模式】装饰器模式
        动态为 Session 添加 ACP 特性

    【优势】
        - 不修改原 Session 类
        - 保持向后兼容
        - 灵活组合功能
    """

    def __init__(self, session: Session):
        self._session = session  # 原始会话

    @property
    def id(self) -> str:
        """代理到原会话"""
        return self._session.id

    @property
    def mcp_servers(self) -> list[McpServerConfig]:
        """ACP 特有属性"""
        return self._mcp_servers
```

#### 3. 外观模式

```python
class GeneCodeACPAgent:
    """ACP Agent 外观

    【设计模式】外观模式
        提供统一的 ACP 接口，隐藏内部复杂性

    【接口】
        - initialize(): 连接握手
        - new_session(): 创建会话
        - prompt(): 发送消息
        - cancel(): 取消操作
    """

    async def prompt(self, request: PromptRequest) -> PromptResponse:
        """发送消息（流式响应）

        【执行流程】
            ╔════════════════════════════════════════════════════════╗
            ║ Step 1: 加载会话                                       ║
            ║ Step 2: 获取 Agent                                     ║
            ║ Step 3: 调用 Agent.run()                              ║
            ║ Step 4: 流式返回响应                                   ║
            ║   - 发布 message.delta 事件                           ║
            ║   - 发布 tool.call 事件                               ║
            ║ Step 5: 返回 PromptResponse                           ║
            ╚════════════════════════════════════════════════════════╝
        """
```

### ACP vs 传统 API

```
┌─────────────────────────────────────────────────────────────────┐
│              传统 API vs ACP 协议                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  传统 REST API                                                   │
│  ──────────────                                                 │
│  POST /api/chat                                                │
│  Response: { "reply": "..." }                                   │
│                                                                 │
│  问题：                                                          │
│  - 非标准化：每个 API 定义不同                                   │
│  - 无流式：需要等待完整响应                                       │
│  - 无事件：无法实时通知状态变化                                   │
│                                                                 │
│  ACP 协议                                                       │
│  ───────────                                                    │
│  POST /acp/sessions/{id}/prompt                                 │
│  Response: { "content": "Hello", "done": false }                │
│  + WebSocket Events: permission.asked, tool.call, tool.result   │
│                                                                 │
│  优势：                                                          │
│  - 标准化：统一的请求/响应格式                                    │
│  - 流式响应：支持增量输出                                         │
│  - 事件驱动：实时状态通知                                         │
│  - 工具标准化：统一的工具定义格式                                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### ACP 在 GeneCode 中的位置

```python
# 完整的 ACP 集成示例

from genecode.acp import get_acp_agent, ACPSessionManager

# 1. 获取 ACP Agent
agent = get_acp_agent()

# 2. 创建会话
response = await agent.new_session(NewSessionRequest(
    cwd="/workspace",
    mcp_servers=[],
    model=ModelConfig(
        provider="anthropic",
        model="claude-sonnet-4"
    )
))

# 3. 发送消息
stream_response = await agent.prompt(PromptRequest(
    session_id=response.session_id,
    content="Help me write a function"
))

# 4. 流式读取响应
async for chunk in stream_response.content:
    print(chunk, end="")

# 5. 切换模型
await agent.set_session_model(SetSessionModelRequest(
    session_id=response.session_id,
    model=ModelConfig(provider="openai", model="gpt-4")
))
```

---

## 小结与思考

### 关键要点

1. **LangChain** 提供 LLM 应用的标准化组件
2. **LangGraph** 通过图结构处理复杂工作流
3. **AI Agent** 核心是「感知 → 决策 → 行动」的循环
4. **GeneCode** 采用了分层架构，易于扩展
5. **ACP 协议** 标准化客户端-服务端通信，支持流式响应和事件驱动

### 面试准备要点

- 能画出 LangChain 的六大模块关系图
- 理解 Chain 与 Graph 的区别
- 掌握 Agent 的执行循环
- 了解状态机在 LangGraph 中的应用
- 理解 ACP 协议的核心概念和设计模式
- 能解释适配器模式、装饰器模式在 ACP 中的应用

---

**[下一章：02. LLM 抽象层实现](./02-llm-implementation.md)**
