"""
============================================================
ACP 会话管理测试
============================================================
"""

import pytest
from datetime import datetime
from genecode.acp.session import (
    ACPSession,
    ACPSessionManager,
    ACPSessionNotFoundError,
    get_acp_session_manager,
)
from genecode.acp.types import (
    NewSessionRequest,
    LoadSessionRequest,
    ModelConfig,
    McpServerConfig,
)
from genecode.session import get_session_manager


class TestACPSession:
    """测试 ACP 会话装饰器"""

    @pytest.fixture
    def mock_session(self, clean_cache):
        """创建 mock 会话"""
        from genecode.session import Session
        return Session(
            project_path="/test/project",
            agent_name="default"
        )

    def test_create_acp_session(self, mock_session):
        """测试创建 ACP 会话装饰器"""
        acp_session = ACPSession(mock_session)
        assert acp_session.id == mock_session.id
        assert acp_session.mcp_servers == []
        assert acp_session.model is None
        assert acp_session.mode_id is None

    def test_mcp_servers_property(self, mock_session):
        """测试 MCP 服务器属性"""
        acp_session = ACPSession(mock_session)
        mcp_config = McpServerConfig(name="test-server")
        acp_session.mcp_servers = [mcp_config]

        assert len(acp_session.mcp_servers) == 1
        assert acp_session.mcp_servers[0].name == "test-server"

    def test_model_property(self, mock_session):
        """测试模型属性"""
        acp_session = ACPSession(mock_session)
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        acp_session.model = model

        assert acp_session.model is not None
        assert acp_session.model.provider == "anthropic"

    def test_mode_id_property(self, mock_session):
        """测试模式 ID 属性"""
        acp_session = ACPSession(mock_session)
        acp_session.mode_id = "plan"

        assert acp_session.mode_id == "plan"

    def test_to_acp_state(self, mock_session):
        """测试转换为 ACP 状态"""
        acp_session = ACPSession(mock_session)
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        acp_session.model = model

        state = acp_session.to_acp_state()

        assert state.id == mock_session.id
        assert state.cwd == mock_session.project_path
        assert state.model is not None
        assert state.model["provider"] == "anthropic"


class TestACPSessionManager:
    """测试 ACP 会话管理器"""

    @pytest.fixture
    def manager(self, clean_cache):
        """创建会话管理器"""
        return ACPSessionManager()

    def test_create_session(self, manager):
        """测试创建会话"""
        request = NewSessionRequest(
            cwd="/test/project",
            mcp_servers=[],
            model=None
        )

        import asyncio
        response = asyncio.run(manager.create_session(request))

        assert response.session_id is not None
        assert response.state.cwd == "/test/project"

    def test_create_session_with_model(self, manager):
        """测试创建带模型配置的会话"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = NewSessionRequest(
            cwd="/test/project",
            model=model
        )

        import asyncio
        response = asyncio.run(manager.create_session(request))

        assert response.state.model is not None
        assert response.state.model["provider"] == "anthropic"

    def test_load_session_not_found(self, manager):
        """测试加载不存在的会话"""
        request = LoadSessionRequest(session_id="non-existent")

        import asyncio
        with pytest.raises(ACPSessionNotFoundError):
            asyncio.run(manager.load_session(request))

    def test_set_model(self, manager):
        """测试设置模型"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        import asyncio
        create_response = asyncio.run(manager.create_session(create_request))
        session_id = create_response.session_id

        # 设置模型
        model = ModelConfig(
            provider="anthropic",
            model="claude-opus-4"
        )
        asyncio.run(manager.set_model(session_id, model))

        # 验证
        acp_session = manager.get_session(session_id)
        assert acp_session.model is not None
        assert acp_session.model.model == "claude-opus-4"

    def test_set_mode(self, manager):
        """测试设置模式"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        import asyncio
        create_response = asyncio.run(manager.create_session(create_request))
        session_id = create_response.session_id

        # 设置模式
        asyncio.run(manager.set_mode(session_id, "plan"))

        # 验证
        acp_session = manager.get_session(session_id)
        assert acp_session.mode_id == "plan"

    def test_get_session_not_found(self, manager):
        """测试获取不存在的会话"""
        with pytest.raises(ACPSessionNotFoundError):
            manager.get_session("non-existent")


class TestACPSessionManagerSingleton:
    """测试 ACP 会话管理器单例"""

    def test_get_acp_session_manager(self, clean_cache):
        """测试获取全局会话管理器"""
        manager1 = get_acp_session_manager()
        manager2 = get_acp_session_manager()

        assert manager1 is manager2
