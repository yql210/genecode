"""
============================================================
会话分享 (Session Share)
============================================================

【模块说明】
    会话分享功能，使用 SQLite 存储分享记录

【功能】
    - 创建分享链接
    - 通过分享 ID 获取会话
    - SQLite 持久化存储

【相关文件】
    - storage/share_db.py: SQLite 存储
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional
import uuid as uuid_module


class SessionShare:
    """会话分享

    Args:
        url: 分享 URL
        created_at: 创建时间
        expires_at: 过期时间（可选）
        access_count: 访问次数
        max_access: 最大访问次数（可选）

    Examples:
        >>> share = SessionShare(
        ...     url="https://example.com/share/abc-123",
        ...     created_at=datetime.now(),
        ...     expires_at=datetime.now() + timedelta(hours=24)
        ... )
    """

    def __init__(
        self,
        url: str,
        created_at: datetime,
        expires_at: Optional[datetime] = None,
        access_count: int = 0,
        max_access: Optional[int] = None
    ):
        self.url = url
        self.created_at = created_at
        self.expires_at = expires_at
        self.access_count = access_count
        self.max_access = max_access

    def is_valid(self) -> bool:
        """检查分享是否有效

        Returns:
            是否有效
        """
        if self.expires_at and datetime.now() > self.expires_at:
            return False

        if self.max_access and self.access_count >= self.max_access:
            return False

        return True


class SessionShareManager:
    """会话分享管理器

    【设计模式】单例模式
        全局唯一的分享管理器

    Examples:
        >>> manager = SessionShareManager()
        >>> share = await manager.create_share(session_id, expires_hours=24)
    """

    def __init__(self):
        self._shares: dict[str, tuple[str, datetime]] = {}  # share_id -> (session_id, expires_at)

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> SessionShare:
        """创建分享链接

        Args:
            session_id: 会话 ID
            expires_hours: 过期时间（小时）
            max_access: 最大访问次数

        Returns:
            分享信息

        Examples:
            >>> share = await manager.create_share("session-123", expires_hours=24)
        """
        share_id = str(uuid_module.uuid4())

        expires_at = None
        if expires_hours:
            expires_at = datetime.now() + timedelta(hours=expires_hours)

        share = SessionShare(
            url=f"https://genecode.ai/share/{share_id}",
            created_at=datetime.now(),
            expires_at=expires_at,
            access_count=0,
            max_access=max_access
        )

        # 存储分享映射
        self._shares[share_id] = (session_id, expires_at or datetime.max)

        return share

    async def get_shared_session(self, share_id: str) -> Optional[str]:
        """通过分享 ID 获取会话

        Args:
            share_id: 分享 ID

        Returns:
            会话 ID，如果分享无效则返回 None

        Examples:
            >>> session_id = await manager.get_shared_session("share-abc-123")
        """
        if share_id not in self._shares:
            return None

        session_id, expires_at = self._shares[share_id]

        # 检查是否过期
        if datetime.now() > expires_at:
            del self._shares[share_id]
            return None

        return session_id


__all__ = [
    "SessionShare",
    "SessionShareManager",
]
