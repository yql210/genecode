"""
============================================================
测试: 命令系统 (Command)
============================================================
"""

import pytest
from genecode.command import CommandRegistry, CommandExecutor, Command


@pytest.mark.asyncio
class TestCommandRegistry:
    """CommandRegistry 测试类"""

    def test_create_registry(self):
        """测试创建命令注册表"""
        registry = CommandRegistry()
        assert registry is not None
        assert registry.commands == {}

    def test_load_from_config(self):
        """测试从配置加载命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "test-cmd": {
                    "description": "Test command",
                    "template": "echo test",
                    "agent": "build"
                }
            }
        }

        registry.load_from_config(config)

        assert "test-cmd" in registry.commands

    def test_load_from_config_empty(self):
        """测试加载空配置"""
        registry = CommandRegistry()
        registry.load_from_config({})

        assert len(registry.commands) == 0

    def test_load_from_config_multiple_commands(self):
        """测试加载多个命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "cmd1": {
                    "description": "Command 1",
                    "template": "echo 1",
                    "agent": "build"
                },
                "cmd2": {
                    "description": "Command 2",
                    "template": "echo 2",
                    "agent": "plan"
                }
            }
        }

        registry.load_from_config(config)

        assert len(registry.commands) == 2

    def test_get_command(self):
        """测试获取命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "test": {
                    "description": "Test",
                    "template": "echo test",
                    "agent": "build"
                }
            }
        }

        registry.load_from_config(config)
        command = registry.get_command("test")

        assert command is not None
        assert command.name == "test"
        assert command.description == "Test"

    def test_get_nonexistent_command(self):
        """测试获取不存在的命令"""
        registry = CommandRegistry()

        command = registry.get_command("nonexistent")
        assert command is None

    def test_list_commands(self):
        """测试列出命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "cmd1": {
                    "description": "Command 1",
                    "template": "echo 1",
                    "agent": "build"
                },
                "cmd2": {
                    "description": "Command 2",
                    "template": "echo 2",
                    "agent": "plan"
                }
            }
        }

        registry.load_from_config(config)
        commands = registry.list_commands()

        assert len(commands) == 2
        assert all(isinstance(cmd, Command) for cmd in commands)

    def test_list_commands_empty(self):
        """测试列出空命令列表"""
        registry = CommandRegistry()

        commands = registry.list_commands()

        assert commands == []


@pytest.mark.asyncio
class TestCommandExecutor:
    """CommandExecutor 测试类"""

    async def test_execute_command(self):
        """测试执行命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "test-cmd": {
                    "description": "Test",
                    "template": "echo test",
                    "agent": "build"
                }
            }
        }

        registry.load_from_config(config)
        executor = CommandExecutor(registry)

        result = await executor.execute("test-cmd", "args")

        assert "test-cmd" in result
        assert "args" in result

    async def test_execute_command_without_arguments(self):
        """测试执行无参数命令"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "simple": {
                    "description": "Simple",
                    "template": "pwd",
                    "agent": "build"
                }
            }
        }

        registry.load_from_config(config)
        executor = CommandExecutor(registry)

        result = await executor.execute("simple")

        assert "simple" in result

    async def test_execute_nonexistent_command(self):
        """测试执行不存在的命令"""
        registry = CommandRegistry()
        executor = CommandExecutor(registry)

        with pytest.raises(ValueError, match="Command not found"):
            await executor.execute("nonexistent")


@pytest.mark.asyncio
class TestCommandModel:
    """Command 模型测试"""

    def test_create_command(self):
        """测试创建命令"""
        cmd = Command(
            name="test",
            description="Test command",
            template="echo test",
            agent="build"
        )

        assert cmd.name == "test"
        assert cmd.description == "Test command"
        assert cmd.template == "echo test"
        assert cmd.agent == "build"
        assert cmd.subtask is False  # 默认值

    def test_create_command_with_subtask(self):
        """测试创建子任务命令"""
        cmd = Command(
            name="subtask",
            description="Subtask command",
            template="echo sub",
            agent="build",
            subtask=True
        )

        assert cmd.subtask is True


@pytest.mark.asyncio
class TestCommandIntegration:
    """集成测试"""

    async def test_full_workflow(self):
        """测试完整工作流"""
        registry = CommandRegistry()
        config = {
            "commands": {
                "build-cmd": {
                    "description": "Build command",
                    "template": "make build",
                    "agent": "build"
                },
                "test-cmd": {
                    "description": "Test command",
                    "template": "pytest",
                    "agent": "debug"
                }
            }
        }

        registry.load_from_config(config)
        executor = CommandExecutor(registry)

        # 列出命令
        commands = executor.registry.list_commands()
        assert len(commands) == 2

        # 执行命令
        result1 = await executor.execute("build-cmd")
        result2 = await executor.execute("test-cmd", "tests/")

        assert "build-cmd" in result1
        assert "test-cmd" in result2
