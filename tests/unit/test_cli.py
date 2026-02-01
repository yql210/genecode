"""
============================================================
GeneCode - CLI 客户端模块测试
============================================================

【测试范围】
    1. 输出函数 (print_*)
    2. 命令解析
    3. 参数验证
    4. 错误处理

【测试框架】
    - pytest
    - pytest-asyncio
    - pytest-cov (覆盖率)

【相关文件】
    - client/cli/__init__.py: CLI 实现
    - genecode/session/__init__.py: 会话管理
    - genecode/core/agent/__init__.py: 代理工厂
"""

import pytest
from io import StringIO
from unittest.mock import patch, MagicMock
import sys

# ============================================================
# 测试输出函数 (Test Output Functions)
# ============================================================

class TestOutputFunctions:
    """CLI 输出函数测试

    【设计模式】外观模式
        print_* 函数封装了 Rich Console 的复杂性

    【测试目标】
        - 验证降级行为（没有 Rich 时使用 print）
        - 验证输出格式正确
    """

    def test_print_markdown_with_console(self):
        """测试 Markdown 输出（有 Console）

        【测试目标】验证有 Rich Console 时的输出

        【测试步骤】
            1. 模拟 Rich Console 可用
            2. 调用 print_markdown
            3. 验证 Markdown 被正确渲染
        """
        from client.cli import print_markdown

        # 模拟 Console
        mock_console = MagicMock()
        with patch('client.cli.console', mock_console):
            print_markdown("# 标题")

        # 验证调用了 print 方法
        mock_console.print.assert_called_once()

    def test_print_markdown_without_console(self):
        """测试 Markdown 输出（无 Console）

        【测试目标】验证没有 Rich Console 时的降级行为
        """
        from client.cli import print_markdown

        # 模拟没有 Console
        with patch('client.cli.console', None):
            with patch('builtins.print') as mock_print:
                print_markdown("# 标题")
                mock_print.assert_called_once_with("# 标题")

    def test_print_info(self):
        """测试信息输出

        【测试目标】验证信息输出格式正确
        """
        from client.cli import print_info

        mock_console = MagicMock()
        with patch('client.cli.console', mock_console):
            print_info("测试信息")

        # 验证调用了 print 方法
        mock_console.print.assert_called_once()

    def test_print_success(self):
        """测试成功输出

        【测试目标】验证成功输出格式正确
        """
        from client.cli import print_success

        mock_console = MagicMock()
        with patch('client.cli.console', mock_console):
            print_success("操作成功")

        mock_console.print.assert_called_once()

    def test_print_error(self):
        """测试错误输出

        【测试目标】验证错误输出格式正确
        """
        from client.cli import print_error

        mock_console = MagicMock()
        with patch('client.cli.console', mock_console):
            print_error("操作失败")

        mock_console.print.assert_called_once()


# ============================================================
# 测试命令函数 (Test Command Functions)
# ============================================================

class TestSessionCommand:
    """session 命令测试

    【设计模式】命令模式
        session_command 封装了会话管理操作

    【测试目标】
        - 验证列出会话
        - 验证删除会话
        - 验证错误处理
    """

    def test_session_list(self):
        """测试列出会话

        【测试目标】验证会话列表显示
        """
        from client.cli import session_command

        # 模拟会话管理器
        mock_manager = MagicMock()
        mock_manager.list_sessions.return_value = []

        with patch('client.cli.get_session_manager', return_value=mock_manager):
            with patch('client.cli.print_info'):
                session_command(list_sessions=True)

        # 验证调用了 list_sessions
        mock_manager.list_sessions.assert_called_once()

    def test_session_delete(self):
        """测试删除会话

        【测试目标】验证会话删除功能
        """
        from client.cli import session_command

        # 模拟会话管理器
        mock_manager = MagicMock()
        mock_manager.delete_session.return_value = True

        with patch('client.cli.get_session_manager', return_value=mock_manager):
            with patch('client.cli.print_success'):
                # 需要同时设置 list_sessions=False 来确保执行删除逻辑
                session_command(list_sessions=False, delete="test-session-id")

        # 验证调用了 delete_session
        mock_manager.delete_session.assert_called_once_with("test-session-id")

    def test_session_delete_not_found(self):
        """测试删除不存在的会话

        【测试目标】验证删除不存在的会话时的错误处理
        """
        from client.cli import session_command

        # 模拟会话不存在
        mock_manager = MagicMock()
        mock_manager.delete_session.return_value = False

        with patch('client.cli.get_session_manager', return_value=mock_manager):
            with patch('client.cli.print_error'):
                # 应该打印错误，但不抛出异常
                session_command(delete="nonexistent-session")


class TestConfigCommand:
    """config 命令测试

    【设计模式】命令模式
        config_command 封装了配置查询操作

    【测试目标】
        - 验证显示配置
        - 验证配置内容正确
    """

    def test_config_show(self):
        """测试显示配置

        【测试目标】验证配置显示功能
        """
        from client.cli import config_command

        # 模拟配置
        mock_config = MagicMock()
        mock_config.model = "test-model"
        mock_config.default_agent = "build"
        mock_config.provider = {"anthropic": MagicMock()}
        mock_config.permission = {"bash": "ask"}

        with patch('client.cli.get_config', return_value=mock_config):
            config_command(show=True)

    def test_config_no_show(self):
        """测试不显示配置

        【测试目标】验证不带 --show 时的行为
        """
        from client.cli import config_command

        # 不显示配置时应该什么都不做
        config_command(show=False)


# ============================================================
# 测试参数解析 (Test Argument Parsing)
# ============================================================

class TestArgumentParsing:
    """参数解析测试

    【测试目标】
        - 验证必需参数
        - 验证可选参数
        - 验证默认值
    """

    def test_run_command_exists(self):
        """测试 run 命令存在

        【测试目标】验证 run_command 函数存在
        """
        from client.cli import run_command

        assert callable(run_command)

    def test_session_command_exists(self):
        """测试 session 命令存在

        【测试目标】验证 session_command 函数存在
        """
        from client.cli import session_command

        assert callable(session_command)

    def test_config_command_exists(self):
        """测试 config 命令存在

        【测试目标】验证 config_command 函数存在
        """
        from client.cli import config_command

        assert callable(config_command)


# ============================================================
# 测试错误处理 (Test Error Handling)
# ============================================================

class TestErrorHandling:
    """错误处理测试

    【测试目标】
        - 验证会话不存在时的处理
        - 验证无效代理类型时的处理
        - 验证异常被正确捕获
    """

    def test_invalid_agent_type(self):
        """测试无效代理类型

        【测试目标】验证传入无效代理类型时的处理
        """
        from genecode.core.agent import AgentFactory

        factory = AgentFactory()

        # 应该抛出 ValueError
        with pytest.raises(ValueError):
            factory.create("invalid_agent_type")

    def test_asyncio_error_handling(self):
        """测试异步错误处理

        【测试目标】验证异步函数中的错误被正确处理
        """
        from client.cli import run_command

        # 模拟会话管理器抛出异常
        mock_manager = MagicMock()
        mock_manager.create_session.side_effect = Exception("Test error")

        with patch('client.cli.get_session_manager', return_value=mock_manager):
            with patch('client.cli.print_error'):
                # 应该捕获异常并退出
                with pytest.raises(Exception):
                    run_command(message="test")


# ============================================================
# 测试依赖检查 (Test Dependency Check)
# ============================================================

class TestDependencyCheck:
    """依赖检查测试

    【测试目标】
        - 验证 Typer/Rich 可用性检查
        - 验证降级行为
    """

    def test_has_deps_when_available(self):
        """测试依赖可用时

        【测试目标】验证 Typer/Rich 可用时 has_deps 为 True
        """
        import client.cli

        # 如果 typer 和 rich 都已安装
        try:
            import typer
            import rich
            assert client.cli.has_deps is True
        except ImportError:
            # 如果没有安装，跳过此测试
            pytest.skip("Typer or Rich not installed")


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def mock_session():
    """模拟会话对象

    【测试夹具】创建用于测试的模拟会话
    """
    session = MagicMock()
    session.id = "test-session-123"
    session.created_at.strftime.return_value = "2025-02-01 12:00"
    return session


@pytest.fixture
def mock_session_manager(mock_session):
    """模拟会话管理器

    【测试夹具】创建用于测试的模拟会话管理器
    """
    manager = MagicMock()
    manager.get_session.return_value = mock_session
    manager.create_session.return_value = mock_session
    manager.list_sessions.return_value = [mock_session]
    manager.delete_session.return_value = True
    return manager


@pytest.fixture
def mock_agent():
    """模拟代理对象

    【测试夹具】创建用于测试的模拟代理
    """
    agent = MagicMock()
    agent.run = MagicMock()
    return agent


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
