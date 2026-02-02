"""
============================================================
GeneCode - ACP REST API 路由单元测试
============================================================

【测试范围】
    1. 初始化端点
    2. 会话管理端点
    3. Prompt 端点
    4. 取消端点
    5. 工具列表端点

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from unittest.mock import AsyncMock, MagicMock, patch
from typing import AsyncIterator


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def app():
    """创建测试应用"""
    from genecode.server.routes.acp import router

    app = FastAPI()
    app.include_router(router)
    return app


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_acp_agent():
    """创建 Mock ACP Agent"""
    from genecode.acp.types import (
        InitializeResponse,
        NewSessionResponse,
        LoadSessionResponse,
        ACPSessionState,
        PromptResponse
    )

    agent = MagicMock()

    # Mock initialize - 返回正确的 InitializeResponse 结构
    init_response = InitializeResponse(
        server_name="GeneCode",
        server_version="0.2.0",
        capabilities={"chat": True, "tools": True}
    )
    agent.initialize = AsyncMock(return_value=init_response)

    # Mock new_session - 返回正确的 NewSessionResponse 结构
    state = ACPSessionState(
        id="new-session-123",
        cwd="/workspace",
        model={"provider": "anthropic", "model": "claude-sonnet-4"},
        mode_id="build"
    )
    new_session_response = NewSessionResponse(
        session_id="new-session-123",
        state=state
    )
    agent.new_session = AsyncMock(return_value=new_session_response)

    # Mock load_session - 返回正确的 LoadSessionResponse 结构
    session_state = ACPSessionState(
        id="existing-session",
        cwd="/workspace",
        model={"provider": "anthropic", "model": "claude-sonnet-4"},
        mode_id="plan"
    )
    load_session_response = LoadSessionResponse(
        session_id="existing-session",
        session=session_state
    )
    agent.load_session = AsyncMock(return_value=load_session_response)

    # Mock set_session_model
    agent.set_session_model = AsyncMock()

    # Mock set_session_mode
    agent.set_session_mode = AsyncMock()

    # Mock prompt - 返回带有 content 属性的 PromptResponse
    class MockAsyncIterator:
        async def __aiter__(self):
            yield "Hello"
            yield " World"

    class MockPromptResponse:
        def __init__(self):
            self.content = MockAsyncIterator()

    agent.prompt = AsyncMock(return_value=MockPromptResponse())

    # Mock cancel
    agent.cancel = AsyncMock()

    return agent


# ============================================================
# 测试初始化端点 (Test Initialize Endpoint)
# ============================================================

class TestInitializeEndpoint:
    """初始化端点测试"""

    def test_initialize_with_mock_agent(self, app, mock_acp_agent):
        """测试使用 Mock Agent 的初始化"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.post("/acp/initialize", json={
            "client_name": "test-client",
            "client_version": "1.0.0"
        })

        assert response.status_code == 200

    def test_initialize_handles_exception(self, app):
        """测试初始化异常处理"""
        async def failing_agent():
            agent = MagicMock()
            agent.initialize = AsyncMock(side_effect=Exception("Test error"))
            return agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = failing_agent

        client = TestClient(app)
        response = client.post("/acp/initialize", json={
            "client_name": "test-client",
            "client_version": "1.0.0"
        })

        assert response.status_code == 500


# ============================================================
# 测试会话管理端点 (Test Session Endpoints)
# ============================================================

class TestSessionEndpoints:
    """会话管理端点测试"""

    def test_new_session_endpoint(self, app, mock_acp_agent):
        """测试创建新会话"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.post("/acp/sessions", json={
            "cwd": "/workspace",
            "mcp_servers": [],
            "model": {"provider": "anthropic", "model": "claude-sonnet-4"}
        })

        assert response.status_code == 200

    def test_load_session_endpoint(self, app, mock_acp_agent):
        """测试加载会话"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.get("/acp/sessions/test-session-123")

        assert response.status_code == 200

    def test_load_session_not_found(self, app):
        """测试加载不存在的会话"""
        async def failing_agent():
            agent = MagicMock()
            agent.load_session = AsyncMock(side_effect=ValueError("Session not found"))
            return agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = failing_agent

        client = TestClient(app)
        response = client.get("/acp/sessions/nonexistent")

        assert response.status_code == 404

    def test_set_session_model_endpoint(self, app, mock_acp_agent):
        """测试设置会话模型"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.put("/acp/sessions/test-123/model", json={
            "session_id": "test-123",
            "model": {
                "provider": "anthropic",
                "model": "claude-opus-4"
            }
        })

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    def test_set_session_mode_endpoint(self, app, mock_acp_agent):
        """测试设置会话模式"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.put("/acp/sessions/test-123/mode", json={
            "session_id": "test-123",
            "mode_id": "plan"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"


# ============================================================
# 测试 Prompt 端点 (Test Prompt Endpoint)
# ============================================================

class TestPromptEndpoint:
    """Prompt 端点测试"""

    def test_prompt_streaming(self, app, mock_acp_agent):
        """测试流式 Prompt"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.post(
            "/acp/sessions/test-123/prompt",
            json={
                "session_id": "test-123",
                "content": "Hello",
                "stream": True
            }
        )

        assert response.status_code == 200

    def test_prompt_non_streaming(self, app, mock_acp_agent):
        """测试非流式 Prompt"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.post(
            "/acp/sessions/test-123/prompt",
            json={
                "session_id": "test-123",
                "content": "Hello",
                "stream": False
            }
        )

        assert response.status_code == 200

    def test_prompt_session_not_found(self, app):
        """测试 Prompt 时会话不存在"""
        async def failing_agent():
            agent = MagicMock()
            agent.prompt = AsyncMock(side_effect=ValueError("Session not found"))
            return agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = failing_agent

        client = TestClient(app)
        response = client.post(
            "/acp/sessions/nonexistent/prompt",
            json={
                "session_id": "nonexistent",
                "content": "Hello"
            }
        )

        assert response.status_code == 404


# ============================================================
# 测试取消端点 (Test Cancel Endpoint)
# ============================================================

class TestCancelEndpoint:
    """取消端点测试"""

    def test_cancel_endpoint(self, app, mock_acp_agent):
        """测试取消操作"""
        async def override_get_agent():
            return mock_acp_agent

        from genecode.server.routes.acp import get_acp_agent
        app.dependency_overrides[get_acp_agent] = override_get_agent

        client = TestClient(app)
        response = client.post(
            "/acp/sessions/test-123/cancel",
            json={
                "session_id": "test-123",
                "reason": "User cancelled"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "cancelled"


# ============================================================
# 测试工具列表端点 (Test Tools Endpoint)
# ============================================================

class TestToolsEndpoint:
    """工具列表端点测试"""

    def test_list_tools_endpoint(self, app):
        """测试获取工具列表"""
        client = TestClient(app)
        response = client.get("/acp/tools")

        assert response.status_code == 200
        tools = response.json()
        assert isinstance(tools, list)


# ============================================================
# 测试路由器 (Test Router)
# ============================================================

class TestRouter:
    """路由器测试"""

    def test_router_exists(self):
        """测试路由器存在"""
        from genecode.server.routes.acp import router

        assert router is not None
        assert router.prefix == ""

    def test_router_has_routes(self):
        """测试路由器有路由"""
        from genecode.server.routes.acp import router

        routes = [route.path for route in router.routes]
        assert len(routes) > 0

    def test_router_has_all_endpoints(self):
        """测试路由器包含所有端点"""
        from genecode.server.routes.acp import router

        paths = [route.path for route in router.routes]

        # 检查关键端点
        assert any("/acp/initialize" in path for path in paths)
        assert any("/acp/sessions" in path for path in paths)
        assert any("/acp/tools" in path for path in paths)


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
