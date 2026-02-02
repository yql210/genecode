"""
============================================================
工具系统 (Tool System)
============================================================

【模块说明】
    定义插件工具基类和装饰器，简化工具创建

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        工具系统架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   创建工具的两种方式:                                           ║
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │ 方式1: 继承 Tool 基类                                   │   ║
    ║   │                                                          │   ║
    ║   │ class MyTool(Tool[MyInput]):                           │   ║
    ║   │     async def execute(self, input, context) -> Output: │   ║
    ║   │         # 实现工具逻辑                                   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │ 方式2: 使用 @tool 装饰器                                │   ║
    ║   │                                                          │   ║
    ║   │ @tool({                                                 │   ║
    ║   │     "name": "my_tool",                                  │   ║
    ║   │     "description": "...",                               │   ║
    ║   │     "parameters": {"arg": str},                         │   ║
    ║   │     "execute": lambda args, ctx: ...                    │   ║
    ║   │ })                                                       │   ║
    ║   │ class MyTool:                                           │   ║
    ║   │     pass                                                │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 模板方法模式 (Template Method): Tool 定义执行模板
    - 装饰器模式 (Decorator): @tool 简化工具创建
    - 工厂模式 (Factory): 装饰器动态生成工具类
    - 策略模式 (Strategy): 不同工具有不同的执行策略

【技术点】
    - 泛型类 (Generic[T]): 类型安全的工具输入
    - TypeVar: 类型变量定义
    - ABC: 抽象基类定义接口
    - 装饰器: 函数/类装饰器实现
    - Pydantic: 数据验证和序列化

【功能】
    - 工具基类定义
    - 工具输入/输出模型
    - 工具执行上下文
    - @tool 装饰器简化创建

【依赖】
    - 外部库: abc, typing, datetime (标准库)
    - 外部库: pydantic

【相关文件】
    - base.py: Plugin 使用工具
    - hooks.py: ToolContext 用于钩子
"""

from abc import ABC, abstractmethod
import inspect
from typing import Any, Dict, Type, Optional, Callable, TypeVar, Generic
from datetime import datetime
from pydantic import BaseModel, create_model


# ============================================================
# 类型变量定义
# ============================================================

T = TypeVar('T', bound=BaseModel)
"""工具输入类型变量

【技术点】泛型类型
    - T 必须是 BaseModel 的子类
    - 具体类型由工具类决定
    - 提供编译时类型检查
"""


# ============================================================
# 工具输入/输出基类
# ============================================================

class ToolInput(BaseModel):
    """工具输入基类

    【功能说明】
        所有工具的输入参数都应继承此类

    【技术点】Pydantic 模型
        - 自动数据验证
        - JSON 序列化/反序列化
        - 类型提示和 IDE 支持

    Examples:
        >>> class ReadInput(ToolInput):
        ...     file_path: str
        ...     offset: Optional[int] = None
    """

    pass


class ToolOutput(BaseModel):
    """工具输出基类

    【功能说明】
        工具执行的标准返回格式

    Attributes:
        success: 是否执行成功
        data: 返回数据（成功时）
        error: 错误信息（失败时）

    Examples:
        >>> # 成功输出
        >>> output = ToolOutput(
        ...     success=True,
        ...     data="file content here"
        ... )
        >>>
        >>> # 失败输出
        >>> output = ToolOutput(
        ...     success=False,
        ...     data=None,
        ...     error="File not found"
        ... )
    """

    success: bool
    """是否执行成功"""

    data: Any = None
    """返回数据

    【类型说明】
        可以是任意类型，具体取决于工具
        - read 工具: str (文件内容)
        - glob 工具: List[str] (文件路径列表)
        - bash 工具: str (命令输出)
    """

    error: Optional[str] = None
    """错误信息

    【说明】
        仅在 success=False 时有值
        包含错误描述信息
    """

    @classmethod
    def success_result(cls, data: Any) -> 'ToolOutput':
        """创建成功结果

        Args:
            data: 返回数据

        Returns:
            成功的 ToolOutput 实例

        Examples:
            >>> output = ToolOutput.success_result("Hello, World!")
        """
        return cls(success=True, data=data)

    @classmethod
    def error_result(cls, error: str) -> 'ToolOutput':
        """创建失败结果

        Args:
            error: 错误信息

        Returns:
            失败的 ToolOutput 实例

        Examples:
            >>> output = ToolOutput.error_result("File not found")
        """
        return cls(success=False, data=None, error=error)


# ============================================================
# 工具执行上下文
# ============================================================

class ToolContext(BaseModel):
    """工具执行上下文

    【功能说明】
        提供给工具的执行环境信息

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
# 工具抽象基类
# ============================================================

class Tool(ABC, Generic[T]):
    """工具抽象基类

    【设计模式】模板方法模式 (Template Method Pattern)
        定义工具执行的骨架，execute 方法由子类实现

    【技术点】泛型类
        - Generic[T] 表示这是一个泛型类
        - T 是工具输入的类型，由子类指定
        - 提供类型安全的接口

    【工具执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ Step 1: 工具被调用                                             ║
        ║   → tool.execute(input, context)                               ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 输入验证                                               ║
        ║   → Pydantic 自动验证 input_schema                             ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 执行工具逻辑                                           ║
        ║   → execute() 方法实现具体逻辑                                 ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: 返回结果                                               ║
        ║   → ToolOutput(success=True/False, data=..., error=...)        ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Attributes:
        name: 工具名称（子类必须定义）
        description: 工具描述（子类必须定义）
        input_schema: 输入参数类型（子类必须定义）

    Examples:
        >>> from pydantic import BaseModel
        >>>
        >>> class ReadInput(ToolInput):
        ...     file_path: str
        ...     offset: Optional[int] = None
        >>>
        >>> class ReadTool(Tool[ReadInput]):
        ...     name = "read"
        ...     description = "读取文件内容"
        ...     input_schema = ReadInput
        ...
        ...     async def execute(
        ...         self,
        ...         input: ReadInput,
        ...         context: ToolContext
        ...     ) -> ToolOutput:
        ...         # 读取文件逻辑
        ...         return ToolOutput.success_result(content)

    See Also:
        - tool: 装饰器简化工具创建
    """

    name: str
    """工具名称

    【要求】
        - 必须是唯一的标识符
        - 使用小写字母和下划线
        - 描述性命名，如 "read_file"
    """

    description: str
    """工具描述

    【用途】
        - 用于 AI 理解工具功能
        - 用于文档生成
        - 应该清晰说明工具的作用
    """

    input_schema: Type[ToolInput]
    """输入参数类型

    【技术点】类型作为值
        - 这是一个类型，不是实例
        - Pydantic 模型类
        - 用于验证输入参数
    """

    @abstractmethod
    async def execute(
        self,
        input: T,
        context: ToolContext
    ) -> ToolOutput:
        """执行工具

        【技术点】异步方法
            - 使用 async/await 语法
            - 支持异步 I/O 操作
            - 不阻塞事件循环

        Args:
            input: 工具输入参数，类型 T 由子类指定
            context: 执行上下文，包含工作目录等信息

        Returns:
            ToolOutput: 工具执行结果

        Raises:
            Exception: 执行过程中的错误会被捕获并转换为错误输出

        Examples:
            >>> async def execute(
            ...     self,
            ...     input: ReadInput,
            ...     context: ToolContext
            ... ) -> ToolOutput:
            ...     try:
            ...         with open(input.file_path) as f:
            ...             content = f.read()
            ...         return ToolOutput.success_result(content)
            ...     except FileNotFoundError as e:
            ...         return ToolOutput.error_result(str(e))
        """
        pass


# ============================================================
# 工具装饰器 (Tool Decorator)
# ============================================================

def tool(config: Dict[str, Any]) -> Callable[[Type], Type[Tool]]:
    """工具装饰器工厂

    【设计模式】装饰器模式 + 工厂模式
        - 装饰器简化工具创建
        - 工厂动态生成工具类

    【功能说明】
        简化工具创建的装饰器。不需要定义完整的类，
        只需提供配置即可自动生成工具类。

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 输入: @tool(config)                                             ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 1: 创建动态输入模型                                        ║
        ║   → create_input_schema(config["parameters"])                  ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 返回类装饰器                                            ║
        ║   → 装饰器修改被装饰的类                                       ║
        ║   → 添加 name, description, input_schema 属性                  ║
        ║   → 实现 execute 方法调用配置的 execute 函数                   ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ 输出: 修改后的类                                               ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】类装饰器
        - 装饰器接收类并返回修改后的类
        - 动态添加属性和方法
        - 闭包捕获配置参数

    Args:
        config: 工具配置字典，包含:
            - name: 工具名称 (str)
            - description: 工具描述 (str)
            - parameters: 参数类型定义 (Dict[str, Type])
            - execute: 执行函数 (Callable)

    Returns:
        类装饰器函数

    Examples:
        >>> # 使用装饰器创建简单工具
        >>> @tool({
        ...     "name": "greet",
        ...     "description": "向某人打招呼",
        ...     "parameters": {"name": str, "times": int},
        ...     "execute": lambda args, ctx: f"Hello, {args['name']}!" * args['times']
        ... })
        >>> class GreetTool:
        ...     pass
        >>>
        >>> # 在插件中使用
        >>> def register_tools(self):
        ...     return {"greet": GreetTool()}

    See Also:
        - Tool: 工具基类
    """

    # 提取配置
    tool_name = config["name"]
    tool_description = config["description"]
    parameters = config.get("parameters", {})
    execute_fn = config["execute"]

    # 创建输入模型
    input_schema = create_input_schema(parameters)

    # 返回类装饰器
    def decorator(cls: Type) -> Type[Tool]:
        """类装饰器

        【功能说明】
            修改被装饰的类，添加工具所需的属性和方法

        Args:
            cls: 被装饰的类

        Returns:
            修改后的类
        """

        # 设置类属性
        cls.name = tool_name
        cls.description = tool_description
        cls.input_schema = input_schema  # type: ignore

        # 添加 __init__ 方法
        original_init = cls.__init__

        def new_init(self) -> None:
            """初始化工具实例"""
            # 调用原始 __init__（如果有）
            if original_init is not object.__init__:
                original_init(self)
            # 保存执行函数
            self._execute_fn = execute_fn

        cls.__init__ = new_init

        # 添加 execute 方法
        async def execute(
            self,
            input: input_schema,  # type: ignore
            context: ToolContext
        ) -> ToolOutput:
            """执行工具

            【执行流程】
                ╔══════════════════════════════════════════════════════════╗
                ║ Step 1: 将 Pydantic 模型转换为字典                      ║
                ║   → input_dict = input.model_dump()                     ║
                ╠══════════════════════════════════════════════════════════╣
                ║ Step 2: 调用用户提供的执行函数                          ║
                ║   → 检测是否是异步函数                                  ║
                ║   → result = await/call execute_fn(input_dict, ctx)    ║
                ╠══════════════════════════════════════════════════════════╣
                ║ Step 3: 包装为 ToolOutput 返回                          ║
                ║   → return ToolOutput(success=True, data=result)        ║
                ╚══════════════════════════════════════════════════════════╝

            【技术点】异步调用
                - 支持同步和异步执行函数
                - 使用 inspect 检测函数类型
                - 自动选择正确的调用方式
            """
            import inspect

            # 将 Pydantic 模型转换为字典
            input_dict = input.model_dump()

            # 调用执行函数
            try:
                # 检查是否是协程函数
                if inspect.iscoroutinefunction(execute_fn):
                    result = await execute_fn(input_dict, context)
                else:
                    result = execute_fn(input_dict, context)
                return ToolOutput.success_result(result)
            except Exception as e:
                return ToolOutput.error_result(str(e))

        cls.execute = execute  # type: ignore

        return cls  # type: ignore

    return decorator


def create_input_schema(parameters: Dict[str, Type]) -> Type[ToolInput]:
    """创建输入模型

    【功能说明】
        根据参数类型定义动态创建 Pydantic 模型

    【技术点】动态模型创建
        - 使用 create_model 动态创建 Pydantic 模型
        - 支持任意参数组合

    Args:
        parameters: 参数名到类型的映射

    Returns:
        Pydantic 模型类

    Examples:
        >>> schema = create_input_schema({"name": str, "age": int})
        >>> # 返回一个动态创建的 Pydantic 模型
        >>> obj = schema(name="Alice", age=30)
    """
    if not parameters:
        # 没有参数时，使用空模型
        class EmptyInput(ToolInput):
            pass
        return EmptyInput

    # 使用 Pydantic 的 create_model 动态创建模型
    return create_model(
        'DynamicInput',
        __base__=ToolInput,
        **parameters
    )
