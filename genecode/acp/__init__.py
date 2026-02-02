"""
============================================================
GeneCode - ACP 协议模块
============================================================

【模块说明】
    实现 ACP (Agent Client Protocol) 协议支持

【模块架构】
    ╔══════════════════════════════════════════════════════════════════════╗
    ║                        ACP 模块架构                                   ║
    ╠══════════════════════════════════════════════════════════════════════╣
    ║                                                                     ║
    ║   ┌─────────────────────────────────────────────────────────────┐  ║
    ║   │                    REST API Layer                           │  ║
    ║   │              (genecode/server/routes/acp.py)                │  ║
    ║   │   /acp/initialize | /acp/sessions | /acp/sessions/*/prompt  │  ║
    ║   └────────────────────┬────────────────────────────────────────┘  ║
    ║                        │                                           ║
    ║   ┌────────────────────▼────────────────────────────────────────┐  ║
    ║   │                   ACP Agent Layer                           │  ║
    ║   │              (genecode/acp/agent.py)                        │  ║
    ║   │   GeneCodeACPAgent - ACP 协议实现                          │  ║
    ║   └────────────────────┬────────────────────────────────────────┘  ║
    ║                        │                                           ║
    ║   ┌────────────────────▼────────────────────────────────────────┐  ║
    ║   │              ACP Session Management                         │  ║
    ║   │            (genecode/acp/session.py)                        │  ║
    ║   │   ACPSessionManager - 会话生命周期管理                     │  ║
    ║   └────────────────────┬────────────────────────────────────────┘  ║
    ║                        │                                           ║
    ║   ┌────────────────────▼────────────────────────────────────────┐  ║
    ║   │              Event & Tool Adapters                          │  ║
    ║   │   events.py - 事件映射   |   adapter.py - 工具适配         │  ║
    ║   └────────────────────┬────────────────────────────────────────┘  ║
    ║                        │                                           ║
    ║   ┌────────────────────▼────────────────────────────────────────┐  ║
    ║   │                 Internal Core Layer                         │  ║
    ║   │   Agent | Tool | Session | Permission                       │  ║
    ║   └─────────────────────────────────────────────────────────────┘  ║
    ║                                                                     ║
    ╚══════════════════════════════════════════════════════════════════════╝

【功能】
    - ACP 类型定义
    - 会话状态管理
    - Agent 接口适配
    - 事件映射转换
    - 工具格式适配

【设计模式】
    - 适配器模式: 内部模型 → ACP 模型
    - 门面模式: 统一的 ACP 接口
    - 单例模式: 全局 Agent 和 SessionManager
    - 工厂模式: Agent 和工具创建
    - 策略模式: 不同请求类型的处理策略
    - 装饰器模式: ACPSession 装饰器

【技术点】
    - 异步流式响应: 使用 AsyncIterator 处理流式输出
    - 类型转换: Pydantic 模型到 ACP 标准格式的转换
    - JSON Schema 生成: 工具输入模式的自动生成
    - 事件总线集成: 与现有事件系统的桥接
    - WebSocket 广播: 实时事件推送
    - 会话装饰: 为现有会话添加 ACP 属性
    - 适配器模式应用: 多层适配确保协议兼容
    - 权限系统集成: ACP 工具权限映射

【相关文件】
    - 类型: genecode/acp/types.py
    - 会话: genecode/acp/session.py
    - Agent: genecode/acp/agent.py
    - 事件: genecode/acp/events.py
    - 适配器: genecode/acp/adapter.py
    - REST API: genecode/server/routes/acp.py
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

# 导出会话管理
from genecode.acp.session import (
    ACPSession,
    ACPSessionManager,
    ACPSessionNotFoundError,
    get_acp_session_manager,
)

# 导出 Agent 接口
from genecode.acp.agent import (
    ACPAgent,
    GeneCodeACPAgent,
    get_acp_agent,
)

# 导出事件映射
from genecode.acp.events import (
    EventMapping,
    ACP_EVENT_MAPPINGS,
    ACPEventPublisher,
    WebSocketManager,
)

# 导出工具适配器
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
    "EventMapping",
    "ACP_EVENT_MAPPINGS",
    "ACPEventPublisher",
    "WebSocketManager",
    # 适配器
    "ACPToolAdapter",
    "get_acp_tools",
]
