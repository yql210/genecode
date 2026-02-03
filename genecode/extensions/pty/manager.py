"""
============================================================
PTY 管理器 (PTY Manager)
============================================================

【设计模式】单例模式 (Singleton Pattern)
    确保全局只有一个 PTY 管理器实例

【设计模式】对象池模式 (Object Pool Pattern)
    管理多个 PTY 会话实例

【技术点】会话管理
    PTYManager 负责创建、跟踪和清理所有 PTY 会话。
    每个会话有唯一的 session_id。

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       PTYManager 架构                             ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  PTYManager (单例)                       │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ _instance: PTYManager (类变量)                    │   │   ║
    ║   │  │ _sessions: Dict[str, PTYSession]                  │   │   ║
    ║   │  │   - "vim-session": PTYSession                      │   │   ║
    ║   │  │   - "git-session": PTYSession                      │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  主要方法                                │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  create_session()  创建新会话                       │   │   ║
    ║   │  │  get_session()      获取现有会话                    │   │   ║
    ║   │  │  list_sessions()    列出所有会话                    │   │   ║
    ║   │  │  close_session()    关闭指定会话                    │   │   ║
    ║   │  │  close_all()        关闭所有会话                    │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ create_session()                                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 1: 创建 PTYSession                                         ║
    ║   → session = PTYSession(command)                              ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: 启动会话                                               ║
    ║   → await session.start()                                      ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: 缓存会话                                               ║
    ║   → self._sessions[session_id] = session                       ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 4: 返回会话                                               ║
    ║   → return session                                             ║
    ╚═══════════════════════════════════════════════════════════════════╝

【职责】
    1. 管理所有 PTY 会话实例
    2. 提供会话生命周期管理
    3. 自动清理已关闭的会话

【使用示例】
    >>> from genecode.extensions.pty import get_pty_manager
    >>>
    >>> manager = get_pty_manager()
    >>>
    >>> # 创建会话
    >>> session = await manager.create_session("vim-session", "vim main.py")
    >>>
    >>> # 获取会话
    >>> session = manager.get_session("vim-session")
    >>>
    >>> # 关闭会话
    >>> await manager.close_session("vim-session")
    >>>
    >>> # 列出会话
    >>> for session_id in manager.list_sessions():
    ...     print(f"会话: {session_id}")

【相关文件】
    - PTYSession: genecode/extensions/pty/session.py
    - 单元测试: tests/extensions/test_pty.py
"""

from __future__ import annotations

import uuid
from typing import AsyncIterator, Dict, List, Optional

from genecode.extensions.pty.session import PTYSession


class PTYManager:
    """PTY 管理器（单例）

    【单例模式】
        确保全局只有一个 PTY 管理器实例。

    【对象池模式】
        管理多个 PTY 会话，按 session_id 索引。

    Class Attributes:
        _instance: 单例实例

    Instance Attributes:
        _sessions: 会话字典，key 为 session_id

    Examples:
        >>> manager = PTYManager.get_instance()
        >>> session = await manager.create_session("vim", "vim file.py")
        >>> await manager.close_session("vim")
    """

    # 单例实例
    _instance: Optional["PTYManager"] = None

    def __init__(self) -> None:
        """初始化 PTY 管理器

        【注意】
            请使用 get_instance() 获取单例，不要直接构造。
        """
        self._sessions: Dict[str, PTYSession] = {}

    @classmethod
    def get_instance(cls) -> "PTYManager":
        """获取 PTY 管理器单例

        Returns:
            PTYManager: 单例实例

        Examples:
            >>> manager = PTYManager.get_instance()
            >>> manager is PTYManager.get_instance()
            True
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def create_session(
        self,
        session_id: Optional[str],
        command: str,
        env: Optional[dict] = None,
        cwd: Optional[str] = None
    ) -> PTYSession:
        """创建 PTY 会话

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: session_id?, command                                   ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 生成或使用 session_id                                  ║
            ║   → if not session_id: session_id = str(uuid.uuid4())           ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 创建会话                                              ║
            ║   → session = PTYSession(command, env, cwd)                    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 启动会话                                              ║
            ║   → await session.start()                                     ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 缓存并返回                                            ║
            ║   → self._sessions[session_id] = session                     ║
            ║   → return session, session_id                                ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session_id: 会话 ID（可选，自动生成 UUID）
            command: 要执行的命令
            env: 环境变量（可选）
            cwd: 工作目录（可选）

        Returns:
            PTYSession 实例

        Raises:
            RuntimeError: session_id 已存在

        Examples:
            >>> session, sid = await manager.create_session(
            ...     None, "vim main.py"
            ... )
            >>> print(f"会话 ID: {sid}")
        """
        # 生成或使用 session_id
        if session_id is None:
            session_id = str(uuid.uuid4())

        # 检查是否已存在
        if session_id in self._sessions:
            raise RuntimeError(f"会话 ID 已存在: {session_id}")

        # 创建并启动会话
        session = PTYSession(command, env, cwd)
        await session.start()

        # 缓存会话
        self._sessions[session_id] = session

        return session

    def get_session(self, session_id: str) -> Optional[PTYSession]:
        """获取 PTY 会话

        Args:
            session_id: 会话 ID

        Returns:
            PTYSession 实例，如果不存在则返回 None

        Examples:
            >>> session = manager.get_session("vim-session")
            >>> if session:
            ...     print(f"会话存在: {session.is_alive()}")
        """
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[str]:
        """列出所有会话 ID

        Returns:
            会话 ID 列表

        Examples:
            >>> for session_id in manager.list_sessions():
            ...     print(f"会话: {session_id}")
        """
        return list(self._sessions.keys())

    async def close_session(self, session_id: str) -> None:
        """关闭 PTY 会话

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 获取会话                                              ║
            ║   → session = self._sessions.get(session_id)                   ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 关闭会话                                              ║
            ║   → if session: await session.close()                        ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 移除缓存                                              ║
            ║   → del self._sessions[session_id]                           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session_id: 会话 ID

        Examples:
            >>> await manager.close_session("vim-session")
        """
        session = self._sessions.get(session_id)
        if session:
            await session.close()
            del self._sessions[session_id]

    async def close_all(self) -> None:
        """关闭所有会话

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ for session_id in list(self._sessions.keys()):                   ║
            ║     await self.close_session(session_id)                         ║
            ║ self._sessions.clear()                                         ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【注意】
            使用 list() 创建副本，避免迭代时修改字典。

        Examples:
            >>> await manager.close_all()
        """
        for session_id in list(self._sessions.keys()):
            await self.close_session(session_id)

    async def read_all_output(
        self,
        session_id: str,
        timeout: float = 0.1
    ) -> AsyncIterator[str]:
        """读取会话的所有输出

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ session = self.get_session(session_id)                          ║
            ║ if session:                                                   ║
            ║     async for chunk in session.read_output(timeout):            ║
            ║         yield chunk                                           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session_id: 会话 ID
            timeout: 每次读取的超时时间

        Yields:
            输出字符串片段

        Raises:
            ValueError: 会话不存在

        Examples:
            >>> async for chunk in manager.read_all_output("vim-session"):
            ...     print(chunk, end="")
        """
        session = self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")

        async for chunk in session.read_output(timeout):
            yield chunk

    def cleanup_dead_sessions(self) -> List[str]:
        """清理已关闭的会话

        【执行流程】
            遍历所有会话，移除已不再存活的会话。

        Returns:
            被清理的会话 ID 列表

        Examples:
            >>> cleaned = manager.cleanup_dead_sessions()
            >>> print(f"清理了 {len(cleaned)} 个会话")
        """
        dead_sessions = []

        for session_id, session in list(self._sessions.items()):
            if not session.is_alive():
                dead_sessions.append(session_id)
                del self._sessions[session_id]

        return dead_sessions

    def get_session_count(self) -> int:
        """获取当前会话数量

        Returns:
            会话数量

        Examples:
            >>> count = manager.get_session_count()
            >>> print(f"当前有 {count} 个活跃会话")
        """
        return len(self._sessions)


# ============================================================
# 全局函数 (Global Functions)
# ============================================================

def get_pty_manager() -> PTYManager:
    """获取 PTY 管理器实例

    Returns:
        PTYManager: 单例实例

    Examples:
        >>> from genecode.extensions.pty import get_pty_manager
        >>> manager = get_pty_manager()
    """
    return PTYManager.get_instance()


__all__ = [
    "PTYManager",
    "get_pty_manager",
]
