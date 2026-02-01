"""
============================================================
ACP 协议类型定义
============================================================

【模块说明】
    定义 ACP 协议的请求/响应模型和会话状态

【设计模式】
    - 数据传输对象 (DTO): 纯数据类，用于序列化
    - 适配器模式: 内部模型 → ACP 模型的转换

【技术点】
    - Pydantic v2: 数据验证和序列化
    - TypedDict: 类型提示优化
    - AsyncIterator: 流式响应类型
"""

from typing import Optional, List, Dict, Any, AsyncIterator
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from enum import Enum


# ============================================================
# ACP 配置类型 (Configuration Types)
# ============================================================

class McpServerConfig(BaseModel):
    """MCP 服务器配置

    【用途】描述 MCP (Model Context Protocol) 服务器连接参数

    Attributes:
        name: 服务器名称
        transport: 传输类型 (stdio/sse)
        args: 启动参数
    """
    name: str = Field(..., description="服务器名称")
    transport: str = Field(default="stdio", description="传输类型")
    args: Dict[str, Any] = Field(default_factory=dict, description="启动参数")


class ModelConfig(BaseModel):
    """模型配置

    【用途】描述 LLM 模型参数

    Attributes:
        provider: 提供商 (anthropic/openai)
        model: 模型名称
        parameters: 模型参数 (temperature/max_tokens)
    """
    provider: str = Field(..., description="提供商")
    model: str = Field(..., description="模型名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="模型参数")


# ============================================================
# ACP 会话状态 (Session State)
# ============================================================

class ACPSessionState(BaseModel):
    """ACP 会话状态

    【用途】表示 ACP 协议中的会话快照

    【转换关系】
        GeneCode Session → ACPSessionState (通过 _to_acp_state)

    Attributes:
        id: 会话 ID
        cwd: 工作目录
        mcp_servers: MCP 服务器列表
        created_at: 创建时间
        model: 模型配置
        mode_id: 模式 ID (可选)
    """
    id: str = Field(..., description="会话 ID")
    cwd: str = Field(..., description="工作目录")
    mcp_servers: List[McpServerConfig] = Field(
        default_factory=list,
        description="MCP 服务器列表"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="创建时间"
    )
    model: Optional[Dict[str, Any]] = Field(None, description="模型配置")
    mode_id: Optional[str] = Field(None, description="模式 ID")


# ============================================================
# ACP 请求类型 (Request Types)
# ============================================================

class InitializeRequest(BaseModel):
    """初始化请求

    【用途】客户端连接时的握手请求

    Attributes:
        client_name: 客户端名称
        client_version: 客户端版本
        capabilities: 客户端能力声明
    """
    client_name: str = Field(..., description="客户端名称")
    client_version: str = Field(..., description="客户端版本")
    capabilities: Dict[str, Any] = Field(
        default_factory=dict,
        description="客户端能力"
    )


class NewSessionRequest(BaseModel):
    """创建会话请求

    【用途】创建新的 ACP 会话

    Attributes:
        cwd: 工作目录
        mcp_servers: MCP 服务器配置
        model: 模型配置
    """
    cwd: str = Field(..., description="工作目录")
    mcp_servers: List[McpServerConfig] = Field(
        default_factory=list,
        description="MCP 服务器配置"
    )
    model: Optional[ModelConfig] = Field(None, description="模型配置")


class LoadSessionRequest(BaseModel):
    """加载会话请求

    【用途】加载已有的会话

    Attributes:
        session_id: 会话 ID
    """
    session_id: str = Field(..., description="会话 ID")


class PromptRequest(BaseModel):
    """提示请求

    【用途】发送用户消息给代理

    Attributes:
        session_id: 会话 ID
        content: 消息内容
        attachments: 附件列表
        stream: 是否流式返回
    """
    session_id: str = Field(..., description="会话 ID")
    content: str = Field(..., description="消息内容")
    attachments: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="附件列表"
    )
    stream: bool = Field(default=True, description="是否流式返回")


class SetSessionModelRequest(BaseModel):
    """设置会话模型请求

    【用途】动态更改会话的模型配置

    Attributes:
        session_id: 会话 ID
        model: 新的模型配置
    """
    session_id: str = Field(..., description="会话 ID")
    model: ModelConfig = Field(..., description="模型配置")


class SetSessionModeRequest(BaseModel):
    """设置会话模式请求

    【用途】切换会话的代理模式

    Attributes:
        session_id: 会话 ID
        mode_id: 模式 ID
    """
    session_id: str = Field(..., description="会话 ID")
    mode_id: str = Field(..., description="模式 ID")


class CancelNotification(BaseModel):
    """取消通知

    【用途】取消正在进行的操作

    Attributes:
        session_id: 会话 ID
        reason: 取消原因
    """
    session_id: str = Field(..., description="会话 ID")
    reason: Optional[str] = Field(None, description="取消原因")


# ============================================================
# ACP 响应类型 (Response Types)
# ============================================================

class InitializeResponse(BaseModel):
    """初始化响应

    【用途】服务器对握手请求的响应

    Attributes:
        server_name: 服务器名称
        server_version: 服务器版本
        capabilities: 服务器能力声明
    """
    server_name: str = Field(..., description="服务器名称")
    server_version: str = Field(..., description="服务器版本")
    capabilities: Dict[str, Any] = Field(
        default_factory=dict,
        description="服务器能力"
    )


class NewSessionResponse(BaseModel):
    """创建会话响应

    【用途】返回创建的会话信息

    Attributes:
        session_id: 会话 ID
        state: 会话状态
    """
    session_id: str = Field(..., description="会话 ID")
    state: ACPSessionState = Field(..., description="会话状态")


class LoadSessionResponse(BaseModel):
    """加载会话响应

    【用途】返回加载的会话信息

    Attributes:
        session: 会话状态
    """
    session: ACPSessionState = Field(..., description="会话状态")


class PromptResponse(BaseModel):
    """提示响应

    【用途】流式返回代理的响应

    Attributes:
        message_id: 消息 ID
        content: 内容流 (异步迭代器)

    Note:
        content 是 AsyncIterator[str]，用于流式传输

    【技术点】arbitrary_types_allowed
        Pydantic 需要允许任意类型来支持 AsyncIterator
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)

    message_id: str = Field(..., description="消息 ID")
    content: AsyncIterator[str] = Field(..., description="内容流")


# ============================================================
# ACP 事件类型 (Event Types)
# ============================================================

class ACPEventType(str, Enum):
    """ACP 事件类型枚举

    【用途】定义所有 ACP 标准事件类型
    """
    # 客户端请求
    INITIALIZE = "initialize"
    NEW_SESSION = "new_session"
    LOAD_SESSION = "load_session"
    PROMPT = "prompt"
    SET_MODEL = "set_model"
    SET_MODE = "set_mode"
    CANCEL = "cancel"

    # 服务器响应
    INITIALIZED = "initialized"
    SESSION_CREATED = "session.created"
    SESSION_LOADED = "session.loaded"
    MESSAGE_DELTA = "message.delta"
    MESSAGE_DONE = "message.done"
    ERROR = "error"

    # 服务器推送事件
    PERMISSION_ASKED = "permission.asked"
    TOOL_CALL = "tool.call"
    TOOL_RESULT = "tool.result"


# ============================================================
# 工具类型映射 (Tool Type Mapping)
# ============================================================

class ToolKind(str, Enum):
    """工具类型枚举

    【用途】ACP 协议中的工具分类
    """
    EXECUTE = "execute"    # 执行类 (bash)
    FETCH = "fetch"        # 获取类 (webfetch)
    EDIT = "edit"          # 编辑类 (write/edit)
    SEARCH = "search"      # 搜索类 (grep/glob)
    READ = "read"          # 读取类 (read/ls)
    OTHER = "other"        # 其他


# 工具名称到类型的映射
TOOL_KIND_MAPPING: Dict[str, ToolKind] = {
    "bash": ToolKind.EXECUTE,
    "webfetch": ToolKind.FETCH,
    "edit": ToolKind.EDIT,
    "write": ToolKind.EDIT,
    "grep": ToolKind.SEARCH,
    "glob": ToolKind.SEARCH,
    "read": ToolKind.READ,
    "ls": ToolKind.READ,
}


def to_tool_kind(tool_name: str) -> ToolKind:
    """将工具名称映射到 ACP 工具类型

    Args:
        tool_name: 工具名称

    Returns:
        ToolKind: 工具类型
    """
    return TOOL_KIND_MAPPING.get(tool_name, ToolKind.OTHER)
