"""
============================================================
ACP 会话管理器
============================================================

【模块说明】
    管理 ACP 协议会话的生命周期

【设计模式】
    - 适配器模式: GeneCode Session → ACP SessionState
    - 单例模式: 全局唯一的会话管理器

【技术点】
    - 会话装饰模式: 为现有会话添加 ACP 特定属性
    - 类型转换: 内部模型到 ACP 模型的转换

【相关文件】
    - 内部会话: genecode/session/__init__.py
    - ACP 类型: genecode/acp/types.py
"""

from typing import Dict, Optional, List
from datetime import datetime
import logging
import uuid

from genecode.session import get_session_manager, Session
from genecode.acp.types import (
    ACPSessionState,
    NewSessionRequest,
    LoadSessionRequest,
    ModelConfig,
    McpServerConfig,
)


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 异常定义 (Exceptions)
# ============================================================

class ACPSessionNotFoundError(Exception):
    """ACP 会话未找到异常

    【用途】当请求的会话不存在时抛出
    """
    def __init__(self, session_id: str):
        self.session_id = session_id
        super().__init__(f"ACP 会话未找到: {session_id}")


# ============================================================
# ACP 会话装饰器 (Session Decorator)
# ============================================================

class ACPSession:
    """ACP 会话装饰器

    【设计模式】装饰器模式 (Decorator Pattern)
        为现有 Session 添加 ACP 特定属性，不修改原始类

    【用途】在现有会话基础上添加 ACP 协议需要的属性

    Attributes:
        session: 基础会话对象
        mcp_servers: MCP 服务器配置列表
        model: 模型配置
        mode_id: 模式 ID
    """

    def __init__(self, session: Session):
        """初始化 ACP 会话装饰器

        Args:
            session: 基础会话对象
        """
        self._session = session
        self._mcp_servers: List[McpServerConfig] = []
        self._model: Optional[ModelConfig] = None
        self._mode_id: Optional[str] = None

    @property
    def session(self) -> Session:
        """获取基础会话"""
        return self._session

    @property
    def id(self) -> str:
        """获取会话 ID"""
        return self._session.id

    @property
    def mcp_servers(self) -> List[McpServerConfig]:
        """获取 MCP 服务器配置"""
        return self._mcp_servers

    @mcp_servers.setter
    def mcp_servers(self, value: List[McpServerConfig]) -> None:
        """设置 MCP 服务器配置"""
        self._mcp_servers = value

    @property
    def model(self) -> Optional[ModelConfig]:
        """获取模型配置"""
        return self._model

    @model.setter
    def model(self, value: Optional[ModelConfig]) -> None:
        """设置模型配置"""
        self._model = value

    @property
    def mode_id(self) -> Optional[str]:
        """获取模式 ID"""
        return self._mode_id

    @mode_id.setter
    def mode_id(self, value: Optional[str]) -> None:
        """设置模式 ID"""
        self._mode_id = value

    def to_acp_state(self) -> ACPSessionState:
        """转换为 ACP 会话状态

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 收集基础信息                                      ║
        ║   → id, cwd, created_at                                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 添加 ACP 特定属性                                ║
        ║   → mcp_servers, model, mode_id                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 构建 ACPSessionState                             ║
        ║   → return ACPSessionState(...)                          ║
        ╚════════════════════════════════════════════════════════════╝

        Returns:
            ACPSessionState: ACP 会话状态
        """
        return ACPSessionState(
            id=self._session.id,
            cwd=self._session.project_path,
            mcp_servers=[s.model_dump() for s in self._mcp_servers],
            created_at=self._session.created_at,
            model=self._model.model_dump() if self._model else None,
            mode_id=self._mode_id
        )


# ============================================================
# ACP 会话管理器 (Session Manager)
# ============================================================

class ACPSessionManager:
    """ACP 会话管理器

    【设计模式】门面模式 (Facade Pattern)
        提供统一的 ACP 会话管理接口，内部委托给 SessionManager

    【职责】
        1. 创建 ACP 会话（包含装饰器）
        2. 存储 ACP 特定属性
        3. 提供会话查询接口
        4. 设置模型和模式
    """

    def __init__(self):
        """初始化 ACP 会话管理器"""
        self._session_manager = get_session_manager()
        self._acp_sessions: Dict[str, ACPSession] = {}

    async def create_session(
        self,
        request: NewSessionRequest
    ) -> NewSessionRequest:
        """创建新的 ACP 会话

        Args:
            request: 创建会话请求

        Returns:
            NewSessionResponse: 包含会话 ID 和状态
        """
        from genecode.acp.types import NewSessionResponse

        # Step 1: 创建基础会话
        session = self._session_manager.create_session(
            project_path=request.cwd,
            agent_name="default"
        )

        # Step 2: 创建 ACP 装饰器
        acp_session = ACPSession(session)

        # Step 3: 设置 ACP 属性
        acp_session.mcp_servers = request.mcp_servers
        acp_session.model = request.model

        # Step 4: 存储
        self._acp_sessions[session.id] = acp_session

        logger.info(
            f"创建 ACP 会话: id={session.id}, "
            f"cwd={request.cwd}, "
            f"mcp_servers={len(request.mcp_servers)}"
        )

        # Step 5: 返回响应
        return NewSessionResponse(
            session_id=session.id,
            state=acp_session.to_acp_state()
        )

    async def load_session(
        self,
        request: LoadSessionRequest
    ) -> LoadSessionRequest:
        """加载已有的 ACP 会话

        Args:
            request: 加载会话请求

        Returns:
            LoadSessionResponse: 包含会话状态

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        from genecode.acp.types import LoadSessionResponse

        # 获取基础会话
        session = self._session_manager.get_session(request.session_id)

        if not session:
            raise ACPSessionNotFoundError(request.session_id)

        # 获取或创建 ACP 装饰器
        if request.session_id not in self._acp_sessions:
            self._acp_sessions[request.session_id] = ACPSession(session)

        acp_session = self._acp_sessions[request.session_id]

        logger.info(f"加载 ACP 会话: id={request.session_id}")

        return LoadSessionResponse(session=acp_session.to_acp_state())

    async def set_model(
        self,
        session_id: str,
        model: ModelConfig
    ) -> None:
        """设置会话模型

        Args:
            session_id: 会话 ID
            model: 模型配置

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        acp_session = self._get_session(session_id)
        acp_session.model = model

        logger.info(
            f"设置会话模型: session={session_id}, "
            f"provider={model.provider}, model={model.model}"
        )

    async def set_mode(
        self,
        session_id: str,
        mode_id: str
    ) -> None:
        """设置会话模式

        Args:
            session_id: 会话 ID
            mode_id: 模式 ID

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        acp_session = self._get_session(session_id)
        acp_session.mode_id = mode_id

        logger.info(f"设置会话模式: session={session_id}, mode={mode_id}")

    def get_session(self, session_id: str) -> ACPSession:
        """获取 ACP 会话

        Args:
            session_id: 会话 ID

        Returns:
            ACPSession: ACP 会话装饰器

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        return self._get_session(session_id)

    def _get_session(self, session_id: str) -> ACPSession:
        """内部方法：获取 ACP 会话

        Args:
            session_id: 会话 ID

        Returns:
            ACPSession: ACP 会话装饰器

        Raises:
            ACPSessionNotFoundError: 会话不存在
        """
        if session_id not in self._acp_sessions:
            # 尝试从基础会话管理器加载
            session = self._session_manager.get_session(session_id)
            if not session:
                raise ACPSessionNotFoundError(session_id)
            # 创建装饰器
            self._acp_sessions[session_id] = ACPSession(session)

        return self._acp_sessions[session_id]


# ============================================================
# 全局 ACP 会话管理器 (Global Manager)
# ============================================================

_manager: Optional[ACPSessionManager] = None


def get_acp_session_manager() -> ACPSessionManager:
    """获取全局 ACP 会话管理器

    【设计模式】单例模式 (Singleton Pattern)
        全局唯一的 ACP 会话管理器实例

    Returns:
        ACPSessionManager: 会话管理器实例
    """
    global _manager
    if _manager is None:
        _manager = ACPSessionManager()
    return _manager
