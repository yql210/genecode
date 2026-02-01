"""
============================================================
ACP Agent 测试
============================================================
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from genecode.acp.agent import (
    ACPAgent,
    GeneCodeACPAgent,
    get_acp_agent,
)
from genecode.acp.types import (
    InitializeRequest,
    InitializeResponse,
    NewSessionRequest,
    PromptRequest,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
    ModelConfig,
)


class TestGeneCodeACPAgent:
    """测试 GeneCode ACP Agent 实现"""

    @pytest.fixture
    def clean_acp_agent(self):
        """清理全局 ACP Agent"""
        import genecode.acp.agent
        original = getattr(genecode.acp.agent, '_agent', None)
        genecode.acp.agent._agent = None
        yield
        genecode.acp.agent._agent = original

    @pytest.fixture
    def agent(self, clean_cache, clean_acp_agent):
        """创建 ACP Agent 实例"""
        return GeneCodeACPAgent()

    @pytest.mark.asyncio
    async def test_initialize(self, agent):
        """测试初始化"""
        request = InitializeRequest(
            client_name="test-client",
            client_version="1.0.0",
            capabilities={}
        )

        response = await agent.initialize(request)

        assert isinstance(response, InitializeResponse)
        assert response.server_name == "genecode"
        assert response.server_version == "0.3.0"
        assert "tools" in response.capabilities
        assert "models" in response.capabilities

    @pytest.mark.asyncio
    async def test_initialize_with_capabilities(self, agent):
        """测试带客户端能力的初始化"""
        request = InitializeRequest(
            client_name="test-client",
            client_version="1.0.0",
            capabilities={"streaming": True}
        )

        response = await agent.initialize(request)

        assert response.server_name == "genecode"
        assert "streaming" in response.capabilities["features"]

    @pytest.mark.asyncio
    async def test_new_session(self, agent):
        """测试创建新会话"""
        request = NewSessionRequest(
            cwd="/test/project",
            mcp_servers=[],
            model=None
        )

        response = await agent.new_session(request)

        assert response.session_id is not None
        assert response.state.cwd == "/test/project"

    @pytest.mark.asyncio
    async def test_new_session_with_model(self, agent):
        """测试创建带模型的会话"""
        model = ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
        request = NewSessionRequest(
            cwd="/test/project",
            model=model
        )

        response = await agent.new_session(request)

        assert response.state.model is not None
        assert response.state.model["provider"] == "anthropic"

    @pytest.mark.asyncio
    async def test_set_session_model(self, agent):
        """测试设置会话模型"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 设置模型
        model = ModelConfig(
            provider="anthropic",
            model="claude-opus-4"
        )
        set_request = SetSessionModelRequest(
            session_id=create_response.session_id,
            model=model
        )

        await agent.set_session_model(set_request)

    @pytest.mark.asyncio
    async def test_set_session_mode(self, agent):
        """测试设置会话模式"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 设置模式
        set_request = SetSessionModeRequest(
            session_id=create_response.session_id,
            mode_id="plan"
        )

        await agent.set_session_mode(set_request)

    @pytest.mark.asyncio
    async def test_cancel(self, agent):
        """测试取消操作"""
        # 先创建会话
        create_request = NewSessionRequest(cwd="/test/project")
        create_response = await agent.new_session(create_request)

        # 取消
        cancel_request = CancelNotification(
            session_id=create_response.session_id,
            reason="测试取消"
        )

        await agent.cancel(cancel_request)

    def test_get_tool_capabilities(self, agent):
        """测试获取工具能力"""
        capabilities = agent._get_tool_capabilities()

        assert isinstance(capabilities, list)
        for tool in capabilities:
            assert "name" in tool
            assert "description" in tool
            assert "kind" in tool

    def test_get_model_capabilities(self, agent):
        """测试获取模型能力"""
        capabilities = agent._get_model_capabilities()

        assert isinstance(capabilities, list)
        assert len(capabilities) > 0
        assert "provider" in capabilities[0]
        assert "models" in capabilities[0]

    def test_get_mode_capabilities(self, agent):
        """测试获取模式能力"""
        capabilities = agent._get_mode_capabilities()

        assert isinstance(capabilities, list)
        mode_ids = [m["id"] for m in capabilities]
        assert "default" in mode_ids
        assert "build" in mode_ids
        assert "plan" in mode_ids


class TestGetACPAgent:
    """测试获取 ACP Agent 单例"""

    def test_get_acp_agent_singleton(self, clean_cache):
        """测试单例模式"""
        import genecode.acp.agent
        genecode.acp.agent._agent = None

        agent1 = get_acp_agent()
        agent2 = get_acp_agent()

        assert agent1 is agent2
