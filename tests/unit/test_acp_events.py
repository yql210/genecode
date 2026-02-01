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
        call_args = mock_ws_manager.send_to_session.call_args[0][1]
        assert call_args["type"] == "tool.call"
