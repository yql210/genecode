"""
============================================================
插件基类测试 (Plugin Base Tests)
============================================================

【模块说明】
    测试插件基类的功能

【测试覆盖】
    - 插件元数据
    - 生命周期方法
    - 工具注册
    - 钩子注册
"""

import pytest
from genecode.plugin import Plugin, PluginContext, Tool


# ============================================================
# 测试插件类
# ============================================================

class DummyPlugin(Plugin):
    """用于测试的简单插件"""

    name = "dummy"
    version = "1.0.0"
    description = "测试插件"

    def __init__(self):
        self.loaded = False
        self.unloaded = False

    async def on_load(self, context: PluginContext) -> None:
        self.loaded = True

    async def on_unload(self) -> None:
        self.unloaded = True

    def register_tools(self):
        return {
            "dummy_tool": DummyTool()
        }


class DummyTool(Tool):
    """用于测试的简单工具"""

    name = "dummy_tool"
    description = "测试工具"
    input_schema = None

    async def execute(self, input, context):
        from genecode.plugin import ToolOutput
        return ToolOutput.success_result("dummy result")


# ============================================================
# 测试用例
# ============================================================

class TestPlugin:
    """插件基类测试"""

    @pytest.mark.asyncio
    async def test_plugin_metadata(self):
        """测试插件元数据"""
        plugin = DummyPlugin()

        assert plugin.name == "dummy"
        assert plugin.version == "1.0.0"
        assert plugin.description == "测试插件"

    @pytest.mark.asyncio
    async def test_on_load(self):
        """测试 on_load 生命周期方法"""
        plugin = DummyPlugin()
        context = {
            "client": None,
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        }

        assert not plugin.loaded
        await plugin.on_load(context)
        assert plugin.loaded

    @pytest.mark.asyncio
    async def test_on_unload(self):
        """测试 on_unload 生命周期方法"""
        plugin = DummyPlugin()

        assert not plugin.unloaded
        await plugin.on_unload()
        assert plugin.unloaded

    @pytest.mark.asyncio
    async def test_register_tools(self):
        """测试工具注册"""
        plugin = DummyPlugin()

        tools = plugin.register_tools()
        assert "dummy_tool" in tools
        assert isinstance(tools["dummy_tool"], DummyTool)

    @pytest.mark.asyncio
    async def test_register_tools_empty(self):
        """测试空工具注册（默认行为）"""

        class EmptyPlugin(Plugin):
            name = "empty"
            version = "1.0.0"

            async def on_load(self, context):
                pass

            async def on_unload(self):
                pass

        plugin = EmptyPlugin()
        tools = plugin.register_tools()

        assert tools == {}

    @pytest.mark.asyncio
    async def test_register_hooks_none(self):
        """测试钩子注册（默认返回 None）"""
        plugin = DummyPlugin()

        hooks = plugin.register_hooks()
        assert hooks is None
