"""
============================================================
测试: 会话分享管理 (SessionShare)
============================================================
"""

import pytest
from datetime import datetime, timedelta
from genecode.session.share import SessionShare, SessionShareManager


@pytest.mark.asyncio
class TestSessionShare:
    """SessionShare 测试类"""

    def test_is_valid_no_expiry_no_limit(self):
        """测试无过期无限制的分享"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=None,
            access_count=0,
            max_access=None
        )

        assert share.is_valid() is True

    def test_is_valid_with_future_expiry(self):
        """测试未来过期的分享"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=datetime.now() + timedelta(hours=24),
            access_count=0,
            max_access=None
        )

        assert share.is_valid() is True

    def test_is_valid_expired(self):
        """测试已过期的分享"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=datetime.now() - timedelta(hours=1),
            access_count=0,
            max_access=None
        )

        assert share.is_valid() is False

    def test_is_valid_with_access_limit(self):
        """测试有访问限制的分享"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=None,
            access_count=2,
            max_access=5
        )

        assert share.is_valid() is True

    def test_is_valid_exceeds_access_limit(self):
        """测试超过访问限制的分享"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=None,
            access_count=5,
            max_access=5
        )

        assert share.is_valid() is False

    def test_is_valid_both_expired_and_limit(self):
        """测试同时过期和超过限制"""
        share = SessionShare(
            url="https://example.com/share/123",
            created_at=datetime.now(),
            expires_at=datetime.now() - timedelta(hours=1),
            access_count=10,
            max_access=5
        )

        assert share.is_valid() is False


@pytest.mark.asyncio
class TestSessionShareManager:
    """SessionShareManager 测试类"""

    async def test_create_share_basic(self):
        """测试创建基本分享"""
        manager = SessionShareManager()
        share = await manager.create_share("session-123")

        assert share.url is not None
        assert "https://genecode.ai/share/" in share.url
        assert share.created_at is not None
        assert share.expires_at is None
        assert share.access_count == 0
        assert share.max_access is None

    async def test_create_share_with_expiry(self):
        """测试创建带过期时间的分享"""
        manager = SessionShareManager()
        share = await manager.create_share("session-123", expires_hours=24)

        assert share.expires_at is not None
        assert share.expires_at > datetime.now()
        assert share.expires_at < datetime.now() + timedelta(hours=25)

    async def test_create_share_with_max_access(self):
        """测试创建带访问限制的分享"""
        manager = SessionShareManager()
        share = await manager.create_share("session-123", max_access=10)

        assert share.max_access == 10

    async def test_get_shared_session_valid(self):
        """测试获取有效分享的会话"""
        manager = SessionShareManager()
        share = await manager.create_share("session-target")

        # 提取 share_id
        share_id = share.url.split("/")[-1]

        session_id = await manager.get_shared_session(share_id)

        assert session_id == "session-target"

    async def test_get_shared_session_invalid_id(self):
        """测试获取无效分享 ID"""
        manager = SessionShareManager()

        session_id = await manager.get_shared_session("invalid-id")

        assert session_id is None

    async def test_get_shared_session_expired(self):
        """测试获取已过期的分享"""
        manager = SessionShareManager()
        share = await manager.create_share("session-expired", expires_hours=-1)

        share_id = share.url.split("/")[-1]
        session_id = await manager.get_shared_session(share_id)

        # 过期应该返回 None
        assert session_id is None

    async def test_multiple_shares(self):
        """测试多个分享"""
        manager = SessionShareManager()

        share1 = await manager.create_share("session-1")
        share2 = await manager.create_share("session-2")
        share3 = await manager.create_share("session-3")

        # 所有分享应该有不同 URL
        assert share1.url != share2.url
        assert share2.url != share3.url

        # 提取 ID 并验证
        id1 = share1.url.split("/")[-1]
        id2 = share2.url.split("/")[-1]
        id3 = share3.url.split("/")[-1]

        assert await manager.get_shared_session(id1) == "session-1"
        assert await manager.get_shared_session(id2) == "session-2"
        assert await manager.get_shared_session(id3) == "session-3"

    async def test_expired_share_removed(self):
        """测试过期分享被移除"""
        manager = SessionShareManager()

        share = await manager.create_share("session-test", expires_hours=-1)
        share_id = share.url.split("/")[-1]

        # 第一次获取会话（过期，应删除）
        await manager.get_shared_session(share_id)

        # 第二次获取应该不存在
        session_id = await manager.get_shared_session(share_id)
        assert session_id is None

    async def test_share_with_far_future_expiry(self):
        """测试很远未来的过期时间"""
        manager = SessionShareManager()
        share = await manager.create_share("session-future", expires_hours=8760)  # 1 年

        assert share.is_valid()

    async def test_zero_max_access(self):
        """测试最大访问次数为 0"""
        manager = SessionShareManager()
        share = await manager.create_share("session-zero", max_access=0)

        # 创建时有效，但任何访问都会超过
        assert share.is_valid()

    async def test_large_max_access(self):
        """测试很大的访问次数限制"""
        manager = SessionShareManager()
        share = await manager.create_share("session-large", max_access=1000000)

        assert share.max_access == 1000000


@pytest.mark.asyncio
class TestSessionShareManagerIntegration:
    """集成测试"""

    async def test_full_share_lifecycle(self):
        """测试完整的分享生命周期"""
        manager = SessionShareManager()

        # 1. 创建分享
        share = await manager.create_share("session-lifecycle", expires_hours=24, max_access=5)

        assert share.is_valid()

        # 2. 获取会话 ID
        share_id = share.url.split("/")[-1]
        session_id = await manager.get_shared_session(share_id)
        assert session_id == "session-lifecycle"

        # 3. 模拟访问（这里只是概念测试）
        # 实际的访问计数会在 ShareDatabase 中处理

    async def test_create_many_shares_performance(self):
        """测试创建大量分享的性能"""
        manager = SessionShareManager()

        import time
        start = time.time()

        for i in range(100):
            await manager.create_share(f"session-{i}")

        elapsed = time.time() - start

        # 应该很快（< 1 秒）
        assert elapsed < 1.0
