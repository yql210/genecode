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

# 其他模块的导入将在后续任务中启用
# from genecode.acp.session import (
#     ACPSession,
#     ACPSessionManager,
#     ACPSessionNotFoundError,
#     get_acp_session_manager,
# )
#
# from genecode.acp.agent import (
#     ACPAgent,
#     GeneCodeACPAgent,
#     get_acp_agent,
# )
#
# from genecode.acp.events import (
#     ACPEventHandler,
#     ACPEventPublisher,
#     WebSocketManager,
# )
#
# from genecode.acp.adapter import (
#     ACPToolAdapter,
#     get_acp_tools,
# )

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
    # 会话 (待后续任务启用)
    # "ACPSession",
    # "ACPSessionManager",
    # "ACPSessionNotFoundError",
    # "get_acp_session_manager",
    # Agent (待后续任务启用)
    # "ACPAgent",
    # "GeneCodeACPAgent",
    # "get_acp_agent",
    # 事件 (待后续任务启用)
    # "ACPEventHandler",
    # "ACPEventPublisher",
    # "WebSocketManager",
    # 适配器 (待后续任务启用)
    # "ACPToolAdapter",
    # "get_acp_tools",
]
