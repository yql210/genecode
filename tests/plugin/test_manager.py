"""
============================================================
插件管理器测试 (Plugin Manager Tests)
============================================================

【模块说明】
    测试插件管理器的功能

【测试覆盖】
    - PluginManager 初始化
    - 上下文管理
    - 插件加载
    - 钩子触发
    - 工具获取
    - 插件卸载
"""

import pytest
from pathlib import Path
from genecode.plugin import (
    PluginManager,
    get_plugin_manager,
    Plugin,
    PluginContext,
    ProjectInfo,
    GeneCodeClient,
    PluginHooks,
    Tool,
    ToolOutput,
    ToolContext,
    tool,
    Event,
)


# ============================================================
# 测试插件
# ============================================================

class MockPlugin(Plugin):
    """用于测试的模拟插件"""

    name = "mock"
    version = "1.0.0"
    description = "模拟插件"

    def __init__(self):
        self.loaded = False
        self.unloaded = False

    async def on_load(self, context: PluginContext) -> None:
        self.loaded = True

    async def on_unload(self) -> None:
        self.unloaded = True

    def register_tools(self):
        # 使用装饰器创建工具
        @tool({
            "name": "mock_tool",
            "description": "模拟工具",
            "parameters": {},
            "execute": lambda args, ctx: "mock result"
        })
        class MockToolClass:
            pass

        return {
            "mock_tool": MockToolClass()
        }

    def register_hooks(self):
        class MockHooks(PluginHooks):
            def __init__(self):
                self.event_received = None

            async def on_event(self, event: Event):
                self.event_received = event

        hooks = MockHooks()
        return hooks


# ============================================================
# PluginManager 测试
# ============================================================

class TestPluginManager:
    """插件管理器测试"""

    def test_singleton(self):
        """测试单例模式"""
        manager1 = get_plugin_manager()
        manager2 = get_plugin_manager()

        assert manager1 is manager2

    def test_initialization(self):
        """测试管理器初始化"""
        manager = PluginManager()

        assert manager.plugins == []
        assert manager.hooks == []
        assert manager.tools == {}
        assert manager._context is None

    def test_set_context(self):
        """测试设置上下文"""
        manager = PluginManager()
        context = PluginContext(
            client=GeneCodeClient(),
            project=ProjectInfo(name="test", path="/tmp", description=None),
            directory="/tmp",
            worktree="",
            server_url="http://localhost:4096"
        )

        manager.set_context(context)

        assert manager._context == context

    def test_create_context_default(self):
        """测试创建默认上下文"""
        manager = PluginManager()
        context = manager._create_context()

        assert isinstance(context, dict)
        assert "client" in context
        assert "project" in context
        assert "directory" in context

    @pytest.mark.asyncio
    async def test_initialize_plugin(self):
        """测试初始化插件"""
        manager = PluginManager()
        plugin = MockPlugin()

        # 设置上下文
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })

        await manager._initialize_plugin(plugin)

        # 检查插件已添加
        assert plugin in manager.plugins
        # 检查插件已加载
        assert plugin.loaded is True
        # 检查工具已注册
        assert "mock_tool" in manager.tools
        # 检查钩子已注册
        assert len(manager.hooks) == 1

    @pytest.mark.asyncio
    async def test_trigger_hook(self):
        """测试触发钩子"""
        manager = PluginManager()
        plugin = MockPlugin()

        # 初始化插件
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })
        await manager._initialize_plugin(plugin)

        # 创建事件
        from datetime import datetime
        event = Event(
            type="test.event",
            timestamp=datetime.now(),
            data={"test": "data"}
        )

        # 触发钩子
        await manager.trigger_hook("on_event", event)

        # 检查钩子被调用
        hooks = manager.hooks[0]
        assert hooks.event_received == event

    def test_get_tools(self):
        """测试获取工具"""
        manager = PluginManager()

        # 手动添加工具
        manager.tools["tool1"] = None
        manager.tools["tool2"] = None

        tools = manager.get_tools()

        assert "tool1" in tools
        assert "tool2" in tools
        # 返回的是副本
        assert tools is not manager.tools

    @pytest.mark.asyncio
    async def test_unload_all(self):
        """测试卸载所有插件"""
        manager = PluginManager()
        plugin1 = MockPlugin()
        plugin2 = MockPlugin()

        # 初始化插件
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })
        await manager._initialize_plugin(plugin1)
        await manager._initialize_plugin(plugin2)

        # 检查已加载
        assert len(manager.plugins) == 2

        # 卸载所有
        await manager.unload_all()

        # 检查已卸载
        assert plugin1.unloaded is True
        assert plugin2.unloaded is True
        assert len(manager.plugins) == 0
        assert len(manager.hooks) == 0
        assert len(manager.tools) == 0


# ============================================================
# load_plugins 测试（需要真实插件文件）
# ============================================================

class TestLoadPlugins:
    """插件加载测试"""

    @pytest.mark.asyncio
    async def test_load_plugins_empty_config(self):
        """测试空配置"""
        manager = PluginManager()
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })

        await manager.load_plugins({})

        assert len(manager.plugins) == 0

    @pytest.mark.asyncio
    async def test_load_plugins_disabled(self):
        """测试禁用的插件"""
        manager = PluginManager()
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })

        await manager.load_plugins({
            "plugins": [
                {"path": "/nonexistent.py", "enabled": False}
            ]
        })

        assert len(manager.plugins) == 0

    @pytest.mark.asyncio
    async def test_load_plugin_not_found(self):
        """测试插件文件不存在"""
        manager = PluginManager()
        manager.set_context({
            "client": GeneCodeClient(),
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        })

        # 文件不存在，不应该抛出异常
        await manager.load_plugins({
            "plugins": [
                {"path": "/nonexistent_plugin_xyz.py", "enabled": True}
            ]
        })

        assert len(manager.plugins) == 0
