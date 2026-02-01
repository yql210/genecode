# GeneCode 设计文档

**项目：** GeneCode - 企业级 AI 编程代理平台
**日期：** 2025-01-31
**开发语言：** Python
**框架：** LangGraph + LangChain

## ⚠️ 教培性质项目

**GeneCode 是一个教培性质项目！**

本项目不仅是一个功能完整的 AI 编程代理系统，更是一个学习现代 Python 后端开发的教学资源。

### 代码规范要求

所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》，包括：

| 要求 | 说明 |
|------|------|
| **中文注释** | 所有注释使用中文 |
| **设计模式标注** | 标注使用的设计模式（如工厂模式、策略模式等） |
| **技术点说明** | 用【技术点】标签解释实现原理 |
| **源码引用指引** | 标注相关文件位置，方便跳转学习 |
| **完整文档字符串** | 每个函数/类都有详细的中文文档 |

### 本文档的使用

本文档是技术设计参考，开发者应同时阅读：
1. 本设计文档 - 了解架构和接口设计
2. 《教培性质代码开发指南》 - 了解代码编写规范

## 概述

GeneCode 是一个企业级的 AI 编程代理平台。它提供与提供商无关的 LLM 集成、多代理架构以及用于软件开发自动化的综合工具系统。

### 目标

* 支持多个 LLM 提供商（Claude、OpenAI、Google、本地模型）
* 提供可扩展的工具系统，用于文件操作、命令执行和代码分析
* 实现具有不同角色和权限的多代理架构
* 为多种客户端类型提供 HTTP/WebSocket API
* 集成 LSP 和 MCP 协议以增强代码理解能力
* 支持插件和自定义用户技能

### 差异化

与 OpenCode（TypeScript）不同，GeneCode 利用 Python 的 AI 生态系统和 LangGraph 的状态机架构实现更灵活的工作流编排。

## 架构

GeneCode 采用分层架构。

### 核心层

* **代理编排引擎**（LangGraph）：管理多代理工作流和状态转换
* **LLM 抽象层**（LangChain）：统一的提供商接口，支持流式传输和工具调用
* **工具注册表**：动态工具加载、权限验证、执行调度

### 服务层

* **HTTP/WebSocket 服务器**（FastAPI）：RESTful API 和实时通信
* **会话管理器**：会话生命周期、持久化和压缩
* **权限引擎**：细粒度访问控制和审批工作流
* **事件总线**：跨组件事件通信
* **命令注册表**：支持参数替换的命令模板系统
* **待办管理器**：带依赖关系的任务列表管理

### 扩展层

* **ACP 协议**：Agent Client Protocol 标准化客户端-代理通信
* **LSP 管理器**：语言服务器协议集成，提供代码智能
* **MCP 管理器**：模型上下文协议，用于外部工具集成
* **插件系统**：带钩子的动态插件加载
* **技能注册表**：用户定义的技能执行
* **PTY 管理器**：交互式命令的伪终端

### 客户端层

* **CLI 客户端**：命令行界面
* **Web UI**：基于浏览器的界面（可选）
* **TUI**：终端界面（可选）
* **SDK**：用于集成的 Python SDK

## 数据流

```
用户输入 → 客户端 → WebSocket API → 会话管理器
                ↓
         事件总线（发布：session.message）
                ↓
    ┌───────────┴───────────┐
    ↓                       ↓
代理路由器              订阅者（日志、指标）
    ↓
任务创建（todowrite 用于复杂任务）
    ↓
LangGraph 状态机
    ├─ 计划模式（可选）
    ├─ 子代理委托（task 工具）
    └─ 直接执行
    ↓
LLM 调用（流式 MessageV2）
    ↓
工具决策 → 权限检查 → 循环检测 → 执行
    ↓                           ↓
    └───────────────────────────┘
    ↓
结果 → 事件总线 → 更新状态
    ↓
会话压缩（如需要）
    ↓
流式传输给用户
```

### 消息流式传输流程

```
LLM 流 → 会话处理器 → 事件总线
                    ↓
            MessageV2 构建器
                    ↓
            ┌───────┴────────┐
            ↓                ↓
    文本增量事件       工具调用事件
            ↓                ↓
            └───────┬────────┘
                    ↓
            WebSocket 传输给客户端
```

## 目录结构

```
genecode/
├── genecode/                    # 核心包
│   ├── core/
│   │   ├── agent/               # 代理系统
│   │   ├── llm/                 # LLM 抽象层
│   │   ├── tool/                # 工具系统
│   │   │   └── parser/          # 🆕 命令解析器
│   │   │       ├── bash.py      # 🆕 Bash 解析器
│   │   │       └── arity.py     # 🆕 BashArity
│   │   ├── graph/               # LangGraph 工作流
│   │   ├── subagent/            # 子代理委托
│   │   ├── todo/                # 待办/任务列表系统
│   │   └── event/               # 事件总线实现
│   ├── acp/                     # 🆕 ACP 协议实现
│   │   ├── __init__.py
│   │   ├── agent.py             # ACP Agent 实现
│   │   ├── session.py           # ACP 会话管理
│   │   ├── types.py             # ACP 类型定义
│   │   └── events.py            # ACP 事件映射
│   ├── plugin/                  # 🔄 扩展插件系统
│   │   ├── __init__.py
│   │   ├── base.py              # 插件基类
│   │   ├── manager.py           # 插件管理器
│   │   ├── hooks.py             # 钩子接口
│   │   └── tool.py              # 工具插件装饰器
│   ├── server/                  # FastAPI 服务器
│   │   ├── routes/
│   │   └── websocket.py
│   ├── session/                 # 会话管理
│   ├── permission/              # 权限引擎
│   ├── command/                 # 命令系统
│   ├── pty/                     # PTY 支持
│   ├── storage/                 # 存储层
│   └── config/                  # 配置
├── client/
│   ├── cli/                     # CLI 客户端
│   └── sdk/                     # Python SDK
├── extensions/
│   ├── lsp/                     # LSP 集成
│   ├── mcp/                     # MCP 集成
│   ├── acp/                     # ACP 协议实现
│   └── plugin/                  # 插件系统
├── tests/                       # 测试
├── docs/                        # 文档
├── pyproject.toml
└── requirements/
```

## 技术栈

| 类别 | 技术 |
|------|------|
| 编排 | langgraph |
| LLM 集成 | langchain, langchain-anthropic, langchain-openai |
| Web 框架 | fastapi, uvicorn |
| 数据验证 | pydantic, pydantic-settings |
| 异步 I/O | aiofiles |
| CLI | typer, rich, questionary |
| 测试 | pytest, pytest-asyncio |
| 日志 | structlog |
| 事件总线 | pyee（或自定义） |
| PTY 支持 | ptyprocess |
| HTTP 客户端 | httpx |
| WebSocket | websockets |
| YAML | pyyaml |
| **命令解析** | **tree-sitter, tree-sitter-bash** |
| **插件加载** | **importlib** |

## 配置系统

配置按优先级顺序加载（从低到高）：

1. 全局：`~/.config/genecode/config.yaml`
2. 项目：`genecode.yaml`（项目根目录）
3. 环境：`GENECODE_CONFIG_*`

配置示例：

```yaml
model: "anthropic/claude-sonnet-4"
default_agent: "build"

agent:
  build:
    description: "完全访问权限的开发代理"
    permission:
      "*": "allow"
      "bash": "ask"

permission:
  "*.env": "ask"
  "*": "allow"

provider:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"
```

## API 设计

### REST 端点

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/api/sessions` | 列出会话 |
| POST | `/api/sessions` | 创建会话 |
| GET | `/api/sessions/{id}` | 获取会话 |
| DELETE | `/api/sessions/{id}` | 删除会话 |
| POST | `/api/sessions/{id}/messages` | 发送消息（SSE） |
| GET | `/api/agents` | 列出代理 |
| GET | `/api/providers` | 列出提供商 |
| **待办端点** | | |
| GET | `/api/sessions/{id}/todos` | 列出任务 |
| POST | `/api/sessions/{id}/todos` | 创建任务 |
| GET | `/api/sessions/{id}/todos/{tid}` | 获取任务详情 |
| PUT | `/api/sessions/{id}/todos/{tid}` | 更新任务 |
| DELETE | `/api/sessions/{id}/todos/{tid}` | 删除任务 |
| **会话高级功能** | | |
| POST | `/api/sessions/{id}/fork` | 分叉会话 |
| POST | `/api/sessions/{id}/revert` | 回滚到状态 |
| GET | `/api/sessions/{id}/share` | 获取分享链接 |
| POST | `/api/sessions/{id}/share` | 创建分享 |
| DELETE | `/api/sessions/{id}/share` | 删除分享 |
| **计划模式** | | |
| POST | `/api/sessions/{id}/plan/enter` | 进入计划模式 |
| POST | `/api/sessions/{id}/plan/exit` | 退出计划模式 |
| POST | `/api/sessions/{id}/plan/approve` | 批准计划 |
| **命令** | | |
| GET | `/api/commands` | 列出命令 |
| GET | `/api/commands/{name}` | 获取命令详情 |
| POST | `/api/commands/{name}/execute` | 执行命令 |

### WebSocket 事件

**客户端 → 服务器：**
* `session.message` - 发送消息
* `session.cancel` - 取消请求
* `permission.reply` - 权限响应
* `plan.approve` - 批准计划
* `plan.reject` - 拒绝计划

**服务器 → 客户端：**
* `session.created` - 会话已创建
* `session.message.delta` - 消息块
* `session.message.part` - 消息部分（文本、工具调用、工具结果）
* `session.tool.call` - 工具调用开始
* `session.tool.result` - 工具完成
* `permission.asked` - 权限请求
* `plan.entered` - 进入计划模式
* `plan.exited` - 退出计划模式
* `plan.created` - 创建计划供审查
* `task.created` - 任务已创建
* `task.updated` - 任务状态已更改
* `error` - 错误通知

## 子代理系统

### 内置子代理

| 子代理 | 用途 | 工具访问 |
|--------|------|----------|
| `explore` | 快速代码库探索和分析 | 只读工具 |
| `general` | 带完整上下文的复杂多步骤任务 | 所有工具 |
| `plan` | 侧重架构的规划和设计 | 只读工具 |
| `debug` | 错误调查和修复工作流 | 所有工具 |

### 任务工具接口

```python
class TaskInput(BaseModel):
    subagent_type: str  # 子代理名称（explore、general、plan、debug）
    prompt: str  # 详细任务描述
    description: str  # 简短描述用于显示
    run_in_background: bool = False
    max_turns: int | None = None

class TaskOutput(BaseModel):
    agent_id: str
    result: str
    status: Literal["success", "error", "timeout"]
```

### 子代理生命周期

```
父代理
    ↓
任务工具（使用 subagent_type 和 prompt 调用）
    ↓
子代理创建（继承父代理权限 + 上下文）
    ↓
执行（隔离的代理会话）
    ↓
收集结果（输出和产物）
    ↓
返回父代理（结果集成到父代理上下文）
```

### 权限继承

子代理继承父代理的权限规则集：
- 继承父代理的所有 `allow` 规则
- 可能根据子代理类型有额外限制
- `explore` 和 `plan` 子代理默认为只读
- `general` 和 `debug` 继承完整的父代理权限

## 待办/任务列表系统

### 待办工具

| 工具 | 功能 | 权限 |
|------|------|------|
| `todowrite` | 创建/更新任务 | 无 |
| `todoread` | 读取任务详情 | 无 |
| `todolist` | 列出所有任务 | 无 |
| `taskcreate` | 创建新任务（别名） | 无 |
| `taskget` | 按 ID 获取任务 | 无 |
| `taskupdate` | 更新任务状态 | 无 |
| `tasklist` | 列出所有任务（别名） | 无 |

### 任务模型

```python
class Task(BaseModel):
    id: str  # 唯一任务标识符
    subject: str  # 简洁可操作的标题（祈使形式）
    description: str  # 详细需求和上下文
    active_form: str  # 执行期间显示的文本（如"正在修复认证漏洞..."）
    status: Literal["pending", "in_progress", "completed", "deleted"]
    owner: str | None  # 拥有此任务的代理 ID
    blocks: List[str]  # 被此任务阻塞的任务 ID
    blocked_by: List[str]  # 阻塞此任务的任务 ID
    metadata: dict  # 其他任务特定数据
    created_at: datetime
    updated_at: datetime
```

### 任务工作流

1. **任务创建**：用户请求工作时，代理通过 `todowrite` 创建任务
2. **依赖设置**：配置 `blocks` 和 `blocked_by` 关系
3. **认领任务**：代理设置 `owner` 并将状态设为 `in_progress`
4. **执行工作**：执行任务操作
5. **完成工作**：完成后将任务标记为 `completed`
6. **解除依赖阻塞**：检查被阻塞的任务，如果依赖已解决则解除阻塞

### 任务状态机

```
待处理 → 进行中 → 已完成
              ↓
          已删除
```

## 工具系统

### 内置工具

| 工具 | 功能 | 权限 |
|------|------|------|
| `read` | 读取文件 | read |
| `write` | 写入文件 | write |
| `edit` | 字符串替换 | edit |
| `bash` | 执行 Shell 命令 | bash |
| `glob` | 文件模式匹配 | glob |
| `grep` | 内容搜索 | grep |
| `ls` | 列出目录 | read |
| `codesearch` | 语义搜索 | codesearch |
| `task` | 委托给子代理 | 无 |
| `webfetch` | 获取 URL | webfetch |
| `todowrite` | 创建/更新任务 | 无 |
| `todoread` | 读取任务详情 | 无 |
| `todolist` | 列出所有任务 | 无 |

### 工具接口

```python
class Tool(ABC, Generic[T]):
    name: str
    description: str
    input_schema: type[T]
    permission_required: bool = True

    @abstractmethod
    async def execute(self, input: T, context: ToolContext) -> Any:
        pass
```

## LangGraph 工作流

### 状态定义

```python
class AgentState(TypedDict):
    messages: Annotated[List, add_messages]
    current_task: str | None
    agent_name: str
    tools: List[dict]
    todos: List[dict]
    next_action: Literal["continue", "finish"] | None
    plan_mode: bool
    plan_approved: bool
    doom_loop_count: int
    metadata: dict
```

### 工作流图

```
开始 → 检查计划模式
    ↓
    ├─ [计划模式] → 创建计划 → 等待批准 → 执行
    │
    └─ [正常模式] → LLM 调用 → 决策
            ↓
        [工具调用 | 询问用户 | 子代理任务 | 完成]
            ↓
        循环检测
            ↓
        工具/子代理执行
            ↓
        更新状态 → 循环或完成
```

### 计划模式工作流

```python
def should_enter_plan_mode(state: AgentState) -> bool:
    """确定代理是否应进入计划模式"""
    return state.get("plan_mode", False)

async def planning_node(state: AgentState) -> AgentState:
    """在只读模式下创建计划"""
    # 限制为只读工具
    # 生成结构化计划
    # 等待用户批准
    pass

async def execution_node(state: AgentState) -> AgentState:
    """执行已批准的计划"""
    pass
```

### LangGraph 中的子代理委托

```python
async def subagent_node(state: AgentState) -> AgentState:
    """处理任务工具对子代理的委托"""
    task_calls = extract_task_calls(state["messages"])
    results = []
    for call in task_calls:
        subagent = create_subagent(
            subagent_type=call["subagent_type"],
            parent_state=state
        )
        result = await run_subagent(subagent, call["prompt"])
        results.append(result)
    return update_state_with_results(state, results)
```

## 权限系统

### 权限操作

* `allow` - 无需询问即允许
* `deny` - 阻止操作
* `ask` - 请求用户批准

### 配置

```yaml
permission:
  bash:
    action: "ask"
  write:
    patterns:
      "*.env": "ask"
      "*.key": "deny"
      "*": "allow"
```

## 事件总线

### 事件类型

| 事件 | 载荷 | 用途 |
|------|------|------|
| `session.created` | `Session` | 新会话已创建 |
| `session.message.delta` | `{session_id, chunk}` | 消息流式传输 |
| `session.tool.call` | `{session_id, tool, args}` | 工具调用 |
| `session.tool.result` | `{session_id, tool, result}` | 工具完成 |
| `permission.asked` | `{session_id, permission}` | 权限请求 |
| `permission.replied` | `{session_id, allowed}` | 权限响应 |
| `error` | `{session_id, error}` | 错误通知 |
| `task.created` | `{session_id, task}` | 任务已创建 |
| `task.updated` | `{session_id, task_id, status}` | 任务状态已更改 |

### 发布/订阅接口

```python
from typing import Callable, Awaitable
from pydantic import BaseModel

class EventPayload(BaseModel):
    event_type: str
    data: dict
    timestamp: datetime

class EventBus(ABC):
    @abstractmethod
    async def publish(self, event: str, payload: dict) -> None:
        """向所有订阅者发布事件"""
        pass

    @abstractmethod
    async def subscribe(
        self,
        event: str,
        handler: Callable[[EventPayload], Awaitable[None]]
    ) -> Callable[[], None]:
        """订阅事件，返回取消订阅函数"""
        pass

    @abstractmethod
    async def unsubscribe(self, event: str, handler: Callable) -> None:
        """取消订阅事件"""
        pass
```

### 使用模式

```python
# 发布者
await event_bus.publish("session.tool.call", {
    "session_id": session.id,
    "tool": "read",
    "args": {"file_path": "/path/to/file"}
})

# 订阅者
async def on_tool_call(payload: EventPayload):
    logger.info(f"工具调用：{payload.data}")

await event_bus.subscribe("session.tool.call", on_tool_call)
```

## 命令系统

### 内置命令

| 命令 | 用途 | 模板 |
|------|------|------|
| `init` | 创建/更新 AGENTS.md | 内置初始化提示 |
| `review` | 审查更改 | 审查当前更改（提交/分支/PR） |

### 命令配置

命令在 `genecode.yaml` 中定义：

```yaml
commands:
  test:
    description: "运行测试套件"
    template: "运行测试：$ARGUMENTS"
    agent: "build"
    subtask: true

  deploy:
    description: "部署到生产环境"
    template: |
      1. 检查环境：$ENV
      2. 运行测试：$ARGUMENTS
      3. 部署到：$TARGET
    agent: "ops"
    subtask: false
```

### 命令模板语法

| 变量 | 描述 |
|------|------|
| `$ARGUMENTS` | 命令后用户提供的参数 |
| `$FILE` | 当前文件上下文（如果可用） |
| `$ENV` | 环境名称 |
| `$TARGET` | 部署目标 |
| `$AGENT` | 覆盖默认代理 |

### 命令执行

```bash
# 通过 CLI
genecode run test -- --verbose
genecode run deploy -- --env prod --target us-east-1

# 通过 API
POST /api/commands/test/execute
{
  "arguments": "--verbose"
}
```

### 命令接口

```python
class Command(BaseModel):
    name: str
    description: str
    template: str
    agent: str
    subtask: bool = False

class CommandExecutor(ABC):
    @abstractmethod
    async def execute(
        self,
        command: str,
        arguments: str | None = None
    ) -> str:
        """执行带替换模板的命令"""
        pass
```

## 会话管理

### 会话模型

```python
class MessagePart(BaseModel):
    id: str
    type: Literal["text", "tool_call", "tool_result", "image", "file"]
    content: str
    tool_name: str | None = None
    tool_args: dict | None = None
    attachments: List[Attachment] = []

class MessageV2(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    parts: List[MessagePart]
    created_at: datetime

class Session(BaseModel):
    id: UUID
    project_path: str
    agent_name: str
    messages: List[MessageV2]
    created_at: datetime
    updated_at: datetime
    summary: str | None
    parent_id: UUID | None  # 用于分叉的会话
    share_url: str | None
```

### 消息流式传输

MessageV2 支持消息部分的流式传输：

```python
class SessionProcessor:
    async def stream_message(
        self,
        session: Session,
        message: MessageV2
    ) -> AsyncIterator[MessagePart]:
        """流式传输生成的消息部分"""
        for part in message.parts:
            await event_bus.publish("session.message.delta", {
                "session_id": session.id,
                "part": part
            })
            yield part
```

### 高级功能

#### 回滚

将会话回滚到之前的消息或部分状态：

```python
async def revert(
    session_id: str,
    message_id: str,
    part_id: str | None = None
) -> Session:
    """
    将会话回滚到特定的消息/部分状态。
    删除目标之后的所有消息/部分。
    """
```

用法：
```bash
# 回滚到特定消息
POST /api/sessions/{id}/revert
{"message_id": "msg_123"}

# 回滚到特定部分
POST /api/sessions/{id}/revert
{"message_id": "msg_123", "part_id": "part_456"}
```

#### 分享

为会话生成可分享的 URL：

```python
class SessionShare(BaseModel):
    url: str
    created_at: datetime
    expires_at: datetime | None
    access_count: int

async def create_share(
    session_id: str,
    expires_hours: int | None = None
) -> SessionShare:
    """创建可分享的会话 URL"""
```

#### 分叉

从父会话创建子会话：

```python
async def fork(session_id: str) -> Session:
    """
    从父会话创建子会话，完整复制状态。
    子会话继承所有消息、元数据和设置。
    对子会话的更改不影响父会话。
    """
```

用法：
```bash
POST /api/sessions/{id}/fork
```

#### 压缩

当会话超过消息限制时（例如 200 条消息）：

1. **提取**：识别关键决策、更改和结果
2. **总结**：使用 LLM 生成简洁摘要
3. **压缩**：用单条摘要消息替换旧消息
4. **保留**：保留最近的 N 条消息（例如 50 条）用于立即上下文
5. **归档**：将完整历史存储在单独的归档存储中

```python
class SessionCompactor:
    async def compact(
        self,
        session: Session,
        keep_recent: int = 50
    ) -> Session:
        """压缩会话历史"""
```

在以下情况下自动触发压缩：
- 消息数量超过阈值
- 令牌数量超过阈值
- 请求手动压缩

## 消息流详情

### 会话处理器

`SessionProcessor` 处理所有消息操作：

```python
class SessionProcessor:
    async def handle_message(
        self,
        session: Session,
        content: str,
        attachments: List[Attachment]
    ) -> AsyncIterator[MessageEvent]:
        """处理传入消息并生成事件"""

    async def stream_llm_response(
        self,
        session: Session
    ) -> AsyncIterator[MessagePart]:
        """将 LLM 响应作为消息部分流式传输"""
```

### 事件类型

| 事件 | 载荷 | 方向 |
|------|------|------|
| `text-delta` | `{text: str}` | 服务器 → 客户端 |
| `tool-call` | `{tool: str, args: dict}` | 服务器 → 客户端 |
| `tool-result` | `{tool: str, result: Any}` | 服务器 → 客户端 |
| `finish` | `{message: MessageV2}` | 服务器 → 客户端 |
| `error` | `{error: str}` | 服务器 → 客户端 |

## LSP 集成

### 支持的服务器

* python-lsp-server（`.py`）
* pylsp（Python）
* typescript-language-server（`.ts`、`.tsx`）
* rust-analyzer（`.rs`）
* gopls（`.go`）
* clangd（`.c`、`.cpp`）

### 功能

* `get_diagnostics()` - 文件诊断
* `get_symbols()` - 符号信息
* `get_completions()` - 代码补全

## MCP 集成

### MCP 管理器功能

* `start_server()` - 初始化 MCP 连接
* `list_tools()` - 发现可用工具
* `call_tool()` - 执行 MCP 工具

## ACP (Agent Client Protocol)

### 概述

ACP 是 GeneCode 实现的标准化客户端-代理通信协议，提供与 OpenCode 兼容的接口定义。

### 会话状态

```python
from typing import List, Optional
from datetime import datetime
from typing import TypedDict

class McpServer(TypedDict):
    """MCP 服务器配置"""
    name: str
    transport: str
    args: dict

class ModelConfig(TypedDict):
    """模型配置"""
    provider: str
    model: str
    parameters: dict

class ACPSessionState(TypedDict):
    """ACP 会话状态"""
    id: str                    # 内部会话 ID
    cwd: str                   # 工作目录
    mcp_servers: List[McpServer]  # MCP 服务器配置
    created_at: datetime
    model: Optional[ModelConfig]
    mode_id: Optional[str]
```

### ACP Agent 接口

```python
from abc import ABC, abstractmethod
from typing import AsyncIterator

class InitializeRequest(BaseModel):
    """初始化请求"""
    client_name: str
    client_version: str
    capabilities: dict

class InitializeResponse(BaseModel):
    """初始化响应"""
    server_name: str
    server_version: str
    capabilities: dict

class NewSessionRequest(BaseModel):
    """创建新会话请求"""
    cwd: str
    mcp_servers: List[McpServer]
    model: Optional[ModelConfig]

class NewSessionResponse(BaseModel):
    """创建新会话响应"""
    session_id: str
    state: ACPSessionState

class LoadSessionRequest(BaseModel):
    """加载会话请求"""
    session_id: str

class LoadSessionResponse(BaseModel):
    """加载会话响应"""
    session: ACPSessionState

class PromptRequest(BaseModel):
    """提示请求"""
    session_id: str
    content: str
    attachments: List[dict]
    stream: bool = True

class PromptResponse(BaseModel):
    """提示响应"""
    message_id: str
    content: AsyncIterator[str]  # 流式响应

class ACPAgent(ABC):
    """ACP Agent 接口"""

    @abstractmethod
    async def initialize(self, params: InitializeRequest) -> InitializeResponse:
        """初始化 ACP 连接"""
        pass

    @abstractmethod
    async def new_session(self, params: NewSessionRequest) -> NewSessionResponse:
        """创建新会话"""
        pass

    @abstractmethod
    async def load_session(self, params: LoadSessionRequest) -> LoadSessionResponse:
        """加载已有会话"""
        pass

    @abstractmethod
    async def set_session_model(self, session_id: str, model: ModelConfig):
        """设置会话模型"""
        pass

    @abstractmethod
    async def set_session_mode(self, session_id: str, mode_id: str):
        """设置会话模式"""
        pass

    @abstractmethod
    async def prompt(self, params: PromptRequest) -> PromptResponse:
        """处理提示请求"""
        pass

    @abstractmethod
    async def cancel(self, session_id: str):
        """取消操作"""
        pass
```

### 事件映射表

| ACP 事件 | GeneCode 内部事件 | 映射方法 |
|---------|------------------|---------|
| `permission.asked` | `PermissionAskedEvent` | `request_permission()` |
| `message.part.updated` | `MessagePartUpdatedEvent` | `session_update()` |

### 工具类型映射

```python
from typing import Dict

TOOL_KIND_MAPPING = {
    "bash": "execute",
    "webfetch": "fetch",
    "edit": "edit",
    "write": "edit",
    "grep": "search",
    "glob": "search",
    "read": "read",
    "ls": "read",
}

def to_tool_kind(tool_name: str) -> str:
    """将工具名称映射到 ACP 工具类型"""
    return TOOL_KIND_MAPPING.get(tool_name, "other")
```

### ACP 会话管理器

```python
class ACPSessionManager:
    """ACP 会话管理器"""

    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.sessions: Dict[str, ACPSessionState] = {}

    async def create_session(
        self,
        cwd: str,
        mcp_servers: List[McpServer],
        model: Optional[ModelConfig] = None
    ) -> ACPSessionState:
        """创建新会话"""
        session_id = str(uuid.uuid4())
        state = ACPSessionState(
            id=session_id,
            cwd=cwd,
            mcp_servers=mcp_servers,
            created_at=datetime.now(),
            model=model,
            mode_id=None
        )
        self.sessions[session_id] = state
        await self.event_bus.publish("session.created", state)
        return state

    async def get_session(self, session_id: str) -> ACPSessionState:
        """获取会话"""
        if session_id not in self.sessions:
            raise SessionNotFoundError(session_id)
        return self.sessions[session_id]

    async def set_model(
        self,
        session_id: str,
        model: ModelConfig
    ) -> None:
        """设置会话模型"""
        session = await self.get_session(session_id)
        session["model"] = model
        await self.event_bus.publish("session.model_changed", {
            "session_id": session_id,
            "model": model
        })
```

### ACP 事件处理

```python
class ACPEventHandler:
    """ACP 事件处理器"""

    def __init__(
        self,
        event_bus: EventBus,
        session_manager: ACPSessionManager
    ):
        self.event_bus = event_bus
        self.session_manager = session_manager

    async def setup_subscriptions(self):
        """设置事件订阅"""
        await self.event_bus.subscribe(
            "permission.asked",
            self._on_permission_asked
        )
        await self.event_bus.subscribe(
            "message.part.updated",
            self._on_message_part_updated
        )

    async def _on_permission_asked(self, payload: EventPayload):
        """处理权限请求事件"""
        # 发布 ACP 兼容的权限请求
        await self.event_bus.publish("permission.asked", {
            "session_id": payload.data.get("session_id"),
            "permission": payload.data.get("permission")
        })

    async def _on_message_part_updated(self, payload: EventPayload):
        """处理消息部分更新事件"""
        # 发布 ACP 兼容的消息更新
        await self.event_bus.publish("message.part.updated", {
            "session_id": payload.data.get("session_id"),
            "message_id": payload.data.get("message_id"),
            "part": payload.data.get("part")
        })
```

## Bash 命令解析系统

### 概述

Bash 命令解析系统使用 Tree-sitter 语法解析器和 BashArity 命令识别，提供精确的命令分析和权限控制。

### Tree-sitter 解析器

```python
import tree_sitter_bash
from tree_sitter import Language, Parser

class BashCommandParser:
    """Bash 命令语法解析器"""

    def __init__(self, build_library_path: str):
        """初始化解析器

        Args:
            build_library_path: Tree-sitter Bash 语法库路径
        """
        self.parser = Parser()
        bash_language = Language(build_library_path, 'bash')
        self.parser.set_language(bash_language)

    def parse(self, command: str) -> tree_sitter.Node:
        """解析 bash 命令为语法树

        Args:
            command: Bash 命令字符串

        Returns:
            语法树根节点
        """
        return self.parser.parse(bytes(command, "utf8"))

    def extract_commands(self, tree: tree_sitter.Node) -> List[List[str]]:
        """从语法树提取命令列表

        Args:
            tree: 语法树节点

        Returns:
            命令列表，每个命令是 token 列表
        """
        commands = []
        for node in tree.root_node.descendants_of_type("command"):
            commands.append(self._extract_command_tokens(node))
        return commands

    def _extract_command_tokens(self, node: tree_sitter.Node) -> List[str]:
        """从命令节点提取 token"""
        tokens = []
        for child in node.children:
            if child.type == "command_name":
                tokens.append(child.text.decode("utf8"))
            elif child.type == "word":
                tokens.append(child.text.decode("utf8"))
        return tokens
```

### 访问模式提取

```python
from typing import Set, List
from pathlib import Path

class AccessInfo(BaseModel):
    """访问信息"""
    directories: List[str]  # 访问的目录列表
    patterns: List[str]     # 命令模式列表
    always: List[str]       # 总是允许的模式

class AccessPatternExtractor:
    """访问模式提取器"""

    def __init__(self, project_root: str):
        """初始化提取器

        Args:
            project_root: 项目根目录
        """
        self.project_root = Path(project_root).resolve()

    def extract_from_command(
        self,
        tree: tree_sitter.Node,
        cwd: str
    ) -> AccessInfo:
        """从语法树提取访问模式

        Args:
            tree: 命令语法树
            cwd: 当前工作目录

        Returns:
            访问信息
        """
        directories: Set[str] = set()
        patterns: Set[str] = set()
        always: Set[str] = set()

        for node in tree.root_node.descendants_of_type("command"):
            command = self._extract_command_tokens(node)

            # 目录访问检测
            if command and command[0] in self._directory_access_commands():
                for arg in command[1:]:
                    if arg.startswith("-"):
                        continue
                    resolved = self._resolve_path(arg, cwd)
                    if not self._is_within_project(resolved):
                        directories.add(resolved)

            # 命令模式提取
            if command and command[0] != "cd":
                patterns.add(" ".join(command))
                always.add(BashArity.prefix(command) + "*")

        return AccessInfo(
            directories=list(directories),
            patterns=list(patterns),
            always=list(always)
        )

    def _directory_access_commands(self) -> Set[str]:
        """返回可能访问目录的命令"""
        return {
            "cd", "rm", "cp", "mv", "mkdir",
            "touch", "chmod", "chown", "find",
            "rsync", "scp"
        }

    def _resolve_path(self, path: str, cwd: str) -> str:
        """解析相对路径为绝对路径"""
        base = Path(cwd)
        resolved = (base / path).resolve()
        return str(resolved)

    def _is_within_project(self, path: str) -> bool:
        """检查路径是否在项目根目录内"""
        try:
            Path(path).resolve().relative_to(self.project_root)
            return True
        except ValueError:
            return False

    def _extract_command_tokens(self, node: tree_sitter.Node) -> List[str]:
        """从命令节点提取 token"""
        tokens = []
        for child in node.children:
            if child.type == "command_name":
                tokens.append(child.text.decode("utf8"))
            elif child.type == "word":
                tokens.append(child.text.decode("utf8"))
        return tokens
```

### BashArity 命令元数系统

```python
from typing import Dict, List

class BashArity:
    """命令元数定义 - 识别命令需要多少个 token"""

    ARITY: Dict[str, int] = {
        # 文件操作
        "cat": 1,
        "cd": 1,
        "chmod": 1,
        "cp": 1,
        "mkdir": 1,
        "mv": 1,
        "rm": 1,
        "touch": 1,
        # Git 命令
        "git": 2,
        "git add": 3,
        "git checkout": 3,
        "git commit": 3,
        "git config": 3,
        "git diff": 3,
        "git log": 3,
        "git push": 3,
        "git rebase": 3,
        "git reset": 3,
        "git restore": 3,
        "git status": 2,
        # 包管理
        "npm": 2,
        "npm install": 2,
        "npm run": 3,
        "pip": 2,
        "pip install": 2,
        "pip uninstall": 2,
        "yarn": 2,
        "yarn add": 2,
        "yarn remove": 2,
        # 构建工具
        "cargo": 2,
        "cargo build": 2,
        "cargo test": 2,
        "make": 1,
        # 搜索
        "grep": 2,
        "find": 2,
        # 其他
        "python": 2,
        "node": 2,
        "docker": 2,
        "docker build": 2,
        "docker run": 2,
    }

    @classmethod
    def prefix(cls, tokens: List[str]) -> str:
        """获取命令前缀（用于权限模式生成）

        Args:
            tokens: 命令 token 列表

        Returns:
            命令前缀字符串
        """
        for length in range(len(tokens), 0, -1):
            prefix = " ".join(tokens[:length])
            if prefix in cls.ARITY:
                arity = cls.ARITY[prefix]
                return " ".join(tokens[:min(arity, len(tokens))])
        return tokens[0] if tokens else ""

    @classmethod
    def get_arity(cls, command: str) -> int:
        """获取命令的元数

        Args:
            command: 完整命令字符串

        Returns:
            命令元数
        """
        return cls.ARITY.get(command, 1)
```

### 权限检查集成

```python
from typing import Any

class BashInput(BaseModel):
    """Bash 工具输入"""
    command: str
    timeout: int = 120

class ToolContext(BaseModel):
    """工具执行上下文"""
    cwd: str
    session_id: str
    ask: Callable[[dict], Any]

class BashTool(Tool):
    """Bash 工具 - 集成命令解析和权限检查"""

    name = "bash"
    description = "执行 Shell 命令"
    input_schema = BashInput
    permission_required = True

    def __init__(
        self,
        parser: BashCommandParser,
        extractor: AccessPatternExtractor,
        project_root: str
    ):
        super().__init__()
        self.parser = parser
        self.extractor = extractor
        self.project_root = project_root

    async def execute(
        self,
        params: BashInput,
        ctx: ToolContext
    ) -> ToolOutput:
        """执行 bash 命令

        执行流程：
        1. 解析命令为语法树
        2. 提取访问模式
        3. 检查目录权限
        4. 检查命令权限
        5. 执行命令
        """
        # 1. 解析命令
        tree = self.parser.parse(params.command)

        # 2. 提取访问模式
        access_info = self.extractor.extract_from_command(
            tree,
            ctx.cwd
        )

        # 3. 目录权限检查
        if access_info.directories:
            await ctx.ask({
                "permission": "external_directory",
                "patterns": access_info.directories,
                "always": [
                    str(Path(d).parent) + "*"
                    for d in access_info.directories
                ],
            })

        # 4. Bash 命令权限检查
        if access_info.patterns:
            await ctx.ask({
                "permission": "bash",
                "patterns": access_info.patterns,
                "always": access_info.always,
            })

        # 5. 执行命令
        result = await self._execute_command(
            params.command,
            params.timeout,
            ctx.cwd
        )

        return ToolOutput(
            success=result.returncode == 0,
            data=result.stdout,
            error=result.stderr
        )

    async def _execute_command(
        self,
        command: str,
        timeout: int,
        cwd: str
    ) -> ProcessResult:
        """实际执行命令"""
        import asyncio.subprocess

        process = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            process.kill()
            raise ToolExecutionError(f"命令超时: {command}")

        return ProcessResult(
            returncode=process.returncode,
            stdout=stdout.decode("utf-8"),
            stderr=stderr.decode("utf-8")
        )
```

## 插件系统

### 插件生命周期

```python
from abc import ABC, abstractmethod
from typing import Dict, Optional

class ProjectInfo(TypedDict):
    """项目信息"""
    name: str
    path: str
    description: Optional[str]

class PluginContext(TypedDict):
    """插件上下文"""
    client: GeneCodeClient    # GeneCode SDK 客户端
    project: ProjectInfo      # 项目信息
    directory: str            # 工作目录
    worktree: str             # Git worktree 路径
    server_url: str           # 服务器 URL

class Plugin(ABC):
    """插件基类"""

    name: str
    version: str
    description: str = ""

    @abstractmethod
    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用

        Args:
            context: 插件上下文信息
        """
        pass

    @abstractmethod
    async def on_unload(self) -> None:
        """插件卸载时调用"""
        pass

    def register_tools(self) -> Dict[str, Tool]:
        """注册工具

        Returns:
            工具名称到工具实例的映射
        """
        return {}
```

### 插件钩子系统

```python
from typing import Optional, Any, List

class Event(BaseModel):
    """基础事件"""
    type: str
    timestamp: datetime
    data: dict

class MessageV2(BaseModel):
    """消息模型"""
    id: str
    role: str
    parts: List[dict]

class Config(BaseModel):
    """配置模型"""
    data: dict

class PermissionRequest(BaseModel):
    """权限请求"""
    permission: str
    patterns: List[str]
    always: List[str]

class PermissionResponse(BaseModel):
    """权限响应"""
    allowed: bool
    reason: Optional[str]

class PluginHooks(ABC):
    """插件钩子接口"""

    # 事件钩子
    @abstractmethod
    async def on_event(self, event: Event) -> None:
        """任何事件发生时

        Args:
            event: 事件对象
        """
        pass

    # 配置钩子
    @abstractmethod
    async def on_config_change(self, config: Config) -> None:
        """配置变更时

        Args:
            config: 新配置
        """
        pass

    # 工具钩子
    @abstractmethod
    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: ToolContext
    ) -> None:
        """工具执行前

        Args:
            tool: 工具名称
            args: 工具参数
            context: 工具上下文
        """
        pass

    @abstractmethod
    async def on_tool_execute_after(
        self,
        tool: str,
        result: ToolOutput,
        context: ToolContext
    ) -> None:
        """工具执行后

        Args:
            tool: 工具名称
            result: 工具执行结果
            context: 工具上下文
        """
        pass

    # 消息钩子
    @abstractmethod
    async def on_message(self, message: MessageV2) -> None:
        """消息创建/更新时

        Args:
            message: 消息对象
        """
        pass

    # 权限钩子
    @abstractmethod
    async def on_permission_ask(
        self,
        request: PermissionRequest
    ) -> Optional[PermissionResponse]:
        """权限请求时 - 可返回响应来干预

        Args:
            request: 权限请求

        Returns:
            权限响应（None 表示不干预）
        """
        pass
```

### 工具插件示例

```python
from genecode.plugin import Plugin, PluginContext, tool
from typing import Dict, Any

class MyPlugin(Plugin):
    """示例插件"""

    name = "my-plugin"
    version = "1.0.0"
    description = "我的自定义插件"

    async def on_load(self, context: PluginContext):
        """插件加载时"""
        print(f"Loading {self.name} in {context.directory}")
        print(f"Project: {context.project['name']}")

    async def on_unload(self):
        """插件卸载时"""
        print(f"Unloading {self.name}")

    def register_tools(self) -> Dict[str, Tool]:
        """注册工具"""
        return {
            "mytool": tool({
                "description": "My custom tool",
                "parameters": {
                    "foo": str,
                    "bar": int
                },
                "execute": self._execute_mytool
            })
        }

    async def _execute_mytool(
        self,
        args: Dict[str, Any],
        ctx: ToolContext
    ) -> str:
        """执行工具逻辑"""
        return f"Hello {args['foo']}! Bar is {args['bar']}"

    # 钩子实现
    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: ToolContext
    ) -> None:
        """工具执行前钩子"""
        print(f"Tool {tool} about to execute with {args}")

    async def on_tool_execute_after(
        self,
        tool: str,
        result: ToolOutput,
        context: ToolContext
    ) -> None:
        """工具执行后钩子"""
        print(f"Tool {tool} completed: {result.success}")
```

### 插件管理器

```python
from typing import List, Callable, Any
import importlib.util
from pathlib import Path

class PluginManager:
    """插件管理器"""

    def __init__(self, event_bus: EventBus):
        """初始化插件管理器

        Args:
            event_bus: 事件总线
        """
        self.event_bus = event_bus
        self.plugins: List[Plugin] = []
        self.hooks: List[PluginHooks] = []
        self.tools: Dict[str, Tool] = {}
        self._context: Optional[PluginContext] = None

    async def load_plugins(self, config: Config):
        """加载配置中的插件

        Args:
            config: 包含插件配置的配置对象
        """
        plugin_specs = config.data.get("plugin", [])

        for plugin_spec in plugin_specs:
            plugin = await self._load_plugin(plugin_spec)
            if plugin:
                self.plugins.append(plugin)
                await plugin.on_load(self._create_context())

                # 注册工具
                for name, tool in plugin.register_tools().items():
                    self.tools[name] = tool

    async def _load_plugin(self, plugin_spec: dict) -> Optional[Plugin]:
        """加载单个插件

        Args:
            plugin_spec: 插件规范 {path: str, enabled: bool}

        Returns:
            插件实例或 None
        """
        if not plugin_spec.get("enabled", True):
            return None

        plugin_path = plugin_spec["path"]
        module_path = Path(plugin_path)

        if not module_path.exists():
            raise FileNotFoundError(f"Plugin not found: {plugin_path}")

        # 动态加载插件模块
        spec = importlib.util.spec_from_file_location(
            module_path.stem,
            module_path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # 查找插件类
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and
                issubclass(attr, Plugin) and
                attr != Plugin):
                return attr()

        return None

    def _create_context(self) -> PluginContext:
        """创建插件上下文"""
        return self._context or PluginContext(
            client=GeneCodeClient(),
            project=ProjectInfo(
                name="",
                path="",
                description=None
            ),
            directory="",
            worktree="",
            server_url=""
        )

    def set_context(self, context: PluginContext):
        """设置插件上下文

        Args:
            context: 插件上下文
        """
        self._context = context

    async def trigger_hook(
        self,
        hook_name: str,
        *args,
        **kwargs
    ):
        """触发所有插件的钩子

        Args:
            hook_name: 钩子名称
            *args: 位置参数
            **kwargs: 关键字参数
        """
        for plugin_hooks in self.hooks:
            hook = getattr(plugin_hooks, hook_name, None)
            if hook:
                await hook(*args, **kwargs)

    def register_hooks(self, hooks: PluginHooks):
        """注册钩子

        Args:
            hooks: 钩子实例
        """
        self.hooks.append(hooks)

    def get_tools(self) -> Dict[str, Tool]:
        """获取所有注册的工具

        Returns:
            工具名称到工具实例的映射
        """
        return self.tools.copy()

    async def unload_all(self):
        """卸载所有插件"""
        for plugin in self.plugins:
            await plugin.on_unload()
        self.plugins.clear()
        self.tools.clear()
```

### 插件配置

插件在 `genecode.yaml` 中配置：

```yaml
plugin:
  - name: "my-plugin"
    path: "~/.genecode/plugins/my_plugin.py"
    enabled: true

  - name: "code-quality"
    path: "~/.genecode/plugins/code_quality.py"
    enabled: true
```

### 插件钩子列表

| 钩子 | 触发时机 | 用途 |
|------|---------|------|
| `on_load` | 插件加载时 | 初始化插件 |
| `on_unload` | 插件卸载时 | 清理资源 |
| `on_event` | 任何事件发生 | 事件监听 |
| `on_config_change` | 配置变更 | 响应配置变化 |
| `on_tool_execute_before` | 工具执行前 | 前置处理、日志 |
| `on_tool_execute_after` | 工具执行后 | 后置处理、指标收集 |
| `on_message` | 消息创建/更新 | 消息处理、过滤 |
| `on_permission_ask` | 权限请求时 | 权限干预、审计 |

### 工具装饰器

```python
from typing import Callable, Dict, Any, Type

def tool(config: Dict[str, Any]) -> Tool:
    """工具装饰器工厂

    Args:
        config: 工具配置
            - description: 工具描述
            - parameters: 参数类型定义
            - execute: 执行函数

    Returns:
        工具实例
    """
    class DecoratedTool(Tool):
        name = config.get("name", "unnamed")
        description = config["description"]
        permission_required = config.get("permission_required", True)

        def __init__(self):
            super().__init__()
            self._execute_fn = config["execute"]

        async def execute(
            self,
            input: Dict[str, Any],
            context: ToolContext
        ) -> Any:
            return await self._execute_fn(input, context)

    return DecoratedTool()

# 使用示例
@tool({
    "name": "greet",
    "description": "Greet someone",
    "parameters": {"name": str},
    "execute": lambda args, ctx: f"Hello, {args['name']}!"
})
class GreetTool(Tool):
    pass
```

## 错误处理

### 错误类型

* `PermissionDeniedError` - 访问被阻止
* `ToolExecutionError` - 工具失败
* `LLMError` - 提供商错误
* `SessionNotFoundError` - 无效会话
* `DoomLoopError` - 检测到重复的工具调用

## 附加功能

### 循环检测

检测并防止重复的工具调用模式，表明代理陷入循环。

```python
from collections import deque
from typing import NamedTuple

class ToolCall(NamedTuple):
    tool: str
    args_hash: str  # 参数哈希用于比较
    timestamp: datetime

class DoomLoopDetector:
    def __init__(self, max_repeats: int = 3, window: int = 10):
        self.max_repeats = max_repeats
        self.history: deque[ToolCall] = deque(maxlen=window)

    def check(self, tool: str, args: dict) -> bool:
        """
        检查此工具调用是否表示循环。
        如果检测到循环则返回 True。
        """
        args_hash = hash(json.dumps(args, sort_keys=True))
        call = ToolCall(tool, args_hash, datetime.now())

        # 计算历史中的相似调用
        similar_count = sum(
            1 for t in self.history
            if t.tool == tool and t.args_hash == args_hash
        )

        self.history.append(call)

        return similar_count >= self.max_repeats
```

检测到循环时：
1. 抛出 `DoomLoopError`
2. 提供有关重复模式的上下文
3. 建议干预或替代方法

### 计划模式

具有显式计划进入和退出的规划工作流状态机。

#### 状态机

```
正常 → 进入计划 → 计划模式 → 退出计划 → 正常
         ↓                    ↓
    创建计划              执行计划
```

#### 权限

两种新的权限类型：
- `plan_enter`：允许代理进入计划模式
- `plan_exit`：允许代理退出计划模式并执行

#### 计划模式行为

在 `PlanMode` 中：
- 代理是只读的（无 write/bash/edit 工具）
- 创建带步骤的结构化计划
- 用户审查并批准计划
- 退出触发执行阶段

```python
class PlanModeState(TypedDict):
    mode: Literal["normal", "planning", "executing"]
    plan: dict | None
    plan_approved: bool
    current_step: int | None

async def enter_plan_mode(session: Session) -> Session:
    """进入计划模式，限制为只读工具"""

async def exit_plan_mode(session: Session) -> Session:
    """退出计划模式，开始执行"""

async def approve_plan(session: Session) -> Session:
    """用户批准计划，准备执行"""
```

### PTY 支持

用于交互式命令的伪终端（vim、git rebase -i、Python REPL）。

```python
import ptyprocess

class PTYTool:
    async def execute_interactive(
        self,
        command: str,
        timeout: int = 300
    ) -> AsyncIterator[str]:
        """
        在 PTY 中执行命令，生成输出块。
        支持交互式工具，如 vim、REPL 等。
        """
        process = ptyprocess.PtyProcess.spawn(command)
        try:
            while True:
                try:
                    output = process.read(timeout=0.1)
                    if output:
                        yield output
                except EOF:
                    break
        finally:
            process.terminate()
```

支持的交互式工具：
- `vim`、`nano`、`emacs` - 文本编辑器
- `git rebase -i` - 交互式变基
- `python`、`ipython` - Python REPL
- `node` - Node.js REPL
- 任何 TUI 应用程序（htop 等）

### 技能系统集成

用于自定义工作流和自动化的用户定义技能。

#### 技能配置

技能在 `.claude/skills/` 目录中定义：

```yaml
# .claude/skills/code-review.yaml
skill:
  code-review:
    name: "代码审查"
    description: "根据最佳实践审查代码更改"
    prompt: |
      审查以下更改：
      1. 检查错误和问题
      2. 验证编码标准
      3. 建议改进
      4. 检查安全漏洞

      更改的文件：$FILES
      差异：$DIFF
```

#### 技能执行

```python
class SkillExecutor:
    def __init__(self, skill_dir: str):
        self.skill_dir = Path(skill_dir)
        self.skills: dict[str, dict] = {}

    async def load_skills(self) -> None:
        """从目录加载所有技能"""

    async def execute_skill(
        self,
        name: str,
        context: dict
    ) -> str:
        """使用上下文变量执行技能"""
```

#### 内置技能

| 技能 | 用途 |
|------|------|
| `commit` | 创建带消息的 git 提交 |
| `review` | 根据最佳实践审查更改 |
| `test` | 运行相关测试 |
| `debug` | 系统化调试工作流 |

## 交付阶段

### 第一阶段：MVP
* 单个构建代理
* 核心工具（read、write、bash、glob、grep）
* 内存会话
* 基本权限
* CLI 客户端
* 单一提供商

### 第二阶段：服务器和多代理
* FastAPI 服务器 + WebSocket
* 多个代理（build、plan、explore）
* 文件持久化
* 增强权限
* 多提供商支持
* Python SDK

### 第三阶段：高级功能
* LSP 集成
* MCP 支持
* 会话压缩
* 技能系统
* 事件总线

### 第四阶段：企业级
* 插件系统
* Web UI
* TUI
* 认证
* 分布式部署

## 部署

### 开发环境

```bash
# 安装依赖
pip install -e ".[dev]"

# 运行服务器
uvicorn genecode.server.app:app --reload

# 运行 CLI
genecode run "打个招呼"
```

### 生产环境

```bash
# Docker
docker-compose up -d

# 或直接运行
uvicorn genecode.server.app:app --host 0.0.0.0 --port 8000
```

## 测试策略

* **单元测试**：单个组件
* **集成测试**：多组件工作流
* **端到端测试**：完整用户场景

## 总结

GeneCode 使用 Python、LangGraph 和 LangChain 提供全面的 AI 编程平台。其模块化架构支持从 MVP 到企业级系统的增量开发。
