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
        """初始化 ACP 连接"""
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
        """创建新会话"""
        return await self._acp_session_manager.create_session(params)

    async def load_session(
        self,
        params: LoadSessionRequest
    ) -> LoadSessionResponse:
        """加载已有会话"""
        return await self._acp_session_manager.load_session(params)

    async def set_session_model(
        self,
        params: SetSessionModelRequest
    ) -> None:
        """设置会话模型"""
        await self._acp_session_manager.set_model(
            params.session_id,
            params.model
        )

    async def set_session_mode(
        self,
        params: SetSessionModeRequest
    ) -> None:
        """设置会话模式"""
        await self._acp_session_manager.set_mode(
            params.session_id,
            params.mode_id
        )

    async def prompt(
        self,
        params: PromptRequest
    ) -> PromptResponse:
        """处理用户提示"""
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
            """流式内容生成器"""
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
        """取消操作"""
        acp_session = self._acp_session_manager.get_session(
            params.session_id
        )

        logger.info(
            f"取消操作: session={params.session_id}, "
            f"reason={params.reason}"
        )

    def _get_tool_capabilities(self) -> List[Dict[str, Any]]:
        """获取工具能力列表"""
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
        """获取模型能力列表"""
        return [
            {
                "provider": "anthropic",
                "models": ["claude-sonnet-4", "claude-opus-4"]
            }
        ]

    def _get_mode_capabilities(self) -> List[Dict[str, str]]:
        """获取模式能力列表"""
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
