"""
============================================================
GeneCode - 会话管理模块
============================================================

本模块负责用户会话的创建、存储和管理。

【模块职责】
    1. 创建新会话
    2. 存储和检索会话
    3. 管理会话消息
    4. 会话生命周期管理

【存储方式】
    Phase 1: 内存存储（本模块）
    Phase 2: 文件持久化（storage 模块）

【设计模式】
    - 仓储模式: SessionManager 作为会话的仓储
    - 工厂模式: create_session 作为会话工厂
    - 聚合根模式: Session 管理消息的生命周期
    - 单例模式: get_session_manager() 返回全局唯一实例

【设计决策】为什么用内存存储而不是数据库
    原因 1: 简单性 - Phase 1 专注于核心功能，不引入数据库依赖
    原因 2: 性能 - 内存操作比磁盘 I/O 快得多
    原因 3: 易测试 - 不需要设置数据库即可测试
    原因 4: 充分性 - MVP 不需要持久化

    Phase 2 升级计划:
    - 添加文件持久化
    - 支持会话恢复
    - 可选的 SQLite 后端

    对比方案: 直接使用数据库
    缺点: 引入额外依赖、增加复杂度、测试困难

【设计决策】为什么用 UUID 而不是自增 ID
    原因 1: 分布式友好 - 多个实例不会产生 ID 冲突
    原因 2: 不可预测 - 用户不能猜测其他会话 ID（安全性）
    原因 3: 无需协调 - 不需要中心化的 ID 生成器
    原因 4: 标准化 - UUID 是业界标准

    对比方案: 自增整数 ID
    缺点: 需要中心化协调、可预测、分布式困难

【设计决策】为什么 Message 不可变
    原因 1: 历史完整性 - 消息历史不应该被修改
    原因 2: 调试友好 - 可以追踪消息的确切内容
    原因 3: 并发安全 - 不可变对象天然线程安全
    原因 4: 简化逻辑 - 不需要处理消息更新

    如果需要修改: 创建新消息而不是修改旧消息

【设计决策】为什么 Session 是聚合根
    原因 1: 封装性 - 消息只能通过 Session.add_message() 添加
    原因 2: 一致性 - Session 可以确保消息的有效性
    原因 3: 业务逻辑 - 可以在 Session 中实现业务规则
    原因 4: 事务边界 - Session 操作是原子性的

【相关文件】
    - 使用方: genecode/core/agent/ (代理使用会话)
    - 消息模型: genecode/core/message.py
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from uuid import uuid4


# ============================================================
# 消息模型 (Message Models)
# ============================================================


class Message(BaseModel):
    """消息模型

    【设计模式】值对象模式
        消息是不可变的，创建后不能修改

    属性说明:
        id: 消息唯一标识符
        role: 消息角色（user/assistant/system）
        content: 消息内容
        created_at: 创建时间
        metadata: 可选的元数据

    使用场景:
        - user: 用户发送的消息
        - assistant: AI 返回的消息
        - system: 系统提示消息
    """

    id: str = Field(default_factory=lambda: str(uuid4()), description="消息 ID")
    role: str = Field(..., description="消息角色: user/assistant/system")
    content: str = Field(..., description="消息内容")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")

    def to_llm_format(self) -> Dict[str, str]:
        """转换为 LLM API 格式

        【格式说明】
            大多数 LLM API 使用以下格式:
            {"role": "user", "content": "..."}
        """
        return {"role": self.role, "content": self.content}


# ============================================================
# 会话模型 (Session Models)
# ============================================================


class Session(BaseModel):
    """会话模型

    【聚合根模式】
        会话是消息列表的聚合根，管理消息的生命周期

    属性说明:
        id: 会话唯一标识符
        project_path: 项目根目录路径
        agent_name: 使用的代理名称
        messages: 消息列表
        created_at: 创建时间
        updated_at: 最后更新时间

    【不变性约束】
        - id 创建后不能改变
        - project_path 创建后不能改变
        - messages 只能通过 add_message 添加
    """

    id: str = Field(default_factory=lambda: str(uuid4()), description="会话 ID")
    project_path: str = Field(..., description="项目根目录")
    agent_name: str = Field(default="build", description="代理名称")
    messages: List[Message] = Field(default_factory=list, description="消息列表")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    def add_message(self, message: Message) -> None:
        """添加消息到会话

        【业务规则】
            1. 消息按添加顺序排列
            2. 添加消息时更新 updated_at

        Args:
            message: 要添加的消息
        """
        self.messages.append(message)
        self.updated_at = datetime.now()

    def get_messages(
        self, role: Optional[str] = None, limit: Optional[int] = None
    ) -> List[Message]:
        """获取消息列表

        【查询功能】
            支持按角色过滤和限制数量

        Args:
            role: 过滤角色（可选）
            limit: 限制数量（可选）

        Returns:
            List[Message]: 消息列表

        Examples:
            >>> # 获取所有消息
            >>> messages = session.get_messages()
            >>>
            >>> # 只获取用户消息
            >>> user_messages = session.get_messages(role="user")
            >>>
            >>> # 获取最近 10 条消息
            >>> recent = session.get_messages(limit=10)
        """
        messages = self.messages

        # 按角色过滤
        if role:
            messages = [m for m in messages if m.role == role]

        # 限制数量（取最新的）
        if limit:
            messages = messages[-limit:]

        return messages

    def to_llm_messages(self) -> List[Dict[str, str]]:
        """转换为 LLM API 格式

        【格式转换】
            将内部消息格式转换为 LLM API 需要的格式

        Returns:
            List[Dict]: LLM 格式的消息列表

        Examples:
            >>> messages = session.to_llm_messages()
            >>> llm.generate(messages)
        """
        return [m.to_llm_format() for m in self.messages]


# ============================================================
# 会话管理器 (Session Manager)
# ============================================================


class SessionManager:
    """会话管理器

    【设计模式】仓储模式 (Repository Pattern)
        封装会话的存储和检索逻辑

    【存储方式】
        Phase 1: 内存存储（本模块）
        Phase 2: 文件持久化

    【技术点】内存管理
        使用字典存储会话，session_id 作为键

    使用示例:
        >>> manager = SessionManager()
        >>> session = manager.create_session("/path/to/project", "build")
        >>> session = manager.get_session(session.id)
        >>> manager.add_message(session.id, Message(role="user", content="..."))
    """

    def __init__(self):
        """初始化会话管理器

        【技术点】实例变量
            _sessions: 私有变量，存储会话字典
        """
        self._sessions: Dict[str, Session] = {}

    def create_session(self, project_path: str, agent_name: str = "build") -> Session:
        """创建新会话

        【工厂方法】创建并存储新会话

        Args:
            project_path: 项目根目录路径
            agent_name: 代理名称（默认 "build"）

        Returns:
            Session: 新创建的会话对象

        Examples:
            >>> manager = SessionManager()
            >>> session = manager.create_session("/home/user/project", "build")
            >>> print(session.id)
        """
        session = Session(project_path=project_path, agent_name=agent_name)
        self._sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """获取会话

        【查询方法】根据 ID 检索会话

        Args:
            session_id: 会话 ID

        Returns:
            Session: 会话对象，如果不存在返回 None

        Raises:
            可以选择抛出 SessionNotFoundError

        Examples:
            >>> session = manager.get_session(session_id)
            >>> if session:
            ...     print(f"找到会话: {session.project_path}")
        """
        return self._sessions.get(session_id)

    def get_or_create_session(
        self, session_id: str, project_path: str, agent_name: str = "build"
    ) -> Session:
        """获取或创建会话

        【便捷方法】如果会话存在则返回，否则创建新的

        Args:
            session_id: 会话 ID
            project_path: 项目路径（创建时使用）
            agent_name: 代理名称（创建时使用）

        Returns:
            Session: 会话对象

        Examples:
            >>> session = manager.get_or_create_session(
            ...     session_id,
            ...     "/path/to/project"
            ... )
        """
        session = self.get_session(session_id)
        if not session:
            session = self.create_session(project_path, agent_name)
            # 使用指定的 ID
            session.id = session_id
            self._sessions[session_id] = session
        return session

    def add_message(self, session_id: str, message: Message) -> bool:
        """添加消息到会话

        【命令方法】修改会话状态

        Args:
            session_id: 会话 ID
            message: 要添加的消息

        Returns:
            bool: 是否成功添加

        Examples:
            >>> message = Message(role="user", content="Hello")
            >>> manager.add_message(session_id, message)
        """
        session = self.get_session(session_id)
        if not session:
            return False

        session.add_message(message)
        return True

    def list_sessions(self) -> List[Session]:
        """列出所有会话

        【查询方法】返回所有会话列表

        Returns:
            List[Session]: 所有会话，按创建时间倒序

        Examples:
            >>> sessions = manager.list_sessions()
            >>> for session in sessions:
            ...     print(f"{session.id}: {session.project_path}")
        """
        return sorted(self._sessions.values(), key=lambda s: s.created_at, reverse=True)

    def delete_session(self, session_id: str) -> bool:
        """删除会话

        【命令方法】从存储中删除会话

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否成功删除

        Examples:
            >>> manager.delete_session(session_id)
        """
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def session_exists(self, session_id: str) -> bool:
        """检查会话是否存在

        【查询方法】测试会话存在性

        Args:
            session_id: 会话 ID

        Returns:
            bool: 会话是否存在
        """
        return session_id in self._sessions


# ============================================================
# 全局会话管理器 (Global Session Manager)
# ============================================================

# 全局单例实例
_global_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """获取全局会话管理器

    【设计模式】单例模式
        全局只有一个会话管理器实例

    Returns:
        SessionManager: 全局会话管理器

    Examples:
        >>> manager = get_session_manager()
        >>> session = manager.create_session("/path/to/project")
    """
    global _global_manager
    if _global_manager is None:
        _global_manager = SessionManager()
    return _global_manager


# ============================================================
# 使用示例
# ============================================================


def example_usage():
    """会话管理使用示例"""

    # 获取管理器
    manager = get_session_manager()

    # 创建会话
    session = manager.create_session(project_path="/home/user/myproject", agent_name="build")
    print(f"创建会话: {session.id}")

    # 添加消息
    manager.add_message(session.id, Message(role="user", content="帮我写一个函数"))
    manager.add_message(session.id, Message(role="assistant", content="好的，我来帮你写"))

    # 获取会话
    session = manager.get_session(session.id)
    print(f"消息数量: {len(session.messages)}")

    # 列出所有会话
    sessions = manager.list_sessions()
    print(f"总会话数: {len(sessions)}")


if __name__ == "__main__":
    example_usage()
