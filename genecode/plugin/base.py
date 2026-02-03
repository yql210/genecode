"""
============================================================
插件基类 (Plugin Base)
============================================================

【模块说明】
    定义插件系统的核心抽象基类

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        插件系统架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              PluginManager (管理器)                     │   ║
    ║   └───────────────────┬─────────────────────────────────────┘   ║
    ║                       │ 加载/卸载                              ║
    ║                       ▼                                        ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              Plugin (抽象基类)                           │   ║
    ║   │  ├── name: str                                          │   ║
    ║   │  ├── version: str                                       │   ║
    ║   │  ├── description: str                                   │   ║
    ║   │  ├── on_load() ─────────┐                               │   ║
    ║   │  ├── on_unload()        │ 生命周期钩子                   │   ║
    ║   │  ├── register_tools() ──┼──> Dict[str, Tool]            │   ║
    ║   │  └── register_hooks() ──┴──> PluginHooks?               │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                       ▲                                        ║
    ║                       │ 继承                                   ║
    ║   ┌───────────────────┴─────────────────────────────────────┐   ║
    ║   │              具体插件 (HelloPlugin, GitPlugin...)       │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 模板方法模式 (Template Method Pattern): 定义插件生命周期骨架
    - 工厂方法模式 (Factory Method Pattern): register_tools() 让子类创建工具
    - 策略模式 (Strategy Pattern): 不同插件有不同的工具和钩子策略

【技术点】
    - ABC (Abstract Base Class): Python 抽象基类，强制子类实现抽象方法
    - @abstractmethod: 装饰器标记抽象方法
    - Dict[str, Tool]: 类型注解，表示工具字典
    - Optional[T]: 表示可选类型

【功能】
    - 定义插件生命周期（加载、卸载）
    - 提供工具注册接口
    - 提供钩子注册接口

【依赖】
    - 外部库: abc (标准库), typing (标准库)
    - 内部模块: .context (插件上下文), .hooks (钩子接口)

【相关文件】
    - context.py: PluginContext 定义
    - hooks.py: PluginHooks 钩子接口
    - tool.py: Tool 工具基类
    - manager.py: PluginManager 插件管理器
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional, TYPE_CHECKING

# 导入上下文类型
from .context import PluginContext

# 类型检查时导入，避免循环导入
if TYPE_CHECKING:
    from .tool import Tool
    from .hooks import PluginHooks


# ============================================================
# 插件基类 (Plugin Base Class)
# ============================================================


class Plugin(ABC):
    """插件基类

    【设计模式】模板方法模式 (Template Method Pattern)
        定义插件的生命周期骨架，子类实现具体步骤

    【插件生命周期】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ Step 1: PluginManager.load_plugins()                            ║
        ║   → 读取配置文件，获取插件列表                                  ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: PluginManager._load_plugin()                            ║
        ║   → 动态导入插件模块                                            ║
        ║   → 查找 Plugin 子类                                           ║
        ║   → 创建插件实例                                                ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: PluginManager._initialize_plugin()                      ║
        ║   → 调用 plugin.on_load(context)    【插件初始化资源】         ║
        ║   → 调用 plugin.register_tools()     【注册工具到管理器】       ║
        ║   → 调用 plugin.register_hooks()     【注册钩子到管理器】       ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: (运行时) 钩子被触发                                     ║
        ║   → on_event, on_tool_execute_before, ...                       ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 5: PluginManager.unload_all()                              ║
        ║   → 调用 plugin.on_unload()           【插件清理资源】          ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】抽象基类 (Abstract Base Class)
        - 使用 ABC 作为元类，使类成为抽象基类
        - @abstractmethod 标记的方法必须在子类中实现
        - 抽象类不能直接实例化，只能被子类继承

    Attributes:
        name: 插件名称（必须由子类定义）
        version: 插件版本（必须由子类定义），建议使用语义化版本
        description: 插件描述（可选），用于文档和日志

    Examples:
        >>> class HelloPlugin(Plugin):
        ...     name = "hello"
        ...     version = "1.0.0"
        ...     description = "Hello World 示例插件"
        ...
        ...     async def on_load(self, context: PluginContext):
        ...         print(f"加载插件到: {context['directory']}")
        ...
        ...     async def on_unload(self):
        ...         print("卸载插件")
        ...
        ...     def register_tools(self):
        ...         return {"hello": HelloTool()}

    See Also:
        - PluginManager: 加载和管理插件实例
        - PluginHooks: 钩子接口定义
        - 相关文件: genecode/plugin/manager.py
    """

    # ============================================================
    # 插件元数据（子类必须覆盖）
    # ============================================================

    name: str
    """插件名称

    【要求】
        - 必须是唯一的，用于标识插件
        - 建议使用小写字母和连字符，如 "hello-plugin"
        - 不能包含空格或特殊字符
    """

    version: str
    """插件版本

    【格式建议】语义化版本 (Semantic Versioning)
        - 格式: MAJOR.MINOR.PATCH
        - MAJOR: 不兼容的 API 变更
        - MINOR: 向后兼容的功能新增
        - PATCH: 向后兼容的问题修复

        例如: "1.0.0", "2.3.15", "0.1.0-beta"
    """

    description: str = ""
    """插件描述

    【用途】
        - 用于日志输出
        - 用于插件列表显示
        - 用于文档生成

    默认为空字符串，子类可以选择覆盖
    """

    # ============================================================
    # 生命周期钩子（子类必须实现）
    # ============================================================

    @abstractmethod
    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用

        【执行时机】
            插件被成功加载并实例化后，在注册工具和钩子之前调用

        【用途】
            - 初始化插件资源（如数据库连接、网络连接）
            - 验证运行环境
            - 加载配置数据
            - 设置初始状态

        【技术点】异步方法
            - 使用 async/await 语法
            - 允许执行异步 I/O 操作
            - 避免阻塞插件加载过程

        Args:
            context: 插件上下文，包含:
                - client: GeneCode SDK 客户端
                - project: 项目信息
                - directory: 工作目录
                - worktree: Git worktree 路径
                - server_url: 服务器 URL

        Raises:
            Exception: 如果初始化失败，插件不会被加载

        Examples:
            >>> async def on_load(self, context: PluginContext) -> None:
            ...     # 保存工作目录供后续使用
            ...     self.work_dir = context['directory']
            ...
            ...     # 初始化数据库连接
            ...     self.db = await asyncio.to_thread(
            ...         sqlite3.connect, f"{self.work_dir}/plugin.db"
            ...     )
            ...
            ...     # 打印加载信息
            ...     print(f"{self.name} v{self.version} 已加载")

        See Also:
            - on_unload: 清理资源
            - PluginContext: 上下文结构定义
        """
        pass

    @abstractmethod
    async def on_unload(self) -> None:
        """插件卸载时调用

        【执行时机】
            系统关闭或插件被主动卸载时调用

        【用途】
            - 清理插件资源（关闭连接、释放内存）
            - 保存持久化数据
            - 取消注册的监听器
            - 执行清理日志

        【技术点】资源清理
            - 应该清理 on_load 中分配的所有资源
            - 使用 try/finally 确保关键资源被释放
            - 避免在卸载过程中抛出异常

        Raises:
            Exception: 卸载错误应该被捕获并记录，不影响其他插件

        Examples:
            >>> async def on_unload(self) -> None:
            ...     # 关闭数据库连接
            ...     if hasattr(self, 'db'):
            ...         await asyncio.to_thread(self.db.close)
            ...
            ...     # 保存配置
            ...     await self._save_config()
            ...
            ...     print(f"{self.name} 已卸载")

        See Also:
            - on_load: 初始化资源
        """
        pass

    # ============================================================
    # 工具注册（子类可选覆盖）
    # ============================================================

    def register_tools(self) -> Dict[str, "Tool"]:
        """注册工具

        【功能说明】
            插件通过此方法提供自定义工具给 GeneCode 使用。
            这些工具会被注册到工具注册表，AI 代理可以调用它们。

        【执行时机】
            在 on_load 之后调用

        【技术点】工厂方法模式
            - 子类实现此方法，决定创建哪些工具实例
            - 返回工具字典，键为工具名称，值为工具实例
            - 工具名称应该具有描述性，如 "git_status"

        Returns:
            工具名称到工具实例的映射字典。
            空字典表示不提供任何工具。

            格式: {"tool_name": ToolInstance, ...}

        Examples:
            >>> def register_tools(self) -> Dict[str, Tool]:
            ...     from my_tools import GitStatusTool, GitDiffTool
            ...
            ...     return {
            ...         "git_status": GitStatusTool(),
            ...         "git_diff": GitDiffTool(),
            ...     }

            使用 @tool 装饰器简化:

            >>> from .tool import tool
            >>>
            >>> def register_tools(self) -> Dict[str, Tool]:
            ...     return {
            ...         "hello": tool({
            ...             "name": "hello",
            ...             "description": "Say hello",
            ...             "parameters": {"name": str},
            ...             "execute": lambda args, ctx: f"Hello, {args['name']}!"
            ...         })
            ...     }

        See Also:
            - Tool: 工具基类
            - tool: 工具装饰器
            - ToolRegistry: 工具注册表
        """
        return {}

    # ============================================================
    # 钩子注册（子类可选覆盖）
    # ============================================================

    def register_hooks(self) -> Optional["PluginHooks"]:
        """注册钩子

        【功能说明】
            插件通过此方法注册钩子处理器，用于响应系统事件。
            钩子允许插件在特定事件发生时执行自定义逻辑。

        【执行时机】
            在 on_load 和 register_tools 之后调用

        【技术点】观察者模式
            - 插件作为观察者，监听系统事件
            - 当事件发生时，管理器触发所有注册的钩子
            - 钩子可以修改事件数据或执行副作用

        Returns:
            钩子处理器实例，如果不需要钩子则返回 None

            返回的实例应该实现 PluginHooks 接口的所有需要的方法。

        Examples:
            >>> from .hooks import PluginHooks
            >>>
            >>> class MyHooks(PluginHooks):
            ...     async def on_tool_execute_before(self, tool, args, context):
            ...         print(f"工具 {tool} 即将执行")
            ...
            >>> def register_hooks(self) -> Optional[PluginHooks]:
            ...     return MyHooks()

        See Also:
            - PluginHooks: 钩子接口定义
            - PluginManager.trigger_hook: 触发钩子
        """
        return None
