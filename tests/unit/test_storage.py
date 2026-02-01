"""
============================================================
GeneCode - 存储后端单元测试
============================================================

测试文件存储功能。
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

from genecode.storage import FileStorage, get_storage_backend, init_file_storage
from genecode.session import Session, Message, get_session_manager
from genecode.core.todo import get_todo_manager, Task


# ============================================================
# pytest-asyncio 配置
# ============================================================

pytest_plugins = ("pytest_asyncio",)


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def temp_dir():
    """创建临时目录"""
    temp = tempfile.mkdtemp()
    yield temp
    # 清理
    shutil.rmtree(temp, ignore_errors=True)


@pytest.fixture
def storage(temp_dir):
    """创建文件存储实例"""
    return FileStorage(temp_dir)


@pytest.fixture
def sample_session():
    """创建示例会话"""
    session = Session(
        project_path="/tmp/test_project",
        agent_name="build"
    )

    # 添加消息
    session.add_message(Message(role="user", content="Hello"))
    session.add_message(Message(role="assistant", content="Hi there!"))

    return session


# ============================================================
# 文件存储测试 (FileStorage Tests)
# ============================================================

class TestFileStorage:
    """文件存储测试"""

    def test_init_creates_directory(self, temp_dir):
        """测试初始化时创建目录"""
        new_dir = Path(temp_dir) / "sessions"
        storage = FileStorage(str(new_dir))

        assert new_dir.exists()
        assert new_dir.is_dir()

    @pytest.mark.asyncio
    async def test_save_session(self, storage, sample_session):
        """测试保存会话"""
        await storage.save_session(sample_session)

        # 验证文件存在
        path = storage._get_session_path(sample_session.id)
        assert path.exists()

    @pytest.mark.asyncio
    async def test_load_session(self, storage, sample_session):
        """测试加载会话"""
        # 保存会话
        await storage.save_session(sample_session)

        # 加载会话
        loaded = await storage.load_session(sample_session.id)

        assert loaded is not None
        assert loaded.id == sample_session.id
        assert loaded.project_path == sample_session.project_path
        assert loaded.agent_name == sample_session.agent_name
        assert len(loaded.messages) == 2

    @pytest.mark.asyncio
    async def test_load_nonexistent_session(self, storage):
        """测试加载不存在的会话"""
        loaded = await storage.load_session("nonexistent_id")
        assert loaded is None

    @pytest.mark.asyncio
    async def test_delete_session(self, storage, sample_session):
        """测试删除会话"""
        # 保存会话
        await storage.save_session(sample_session)

        # 验证文件存在
        path = storage._get_session_path(sample_session.id)
        assert path.exists()

        # 删除会话
        result = await storage.delete_session(sample_session.id)
        assert result is True

        # 验证文件已删除
        assert not path.exists()

    @pytest.mark.asyncio
    async def test_delete_nonexistent_session(self, storage):
        """测试删除不存在的会话"""
        result = await storage.delete_session("nonexistent_id")
        assert result is False

    @pytest.mark.asyncio
    async def test_list_sessions(self, storage):
        """测试列出所有会话"""
        # 创建几个会话
        session1 = Session(project_path="/path1", agent_name="build")
        session2 = Session(project_path="/path2", agent_name="plan")

        await storage.save_session(session1)
        await storage.save_session(session2)

        # 列出会话
        session_ids = await storage.list_sessions()
        assert len(session_ids) == 2
        assert session1.id in session_ids
        assert session2.id in session_ids

    def test_serialize_deserialize_session(self, storage, sample_session):
        """测试序列化和反序列化会话"""
        # 序列化
        data = storage._serialize_session(sample_session)

        assert data["id"] == sample_session.id
        assert data["project_path"] == sample_session.project_path
        assert len(data["messages"]) == 2
        assert "created_at" in data
        assert "updated_at" in data

        # 反序列化
        restored = storage._deserialize_session(data)

        assert restored.id == sample_session.id
        assert restored.project_path == sample_session.project_path
        assert len(restored.messages) == 2

    @pytest.mark.asyncio
    async def test_save_and_load_with_tasks(self, storage):
        """测试保存和加载带任务的会话"""
        # 创建会话
        session = Session(project_path="/tmp/test", agent_name="build")

        # 添加消息
        session.add_message(Message(role="user", content="Hello"))

        # 创建任务
        todo_manager = get_todo_manager()
        task = await todo_manager.create(
            session.id,
            "测试任务",
            "描述",
            "正在测试"
        )

        # 保存会话
        await storage.save_session(session)

        # 清空内存中的任务
        todo_manager._tasks.clear()

        # 加载会话
        loaded = await storage.load_session(session.id)

        # 验证任务已恢复
        tasks = todo_manager.list_tasks(loaded.id)
        assert len(tasks) == 1
        assert tasks[0].subject == "测试任务"


# ============================================================
# 全局存储后端测试 (Global Storage Backend Tests)
# ============================================================

class TestGlobalStorageBackend:
    """全局存储后端测试"""

    def test_get_storage_backend_none(self):
        """测试未初始化时获取存储后端"""
        backend = get_storage_backend()
        # 可能返回 None 或已有的实例
        assert backend is None or isinstance(backend, FileStorage)

    def test_init_file_storage(self, temp_dir):
        """测试初始化文件存储"""
        init_file_storage(temp_dir)

        backend = get_storage_backend()
        assert backend is not None
        assert isinstance(backend, FileStorage)
        assert backend.base_dir == Path(temp_dir).expanduser()
