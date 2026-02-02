"""
============================================================
ACP Agent 实现
============================================================

【模块说明】
    实现 ACP 协议的 Agent 接口，提供标准化的客户端-代理通信

【设计模式】
    - 适配器模式: 将 GeneCode Agent 适配为 ACP Agent
    - 工厂模式: 创建 ACP Agent 实例
    - 策略模式: 不同请求类型的处理策略

【技术点】
    - 异步生成器: 流式响应处理
    - 上下文管理: 会话和工具上下文传递
    - 事件发布: 与事件总线集成

【相关文件】
    - 内部 Agent: genecode/core/agent/__init__.py
    - ACP 类型: genecode/acp/types.py
    - 会话管理: genecode/acp/session.py
"""

from typing import AsyncIterator, Optional, List, Dict, Any
from abc import ABC, abstractmethod
import logging
import uuid

from genecode.core.agent import Agent, AgentFactory
from genecode.session import get_session_manager
from genecode.acp.session import get_acp_session_manager, ACPSession
from genecode.acp.types import (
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
    ModelConfig,
)


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# ACP Agent 抽象接口 (Abstract Interface)
# ============================================================

class ACPAgent(ABC):
    """ACP Agent 抽象接口

    【设计模式】策略模式 (Strategy Pattern)
        定义 ACP Agent 的标准接口，不同实现可以有不同的策略
    """

    @abstractmethod
    async def initialize(
        self,
        params: InitializeRequest
    ) -> InitializeResponse:
        """初始化 ACP 连接"""
        pass

    @abstractmethod
    async def new_session(
        self,
        params: NewSessionRequest
    ) -> NewSessionResponse:
        """创建新会话"""
        pass

    @abstractmethod
    async def load_session(
        self,
        params: LoadSessionRequest
    ) -> LoadSessionResponse:
        """加载已有会话"""
        pass

    @abstractmethod
    async def set_session_model(
        self,
        params: SetSessionModelRequest
    ) -> None:
        """设置会话模型"""
        pass

    @abstractmethod
    async def set_session_mode(
        self,
        params: SetSessionModeRequest
    ) -> None:
        """设置会话模式"""
        pass

    @abstractmethod
    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理用户提示"""
        pass

    @abstractmethod
    async def cancel(
        self,
        params: CancelNotification
    ) -> None:
        """取消操作"""
        pass


# ============================================================
# GeneCode ACP Agent 实现 (Implementation)
# ============================================================

class GeneCodeACPAgent(ACPAgent):
    """GeneCode 的 ACP Agent 实现

    【设计模式】适配器模式 (Adapter Pattern)
        将 GeneCode 的内部 Agent 适配为 ACP 标准接口
    """

    def __init__(self):
        """初始化 GeneCode ACP Agent"""
        self._session_manager = get_session_manager()
        self._acp_session_manager = get_acp_session_manager()
        self._agent_factory = AgentFactory()

    async def initialize(
        self,
        params: InitializeRequest
    ) -> InitializeResponse:
        """初始化 ACP 连接

        【执行流程】
        ╔══════════════════════════════════════════════════════════════════════╗
        ║ Step 1: 记录客户端信息                                                ║
        ║   → logger.info(client_name, client_version)                        ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 2: 获取能力列表                                                  ║
        ║   → tools, models, modes, features                                  ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 3: 返回 InitializeResponse                                       ║
        ║   → return server_name, server_version, capabilities                ║
        ╚══════════════════════════════════════════════════════════════════════╝

        【技术点】能力协商
            ACP 协议允许服务器声明其支持的功能，客户端可以根据这些能力调整行为

        Args:
            params: 初始化请求参数，包含客户端名称和版本

        Returns:
            InitializeResponse: 包含服务器信息和能力的响应

        Examples:
            >>> response = await agent.initialize(InitializeRequest(
            ...     client_name="my-client",
            ...     client_version="1.0.0"
            ... ))
            >>> print(response.server_name)  # "genecode"
            >>> print(response.capabilities["features"])  # ["streaming", ...]

        See Also:
            - _get_tool_capabilities: 获取工具能力列表
            - _get_model_capabilities: 获取模型能力列表
            - _get_mode_capabilities: 获取模式能力列表
        """
        logger.info(
            f"ACP 初始化: client={params.client_name}, "
            f"version={params.client_version}"
        )

        return InitializeResponse(
            server_name="genecode",
            server_version="0.3.0",
            capabilities={
                "tools": self._get_tool_capabilities(),
                "models": self._get_model_capabilities(),
                "modes": self._get_mode_capabilities(),
                "features": [
                    "streaming",
                    "subagent",
                    "permission",
                    "mcp"
                ]
            }
        )

    async def new_session(
        self,
        params: NewSessionRequest
    ) -> NewSessionResponse:
        """创建新会话

        【技术点】会话生命周期管理
            每个会话都有唯一 ID，可以独立设置模型和模式

        Args:
            params: 创建会话请求参数

        Returns:
            NewSessionResponse: 包含会话 ID 和初始状态

        Examples:
            >>> response = await agent.new_session(NewSessionRequest(
            ...     cwd="/path/to/project",
            ...     model=ModelConfig(provider="anthropic", model="claude-sonnet-4"),
            ...     mcp_servers=[]
            ... ))
            >>> print(response.session_id)  # 新会话 ID
            >>> print(response.state.cwd)  # "/path/to/project"

        See Also:
            - ACPSessionManager: 会话管理器
        """
        return await self._acp_session_manager.create_session(params)

    async def load_session(
        self,
        params: LoadSessionRequest
    ) -> LoadSessionResponse:
        """加载已有会话

        【技术点】会话恢复
            允许客户端恢复之前的会话，保持上下文连续性

        Args:
            params: 加载会话请求参数，包含会话 ID

        Returns:
            LoadSessionResponse: 包含会话状态

        Raises:
            ACPSessionNotFoundError: 会话不存在时抛出

        Examples:
            >>> response = await agent.load_session(LoadSessionRequest(
            ...     session_id="abc-123"
            ... ))
            >>> print(response.session.id)  # "abc-123"

        See Also:
            - ACPSessionManager: 会话管理器
            - ACPSessionNotFoundError: 会话未找到异常
        """
        return await self._acp_session_manager.load_session(params)

    async def set_session_model(
        self,
        params: SetSessionModelRequest
    ) -> None:
        """设置会话模型

        【技术点】动态模型切换
            允许在会话期间更改使用的 LLM 模型

        Args:
            params: 设置模型请求参数

        Raises:
            ACPSessionNotFoundError: 会话不存在时抛出

        Examples:
            >>> await agent.set_session_model(SetSessionModelRequest(
            ...     session_id="abc-123",
            ...     model=ModelConfig(provider="anthropic", model="claude-opus-4")
            ... ))

        See Also:
            - ModelConfig: 模型配置类
        """
        await self._acp_session_manager.set_model(
            params.session_id,
            params.model
        )

    async def set_session_mode(
        self,
        params: SetSessionModeRequest
    ) -> None:
        """设置会话模式

        【技术点】代理模式切换
            不同代理模式有不同的权限和行为策略

        Args:
            params: 设置模式请求参数

        Raises:
            ACPSessionNotFoundError: 会话不存在时抛出

        Examples:
            >>> await agent.set_session_mode(SetSessionModeRequest(
            ...     session_id="abc-123",
            ...     mode_id="plan"  # 切换到规划模式
            ... ))

        See Also:
            - AgentFactory: 代理工厂，支持多种模式
        """
        await self._acp_session_manager.set_mode(
            params.session_id,
            params.mode_id
        )

    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理用户提示

        【执行流程】
        ╔══════════════════════════════════════════════════════════════════════╗
        ║ Step 1: 获取 ACP 会话                                                ║
        ║   → acp_session = _acp_session_manager.get_session(session_id)     ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 2: 确定代理类型                                                  ║
        ║   → agent_type = acp_session.mode_id or "default"                  ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 3: 创建代理实例                                                  ║
        ║   → agent = _agent_factory.create(agent_type)                      ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 4: 生成消息 ID                                                  ║
        ║   → message_id = str(uuid.uuid4())                                 ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 5: 定义流式生成器                                                ║
        ║   → async def stream_content():                                    ║
        ║       async for chunk in agent.run(session_id, content):           ║
        ║           if chunk.type == "text": yield chunk.content             ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 6: 返回 PromptResponse                                          ║
        ║   → return PromptResponse(message_id, stream_content())            ║
        ╚══════════════════════════════════════════════════════════════════════╝

        【技术点】异步生成器
            使用 AsyncIterator 实现流式响应，避免阻塞和内存堆积

        Args:
            params: 提示请求参数

        Returns:
            PromptResponse: 包含流式内容的响应

        Examples:
            >>> response = await agent.prompt(PromptRequest(
            ...     session_id="abc-123",
            ...     content="Hello, ACP!"
            ... ))
            >>> async for chunk in response.content:
            ...     print(chunk, end="")

        See Also:
            - AgentFactory: 代理工厂，创建不同类型的代理
            - ACPSessionManager: 会话管理器
        """
        # 获取会话
        acp_session = self._acp_session_manager.get_session(
            params.session_id
        )

        # 确定代理类型
        agent_type = acp_session.mode_id or "default"

        # 创建代理
        agent = self._agent_factory.create(agent_type)

        # 定义流式生成器
        message_id = str(uuid.uuid4())

        async def stream_content() -> AsyncIterator[str]:
            """流式内容生成器

            【技术点】内部生成器函数
                在外部函数内部定义，捕获 acp_session 和 params 上下文
            """
            async for chunk in agent.run(
                acp_session.id,
                params.content
            ):
                if chunk.type == "text":
                    yield chunk.content

        return PromptResponse(
            message_id=message_id,
            content=stream_content()
        )

    async def cancel(
        self,
        params: CancelNotification
    ) -> None:
        """取消操作

        【执行流程】
        ╔══════════════════════════════════════════════════════════════════════╗
        ║ Step 1: 获取 ACP 会话                                                ║
        ║   → acp_session = _acp_session_manager.get_session(session_id)     ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 2: 记录取消原因                                                  ║
        ║   → logger.info(session_id, reason)                                 ║
        ╠══════════════════════════════════════════════════════════════════════╣
        ║ Step 3: 执行取消逻辑 (待实现)                                        ║
        ║   → 中断正在运行的代理任务                                          ║
        ╚══════════════════════════════════════════════════════════════════════╝

        【技术点】任务取消
            使用异步取消机制中断正在运行的任务，释放资源

        Args:
            params: 取消通知参数，包含会话 ID 和取消原因

        Raises:
            ACPSessionNotFoundError: 会话不存在时抛出

        Examples:
            >>> await agent.cancel(CancelNotification(
            ...     session_id="abc-123",
            ...     reason="User cancelled"
            ... ))

        See Also:
            - ACPSessionManager: 会话管理器
        """
        acp_session = self._acp_session_manager.get_session(
            params.session_id
        )

        logger.info(
            f"取消操作: session={params.session_id}, "
            f"reason={params.reason}"
        )

    def _get_tool_capabilities(self) -> List[Dict[str, Any]]:
        """获取工具能力列表

        【技术点】工具注册表查询
            从全局工具注册表获取所有可用工具的信息

        Returns:
            工具能力列表，每个工具包含 name, description, kind

        Examples:
            >>> capabilities = agent._get_tool_capabilities()
            >>> for tool in capabilities:
            ...     print(f"{tool['name']}: {tool['kind']}")
        """
        from genecode.core.tool import get_tool_registry

        registry = get_tool_registry()
        tools = []

        for tool_name in registry.list_tools():
            tool = registry.get_tool(tool_name)
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "kind": "execute" if tool.permission_required else "read"
            })

        return tools

    def _get_model_capabilities(self) -> List[Dict[str, str]]:
        """获取模型能力列表

        【技术点】LLM 提供商抽象
            支持多个 LLM 提供商，每个提供商可能有多个模型

        Returns:
            模型能力列表，每个提供商包含 provider 和 models

        Examples:
            >>> capabilities = agent._get_model_capabilities()
            >>> for provider in capabilities:
            ...     print(f"{provider['provider']}: {provider['models']}")
        """
        return [
            {
                "provider": "anthropic",
                "models": ["claude-sonnet-4", "claude-opus-4"]
            }
        ]

    def _get_mode_capabilities(self) -> List[Dict[str, str]]:
        """获取模式能力列表

        【技术点】多代理模式
            不同模式对应不同的代理类型，各有不同的权限和行为

        Returns:
            模式能力列表，每个模式包含 id, name, description

        Examples:
            >>> capabilities = agent._get_mode_capabilities()
            >>> for mode in capabilities:
            ...     print(f"{mode['id']}: {mode['name']}")

        See Also:
            - AgentFactory: 代理工厂，根据模式 ID 创建代理
        """
        return [
            {"id": "default", "name": "默认模式", "description": "通用代理"},
            {"id": "build", "name": "构建模式", "description": "代码构建"},
            {"id": "plan", "name": "规划模式", "description": "规划分析"},
            {"id": "explore", "name": "探索模式", "description": "快速探索"},
            {"id": "debug", "name": "调试模式", "description": "错误分析"},
        ]


# ============================================================
# 全局 ACP Agent (Global Agent)
# ============================================================

_agent: Optional[GeneCodeACPAgent] = None


def get_acp_agent() -> GeneCodeACPAgent:
    """获取全局 ACP Agent

    【设计模式】单例模式 (Singleton Pattern)
        全局唯一的 ACP Agent 实例

    Returns:
        GeneCodeACPAgent: ACP Agent 实例
    """
    global _agent
    if _agent is None:
        _agent = GeneCodeACPAgent()
    return _agent
