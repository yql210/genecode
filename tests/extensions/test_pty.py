"""
PTY 模块单元测试

测试覆盖:
- PTYSession 会话封装
- PTYManager 管理器

使用 pytest 和 pytest-asyncio 运行测试
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from genecode.extensions.pty.manager import PTYManager, get_pty_manager
from genecode.extensions.pty.session import PTY_AVAILABLE, PTYSession, PTYCommand


# ============================================================
# PTYSession 测试
# ============================================================

class TestPTYSession:
    """PTY 会话测试"""

    def test_init(self):
        """测试初始化"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo hello")

        assert session.command == "echo hello"
        assert session.env is None
        assert session.cwd is None
        assert session.process is None

    def test_init_with_options(self):
        """测试带参数初始化"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession(
            "ls",
            env={"TEST": "value"},
            cwd="/tmp"
        )

        assert session.command == "ls"
        assert session.env == {"TEST": "value"}
        assert session.cwd == "/tmp"

    @pytest.mark.asyncio
    async def test_start_already_started(self):
        """测试重复启动"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")
        session.process = Mock()  # 模拟进程已存在

        with pytest.raises(RuntimeError, match="PTY 进程已启动"):
            await session.start()

    @pytest.mark.asyncio
    async def test_read_output_not_started(self):
        """测试未启动时读取输出"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")

        with pytest.raises(RuntimeError, match="PTY 进程未启动"):
            async for _ in session.read_output():
                pass

    def test_write_input_not_started(self):
        """测试未启动时写入输入"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")

        with pytest.raises(RuntimeError, match="PTY 进程未启动"):
            session.write_input("test")

    def test_send_signal_not_started(self):
        """测试未启动时发送信号"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")

        with pytest.raises(RuntimeError, match="PTY 进程未启动"):
            session.send_signal(2)

    def test_is_alive_not_started(self):
        """测试未启动时检查存活状态"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")

        assert session.is_alive() is False

    def test_get_exit_status_not_started(self):
        """测试未启动时获取退出状态"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")

        assert session.get_exit_status() is None

    @pytest.mark.asyncio
    async def test_close_without_process(self):
        """测试关闭没有进程的会话"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        session = PTYSession("echo test")
        # 不启动直接关闭

        await session.close()

        assert session.process is None


class TestPTYCommand:
    """PTY 命令构建器测试"""

    def test_init(self):
        """测试初始化"""
        cmd = PTYCommand("vim")

        assert cmd.program == "vim"
        assert cmd.args == []

    def test_arg(self):
        """测试添加参数"""
        cmd = PTYCommand("vim")
        result = cmd.arg("file.py")

        assert result is cmd  # 支持链式调用
        assert "file.py" in cmd.args

    def test_build_single_arg(self):
        """测试构建单个参数命令"""
        cmd = PTYCommand("vim")
        cmd.arg("main.py")

        result = cmd.build()

        assert result == "vim main.py"

    def test_build_multiple_args(self):
        """测试构建多参数命令"""
        cmd = PTYCommand("vim")
        cmd.arg("main.py").arg("+10").arg("+/pattern")

        result = cmd.build()

        assert result == "vim main.py +10 +/pattern"

    def test_build_no_args(self):
        """测试构建无参数命令"""
        cmd = PTYCommand("ls")

        result = cmd.build()

        assert result == "ls"


# ============================================================
# PTYManager 测试
# ============================================================

class TestPTYManager:
    """PTY 管理器测试"""

    def test_singleton(self):
        """测试单例模式"""
        manager1 = PTYManager.get_instance()
        manager2 = PTYManager.get_instance()

        assert manager1 is manager2

    def test_init(self):
        """测试初始化"""
        manager = PTYManager()

        assert manager._sessions == {}

    def test_get_session_not_exists(self):
        """测试获取不存在的会话"""
        manager = PTYManager()

        session = manager.get_session("nonexistent")

        assert session is None

    def test_list_sessions_empty(self):
        """测试列出空会话列表"""
        manager = PTYManager()

        sessions = manager.list_sessions()

        assert sessions == []

    def test_get_session_count_empty(self):
        """测试获取空会话数量"""
        manager = PTYManager()

        count = manager.get_session_count()

        assert count == 0

    def test_cleanup_dead_sessions_empty(self):
        """测试清理空会话"""
        manager = PTYManager()

        dead = manager.cleanup_dead_sessions()

        assert dead == []

    @pytest.mark.asyncio
    async def test_close_session_not_exists(self):
        """测试关闭不存在的会话"""
        manager = PTYManager()

        # 不应该抛出异常
        await manager.close_session("nonexistent")

    @pytest.mark.asyncio
    async def test_close_all_empty(self):
        """测试关闭空会话列表"""
        manager = PTYManager()

        await manager.close_all()

        assert manager._sessions == {}

    @pytest.mark.asyncio
    async def test_read_all_output_not_exists(self):
        """测试读取不存在会话的输出"""
        manager = PTYManager()

        with pytest.raises(ValueError, match="会话不存在"):
            async for _ in manager.read_all_output("nonexistent"):
                pass


class TestPTYManagerWithMockSession:
    """PTY 管理器测试（使用模拟会话）"""

    @pytest.mark.asyncio
    async def test_create_session_mock(self):
        """测试创建模拟会话"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        manager = PTYManager()

        # 使用 mock 会话（不实际启动进程）
        session_id = "test-session"
        with patch.object(PTYSession, 'start', new_callable=AsyncMock):
            session = PTYSession("echo test")
            session.process = Mock()
            session.process.isalive.return_value = True

            manager._sessions[session_id] = session

        # 验证会话已添加
        assert session_id in manager._sessions
        assert manager.get_session(session_id) is session

    def test_cleanup_dead_sessions_mock(self):
        """测试清理死会话"""
        manager = PTYManager()

        # 添加模拟会话
        dead_session = Mock()
        dead_session.is_alive.return_value = False

        alive_session = Mock()
        alive_session.is_alive.return_value = True

        manager._sessions = {
            "dead": dead_session,
            "alive": alive_session
        }

        # 清理
        dead = manager.cleanup_dead_sessions()

        assert "dead" in dead
        assert "alive" not in dead
        assert manager.get_session("dead") is None
        assert manager.get_session("alive") is alive_session

    def test_list_sessions_mock(self):
        """测试列出会话"""
        manager = PTYManager()

        # 添加模拟会话
        manager._sessions = {
            "session1": Mock(),
            "session2": Mock()
        }

        sessions = manager.list_sessions()

        assert set(sessions) == {"session1", "session2"}

    def test_get_session_count_mock(self):
        """测试获取会话数量"""
        manager = PTYManager()

        # 添加模拟会话
        manager._sessions = {
            "s1": Mock(),
            "s2": Mock(),
            "s3": Mock()
        }

        count = manager.get_session_count()

        assert count == 3


# ============================================================
# 全局函数测试
# ============================================================

class TestGetPTYManager:
    """获取 PTY 管理器测试"""

    def test_get_pty_manager(self):
        """测试获取 PTY 管理器"""
        manager = get_pty_manager()

        assert isinstance(manager, PTYManager)
        assert manager is get_pty_manager()


# ============================================================
# 集成测试
# ============================================================

class TestPTYIntegration:
    """PTY 集成测试"""

    def test_manager_integration(self):
        """测试管理器集成"""
        if not PTY_AVAILABLE:
            pytest.skip("ptyprocess 未安装")

        manager = get_pty_manager()

        # 验证管理器功能
        assert isinstance(manager, PTYManager)
        assert manager.list_sessions() == []
        assert manager.get_session_count() == 0


# ============================================================
# 运行测试
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
