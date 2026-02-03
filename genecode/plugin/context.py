"""
============================================================
插件上下文 (Plugin Context)
============================================================

【模块说明】
    定义插件运行时所需的上下文信息

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        插件上下文架构                             ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   PluginContext (TypedDict)                                     ║
    ║   ├── client: GeneCodeClient    # GeneCode SDK 客户端           ║
    ║   ├── project: ProjectInfo      # 项目信息                      ║
    ║   ├── directory: str            # 工作目录                      ║
    ║   ├── worktree: str             # Git worktree 路径             ║
    ║   └── server_url: str           # 服务器 URL                    ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 数据传输对象模式 (Data Transfer Object): 纯数据结构，无行为

【技术点】
    - TypedDict: Python 3.8+ 提供的结构化类型提示
    - Optional: 表示可选字段

【功能】
    - 提供插件运行时的环境信息
    - 标准化插件与主系统的数据交换格式

【相关文件】
    - base.py: Plugin 基类使用此上下文
    - manager.py: PluginManager 设置上下文
"""

from typing import TypedDict, Optional


# ============================================================
# 项目信息 (Project Info)
# ============================================================


class ProjectInfo(TypedDict):
    """项目信息

    【技术点】TypedDict
        使用 TypedDict 定义字典的结构类型，提供类型检查和 IDE 提示

    【为什么用 TypedDict 而不是 dataclass】
        - TypedDict 更轻量，适合纯数据结构
        - 与 JSON 序列化/反序列化更自然
        - 兼容普通字典，无需转换

    Attributes:
        name: 项目名称
        path: 项目根目录路径
        description: 项目描述（可选）

    Examples:
        >>> project: ProjectInfo = {
        ...     "name": "my-project",
        ...     "path": "/home/user/projects/my-project",
        ...     "description": "My awesome project"
        ... }

    See Also:
        - PluginContext: 使用 ProjectInfo 作为上下文的一部分
    """

    name: str
    path: str
    description: Optional[str]


# ============================================================
# GeneCode SDK 客户端占位
# ============================================================


class GeneCodeClient:
    """GeneCode SDK 客户端

    【设计模式】外观模式 (Facade Pattern)
        提供简化的接口访问 GeneCode 功能

    【说明】
        目前是占位实现，未来可以扩展为完整的 SDK 客户端，
        支持插件与 GeneCode 服务器通信。

    【未来功能】
        - send_message(): 发送消息到会话
        - get_session(): 获取会话信息
        - execute_tool(): 调用工具

    Examples:
        >>> client = GeneCodeClient()
        >>> # 未来可能的使用方式
        >>> # await client.send_message(session_id, "hello")
    """

    def __init__(self) -> None:
        """初始化客户端

        【实现说明】
            当前为占位实现，不建立实际连接
        """
        pass


# ============================================================
# 插件上下文 (Plugin Context)
# ============================================================


class PluginContext(TypedDict):
    """插件上下文

    【功能说明】
        提供给插件的运行环境信息。插件通过这些上下文
        了解当前运行状态，并与 GeneCode 系统交互。

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ Step 1: PluginManager.set_context() 设置全局上下文               ║
        ║   → 创建 PluginContext 字典                                     ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 插件加载时                                              ║
        ║   → plugin.on_load(context) 获取上下文                          ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 插件使用上下文                                          ║
        ║   → 访问项目信息、工作目录、服务器 URL 等                       ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】TypedDict 类型安全
        - 类型检查器可以验证字段类型
        - IDE 可以提供代码补全
        - 运行时行为与普通字典完全一致

    Attributes:
        client: GeneCode SDK 客户端实例
        project: 项目信息（名称、路径、描述）
        directory: 当前工作目录
        worktree: Git worktree 路径（如果使用）
        server_url: GeneCode 服务器 URL

    Examples:
        >>> context: PluginContext = {
        ...     "client": GeneCodeClient(),
        ...     "project": {
        ...         "name": "my-project",
        ...         "path": "/workspace",
        ...         "description": "Test project"
        ...     },
        ...     "directory": "/workspace",
        ...     "worktree": "/workspace/.git/worktrees/feature",
        ...     "server_url": "http://localhost:4096"
        ... }
        >>>
        >>> # 插件中使用
        >>> class MyPlugin(Plugin):
        ...     async def on_load(self, context: PluginContext):
        ...         print(f"加载到项目: {context['project']['name']}")

    See Also:
        - Plugin: 插件基类，接收此上下文
        - PluginManager: 管理器设置和传递上下文
        - 相关文件: genecode/plugin/base.py, genecode/plugin/manager.py
    """

    client: GeneCodeClient
    project: ProjectInfo
    directory: str
    worktree: str
    server_url: str
