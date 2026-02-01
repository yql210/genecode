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
