"""
============================================================
会话分享数据库 (Session Share Database)
============================================================

【模块说明】
    使用 SQLite 存储会话分享记录

【功能】
    - 创建分享记录
    - 获取分享记录
    - 清理过期记录

【相关文件】
    - session/share.py: 会话分享模块
"""

from __future__ import annotations

import aiosqlite
from datetime import datetime, timedelta
from typing import Optional
import uuid as uuid_module


class ShareDatabase:
    """分享数据库

    【设计模式】单例模式
        全局唯一的数据库实例

    Examples:
        >>> db = ShareDatabase("shares.db")
        >>> await db.initialize()
        >>> share_id = await db.create_share("session-123", expires_hours=24)
    """

    def __init__(self, db_path: str = "shares.db"):
        """初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path

    async def initialize(self) -> None:
        """初始化数据库表"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS shares (
                    share_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    max_access INTEGER
                )
            """)
            await db.commit()

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> str:
        """创建分享记录

        Args:
            session_id: 会话 ID
            expires_hours: 过期时间（小时）
            max_access: 最大访问次数

        Returns:
            分享 ID

        Examples:
            >>> share_id = await db.create_share("session-123", expires_hours=24)
        """
        share_id = str(uuid_module.uuid4())

        expires_at = None
        if expires_hours:
            expires_at = (datetime.now() + timedelta(hours=expires_hours)).isoformat()

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO shares (share_id, session_id, expires_at, max_access) VALUES (?, ?, ?, ?)",
                (share_id, session_id, expires_at, max_access)
            )
            await db.commit()

        return share_id

    async def get_session_id(self, share_id: str) -> Optional[str]:
        """获取分享对应的会话 ID

        Args:
            share_id: 分享 ID

        Returns:
            会话 ID，如果分享无效则返回 None

        Examples:
            >>> session_id = await db.get_session_id("share-abc-123")
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT session_id, expires_at FROM shares WHERE share_id = ?",
                (share_id,)
            ) as cursor:
                row = await cursor.fetchone()

                if not row:
                    return None

                session_id, expires_at_str = row

                # 检查是否过期
                if expires_at_str:
                    expires_at = datetime.fromisoformat(expires_at_str)
                    if datetime.now() > expires_at:
                        # 删除过期记录
                        await self.delete_share(share_id)
                        return None

                return session_id

    async def increment_access(self, share_id: str) -> bool:
        """增加访问计数

        Args:
            share_id: 分享 ID

        Returns:
            是否成功（未超过最大访问次数）

        Examples:
            >>> success = await db.increment_access("share-abc-123")
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT access_count, max_access, expires_at FROM shares WHERE share_id = ?",
                (share_id,)
            ) as cursor:
                row = await cursor.fetchone()

                if not row:
                    return False

                access_count, max_access, expires_at_str = row

                # 检查是否过期
                if expires_at_str:
                    expires_at = datetime.fromisoformat(expires_at_str)
                    if datetime.now() > expires_at:
                        await self.delete_share(share_id)
                        return False

                # 检查访问次数
                if max_access and access_count >= max_access:
                    return False

                # 增加计数
                await db.execute(
                    "UPDATE shares SET access_count = access_count + 1 WHERE share_id = ?",
                    (share_id,)
                )
                await db.commit()

                return True

    async def delete_share(self, share_id: str) -> None:
        """删除分享记录

        Args:
            share_id: 分享 ID

        Examples:
            >>> await db.delete_share("share-abc-123")
        """
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM shares WHERE share_id = ?",
                (share_id,)
            )
            await db.commit()

    async def cleanup_expired(self) -> int:
        """清理过期的分享记录

        Returns:
            删除的记录数

        Examples:
            >>> count = await db.cleanup_expired()
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM shares WHERE expires_at IS NOT NULL AND expires_at < ?",
                (datetime.now().isoformat(),)
            )
            await db.commit()

            return cursor.rowcount


__all__ = [
    "ShareDatabase",
]
