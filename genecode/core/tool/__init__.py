"""
============================================================
GeneCode - 工具系统模块
============================================================

本模块定义了工具系统的核心抽象和接口。

【模块职责】
    1. 定义工具抽象基类
    2. 提供工具注册表
    3. 管理工具生命周期

【设计模式】
    - 策略模式: 每个工具是一种执行策略
    - 注册表模式: 工具注册和发现
    - 依赖注入: 通过 ToolContext 注入依赖
    - 泛型模式: Tool[T] 使用类型变量表示输入类型

【设计决策】为什么用抽象基类而不是函数
    原因 1: 状态管理 - 工具可以有初始化状态（如解析器）
    原因 2: 扩展性 - 子类可以添加特定方法和属性
    原因 3: 类型安全 - 泛型确保输入输出类型正确
    原因 4: 文档完整 - 类可以包含详细的文档字符串

    对比方案: 函数式工具
    缺点: 无状态、难以扩展、类型检查困难

【设计决策】为什么用注册表而不是直接导入
    原因 1: 动态发现 - 插件可以注册新工具
    原因 2: 解耦 - 代理不需要知道具体工具类
    原因 3: 配置化 - 可以通过配置启用/禁用工具
    原因 4: 可测试 - 容易在测试中替换工具实现

    对比方案: 直接导入工具类
    缺点: 硬编码依赖、难以扩展、不支持插件

【设计决策】为什么用泛型 Tool[T]
    原因 1: 类型安全 - IDE 可以检查输入参数类型
    原因 2: 代码提示 - IDE 可以提示正确的字段
    原因 3: 自文档 - 类型本身就是文档
    原因 4: 验证自动化 - Pydantic 自动验证输入

    例如:
        ReadTool(Tool[ReadInput]) - 输入是 ReadInput 类型
        WriteTool(Tool[WriteInput]) - 输入是 WriteInput 类型

【设计决策】为什么工具返回 ToolOutput 而不是直接返回数据
    原因 1: 统一格式 - 所有工具返回相同结构
    原因 2: 错误处理 - success 字段区分成功/失败
    原因 3: 调试友好 - error 字段包含错误信息
    原因 4: 类型灵活 - data 可以是任意类型

    对比方案: 直接返回结果或抛出异常
    缺点: 格式不统一、异常处理复杂

【相关文件】
    - 基类: 本文件 (Tool, ToolContext)
    - 注册表: genecode/core/tool/registry.py
    - 具体工具: genecode/core/tool/tools/*.py
    - 权限检查: genecode/permission/
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel, Field, PrivateAttr
from enum import Enum


# ============================================================
# 类型变量 (Type Variables)
# ============================================================

T = TypeVar("T", bound=BaseModel)
"""工具输入类型变量"""

R = TypeVar("R")
"""工具输出类型变量"""


# ============================================================
# 工具上下文 (Tool Context)
# ============================================================


class ToolContext(BaseModel):
    """工具执行上下文

    【设计模式】上下文对象 (Context Object)
        封装工具执行所需的环境信息

    属性说明:
        cwd: 当前工作目录
        session_id: 会话 ID
        project_path: 项目路径
        abort: 中止信号，用于取消长时间运行的工具
        ask: 权限请求回调，用于工具请求用户批准

    使用场景:
        - 工具需要知道当前工作目录
        - 工具需要访问会话信息
        - 用户可能需要中止工具执行
        - 工具需要请求权限批准

    Examples:
        >>> context = ToolContext(
        ...     cwd="/home/user/project",
        ...     session_id="abc-123",
        ...     project_path="/home/user/project",
        ...     ask=lambda req: PermissionResponse(...)
        ... )
    """

    cwd: str = Field(..., description="当前工作目录")
    session_id: str = Field(..., description="会话 ID")
    project_path: str = Field(..., description="项目路径")

    # 【技术点】中止信号
    # 使用 PrivateAttr 定义私有属性（Pydantic 2.x 要求）
    # 使用 threading.Event 或 asyncio.Event
    # 这里简化为布尔检查
    _abort: bool = PrivateAttr(default=False)

    # 【技术点】权限请求回调
    # 使用 Callable 定义回调函数类型
    # 工具可以通过此回调请求用户批准
    _ask: Optional[Callable[[Dict[str, Any]], Any]] = PrivateAttr(default=None)

    @property
    def is_aborted(self) -> bool:
        """检查是否被中止"""
        return self._abort

    def abort(self) -> None:
        """中止执行"""
        self._abort = True

    def set_ask_callback(self, ask_fn: Callable[[Dict[str, Any]], Any]) -> None:
        """设置权限请求回调

        【依赖注入】允许外部注入权限处理逻辑

        Args:
            ask_fn: 权限请求回调函数
                    接收权限请求字典，返回响应

        Examples:
            >>> def my_ask(request):
            ...     # 处理权限请求
            ...     return PermissionResponse(...)
            >>> context.set_ask_callback(my_ask)
        """
        self._ask = ask_fn

    async def ask(self, request: Dict[str, Any]) -> Any:
        """请求权限批准

        【核心方法】工具调用此方法请求用户批准

        Args:
            request: 权限请求字典，包含：
                     - permission: 权限名称
                     - patterns: 匹配模式列表
                     - always: 总是允许模式列表

        Returns:
            权限响应（类型由回调函数决定）

        Raises:
            RuntimeError: 未设置 ask 回调时调用

        Examples:
            >>> # 在工具中使用
            >>> await context.ask({
            ...     "permission": "bash",
            ...     "patterns": ["git status"],
            ...     "always": ["git *"]
            ... })
        """
        if self._ask is None:
            raise RuntimeError(
                "ToolContext.ask() 未设置回调函数。"
                "请在创建 context 后调用 set_ask_callback() 设置回调。"
            )
        return await self._ask(request)


# ============================================================
# 工具输出模型 (Tool Output)
# ============================================================


class ToolOutput(BaseModel):
    """工具执行结果

    【设计模式】结果对象 (Result Object)
        封装工具执行的结果，包含成功/失败状态

    属性说明:
        success: 是否成功
        data: 返回数据
        error: 错误信息（如果失败）
        metadata: 可选的元数据

    使用场景:
        - success=True, data="file content" - 成功读取文件
        - success=False, error="file not found" - 文件不存在

    Examples:
        >>> output = ToolOutput(
        ...     success=True,
        ...     data="file content here"
        ... )
        >>> if output.success:
        ...     print(output.data)
    """

    success: bool = Field(..., description="是否成功")
    data: Any = Field(default=None, description="返回数据")
    error: Optional[str] = Field(default=None, description="错误信息")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")

    @classmethod
    def success_result(cls, data: Any, **metadata) -> "ToolOutput":
        """创建成功结果

        【工厂方法】便捷的成功结果创建

        Args:
            data: 返回数据
            **metadata: 元数据

        Returns:
            ToolOutput: 成功结果

        Examples:
            >>> output = ToolOutput.success_result("Hello, World!")
        """
        return cls(success=True, data=data, metadata=metadata)

    @classmethod
    def error_result(cls, error: str, **metadata) -> "ToolOutput":
        """创建错误结果

        【工厂方法】便捷的错误结果创建

        Args:
            error: 错误信息
            **metadata: 元数据

        Returns:
            ToolOutput: 错误结果

        Examples:
            >>> output = ToolOutput.error_result("File not found")
        """
        return cls(success=False, error=error, metadata=metadata)


# ============================================================
# 工具基类 (Tool Base Class)
# ============================================================


class Tool(ABC):
    """工具抽象基类

    【设计模式】策略模式 (Strategy Pattern)
        每个具体工具是一种执行策略

    【技术点】抽象基类 (ABC)
        使用 Python 的 abc 模块定义抽象类
        子类必须实现抽象方法 execute

    类属性说明:
        name: 工具名称，用于注册和调用
        description: 工具描述，用于 LLM 理解工具用途
        input_schema: 输入参数的 Pydantic 模型
        permission_required: 是否需要权限检查

    使用示例:
        >>> class MyTool(Tool):
        ...     name = "mytool"
        ...     description = "我的工具"
        ...     input_schema = MyInput
        ...
        ...     async def execute(self, input, context):
        ...         return ToolOutput.success_result(...)
    """

    # 类属性 - 子类需要覆盖
    name: str = "base_tool"
    description: str = "基础工具"
    input_schema: Type[BaseModel] = BaseModel
    permission_required: bool = True

    @abstractmethod
    async def execute(self, input: BaseModel, context: ToolContext) -> ToolOutput:
        """执行工具

        【核心方法】工具的主要执行逻辑

        【技术点】异步方法
            使用 async def 定义，支持异步 I/O

        Args:
            input: 输入参数，根据 input_schema 类型化
            context: 执行上下文，包含工作目录、会话 ID 等

        Returns:
            ToolOutput: 执行结果

        Raises:
            可以抛出异常，会被调用者捕获并转换为错误结果

        实现示例:
            >>> async def execute(self, input, context):
            ...     try:
            ...         result = await self._do_work(input, context)
            ...         return ToolOutput.success_result(result)
            ...     except Exception as e:
            ...         return ToolOutput.error_result(str(e))
        """
        pass

    def get_schema(self) -> Dict[str, Any]:
        """获取工具的 JSON Schema

        【技术点】JSON Schema
            将 Pydantic 模型转换为 JSON Schema
            用于 LLM 理解工具的参数格式

        Returns:
            Dict: JSON Schema 格式的工具定义

        Examples:
            >>> schema = tool.get_schema()
            >>> print(schema["name"])
            'read'
        """
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema.model_json_schema(),
        }

    def validate_input(self, data: Dict[str, Any]) -> BaseModel:
        """验证输入数据

        【技术点】数据验证
            使用 Pydantic 进行类型和约束验证

        Args:
            data: 原始输入数据字典

        Returns:
            BaseModel: 验证后的输入对象

        Raises:
            ValidationError: 数据验证失败

        Examples:
            >>> try:
            ...     input = tool.validate_input({"file_path": "/path/to/file"})
            ... except ValidationError as e:
            ...     print(f"验证失败: {e}")
        """
        return self.input_schema.model_validate(data)


# ============================================================
# 工具注册表 (Tool Registry)
# ============================================================


class ToolRegistry:
    """工具注册表

    【设计模式】注册表模式 (Registry Pattern)
        集中管理所有可用工具

    【技术点】单例模式
        全局只有一个注册表实例

    使用示例:
        >>> registry = ToolRegistry()
        >>> registry.register(ReadTool())
        >>> tool = registry.get("read")
    """

    def __init__(self):
        """初始化注册表"""
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具

        Args:
            tool: 工具实例

        Raises:
            ValueError: 工具名称已存在

        Examples:
            >>> registry = ToolRegistry()
            >>> registry.register(ReadTool())
        """
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """获取工具

        Args:
            name: 工具名称

        Returns:
            Tool: 工具实例，不存在返回 None
        """
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """列出所有工具名称

        Returns:
            List[str]: 工具名称列表

        Examples:
            >>> tools = registry.list_tools()
            >>> print(tools)
            ['read', 'write', 'bash', 'glob', 'grep']
        """
        return list(self._tools.keys())

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """获取所有工具的 Schema

        Returns:
            List[Dict]: 所有工具的 JSON Schema

        用途:
            - 发送给 LLM，让其了解可用工具
            - 生成文档
        """
        return [tool.get_schema() for tool in self._tools.values()]

    def exists(self, name: str) -> bool:
        """检查工具是否存在

        Args:
            name: 工具名称

        Returns:
            bool: 工具是否存在
        """
        return name in self._tools


# ============================================================
# 全局工具注册表 (Global Tool Registry)
# ============================================================

_global_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """获取全局工具注册表

    【设计模式】单例模式
        全局只有一个工具注册表

    Returns:
        ToolRegistry: 全局工具注册表

    Examples:
        >>> registry = get_tool_registry()
        >>> tool = registry.get("read")
    """
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry


# ============================================================
# 工具装饰器 (Tool Decorator)
# ============================================================


def register_tool(tool_class: Type[Tool]) -> Type[Tool]:
    """工具注册装饰器

    【设计模式】装饰器模式 (Decorator Pattern)
        简化工具注册过程

    使用示例:
        >>> @register_tool
        >>> class MyTool(Tool):
        ...     name = "mytool"
        ...     ...

    等价于:
        >>> class MyTool(Tool):
        ...     ...
        >>> registry = get_tool_registry()
        >>> registry.register(MyTool())
    """
    registry = get_tool_registry()
    registry.register(tool_class())
    return tool_class


# ============================================================
# 使用示例
# ============================================================


def example_usage():
    """工具系统使用示例"""

    # 获取注册表
    registry = get_tool_registry()

    # 创建并注册工具
    # (具体工具实现在 tools/*.py 中)

    # 列出所有工具
    tools = registry.list_tools()
    print(f"可用工具: {tools}")

    # 获取工具 Schema
    schemas = registry.get_all_schemas()
    for schema in schemas:
        print(f"工具: {schema['name']}")
        print(f"描述: {schema['description']}")


if __name__ == "__main__":
    example_usage()
