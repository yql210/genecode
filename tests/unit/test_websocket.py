"""
============================================================
GeneCode - WebSocket 模块单元测试
============================================================

测试 WebSocket 连接管理和消息处理。
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from genecode.server.websocket import (
    WSMessage,
    SessionMessageData,
    SessionCancelData,
    PermissionReplyData,
    ConnectionManager,
    get_connection_manager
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
        from genecode.server.websocket import MessageDeltaData
        data = MessageDeltaData(
            session_id="test-id",
            chunk="文本块"
        )
        assert data.session_id == "test-id"
        assert data.chunk == "文本块"

    def test_tool_call_data_structure(self):
        """测试工具调用数据结构"""
        from genecode.server.websocket import ToolCallData
        data = ToolCallData(
            session_id="test-id",
            tool="read",
            args={"file_path": "/path/to/file"}
        )
        assert data.tool == "read"
        assert data.args["file_path"] == "/path/to/file"

    def test_permission_asked_data_structure(self):
        """测试权限请求数据结构"""
        from genecode.server.websocket import PermissionAskedData
        data = PermissionAskedData(
            session_id="test-id",
            permission="bash",
            patterns=["npm install *"]
        )
        assert data.permission == "bash"
        assert data.patterns == ["npm install *"]
