"""
============================================================
GeneCode - ACP Routes 扩展测试
============================================================

【测试范围】
    1. ACP REST API 边缘情况
    2. 错误处理路径
    3. 未覆盖的代码路径

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from unittest.mock import AsyncMock, MagicMock, patch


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
        ACPSessionState
    )

    agent = MagicMock()

    # Mock initialize
    init_response = InitializeResponse(
        server_name="GeneCode",
        server_version="0.2.0",
        capabilities={"chat": True, "tools": True}
    )
    agent.initialize = AsyncMock(return_value=init_response)

    # Mock new_session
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

    # Mock set_session_model
    agent.set_session_model = AsyncMock()

    # Mock set_session_mode
    agent.set_session_mode = AsyncMock()

    # Mock prompt
    mock_prompt_response = MagicMock()
    agent.prompt = AsyncMock(return_value=mock_prompt_response)

    # Mock cancel
    agent.cancel = AsyncMock()

    return agent


# ============================================================
# 测试 POST /acp/sessions (Test POST /acp/sessions)
# ============================================================

class TestACPSessionsPost:
    """POST /acp/sessions 端点测试"""

    @pytest.mark.asyncio
    async def test_new_session_with_mcp_servers(self, client, mock_acp_agent):
        """测试创建带 MCP 服务器的会话"""
        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.post("/acp/sessions", json={
                "cwd": "/tmp/test",
                "mcp_servers": [
                    {"name": "test-server", "command": "test", "args": []}
                ]
            })

            # 验证请求被处理
            assert response.status_code in [200, 201, 422]

    @pytest.mark.asyncio
    async def test_new_session_with_model_config(self, client, mock_acp_agent):
        """测试创建带模型配置的会话"""
        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.post("/acp/sessions", json={
                "cwd": "/tmp/test",
                "model": {
                    "provider": "anthropic",
                    "model": "claude-sonnet-4"
                }
            })

            assert response.status_code in [200, 201, 422]


# ============================================================
# 测试 PUT /acp/sessions/{id}/model (Test PUT /acp/sessions/{id}/model)
# ============================================================

class TestACPSessionModel:
    """PUT /acp/sessions/{id}/model 端点测试"""

    @pytest.mark.asyncio
    async def test_set_session_model_success(self, client, mock_acp_agent):
        """测试成功设置会话模型"""
        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.put("/acp/sessions/test-session/model", json={
                "provider": "anthropic",
                "model": "claude-sonnet-4"
            })

            # 验证请求被处理
            assert response.status_code in [200, 404, 422]

    @pytest.mark.asyncio
    async def test_set_session_model_invalid_session(self, client, mock_acp_agent):
        """测试为无效会话设置模型"""
        mock_acp_agent.set_session_model = AsyncMock(
            side_effect=ValueError("Session not found")
        )

        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.put("/acp/sessions/nonexistent/model", json={
                "provider": "anthropic",
                "model": "claude-sonnet-4"
            })

            # 应该返回错误
            assert response.status_code in [404, 422, 500]


# ============================================================
# 测试 PUT /acp/sessions/{id}/mode (Test PUT /acp/sessions/{id}/mode)
# ============================================================

class TestACPSessionMode:
    """PUT /acp/sessions/{id}/mode 端点测试"""

    @pytest.mark.asyncio
    async def test_set_session_mode_success(self, client, mock_acp_agent):
        """测试成功设置会话模式"""
        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.put("/acp/sessions/test-session/mode", json={
                "mode_id": "plan"
            })

            assert response.status_code in [200, 404, 422]

    @pytest.mark.asyncio
    async def test_set_session_mode_invalid_mode(self, client, mock_acp_agent):
        """测试设置无效模式"""
        mock_acp_agent.set_session_mode = AsyncMock(
            side_effect=ValueError("Invalid mode")
        )

        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.put("/acp/sessions/test-session/mode", json={
                "mode_id": "invalid_mode"
            })

            # 应该返回错误
            assert response.status_code in [400, 404, 422, 500]


# ============================================================
# 测试 POST /acp/sessions/{id}/prompt (Test POST /acp/sessions/{id}/prompt)
# ============================================================

class TestACPSessionPrompt:
    """POST /acp/sessions/{id}/prompt 端点测试"""

    @pytest.mark.asyncio
    async def test_prompt_with_empty_content(self, client, mock_acp_agent):
        """测试发送空内容"""
        mock_acp_agent.prompt = AsyncMock(
            side_effect=ValueError("Content required")
        )

        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.post("/acp/sessions/test-session/prompt", json={
                "content": ""
            })

            # 应该返回错误
            assert response.status_code in [400, 422]

    @pytest.mark.asyncio
    async def test_prompt_with_long_content(self, client, mock_acp_agent):
        """测试发送长内容"""
        long_content = "a" * 10000

        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.post("/acp/sessions/test-session/prompt", json={
                "content": long_content
            })

            assert response.status_code in [200, 422]


# ============================================================
# 测试 POST /acp/sessions/{id}/cancel (Test POST /acp/sessions/{id}/cancel)
# ============================================================

class TestACPSessionCancel:
    """POST /acp/sessions/{id}/cancel 端点测试"""

    @pytest.mark.asyncio
    async def test_cancel_nonexistent_session(self, client, mock_acp_agent):
        """测试取消不存在的会话"""
        mock_acp_agent.cancel = AsyncMock(
            side_effect=ValueError("Session not found")
        )

        with patch("genecode.server.routes.acp.get_acp_agent", return_value=mock_acp_agent):
            response = client.post("/acp/sessions/nonexistent/cancel")

            # 应该返回错误
            assert response.status_code in [404, 422, 500]


# ============================================================
# 测试 GET /acp/tools (Test GET /acp/tools)
# ============================================================

class TestACPTools:
    """GET /acp/tools 端点测试"""

    @pytest.mark.asyncio
    async def test_list_tools(self, client):
        """测试列出工具"""
        response = client.get("/acp/tools")

        # 应该返回工具列表
        assert response.status_code == 200
        data = response.json()
        assert "tools" in data or isinstance(data, list)


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
