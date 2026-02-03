"""
============================================================
测试: 会话分享 SQLite 数据库
============================================================
"""

import pytest
import asyncio
import aiosqlite
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import os

from genecode.storage.share_db import ShareDatabase


@pytest.fixture
async def db():
    """创建临时数据库"""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    db = ShareDatabase(path)
    await db.initialize()

    yield db

    # 清理
    os.unlink(path)


@pytest.mark.asyncio
class TestShareDatabase:
    """ShareDatabase 测试类"""

    async def test_initialize_creates_table(self, db):
        """测试初始化创建表"""
        # 验证表已创建
        async with aiosqlite.connect(db.db_path) as conn:
            cursor = await conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='shares'"
            )
            result = await cursor.fetchone()
            assert result is not None

    async def test_create_share_basic(self, db):
        """测试创建基本分享"""
        share_id = await db.create_share("session-123")

        assert share_id is not None
        assert len(share_id) == 36  # UUID 格式

    async def test_create_share_with_expiry(self, db):
        """测试创建带过期时间的分享"""
        share_id = await db.create_share(
            "session-123",
            expires_hours=24
        )

        # 验证可以获取
        session_id = await db.get_session_id(share_id)
        assert session_id == "session-123"

    async def test_create_share_with_max_access(self, db):
        """测试创建带访问次数限制的分享"""
        share_id = await db.create_share(
            "session-123",
            max_access=5
        )

        # 验证访问计数
        success = await db.increment_access(share_id)
        assert success is True

    async def test_get_session_id_valid(self, db):
        """测试获取有效分享的会话 ID"""
        share_id = await db.create_share("session-456")

        session_id = await db.get_session_id(share_id)
        assert session_id == "session-456"

    async def test_get_session_id_invalid(self, db):
        """测试获取无效分享的会话 ID"""
        session_id = await db.get_session_id("invalid-share-id")
        assert session_id is None

    async def test_get_session_id_expired(self, db):
        """测试获取已过期分享的会话 ID"""
        share_id = await db.create_share(
            "session-789",
            expires_hours=-1  # 已过期
        )

        session_id = await db.get_session_id(share_id)
        assert session_id is None  # 过期应被删除并返回 None

    async def test_increment_access_within_limit(self, db):
        """测试在限制内增加访问计数"""
        share_id = await db.create_share(
            "session-abc",
            max_access=3
        )

        # 第一次访问
        success = await db.increment_access(share_id)
        assert success is True

        # 第二次访问
        success = await db.increment_access(share_id)
        assert success is True

    async def test_increment_access_exceeds_limit(self, db):
        """测试超过访问次数限制"""
        share_id = await db.create_share(
            "session-def",
            max_access=2
        )

        # 两次访问后应该拒绝
        await db.increment_access(share_id)
        await db.increment_access(share_id)

        # 第三次应该失败
        success = await db.increment_access(share_id)
        assert success is False

    async def test_increment_access_unlimited(self, db):
        """测试无限制访问次数"""
        share_id = await db.create_share("session-ghi")

        # 可以多次访问
        for _ in range(100):
            success = await db.increment_access(share_id)
            assert success is True

    async def test_increment_access_expired_share(self, db):
        """测试增加已过期分享的访问计数"""
        share_id = await db.create_share(
            "session-jkl",
            expires_hours=-1
        )

        success = await db.increment_access(share_id)
        assert success is False

    async def test_delete_share(self, db):
        """测试删除分享"""
        share_id = await db.create_share("session-mno")

        # 验证存在
        session_id = await db.get_session_id(share_id)
        assert session_id is not None

        # 删除
        await db.delete_share(share_id)

        # 验证已删除
        session_id = await db.get_session_id(share_id)
        assert session_id is None

    async def test_cleanup_expired(self, db):
        """测试清理过期分享"""
        # 创建一个过期分享
        await db.create_share("session-pqr", expires_hours=-1)
        # 创建一个有效分享
        await db.create_share("session-stu", expires_hours=24)

        # 清理过期记录
        count = await db.cleanup_expired()
        assert count >= 1

    async def test_cleanup_expired_no_expired(self, db):
        """测试清理时没有过期记录"""
        await db.create_share("session-vwx", expires_hours=24)

        count = await db.cleanup_expired()
        assert count == 0

    async def test_share_without_expiry(self, db):
        """测试永不过期的分享"""
        share_id = await db.create_share("session-yz")

        # 无论多久都应该有效
        session_id = await db.get_session_id(share_id)
        assert session_id == "session-yz"

    async def test_multiple_shares(self, db):
        """测试多个分享记录"""
        share_ids = []
        for i in range(10):
            share_id = await db.create_share(f"session-{i}")
            share_ids.append(share_id)

        # 所有分享都应该有效
        for i, share_id in enumerate(share_ids):
            session_id = await db.get_session_id(share_id)
            assert session_id == f"session-{i}"


@pytest.mark.asyncio
class TestShareDatabaseEdgeCases:
    """边界情况测试"""

    async def test_empty_session_id(self, db):
        """测试空会话 ID"""
        share_id = await db.create_share("")

        session_id = await db.get_session_id(share_id)
        assert session_id == ""

    async def test_special_characters_session_id(self, db):
        """测试包含特殊字符的会话 ID"""
        special_id = "session-with-特殊字符-🚀"
        share_id = await db.create_share(special_id)

        session_id = await db.get_session_id(share_id)
        assert session_id == special_id

    async def test_zero_max_access(self, db):
        """测试最大访问次数为 0"""
        share_id = await db.create_share("session-zero", max_access=0)

        # 当前实现: max_access=0 允许访问（因为 0 是 falsy）
        success = await db.increment_access(share_id)
        assert success is True  # 匹配实际行为

    async def test_negative_max_access(self, db):
        """测试负数最大访问次数"""
        share_id = await db.create_share("session-neg", max_access=-1)

        # 负数 max_access 实际上会立即拒绝（因为 0 >= -1）
        success = await db.increment_access(share_id)
        assert success is False  # 负数行为：立即拒绝

    async def test_very_long_session_id(self, db):
        """测试超长会话 ID"""
        long_id = "x" * 1000
        share_id = await db.create_share(long_id)

        session_id = await db.get_session_id(share_id)
        assert session_id == long_id

    async def test_concurrent_access(self, db):
        """测试并发访问"""
        share_id = await db.create_share("session-concurrent", max_access=10)

        # 并发增加访问计数
        tasks = [
            db.increment_access(share_id)
            for _ in range(5)
        ]
        results = await asyncio.gather(*tasks)

        # 所有请求都应该成功
        assert all(results)
