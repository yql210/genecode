"""
============================================================
GeneCode - WebSocket 处理器
============================================================

【设计模式】
    - 观察者模式: 连接池管理所有 WebSocket 连接
    - 策略模式: 不同消息类型使用不同的处理策略

【WebSocket 协议】
    客户端 → 服务器:
        - session.message: 发送消息
        - session.cancel: 取消请求
        - permission.reply: 权限响应

    服务器 → 客户端:
        - session.message.delta: 消息流
        - session.tool.call: 工具调用
        - permission.asked: 权限请求
        - error: 错误信息

【相关文件】
    - 主应用: genecode/server/main.py
    - 会话: genecode/session/
    - 代理: genecode/core/agent/
"""

from fastapi import WebSocket, WebSocketDisconnect, status
from typing import Dict, Set, Any, Optional
from pydantic import BaseModel, Field
import json
import logging
import asyncio

from genecode.session import get_session_manager, Message
from genecode.core.agent import AgentFactory


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# WebSocket 消息模型 (WebSocket Message Models)
# ============================================================

class WSMessage(BaseModel):
    """WebSocket 消息基类

    【消息格式】
        所有 WebSocket 消息都包含 type 和 data 字段
    """
    type: str = Field(
        ...,
        description="消息类型"
    )
    data: Dict[str, Any] = Field(
        default_factory=dict,
        description="消息数据"
    )


# ============================================================
# 客户端消息类型 (Client Message Types)
# ============================================================

class SessionMessageData(BaseModel):
    """会话消息数据

    【用途】客户端发送用户消息
    """
    session_id: str = Field(..., description="会话 ID")
    content: str = Field(..., description="消息内容")


class SessionCancelData(BaseModel):
    """取消请求数据

    【用途】取消正在进行的请求
    """
    session_id: str = Field(..., description="会话 ID")


class PermissionReplyData(BaseModel):
    """权限响应数据

    【用途】响应权限请求
    """
    session_id: str = Field(..., description="会话 ID")
    allowed: bool = Field(..., description="是否允许")


# ============================================================
# 服务器消息类型 (Server Message Types)
# ============================================================

class MessageDeltaData(BaseModel):
    """消息增量数据

    【用途】流式发送文本内容
    """
    session_id: str = Field(..., description="会话 ID")
    chunk: str = Field(..., description="文本块")


class ToolCallData(BaseModel):
    """工具调用数据

    【用途】通知客户端工具被调用
    """
    session_id: str = Field(..., description="会话 ID")
    tool: str = Field(..., description="工具名称")
    args: Dict[str, Any] = Field(default_factory=dict, description="工具参数")


class PermissionAskedData(BaseModel):
    """权限请求数据

    【用途】向客户端请求权限批准
    """
    session_id: str = Field(..., description="会话 ID")
    permission: str = Field(..., description="权限名称")
    patterns: list[str] = Field(default_factory=list, description="匹配模式")


class ErrorData(BaseModel):
    """错误数据

    【用途】发送错误信息
    """
    session_id: str = Field(..., description="会话 ID")
    error: str = Field(..., description="错误消息")


# ============================================================
# 连接管理器 (Connection Manager)
# ============================================================

class ConnectionManager:
    """WebSocket 连接管理器

    【设计模式】单例模式
        全局管理所有 WebSocket 连接

    【技术点】并发控制
        使用 asyncio.Lock 保证线程安全
    """

    def __init__(self):
        """初始化连接管理器

        【数据结构】
            - _connections: session_id → WebSocket 映射
            - _locks: session_id → Lock 映射
        """
        self._connections: Dict[str, WebSocket] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    async def connect(self, websocket: WebSocket, session_id: str) -> None:
        """连接 WebSocket

        Args:
            websocket: WebSocket 连接
            session_id: 会话 ID
        """
        await websocket.accept()
        self._connections[session_id] = websocket
        self._locks[session_id] = asyncio.Lock()
        logger.info(f"WebSocket 连接建立: {session_id}")

    def disconnect(self, session_id: str) -> None:
        """断开连接

        Args:
            session_id: 会话 ID
        """
        if session_id in self._connections:
            del self._connections[session_id]
        if session_id in self._locks:
            del self._locks[session_id]
        logger.info(f"WebSocket 连接断开: {session_id}")

    async def send_json(self, session_id: str, message: Dict[str, Any]) -> bool:
        """发送 JSON 消息

        Args:
            session_id: 会话 ID
            message: 消息内容

        Returns:
            bool: 是否发送成功
        """
        websocket = self._connections.get(session_id)
        if not websocket:
            return False

        try:
            async with self._locks[session_id]:
                await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f"发送消息失败 {session_id}: {e}")
            self.disconnect(session_id)
            return False

    async def send_text(self, session_id: str, text: str) -> bool:
        """发送文本消息

        Args:
            session_id: 会话 ID
            text: 文本内容

        Returns:
            bool: 是否发送成功
        """
        websocket = self._connections.get(session_id)
        if not websocket:
            return False

        try:
            async with self._locks[session_id]:
                await websocket.send_text(text)
            return True
        except Exception as e:
            logger.error(f"发送消息失败 {session_id}: {e}")
            self.disconnect(session_id)
            return False

    def is_connected(self, session_id: str) -> bool:
        """检查连接是否存在

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否已连接
        """
        return session_id in self._connections


# ============================================================
# 全局连接管理器 (Global Connection Manager)
# ============================================================

_manager: Optional[ConnectionManager] = None


def get_connection_manager() -> ConnectionManager:
    """获取全局连接管理器

    Returns:
        ConnectionManager: 连接管理器实例
    """
    global _manager
    if _manager is None:
        _manager = ConnectionManager()
    return _manager


# ============================================================
# WebSocket 端点 (WebSocket Endpoint)
# ============================================================

async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket 端点

    【技术点】双向通信
        同时处理接收和发送消息

    Args:
        websocket: WebSocket 连接
        session_id: 会话 ID（从路径参数获取）
    """
    manager = get_connection_manager()
    session_manager = get_session_manager()

    # 验证会话存在
    session = session_manager.get_session(session_id)
    if not session:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason=f"会话不存在: {session_id}"
        )
        return

    # 建立连接
    await manager.connect(websocket, session_id)

    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            message = WSMessage.model_validate_json(data)

            # 处理不同类型的消息
            await _handle_message(manager, session_id, message)

    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket 错误 {session_id}: {e}")
        await manager.send_json(session_id, {
            "type": "error",
            "data": {
                "session_id": session_id,
                "error": str(e)
            }
        })
        manager.disconnect(session_id)


async def _handle_message(
    manager: ConnectionManager,
    session_id: str,
    message: WSMessage
) -> None:
    """处理接收到的消息

    【策略模式】根据消息类型分发到不同的处理器

    Args:
        manager: 连接管理器
        session_id: 会话 ID
        message: 接收到的消息
    """
    msg_type = message.type

    if msg_type == "session.message":
        await _handle_session_message(manager, session_id, message.data)
    elif msg_type == "session.cancel":
        await _handle_session_cancel(manager, session_id, message.data)
    elif msg_type == "permission.reply":
        await _handle_permission_reply(manager, session_id, message.data)
    else:
        await manager.send_json(session_id, {
            "type": "error",
            "data": {
                "session_id": session_id,
                "error": f"未知的消息类型: {msg_type}"
            }
        })


async def _handle_session_message(
    manager: ConnectionManager,
    session_id: str,
    data: Dict[str, Any]
) -> None:
    """处理会话消息

    【执行流程】
        1. 创建代理
        2. 运行代理
        3. 流式返回响应

    Args:
        manager: 连接管理器
        session_id: 会话 ID
        data: 消息数据
    """
    try:
        # 验证数据
        msg_data = SessionMessageData.model_validate(data)

        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)
        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 创建代理
        agent = AgentFactory().create(session.agent_name)

        # 添加用户消息
        session_manager.add_message(
            session_id,
            Message(role="user", content=msg_data.content)
        )

        # 运行代理并流式发送响应
        full_response = ""
        async for chunk in agent.run(session_id, msg_data.content):
            if chunk.type == "text":
                full_response += chunk.content
                # 发送增量
                await manager.send_json(session_id, {
                    "type": "session.message.delta",
                    "data": {
                        "session_id": session_id,
                        "chunk": chunk.content
                    }
                })
            elif chunk.type == "tool_call":
                # 发送工具调用通知
                await manager.send_json(session_id, {
                    "type": "session.tool.call",
                    "data": {
                        "session_id": session_id,
                        "tool": chunk.tool_name,
                        "args": chunk.tool_args or {}
                    }
                })

        # 添加助手消息到会话
        session_manager.add_message(
            session_id,
            Message(role="assistant", content=full_response)
        )

    except Exception as e:
        logger.error(f"处理会话消息失败 {session_id}: {e}")
        await manager.send_json(session_id, {
            "type": "error",
            "data": {
                "session_id": session_id,
                "error": str(e)
            }
        })


async def _handle_session_cancel(
    manager: ConnectionManager,
    session_id: str,
    data: Dict[str, Any]
) -> None:
    """处理取消请求

    【功能】取消正在进行的代理执行

    Args:
        manager: 连接管理器
        session_id: 会话 ID
        data: 消息数据
    """
    # TODO: 实现取消逻辑
    # 需要在代理中添加取消令牌支持
    await manager.send_json(session_id, {
        "type": "session.cancelled",
        "data": {"session_id": session_id}
    })


async def _handle_permission_reply(
    manager: ConnectionManager,
    session_id: str,
    data: Dict[str, Any]
) -> None:
    """处理权限响应

    【功能】处理用户对权限请求的响应

    Args:
        manager: 连接管理器
        session_id: 会话 ID
        data: 消息数据
    """
    # TODO: 实现权限响应处理
    # 需要存储权限响应并恢复工具调用
    pass
