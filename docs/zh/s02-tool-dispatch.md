# s02: 工具分发 (Tool Dispatch)

`s01 > [ s02 ] s03 > s04 > s05 > s06 | s07 > s08 > s09 > s10 > s11 > s12`

> *"加一个工具，只加一个 handler"* -- 循环不用动，新工具注册进 registry 就行。

## 问题

只有 `bash` 时，所有操作都走 shell。`cat` 截断不可预测，`sed` 遇到特殊字符就崩，每次 bash 调用都是不受约束的安全面。专用工具 (`read`, `write`, `glob`, `grep`) 可以在工具层面做路径沙箱和权限控制。

关键洞察: **加工具不需要改循环**。只需要：
1. 实现工具类
2. 注册到 ToolRegistry
3. LLM 自动发现并使用

## 解决方案

```
+--------+      +-------+      +------------------+
|  User  | ---> |  LLM  | ---> | ToolRegistry     |
| prompt |      |       |      | {                |
+--------+      +---+---+      |   read: ReadTool |
                    ^           |   write: WriteTl |
                    |           |   bash: BashTool |
                    +-----------+   glob: GlobTool |
                    tool_result |   grep: GrepTool |
                                | }                |
                                +------------------+
```

工具注册表 (ToolRegistry) 是一个单例，管理所有工具的注册和获取。

## 工作原理

### 1. 工具基类

每个工具继承 `Tool` 基类：

```python
# genecode/core/tool/base.py

from abc import ABC, abstractmethod
from pydantic import BaseModel

class Tool(ABC):
    """工具抽象基类

    【设计模式】策略模式 - 每个工具是一种执行策略
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述（给 LLM 看）"""
        pass

    @property
    @abstractmethod
    def input_schema(self) -> type[BaseModel]:
        """输入参数的 Pydantic 模型"""
        pass

    @abstractmethod
    async def execute(self, input: BaseModel, context: ToolContext) -> ToolOutput:
        """执行工具"""
        pass

    def validate_input(self, args: dict) -> BaseModel:
        """验证输入参数"""
        return self.input_schema(**args)
```

### 2. 工具注册表

```python
# genecode/core/tool/registry.py

class ToolRegistry:
    """工具注册表

    【设计模式】单例模式 + 注册表模式
    """

    _instance = None
    _tools: Dict[str, Tool] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def register(self, tool: Tool) -> None:
        """注册工具"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """获取工具"""
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """列出所有工具"""
        return list(self._tools.keys())

def get_tool_registry() -> ToolRegistry:
    """获取工具注册表单例"""
    return ToolRegistry()
```

### 3. 内置工具

GeneCode 内置 5 个核心工具：

```python
# genecode/core/tool/tools/

class ReadTool(Tool):
    """读取文件工具"""
    name = "read"
    description = "读取文件内容"

    class Input(BaseModel):
        file_path: str
        offset: int = 0
        limit: int = 2000

    async def execute(self, input: Input, context: ToolContext) -> ToolOutput:
        path = context.project_path / input.file_path
        content = path.read_text()
        lines = content.splitlines()[input.offset:input.offset + input.limit]
        return ToolOutput(data="\n".join(lines))

class WriteTool(Tool):
    """写入文件工具"""
    name = "write"
    description = "写入文件内容"
    # ...

class BashTool(Tool):
    """执行命令工具"""
    name = "bash"
    description = "执行 shell 命令"
    # ...

class GlobTool(Tool):
    """文件搜索工具"""
    name = "glob"
    description = "按模式搜索文件"
    # ...

class GrepTool(Tool):
    """内容搜索工具"""
    name = "grep"
    description = "在文件中搜索内容"
    # ...
```

### 4. 工具调用处理

```python
# genecode/core/agent/__init__.py

async def _handle_tool_call(self, session: Session, tool_name: str, tool_args: Dict) -> str:
    # Step 1: 获取工具
    registry = get_tool_registry()
    tool = registry.get(tool_name)

    if not tool:
        return f"错误: 工具不存在 {tool_name}"

    # Step 2: 检查权限
    action = self.permission_engine.check(tool_name, str(tool_args))
    if action == PermissionAction.DENY:
        return f"错误: 权限不足，不允许使用 {tool_name}"

    # Step 3: 验证输入
    input_obj = tool.validate_input(tool_args)

    # Step 4: 执行工具
    context = ToolContext(cwd=session.project_path, session_id=session.id)
    result = await tool.execute(input_obj, context)

    # Step 5: 返回结果
    return result.data if result.success else result.error
```

## 相对 s01 的变更

| 组件 | 之前 (s01) | 之后 (s02) |
|------|------------|------------|
| 工具 | 无 | 5 个核心工具 (read, write, bash, glob, grep) |
| 注册 | 无 | ToolRegistry 单例 |
| 分发 | 无 | `registry.get(name)` |
| 验证 | 无 | Pydantic 模型验证 |
| 上下文 | 无 | ToolContext 封装 |

## 试一试

```bash
cd genecode
pytest tests/unit/test_tool.py -v
```

试试这些 prompt:

1. `读取 genecode/core/agent/__init__.py 的前 20 行`
2. `搜索所有包含 "Agent" 的 Python 文件`
3. `创建一个文件 test.py，内容是 print("hello")`

## 常见陷阱

### 陷阱 1: 忘记注册工具

```python
# 错误示例
class MyTool(Tool):
    name = "my_tool"
    # ...

# 问题：只定义了工具，没有注册
```

**问题**: LLM 看不到这个工具
**解决**: 必须调用 `registry.register(MyTool())`

### 陷阱 2: 输入验证不严格

```python
# 错误示例
class Input(BaseModel):
    file_path: str  # 没有限制

# 问题：可能导致路径遍历攻击
```

**问题**: 恶意输入可能导致安全问题
**解决**: 在 execute 中验证路径是否在工作目录内

### 陷阱 3: 忘记返回 ToolOutput

```python
# 错误示例
async def execute(self, input, context):
    return "some string"  # 直接返回字符串
```

**问题**: 调用方期望 ToolOutput 对象
**解决**: 返回 `ToolOutput(data="some string", success=True)`
