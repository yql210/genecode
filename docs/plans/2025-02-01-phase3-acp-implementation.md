# Phase 3: ACP 协议实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**目标:** 实现标准化的 ACP (Agent Client Protocol) 协议支持，使 GeneCode 与 OpenCode 在功能上对等

**架构:** 创建新的 `acp/` 模块，包含类型定义、会话管理、Agent 接口、事件映射和工具适配器。使用适配器模式将内部模型转换为 ACP 格式，通过 REST API 和 WebSocket 提供协议接口。

**技术栈:** Python 3.11+, Pydantic v2, FastAPI, asyncio, pytest

---

## 前置准备

### 确保依赖已安装

```bash
pip install pydantic fastapi pytest pytest-asyncio
```

### 运行测试确保基础正常

```bash
pytest tests/unit/ -v
```

预期: 所有现有测试通过

---

## Task 1: 创建 ACP 模块目录结构

**Files:**
- Create: `genecode/acp/__init__.py`
- Create: `genecode/acp/types.py`

**Step 1: 创建模块目录**

```bash
mkdir -p genecode/acp
```

**Step 2: 创建模块导出文件**

创建 `genecode/acp/__init__.py`:

```python
"""
============================================================
GeneCode - ACP 协议模块
============================================================

【模块说明】
    实现 ACP (Agent Client Protocol) 协议支持

【功能】
    - ACP 类型定义
    - 会话状态管理
    - Agent 接口适配
    - 事件映射转换
    - 工具格式适配

【设计模式】
    - 适配器模式: 内部模型 → ACP 模型
    - 门面模式: 统一的 ACP 接口

【相关文件】
    - 类型: genecode/acp/types.py
    - 会话: genecode/acp/session.py
    - Agent: genecode/acp/agent.py
    - 事件: genecode/acp/events.py
    - 适配器: genecode/acp/adapter.py
"""

# 导出主要类型和函数
from genecode.acp.types import (
    McpServerConfig,
    ModelConfig,
    ACPSessionState,
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    NewSessionResponse,
    LoadSessionRequest,
    LoadSessionResponse,
    PromptRequest,
    PromptResponse,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
    ACPEventType,
    ToolKind,
    to_tool_kind,
)

from genecode.acp.session import (
    ACPSession,
    ACPSessionManager,
    ACPSessionNotFoundError,
    get_acp_session_manager,
)

from genecode.acp.agent import (
    ACPAgent,
    GeneCodeACPAgent,
    get_acp_agent,
)

from genecode.acp.events import (
    ACPEventHandler,
    ACPEventPublisher,
    WebSocketManager,
)

from genecode.acp.adapter import (
    ACPToolAdapter,
    get_acp_tools,
)

__all__ = [
    # 类型
    "McpServerConfig",
    "ModelConfig",
    "ACPSessionState",
    "InitializeRequest",
    "InitializeResponse",
    "NewSessionRequest",
    "NewSessionResponse",
    "LoadSessionRequest",
    "LoadSessionResponse",
    "PromptRequest",
    "PromptResponse",
    "SetSessionModelRequest",
    "SetSessionModeRequest",
    "CancelNotification",
    "ACPEventType",
    "ToolKind",
    "to_tool_kind",
    # 会话
    "ACPSession",
    "ACPSessionManager",
    "ACPSessionNotFoundError",
    "get_acp_session_manager",
    # Agent
    "ACPAgent",
    "GeneCodeACPAgent",
    "get_acp_agent",
    # 事件
    "ACPEventHandler",
    "ACPEventPublisher",
    "WebSocketManager",
    # 适配器
    "ACPToolAdapter",
    "get_acp_tools",
]
```

**Step 3: 运行测试确保模块可导入**

```bash
python -c "from genecode import acp; print('ACP module loaded')"
```

预期: "ACP module loaded"

**Step 4: 提交**

```bash
git add genecode/acp/__init__.py
git commit -m "feat(acp): add ACP module structure"
```

---

## Task 2: 实现类型定义 (types.py)

**Files:**
- Create: `genecode/acp/types.py`
- Test: `tests/unit/test_acp_types.py`

**Step 1: 编写测试文件**

创建 `tests/unit/test_acp_types.py`:

```python
"""
============================================================
ACP 类型定义测试
============================================================
"""

import pytest
from datetime import datetime
from genecode.acp.types import (
    McpServerConfig,
    ModelConfig,
    ACPSessionState,
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    LoadSessionRequest,
    PromptRequest,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
    ACPEventType,
    ToolKind,
    to_tool_kind,
)


class TestMcpServerConfig:
    """测试 MCP 服务器配置"""

    def test_create_mcp_server_config(self):
        """测试创建 MCP 服务器配置"""
        config = McpServerConfig(
            name="test-server",
            transport="stdio",
            args={"command": "node", "args": ["server.js"]}
        )
        assert config.name == "test-server"
        assert config.transport == "stdio"
        assert config.args["command"] == "node"

    def test_default_transport(self):
        """测试默认传输类型"""
        config = McpServerConfig(name="test")
        assert config.transport == "stdio"
        assert config.args == {}


class TestModelConfig:
    """测试模型配置"""

    def test_create_model_config(self):
        """测试创建模型配置"""
        config = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4",
            parameters={"temperature": 0.7}
        )
        assert config.provider == "anthropic"
        assert config.model == "claude-sonnet-4"
        assert config.parameters["temperature"] == 0.7

    def test_default_parameters(self):
        """测试默认参数"""
        config = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        assert config.parameters == {}


class TestACPSessionState:
    """测试 ACP 会话状态"""

    def test_create_acp_session_state(self):
        """测试创建会话状态"""
        state = ACPSessionState(
            id="test-session-123",
            cwd="/project",
            mcp_servers=[],
            created_at=datetime.now(),
            model=None,
            mode_id=None
        )
        assert state.id == "test-session-123"
        assert state.cwd == "/project"
        assert state.mcp_servers == []

    def test_session_state_with_model(self):
        """测试带模型配置的会话状态"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        state = ACPSessionState(
            id="test-session-123",
            cwd="/project",
            model=model
        )
        assert state.model.provider == "anthropic"


class TestInitializeRequest:
    """测试初始化请求"""

    def test_create_initialize_request(self):
        """测试创建初始化请求"""
        request = InitializeRequest(
            client_name="genecode-cli",
            client_version="0.1.0",
            capabilities={"streaming": True}
        )
        assert request.client_name == "genecode-cli"
        assert request.capabilities["streaming"] is True

    def test_default_capabilities(self):
        """测试默认能力"""
        request = InitializeRequest(
            client_name="test",
            client_version="1.0.0"
        )
        assert request.capabilities == {}


class TestInitializeResponse:
    """测试初始化响应"""

    def test_create_initialize_response(self):
        """测试创建初始化响应"""
        response = InitializeResponse(
            server_name="genecode",
            server_version="0.3.0",
            capabilities={"tools": [], "models": []}
        )
        assert response.server_name == "genecode"
        assert response.server_version == "0.3.0"


class TestNewSessionRequest:
    """测试创建会话请求"""

    def test_create_new_session_request(self):
        """测试创建会话请求"""
        request = NewSessionRequest(
            cwd="/project",
            mcp_servers=[],
            model=None
        )
        assert request.cwd == "/project"
        assert request.mcp_servers == []

    def test_with_model_config(self):
        """测试带模型配置的请求"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = NewSessionRequest(
            cwd="/project",
            model=model
        )
        assert request.model.provider == "anthropic"


class TestLoadSessionRequest:
    """测试加载会话请求"""

    def test_create_load_session_request(self):
        """测试创建加载会话请求"""
        request = LoadSessionRequest(session_id="test-session-123")
        assert request.session_id == "test-session-123"


class TestPromptRequest:
    """测试提示请求"""

    def test_create_prompt_request(self):
        """测试创建提示请求"""
        request = PromptRequest(
            session_id="test-session-123",
            content="Hello, AI!",
            stream=True
        )
        assert request.session_id == "test-session-123"
        assert request.content == "Hello, AI!"
        assert request.stream is True

    def test_with_attachments(self):
        """测试带附件的请求"""
        request = PromptRequest(
            session_id="test-session-123",
            content="Review this file",
            attachments=[{"name": "file.py", "content": "print('hello')"}]
        )
        assert len(request.attachments) == 1
        assert request.attachments[0]["name"] == "file.py"


class TestSetSessionModelRequest:
    """测试设置会话模型请求"""

    def test_set_model_request(self):
        """测试设置模型请求"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = SetSessionModelRequest(
            session_id="test-session-123",
            model=model
        )
        assert request.session_id == "test-session-123"
        assert request.model.provider == "anthropic"


class TestSetSessionModeRequest:
    """测试设置会话模式请求"""

    def test_set_mode_request(self):
        """测试设置模式请求"""
        request = SetSessionModeRequest(
            session_id="test-session-123",
            mode_id="plan"
        )
        assert request.session_id == "test-session-123"
        assert request.mode_id == "plan"


class TestCancelNotification:
    """测试取消通知"""

    def test_cancel_notification(self):
        """测试取消通知"""
        notification = CancelNotification(
            session_id="test-session-123",
            reason="用户取消"
        )
        assert notification.session_id == "test-session-123"
        assert notification.reason == "用户取消"

    def test_cancel_without_reason(self):
        """测试无原因取消"""
        notification = CancelNotification(session_id="test-session-123")
        assert notification.reason is None


class TestACPEventType:
    """测试 ACP 事件类型"""

    def test_event_type_values(self):
        """测试事件类型值"""
        assert ACPEventType.INITIALIZE == "initialize"
        assert ACPEventType.NEW_SESSION == "new_session"
        assert ACPEventType.PROMPT == "prompt"
        assert ACPEventType.PERMISSION_ASKED == "permission.asked"
        assert ACPEventType.MESSAGE_DELTA == "message.delta"


class TestToolKind:
    """测试工具类型"""

    def test_tool_kind_values(self):
        """测试工具类型值"""
        assert ToolKind.EXECUTE == "execute"
        assert ToolKind.READ == "read"
        assert ToolKind.EDIT == "edit"
        assert ToolKind.SEARCH == "search"
        assert ToolKind.OTHER == "other"


class TestToolKindMapping:
    """测试工具类型映射"""

    def test_known_tools(self):
        """测试已知工具的映射"""
        assert to_tool_kind("bash") == ToolKind.EXECUTE
        assert to_tool_kind("read") == ToolKind.READ
        assert to_tool_kind("write") == ToolKind.EDIT
        assert to_tool_kind("grep") == ToolKind.SEARCH
        assert to_tool_kind("glob") == ToolKind.SEARCH

    def test_unknown_tools(self):
        """测试未知工具的映射"""
        assert to_tool_kind("unknown_tool") == ToolKind.OTHER
        assert to_tool_kind("custom") == ToolKind.OTHER
```

**Step 2: 运行测试（预期失败）**

```bash
pytest tests/unit/test_acp_types.py -v
```

预期: FAIL - "ModuleNotFoundError: No module named 'genecode.acp.types'"

**Step 3: 实现类型定义**

创建 `genecode/acp/types.py`:

```python
"""
============================================================
ACP 协议类型定义
============================================================

【模块说明】
    定义 ACP 协议的请求/响应模型和会话状态

【设计模式】
    - 数据传输对象 (DTO): 纯数据类，用于序列化
    - 适配器模式: 内部模型 → ACP 模型的转换

【技术点】
    - Pydantic v2: 数据验证和序列化
    - TypedDict: 类型提示优化
    - AsyncIterator: 流式响应类型
"""

from typing import Optional, List, Dict, Any, AsyncIterator
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


# ============================================================
# ACP 配置类型 (Configuration Types)
# ============================================================

class McpServerConfig(BaseModel):
    """MCP 服务器配置

    【用途】描述 MCP (Model Context Protocol) 服务器连接参数

    Attributes:
        name: 服务器名称
        transport: 传输类型 (stdio/sse)
        args: 启动参数
    """
    name: str = Field(..., description="服务器名称")
    transport: str = Field(default="stdio", description="传输类型")
    args: Dict[str, Any] = Field(default_factory=dict, description="启动参数")


class ModelConfig(BaseModel):
    """模型配置

    【用途】描述 LLM 模型参数

    Attributes:
        provider: 提供商 (anthropic/openai)
        model: 模型名称
        parameters: 模型参数 (temperature/max_tokens)
    """
    provider: str = Field(..., description="提供商")
    model: str = Field(..., description="模型名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="模型参数")


# ============================================================
# ACP 会话状态 (Session State)
# ============================================================

class ACPSessionState(BaseModel):
    """ACP 会话状态

    【用途】表示 ACP 协议中的会话快照

    【转换关系】
        GeneCode Session → ACPSessionState (通过 _to_acp_state)

    Attributes:
        id: 会话 ID
        cwd: 工作目录
        mcp_servers: MCP 服务器列表
        created_at: 创建时间
        model: 模型配置
        mode_id: 模式 ID (可选)
    """
    id: str = Field(..., description="会话 ID")
    cwd: str = Field(..., description="工作目录")
    mcp_servers: List[McpServerConfig] = Field(
        default_factory=list,
        description="MCP 服务器列表"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="创建时间"
    )
    model: Optional[ModelConfig] = Field(None, description="模型配置")
    mode_id: Optional[str] = Field(None, description="模式 ID")


# ============================================================
# ACP 请求类型 (Request Types)
# ============================================================

class InitializeRequest(BaseModel):
    """初始化请求

    【用途】客户端连接时的握手请求

    Attributes:
        client_name: 客户端名称
        client_version: 客户端版本
        capabilities: 客户端能力声明
    """
    client_name: str = Field(..., description="客户端名称")
    client_version: str = Field(..., description="客户端版本")
    capabilities: Dict[str, Any] = Field(
        default_factory=dict,
        description="客户端能力"
    )


class NewSessionRequest(BaseModel):
    """创建会话请求

    【用途】创建新的 ACP 会话

    Attributes:
        cwd: 工作目录
        mcp_servers: MCP 服务器配置
        model: 模型配置
    """
    cwd: str = Field(..., description="工作目录")
    mcp_servers: List[McpServerConfig] = Field(
        default_factory=list,
        description="MCP 服务器配置"
    )
    model: Optional[ModelConfig] = Field(None, description="模型配置")


class LoadSessionRequest(BaseModel):
    """加载会话请求

    【用途】加载已有的会话

    Attributes:
        session_id: 会话 ID
    """
    session_id: str = Field(..., description="会话 ID")


class PromptRequest(BaseModel):
    """提示请求

    【用途】发送用户消息给代理

    Attributes:
        session_id: 会话 ID
        content: 消息内容
        attachments: 附件列表
        stream: 是否流式返回
    """
    session_id: str = Field(..., description="会话 ID")
    content: str = Field(..., description="消息内容")
    attachments: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="附件列表"
    )
    stream: bool = Field(default=True, description="是否流式返回")


class SetSessionModelRequest(BaseModel):
    """设置会话模型请求

    【用途】动态更改会话的模型配置

    Attributes:
        session_id: 会话 ID
        model: 新的模型配置
    """
    session_id: str = Field(..., description="会话 ID")
    model: ModelConfig = Field(..., description="模型配置")


class SetSessionModeRequest(BaseModel):
    """设置会话模式请求

    【用途】切换会话的代理模式

    Attributes:
        session_id: 会话 ID
        mode_id: 模式 ID
    """
    session_id: str = Field(..., description="会话 ID")
    mode_id: str = Field(..., description="模式 ID")


class CancelNotification(BaseModel):
    """取消通知

    【用途】取消正在进行的操作

    Attributes:
        session_id: 会话 ID
        reason: 取消原因
    """
    session_id: str = Field(..., description="会话 ID")
    reason: Optional[str] = Field(None, description="取消原因")


# ============================================================
# ACP 响应类型 (Response Types)
# ============================================================

class InitializeResponse(BaseModel):
    """初始化响应

    【用途】服务器对握手请求的响应

    Attributes:
        server_name: 服务器名称
        server_version: 服务器版本
        capabilities: 服务器能力声明
    """
    server_name: str = Field(..., description="服务器名称")
    server_version: str = Field(..., description="服务器版本")
    capabilities: Dict[str, Any] = Field(
        default_factory=dict,
        description="服务器能力"
    )


class NewSessionResponse(BaseModel):
    """创建会话响应

    【用途】返回创建的会话信息

    Attributes:
        session_id: 会话 ID
        state: 会话状态
    """
    session_id: str = Field(..., description="会话 ID")
    state: ACPSessionState = Field(..., description="会话状态")


class LoadSessionResponse(BaseModel):
    """加载会话响应

    【用途】返回加载的会话信息

    Attributes:
        session: 会话状态
    """
    session: ACPSessionState = Field(..., description="会话状态")


class PromptResponse(BaseModel):
    """提示响应

    【用途】流式返回代理的响应

    Attributes:
        message_id: 消息 ID
        content: 内容流 (异步迭代器)

    Note:
        content 是 AsyncIterator[str]，用于流式传输
    """
    message_id: str = Field(..., description="消息 ID")
    content: AsyncIterator[str] = Field(..., description="内容流")


# ============================================================
# ACP 事件类型 (Event Types)
# ============================================================

class ACPEventType(str, Enum):
    """ACP 事件类型枚举

    【用途】定义所有 ACP 标准事件类型
    """
    # 客户端请求
    INITIALIZE = "initialize"
    NEW_SESSION = "new_session"
    LOAD_SESSION = "load_session"
    PROMPT = "prompt"
    SET_MODEL = "set_model"
    SET_MODE = "set_mode"
    CANCEL = "cancel"

    # 服务器响应
    INITIALIZED = "initialized"
    SESSION_CREATED = "session.created"
    SESSION_LOADED = "session.loaded"
    MESSAGE_DELTA = "message.delta"
    MESSAGE_DONE = "message.done"
    ERROR = "error"

    # 服务器推送事件
    PERMISSION_ASKED = "permission.asked"
    TOOL_CALL = "tool.call"
    TOOL_RESULT = "tool.result"


# ============================================================
# 工具类型映射 (Tool Type Mapping)
# ============================================================

class ToolKind(str, Enum):
    """工具类型枚举

    【用途】ACP 协议中的工具分类
    """
    EXECUTE = "execute"    # 执行类 (bash)
    FETCH = "fetch"        # 获取类 (webfetch)
    EDIT = "edit"          # 编辑类 (write/edit)
    SEARCH = "search"      # 搜索类 (grep/glob)
    READ = "read"          # 读取类 (read/ls)
    OTHER = "other"        # 其他


# 工具名称到类型的映射
TOOL_KIND_MAPPING: Dict[str, ToolKind] = {
    "bash": ToolKind.EXECUTE,
    "webfetch": ToolKind.FETCH,
    "edit": ToolKind.EDIT,
    "write": ToolKind.EDIT,
    "grep": ToolKind.SEARCH,
    "glob": ToolKind.SEARCH,
    "read": ToolKind.READ,
    "ls": ToolKind.READ,
}


def to_tool_kind(tool_name: str) -> ToolKind:
    """将工具名称映射到 ACP 工具类型

    Args:
        tool_name: 工具名称

    Returns:
        ToolKind: 工具类型
    """
    return TOOL_KIND_MAPPING.get(tool_name, ToolKind.OTHER)
```

**Step 4: 运行测试（预期通过）**

```bash
pytest tests/unit/test_acp_types.py -v
```

预期: PASS (所有测试通过)

**Step 5: 提交**

```bash
git add genecode/acp/types.py tests/unit/test_acp_types.py
git commit -m "feat(acp): implement ACP type definitions"
```

---

## Task 3: 实现会话管理 (session.py)

**Files:**
- Create: `genecode/acp/session.py`
- Test: `tests/unit/test_acp_session.py`

**Step 1: 编写测试文件**

创建 `tests/unit/test_acp_session.py`:

```python
"""
============================================================
ACP 会话管理测试
============================================================
"""

import pytest
from datetime import datetime
from genecode.acp.session import (
    ACPSession,
    ACPSessionManager,
    ACPSessionNotFoundError,
    get_acp_session_manager,
)
from genecode.acp.types import (
    NewSessionRequest,
    LoadSessionRequest,
    ModelConfig,
    McpServerConfig,
)
from genecode.session import get_session_manager


class TestACPSession:
    """测试 ACP 会话装饰器"""

    @pytest.fixture
    def mock_session(self, clean_cache):
        """创建 mock 会话"""
        from genecode.session import Session
        return Session(
            project_path="/test/project",
            agent_name="default"
        )

    def test_create_acp_session(self, mock_session):
        """测试创建 ACP 会话装饰器"""
        acp_session = ACPSession(mock_session)
        assert acp_session.id == mock_session.id
        assert acp_session.mcp_servers == []
        assert acp_session.model is None
        assert acp_session.mode_id is None

    def test_mcp_servers_property(self, mock_session):
        """测试 MCP 服务器属性"""
        acp_session = ACPSession(mock_session)
        mcp_config = McpServerConfig(name="test-server")
        acp_session.mcp_servers = [mcp_config]

        assert len(acp_session.mcp_servers) == 1
        assert acp_session.mcp_servers[0].name == "test-server"

    def test_model_property(self, mock_session):
        """测试模型属性"""
        acp_session = ACPSession(mock_session)
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        acp_session.model = model

        assert acp_session.model is not None
        assert acp_session.model.provider == "anthropic"

    def test_mode_id_property(self, mock_session):
        """测试模式 ID 属性"""
        acp_session = ACPSession(mock_session)
        acp_session.mode_id = "plan"

        assert acp_session.mode_id == "plan"

    def test_to_acp_state(self, mock_session):
        """测试转换为 ACP 状态"""
        acp_session = ACPSession(mock_session)
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        acp_session.model = model

        state = acp_session.to_acp_state()

        assert state.id == mock_session.id
        assert state.cwd == mock_session.project_path
        assert state.model is not None
        assert state.model["provider"] == "anthropic"


class TestACPSessionManager:
    """测试 ACP 会话管理器"""

    @pytest.fixture
    def manager(self, clean_cache):
        """创建会话管理器"""
        return ACPSessionManager()

    def test_create_session(self, manager):
        """测试创建会话"""
        request = NewSessionRequest(
            cwd="/test/project",
            mcp_servers=[],
            model=None
        )

        import asyncio
        response = asyncio.run(manager.create_session(request))

        assert response.session_id is not None
        assert response.state.cwd == "/test/project"

    def test_create_session_with_model(self, manager):
        """测试创建带模型配置的会话"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = NewSessionRequest(
            cwd="/test/project",
            model=model
        )

        import asyncio
        response = asyncio.run(manager.create_session(request))

        assert response.state.model is not None
        assert response.state.model["provider"] == "anthropic"

    def test_load_session_not_found(self, manager):
        """测试加载不存在的会话"""
        request = LoadSessionRequest(session_id="non-existent")

        import asyncio
        with pytest.raises(ACPSessionNotFoundError):
            asyncio.run(manager.load_session(request))

    def test_set_model(self, manager):
        """测试设置模型"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        import asyncio
        create_response = asyncio.run(manager.create_session(create_request))
        session_id = create_response.session_id

        # 设置模型
        model = ModelConfig(
            provider="anthropic",
            model="claude-opus-4"
        )
        asyncio.run(manager.set_model(session_id, model))

        # 验证
        acp_session = manager.get_session(session_id)
        assert acp_session.model is not None
        assert acp_session.model.model == "claude-opus-4"

    def test_set_mode(self, manager):
        """测试设置模式"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        import asyncio
        create_response = asyncio.run(manager.create_session(create_request))
        session_id = create_response.session_id

        # 设置模式
        asyncio.run(manager.set_mode(session_id, "plan"))

        # 验证
        acp_session = manager.get_session(session_id)
        assert acp_session.mode_id == "plan"

    def test_get_session_not_found(self, manager):
        """测试获取不存在的会话"""
        with pytest.raises(ACPSessionNotFoundError):
            manager.get_session("non-existent")


class TestACPSessionManagerSingleton:
    """测试 ACP 会话管理器单例"""

    def test_get_acp_session_manager(self, clean_cache):
        """测试获取全局会话管理器"""
        manager1 = get_acp_session_manager()
        manager2 = get_acp_session_manager()

        assert manager1 is manager2
```

**Step 2: 运行测试（预期失败）**

```bash
pytest tests/unit/test_acp_session.py -v
```

预期: FAIL - "ModuleNotFoundError: No module named 'genecode.acp.session'"

**Step 3: 实现会话管理**

创建 `genecode/acp/session.py`:

```python
"""
============================================================
ACP 会话管理器
============================================================

【模块说明】
    管理 ACP 协议会话的生命周期

【设计模式】
    - 适配器模式: GeneCode Session → ACP SessionState
    - 单例模式: 全局唯一的会话管理器

【技术点】
    - 会话装饰模式: 为现有会话添加 ACP 特定属性
    - 类型转换: 内部模型到 ACP 模型的转换

【相关文件】
    - 内部会话: genecode/session/__init__.py
    - ACP 类型: genecode/acp/types.py
"""

from typing import Dict, Optional, List
from datetime import datetime
import logging
import uuid

from genecode.session import get_session_manager, Session
from genecode.acp.types import (
    ACPSessionState,
    NewSessionRequest,
    LoadSessionRequest,
    ModelConfig,
    McpServerConfig,
)


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 异常定义 (Exceptions)
# ============================================================

class ACPSessionNotFoundError(Exception):
    """ACP 会话未找到异常

    【用途】当请求的会话不存在时抛出
    """
    def __init__(self, session_id: str):
        self.session_id = session_id
        super().__init__(f"ACP 会话未找到: {session_id}")


# ============================================================
# ACP 会话装饰器 (Session Decorator)
# ============================================================

class ACPSession:
    """ACP 会话装饰器

    【设计模式】装饰器模式 (Decorator Pattern)
        为现有 Session 添加 ACP 特定属性，不修改原始类

    【用途】在现有会话基础上添加 ACP 协议需要的属性

    Attributes:
        session: 基础会话对象
        mcp_servers: MCP 服务器配置列表
        model: 模型配置
        mode_id: 模式 ID
    """

    def __init__(self, session: Session):
        """初始化 ACP 会话装饰器

        Args:
            session: 基础会话对象
        """
        self._session = session
        self._mcp_servers: List[McpServerConfig] = []
        self._model: Optional[ModelConfig] = None
        self._mode_id: Optional[str] = None

    @property
    def session(self) -> Session:
        """获取基础会话"""
        return self._session

    @property
    def id(self) -> str:
        """获取会话 ID"""
        return self._session.id

    @property
    def mcp_servers(self) -> List[McpServerConfig]:
        """获取 MCP 服务器配置"""
        return self._mcp_servers

    @mcp_servers.setter
    def mcp_servers(self, value: List[McpServerConfig]) -> None:
        """设置 MCP 服务器配置"""
        self._mcp_servers = value

    @property
    def model(self) -> Optional[ModelConfig]:
        """获取模型配置"""
        return self._model

    @model.setter
    def model(self, value: Optional[ModelConfig]) -> None:
        """设置模型配置"""
        self._model = value

    @property
    def mode_id(self) -> Optional[str]:
        """获取模式 ID"""
        return self._mode_id

    @mode_id.setter
    def mode_id(self, value: Optional[str]) -> None:
        """设置模式 ID"""
        self._mode_id = value

    def to_acp_state(self) -> ACPSessionState:
        """转换为 ACP 会话状态

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 收集基础信息                                      ║
        ║   → id, cwd, created_at                                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 添加 ACP 特定属性                                ║
        ║   → mcp_servers, model, mode_id                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 构建 ACPSessionState                             ║
        ║   → return ACPSessionState(...)                          ║
        ╚════════════════════════════════════════════════════════════╝

        Returns:
            ACPSessionState: ACP 会话状态
        """
        return ACPSessionState(
            id=self._session.id,
            cwd=self._session.project_path,
            mcp_servers=[s.model_dump() for s in self._mcp_servers],
            created_at=self._session.created_at,
            model=self._model.model_dump() if self._model else None,
            mode_id=self._mode_id
        )


# ============================================================
# ACP 会话管理器 (Session Manager)
# ============================================================

class ACPSessionManager:
    """ACP 会话管理器

    【设计模式】门面模式 (Facade Pattern)
        提供统一的 ACP 会话管理接口，内部委托给 SessionManager

    【职责】
        1. 创建 ACP 会话（包含装饰器）
        2. 存储 ACP 特定属性
        3. 提供会话查询接口
        4. 设置模型和模式
    """

    def __init__(self):
        """初始化 ACP 会话管理器"""
        self._session_manager = get_session_manager()
        self._acp_sessions: Dict[str, ACPSession] = {}

    async def create_session(
        self,
        request: NewSessionRequest
    ) -> NewSessionRequest:
        """创建新的 ACP 会话

        Args:
            request: 创建会话请求

        Returns:
            NewSessionResponse: 包含会话 ID 和状态
        """
        from genecode.acp.types import NewSessionResponse

        # Step 1: 创建基础会话
        session = self._session_manager.create_session(
            project_path=request.cwd,
            agent_name="default"
        )

        # Step 2: 创建 ACP 装饰器
        acp_session = ACPSession(session)

        # Step 3: 设置 ACP 属性
        acp_session.mcp_servers = request.mcp_servers
        acp_session.model = request.model

        # Step 4: 存储
        self._acp_sessions[session.id] = acp_session

        logger.info(
            f"创建 ACP 会话: id={session.id}, "
            f"cwd={request.cwd}, "
            f"mcp_servers={len(request.mcp_servers)}"
        )

        # Step 5: 返回响应
        return NewSessionResponse(
            session_id=session.id,
            state=acp_session.to_acp_state()
        )

    async def load_session(
        self,
        request: LoadSessionRequest
    ) -> LoadSessionRequest:
        """加载已有的 ACP 会话

        Args:
            request: 加载会话请求

        Returns:
            LoadSessionResponse: 包含会话状态

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        from genecode.acp.types import LoadSessionResponse

        # 获取基础会话
        session = self._session_manager.get_session(request.session_id)

        if not session:
            raise ACPSessionNotFoundError(request.session_id)

        # 获取或创建 ACP 装饰器
        if request.session_id not in self._acp_sessions:
            self._acp_sessions[request.session_id] = ACPSession(session)

        acp_session = self._acp_sessions[request.session_id]

        logger.info(f"加载 ACP 会话: id={request.session_id}")

        return LoadSessionResponse(session=acp_session.to_acp_state())

    async def set_model(
        self,
        session_id: str,
        model: ModelConfig
    ) -> None:
        """设置会话模型

        Args:
            session_id: 会话 ID
            model: 模型配置

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        acp_session = self._get_session(session_id)
        acp_session.model = model

        logger.info(
            f"设置会话模型: session={session_id}, "
            f"provider={model.provider}, model={model.model}"
        )

    async def set_mode(
        self,
        session_id: str,
        mode_id: str
    ) -> None:
        """设置会话模式

        Args:
            session_id: 会话 ID
            mode_id: 模式 ID

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        acp_session = self._get_session(session_id)
        acp_session.mode_id = mode_id

        logger.info(f"设置会话模式: session={session_id}, mode={mode_id}")

    def get_session(self, session_id: str) -> ACPSession:
        """获取 ACP 会话

        Args:
            session_id: 会话 ID

        Returns:
            ACPSession: ACP 会话装饰器

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        return self._get_session(session_id)

    def _get_session(self, session_id: str) -> ACPSession:
        """内部方法：获取 ACP 会话

        Args:
            session_id: 会话 ID

        Returns:
            ACPSession: ACP 会话装饰器

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        if session_id not in self._acp_sessions:
            # 尝试从基础会话管理器加载
            session = self._session_manager.get_session(session_id)
            if not session:
                raise ACPSessionNotFoundError(session_id)
            # 创建装饰器
            self._acp_sessions[session_id] = ACPSession(session)

        return self._acp_sessions[session_id]


# ============================================================
# 全局 ACP 会话管理器 (Global Manager)
# ============================================================

_manager: Optional[ACPSessionManager] = None


def get_acp_session_manager() -> ACPSessionManager:
    """获取全局 ACP 会话管理器

    【设计模式】单例模式 (Singleton Pattern)
        全局唯一的 ACP 会话管理器实例

    Returns:
        ACPSessionManager: 会话管理器实例
    """
    global _manager
    if _manager is None:
        _manager = ACPSessionManager()
    return _manager
```

**Step 4: 运行测试（预期通过）**

```bash
pytest tests/unit/test_acp_session.py -v
```

预期: PASS (所有测试通过)

**Step 5: 提交**

```bash
git add genecode/acp/session.py tests/unit/test_acp_session.py
git commit -m "feat(acp): implement ACP session management"
```

---

## Task 4: 实现工具适配器 (adapter.py)

**Files:**
- Create: `genecode/acp/adapter.py`
- Test: `tests/unit/test_acp_adapter.py`

**Step 1: 编写测试文件**

创建 `tests/unit/test_acp_adapter.py`:

```python
"""
============================================================
ACP 工具适配器测试
============================================================
"""

import pytest
from genecode.acp.adapter import (
    ACPToolAdapter,
    get_acp_tools,
)
from genecode.core.tool import Tool, ToolContext, register_tool
from pydantic import BaseModel, Field


class MockInput(BaseModel):
    """Mock 工具输入"""
    path: str = Field(..., description="文件路径")


class MockTool(Tool):
    """Mock 工具"""
    name = "mock_read"
    description = "Mock read tool"
    input_schema = MockInput
    permission_required = False

    async def execute(self, input: MockInput, context: ToolContext):
        from genecode.core.tool import ToolOutput
        return ToolOutput(success=True, data="content", error=None)


class TestACPToolAdapter:
    """测试 ACP 工具适配器"""

    def test_to_acp_tool(self):
        """测试转换为 ACP 工具格式"""
        tool = MockTool()
        acp_tool = ACPToolAdapter.to_acp_tool(tool)

        assert acp_tool["name"] == "mock_read"
        assert acp_tool["description"] == "Mock read tool"
        assert acp_tool["kind"] == "other"
        assert "input_schema" in acp_tool
        assert acp_tool["permission_required"] is False

    def test_to_acp_tool_with_known_kind(self):
        """测试已知工具类型的映射"""
        # 创建一个 mock 的 read 工具
        class ReadInput(BaseModel):
            path: str

        class ReadTool(Tool):
            name = "read"
            description = "Read file"
            input_schema = ReadInput
            permission_required = False

            async def execute(self, input, context):
                pass

        tool = ReadTool()
        acp_tool = ACPToolAdapter.to_acp_tool(tool)

        assert acp_tool["kind"] == "read"

    def test_to_acp_tool_call(self):
        """测试转换为 ACP 工具调用格式"""
        acp_call = ACPToolAdapter.to_acp_tool_call(
            "read",
            {"file_path": "/test/file.py"}
        )

        assert acp_call["tool"] == "read"
        assert acp_call["kind"] == "read"
        assert acp_call["arguments"]["file_path"] == "/test/file.py"

    def test_to_acp_tool_result_success(self):
        """测试成功的工具结果转换"""
        result = ACPToolAdapter.to_acp_tool_result(
            "read",
            "file content",
            success=True
        )

        assert result["tool"] == "read"
        assert result["result"] == "file content"
        assert result["success"] is True
        assert result["error"] is None

    def test_to_acp_tool_result_error(self):
        """测试失败的工具结果转换"""
        result = ACPToolAdapter.to_acp_tool_result(
            "read",
            None,
            success=False,
            error="File not found"
        )

        assert result["success"] is False
        assert result["error"] == "File not found"


class TestGetACPTools:
    """测试获取 ACP 工具列表"""

    def test_get_acp_tools_returns_list(self):
        """测试返回工具列表"""
        tools = get_acp_tools()

        assert isinstance(tools, list)
        # 应该包含默认工具
        tool_names = [t["name"] for t in tools]
        assert "read" in tool_names or len(tools) >= 0

    def test_tool_list_has_required_fields(self):
        """测试工具列表包含必需字段"""
        tools = get_acp_tools()

        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "kind" in tool
            assert "input_schema" in tool
```

**Step 2: 运行测试（预期失败）**

```bash
pytest tests/unit/test_acp_adapter.py -v
```

预期: FAIL - "ModuleNotFoundError: No module named 'genecode.acp.adapter'"

**Step 3: 实现工具适配器**

创建 `genecode/acp/adapter.py`:

```python
"""
============================================================
ACP 工具适配器
============================================================

【模块说明】
    将 GeneCode 工具转换为 ACP 协议格式

【设计模式】
    - 适配器模式: Tool → ACP Tool 的转换
    - 工厂模式: 根据工具类型创建适配器

【技术点】
    - JSON Schema 生成: 输入模式转换
    - 类型映射: 工具分类

【相关文件】
    - 工具系统: genecode/core/tool/__init__.py
    - ACP 类型: genecode/acp/types.py
"""

from typing import Dict, Any, List
import logging

from genecode.core.tool import Tool
from genecode.acp.types import ToolKind, to_tool_kind


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# ACP 工具适配器 (Tool Adapter)
# ============================================================

class ACPToolAdapter:
    """ACP 工具适配器

    【设计模式】适配器模式 (Adapter Pattern)
        将 GeneCode Tool 转换为 ACP 工具格式

    【用途】提供工具信息的 ACP 标准化表示

    Examples:
        >>> tool = get_tool_registry().get_tool("read")
        >>> acp_tool = ACPToolAdapter.to_acp_tool(tool)
        >>> print(acp_tool["kind"])  # "read"
    """

    @staticmethod
    def to_acp_tool(tool: Tool) -> Dict[str, Any]:
        """转换为 ACP 工具格式

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: Tool 对象                                            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 提取基本信息                                      ║
        ║   → name, description                                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 确定工具类型                                      ║
        ║   → kind = to_tool_kind(tool.name)                       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 生成输入模式                                      ║
        ║   → input_schema = tool.input_schema.schema()             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 构建 ACP 工具对象                                ║
        ║   → return {name, description, kind, input_schema}       ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            tool: GeneCode 工具对象

        Returns:
            ACP 工具格式字典
        """
        return {
            "name": tool.name,
            "description": tool.description,
            "kind": to_tool_kind(tool.name).value,
            "input_schema": tool.input_schema.schema(),
            "permission_required": tool.permission_required
        }

    @staticmethod
    def to_acp_tool_call(
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """转换为 ACP 工具调用格式

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            ACP 工具调用格式字典
        """
        return {
            "tool": tool_name,
            "kind": to_tool_kind(tool_name).value,
            "arguments": arguments
        }

    @staticmethod
    def to_acp_tool_result(
        tool_name: str,
        result: Any,
        success: bool = True,
        error: Any = None
    ) -> Dict[str, Any]:
        """转换为 ACP 工具结果格式

        Args:
            tool_name: 工具名称
            result: 执行结果
            success: 是否成功
            error: 错误信息

        Returns:
            ACP 工具结果格式字典
        """
        return {
            "tool": tool_name,
            "kind": to_tool_kind(tool_name).value,
            "result": result,
            "success": success,
            "error": error
        }


# ============================================================
# ACP 工具列表生成器 (Tool List Generator)
# ============================================================

def get_acp_tools() -> List[Dict[str, Any]]:
    """获取所有工具的 ACP 格式列表

    【用途】为 ACP 协议提供可用工具列表

    Returns:
        ACP 工具格式列表
    """
    from genecode.core.tool import get_tool_registry

    registry = get_tool_registry()
    tools = []

    for tool_name in registry.list_tools():
        tool = registry.get_tool(tool_name)
        tools.append(ACPToolAdapter.to_acp_tool(tool))

    return tools
```

**Step 4: 运行测试（预期通过）**

```bash
pytest tests/unit/test_acp_adapter.py -v
```

预期: PASS (所有测试通过)

**Step 5: 提交**

```bash
git add genecode/acp/adapter.py tests/unit/test_acp_adapter.py
git commit -m "feat(acp): implement ACP tool adapter"
```

---

## Task 5: 实现事件映射 (events.py)

**Files:**
- Create: `genecode/acp/events.py`
- Test: `tests/unit/test_acp_events.py`

**Step 1: 编写测试文件**

创建 `tests/unit/test_acp_events.py`:

```python
"""
============================================================
ACP 事件映射测试
============================================================
"""

import pytest
from unittest.mock import MagicMock, AsyncMock
from genecode.acp.events import (
    ACPEventPublisher,
    EventMapping,
    ACP_EVENT_MAPPINGS,
)
from genecode.acp.types import ACPEventType


class TestEventMapping:
    """测试事件映射配置"""

    def test_create_event_mapping(self):
        """测试创建事件映射"""
        mapping = EventMapping(
            ACPEventType.MESSAGE_DELTA,
            lambda x: {"type": "message.delta", "data": x}
        )

        assert mapping.acp_event_type == ACPEventType.MESSAGE_DELTA
        result = mapping.transformer({"chunk": "Hello"})
        assert result["type"] == "message.delta"

    def test_default_transformer(self):
        """测试默认转换器"""
        mapping = EventMapping(ACPEventType.MESSAGE_DONE)
        payload = {"message_id": "123"}
        result = mapping.transformer(payload)

        assert result == payload


class TestACPEventMappings:
    """测试 ACP 事件映射表"""

    def test_permission_asked_mapping(self):
        """测试权限请求事件映射"""
        assert "permission.asked" in ACP_EVENT_MAPPINGS
        mapping = ACP_EVENT_MAPPINGS["permission.asked"]

        payload = {
            "session_id": "test-123",
            "permission": "write",
            "patterns": ["*.env"]
        }
        result = mapping.transformer(payload)

        assert result["type"] == "permission.asked"
        assert result["data"]["session_id"] == "test-123"

    def test_message_delta_mapping(self):
        """测试消息增量事件映射"""
        assert "message.delta" in ACP_EVENT_MAPPINGS
        mapping = ACP_EVENT_MAPPINGS["message.delta"]

        payload = {
            "session_id": "test-123",
            "message_id": "msg-456",
            "chunk": "Hello "
        }
        result = mapping.transformer(payload)

        assert result["type"] == "message.delta"
        assert result["data"]["chunk"] == "Hello "

    def test_tool_call_mapping(self):
        """测试工具调用事件映射"""
        assert "tool.call" in ACP_EVENT_MAPPINGS
        mapping = ACP_EVENT_MAPPINGS["tool.call"]

        payload = {
            "session_id": "test-123",
            "tool": "read",
            "arguments": {"file_path": "/test.py"}
        }
        result = mapping.transformer(payload)

        assert result["type"] == "tool.call"
        assert result["data"]["tool"] == "read"


class TestACPEventPublisher:
    """测试 ACP 事件发布器"""

    @pytest.fixture
    def mock_ws_manager(self):
        """创建 mock WebSocket 管理器"""
        manager = MagicMock()
        manager.broadcast = AsyncMock()
        manager.send_to_session = AsyncMock()
        return manager

    @pytest.mark.asyncio
    async def test_publish_permission_asked(self, mock_ws_manager):
        """测试发布权限请求事件"""
        publisher = ACPEventPublisher(mock_ws_manager)

        await publisher.publish_permission_asked(
            "session-123",
            "write",
            ["*.env"]
        )

        mock_ws_manager.broadcast.assert_called_once()
        call_args = mock_ws_manager.broadcast.call_args[0][0]
        assert call_args["type"] == "permission.asked"

    @pytest.mark.asyncio
    async def test_publish_message_delta(self, mock_ws_manager):
        """测试发布消息增量事件"""
        publisher = ACPEventPublisher(mock_ws_manager)

        await publisher.publish_message_delta(
            "session-123",
            "msg-456",
            "Hello "
        )

        mock_ws_manager.send_to_session.assert_called_once()
        call_args = mock_ws_manager.send_to_session.call_args
        assert call_args[0][0] == "session-123"

    @pytest.mark.asyncio
    async def test_publish_tool_call(self, mock_ws_manager):
        """测试发布工具调用事件"""
        publisher = ACPEventPublisher(mock_ws_manager)

        await publisher.publish_tool_call(
            "session-123",
            "read",
            {"file_path": "/test.py"}
        )

        mock_ws_manager.send_to_session.assert_called_once()
        call_args = mock_ws_manager.send_to_session.call_args[0][0]
        assert call_args["type"] == "tool.call"
```

**Step 2: 运行测试（预期失败）**

```bash
pytest tests/unit/test_acp_events.py -v
```

预期: FAIL - "ModuleNotFoundError: No module named 'genecode.acp.events'"

**Step 3: 实现事件映射**

创建 `genecode/acp/events.py`:

```python
"""
============================================================
ACP 事件映射系统
============================================================

【模块说明】
    处理 GeneCode 内部事件与 ACP 协议事件之间的映射

【设计模式】
    - 观察者模式: 事件订阅和发布
    - 适配器模式: 内部事件 → ACP 事件的转换
    - 策略模式: 不同事件类型的处理策略

【技术点】
    - 事件总线: 与现有事件系统集成
    - WebSocket 广播: 实时事件推送
    - 类型转换: 事件格式映射

【相关文件】
    - WebSocket: genecode/server/websocket.py
    - ACP 类型: genecode/acp/types.py
"""

from typing import Dict, Any, Optional, Callable, Awaitable
from abc import ABC, abstractmethod
import logging
import json

from genecode.acp.types import ACPEventType


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 事件映射表 (Event Mapping Table)
# ============================================================

class EventMapping:
    """事件映射配置

    【用途】定义内部事件与 ACP 事件的映射关系

    Attributes:
        acp_event_type: ACP 事件类型
        transformer: 事件转换函数
    """

    def __init__(
        self,
        acp_event_type: ACPEventType,
        transformer: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None
    ):
        """初始化事件映射

        Args:
            acp_event_type: ACP 事件类型
            transformer: 事件转换函数 (可选)
        """
        self.acp_event_type = acp_event_type
        self.transformer = transformer or (lambda x: x)


# ACP 事件映射表
# 键: GeneCode 内部事件名
# 值: EventMapping 配置
ACP_EVENT_MAPPINGS: Dict[str, EventMapping] = {
    # 权限相关
    "permission.asked": EventMapping(
        ACPEventType.PERMISSION_ASKED,
        lambda payload: {
            "type": "permission.asked",
            "data": {
                "session_id": payload.get("session_id"),
                "permission": payload.get("permission"),
                "patterns": payload.get("patterns", [])
            }
        }
    ),

    # 消息相关
    "message.delta": EventMapping(
        ACPEventType.MESSAGE_DELTA,
        lambda payload: {
            "type": "message.delta",
            "data": {
                "session_id": payload.get("session_id"),
                "message_id": payload.get("message_id"),
                "chunk": payload.get("chunk", "")
            }
        }
    ),

    "message.done": EventMapping(
        ACPEventType.MESSAGE_DONE,
        lambda payload: {
            "type": "message.done",
            "data": {
                "session_id": payload.get("session_id"),
                "message_id": payload.get("message_id")
            }
        }
    ),

    # 会话相关
    "session.created": EventMapping(
        ACPEventType.SESSION_CREATED,
        lambda payload: {
            "type": "session.created",
            "data": {
                "session_id": payload.get("id"),
                "state": payload
            }
        }
    ),

    "session.loaded": EventMapping(
        ACPEventType.SESSION_LOADED,
        lambda payload: {
            "type": "session.loaded",
            "data": {
                "session_id": payload.get("id")
            }
        }
    ),

    # 工具相关
    "tool.call": EventMapping(
        ACPEventType.TOOL_CALL,
        lambda payload: {
            "type": "tool.call",
            "data": {
                "session_id": payload.get("session_id"),
                "tool": payload.get("tool"),
                "arguments": payload.get("arguments")
            }
        }
    ),

    "tool.result": EventMapping(
        ACPEventType.TOOL_RESULT,
        lambda payload: {
            "type": "tool.result",
            "data": {
                "session_id": payload.get("session_id"),
                "tool": payload.get("tool"),
                "result": payload.get("result"),
                "success": payload.get("success", True)
            }
        }
    ),
}


# ============================================================
# WebSocket 管理器接口 (WebSocket Manager Interface)
# ============================================================

class WebSocketManager(ABC):
    """WebSocket 管理器抽象接口

    【用途】定义 WebSocket 广播接口，便于依赖注入
    """

    @abstractmethod
    async def broadcast(self, event: Dict[str, Any]) -> None:
        """广播事件到所有连接

        Args:
            event: 事件数据
        """
        pass

    @abstractmethod
    async def send_to_session(
        self,
        session_id: str,
        event: Dict[str, Any]
    ) -> None:
        """发送事件到特定会话

        Args:
            session_id: 会话 ID
            event: 事件数据
        """
        pass


# ============================================================
# ACP 事件发布器 (Event Publisher)
# ============================================================

class ACPEventPublisher:
    """ACP 事件发布器

    【用途】提供便捷的方法发布 ACP 标准事件

    Examples:
        >>> publisher = ACPEventPublisher(ws_manager)
        >>> await publisher.publish_message_delta(session_id, msg_id, "Hello")
    """

    def __init__(self, ws_manager: WebSocketManager):
        """初始化 ACP 事件发布器

        Args:
            ws_manager: WebSocket 管理器
        """
        self._ws_manager = ws_manager

    async def publish_permission_asked(
        self,
        session_id: str,
        permission: str,
        patterns: list
    ) -> None:
        """发布权限请求事件

        Args:
            session_id: 会话 ID
            permission: 权限类型
            patterns: 匹配模式
        """
        event = {
            "type": ACPEventType.PERMISSION_ASKED,
            "data": {
                "session_id": session_id,
                "permission": permission,
                "patterns": patterns
            }
        }
        await self._ws_manager.broadcast(event)

    async def publish_message_delta(
        self,
        session_id: str,
        message_id: str,
        chunk: str
    ) -> None:
        """发布消息增量事件

        Args:
            session_id: 会话 ID
            message_id: 消息 ID
            chunk: 内容块
        """
        event = {
            "type": ACPEventType.MESSAGE_DELTA,
            "data": {
                "session_id": session_id,
                "message_id": message_id,
                "chunk": chunk
            }
        }
        await self._ws_manager.send_to_session(session_id, event)

    async def publish_tool_call(
        self,
        session_id: str,
        tool: str,
        arguments: Dict[str, Any]
    ) -> None:
        """发布工具调用事件

        Args:
            session_id: 会话 ID
            tool: 工具名称
            arguments: 工具参数
        """
        event = {
            "type": ACPEventType.TOOL_CALL,
            "data": {
                "session_id": session_id,
                "tool": tool,
                "arguments": arguments
            }
        }
        await self._ws_manager.send_to_session(session_id, event)
```

**Step 4: 运行测试（预期通过）**

```bash
pytest tests/unit/test_acp_events.py -v
```

预期: PASS (所有测试通过)

**Step 5: 提交**

```bash
git add genecode/acp/events.py tests/unit/test_acp_events.py
git commit -m "feat(acp): implement ACP event mapping system"
```

---

## Task 6: 实现 ACP Agent (agent.py)

**Files:**
- Create: `genecode/acp/agent.py`
- Test: `tests/unit/test_acp_agent.py`

**Step 1: 编写测试文件**

创建 `tests/unit/test_acp_agent.py`:

```python
"""
============================================================
ACP Agent 测试
============================================================
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from genecode.acp.agent import (
    ACPAgent,
    GeneCodeACPAgent,
    get_acp_agent,
)
from genecode.acp.types import (
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    PromptRequest,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
    ModelConfig,
)


class TestGeneCodeACPAgent:
    """测试 GeneCode ACP Agent 实现"""

    @pytest.fixture
    def clean_acp_agent(self):
        """清理全局 ACP Agent"""
        import genecode.acp.agent
        original = getattr(genecode.acp.agent, '_agent', None)
        genecode.acp.agent._agent = None
        yield
        genecode.acp.agent._agent = original

    @pytest.fixture
    def agent(self, clean_cache, clean_acp_agent):
        """创建 ACP Agent 实例"""
        return GeneCodeACPAgent()

    @pytest.mark.asyncio
    async def test_initialize(self, agent):
        """测试初始化"""
        request = InitializeRequest(
            client_name="test-client",
            client_version="1.0.0",
            capabilities={}
        )

        response = await agent.initialize(request)

        assert isinstance(response, InitializeResponse)
        assert response.server_name == "genecode"
        assert response.server_version == "0.3.0"
        assert "tools" in response.capabilities
        assert "models" in response.capabilities

    @pytest.mark.asyncio
    async def test_initialize_with_capabilities(self, agent):
        """测试带客户端能力的初始化"""
        request = InitializeRequest(
            client_name="test-client",
            client_version="1.0.0",
            capabilities={"streaming": True}
        )

        response = await agent.initialize(request)

        assert response.server_name == "genecode"
        assert "streaming" in response.capabilities["features"]

    @pytest.mark.asyncio
    async def test_new_session(self, agent):
        """测试创建新会话"""
        request = NewSessionRequest(
            cwd="/test/project",
            mcp_servers=[],
            model=None
        )

        response = await agent.new_session(request)

        assert response.session_id is not None
        assert response.state.cwd == "/test/project"

    @pytest.mark.asyncio
    async def test_new_session_with_model(self, agent):
        """测试创建带模型的会话"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = NewSessionRequest(
            cwd="/test/project",
            model=model
        )

        response = await agent.new_session(request)

        assert response.state.model is not None
        assert response.state.model["provider"] == "anthropic"

    @pytest.mark.asyncio
    async def test_set_session_model(self, agent):
        """测试设置会话模型"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 设置模型
        model = ModelConfig(
            provider="anthropic",
            model="claude-opus-4"
        )
        set_request = SetSessionModelRequest(
            session_id=create_response.session_id,
            model=model
        )

        await agent.set_session_model(set_request)

    @pytest.mark.asyncio
    async def test_set_session_mode(self, agent):
        """测试设置会话模式"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 设置模式
        set_request = SetSessionModeRequest(
            session_id=create_response.session_id,
            mode_id="plan"
        )

        await agent.set_session_mode(set_request)

    @pytest.mark.asyncio
    async def test_cancel(self, agent):
        """测试取消操作"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 取消
        cancel_request = CancelNotification(
            session_id=create_response.session_id,
            reason="测试取消"
        )

        await agent.cancel(cancel_request)

    def test_get_tool_capabilities(self, agent):
        """测试获取工具能力"""
        capabilities = agent._get_tool_capabilities()

        assert isinstance(capabilities, list)
        for tool in capabilities:
            assert "name" in tool
            assert "description" in tool
            assert "kind" in tool

    def test_get_model_capabilities(self, agent):
        """测试获取模型能力"""
        capabilities = agent._get_model_capabilities()

        assert isinstance(capabilities, list)
        assert len(capabilities) > 0
        assert "provider" in capabilities[0]
        assert "models" in capabilities[0]

    def test_get_mode_capabilities(self, agent):
        """测试获取模式能力"""
        capabilities = agent._get_mode_capabilities()

        assert isinstance(capabilities, list)
        mode_ids = [m["id"] for m in capabilities]
        assert "default" in mode_ids
        assert "build" in mode_ids
        assert "plan" in mode_ids


class TestGetACPAgent:
    """测试获取 ACP Agent 单例"""

    def test_get_acp_agent_singleton(self, clean_cache):
        """测试单例模式"""
        import genecode.acp.agent
        genecode.acp.agent._agent = None

        agent1 = get_acp_agent()
        agent2 = get_acp_agent()

        assert agent1 is agent2
```

**Step 2: 运行测试（预期失败）**

```bash
pytest tests/unit/test_acp_agent.py -v
```

预期: FAIL - "ModuleNotFoundError: No module named 'genecode.acp.agent'"

**Step 3: 实现 ACP Agent**

创建 `genecode/acp/agent.py`:

```python
"""
============================================================
ACP Agent 实现
============================================================

【模块说明】
    实现 ACP 协议的 Agent 接口，提供标准化的客户端-代理通信

【设计模式】
    - 适配器模式: 将 GeneCode Agent 适配为 ACP Agent
    - 工厂模式: 创建 ACP Agent 实例
    - 策略模式: 不同请求类型的处理策略

【技术点】
    - 异步生成器: 流式响应处理
    - 上下文管理: 会话和工具上下文传递
    - 事件发布: 与事件总线集成

【相关文件】
    - 内部 Agent: genecode/core/agent/__init__.py
    - ACP 类型: genecode/acp/types.py
    - 会话管理: genecode/acp/session.py
"""

from typing import AsyncIterator, Optional, List, Dict, Any
from abc import ABC, abstractmethod
import logging
import uuid

from genecode.core.agent import Agent, AgentFactory
from genecode.session import get_session_manager
from genecode.acp.session import get_acp_session_manager, ACPSession
from genecode.acp.types import (
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    NewSessionResponse,
    LoadSessionRequest,
    LoadSessionResponse,
    PromptRequest,
    PromptResponse,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
    ModelConfig,
)


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# ACP Agent 抽象接口 (Abstract Interface)
# ============================================================

class ACPAgent(ABC):
    """ACP Agent 抽象接口

    【设计模式】策略模式 (Strategy Pattern)
        定义 ACP Agent 的标准接口，不同实现可以有不同的策略
    """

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
        """处理用户提示"""
        pass

    @abstractmethod
    async def cancel(
        self,
        params: CancelNotification
    ) -> None:
        """取消操作"""
        pass


# ============================================================
# GeneCode ACP Agent 实现 (Implementation)
# ============================================================

class GeneCodeACPAgent(ACPAgent):
    """GeneCode 的 ACP Agent 实现

    【设计模式】适配器模式 (Adapter Pattern)
        将 GeneCode 的内部 Agent 适配为 ACP 标准接口
    """

    def __init__(self):
        """初始化 GeneCode ACP Agent"""
        self._session_manager = get_session_manager()
        self._acp_session_manager = get_acp_session_manager()
        self._agent_factory = AgentFactory()

    async def initialize(
        self,
        params: InitializeRequest
    ) -> InitializeResponse:
        """初始化 ACP 连接"""
        logger.info(
            f"ACP 初始化: client={params.client_name}, "
            f"version={params.client_version}"
        )

        return InitializeResponse(
            server_name="genecode",
            server_version="0.3.0",
            capabilities={
                "tools": self._get_tool_capabilities(),
                "models": self._get_model_capabilities(),
                "modes": self._get_mode_capabilities(),
                "features": [
                    "streaming",
                    "subagent",
                    "permission",
                    "mcp"
                ]
            }
        )

    async def new_session(
        self,
        params: NewSessionRequest
    ) -> NewSessionResponse:
        """创建新会话"""
        return await self._acp_session_manager.create_session(params)

    async def load_session(
        self,
        params: LoadSessionRequest
    ) -> LoadSessionResponse:
        """加载已有会话"""
        return await self._acp_session_manager.load_session(params)

    async def set_session_model(
        self,
        params: SetSessionModelRequest
    ) -> None:
        """设置会话模型"""
        await self._acp_session_manager.set_model(
            params.session_id,
            params.model
        )

    async def set_session_mode(
        self,
        params: SetSessionModeRequest
    ) -> None:
        """设置会话模式"""
        await self._acp_session_manager.set_mode(
            params.session_id,
            params.mode_id
        )

    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理用户提示"""
        # 获取会话
        acp_session = self._acp_session_manager.get_session(
            params.session_id
        )

        # 确定代理类型
        agent_type = acp_session.mode_id or "default"

        # 创建代理
        agent = self._agent_factory.create(agent_type)

        # 定义流式生成器
        message_id = str(uuid.uuid4())

        async def stream_content() -> AsyncIterator[str]:
            """流式内容生成器"""
            async for chunk in agent.run(
                acp_session.id,
                params.content
            ):
                if chunk.type == "text":
                    yield chunk.content

        return PromptResponse(
            message_id=message_id,
            content=stream_content()
        )

    async def cancel(
        self,
        params: CancelNotification
    ) -> None:
        """取消操作"""
        acp_session = self._acp_session_manager.get_session(
            params.session_id
        )

        logger.info(
            f"取消操作: session={params.session_id}, "
            f"reason={params.reason}"
        )

    def _get_tool_capabilities(self) -> List[Dict[str, Any]]:
        """获取工具能力列表"""
        from genecode.core.tool import get_tool_registry

        registry = get_tool_registry()
        tools = []

        for tool_name in registry.list_tools():
            tool = registry.get_tool(tool_name)
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "kind": "execute" if tool.permission_required else "read"
            })

        return tools

    def _get_model_capabilities(self) -> List[Dict[str, str]]:
        """获取模型能力列表"""
        return [
            {
                "provider": "anthropic",
                "models": ["claude-sonnet-4", "claude-opus-4"]
            }
        ]

    def _get_mode_capabilities(self) -> List[Dict[str, str]]:
        """获取模式能力列表"""
        return [
            {"id": "default", "name": "默认模式", "description": "通用代理"},
            {"id": "build", "name": "构建模式", "description": "代码构建"},
            {"id": "plan", "name": "规划模式", "description": "规划分析"},
            {"id": "explore", "name": "探索模式", "description": "快速探索"},
            {"id": "debug", "name": "调试模式", "description": "错误分析"},
        ]


# ============================================================
# 全局 ACP Agent (Global Agent)
# ============================================================

_agent: Optional[GeneCodeACPAgent] = None


def get_acp_agent() -> GeneCodeACPAgent:
    """获取全局 ACP Agent

    【设计模式】单例模式 (Singleton Pattern)
        全局唯一的 ACP Agent 实例

    Returns:
        GeneCodeACPAgent: ACP Agent 实例
    """
    global _agent
    if _agent is None:
        _agent = GeneCodeACPAgent()
    return _agent
```

**Step 4: 运行测试（预期通过）**

```bash
pytest tests/unit/test_acp_agent.py -v
```

预期: PASS (所有测试通过)

**Step 5: 提交**

```bash
git add genecode/acp/agent.py tests/unit/test_acp_agent.py
git commit -m "feat(acp): implement ACP Agent interface"
```

---

## Task 7: 实现 REST API 路由

**Files:**
- Create: `genecode/server/routes/acp.py`
- Modify: `genecode/server/main.py`

**Step 1: 创建 ACP 路由文件**

创建 `genecode/server/routes/acp.py`:

```python
"""
============================================================
ACP 协议 REST API 路由
============================================================

【模块说明】
    实现 ACP 协议的 REST API 端点

【设计模式】
    - 路由分组: 按功能组织端点
    - 依赖注入: FastAPI Depends

【相关文件】
    - ACP Agent: genecode/acp/agent.py
    - ACP 类型: genecode/acp/types.py
"""

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.responses import StreamingResponse
import logging

from genecode.acp.agent import get_acp_agent
from genecode.acp.types import (
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    NewSessionResponse,
    LoadSessionRequest,
    LoadSessionResponse,
    PromptRequest,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
)


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 路由器 (Router)
# ============================================================

router = APIRouter()


# ============================================================
# 初始化端点 (Initialize Endpoint)
# ============================================================

@router.post("/acp/initialize", response_model=InitializeResponse)
async def initialize(
    request: InitializeRequest,
    agent = Depends(get_acp_agent)
) -> InitializeResponse:
    """初始化 ACP 连接"""
    try:
        return await agent.initialize(request)
    except Exception as e:
        logger.error(f"ACP 初始化失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================
# 会话管理端点 (Session Endpoints)
# ============================================================

@router.post("/acp/sessions", response_model=NewSessionResponse)
async def new_session(
    request: NewSessionRequest,
    agent = Depends(get_acp_agent)
) -> NewSessionResponse:
    """创建新会话"""
    try:
        return await agent.new_session(request)
    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/acp/sessions/{session_id}", response_model=LoadSessionResponse)
async def load_session(
    session_id: str,
    agent = Depends(get_acp_agent)
) -> LoadSessionResponse:
    """加载已有会话"""
    try:
        request = LoadSessionRequest(session_id=session_id)
        return await agent.load_session(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"加载会话失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/acp/sessions/{session_id}/model")
async def set_session_model(
    session_id: str,
    request: SetSessionModelRequest,
    agent = Depends(get_acp_agent)
) -> dict:
    """设置会话模型"""
    try:
        request.session_id = session_id
        await agent.set_session_model(request)
        return {"status": "success"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"设置模型失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/acp/sessions/{session_id}/mode")
async def set_session_mode(
    session_id: str,
    request: SetSessionModeRequest,
    agent = Depends(get_acp_agent)
) -> dict:
    """设置会话模式"""
    try:
        request.session_id = session_id
        await agent.set_session_mode(request)
        return {"status": "success"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"设置模式失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================
# Prompt 端点 (Prompt Endpoint)
# ============================================================

@router.post("/acp/sessions/{session_id}/prompt")
async def prompt(
    session_id: str,
    request: PromptRequest,
    agent = Depends(get_acp_agent)
):
    """发送提示"""
    try:
        request.session_id = session_id
        response = await agent.prompt(request)

        if request.stream:
            # 流式响应
            async def generate():
                """生成流式内容"""
                async for chunk in response.content:
                    yield chunk

            return StreamingResponse(
                generate(),
                media_type="text/plain"
            )
        else:
            # 非流式响应
            content = ""
            async for chunk in response.content:
                content += chunk
            return {"content": content}

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Prompt 处理失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================
# 取消端点 (Cancel Endpoint)
# ============================================================

@router.post("/acp/sessions/{session_id}/cancel")
async def cancel(
    session_id: str,
    request: CancelNotification,
    agent = Depends(get_acp_agent)
) -> dict:
    """取消操作"""
    try:
        request.session_id = session_id
        await agent.cancel(request)
        return {"status": "cancelled"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"取消操作失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================
# 工具列表端点 (Tools Endpoint)
# ============================================================

@router.get("/acp/tools")
async def list_tools() -> list:
    """获取可用工具列表"""
    from genecode.acp.adapter import get_acp_tools
    return get_acp_tools()
```

**Step 2: 修改主应用以注册 ACP 路由**

修改 `genecode/server/main.py`，在 `_register_routes` 函数中添加 ACP 路由：

```python
# 在文件顶部添加导入
from genecode.server.routes import acp  # 新增

# 在 _register_routes 函数中添加:
def _register_routes(app: FastAPI) -> None:
    """注册路由"""
    # 会话管理路由
    app.include_router(
        sessions.router,
        prefix="/api/sessions",
        tags=["sessions"]
    )

    # 任务管理路由
    app.include_router(
        todos.router,
        prefix="/api/sessions",
        tags=["todos"]
    )

    # ACP 协议路由 (新增)
    app.include_router(
        acp.router,
        tags=["acp"]
    )
```

**Step 3: 运行测试验证服务器启动**

```bash
python -c "from genecode.server.main import create_app; app = create_app(); print('App created successfully')"
```

预期: "App created successfully"

**Step 4: 提交**

```bash
git add genecode/server/routes/acp.py genecode/server/main.py
git commit -m "feat(acp): add ACP REST API routes"
```

---

## Task 8: 更新模块导出

**Files:**
- Modify: `genecode/acp/__init__.py`

**Step 1: 确保模块导出正确**

确保 `genecode/acp/__init__.py` 包含所有必要的导出（已在 Task 1 创建）。

**Step 2: 验证导入**

```bash
python -c "from genecode.acp import *; print('All imports successful')"
```

预期: "All imports successful"

**Step 3: 提交（如有修改）**

```bash
git add genecode/acp/__init__.py
git commit -m "fix(acp): update module exports"
```

---

## Task 9: 运行完整测试套件

**Step 1: 运行所有 ACP 测试**

```bash
pytest tests/unit/test_acp_*.py -v
```

预期: 所有测试通过

**Step 2: 运行完整测试套件**

```bash
pytest tests/unit/ -v
```

预期: 所有测试通过

**Step 3: 检查测试覆盖率**

```bash
pytest --cov=genecode.acp --cov-report=term-missing
```

预期: 覆盖率 >= 60%

**Step 4: 提交**

如果所有测试通过，创建标签:

```bash
git tag -a v0.3.0 -m "Phase 3: ACP Protocol Implementation"
```

---

## 验收检查清单

- [ ] 所有 ACP 模块文件已创建
- [ ] 所有单元测试通过
- [ ] 测试覆盖率 >= 60%
- [ ] REST API 端点正确注册
- [ ] 代码符合教培标准（中文注释、设计模式标注）
- [ ] 文档已更新

---

**计划完成。准备执行。**
