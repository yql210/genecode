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
