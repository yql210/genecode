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
            model=model.model_dump()
        )
        assert state.model["provider"] == "anthropic"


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
