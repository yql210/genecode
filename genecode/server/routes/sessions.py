"""
============================================================
GeneCode - 会话管理 API 路由
============================================================

【设计模式】
    - MVC 模式: 本模块作为控制器层

【API 端点】
    GET    /api/sessions        - 列出所有会话
    POST   /api/sessions        - 创建新会话
    GET    /api/sessions/{id}   - 获取指定会话
    DELETE /api/sessions/{id}   - 删除指定会话

【相关文件】
    - 会话模型: genecode/session/__init__.py
    - 主应用: genecode/server/main.py
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from genecode.session import Session, Message, get_session_manager


# ============================================================
# 路由器 (Router)
# ============================================================

router = APIRouter()


# ============================================================
# 请求/响应模型 (Request/Response Models)
# ============================================================

class CreateSessionRequest(BaseModel):
    """创建会话请求

    【验证规则】
        - project_path: 必填
        - agent_name: 可选，默认 "build"
    """
    project_path: str = Field(
        ...,
        description="项目根目录路径"
    )
    agent_name: str = Field(
        default="build",
        description="代理名称 (build/plan/explore/debug)"
    )


class SessionResponse(BaseModel):
    """会话响应

    【数据转换】
        从内部 Session 模型转换为 API 响应格式
    """
    id: str
    project_path: str
    agent_name: str
    created_at: datetime
    updated_at: datetime
    message_count: int = Field(
        ...,
        description="消息数量"
    )

    @classmethod
    def from_session(cls, session: Session) -> "SessionResponse":
        """从 Session 对象创建响应

        【设计模式】工厂方法

        Args:
            session: 会话对象

        Returns:
            SessionResponse: 响应对象
        """
        return cls(
            id=session.id,
            project_path=session.project_path,
            agent_name=session.agent_name,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=len(session.messages)
        )


class MessageResponse(BaseModel):
    """消息响应

    【数据转换】
        从内部 Message 模型转换为 API 响应格式
    """
    id: str
    role: str
    content: str
    created_at: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_message(cls, message: Message) -> "MessageResponse":
        """从 Message 对象创建响应

        Args:
            message: 消息对象

        Returns:
            MessageResponse: 响应对象
        """
        return cls(
            id=message.id,
            role=message.role,
            content=message.content,
            created_at=message.created_at,
            metadata=message.metadata
        )


class SessionDetailResponse(SessionResponse):
    """会话详情响应

    【扩展】
        继承 SessionResponse，添加消息列表
    """
    messages: List[MessageResponse] = Field(
        default_factory=list,
        description="消息列表"
    )

    @classmethod
    def from_session(cls, session: Session) -> "SessionDetailResponse":
        """从 Session 对象创建详情响应

        Args:
            session: 会话对象

        Returns:
            SessionDetailResponse: 详情响应对象
        """
        return cls(
            id=session.id,
            project_path=session.project_path,
            agent_name=session.agent_name,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=len(session.messages),
            messages=[
                MessageResponse.from_message(m)
                for m in session.messages
            ]
        )


# ============================================================
# API 端点 (API Endpoints)
# ============================================================

@router.get("", response_model=List[SessionResponse])
async def list_sessions() -> List[SessionResponse]:
    """列出所有会话

    【API 端点】GET /api/sessions

    【技术点】列表查询
        返回所有会话的摘要信息，不包含消息详情

    Returns:
        List[SessionResponse]: 会话列表，按创建时间倒序

    Examples:
        GET /api/sessions
        → [
        →     {
        →         "id": "xxx",
        →         "project_path": "/path/to/project",
        →         "agent_name": "build",
        →         "message_count": 5,
        →         ...
        →     }
        → ]
    """
    manager = get_session_manager()
    sessions = manager.list_sessions()

    return [
        SessionResponse.from_session(s)
        for s in sessions
    ]


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(request: CreateSessionRequest) -> SessionResponse:
    """创建新会话

    【API 端点】POST /api/sessions

    【技术点】资源创建
        使用 POST 方法创建新资源，返回 201 状态码

    Args:
        request: 创建请求

    Returns:
        SessionResponse: 新创建的会话

    Raises:
        HTTPException: 代理名称无效时返回 400 错误

    Examples:
        POST /api/sessions
        {
            "project_path": "/home/user/project",
            "agent_name": "build"
        }
        → {
        →     "id": "xxx",
        →     "project_path": "/home/user/project",
        →     "agent_name": "build",
        →     ...
        → }
    """
    # 验证代理名称
    valid_agents = ["build", "plan", "explore", "debug"]
    if request.agent_name not in valid_agents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的代理名称: {request.agent_name}. "
                   f"支持的代理: {', '.join(valid_agents)}"
        )

    manager = get_session_manager()
    session = manager.create_session(
        project_path=request.project_path,
        agent_name=request.agent_name
    )

    return SessionResponse.from_session(session)


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(session_id: str) -> SessionDetailResponse:
    """获取指定会话

    【API 端点】GET /api/sessions/{session_id}

    【技术点】资源查询
        返回会话的完整信息，包括所有消息

    Args:
        session_id: 会话 ID

    Returns:
        SessionDetailResponse: 会话详情

    Raises:
        HTTPException: 会话不存在时返回 404 错误

    Examples:
        GET /api/sessions/xxx
        → {
        →     "id": "xxx",
        →     "project_path": "/path/to/project",
        →     "messages": [
        →         {"role": "user", "content": "..."},
        →         ...
        →     ],
        →     ...
        → }
    """
    manager = get_session_manager()
    session = manager.get_session(session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在: {session_id}"
        )

    return SessionDetailResponse.from_session(session)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str) -> None:
    """删除指定会话

    【API 端点】DELETE /api/sessions/{session_id}

    【技术点】资源删除
        使用 DELETE 方法删除资源，成功返回 204 状态码

    Args:
        session_id: 会话 ID

    Raises:
        HTTPException: 会话不存在时返回 404 错误

    Examples:
        DELETE /api/sessions/xxx
        → 204 No Content
    """
    manager = get_session_manager()

    if not manager.session_exists(session_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在: {session_id}"
        )

    manager.delete_session(session_id)
