"""
============================================================
GeneCode - 任务 API 路由单元测试
============================================================

测试任务管理的 REST API 端点。
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock

from genecode.server.main import create_app
from genecode.core.todo import Task, get_todo_manager
from genecode.session import get_session_manager


async def async_helper(fn, *args, **kwargs):
    """辅助函数：运行异步函数"""
    return await fn(*args, **kwargs)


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
def clean_managers():
    """清理管理器"""
    session_mgr = get_session_manager()
    todo_mgr = get_todo_manager()
    session_mgr._sessions.clear()
    todo_mgr._tasks.clear()
    yield
    session_mgr._sessions.clear()
    todo_mgr._tasks.clear()


# ============================================================
# 任务路由测试 (Todo Routes Tests)
# ============================================================

class TestTodoRoutes:
    """任务路由测试"""

    def test_list_tasks_empty(self, client, clean_managers):
        """测试列出空任务列表"""
        # 首先创建会话
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")

        response = client.get(f"/api/sessions/{session.id}/todos")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_tasks_with_items(self, client, clean_managers):
        """测试列出有内容的任务列表"""
        # 创建会话和任务
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()

        # 使用 asyncio 运行异步函数
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task1 = loop.run_until_complete(
                todo_mgr.create(session.id, "任务1", "描述1", "正在执行1")
            )
            task2 = loop.run_until_complete(
                todo_mgr.create(session.id, "任务2", "描述2", "正在执行2")
            )
        finally:
            loop.close()

        response = client.get(f"/api/sessions/{session.id}/todos")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_list_tasks_with_status_filter(self, client, clean_managers):
        """测试按状态过滤任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task1 = loop.run_until_complete(
                todo_mgr.create(session.id, "任务1", "描述1", "正在执行1")
            )
            loop.run_until_complete(
                todo_mgr.update(session.id, task1.id, status="in_progress")
            )
        finally:
            loop.close()

        response = client.get(f"/api/sessions/{session.id}/todos?status=in_progress")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["status"] == "in_progress"

    def test_create_task(self, client, clean_managers):
        """测试创建任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")

        request_data = {
            "subject": "测试任务",
            "description": "详细描述",
            "active_form": "正在测试"
        }
        response = client.post(
            f"/api/sessions/{session.id}/todos",
            json=request_data
        )
        assert response.status_code == 201
        data = response.json()
        assert data["subject"] == "测试任务"
        assert data["status"] == "pending"

    def test_create_task_with_dependencies(self, client, clean_managers):
        """测试创建带依赖的任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task1 = loop.run_until_complete(
                todo_mgr.create(session.id, "任务1", "描述1", "正在执行1")
            )
        finally:
            loop.close()

        request_data = {
            "subject": "任务2",
            "description": "描述2",
            "active_form": "正在执行2",
            "blocked_by": [task1.id]
        }
        response = client.post(
            f"/api/sessions/{session.id}/todos",
            json=request_data
        )
        assert response.status_code == 201
        data = response.json()
        assert task1.id in data["blocked_by"]

    def test_create_task_nonexistent_session(self, client, clean_managers):
        """测试在不存在的会话中创建任务"""
        request_data = {
            "subject": "测试任务",
            "description": "描述",
            "active_form": "正在测试"
        }
        response = client.post(
            "/api/sessions/nonexistent/todos",
            json=request_data
        )
        assert response.status_code == 404

    def test_get_task(self, client, clean_managers):
        """测试获取任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task = loop.run_until_complete(
                todo_mgr.create(session.id, "测试任务", "描述", "正在测试")
            )
        finally:
            loop.close()

        response = client.get(f"/api/sessions/{session.id}/todos/{task.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task.id
        assert data["subject"] == "测试任务"

    def test_get_task_not_found(self, client, clean_managers):
        """测试获取不存在的任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")

        response = client.get(f"/api/sessions/{session.id}/todos/nonexistent")
        assert response.status_code == 404

    def test_update_task(self, client, clean_managers):
        """测试更新任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task = loop.run_until_complete(
                todo_mgr.create(session.id, "测试任务", "描述", "正在测试")
            )
        finally:
            loop.close()

        request_data = {
            "status": "in_progress",
            "owner": "agent-123"
        }
        response = client.put(
            f"/api/sessions/{session.id}/todos/{task.id}",
            json=request_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["owner"] == "agent-123"

    def test_update_task_not_found(self, client, clean_managers):
        """测试更新不存在的任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")

        request_data = {"status": "in_progress"}
        response = client.put(
            f"/api/sessions/{session.id}/todos/nonexistent",
            json=request_data
        )
        assert response.status_code == 404

    def test_delete_task(self, client, clean_managers):
        """测试删除任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")
        todo_mgr = get_todo_manager()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            task = loop.run_until_complete(
                todo_mgr.create(session.id, "测试任务", "描述", "正在测试")
            )
        finally:
            loop.close()

        response = client.delete(f"/api/sessions/{session.id}/todos/{task.id}")
        assert response.status_code == 204

        # 验证任务已删除
        deleted = todo_mgr.get_task(session.id, task.id)
        assert deleted is None or deleted.status == "deleted"

    def test_delete_task_not_found(self, client, clean_managers):
        """测试删除不存在的任务"""
        session_mgr = get_session_manager()
        session = session_mgr.create_session("/tmp/test", "build")

        response = client.delete(f"/api/sessions/{session.id}/todos/nonexistent")
        assert response.status_code == 404


# ============================================================
# 辅助函数
# ============================================================

import asyncio

# ============================================================
# 辅助函数定义已移到文件顶部
# ============================================================
