"""
============================================================
GeneCode - WebSocket 模块单元测试
============================================================

测试 WebSocket 连接管理和消息处理。
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

from genecode.server.websocket import (
    WSMessage,
    SessionMessageData,
    SessionCancelData,
    PermissionReplyData,
    ConnectionManager,
    get_connection_manager,
    _handle_message,
    _handle_session_cancel,
    _handle_permission_reply,
    MessageDeltaData,
    ToolCallData,
    PermissionAskedData,
    ErrorData,
)
from genecode.session import get_session_manager, Message


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def manager():
    """创建连接管理器"""
    return ConnectionManager()


@pytest.fixture
def clean_session_manager():
    """清理会话管理器"""
    manager = get_session_manager()
    manager._sessions.clear()
    yield manager
    manager._sessions.clear()


@pytest.fixture
def mock_websocket():
    """创建模拟 WebSocket"""
    ws = Mock()
    ws.accept = AsyncMock()
    ws.send_json = AsyncMock()
    ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


# ============================================================
# WebSocket 消息模型测试
# ============================================================

class TestWSMessage:
    """WebSocket 消息模型测试"""

    def test_session_message_data(self):
        """测试会话消息数据"""
        data = SessionMessageData(
            session_id="test-id",
            content="用户消息"
        )
        assert data.session_id == "test-id"
        assert data.content == "用户消息"

    def test_session_cancel_data(self):
        """测试取消请求数据"""
        data = SessionCancelData(session_id="test-id")
        assert data.session_id == "test-id"

    def test_permission_reply_data(self):
        """测试权限响应数据"""
        data = PermissionReplyData(
            session_id="test-id",
            allowed=True
        )
        assert data.session_id == "test-id"
        assert data.allowed is True


# ============================================================
# ConnectionManager 测试
# ============================================================

class TestConnectionManager:
    """连接管理器测试"""

    def test_connection_initially_empty(self, manager):
        """测试初始连接为空"""
        assert not manager.is_connected("test-session")

    def test_send_json_to_nonexistent_connection(self, manager):
        """测试向不存在的连接发送消息"""
        result = asyncio.run(await_send_json(manager, "test-id", {"test": "data"}))
        assert result is False

    def test_list_connections(self, manager):
        """测试列出连接"""
        assert manager.is_connected("test-1") is False

    @pytest.mark.asyncio
    async def test_connect_websocket(self, manager, mock_websocket):
        """测试 WebSocket 连接"""
        await manager.connect(mock_websocket, "test-session")

        assert manager.is_connected("test-session")
        mock_websocket.accept.assert_called_once()

    @pytest.mark.asyncio
    async def test_disconnect_websocket(self, manager, mock_websocket):
        """测试 WebSocket 断开"""
        await manager.connect(mock_websocket, "test-session")
        assert manager.is_connected("test-session")

        manager.disconnect("test-session")
        assert not manager.is_connected("test-session")

    @pytest.mark.asyncio
    async def test_disconnect_nonexistent_session(self, manager):
        """测试断开不存在的会话"""
        # 不应该抛出异常
        manager.disconnect("nonexistent")

    @pytest.mark.asyncio
    async def test_send_json_success(self, manager, mock_websocket):
        """测试发送 JSON 成功"""
        await manager.connect(mock_websocket, "test-session")

        result = await manager.send_json("test-session", {"type": "test", "data": "value"})

        assert result is True
        mock_websocket.send_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_json_exception_handling(self, manager, mock_websocket):
        """测试发送 JSON 异常处理"""
        await manager.connect(mock_websocket, "test-session")
        mock_websocket.send_json.side_effect = Exception("Send failed")

        result = await manager.send_json("test-session", {"test": "data"})

        assert result is False
        assert not manager.is_connected("test-session")

    @pytest.mark.asyncio
    async def test_send_text_success(self, manager, mock_websocket):
        """测试发送文本成功"""
        await manager.connect(mock_websocket, "test-session")

        result = await manager.send_text("test-session", "test message")

        assert result is True
        mock_websocket.send_text.assert_called_once_with("test message")

    @pytest.mark.asyncio
    async def test_send_text_exception_handling(self, manager, mock_websocket):
        """测试发送文本异常处理"""
        await manager.connect(mock_websocket, "test-session")
        mock_websocket.send_text.side_effect = Exception("Send failed")

        result = await manager.send_text("test-session", "test")

        assert result is False
        assert not manager.is_connected("test-session")

    @pytest.mark.asyncio
    async def test_send_text_to_nonexistent(self, manager):
        """测试向不存在的连接发送文本"""
        result = await manager.send_text("nonexistent", "test")
        assert result is False


# ============================================================
# 消息处理测试
# ============================================================

class TestMessageHandling:
    """消息处理测试"""

    def test_handle_session_message_structure(self):
        """测试会话消息结构"""
        msg = WSMessage(
            type="session.message",
            data={
                "session_id": "test-id",
                "content": "消息内容"
            }
        )
        assert msg.type == "session.message"
        assert msg.data["session_id"] == "test-id"

    def test_handle_cancel_structure(self):
        """测试取消请求结构"""
        msg = WSMessage(
            type="session.cancel",
            data={"session_id": "test-id"}
        )
        assert msg.type == "session.cancel"

    def test_handle_permission_reply_structure(self):
        """测试权限响应结构"""
        msg = WSMessage(
            type="permission.reply",
            data={
                "session_id": "test-id",
                "allowed": True
            }
        )
        assert msg.type == "permission.reply"

    @pytest.mark.asyncio
    async def test_handle_unknown_message_type(self, manager, mock_websocket):
        """测试处理未知消息类型"""
        await manager.connect(mock_websocket, "test-session")

        msg = WSMessage(type="unknown.type", data={})
        await _handle_message(manager, "test-session", msg)

        # 应该发送错误消息
        mock_websocket.send_json.assert_called()
        call_args = mock_websocket.send_json.call_args
        assert call_args[0][0]["type"] == "error"


# ============================================================
# 会话取消处理测试
# ============================================================

class TestSessionCancel:
    """会话取消处理测试"""

    @pytest.mark.asyncio
    async def test_handle_session_cancel(self, manager, mock_websocket):
        """测试处理会话取消"""
        await manager.connect(mock_websocket, "test-session")

        await _handle_session_cancel(manager, "test-session", {"session_id": "test-session"})

        # 应该发送取消确认消息
        mock_websocket.send_json.assert_called_once()
        call_args = mock_websocket.send_json.call_args
        assert call_args[0][0]["type"] == "session.cancelled"


# ============================================================
# 权限响应处理测试
# ============================================================

class TestPermissionReply:
    """权限响应处理测试"""

    @pytest.mark.asyncio
    async def test_handle_permission_reply(self, manager, mock_websocket):
        """测试处理权限响应"""
        await manager.connect(mock_websocket, "test-session")

        # 该函数目前是空实现（TODO），但不应该抛出异常
        await _handle_permission_reply(
            manager,
            "test-session",
            {"session_id": "test-session", "allowed": True}
        )


# ============================================================
# 全局管理器测试
# ============================================================

class TestGlobalConnectionManager:
    """全局连接管理器测试"""

    def test_get_manager_singleton(self):
        """测试全局管理器单例"""
        manager1 = get_connection_manager()
        manager2 = get_connection_manager()
        assert manager1 is manager2


# ============================================================
# 辅助函数
# ============================================================

async def await_send_json(manager, session_id, data):
    """辅助函数：异步发送 JSON"""
    return await manager.send_json(session_id, data)


class TestDataModels:
    """数据模型验证测试"""

    def test_message_delta_data_structure(self):
        """测试消息增量数据结构"""
        data = MessageDeltaData(
            session_id="test-id",
            chunk="文本块"
        )
        assert data.session_id == "test-id"
        assert data.chunk == "文本块"

    def test_tool_call_data_structure(self):
        """测试工具调用数据结构"""
        data = ToolCallData(
            session_id="test-id",
            tool="read",
            args={"file_path": "/path/to/file"}
        )
        assert data.tool == "read"
        assert data.args["file_path"] == "/path/to/file"

    def test_permission_asked_data_structure(self):
        """测试权限请求数据结构"""
        data = PermissionAskedData(
            session_id="test-id",
            permission="bash",
            patterns=["npm install *"]
        )
        assert data.permission == "bash"
        assert data.patterns == ["npm install *"]

    def test_error_data_structure(self):
        """测试错误数据结构"""
        data = ErrorData(
            session_id="test-id",
            error="Something went wrong"
        )
        assert data.session_id == "test-id"
        assert data.error == "Something went wrong"

    def test_ws_message_with_data(self):
        """测试带数据的 WS 消息"""
        msg = WSMessage(
            type="test.type",
            data={"key": "value"}
        )
        assert msg.type == "test.type"
        assert msg.data == {"key": "value"}

    def test_ws_message_default_data(self):
        """测试默认数据的 WS 消息"""
        msg = WSMessage(type="test.type")
        assert msg.type == "test.type"
        assert msg.data == {}
