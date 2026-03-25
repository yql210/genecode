# 03. 工具系统实现

`01 > 02 > [ 03 ] > 04 > 05 > 06 > 07 > 08 > 09`

> *"加一个工具，只加一个 handler"* —— 扩展性来自统一的抽象

---

## 为什么需要工具系统？

**问题**：LLM 是"大脑"，但它的能力受限：

```
┌─────────────────────────────────────────────────────────────────┐
│                   LLM 的能力边界                                 │
├─────────────────────────────────────────────────────────────────┤
│  ❌ 无法直接访问文件系统                                        │
│  ❌ 无法执行系统命令                                            │
│  ❌ 无法访问网络资源                                            │
│  ❌ 无法执行代码                                                │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：工具系统为 LLM 提供"手脚"，让它能够真正地"行动"。

---

## 目录

- [3.1 工具接口设计](#31-工具接口设计)
- [3.2 工具注册机制](#32-工具注册机制)
- [3.3 内置工具实现](#33-内置工具实现)
- [3.4 自定义工具开发](#34-自定义工具开发)

---

## 3.1 工具接口设计

### 工具系统的核心思想

```
┌─────────────────────────────────────────────────────────────────┐
│                    工具系统的设计理念                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LLM 是"大脑"，但它的能力受限于：                                │
│  - 无法直接访问文件系统                                         │
│  - 无法执行系统命令                                             │
│  - 无法访问网络资源                                             │
│  - 无法执行代码                                                 │
│                                                                 │
│  工具系统为 LLM 提供"手脚"：                                    │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐      │
│  │  read   │    │ write   │    │  bash   │    │  grep   │      │
│  │ 读取文件 │    │ 写入文件 │    │ 执行命令 │    │ 搜索内容 │      │
│  └─────────┘    └─────────┘    └─────────┘    └─────────┘      │
│        │              │              │              │           │
│        └──────────────┼──────────────┴──────────────┘           │
│                       ▼                                         │
│              ┌─────────────────┐                                │
│              │   Tool Base     │                                │
│              │   (抽象接口)     │                                │
│              └─────────────────┘                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Tool 抽象基类

```python
# genecode/core/tool/__init__.py

from abc import ABC, abstractmethod
from typing import Any, Type
from pydantic import BaseModel, Field

class Tool(ABC):
    """工具抽象基类

    【设计模式】策略模式
        每个具体工具是一种执行策略
    """

    # 类属性 - 子类必须定义
    name: str = "base_tool"              # 工具名称
    description: str = "基础工具"         # 工具描述（给 LLM 看）
    input_schema: Type[BaseModel]        # 输入参数的 Pydantic 模型
    permission_required: bool = True     # 是否需要权限检查

    @abstractmethod
    async def execute(
        self,
        input: BaseModel,      # 验证后的输入
        context: ToolContext   # 执行上下文
    ) -> ToolOutput:
        """执行工具 - 子类必须实现"""
        pass
```

### 输入验证设计

```python
class ReadInput(BaseModel):
    """读取文件工具的输入

    【技术点】Pydantic 自动验证
        - 类型检查
        - 必填字段检查
        - 格式验证
        - 默认值处理
    """
    file_path: str = Field(
        ...,
        description="要读取的文件路径"
    )
    encoding: str = Field(
        default="utf-8",
        description="文件编码"
    )
```

### 上下文对象设计

```python
class ToolContext(BaseModel):
    """工具执行上下文

    【设计模式】上下文对象模式
        封装工具执行所需的环境信息
    """
    cwd: str              # 当前工作目录
    session_id: str       # 会话 ID
    project_path: str     # 项目路径

    # 【技术点】私有属性 - Pydantic 2.x
    _abort: bool = PrivateAttr(default=False)

    @property
    def is_aborted(self) -> bool:
        """检查是否被中止"""
        return self._abort

    def abort(self) -> None:
        """中止执行"""
        self._abort = True
```

### 输出结果封装

```python
class ToolOutput(BaseModel):
    """工具执行结果

    【设计模式】结果对象模式
        封装成功/失败状态和返回数据
    """
    success: bool           # 是否成功
    data: Any = None        # 返回数据
    error: str | None = None  # 错误信息
    metadata: dict = {}     # 元数据

    @classmethod
    def success_result(cls, data: Any, **metadata) -> "ToolOutput":
        """创建成功结果"""
        return cls(success=True, data=data, metadata=metadata)

    @classmethod
    def error_result(cls, error: str, **metadata) -> "ToolOutput":
        """创建错误结果"""
        return cls(success=False, error=error, metadata=metadata)
```

---

## 3.2 工具注册机制

### 注册表模式

```
┌─────────────────────────────────────────────────────────────────┐
│                    工具注册表架构                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐      │
│  │              ToolRegistry (全局单例)                  │      │
│  │  ┌────────────────────────────────────────────┐      │      │
│  │  │  _tools: Dict[str, Tool]                   │      │      │
│  │  │  ┌─────────┐  ┌─────────┐  ┌─────────┐     │      │      │
│  │  │  │ "read"  │  │"write"  │  │ "bash"  │...  │      │      │
│  │  │  │ ReadTool│  │WriteTool│  │BashTool │     │      │      │
│  │  │  └─────────┘  └─────────┘  └─────────┘     │      │      │
│  │  └────────────────────────────────────────────┘      │      │
│  │                                                      │      │
│  │  方法:                                               │      │
│  │  - register(tool)      注册工具                     │      │
│  │  - get(name)           获取工具                     │      │
│  │  - list_tools()        列出所有工具                 │      │
│  │  - get_all_schemas()   获取所有工具的 Schema        │      │
│  └──────────────────────────────────────────────────────┘      │
│                                                                 │
│  注册方式:                                                      │
│  ┌─────────────────┐    ┌─────────────────┐                   │
│  │  装饰器注册      │    │  手动注册        │                   │
│  │  @register_tool │    │  registry.register│                 │
│  │  class ReadTool │    │  (ReadTool())    │                   │
│  └─────────────────┘    └─────────────────┘                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 注册表实现

```python
class ToolRegistry:
    """工具注册表

    【设计模式】注册表模式 + 单例模式
    """

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具"""
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """获取工具"""
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """列出所有工具名称"""
        return list(self._tools.keys())

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """获取所有工具的 JSON Schema（用于 LLM）"""
        return [tool.get_schema() for tool in self._tools.values()]


# 全局单例
_global_registry: Optional[ToolRegistry] = None

def get_tool_registry() -> ToolRegistry:
    """获取全局工具注册表"""
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry
```

### 装饰器注册

```python
def register_tool(tool_class: Type[Tool]) -> Type[Tool]:
    """工具注册装饰器

    【设计模式】装饰器模式
        简化工具注册过程

    使用示例:
        @register_tool
        class ReadTool(Tool):
            ...
    """
    registry = get_tool_registry()
    registry.register(tool_class())
    return tool_class
```

---

## 3.3 内置工具实现

### Read 工具

```python
# genecode/core/tool/tools/read.py

@register_tool
class ReadTool(Tool):
    """读取文件工具"""

    name = "read"
    description = "读取文件内容。支持相对路径和绝对路径。"
    input_schema = ReadInput
    permission_required = True

    async def execute(
        self,
        input: ReadInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件读取"""
        try:
            # 1. 解析文件路径
            file_path = self._resolve_path(input.file_path, context.cwd)

            # 2. 检查文件是否存在
            if not Path(file_path).exists():
                return ToolOutput.error_result(
                    f"文件不存在: {input.file_path}"
                )

            # 3. 读取文件内容
            with open(file_path, "r", encoding=input.encoding) as f:
                content = f.read()

            # 4. 返回结果
            return ToolOutput.success_result(
                content,
                file_path=file_path,
                size=len(content)
            )

        except PermissionError:
            return ToolOutput.error_result(
                f"权限不足: {input.file_path}"
            )
        except UnicodeDecodeError:
            return ToolOutput.error_result(
                f"编码错误，无法使用 {input.encoding} 解码"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"读取文件失败: {str(e)}"
            )

    def _resolve_path(self, file_path: str, cwd: str) -> str:
        """解析文件路径（相对路径转绝对路径）"""
        path = Path(file_path)
        if path.is_absolute():
            return str(path)
        return str(Path(cwd) / path)
```

### Write 工具

```python
@register_tool
class WriteTool(Tool):
    """写入文件工具"""

    name = "write"
    description = "写入内容到文件。会覆盖原有内容。"
    input_schema = WriteInput
    permission_required = True

    async def execute(
        self,
        input: WriteInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件写入"""
        try:
            # 1. 解析路径
            file_path = self._resolve_path(input.file_path, context.cwd)

            # 2. 创建目录（如果不存在）
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)

            # 3. 写入文件
            with open(file_path, "w", encoding=input.encoding) as f:
                f.write(input.content)

            # 4. 返回结果
            return ToolOutput.success_result(
                f"已写入 {len(input.content)} 字符",
                file_path=file_path
            )

        except Exception as e:
            return ToolOutput.error_result(
                f"写入文件失败: {str(e)}"
            )
```

### Bash 工具（集成命令解析器 - Phase 4）

```python
# genecode/core/tool/tools/bash.py (Phase 4 更新)

@register_tool
class BashTool(Tool):
    """执行命令工具（集成命令解析和权限检查）"""

    name = "bash"
    description = "执行 shell 命令"
    input_schema = BashInput
    permission_required = True

    def __init__(self):
        """初始化 Bash 工具

        【Phase 4 新增】集成命令解析器组件
        """
        super().__init__()
        self.parser = BashCommandParser()      # 命令语法解析器
        self.extractor = AccessPatternExtractor()  # 访问模式提取器

    async def execute(
        self,
        input: BashInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行命令（集成解析和权限检查）

        【Phase 4 执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: command="git status", cwd="/project"                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 解析命令为语法树                                ║
        ║   → tree = self.parser.parse(command)                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 提取访问模式                                    ║
        ║   → access_info = extractor.extract_from_command(tree)    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 目录权限检查（外部目录访问）                    ║
        ║   → if directories: await context.ask(...)               ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: Bash 命令权限检查                               ║
        ║   → if patterns: await context.ask(...)                  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 执行命令                                        ║
        ║   → process = await subprocess_shell(...)              ║
        ╚════════════════════════════════════════════════════════════╝
        """
        try:
            # Step 1: 解析命令
            tree = self.parser.parse(input.command)

            # Step 2: 提取访问模式
            access_info = self.extractor.extract_from_command(
                tree, context.cwd
            )

            # Step 3: 目录权限检查（外部目录访问）
            if access_info.directories:
                await context.ask({
                    "permission": "external_directory",
                    "patterns": access_info.directories,
                    "always": [str(Path(d).parent) + "*" for d in access_info.directories],
                })

            # Step 4: Bash 命令权限检查
            if access_info.patterns:
                await context.ask({
                    "permission": "bash",
                    "patterns": access_info.patterns,
                    "always": access_info.always,
                })

            # Step 5: 执行命令
            import asyncio.subprocess
            process = await asyncio.subprocess.create_subprocess_shell(
                input.command,
                cwd=context.cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                return ToolOutput.success_result(stdout.decode())
            else:
                return ToolOutput.error_result(stderr.decode())

        except asyncio.TimeoutError:
            return ToolOutput.error_result(f"命令超时")
        except Exception as e:
            return ToolOutput.error_result(f"执行失败: {str(e)}")
```

**【技术点】编译原理在命令解析中的应用**

1. **词法分析 (Lexical Analysis)**
   - tree-sitter 自动将命令字符串分解为 token
   - 例如: "git status" → ["git", "status"]

2. **语法分析 (Syntax Analysis)**
   - 根据 Bash grammar 规则构建语法树
   - 树形结构表示命令的语法关系

3. **语义分析 (Semantic Analysis)**
   - 提取访问模式（目录、命令模式）
   - 检查项目边界

**【相关文件】**
- `genecode/core/tool/parser/arity.py` - BashArity 元数系统
- `genecode/core/tool/parser/bash.py` - Tree-sitter 解析器
- `genecode/core/tool/parser/extractor.py` - 访问模式提取器

### Glob 工具

```python
@register_tool
class GlobTool(Tool):
    """文件匹配工具"""

    name = "glob"
    description = "使用通配符匹配文件路径"
    input_schema = GlobInput
    permission_required = False  # 只读操作，不需要权限

    async def execute(
        self,
        input: GlobInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件匹配"""
        try:
            import glob as glob_module

            # 1. 构建完整路径
            pattern = str(Path(context.cwd) / input.pattern)

            # 2. 执行匹配
            matches = glob_module.glob(pattern, recursive=input.recursive)

            # 3. 相对路径处理
            if input.relative:
                matches = [
                    str(Path(m).relative_to(context.cwd))
                    for m in matches
                ]

            # 4. 返回结果
            return ToolOutput.success_result(
                "\n".join(matches) if matches else "没有匹配的文件",
                count=len(matches),
                files=matches
            )

        except Exception as e:
            return ToolOutput.error_result(
                f"文件匹配失败: {str(e)}"
            )
```

### Grep 工具

```python
@register_tool
class GrepTool(Tool):
    """内容搜索工具"""

    name = "grep"
    description = "在文件中搜索内容"
    input_schema = GrepInput
    permission_required = False

    async def execute(
        self,
        input: GrepInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行内容搜索"""
        try:
            results = []
            search_path = Path(context.cwd) / input.path if input.path else context.cwd

            # 1. 递归搜索
            for file_path in search_path.rglob("*"):
                if file_path.is_file():
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            for line_num, line in enumerate(f, 1):
                                if input.pattern in line:
                                    results.append({
                                        "file": str(file_path.relative_to(context.cwd)),
                                        "line": line_num,
                                        "content": line.strip()
                                    })
                    except (UnicodeDecodeError, PermissionError):
                        continue

            # 2. 返回结果
            if results:
                formatted = [
                    f"{r['file']}:{r['line']}: {r['content']}"
                    for r in results[:input.max_results]
                ]
                return ToolOutput.success_result(
                    "\n".join(formatted),
                    total_matches=len(results)
                )
            else:
                return ToolOutput.success_result("没有找到匹配内容")

        except Exception as e:
            return ToolOutput.error_result(
                f"搜索失败: {str(e)}"
            )
```

---

## 3.4 自定义工具开发

### 创建自定义工具步骤

```
┌─────────────────────────────────────────────────────────────────┐
│                  自定义工具开发流程                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Step 1: 定义输入模型                                           │
│  ─────────────────────                                         │
│  class MyInput(BaseModel):                                     │
│      param1: str                                               │
│      param2: int = 10                                          │
│                                                                 │
│  Step 2: 创建工具类                                             │
│  ──────────────────                                           │
│  @register_tool                                                │
│  class MyTool(Tool):                                           │
│      name = "mytool"                                           │
│      description = "...",                                       │
│      input_schema = MyInput                                     │
│                                                                 │
│      async def execute(self, input, context):                  │
│          # 实现逻辑                                             │
│          return ToolOutput.success_result(...)                  │
│                                                                 │
│  Step 3: 测试工具                                               │
│  ──────────────                                                │
│  tool = MyTool()                                                │
│  result = await tool.execute(...)                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 示例：HTTP 请求工具

```python
"""
自定义工具示例：HTTP 请求工具
"""

from genecode.core.tool import Tool, ToolContext, ToolOutput, register_tool
from pydantic import BaseModel, Field
from typing import Optional
import httpx

# ========== Step 1: 定义输入模型 ==========
class HttpRequestInput(BaseModel):
    """HTTP 请求输入"""
    url: str = Field(..., description="请求 URL")
    method: str = Field(default="GET", description="HTTP 方法")
    headers: dict = Field(default_factory=dict, description="请求头")
    body: Optional[str] = Field(default=None, description="请求体")
    timeout: int = Field(default=30, description="超时时间（秒）")

# ========== Step 2: 创建工具类 ==========
@register_tool
class HttpRequestTool(Tool):
    """HTTP 请求工具"""

    name = "http_request"
    description = """
    发送 HTTP 请求。

    支持的方法：GET, POST, PUT, DELETE, PATCH
    支持自定义请求头和请求体
    自动处理超时和错误
    """
    input_schema = HttpRequestInput
    permission_required = True  # 需要权限检查（可能访问外部资源）

    async def execute(
        self,
        input: HttpRequestInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行 HTTP 请求"""
        try:
            async with httpx.AsyncClient(timeout=input.timeout) as client:
                # 发送请求
                response = await client.request(
                    method=input.method,
                    url=input.url,
                    headers=input.headers,
                    content=input.body
                )

                # 构建结果
                result = {
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response.text[:5000]  # 限制响应大小
                }

                return ToolOutput.success_result(
                    f"状态码: {response.status_code}",
                    **result
                )

        except httpx.TimeoutException:
            return ToolOutput.error_result(
                f"请求超时（{input.timeout}秒）"
            )
        except httpx.HTTPError as e:
            return ToolOutput.error_result(
                f"HTTP 错误: {str(e)}"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"请求失败: {str(e)}"
            )
```

### 示例：数据库查询工具

```python"""
自定义工具示例：数据库查询工具（SQLite）
"""

from genecode.core.tool import Tool, ToolContext, ToolOutput, register_tool
from pydantic import BaseModel, Field
import sqlite3
import json

class DatabaseQueryInput(BaseModel):
    """数据库查询输入"""
    db_path: str = Field(..., description="数据库文件路径")
    query: str = Field(..., description="SQL 查询语句")

@register_tool
class DatabaseQueryTool(Tool):
    """SQLite 数据库查询工具"""

    name = "db_query"
    description = """
    执行 SQLite 数据库查询。

    支持 SELECT 查询
    自动返回 JSON 格式结果
    """
    input_schema = DatabaseQueryInput
    permission_required = True

    async def execute(
        self,
        input: DatabaseQueryInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行数据库查询"""
        try:
            # 解析路径
            db_path = self._resolve_path(input.db_path, context.cwd)

            # 连接数据库
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row  # 返回字典格式
            cursor = conn.cursor()

            # 执行查询
            cursor.execute(input.query)

            # 获取结果
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]

            conn.close()

            return ToolOutput.success_result(
                json.dumps(result, ensure_ascii=False, indent=2),
                row_count=len(result)
            )

        except sqlite3.Error as e:
            return ToolOutput.error_result(
                f"数据库错误: {str(e)}"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"查询失败: {str(e)}"
            )

    def _resolve_path(self, file_path: str, cwd: str) -> str:
        """解析文件路径"""
        from pathlib import Path
        path = Path(file_path)
        if path.is_absolute():
            return str(path)
        return str(Path(cwd) / path)
```

---

## 小结与思考

### 关键要点

1. **抽象基类**：使用 ABC 定义统一的工具接口
2. **类型安全**：Pydantic 模型自动验证输入参数
3. **注册表模式**：集中管理所有工具的注册和获取
4. **装饰器简化**：`@register_tool` 简化注册流程
5. **结果封装**：`ToolOutput` 统一成功/失败处理

### 工具设计原则

| 原则 | 说明 | 示例 |
|------|------|------|
| **单一职责** | 每个工具只做一件事 | Read 只读，Write 只写 |
| **幂等性** | 相同输入产生相同输出 | Glob 每次返回相同结果 |
| **错误处理** | 明确的错误信息 | 文件不存在返回清晰提示 |
| **权限控制** | 危险操作需要权限 | Bash 默认需要确认 |
| **超时保护** | 防止长时间阻塞 | Bash 有 timeout 参数 |

### 面试准备要点

- 如何设计可扩展的工具系统？
- Pydantic 在工具系统中的作用？
- 注册表模式的优缺点？
- 如何实现工具的权限控制？
- 如何设计线程安全的工具系统？

---

## 试一试

### 运行命令
```sh
cd genecode

# 运行工具系统测试
pytest tests/unit/test_tool.py -v

# 测试工具注册
python -c "
from genecode.core.tool import get_tool_registry

registry = get_tool_registry()
print('已注册工具:', registry.list_tools())
"

# 测试单个工具
python -c "
import asyncio
from genecode.core.tool import get_tool_registry, ToolContext

async def test():
    registry = get_tool_registry()
    read_tool = registry.get('read')
    context = ToolContext(cwd='.', session_id='test')

    result = await read_tool.execute(
        read_tool.input_schema(file_path='README.md'),
        context
    )
    print('成功:', result.success)
    print('内容长度:', len(result.data) if result.data else 0)

asyncio.run(test())
"
```

### 示例 Prompt
1. `让 AI 读取 README.md 文件的前 10 行`
2. `让 AI 使用 glob 工具查找所有 .py 文件`
3. `让 AI 在文件中搜索特定关键词`

### 预期输出
```
已注册工具: ['read', 'write', 'bash', 'glob', 'grep', ...]
成功: True
内容长度: 1234
```

### 验证方法
- [ ] 工具注册表列出所有内置工具
- [ ] read 工具能成功读取文件
- [ ] glob 工具能正确匹配文件模式
- [ ] grep 工具能搜索文件内容

---

**[下一章：04. 代理编排实现](./04-agent-orchestration.md)**
