# 教培性质代码开发指南

## 概述

GeneCode 项目是一个教培性质的项目，所有代码必须具有教学价值。这意味着代码不仅要能工作，还要能让学习者理解其背后的原理和设计思想。

## 核心原则

### 1. 中文注释优先

所有代码注释必须使用中文，确保中文学习者能够理解。

```python
# ✅ 推荐：中文注释
# 会话管理器 - 负责创建、存储和检索用户会话
class SessionManager:
    """会话管理器

    这个类管理着所有用户与 AI 代理的对话会话。
    每个会话包含对话历史、当前状态和元数据。

    设计模式: 单例模式 - 确保全局只有一个会话管理器实例
    """

    async def create_session(self, project_path: str) -> Session:
        """创建新会话

        Args:
            project_path: 项目根目录路径

        Returns:
            新创建的会话对象

        Raises:
            ValueError: 当 project_path 不存在时
        """
        pass

# ❌ 避免：纯英文注释（除非是专业术语）
# Session Manager - Manages user sessions
class SessionManager:
    pass
```

### 2. 函数文档模板

每个公开函数必须包含完整的文档字符串：

```python
async def execute_tool(
    self,
    tool_name: str,
    arguments: dict,
    context: ToolContext
) -> ToolResult:
    """执行工具调用

    这是代理与外部系统交互的核心方法。当 AI 决定使用某个工具时，
    会通过这个方法来执行实际的工具逻辑。

    【技术点】异步执行：使用 async/await 避免阻塞主线程
    【技术点】类型安全：通过 Pydantic 进行参数验证

    Args:
        tool_name: 工具名称，如 "read", "write", "bash"
                   对应文件: genecode/core/tool/*.py
        arguments: 工具参数，会根据工具类型进行验证
                   参数定义在各工具类的 input_schema 中
        context: 执行上下文，包含会话ID、工作目录等信息
                定义位置: genecode/core/tool/tool.py

    Returns:
        ToolResult: 工具执行结果
            - success: 是否成功
            - data: 返回数据
            - error: 错误信息（如果失败）

    Raises:
        ToolNotFoundError: 当工具不存在时
        ValidationError: 当参数验证失败时

    Examples:
        >>> result = await executor.execute_tool(
        ...     "read",
        ...     {"file_path": "/path/to/file.py"},
        ...     context
        ... )
        >>> print(result.data)
        'file content...'

    See Also:
        - Tool 基类: genecode/core/tool/tool.py
        - 权限检查: genecode/permission/engine.py
        - 相关工具实现: genecode/core/tool/read.py
    """
    pass
```

### 3. 设计模式标注

当使用设计模式时，必须在类或函数上方标注：

```python
# ============================================================
# 工厂模式 (Factory Pattern)
# ============================================================
# 用途: 根据配置动态创建不同类型的 LLM 提供商实例
# 为什么使用: 客户端代码不需要知道具体创建逻辑，只需要指定类型
# 相关文件:
#   - genecode/core/llm/base.py (LLMProvider 抽象基类)
#   - genecode/core/llm/anthropic.py (Anthropic 实现)
#   - genecode/core/llm/openai.py (OpenAI 实现)
# ============================================================

class LLMProviderFactory:
    """LLM 提供商工厂

    【设计模式】工厂模式 - 将对象创建逻辑封装在工厂类中

    工厂模式的优点：
    1. 解耦: 客户端不需要知道具体创建细节
    2. 扩展: 添加新提供商只需新增类，不修改现有代码
    3. 集中: 所有创建逻辑在一处，便于维护
    """

    @staticmethod
    def create(provider_type: str, config: dict) -> LLMProvider:
        """创建 LLM 提供商实例

        Args:
            provider_type: 提供商类型 ("anthropic", "openai" 等)
            config: 提供商配置，包含 api_key 等信息

        Returns:
            LLMProvider 实例
        """
        # 映射表: 类型字符串 -> 具体类
        providers = {
            "anthropic": AnthropicProvider,
            "openai": OpenAIProvider,
        }

        provider_class = providers.get(provider_type)
        if not provider_class:
            raise ValueError(f"未知的提供商类型: {provider_type}")

        return provider_class(config)
```

### 4. 技术点说明

在关键代码处使用【技术点】标注解释实现原理：

```python
async def stream_response(
    self,
    messages: List[Message]
) -> AsyncIterator[str]:
    """流式返回 AI 响应

    【技术点】异步生成器 (Async Generator)
        使用 'async for' 和 'yield' 实现流式输出
        这样可以在生成每个 token 时立即返回，而不是等待完整响应

    【技术点】Python 异步编程
        - async/await: 定义和调用异步函数
        - AsyncIterator: 表示异步迭代器类型
        - 适用于 I/O 密集型操作，提高并发性能

    【为什么用流式】
        1. 用户体验: 看到逐字输出感觉更流畅
        2. 时间透明: 用户知道 AI 正在工作
        3. 早期中断: 用户可以提前停止不需要的响应
    """

    # 调用 LLM API 的流式接口
    response = await self.client.chat.completions.create(
        messages=[m.to_dict() for m in messages],
        stream=True  # 【关键】启用流式模式
    )

    # 【技术点】异步迭代 - 逐块处理响应
    async for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
```

### 5. 源码引用指引

在代码中添加相关文件的引用，帮助学习者跳转查看：

```python
# ============================================================
# 权限引擎 (Permission Engine)
# ============================================================
# 本文件定义了权限检查的核心逻辑
#
# 相关文件:
# ├── engine.py          (本文件) - 权限引擎核心
# ├── rules.py           - 权限规则定义
# ├── cache.py           - 权限决策缓存
# └── hooks.py           - 权限钩子接口
#
# 使用示例: genecode/core/tool/bash.py (Bash 工具如何调用权限检查)
# 测试文件: tests/permission/test_engine.py
# ============================================================

class PermissionEngine:
    """权限引擎

    【架构说明】
    权限系统采用规则匹配引擎，工作流程：

    1. 规则加载 (rules.py)
       ↓
    2. 规则匹配 (本文件 match_rules 方法)
       ↓
    3. 决策缓存 (cache.py)
       ↓
    4. 钩子触发 (hooks.py)

    源码位置: genecode/permission/engine.py
    """

    async def check(
        self,
        tool: str,
        args: dict,
        session_id: str
    ) -> PermissionDecision:
        """检查权限

        Args:
            tool: 工具名称，见 genecode/core/tool/registry.py
            args: 工具参数，格式由各工具定义
            session_id: 会话 ID，用于上下文判断

        Returns:
            PermissionDecision: 权限决策结果
                定义位置: genecode/permission/common.py

        流程:
            1. 加载会话权限规则 → session_rules = self._load_session_rules(session_id)
            2. 匹配适用规则   → matched = self._match_rules(tool, args, session_rules)
            3. 检查决策缓存   → cached = self.cache.get(session_id, matched)
            4. 返回/决策      → return cached or self._decide(matched)

        相关代码:
            - 规则匹配逻辑: 见下方 _match_rules 方法
            - 缓存实现: genecode/permission/cache.py:48
        """
        pass
```

### 6. 代码分层注释

在每个文件开头说明其在系统中的位置：

```python
"""
============================================================
GeneCode - 核心工具系统
============================================================

本模块定义了工具系统的核心抽象和接口。

【模块定位】
    genecode/core/tool/
    ├── __init__.py     (本文件) - 工具系统导出
    ├── tool.py         - 工具抽象基类
    ├── registry.py     - 工具注册表
    ├── read.py         - 读取文件工具
    ├── write.py        - 写入文件工具
    ├── bash.py         - 命令执行工具
    └── ...

【依赖关系】
    上层: genecode/core/agent/ (代理使用工具)
    下层: genecode/permission/ (权限检查工具调用)

【设计思想】
    工具系统采用插件架构，每个工具都是独立的模块：
    1. 统一接口: 所有工具继承 Tool 基类
    2. 自动发现: 通过注册表自动加载工具
    3. 权限集成: 每个工具声明自己的权限需求

【快速上手】
    # 创建新工具
    1. 继承 Tool 类
    2. 实现 execute 方法
    3. 在 registry.py 中注册

    示例: 见 tools/my_tool.py
"""

from .tool import Tool
from .registry import ToolRegistry

__all__ = ["Tool", "ToolRegistry"]
```

### 7. 复杂逻辑分步注释

对于复杂逻辑，使用分步注释：

```python
async def resolve_command_permissions(
    self,
    command: str,
    session_id: str
) -> PermissionAction:
    """解析命令的权限需求

    这个函数将用户命令转换为权限检查请求。

    【处理流程】
    ╔════════════════════════════════════════════════════════╗
    ║ 输入: "git commit -m 'fix bug'"                      ║
    ╠────────────────────────────────────────────────────────╨
    ║ Step 1: 解析命令语法                                  ║
    ║   → tree-sitter 解析为语法树                          ║
    ║   → 提取命令名: "git"                                ║
    ╠────────────────────────────────────────────────────────╨
    ║ Step 2: 提取访问模式                                  ║
    ║   → git 命令的 arity=2 (需要 2 个 token)            ║
    ║   → 模式: "git *"                                   ║
    ╠────────────────────────────────────────────────────────╨
    ║ Step 3: 检查目录访问                                  ║
    ║   → git commit 可能访问 .git 目录                   ║
    ║   → 检查 external_directory 权限                      ║
    ╠────────────────────────────────────────────────────────╨
    ║ Step 4: 检查命令权限                                  ║
    ║   → 匹配 "git *" 规则                                ║
    ║   → 返回 allow/ask/deny                              ║
    ╚════════════════════════════════════════════════════════╝

    【相关实现】
        - 命令解析: genecode/core/tool/parser/bash.py:87
        - Arity 定义: genecode/permission/arity.py:15
        - 目录检查: genecode/permission/external.py:42
    """

    # Step 1: 解析命令
    tree = self.parser.parse(command)
    # 见: parser.py 的 parse 方法说明

    # Step 2: 提取命令 token
    tokens = self.extractor.extract_tokens(tree)
    # 见: extractor.py 的 extract_tokens 方法说明

    # Step 3: 计算 Arity 前缀
    prefix = BashArity.prefix(tokens)
    # 例如: ["git", "commit", ...] → "git *"
    # 见: arity.py 的 prefix 方法

    # Step 4: 权限检查
    return await self.permission.check(
        tool="bash",
        patterns=[prefix],
        session_id=session_id
    )
```

### 8. 图文结合

使用 ASCII 图解释概念：

```python
# ============================================================
# 事件总线 (Event Bus)
# ============================================================
#
# 事件总线实现发布-订阅模式，用于系统内组件通信：
#
#     ┌─────────────┐
#     │  Publisher  │       组件A发布事件
#     │ (Tool Exec) │────────┐
#     └─────────────┘        │
#                            ▼
#                     ┌─────────────┐
#                     │  Event Bus  │       事件分发中心
#                     │   (本文件)  │
#                     └─────────────┘
#                            │
#         ┌──────────────────┼──────────────────┐
#         │                  │                  │
#         ▼                  ▼                  ▼
#   ┌─────────┐        ┌─────────┐        ┌─────────┐
#   │Logger   │        │Metrics  │        │Permission│
#   │Subscriber│       │Subscriber│       │Subscriber │
#   └─────────┘        └─────────┘        └─────────┘
#
# 【使用示例】
#   # 发布事件
#   await bus.publish("tool.executed", {...})
#
#   # 订阅事件
#   await bus.subscribe("tool.executed", handler)
#
# 相关文件:
#   - genecode/core/event/bus.py (本文件)
#   - genecode/core/event/subscriber.py (订阅者实现)
#   - genecode/core/event/types.py (事件类型定义)
# ============================================================
```

### 9. 类型注释说明

对复杂类型添加说明：

```python
from typing import (
    AsyncIterator,    # 异步迭代器，用于流式数据
    Callable,         # 可调用对象类型
    TypeVar,          # 类型变量，用于泛型
    Generic,          # 泛型基类
)

# 泛型类型 T 表示工具输入参数的类型
T = TypeVar('T', bound=BaseModel)

class Tool(ABC, Generic[T]):
    """工具基类

    【类型系统说明】
        Generic[T]: 这是一个泛型类，T 是工具输入的类型
        每个具体工具类会指定自己的输入类型

        例如:
            ReadTool(Generic[ReadInput])      # 输入是 ReadInput
            WriteTool(Generic[WriteInput])    # 输入是 WriteInput

    为什么用泛型:
        1. 类型安全: IDE 可以检查输入参数类型
        2. 代码提示: IDE 可以提示正确的字段
        3. 自文档: 类型本身就是文档
    """

    # execute 方法返回 AsyncIterator[ToolOutput]
    # 表示: 这是一个异步函数，返回一个异步迭代器
    # 迭代器产生的每个元素都是 ToolOutput 类型
    async def execute(
        self,
        input: T,              # T 是泛型，具体类型由子类指定
        context: ToolContext
    ) -> ToolOutput:
        """执行工具

        Args:
            input: 工具输入，类型 T 由子类决定
                   例如 ReadTool 的 input 类型是 ReadInput
            context: 执行上下文

        Returns:
            ToolOutput: 工具输出，包含 success、data、error 字段

        技术点:
            - 返回值是单个对象，不是流式
            - 如需流式输出，使用 execute_stream 方法
        """
        pass
```

## 代码审查清单

在提交代码前，确保：

- [ ] 所有公开函数都有中文文档字符串
- [ ] 复杂逻辑有分步注释
- [ ] 使用的设计模式有标注
- [ ] 相关文件位置有指引
- [ ] 技术点有【技术点】标注
- [ ] 类型注释完整且正确
- [ ] 有使用示例（Examples 部分）

## 模板文件

项目提供以下模板供参考：

```
templates/
├── class_template.py       # 类定义模板
├── function_template.py    # 函数定义模板
├── module_template.py      # 模块模板
└── docstring_template.py   # 文档字符串模板
```
