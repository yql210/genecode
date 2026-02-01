"""
============================================================
GeneCode - 会话管理模块测试
============================================================

【测试范围】
    1. 消息模型
    2. 会话模型
    3. 会话管理器
    4. 全局会话管理器

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

from genecode.session import (
    Message,
    Session,
    SessionManager,
    get_session_manager,
    _global_manager,
)


# ============================================================
# 测试消息模型 (Test Message Model)
# ============================================================

class TestMessage:
    """Message 测试"""

    def test_create_message(self):
        """测试创建消息

        【测试目标】验证消息模型创建
        """
        message = Message(
            role="user",
            content="Hello, World!"
        )

        assert message.role == "user"
        assert message.content == "Hello, World!"
        assert isinstance(message.id, str)
        assert isinstance(message.created_at, datetime)

    def test_message_with_metadata(self):
        """测试带元数据的消息

        【测试场景】
            - 消息包含额外的元数据
            - 元数据应该正确存储
        """
        message = Message(
            role="assistant",
            content="Response",
            metadata={"token_count": 10, "model": "claude"}
        )

        assert message.metadata["token_count"] == 10
        assert message.metadata["model"] == "claude"

    def test_to_llm_format(self):
        """测试转换为 LLM 格式

        【测试目标】验证格式转换正确
        """
        message = Message(
            role="user",
            content="Test message"
        )

        llm_format = message.to_llm_format()

        assert llm_format == {
            "role": "user",
            "content": "Test message"
        }
        assert "id" not in llm_format
        assert "created_at" not in llm_format


# ============================================================
# 测试会话模型 (Test Session Model)
# ============================================================

class TestSession:
    """Session 测试"""

    def test_create_session(self):
        """测试创建会话

        【测试目标】验证会话模型创建
        """
        session = Session(
            project_path="/home/user/project",
            agent_name="build"
        )

        assert session.project_path == "/home/user/project"
        assert session.agent_name == "build"
        assert isinstance(session.id, str)
        assert session.messages == []
        assert isinstance(session.created_at, datetime)
        assert isinstance(session.updated_at, datetime)

    def test_add_message(self):
        """测试添加消息

        【测试目标】验证消息被添加到会话
        """
        session = Session(
            project_path="/home/user/project"
        )

        message = Message(role="user", content="Hello")
        session.add_message(message)

        assert len(session.messages) == 1
        assert session.messages[0] == message

    def test_add_message_updates_timestamp(self):
        """测试添加消息更新时间戳

        【测试目标】验证 updated_at 在添加消息时更新
        """
        session = Session(
            project_path="/home/user/project"
        )

        original_time = session.updated_at

        # 等待一小段时间确保时间不同
        import time
        time.sleep(0.01)

        session.add_message(Message(role="user", content="Test"))

        assert session.updated_at > original_time

    def test_get_messages_all(self):
        """测试获取所有消息

        【测试场景】
            - 会话有多条消息
            - 应该返回所有消息
        """
        session = Session(project_path="/home/user/project")

        session.add_message(Message(role="user", content="Message 1"))
        session.add_message(Message(role="assistant", content="Response 1"))
        session.add_message(Message(role="user", content="Message 2"))

        messages = session.get_messages()

        assert len(messages) == 3

    def test_get_messages_by_role(self):
        """测试按角色获取消息

        【测试场景】
            - 只获取用户消息
            - 应该过滤掉助手消息
        """
        session = Session(project_path="/home/user/project")

        session.add_message(Message(role="user", content="Message 1"))
        session.add_message(Message(role="assistant", content="Response 1"))
        session.add_message(Message(role="user", content="Message 2"))

        user_messages = session.get_messages(role="user")

        assert len(user_messages) == 2
        assert all(m.role == "user" for m in user_messages)

    def test_get_messages_with_limit(self):
        """测试限制消息数量

        【测试场景】
            - 获取最近的 N 条消息
            - 应该返回最新的消息
        """
        session = Session(project_path="/home/user/project")

        for i in range(5):
            session.add_message(Message(role="user", content=f"Message {i}"))

        recent = session.get_messages(limit=3)

        assert len(recent) == 3
        assert recent[0].content == "Message 2"
        assert recent[1].content == "Message 3"
        assert recent[2].content == "Message 4"

    def test_to_llm_messages(self):
        """测试转换为 LLM 格式

        【测试目标】验证所有消息都被转换
        """
        session = Session(project_path="/home/user/project")

        session.add_message(Message(role="user", content="Hello"))
        session.add_message(Message(role="assistant", content="Hi there"))

        llm_messages = session.to_llm_messages()

        assert len(llm_messages) == 2
        assert llm_messages[0]["role"] == "user"
        assert llm_messages[0]["content"] == "Hello"
        assert llm_messages[1]["role"] == "assistant"
        assert llm_messages[1]["content"] == "Hi there"


# ============================================================
# 测试会话管理器 (Test Session Manager)
# ============================================================

class TestSessionManager:
    """SessionManager 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证管理器正确初始化
        """
        manager = SessionManager()

        assert manager._sessions == {}

    def test_create_session(self):
        """测试创建会话

        【测试目标】验证会话被创建并存储
        """
        manager = SessionManager()

        session = manager.create_session(
            project_path="/home/user/project",
            agent_name="build"
        )

        assert session.id in manager._sessions
        assert manager._sessions[session.id] == session
        assert session.project_path == "/home/user/project"
        assert session.agent_name == "build"

    def test_get_session(self):
        """测试获取会话

        【测试目标】验证可以检索已创建的会话
        """
        manager = SessionManager()

        session = manager.create_session("/home/user/project")
        retrieved = manager.get_session(session.id)

        assert retrieved is session
        assert retrieved.id == session.id

    def test_get_nonexistent_session(self):
        """测试获取不存在的会话

        【测试目标】验证返回 None
        """
        manager = SessionManager()

        result = manager.get_session("nonexistent-id")

        assert result is None

    def test_get_or_create_existing(self):
        """测试获取或创建 - 已存在

        【测试场景】
            - 会话已存在
            - 应该返回现有会话
        """
        manager = SessionManager()

        session = manager.create_session("/home/user/project")
        result = manager.get_or_create_session(
            session.id,
            "/other/path"  # 应该被忽略
        )

        assert result is session
        assert result.project_path == "/home/user/project"

    def test_get_or_create_new(self):
        """测试获取或创建 - 不存在

        【测试场景】
            - 会话不存在
            - 应该创建新会话
        """
        manager = SessionManager()

        session_id = "custom-session-id"
        result = manager.get_or_create_session(
            session_id,
            "/home/user/project",
            "build"
        )

        assert result.id == session_id
        assert result.project_path == "/home/user/project"
        assert result.agent_name == "build"
        assert session_id in manager._sessions

    def test_add_message(self):
        """测试添加消息到会话

        【测试目标】验证消息被添加到正确会话
        """
        manager = SessionManager()

        session = manager.create_session("/home/user/project")
        message = Message(role="user", content="Test message")

        success = manager.add_message(session.id, message)

        assert success is True
        assert len(session.messages) == 1
        assert session.messages[0] == message

    def test_add_message_to_nonexistent_session(self):
        """测试向不存在的会话添加消息

        【测试目标】验证返回 False
        """
        manager = SessionManager()

        message = Message(role="user", content="Test")
        success = manager.add_message("nonexistent", message)

        assert success is False

    def test_list_sessions(self):
        """测试列出所有会话

        【测试目标】验证会话按创建时间倒序返回
        """
        manager = SessionManager()

        session1 = manager.create_session("/path1")
        import time
        time.sleep(0.01)
        session2 = manager.create_session("/path2")

        sessions = manager.list_sessions()

        assert len(sessions) == 2
        assert sessions[0] is session2  # 最新的在前
        assert sessions[1] is session1

    def test_list_sessions_empty(self):
        """测试列出空会话列表

        【测试目标】验证返回空列表
        """
        manager = SessionManager()

        sessions = manager.list_sessions()

        assert sessions == []

    def test_delete_session(self):
        """测试删除会话

        【测试目标】验证会话被删除
        """
        manager = SessionManager()

        session = manager.create_session("/home/user/project")
        session_id = session.id

        success = manager.delete_session(session_id)

        assert success is True
        assert session_id not in manager._sessions
        assert manager.get_session(session_id) is None

    def test_delete_nonexistent_session(self):
        """测试删除不存在的会话

        【测试目标】验证返回 False
        """
        manager = SessionManager()

        success = manager.delete_session("nonexistent")

        assert success is False

    def test_session_exists(self):
        """测试检查会话是否存在

        【测试目标】验证存在性检查
        """
        manager = SessionManager()

        session = manager.create_session("/home/user/project")

        assert manager.session_exists(session.id) is True
        assert manager.session_exists("nonexistent") is False


# ============================================================
# 测试全局会话管理器 (Test Global Session Manager)
# ============================================================

class TestGetSessionManager:
    """get_session_manager 测试"""

    def test_get_session_manager_singleton(self):
        """测试单例模式

        【测试目标】验证多次调用返回同一实例
        """
        import genecode.session

        # 重置全局变量
        genecode.session._global_manager = None

        manager1 = get_session_manager()
        manager2 = get_session_manager()

        assert manager1 is manager2

    def test_get_session_manager_initializes(self):
        """测试初始化

        【测试目标】验证首次调用创建实例
        """
        import genecode.session

        # 重置全局变量
        genecode.session._global_manager = None

        manager = get_session_manager()

        assert isinstance(manager, SessionManager)


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
