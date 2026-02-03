# Phase 3: ACP (Agent Client Protocol) 设计

**目标**: 实现标准化的客户端-代理通信协议，提供与 OpenCode 兼容的接口

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 本阶段重点：
> - **协议设计**：注释 ACP 协议的请求/响应格式
> - **适配器模式**：标注内部模型到 ACP 模型的转换
> - **事件映射**：说明事件在内部和 ACP 之间的流转

## 前置条件

- Phase 2 服务器与多代理已完成

## 范围

### 包含
- ACP 会话状态管理
- ACP Agent 接口实现
- 事件映射和转换
- 工具类型映射
- ACP 事件处理

### 不包含
- 完整插件系统
- Bash 命令解析（Phase 4）
- 高级钩子

## 架构

```
genecode/
├── genecode/
│   ├── acp/                     # ACP 协议实现
│   │   ├── __init__.py
│   │   ├── agent.py             # ACP Agent 实现
│   │   ├── session.py           # 会话管理
│   │   ├── types.py             # 类型定义
│   │   └── events.py            # 事件映射
```

## ACP 协议定义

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
    mcp_servers: List[McpServer]
    created_at: datetime
    model: Optional[ModelConfig]
    mode_id: Optional[str]
```

### ACP Agent 接口

```python
from abc import ABC, abstractmethod
from typing import AsyncIterator

class InitializeRequest(BaseModel):
    client_name: str
    client_version: str
    capabilities: dict

class InitializeResponse(BaseModel):
    server_name: str
    server_version: str
    capabilities: dict

class NewSessionRequest(BaseModel):
    cwd: str
    mcp_servers: List[McpServer]
    model: Optional[ModelConfig]

class NewSessionResponse(BaseModel):
    session_id: str
    state: ACPSessionState

class LoadSessionRequest(BaseModel):
    session_id: str

class LoadSessionResponse(BaseModel):
    session: ACPSessionState

class PromptRequest(BaseModel):
    session_id: str
    content: str
    attachments: List[dict]
    stream: bool = True

class PromptResponse(BaseModel):
    message_id: str
    content: AsyncIterator[str]

class SetSessionModelRequest(BaseModel):
    session_id: str
    model: ModelConfig

class SetSessionModeRequest(BaseModel):
    session_id: str
    mode_id: str

class CancelNotification(BaseModel):
    session_id: str
    reason: str | None = None
```

## ACP Agent 实现

```python
class ACPAgent(ABC):
    """ACP Agent 接口"""

    @abstractmethod
    async def initialize(
        self,
        params: InitializeRequest
    ) -> InitializeResponse:
        """初始化 ACP 连接"""
        pass

    @abstractmethod
    async def new_session(
        self,
        params: NewSessionRequest
    ) -> NewSessionResponse:
        """创建新会话"""
        pass

    @abstractmethod
    async def load_session(
        self,
        params: LoadSessionRequest
    ) -> LoadSessionResponse:
        """加载已有会话"""
        pass

    @abstractmethod
    async def set_session_model(
        self,
        params: SetSessionModelRequest
    ) -> None:
        """设置会话模型"""
        pass

    @abstractmethod
    async def set_session_mode(
        self,
        params: SetSessionModeRequest
    ) -> None:
        """设置会话模式"""
        pass

    @abstractmethod
    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理提示请求"""
        pass

    @abstractmethod
    async def cancel(
        self,
        params: CancelNotification
    ) -> None:
        """取消操作"""
        pass
```

## GeneCode ACP 实现

```python
class GeneCodeACPAgent(ACPAgent):
    """GeneCode 的 ACP Agent 实现"""

    def __init__(
        self,
        session_manager: SessionManager,
        event_bus: EventBus,
        llm_provider: LLMProvider
    ):
        self.session_manager = session_manager
        self.event_bus = event_bus
        self.llm_provider = llm_provider

    async def initialize(
        self,
        params: InitializeRequest
    ) -> InitializeResponse:
        """初始化 ACP 连接"""
        return InitializeResponse(
            server_name="genecode",
            server_version="0.1.0",
            capabilities={
                "tools": self._get_tool_capabilities(),
                "models": self._get_model_capabilities(),
                "modes": self._get_mode_capabilities()
            }
        )

    async def new_session(
        self,
        params: NewSessionRequest
    ) -> NewSessionResponse:
        """创建新会话"""
        session = await self.session_manager.create_session(
            project_path=params["cwd"],
            agent_name="default"
        )

        # 存储 MCP 服务器配置
        session.mcp_servers = params.get("mcp_servers", [])
        session.model = params.get("model")

        return NewSessionResponse(
            session_id=session.id,
            state=self._to_acp_state(session)
        )

    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理提示请求"""
        session = await self.session_manager.get_session(
            params["session_id"]
        )

        # 构建消息
        message = Message(
            role="user",
            content=params["content"]
        )

        # 流式生成
        async def stream_content():
            async for chunk in self.llm_provider.generate(
                session.messages + [message],
                session.tools
            ):
                yield chunk.content

        return PromptResponse(
            message_id=str(uuid.uuid4()),
            content=stream_content()
        )

    def _to_acp_state(self, session: Session) -> ACPSessionState:
        """转换会话为 ACP 状态"""
        return ACPSessionState(
            id=session.id,
            cwd=session.project_path,
            mcp_servers=getattr(session, "mcp_servers", []),
            created_at=session.created_at,
            model=getattr(session, "model", None),
            mode_id=getattr(session, "mode_id", None)
        )
```

## 事件映射

### 事件映射表

| ACP 事件 | GeneCode 内部事件 | 映射方法 |
|---------|------------------|---------|
| `permission.asked` | `PermissionAskedEvent` | `request_permission()` |
| `message.part.updated` | `MessagePartUpdatedEvent` | `session_update()` |
| `session.created` | `SessionCreatedEvent` | 直接映射 |
| `tool.call` | `ToolCallEvent` | 直接映射 |
| `tool.result` | `ToolResultEvent` | 直接映射 |

### 事件处理器

```python
class ACPEventHandler:
    """ACP 事件处理器"""

    def __init__(
        self,
        event_bus: EventBus,
        ws_manager: WebSocketManager
    ):
        self.event_bus = event_bus
        self.ws_manager = ws_manager

    async def setup(self):
        """设置事件订阅"""
        await self.event_bus.subscribe(
            "permission.asked",
            self._on_permission_asked
        )
        await self.event_bus.subscribe(
            "message.part.updated",
            self._on_message_part_updated
        )
        await self.event_bus.subscribe(
            "session.created",
            self._on_session_created
        )

    async def _on_permission_asked(self, payload: EventPayload):
        """处理权限请求"""
        acp_event = {
            "type": "permission.asked",
            "data": {
                "session_id": payload.data.get("session_id"),
                "permission": payload.data.get("permission"),
                "patterns": payload.data.get("patterns", [])
            }
        }
        await self.ws_manager.broadcast(acp_event)

    async def _on_message_part_updated(self, payload: EventPayload):
        """处理消息部分更新"""
        acp_event = {
            "type": "message.part.updated",
            "data": {
                "session_id": payload.data.get("session_id"),
                "message_id": payload.data.get("message_id"),
                "part": payload.data.get("part")
            }
        }
        await self.ws_manager.broadcast(acp_event)
```

## 工具类型映射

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

class ACPToolAdapter:
    """ACP 工具适配器"""

    @staticmethod
    def to_acp_tool(tool: Tool) -> dict:
        """转换为 ACP 工具格式"""
        return {
            "name": tool.name,
            "description": tool.description,
            "kind": to_tool_kind(tool.name),
            "input_schema": tool.input_schema.schema()
        }

    @staticmethod
    def to_acp_tool_call(
        tool_name: str,
        args: dict
    ) -> dict:
        """转换为 ACP 工具调用格式"""
        return {
            "tool": tool_name,
            "kind": to_tool_kind(tool_name),
            "arguments": args
        }
```

## ACP 会话管理器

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

    async def get_session(
        self,
        session_id: str
    ) -> ACPSessionState:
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

    async def set_mode(
        self,
        session_id: str,
        mode_id: str
    ) -> None:
        """设置会话模式"""
        session = await self.get_session(session_id)
        session["mode_id"] = mode_id

        await self.event_bus.publish("session.mode_changed", {
            "session_id": session_id,
            "mode_id": mode_id
        })
```

## REST API 端点

| 方法 | 路径 | 用途 |
|------|------|------|
| POST | `/acp/initialize` | 初始化 ACP 连接 |
| POST | `/acp/sessions` | 创建新会话 |
| GET | `/acp/sessions/{id}` | 获取会话状态 |
| PUT | `/acp/sessions/{id}/model` | 设置会话模型 |
| PUT | `/acp/sessions/{id}/mode` | 设置会话模式 |
| POST | `/acp/sessions/{id}/prompt` | 发送提示 |
| POST | `/acp/sessions/{id}/cancel` | 取消操作 |

## WebSocket 事件

### ACP 标准事件

```python
# 客户端请求
{
    "type": "initialize",
    "data": {
        "client_name": "genecode-cli",
        "client_version": "0.1.0"
    }
}

{
    "type": "new_session",
    "data": {
        "cwd": "/project",
        "mcp_servers": []
    }
}

{
    "type": "prompt",
    "data": {
        "session_id": "xxx",
        "content": "Hello"
    }
}

# 服务器响应
{
    "type": "initialized",
    "data": {
        "server_name": "genecode",
        "capabilities": {...}
    }
}

{
    "type": "session.created",
    "data": {
        "session_id": "xxx",
        "state": {...}
    }
}

{
    "type": "message.delta",
    "data": {
        "session_id": "xxx",
        "chunk": "Hello "
    }
}
```

## 实施步骤

### Sprint 1: 类型定义
- [ ] ACP 类型定义
- [ ] 请求/响应模型
- [ ] 工具类型映射

### Sprint 2: 会话管理
- [ ] ACP 会话状态管理
- [ ] 会话创建/加载
- [ ] 模型/模式设置

### Sprint 3: Agent 实现
- [ ] ACP Agent 接口实现
- [ ] 初始化流程
- [ ] Prompt 处理

### Sprint 4: 事件映射
- [ ] 事件处理器
- [ ] 事件转换
- [ ] WebSocket 广播

### Sprint 5: REST API
- [ ] ACP 端点实现
- [ ] 请求验证
- [ ] 错误处理

### Sprint 6: WebSocket 协议
- [ ] ACP 事件类型
- [ ] 消息路由
- [ ] 流式传输

## 验收标准

- [ ] ACP Agent 接口完整实现
- [ ] 会话管理正常工作
- [ ] 事件正确映射和转换
- [ ] REST API 符合 ACP 规范
- [ ] WebSocket 事件符合 ACP 规范
- [ ] 与 OpenCode 客户端兼容

## 依赖

- Phase 2 服务器与多代理
- WebSocket 连接管理
- 事件总线

## 后续阶段入口

完成后进入 **Phase 4: Bash 命令解析**
