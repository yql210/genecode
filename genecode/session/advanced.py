"""
============================================================
会话高级功能 (Session Advanced Features)
============================================================

【模块说明】
    会话高级功能：回滚、分叉

【功能】
    - 会话回滚到指定状态
    - 会话分叉创建副本

【相关文件】
    - Session: genecode/session/__init__.py
"""

from __future__ import annotations

from typing import List, Optional
import uuid as uuid_module

from genecode.session import Message, Session


class SessionAdvanced:
    """会话高级功能

    【设计模式】原型模式 (Prototype Pattern)
        通过复制现有会话创建新会话（分叉）。

    【功能】
        - 回滚: 撤销到历史状态
        - 分叉: 创建会话副本

    Examples:
        >>> advanced = SessionAdvanced()
        >>> reverted = await advanced.revert(session, message_id)
        >>> forked = await advanced.fork(session)
    """

    async def revert(
        self,
        session: Session,
        message_id: str,
        part_id: Optional[str] = None
    ) -> Session:
        """回滚会话到指定状态

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 找到目标消息位置                                    ║
            ║   → message_index = find_index(message_id)                    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 如果有 part_id，进行部分回滚                           ║
            ║   → message.parts = message.parts[:part_id + 1]                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 删除目标之后的所有消息                                ║
            ║   → session.messages = messages[:message_index + 1]           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session: 会话对象
            message_id: 消息 ID
            part_id: 部分 ID（可选，用于部分回滚）

        Returns:
            回滚后的会话

        Examples:
            >>> reverted = await advanced.revert(session, "msg-123")
        """
        # 找到目标消息位置
        message_index = None
        for i, msg in enumerate(session.messages):
            if msg.id == message_id:
                message_index = i
                break

        if message_index is None:
            raise ValueError(f"消息不存在: {message_id}")

        # 如果有 part_id，进行部分回滚
        if part_id and hasattr(session.messages[message_index], 'parts'):
            message = session.messages[message_index]
            part_index = None
            for i, part in enumerate(message.parts):
                if part.id == part_id:
                    part_index = i
                    break

            if part_index is not None:
                # 只保留到指定部分
                message.parts = message.parts[:part_index + 1]

        # 删除目标之后的所有消息
        session.messages = session.messages[:message_index + 1]

        # 更新时间戳
        session.updated_at = Session._now()

        return session

    async def fork(
        self,
        session: Session
    ) -> Session:
        """分叉会话

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 复制消息                                              ║
            ║   → new_messages = session.messages.copy()                    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 创建新会话                                            ║
            ║   → child = Session(                                          ║
            ║         id=str(uuid_module.uuid4()),                                 ║
            ║         project_path=session.project_path,                    ║
            ║         agent_name=session.agent_name,                        ║
            ║         messages=new_messages,                                ║
            ║         parent_id=session.id                                   ║
            ║     )                                                       ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 返回新会话                                            ║
            ║   → return child                                             ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session: 父会话

        Returns:
            新的子会话

        Examples:
            >>> child = await advanced.fork(parent_session)
        """
        # 创建新会话
        child = Session(
            id=str(uuid_module.uuid4()),
            project_path=session.project_path,
            agent_name=session.agent_name,
            messages=session.messages.copy(),  # 复制消息
            parent_id=session.id
        )

        return child


__all__ = [
    "SessionAdvanced",
]
