"""
============================================================
GeneCode - 任务列表系统单元测试
============================================================

测试任务列表管理功能。
"""

import pytest
from datetime import datetime
import asyncio

from genecode.core.todo import Task, TodoManager, get_todo_manager


# ============================================================
# pytest-asyncio 配置
# ============================================================

pytest_plugins = ("pytest_asyncio",)


# ============================================================
# 任务模型测试 (Task Model Tests)
# ============================================================

class TestTask:
    """任务模型测试"""

    def test_task_creation(self):
        """测试创建任务"""
        task = Task(
            subject="测试任务",
            description="这是一个测试任务",
            active_form="正在测试"
        )

        assert task.id is not None
        assert task.subject == "测试任务"
        assert task.status == "pending"
        assert task.created_at is not None
        assert task.updated_at is not None

    def test_task_can_execute(self):
        """测试任务可执行判断"""
        task = Task(
            subject="测试任务",
            description="描述",
            active_form="正在测试"
        )

        # pending 状态且无阻塞，可执行
        assert task.can_execute() is True

        # 有阻塞依赖，不可执行
        task.blocked_by = ["other_task_id"]
        assert task.can_execute() is False

        # in_progress 状态，不可执行
        task.blocked_by = []
        task.status = "in_progress"
        assert task.can_execute() is False

    def test_task_blocked_by_management(self):
        """测试阻塞依赖管理"""
        task = Task(
            subject="测试任务",
            description="描述",
            active_form="正在测试"
        )

        # 添加阻塞依赖
        task.add_blocked_by("task1")
        assert "task1" in task.blocked_by

        task.add_blocked_by("task2")
        assert len(task.blocked_by) == 2

        # 移除阻塞依赖
        task.remove_blocked_by("task1")
        assert "task1" not in task.blocked_by
        assert "task2" in task.blocked_by


# ============================================================
# 任务管理器测试 (TodoManager Tests)
# ============================================================

class TestTodoManager:
    """任务管理器测试"""

    @pytest.fixture
    def manager(self):
        """创建任务管理器"""
        return TodoManager()

    @pytest.fixture
    def session_id(self):
        """测试会话 ID"""
        return "test_session_123"

    @pytest.mark.asyncio
    async def test_create_task(self, manager, session_id):
        """测试创建任务"""
        task = await manager.create(
            session_id,
            "测试任务",
            "详细描述",
            "正在测试"
        )

        assert task.id is not None
        assert task.subject == "测试任务"
        assert task.status == "pending"

    @pytest.mark.asyncio
    async def test_get_task(self, manager, session_id):
        """测试获取任务"""
        created = await manager.create(
            session_id,
            "测试任务",
            "描述",
            "正在测试"
        )

        task = manager.get_task(session_id, created.id)
        assert task is not None
        assert task.id == created.id
        assert task.subject == "测试任务"

    def test_get_task_not_found(self, manager, session_id):
        """测试获取不存在的任务"""
        task = manager.get_task(session_id, "nonexistent")
        assert task is None

    @pytest.mark.asyncio
    async def test_list_tasks(self, manager, session_id):
        """测试列出任务"""
        await manager.create(session_id, "任务1", "描述1", "正在执行1")
        await manager.create(session_id, "任务2", "描述2", "正在执行2")
        await manager.create(session_id, "任务3", "描述3", "正在执行3")

        tasks = manager.list_tasks(session_id)
        assert len(tasks) == 3

    @pytest.mark.asyncio
    async def test_list_tasks_with_status_filter(self, manager, session_id):
        """测试按状态过滤任务"""
        task1 = await manager.create(session_id, "任务1", "描述1", "正在执行1")
        task2 = await manager.create(session_id, "任务2", "描述2", "正在执行2")

        # 更新一个任务状态
        await manager.update(session_id, task1.id, status="in_progress")

        # 获取 pending 任务
        pending_tasks = manager.list_tasks(session_id, status="pending")
        assert len(pending_tasks) == 1
        assert pending_tasks[0].id == task2.id

    @pytest.mark.asyncio
    async def test_update_task_status(self, manager, session_id):
        """测试更新任务状态"""
        task = await manager.create(session_id, "任务1", "描述", "正在执行")

        # 更新为 in_progress
        updated = await manager.update(
            session_id,
            task.id,
            status="in_progress",
            owner="agent_123"
        )

        assert updated.status == "in_progress"
        assert updated.owner == "agent_123"

    @pytest.mark.asyncio
    async def test_update_task_to_completed(self, manager, session_id):
        """测试完成任务"""
        task1 = await manager.create(session_id, "任务1", "描述", "正在执行1")
        task2 = await manager.create(
            session_id,
            "任务2",
            "描述",
            "正在执行2",
            blocked_by=[task1.id]
        )

        # task2 应该被 task1 阻塞
        assert task1.id in task2.blocked_by
        assert task2.can_execute() is False

        # 完成 task1
        await manager.update(session_id, task1.id, status="completed")

        # task2 应该解除阻塞
        task2_refreshed = manager.get_task(session_id, task2.id)
        assert task1.id not in task2_refreshed.blocked_by
        assert task2_refreshed.can_execute() is True

    @pytest.mark.asyncio
    async def test_delete_task(self, manager, session_id):
        """测试删除任务"""
        task = await manager.create(session_id, "任务1", "描述", "正在执行")

        result = manager.delete(session_id, task.id)
        assert result is True

        # 任务应该被标记为 deleted
        deleted_task = manager.get_task(session_id, task.id)
        assert deleted_task is None or deleted_task.status == "deleted"

    @pytest.mark.asyncio
    async def test_get_next_task(self, manager, session_id):
        """测试获取下一个可执行任务"""
        task1 = await manager.create(session_id, "任务1", "描述", "正在执行1")
        task2 = await manager.create(session_id, "任务2", "描述", "正在执行2")

        # 创建有阻塞的任务
        task3 = await manager.create(
            session_id,
            "任务3",
            "描述",
            "正在执行3",
            blocked_by=[task1.id]
        )

        # 应该返回最早的未阻塞任务
        next_task = manager.get_next(session_id)
        assert next_task is not None
        assert next_task.id in [task1.id, task2.id]
        assert next_task.id != task3.id

    @pytest.mark.asyncio
    async def test_task_dependencies(self, manager, session_id):
        """测试任务依赖关系"""
        task1 = await manager.create(session_id, "任务1", "描述", "正在执行1")
        task2 = await manager.create(session_id, "任务2", "描述", "正在执行2")

        task3 = await manager.create(
            session_id,
            "任务3",
            "描述",
            "正在执行3",
            blocked_by=[task1.id, task2.id],
            blocks=[]
        )

        # task3 应该被 task1 和 task2 阻塞
        assert len(task3.blocked_by) == 2
        assert task1.id in task3.blocked_by
        assert task2.id in task3.blocked_by

        # task1 的 blocks 应该包含 task3
        assert task3.id in task1.blocks
        assert task3.id in task2.blocks


# ============================================================
# 全局任务管理器测试 (Global TodoManager Tests)
# ============================================================

class TestGlobalTodoManager:
    """全局任务管理器测试"""

    def test_get_todo_manager_singleton(self):
        """测试全局任务管理器单例"""
        manager1 = get_todo_manager()
        manager2 = get_todo_manager()

        assert manager1 is manager2


# ============================================================
# 更多任务模型测试 (More Task Model Tests)
# ============================================================

class TestTaskAdvanced:
    """任务模型高级测试"""

    def test_task_serialization(self):
        """测试任务序列化"""
        task = Task(
            subject="测试任务",
            description="描述",
            active_form="正在测试"
        )

        task_dict = task.model_dump()

        assert task_dict["subject"] == "测试任务"
        assert task_dict["status"] == "pending"
        assert "id" in task_dict
        assert "created_at" in task_dict

    def test_task_with_owner(self):
        """测试带所有者的任务"""
        task = Task(
            subject="测试任务",
            description="描述",
            active_form="正在测试",
            owner="agent_123"
        )

        assert task.owner == "agent_123"
        # 有所有者但状态为 pending，仍然可以执行（can_execute 不检查 owner）
        assert task.can_execute() is True

    def test_task_with_owner_in_progress(self):
        """测试有所有者且正在执行的任务"""
        task = Task(
            subject="测试任务",
            description="描述",
            active_form="正在测试",
            owner="agent_123",
            status="in_progress"
        )

        # in_progress 状态不可执行
        assert task.can_execute() is False


# ============================================================
# 更多任务管理器测试 (More TodoManager Tests)
# ============================================================

class TestTodoManagerAdvanced:
    """任务管理器高级测试"""

    @pytest.fixture
    def manager(self):
        """创建任务管理器"""
        return TodoManager()

    @pytest.fixture
    def session_id(self):
        """测试会话 ID"""
        return "test_session_456"

    @pytest.mark.asyncio
    async def test_update_task_with_status_and_owner(self, manager, session_id):
        """测试更新任务状态和所有者"""
        task = await manager.create(
            session_id,
            "原任务",
            "原描述",
            "正在执行"
        )

        # 更新状态和所有者
        updated = await manager.update(
            session_id,
            task.id,
            status="in_progress",
            owner="agent_456"
        )

        assert updated.status == "in_progress"
        assert updated.owner == "agent_456"

    @pytest.mark.asyncio
    async def test_list_tasks_empty_session(self, manager, session_id):
        """测试列出空会话的任务"""
        tasks = manager.list_tasks(session_id)
        assert tasks == []

    @pytest.mark.asyncio
    async def test_delete_nonexistent_task(self, manager, session_id):
        """测试删除不存在的任务"""
        result = manager.delete(session_id, "nonexistent_id")
        assert result is False

    @pytest.mark.asyncio
    async def test_get_next_task_all_completed(self, manager, session_id):
        """测试所有任务都完成时获取下一个任务"""
        task1 = await manager.create(session_id, "任务1", "描述", "正在执行1")
        task2 = await manager.create(session_id, "任务2", "描述", "正在执行2")

        # 完成所有任务
        await manager.update(session_id, task1.id, status="completed")
        await manager.update(session_id, task2.id, status="completed")

        # 应该返回 None
        next_task = manager.get_next(session_id)
        assert next_task is None

    @pytest.mark.asyncio
    async def test_update_nonexistent_task(self, manager, session_id):
        """测试更新不存在的任务"""
        updated = await manager.update(
            session_id,
            "nonexistent_id",
            status="in_progress"
        )
        assert updated is None

    @pytest.mark.asyncio
    async def test_list_multiple_sessions(self, manager):
        """测试多会话任务管理"""
        session1 = "session_1"
        session2 = "session_2"

        await manager.create(session1, "任务1", "描述", "正在执行1")
        await manager.create(session2, "任务2", "描述", "正在执行2")

        tasks1 = manager.list_tasks(session1)
        tasks2 = manager.list_tasks(session2)

        assert len(tasks1) == 1
        assert len(tasks2) == 1

    @pytest.mark.asyncio
    async def test_task_priority_ordering(self, manager, session_id):
        """测试按创建顺序获取任务"""
        task1 = await manager.create(session_id, "任务1", "描述", "正在执行1")
        task2 = await manager.create(session_id, "任务2", "描述", "正在执行2")

        tasks = manager.list_tasks(session_id)

        # 应该按创建顺序返回
        assert tasks[0].id == task1.id
        assert tasks[1].id == task2.id


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])