"""
============================================================
钩子系统 (Plugin Hooks)
============================================================

【模块说明】
    定义插件钩子接口，允许插件响应系统事件

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        钩子系统架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   系统事件                                                       ║
    ║      │                                                          ║
    ║      ▼                                                          ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │         PluginManager.trigger_hook(hook_name, args)     │   ║
    ║   └────────────────────────────┬────────────────────────────┘   ║
    ║                                │ 遍历所有插件钩子               ║
    ║         ┌──────────────────────┼──────────────────────┐       ║
    ║         ▼                      ▼                      ▼       ║
    ║   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐   ║
    ║   │  Plugin 1   │      │  Plugin 2   │      │  Plugin 3   │   ║
    ║   │  .hooks.xxx │      │  .hooks.xxx │      │  .hooks.xxx │   ║
    ║   └─────────────┘      └─────────────┘      └─────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 观察者模式 (Observer Pattern): 插件观察并响应系统事件
    - 模板方法模式 (Template Method): 定义钩子接口，子类选择性实现

【技术点】
    - 抽象基类 (ABC): 定义钩子接口规范
    - 可选方法: 钩子方法都是可选的，插件只需实现需要的
    - 异步执行: 所有钩子方法都是异步的
    - 错误隔离: 单个插件钩子错误不影响其他插件

【功能】
    - 事件监听: 监听系统事件
    - 工具拦截: 在工具执行前后注入逻辑
    - 消息处理: 拦截和处理消息
    - 权限干预: 在权限请求时介入

【钩子类型】
    1. 生命周期钩子: on_load, on_unload
    2. 事件钩子: on_event
    3. 工具钩子: on_tool_execute_before, on_tool_execute_after
    4. 消息钩子: on_message
    5. 权限钩子: on_permission_ask

【依赖】
    - 外部库: abc, datetime, typing (标准库)
    - 外部库: pydantic (数据验证)

【相关文件】
    - base.py: Plugin 基类，使用钩子
    - manager.py: PluginManager 触发钩子
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel


# ============================================================
# 事件类型定义
# ============================================================

class Event(BaseModel):
    """基础事件

    【功能说明】
        表示系统中发生的任意事件

    Attributes:
        type: 事件类型标识符
        timestamp: 事件发生时间
        data: 事件携带的附加数据

    Examples:
        >>> event = Event(
        ...     type="tool.executed",
        ...     timestamp=datetime.now(),
        ...     data={"tool": "read", "file": "/path/to/file"}
        ... )
    """

    type: str
    """事件类型标识符

    【常见类型】
        - "tool.executed": 工具执行完成
        - "session.created": 会话创建
        - "session.destroyed": 会话销毁
        - "permission.asked": 权限请求
    """

    timestamp: datetime
    """事件发生时间"""

    data: Dict[str, Any]
    """事件携带的附加数据

    【数据格式】
        键值对字典，具体内容取决于事件类型
    """


class Message(BaseModel):
    """消息模型

    【功能说明】
        表示 AI 对话中的消息

    Attributes:
        id: 消息唯一标识符
        role: 消息角色 (user/assistant/system)
        content: 消息内容

    Examples:
        >>> msg = Message(
        ...     id="msg-123",
        ...     role="user",
        ...     content="帮我写一个函数"
        ... )
    """

    id: str
    """消息唯一标识符"""

    role: str
    """消息角色

    【可选值】
        - "user": 用户消息
        - "assistant": AI 助手消息
        - "system": 系统消息
    """

    content: str
    """消息内容"""


# ============================================================
# 权限请求/响应类型
# ============================================================

class PermissionRequest(BaseModel):
    """权限请求

    【功能说明】
        当需要用户授权操作时发出的请求

    Attributes:
        permission: 权限类型
        patterns: 需要匹配的模式列表
        always: 总是允许的模式列表

    Examples:
        >>> req = PermissionRequest(
        ...     permission="bash",
        ...     patterns=["git *"],
        ...     always=["git status", "git log"]
        ... )
    """

    permission: str
    """权限类型

    【常见类型】
        - "bash": Bash 命令执行
        - "write": 文件写入
        - "external_directory": 访问外部目录
    """

    patterns: List[str]
    """需要权限检查的模式列表

    【格式】
        使用 glob 风格的模式匹配
        例如: "*.py", "git *", "/tmp/*"
    """

    always: List[str]
    """总是允许的模式列表

    【用途】
        这些模式不需要询问用户，直接允许
        例如: ["git status", "git log", "ls -la"]
    """


class PermissionResponse(BaseModel):
    """权限响应

    【功能说明】
        插件可以返回此对象来干预权限决定

    Attributes:
        allowed: 是否允许操作
        reason: 决定原因（可选）

    Examples:
        >>> # 允许执行
        >>> resp = PermissionResponse(allowed=True)
        >>>
        >>> # 拒绝并说明原因
        >>> resp = PermissionResponse(
        ...     allowed=False,
        ...     reason="此命令可能危险"
        ... )
    """

    allowed: bool
    """是否允许操作"""

    reason: Optional[str] = None
    """决定原因

    【用途】
        当拒绝时，提供拒绝原因供用户查看
    """


# ============================================================
# 工具上下文类型
# ============================================================

class ToolContext(BaseModel):
    """工具执行上下文

    【功能说明】
        提供给工具钩子的上下文信息

    Attributes:
        cwd: 当前工作目录
        session_id: 会话 ID
        project_path: 项目根路径

    Examples:
        >>> ctx = ToolContext(
        ...     cwd="/workspace",
        ...     session_id="sess-123",
        ...     project_path="/workspace"
        ... )
    """

    cwd: str
    """当前工作目录"""

    session_id: str
    """会话 ID"""

    project_path: str
    """项目根路径"""


# ============================================================
# 钩子接口 (Plugin Hooks Interface)
# ============================================================

class PluginHooks(ABC):
    """插件钩子接口

    【设计模式】观察者模式 (Observer Pattern)
        插件作为观察者，通过实现钩子方法来响应系统事件

    【技术点】可选方法实现
        - 所有钩子方法都有默认实现 (pass)
        - 插件只需实现需要响应的钩子
        - 使用 ABC 确保这是一个接口类

    【钩子执行时机】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 钩子名称                │ 触发时机                 │ 用途           ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ on_load                │ 插件加载时              │ 初始化资源     ║
        ║ on_unload              │ 插件卸载时              │ 清理资源       ║
        ║ on_event               │ 任何事件发生            │ 事件监听       ║
        ║ on_tool_execute_before │ 工具执行前              │ 前置处理       ║
        ║ on_tool_execute_after  │ 工具执行后              │ 后置处理       ║
        ║ on_message             │ 消息创建/更新           │ 消息处理       ║
        ║ on_permission_ask      │ 权限请求时              │ 权限干预       ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【执行流程】
        1. 系统事件发生
        2. PluginManager.trigger_hook(hook_name, *args)
        3. 遍历所有已注册的 PluginHooks 实例
        4. 调用每个实例的对应钩子方法
        5. 捕获并记录错误，继续执行下一个插件

    Examples:
        >>> class MyHooks(PluginHooks):
        ...     async def on_tool_execute_before(self, tool, args, context):
        ...         print(f"工具 {tool} 即将执行，参数: {args}")
        ...
        ...     async def on_tool_execute_after(self, tool, result, context):
        ...         print(f"工具 {tool} 执行完成，结果: {result.success}")
        ...
        >>> class MyPlugin(Plugin):
        ...     def register_hooks(self):
        ...         return MyHooks()

    See Also:
        - Plugin: 插件基类，注册钩子
        - PluginManager: 管理器触发钩子
    """

    # ============================================================
    # 生命周期钩子
    # ============================================================

    async def on_load(self, context: 'PluginContext') -> None:
        """插件加载时钩子

        【执行时机】
            插件被加载并初始化后调用

        【用途】
            - 打印加载信息
            - 记录加载状态
            - 验证环境

        Args:
            context: 插件上下文

        Examples:
            >>> async def on_load(self, context):
            ...     print(f"钩子已加载，工作目录: {context['directory']}")
        """
        pass

    async def on_unload(self) -> None:
        """插件卸载时钩子

        【执行时机】
            插件被卸载前调用

        【用途】
            - 打印卸载信息
            - 保存状态

        Examples:
            >>> async def on_unload(self):
            ...     print("钩子即将卸载")
        """
        pass

    # ============================================================
    # 事件钩子
    # ============================================================

    async def on_event(self, event: Event) -> None:
        """任何事件发生时钩子

        【执行时机】
            系统中发布任何事件时触发

        【用途】
            - 事件日志记录
            - 指标收集
            - 事件过滤

        【技术点】事件驱动架构
            - 解耦事件发布者和订阅者
            - 支持多个订阅者监听同一事件

        Args:
            event: 事件对象，包含类型、时间戳和数据

        Examples:
            >>> async def on_event(self, event: Event) -> None:
            ...     if event.type == "tool.executed":
            ...         print(f"工具已执行: {event.data['tool']}")
        """
        pass

    # ============================================================
    # 工具钩子
    # ============================================================

    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: ToolContext
    ) -> None:
        """工具执行前钩子

        【执行时机】
            工具即将执行前，但在权限检查之后

        【用途】
            - 参数验证和修改
            - 执行前日志记录
            - 添加额外上下文

        【注意】
            - 不应该在这里修改 args（可能影响后续流程）
            - 如果需要阻止执行，抛出异常

        Args:
            tool: 工具名称 (如 "read", "write", "bash")
            args: 工具参数字典
            context: 工具执行上下文

        Examples:
            >>> async def on_tool_execute_before(
            ...     self, tool: str, args: dict, context: ToolContext
            ... ) -> None:
            ...     print(f"[钩子] 即将执行 {tool}，参数: {args}")
        """
        pass

    async def on_tool_execute_after(
        self,
        tool: str,
        result: Any,
        context: ToolContext
    ) -> None:
        """工具执行后钩子

        【执行时机】
            工具执行完成后，无论成功或失败

        【用途】
            - 结果日志记录
            - 指标收集（执行时间等）
            - 结果后处理

        Args:
            tool: 工具名称
            result: 工具执行结果
            context: 工具执行上下文

        Examples:
            >>> async def on_tool_execute_after(
            ...     self, tool: str, result: Any, context: ToolContext
            ... ) -> None:
            ...     if hasattr(result, 'success'):
            ...         print(f"[钩子] {tool} 执行{'成功' if result.success else '失败'}")
        """
        pass

    # ============================================================
    # 消息钩子
    # ============================================================

    async def on_message(self, message: Message) -> None:
        """消息创建/更新时钩子

        【执行时机】
            当新消息被创建或现有消息被更新时

        【用途】
            - 消息过滤
            - 消息日志
            - 消息转换

        Args:
            message: 消息对象

        Examples:
            >>> async def on_message(self, message: Message) -> None:
            ...     if message.role == "user":
            ...         print(f"[钩子] 用户消息: {message.content[:50]}...")
        """
        pass

    # ============================================================
    # 权限钩子
    # ============================================================

    async def on_permission_ask(
        self,
        request: PermissionRequest
    ) -> Optional[PermissionResponse]:
        """权限请求时钩子

        【执行时机】
            当系统需要请求用户权限时

        【用途】
            - 自动授权某些操作
            - 基于规则拦截危险操作
            - 权限审计日志

        【技术点】拦截器模式
            - 插件可以拦截并处理权限请求
            - 返回 None 表示不干预，由系统正常处理
            - 返回 PermissionResponse 则使用插件的决定

        Args:
            request: 权限请求对象

        Returns:
            权限响应对象，或 None 表示不干预

            - 返回 PermissionResponse(allowed=True): 自动允许
            - 返回 PermissionResponse(allowed=False): 自动拒绝
            - 返回 None: 不干预，系统正常询问用户

        Examples:
            >>> async def on_permission_ask(
            ...     self, request: PermissionRequest
            ... ) -> Optional[PermissionResponse]:
            ...     # 自动允许安全的 git 命令
            ...     if request.permission == "bash":
            ...         safe_cmds = ["git status", "git log", "git diff"]
            ...         if any(p in safe_cmds for p in request.patterns):
            ...             return PermissionResponse(allowed=True)
            ...
            ...     # 其他情况不干预
            ...     return None
        """
        return None
