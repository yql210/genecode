"""
============================================================
插件系统 (Plugin System)
============================================================

【模块说明】
    GeneCode 插件系统，提供可扩展的插件架构

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        插件系统架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              PluginManager (插件管理器)                 │   ║
    ║   │  ├── load_plugins()      加载配置中的插件              │   ║
    ║   │  ├── trigger_hook()      触发所有插件钩子              │   ║
    ║   │  ├── get_tools()         获取所有注册的工具            │   ║
    ║   │  └── unload_all()        卸载所有插件                  │   ║
    ║   └───────────────────┬─────────────────────────────────────┘   ║
    ║                       │                                         ║
    ║         ┌─────────────┼─────────────┐                         ║
    ║         ▼             ▼             ▼                         ║
    ║   ┌─────────┐   ┌─────────┐   ┌─────────┐                     ║
    ║   │ Plugin  │   │  Hooks  │   │  Tool   │                     ║
    ║   │  (插件) │   │ (钩子)  │   │ (工具)  │                     ║
    ║   └─────────┘   └─────────┘   └─────────┘                     ║
    ║         ▲             ▲             ▲                         ║
    ║         │             │             │                         ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              第三方插件 (Plugins)                       │   ║
    ║   │  ├── examples/plugins/hello_plugin.py                   │   ║
    ║   │  └── ~/.genecode/plugins/*.py                          │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 模板方法模式 (Template Method): Plugin 定义插件生命周期
    - 观察者模式 (Observer): 钩子系统实现事件监听
    - 工厂模式 (Factory): Plugin 创建工具实例
    - 装饰器模式 (Decorator): @tool 简化工具创建
    - 单例模式 (Singleton): PluginManager 全局唯一实例
    - 外观模式 (Facade): 统一的插件管理接口

【技术点】
    - 抽象基类 (ABC): 定义插件接口规范
    - 动态导入 (importlib): 运行时加载插件模块
    - 类型注解 (TypedDict): 结构化上下文数据
    - 异步编程 (async/await): 非阻塞插件执行
    - 回调机制: 钩子函数注册与触发

【功能】
    - 插件生命周期管理（加载、初始化、卸载）
    - 工具注册与发现
    - 事件钩子系统
    - 插件配置管理
    - 错误隔离（插件错误不影响系统）

【依赖】
    - 外部库: abc, typing, importlib, pathlib (标准库)
    - 内部模块:
        - .context: 插件上下文定义
        - .base: 插件基类
        - .hooks: 钩子接口
        - .tool: 工具基类和装饰器
        - .manager: 插件管理器

【模块结构】
    genecode/plugin/
    ├── __init__.py       (本文件) - 模块导出
    ├── context.py        - 插件上下文定义
    ├── base.py           - Plugin 插件基类
    ├── hooks.py          - PluginHooks 钩子接口
    ├── tool.py           - Tool 工具基类和 @tool 装饰器
    └── manager.py        - PluginManager 插件管理器

【使用方式】
    # 加载插件
    from genecode.plugin import get_plugin_manager

    manager = get_plugin_manager()
    await manager.load_plugins(config)
    await manager.trigger_hook("on_event", event)

    # 获取插件工具
    tools = manager.get_tools()

【相关文件】
    - 插件设计文档: docs/plans/phase-05-plugin-system.md
    - 示例插件: examples/plugins/
    - 单元测试: tests/plugin/
"""

# ============================================================
# 模块导出
# ============================================================

# 插件上下文
from .context import (
    ProjectInfo,
    GeneCodeClient,
    PluginContext,
)

# 插件基类
from .base import Plugin

# 工具相关
from .tool import (
    Tool,
    ToolInput,
    ToolOutput,
    ToolContext,
    tool,
    create_input_schema,
)

# 钩子接口
from .hooks import (
    PluginHooks,
    Event,
    Message,
    PermissionRequest,
    PermissionResponse,
)

# 插件管理器
from .manager import (
    PluginManager,
    get_plugin_manager,
)

__all__ = [
    # 上下文
    "ProjectInfo",
    "GeneCodeClient",
    "PluginContext",
    # 基类
    "Plugin",
    # 工具
    "Tool",
    "ToolInput",
    "ToolOutput",
    "ToolContext",
    "tool",
    "create_input_schema",
    # 钩子
    "PluginHooks",
    "Event",
    "Message",
    "PermissionRequest",
    "PermissionResponse",
    # 管理器
    "PluginManager",
    "get_plugin_manager",
]
