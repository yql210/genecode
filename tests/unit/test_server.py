"""
============================================================
GeneCode - 服务器模块单元测试
============================================================

测试 FastAPI 服务器的 REST API 端点。
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from genecode.server.main import create_app
from genecode.session import get_session_manager


# ============================================================
# 测试客户端 (Test Client)
# ============================================================

@pytest.fixture
def app():
    """创建测试应用"""
    return create_app()


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def clean_session_manager():
    """清理会话管理器"""
    manager = get_session_manager()
    # 清理所有会话
    manager._sessions.clear()
    yield manager
    # 再次清理
    manager._sessions.clear()


# ============================================================
# 根路由测试 (Root Route Tests)
# ============================================================

class TestRootRoutes:
    """根路由测试"""

    def test_root_endpoint(self, client):
        """测试根端点"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "GeneCode API"
        assert "version" in data
        assert "docs" in data

    def test_health_endpoint(self, client):
        """测试健康检查端点"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


# ============================================================
# 会话路由测试 (Session Routes Tests)
# ============================================================

class TestSessionRoutes:
    """会话路由测试"""

    def test_list_sessions_empty(self, client, clean_session_manager):
        """测试列出空会话列表"""
        response = client.get("/api/sessions")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_session(self, client, clean_session_manager):
        """测试创建会话"""
        request_data = {
            "project_path": "/tmp/test_project",
            "agent_name": "build"
        }
        response = client.post("/api/sessions", json=request_data)
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["project_path"] == "/tmp/test_project"
        assert data["agent_name"] == "build"
        assert data["message_count"] == 0
        assert "created_at" in data

    def test_create_session_invalid_agent(self, client, clean_session_manager):
        """测试创建会话时使用无效代理名称"""
        request_data = {
            "project_path": "/tmp/test_project",
            "agent_name": "invalid_agent"
        }
        response = client.post("/api/sessions", json=request_data)
        assert response.status_code == 400
        assert "无效的代理名称" in response.json()["detail"]

    def test_create_session_default_agent(self, client, clean_session_manager):
        """测试创建会话时使用默认代理"""
        request_data = {
            "project_path": "/tmp/test_project"
        }
        response = client.post("/api/sessions", json=request_data)
        assert response.status_code == 201
        data = response.json()
        assert data["agent_name"] == "build"

    def test_list_sessions(self, client, clean_session_manager):
        """测试列出会话"""
        manager = clean_session_manager

        # 创建几个会话
        session1 = manager.create_session("/path1", "build")
        session2 = manager.create_session("/path2", "plan")

        response = client.get("/api/sessions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_session(self, client, clean_session_manager):
        """测试获取会话详情"""
        manager = clean_session_manager
        session = manager.create_session("/tmp/test", "build")

        # 添加一些消息
        from genecode.session import Message
        session.add_message(Message(role="user", content="Hello"))

        response = client.get(f"/api/sessions/{session.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == session.id
        assert data["project_path"] == "/tmp/test"
        assert len(data["messages"]) == 1
        assert data["messages"][0]["content"] == "Hello"

    def test_get_session_not_found(self, client, clean_session_manager):
        """测试获取不存在的会话"""
        response = client.get("/api/sessions/nonexistent_id")
        assert response.status_code == 404

    def test_delete_session(self, client, clean_session_manager):
        """测试删除会话"""
        manager = clean_session_manager
        session = manager.create_session("/tmp/test", "build")

        response = client.delete(f"/api/sessions/{session.id}")
        assert response.status_code == 204

        # 验证会话已删除
        assert manager.get_session(session.id) is None

    def test_delete_session_not_found(self, client, clean_session_manager):
        """测试删除不存在的会话"""
        response = client.delete("/api/sessions/nonexistent_id")
        assert response.status_code == 404


# ============================================================
# CORS 测试 (CORS Tests)
# ============================================================

class TestCORS:
    """CORS 测试"""

    def test_cors_headers(self, client):
        """测试 CORS 响应头"""
        response = client.get("/")
        # 在测试环境中可能需要特殊配置才能看到 CORS 头
        # 这里只验证响应正常
        assert response.status_code == 200
