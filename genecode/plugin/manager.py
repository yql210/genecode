"""
============================================================
插件管理器 (Plugin Manager)
============================================================

【模块说明】
    插件管理器，负责插件的加载、卸载和生命周期管理

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        插件管理架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              PluginManager (单例)                      │   ║
    ║   │                                                          │   ║
    ║   │  状态:                                                   │   ║
    ║   │  ├── plugins: List[Plugin]       已加载的插件           │   ║
    ║   │  ├── hooks: List[PluginHooks]    已注册的钩子           │   ║
    ║   │  ├── tools: Dict[str, Tool]      已注册的工具           │   ║
    ║   │  └── _context: PluginContext     插件上下文             │   ║
    ║   │                                                          │   ║
    ║   │  方法:                                                   │   ║
    ║   │  ├── load_plugins(config)       加载插件               │   ║
    ║   │  ├── trigger_hook(name, args)    触发钩子               │   ║
    ║   │  ├── get_tools()                获取工具               │   ║
    ║   │  ├── set_context(context)       设置上下文             │   ║
    ║   │  └── unload_all()               卸载所有插件           │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 单例模式 (Singleton): 全局唯一的插件管理器实例
    - 外观模式 (Facade): 统一的插件管理接口
    - 观察者模式 (Observer): 管理钩子观察者

【技术点】
    - 动态导入 (importlib): 运行时加载插件模块
    - 反射 (reflection): 查找插件类
    - 异步编程: 异步加载和初始化
    - 错误隔离: 插件错误不影响系统

【功能】
    - 从配置加载插件
    - 管理插件生命周期
    - 触发插件钩子
    - 收集插件工具
    - 错误处理和日志

【依赖】
    - 外部库: importlib, pathlib, typing (标准库)
    - 内部模块:
        - .base: Plugin 插件基类
        - .context: PluginContext 插件上下文
        - .hooks: PluginHooks 钩子接口
        - .tool: Tool 工具基类

【相关文件】
    - base.py: Plugin 基类
    - hooks.py: 钩子接口
    - context.py: 上下文定义
"""

import importlib.util
from pathlib import Path
from typing import List, Dict, Optional, TYPE_CHECKING, Any
import asyncio

# 导入内部模块
from .context import PluginContext, ProjectInfo, GeneCodeClient
from .base import Plugin

# 类型检查时导入，避免循环导入
if TYPE_CHECKING:
    from .hooks import PluginHooks
    from .tool import Tool


# ============================================================
# 全局插件管理器实例
# ============================================================

_plugin_manager: Optional['PluginManager'] = None
"""全局插件管理器实例

【技术点】模块级单例
    - 模块加载时初始化为 None
    - get_plugin_manager() 返回唯一实例
    - 确保全局只有一个管理器
"""


# ============================================================
# 插件管理器类
# ============================================================

class PluginManager:
    """插件管理器

    【设计模式】单例模式 (Singleton Pattern)
        全局只有一个插件管理器实例

    【功能说明】
        负责插件的完整生命周期管理：
        1. 加载：从配置或路径加载插件
        2. 初始化：调用插件的 on_load
        3. 注册：收集工具和钩子
        4. 触发：触发插件钩子
        5. 卸载：调用插件的 on_unload

    【插件加载流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ Step 1: load_plugins(config)                                   ║
        ║   → 读取配置文件，获取插件列表                                 ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: _load_plugin(plugin_spec)  [对每个插件]                ║
        ║   → 解析插件路径                                               ║
        ║   → 动态导入插件模块                                           ║
        ║   → 查找 Plugin 子类                                           ║
        ║   → 创建插件实例                                               ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: _initialize_plugin(plugin)                             ║
        ║   → 调用 plugin.on_load(context)                               ║
        ║   → 收集 plugin.register_tools()                               ║
        ║   → 收集 plugin.register_hooks()                               ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: (运行时) trigger_hook(...)                            ║
        ║   → 遍历所有已注册的钩子                                       ║
        ║   → 调用钩子方法                                               ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 5: unload_all()                                          ║
        ║   → 调用每个 plugin.on_unload()                                ║
        ║   → 清空所有列表和字典                                         ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】动态模块加载
        ```python
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ```

    Examples:
        >>> # 获取管理器实例
        >>> manager = get_plugin_manager()
        >>>
        >>> # 设置上下文
        >>> manager.set_context({
        ...     "client": GeneCodeClient(),
        ...     "project": {"name": "my-project", "path": "/workspace", "description": None},
        ...     "directory": "/workspace",
        ...     "worktree": "",
        ...     "server_url": "http://localhost:4096"
        ... })
        >>>
        >>> # 加载插件
        >>> config = {
        ...     "plugins": [
        ...         {"path": "/path/to/plugin.py", "enabled": True}
        ...     ]
        ... }
        >>> await manager.load_plugins(config)
        >>>
        >>> # 触发钩子
        >>> await manager.trigger_hook("on_event", event)
        >>>
        >>> # 获取工具
        >>> tools = manager.get_tools()

    See Also:
        - Plugin: 插件基类
        - PluginHooks: 钩子接口
    """

    def __init__(self) -> None:
        """初始化插件管理器

        【技术点】构造函数
            - 初始化空列表和字典
            - 准备接收插件
        """
        self.plugins: List[Plugin] = []
        """已加载的插件列表"""

        self.hooks: List['PluginHooks'] = []
        """已注册的钩子列表"""

        self.tools: Dict[str, 'Tool'] = {}
        """已注册的工具字典

        【格式】
            {工具名称: 工具实例}

        【冲突处理】
            如果多个插件提供同名工具，后加载的覆盖先加载的
        """

        self._context: Optional[PluginContext] = None
        """插件上下文（可选）

        【说明】
            如果未设置，使用默认上下文
        """

    # ============================================================
    # 上下文管理
    # ============================================================

    def set_context(self, context: PluginContext) -> None:
        """设置插件上下文

        【功能说明】
            设置传递给所有插件 on_load 的上下文信息

        【执行时机】
            应该在 load_plugins 之前调用

        Args:
            context: 插件上下文字典

        Examples:
            >>> manager = get_plugin_manager()
            >>> manager.set_context({
            ...     "client": GeneCodeClient(),
            ...     "project": {"name": "demo", "path": "/workspace", "description": None},
            ...     "directory": "/workspace",
            ...     "worktree": "",
            ...     "server_url": "http://localhost:4096"
            ... })
        """
        self._context = context

    def _create_context(self) -> PluginContext:
        """创建插件上下文

        【功能说明】
            返回当前上下文，如果未设置则返回默认上下文

        【技术点】空对象模式
            - 提供默认值避免 None 检查
            - 确保上下文始终可用

        Returns:
            插件上下文字典
        """
        if self._context:
            return self._context

        # 默认空上下文
        return PluginContext(
            client=GeneCodeClient(),
            project=ProjectInfo(
                name="",
                path="",
                description=None
            ),
            directory="",
            worktree="",
            server_url=""
        )

    # ============================================================
    # 插件加载
    # ============================================================

    async def load_plugins(self, config: Dict) -> None:
        """加载配置中的插件

        【功能说明】
            从配置字典中读取插件列表，逐个加载和初始化

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: config = {"plugins": [...]}                             ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ for plugin_spec in config.get("plugins", []):                 ║
            ║   if not plugin_spec.get("enabled", True):                    ║
            ║       continue  # 跳过禁用的插件                              ║
            ║   → plugin = await self._load_plugin(plugin_spec)             ║
            ║   → if plugin: await self._initialize_plugin(plugin)          ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            config: 配置字典，格式:
                ```yaml
                plugins:
                  - name: "hello"
                    path: "~/.genecode/plugins/hello.py"
                    enabled: true
                  - name: "git-helper"
                    path: "~/.genecode/plugins/git.py"
                    enabled: false
                ```

        Examples:
            >>> await manager.load_plugins({
            ...     "plugins": [
            ...         {"path": "/path/to/plugin.py", "enabled": True}
            ...     ]
            ... })
        """
        plugins_list = config.get("plugins", [])

        for plugin_spec in plugins_list:
            # 检查是否启用
            if not plugin_spec.get("enabled", True):
                print(f"插件已禁用: {plugin_spec.get('name', plugin_spec.get('path'))}")
                continue

            # 加载插件
            plugin = await self._load_plugin(plugin_spec)
            if plugin:
                await self._initialize_plugin(plugin)

    async def _load_plugin(self, plugin_spec: Dict) -> Optional[Plugin]:
        """加载单个插件

        【功能说明】
            从文件路径动态加载插件模块，查找 Plugin 子类并实例化

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 解析路径                                               ║
            ║   → plugin_path = Path(plugin_spec["path"]).expanduser()      ║
            ║   → 检查文件是否存在                                          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 动态导入模块                                           ║
            ║   → spec = importlib.util.spec_from_file_location(...)        ║
            ║   → module = importlib.util.module_from_spec(spec)            ║
            ║   → spec.loader.exec_module(module)                           ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 查找插件类                                           ║
            ║   → 遍历模块属性                                              ║
            ║   → 查找 Plugin 的子类                                       ║
            ║   → 排除 Plugin 本身                                         ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 实例化并返回                                          ║
            ║   → return plugin_class()                                     ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【技术点】动态模块加载
            - importlib.util 提供动态导入功能
            - spec_from_file_location 创建模块规范
            - module_from_spec 创建空模块
            - exec_module 执行模块代码

        Args:
            plugin_spec: 插件规范，包含 path 字段

        Returns:
            插件实例，如果加载失败则返回 None

        Examples:
            >>> plugin = await manager._load_plugin({"path": "/path/to/plugin.py"})
            >>> if plugin:
            ...     print(f"已加载: {plugin.name} v{plugin.version}")
        """
        plugin_path = Path(plugin_spec["path"]).expanduser()

        # 检查文件是否存在
        if not plugin_path.exists():
            print(f"插件文件不存在: {plugin_path}")
            return None

        # 动态加载插件模块
        try:
            spec = importlib.util.spec_from_file_location(
                plugin_path.stem,
                plugin_path
            )
            if spec is None or spec.loader is None:
                print(f"无法创建模块规范: {plugin_path}")
                return None

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

        except Exception as e:
            print(f"加载插件模块失败 {plugin_path}: {e}")
            return None

        # 查找插件类
        try:
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                # 检查是否是 Plugin 的子类，且不是 Plugin 本身
                if (isinstance(attr, type) and
                    issubclass(attr, Plugin) and
                    attr != Plugin):
                    plugin_instance = attr()
                    print(f"已加载插件: {plugin_instance.name} v{plugin_instance.version}")
                    return plugin_instance

            print(f"未找到 Plugin 子类: {plugin_path}")
            return None

        except Exception as e:
            print(f"查找插件类失败 {plugin_path}: {e}")
            return None

    async def _initialize_plugin(self, plugin: Plugin) -> None:
        """初始化插件

        【功能说明】
            调用插件的生命周期方法，注册工具和钩子

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 添加到插件列表                                         ║
            ║   → self.plugins.append(plugin)                                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 调用 on_load                                           ║
            ║   → await plugin.on_load(self._create_context())              ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 注册工具                                               ║
            ║   → for name, tool in plugin.register_tools().items():        ║
            ║   →     self.tools[name] = tool                                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 注册钩子                                               ║
            ║   → hooks = plugin.register_hooks()                            ║
            ║   → if hooks: self.hooks.append(hooks)                        ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            plugin: 插件实例

        Examples:
            >>> await manager._initialize_plugin(plugin)
        """
        # 添加到插件列表
        self.plugins.append(plugin)

        # 调用 on_load
        try:
            await plugin.on_load(self._create_context())
        except Exception as e:
            print(f"插件 {plugin.name} on_load 失败: {e}")
            # 不继续注册工具和钩子

        # 注册工具
        try:
            for name, tool in plugin.register_tools().items():
                self.tools[name] = tool
                print(f"  已注册工具: {name}")
        except Exception as e:
            print(f"插件 {plugin.name} 注册工具失败: {e}")

        # 注册钩子
        try:
            hooks = plugin.register_hooks()
            if hooks:
                self.hooks.append(hooks)
                print(f"  已注册钩子")
        except Exception as e:
            print(f"插件 {plugin.name} 注册钩子失败: {e}")

    # ============================================================
    # 钩子触发
    # ============================================================

    async def trigger_hook(
        self,
        hook_name: str,
        *args: Any,
        **kwargs: Any
    ) -> None:
        """触发所有插件的钩子

        【功能说明】
            遍历所有已注册的钩子，调用指定名称的钩子方法

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ for hooks in self.hooks:                                        ║
            ║   → hook = getattr(hooks, hook_name, None)                     ║
            ║   → if hook:                                                    ║
            ║   →     try: await hook(*args, **kwargs)                       ║
            ║   →     except Exception as e: print(f"Hook error: {e}")       ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【技术点】错误隔离
            - 单个钩子的错误不会影响其他钩子
            - 错误被捕获并记录，继续执行下一个钩子

        Args:
            hook_name: 钩子方法名，如 "on_event", "on_tool_execute_before"
            *args: 传递给钩子的位置参数
            **kwargs: 传递给钩子的关键字参数

        Examples:
            >>> from .hooks import Event
            >>> from datetime import datetime
            >>>
            >>> event = Event(
            ...     type="tool.executed",
            ...     timestamp=datetime.now(),
            ...     data={"tool": "read"}
            ... )
            >>> await manager.trigger_hook("on_event", event)
        """
        for hooks in self.hooks:
            hook = getattr(hooks, hook_name, None)
            if hook:
                try:
                    await hook(*args, **kwargs)
                except Exception as e:
                    print(f"钩子 {hook_name} 执行失败: {e}")

    # ============================================================
    # 工具获取
    # ============================================================

    def get_tools(self) -> Dict[str, 'Tool']:
        """获取所有注册的工具

        【功能说明】
            返回所有插件注册的工具字典

        【技术点】返回副本
            - 返回工具字典的副本
            - 防止外部直接修改内部状态

        Returns:
            工具名称到工具实例的映射字典

        Examples:
            >>> tools = manager.get_tools()
            >>> for name, tool in tools.items():
            ...     print(f"{name}: {tool.description}")
        """
        return self.tools.copy()

    # ============================================================
    # 插件卸载
    # ============================================================

    async def unload_all(self) -> None:
        """卸载所有插件

        【功能说明】
            调用所有插件的 on_unload 方法，清空所有状态

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ for plugin in self.plugins:                                     ║
            ║   → try: await plugin.on_unload()                              ║
            ║   → except Exception as e: print(f"Unload error: {e}")        ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ self.plugins.clear()                                            ║
            ║ self.tools.clear()                                              ║
            ║ self.hooks.clear()                                              ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Examples:
            >>> await manager.unload_all()
            >>> print("所有插件已卸载")
        """
        for plugin in self.plugins:
            try:
                await plugin.on_unload()
            except Exception as e:
                print(f"插件 {plugin.name} on_unload 失败: {e}")

        self.plugins.clear()
        self.tools.clear()
        self.hooks.clear()


# ============================================================
# 全局插件管理器访问函数
# ============================================================

def get_plugin_manager() -> PluginManager:
    """获取全局插件管理器实例

    【设计模式】单例模式
        - 全局只有一个插件管理器实例
        - 第一次调用时创建，后续调用返回同一实例

    【技术点】延迟初始化
        - 模块级变量初始化为 None
        - 第一次调用时创建实例
        - 避免不必要的内存占用

    Returns:
        全局插件管理器实例

    Examples:
        >>> manager = get_plugin_manager()
        >>> # 使用管理器...
        >>> manager2 = get_plugin_manager()
        >>> assert manager is manager2  # 同一个实例
    """
    global _plugin_manager

    if _plugin_manager is None:
        _plugin_manager = PluginManager()

    return _plugin_manager
