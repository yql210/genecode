# s11: LSP/MCP 集成 (LSP & MCP Integration)

`s01 > s02 > s03 > s04 > s05 > s06 > s07 > s08 > s09 > s10 > [ s11 ] s12`

> *"连接外部工具需要标准协议"* -- LSP 提供代码智能，MCP 提供工具扩展。

## 问题

AI 代理需要代码诊断能力：知道哪里有语法错误、类型错误。也需要调用外部工具：访问数据库、调用 API。但这些功能每个项目都自己实现，成本太高。

关键洞察: **标准协议**。LSP (Language Server Protocol) 和 MCP (Model Context Protocol) 是业界标准，复用现有生态。

## 解决方案

```
+----------------+     +----------------+
| GeneCode       |     | LSP Server     |
|                |     | (pyright, etc) |
| LSPManager     |<--->|                |
+----------------+     +----------------+

+----------------+     +----------------+
| GeneCode       |     | MCP Server     |
|                |     | (外部工具)     |
| MCPManager     |<--->|                |
+----------------+     +----------------+

+----------------+     +----------------+
| GeneCode       |     | Interactive    |
|                |     | Commands       |
| PTYManager     |<--->| (vim, git)     |
+----------------+     +----------------+
```

LSP 提供代码智能，MCP 提供工具调用能力，PTY 支持交互式命令。

## 工作原理

### 1. LSP 协议概述

```
LSP (Language Server Protocol) 是微软开发的协议，
用于编辑器和语言服务器之间的通信。

功能:
- 代码诊断 (Diagnostics)
- 代码补全 (Completion)
- 跳转定义 (Go to Definition)
- 查找引用 (Find References)
- 重命名 (Rename)
```

### 2. LSP 客户端实现

```python
# genecode/extensions/lsp/client.py

class LSPClient(ABC):
    """LSP 客户端抽象基类"""

    @abstractmethod
    async def start(self):
        """启动 LSP 服务器"""
        pass

    @abstractmethod
    async def stop(self):
        """停止 LSP 服务器"""
        pass

    @abstractmethod
    async def get_diagnostics(self, file_path: str) -> List[Diagnostic]:
        """获取文件诊断信息"""
        pass

    @abstractmethod
    async def did_open(self, file_path: str, content: str):
        """通知服务器文件打开"""
        pass

    @abstractmethod
    async def did_change(self, file_path: str, content: str):
        """通知服务器文件修改"""
        pass
```

### 3. Python LSP 实现

```python
# genecode/extensions/lsp/python.py

class PythonLSPClient(LSPClient):
    """Python LSP 客户端（使用 pyright）"""

    def __init__(self, project_root: str):
        self.project_root = project_root
        self.process = None
        self.request_id = 0

    async def start(self):
        """启动 pyright 服务器"""
        self.process = await asyncio.create_subprocess_exec(
            "pyright-langserver", "--stdio",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
        )

        # 发送初始化请求
        await self._send_request("initialize", {
            "rootUri": f"file://{self.project_root}",
            "capabilities": {}
        })

    async def get_diagnostics(self, file_path: str) -> List[Diagnostic]:
        """获取诊断信息"""
        # 通知服务器打开文件
        await self.did_open(file_path)

        # 等待诊断结果
        response = await self._wait_for_notification("textDocument/publishDiagnostics")

        return [
            Diagnostic(
                range=d["range"],
                message=d["message"],
                severity=d.get("severity", 1)
            )
            for d in response.get("diagnostics", [])
        ]
```

### 4. LSP 管理器

```python
# genecode/extensions/lsp/manager.py

class LSPManager:
    """LSP 管理器（单例）

    【设计模式】对象池模式
        复用 LSP 客户端实例，避免重复启动
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._clients = {}
        return cls._instance

    async def get_client(self, file_path: str) -> LSPClient:
        """获取适合文件类型的 LSP 客户端"""
        # 根据文件扩展名选择客户端
        ext = Path(file_path).suffix

        if ext == ".py":
            language = "python"
        elif ext in [".js", ".ts"]:
            language = "typescript"
        else:
            raise ValueError(f"不支持的文件类型: {ext}")

        # 检查缓存
        if language in self._clients:
            return self._clients[language]

        # 创建新客户端
        if language == "python":
            client = PythonLSPClient(os.getcwd())

        await client.start()
        self._clients[language] = client
        return client

    async def shutdown(self):
        """关闭所有客户端"""
        for client in self._clients.values():
            await client.stop()
        self._clients.clear()

def get_lsp_manager() -> LSPManager:
    return LSPManager()
```

### 5. MCP 协议概述

```
MCP (Model Context Protocol) 是 Anthropic 开发的协议，
用于 AI 模型和外部工具之间的通信。

功能:
- 工具调用 (Tool Calling)
- 资源访问 (Resource Access)
- 提示词模板 (Prompt Templates)
```

### 6. MCP 客户端实现

```python
# genecode/extensions/mcp/client.py

class MCPClient:
    """MCP 客户端"""

    def __init__(self, config: McpServerConfig):
        self.config = config
        self.transport = None

    async def connect(self):
        """连接到 MCP 服务器"""
        if self.config.transport == "stdio":
            self.transport = StdioTransport(self.config.command, self.config.args)
        elif self.config.transport == "http":
            self.transport = HttpTransport(self.config.url)

        await self.transport.connect()

        # 初始化
        await self._send_request("initialize", {
            "protocolVersion": "1.0",
            "capabilities": {}
        })

    async def list_tools(self) -> List[Tool]:
        """获取服务器提供的工具"""
        response = await self._send_request("tools/list", {})
        return [Tool(**t) for t in response.get("tools", [])]

    async def call_tool(self, name: str, args: Dict) -> Any:
        """调用工具"""
        response = await self._send_request("tools/call", {
            "name": name,
            "arguments": args
        })
        return response.get("content")
```

### 7. MCP 服务器实现（暴露 GeneCode 工具）

```python
# genecode/extensions/mcp/server.py

class GeneCodeMCPServer:
    """GeneCode MCP 服务器

    将 GeneCode 工具暴露给外部 MCP 客户端
    """

    async def handle_request(self, method: str, params: Dict) -> Dict:
        if method == "tools/list":
            return {"tools": self._list_tools()}
        elif method == "tools/call":
            result = await self._call_tool(params["name"], params["arguments"])
            return {"content": result}

    def _list_tools(self) -> List[Dict]:
        """列出 GeneCode 工具"""
        registry = get_tool_registry()
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.input_schema.model_json_schema()
            }
            for tool in registry.list_tools()
        ]

    async def _call_tool(self, name: str, args: Dict) -> Any:
        """调用 GeneCode 工具"""
        tool = get_tool_registry().get(name)
        context = ToolContext(...)
        result = await tool.execute(tool.validate_input(args), context)
        return result.data
```

### 8. PTY 伪终端支持

```python
# genecode/extensions/pty/__init__.py

"""
PTY (Pseudo-Terminal) 支持模块

【功能】执行交互式命令（vim, git rebase -i 等）

【架构】
┌─────────────┐
│   Agent     │
└──────┬──────┘
       │ execute_interactive("vim file.py")
       ▼
┌─────────────────────────────────────┐
│        PTYManager                    │
│  ┌─────────────────────────────┐    │
│  │ sessions: Dict[str, PTYSession│   │
│  └─────────────────────────────┘    │
└──────────────┬──────────────────────┘
               │ ptyprocess
               ▼
┌─────────────────────────────────────┐
│      子进程 (vim/git/等)            │
│      以 PTY 为终端                  │
└─────────────────────────────────────┘

【为什么需要 PTY】
某些命令（如 vim, git rebase -i）需要真正的终端环境。
普通的管道无法提供这些功能。

【使用示例】
>>> from genecode.extensions.pty import get_pty_manager
>>>
>>> manager = get_pty_manager()
>>>
>>> # 创建会话
>>> session = await manager.create_session("vim-session", "vim main.py")
>>>
>>> # 读取输出
>>> async for chunk in session.read_output():
...     print(chunk, end="")
...
>>> # 写入命令
>>> session.write_input(":q\\n")
>>>
>>> # 关闭会话
>>> await manager.close_session("vim-session")
"""

class PTYManager:
    """PTY 管理器（单例）"""

    async def create_session(self, session_id: str, command: str) -> PTYSession:
        """创建 PTY 会话"""
        pass

    async def close_session(self, session_id: str):
        """关闭 PTY 会话"""
        pass

class PTYSession:
    """PTY 会话"""

    async def read_output(self) -> AsyncIterator[str]:
        """流式读取输出"""
        pass

    def write_input(self, data: str):
        """写入输入"""
        pass
```

## 相对 s10 的变更

| 组件 | 之前 (s10) | 之后 (s11) |
|------|------------|------------|
| 代码诊断 | 无 | LSP 集成 |
| 外部工具 | 无 | MCP 客户端 |
| 工具暴露 | 无 | MCP 服务器 |
| 传输协议 | 无 | stdio/http |
| 交互式命令 | 无 | PTY 支持 |

## 试一试

```bash
cd genecode

# 测试 LSP
pytest tests/extensions/test_lsp.py -v

# 手动测试 LSP
python -c "
import asyncio
from genecode.extensions.lsp import get_lsp_manager

async def test():
    manager = get_lsp_manager()
    client = await manager.get_client('test.py')
    diagnostics = await client.get_diagnostics('test.py')
    for d in diagnostics:
        print(f'{d.severity}: {d.message}')

asyncio.run(test())
"

# 测试 MCP
pytest tests/extensions/test_mcp.py -v

# 测试 PTY
pytest tests/extensions/test_pty.py -v
```

## 常见陷阱

### 陷阱 1: LSP 服务器未安装

```python
# 错误
client = PythonLSPClient()
await client.start()  # FileNotFoundError: pyright-langserver not found
```

**问题**: 未安装 LSP 服务器
**解决**: `npm install -g pyright` 或 `pip install python-lsp-server`

### 陷阱 2: MCP 连接超时

```python
# 错误示例
await client.connect()  # 无限等待

# 正确示例
try:
    await asyncio.wait_for(client.connect(), timeout=10)
except asyncio.TimeoutError:
    print("连接超时")
```

**问题**: MCP 服务器可能无响应
**解决**: 设置连接超时

### 陷阱 3: 忘记关闭 LSP 进程

```python
# 错误示例
client = await manager.get_client("test.py")
# 使用完后没有关闭，进程残留

# 正确示例
try:
    client = await manager.get_client("test.py")
    # 使用 client
finally:
    await manager.shutdown()
```

**问题**: LSP 进程未关闭会占用资源
**解决**: 使用完毕后调用 `shutdown()`

### 陷阱 4: PTY 会话泄漏

```python
# 错误示例
session = await manager.create_session("vim", "vim file.py")
# 使用后没有关闭，PTY 进程残留

# 正确示例
try:
    session = await manager.create_session("vim", "vim file.py")
    # 使用 session
finally:
    await manager.close_session("vim")
```

**问题**: PTY 会话未关闭会残留子进程
**解决**: 使用完毕后调用 `close_session()`
