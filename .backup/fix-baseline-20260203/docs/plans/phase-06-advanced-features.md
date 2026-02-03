# Phase 6: 高级功能集成设计

**目标**: 集成 LSP、MCP、PTY 等高级功能，完善系统

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 本阶段重点：
> - **LSP 协议**：注释 Language Server Protocol 通信流程
> - **JSON-RPC**：说明 JSON-RPC 消息格式和调用方式
> - **PTY 原理**：讲解伪终端的工作机制
> - **会话压缩**：说明 LLM 摘要生成和 Token 优化策略

## 前置条件

- Phase 2 服务器与多代理已完成
- Phase 5 插件系统已完成

## 范围

### 包含
- LSP 管理器
- MCP 管理器
- PTY 支持
- 会话高级功能（压缩、回滚、分享、分叉）
- 命令系统
- 事件总线增强

### 不包含
- Web UI
- TUI
- 认证系统

## 架构

```
genecode/
├── genecode/
│   ├── extensions/
│   │   ├── lsp/                 # LSP 集成
│   │   │   ├── manager.py
│   │   │   └── clients/
│   │   ├── mcp/                 # MCP 集成
│   │   │   ├── manager.py
│   │   │   └── server.py
│   │   └── pty/                 # PTY 支持
│   │       └── manager.py
│   ├── session/
│   │   ├── advanced.py          # 高级会话功能
│   │   ├── compactor.py         # 会话压缩
│   │   └── share.py             # 会话分享
│   ├── command/                 # 命令系统
│   │   ├── registry.py
│   │   └── executor.py
│   └── event/                   # 事件总线
│       └── bus.py
```

## LSP 集成

### 支持的服务器

```python
LSP_SERVERS = {
    "python": {
        "name": "python-lsp-server",
        "command": "pylsp",
        "extensions": [".py"],
        "install": "pip install python-lsp-server"
    },
    "typescript": {
        "name": "typescript-language-server",
        "command": "typescript-language-server",
        "extensions": [".ts", ".tsx", ".js", ".jsx"],
        "install": "npm install -g typescript-language-server"
    },
    "rust": {
        "name": "rust-analyzer",
        "command": "rust-analyzer",
        "extensions": [".rs"],
        "install": "rustup component add rust-analyzer"
    },
    "go": {
        "name": "gopls",
        "command": "gopls",
        "extensions": [".go"],
        "install": "go install golang.org/x/tools/gopls@latest"
    },
}
```

### LSP 管理器

```python
from typing import List, Optional
import asyncio.subprocess

class LSPClient:
    """LSP 客户端封装"""

    def __init__(self, name: str, command: str):
        self.name = name
        self.command = command
        self.process: Optional[asyncio.subprocess.Process] = None
        self.request_id = 0

    async def start(self) -> None:
        """启动 LSP 服务器"""
        self.process = await asyncio.create_subprocess_exec(
            *self.command.split(),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        # 初始化握手
        await self._initialize()

    async def _initialize(self) -> None:
        """LSP 初始化握手"""
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "initialize",
            "params": {
                "processId": None,
                "rootUri": None,
                "capabilities": {
                    "textDocument": {
                        "hover": {"contentFormat": ["markdown", "plaintext"]},
                        "completion": {
                            "completionItem": {
                                "snippetSupport": True
                            }
                        }
                    }
                }
            }
        }
        await self._send(request)

    async def get_diagnostics(self, file_path: str) -> List[dict]:
        """获取文件诊断

        Args:
            file_path: 文件路径

        Returns:
            诊断信息列表
        """
        # 实现 LSP textDocument/publishDiagnostics
        pass

    async def get_symbols(self, file_path: str) -> List[dict]:
        """获取文档符号

        Args:
            file_path: 文件路径

        Returns:
            符号列表
        """
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "textDocument/documentSymbol",
            "params": {
                "textDocument": {"uri": f"file://{file_path}"}
            }
        }
        response = await self._send(request)
        return response.get("result", [])

    async def get_completions(
        self,
        file_path: str,
        line: int,
        character: int
    ) -> List[dict]:
        """获取代码补全

        Args:
            file_path: 文件路径
            line: 行号（从0开始）
            character: 字符位置（从0开始）

        Returns:
            补全项列表
        """
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "textDocument/completion",
            "params": {
                "textDocument": {"uri": f"file://{file_path}"},
                "position": {"line": line, "character": character}
            }
        }
        response = await self._send(request)
        return response.get("result", [])

    def _next_id(self) -> int:
        """获取下一个请求 ID"""
        self.request_id += 1
        return self.request_id

    async def _send(self, request: dict) -> dict:
        """发送 LSP 请求"""
        content = json.dumps(request)
        header = f"Content-Length: {len(content)}\r\n\r\n"
        self.process.stdin.write((header + content).encode())
        await self.process.stdin.drain()

        # 读取响应
        # ... 实现响应解析

    async def stop(self) -> None:
        """停止 LSP 服务器"""
        if self.process:
            self.process.terminate()
            await self.process.wait()

class LSPManager:
    """LSP 管理器"""

    def __init__(self):
        self.clients: Dict[str, LSPClient] = {}

    async def get_client(self, file_path: str) -> Optional[LSPClient]:
        """根据文件类型获取 LSP 客户端

        Args:
            file_path: 文件路径

        Returns:
            LSP 客户端或 None
        """
        ext = Path(file_path).suffix

        for lang, config in LSP_SERVERS.items():
            if ext in config["extensions"]:
                if lang not in self.clients:
                    client = LSPClient(
                        config["name"],
                        config["command"]
                    )
                    await client.start()
                    self.clients[lang] = client
                return self.clients[lang]

        return None

    async def close_all(self) -> None:
        """关闭所有 LSP 客户端"""
        for client in self.clients.values():
            await client.stop()
        self.clients.clear()
```

### LSP 工具

```python
class LSPTool(Tool):
    """LSP 工具"""

    name = "lsp"
    description = "LSP 代码智能功能"

    def __init__(self, lsp_manager: LSPManager):
        self.lsp_manager = lsp_manager

    async def execute(
        self,
        input: LSPInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行 LSP 操作"""
        client = await self.lsp_manager.get_client(input.file_path)

        if not client:
            return ToolOutput(
                success=False,
                error=f"No LSP client for {input.file_path}"
            )

        if input.action == "diagnostics":
            result = await client.get_diagnostics(input.file_path)
        elif input.action == "symbols":
            result = await client.get_symbols(input.file_path)
        elif input.action == "completions":
            result = await client.get_completions(
                input.file_path,
                input.line,
                input.character
            )
        else:
            return ToolOutput(
                success=False,
                error=f"Unknown action: {input.action}"
            )

        return ToolOutput(success=True, data=result)
```

## MCP 集成

### MCP 管理器

```python
class MCPServer:
    """MCP 服务器封装"""

    def __init__(self, name: str, config: dict):
        self.name = name
        self.config = config
        self.transport = self._create_transport()

    def _create_transport(self):
        """创建传输层"""
        transport_type = self.config.get("transport", "stdio")

        if transport_type == "stdio":
            return StdioTransport(self.config["command"])
        elif transport_type == "sse":
            return SSETransport(self.config["url"])
        else:
            raise ValueError(f"Unknown transport: {transport_type}")

    async def start(self) -> None:
        """启动 MCP 连接"""
        await self.transport.start()

    async def list_tools(self) -> List[dict]:
        """列出可用工具"""
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {}
        }
        response = await self.transport.send(request)
        return response.get("result", [])

    async def call_tool(
        self,
        name: str,
        arguments: dict
    ) -> dict:
        """调用 MCP 工具"""
        request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            }
        }
        response = await self.transport.send(request)
        return response.get("result", {})

    async def stop(self) -> None:
        """停止 MCP 连接"""
        await self.transport.stop()

class MCPManager:
    """MCP 管理器"""

    def __init__(self):
        self.servers: Dict[str, MCPServer] = {}

    async def load_servers(self, config: dict) -> None:
        """加载 MCP 服务器配置

        Args:
            config: MCP 服务器配置列表
        """
        for server_config in config.get("mcp_servers", []):
            server = MCPServer(
                server_config["name"],
                server_config
            )
            await server.start()
            self.servers[server.name] = server

    async def get_tools(self) -> Dict[str, dict]:
        """获取所有 MCP 工具"""
        all_tools = {}

        for server in self.servers.values():
            tools = await server.list_tools()
            for tool in tools:
                all_tools[tool["name"]] = {
                    "server": server.name,
                    **tool
                }

        return all_tools

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict
    ) -> dict:
        """调用 MCP 工具"""
        server = self.servers.get(server_name)
        if not server:
            raise ValueError(f"Server not found: {server_name}")

        return await server.call_tool(tool_name, arguments)

    async def close_all(self) -> None:
        """关闭所有 MCP 服务器"""
        for server in self.servers.values():
            await server.stop()
        self.servers.clear()
```

### MCP 配置

```yaml
# genecode.yaml
mcp_servers:
  - name: "filesystem"
    transport: "stdio"
    command: "npx -y @modelcontextprotocol/server-filesystem /path/to/allowed"

  - name: "git"
    transport: "stdio"
    command: "npx -y @modelcontextprotocol/server-git"
```

## PTY 支持

### PTY 管理器

```python
import ptyprocess
from typing import AsyncIterator

class PTYSession:
    """PTY 会话"""

    def __init__(self, command: str):
        self.command = command
        self.process: Optional[ptyprocess.PtyProcess] = None

    async def start(self) -> None:
        """启动 PTY 进程"""
        self.process = ptyprocess.PtyProcess.spawn(self.command)

    async def read_output(self) -> AsyncIterator[str]:
        """读取输出流"""
        if not self.process:
            raise RuntimeError("PTY process not started")

        while True:
            try:
                output = self.process.read(timeout=0.1)
                if output:
                    yield output.decode("utf-8", errors="ignore")
            except EOF:
                break
            except Exception:
                continue

    def write_input(self, data: str) -> None:
        """写入输入"""
        if not self.process:
            raise RuntimeError("PTY process not started")
        self.process.write(data.encode("utf-8"))

    async def stop(self) -> None:
        """停止 PTY 进程"""
        if self.process:
            self.process.terminate()
            self.process.wait()

class PTYManager:
    """PTY 管理器"""

    def __init__(self):
        self.sessions: Dict[str, PTYSession] = {}

    async def create_session(
        self,
        session_id: str,
        command: str
    ) -> PTYSession:
        """创建 PTY 会话"""
        session = PTYSession(command)
        await session.start()
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[PTYSession]:
        """获取 PTY 会话"""
        return self.sessions.get(session_id)

    async def close_session(self, session_id: str) -> None:
        """关闭 PTY 会话"""
        session = self.sessions.get(session_id)
        if session:
            await session.stop()
            del self.sessions[session_id]

    async def close_all(self) -> None:
        """关闭所有会话"""
        for session in self.sessions.values():
            await session.stop()
        self.sessions.clear()
```

### PTY 工具

```python
class PTYTool(Tool):
    """PTY 工具 - 交互式命令执行"""

    name = "pty"
    description = "执行交互式命令（vim, git rebase -i 等）"

    def __init__(self, pty_manager: PTYManager):
        self.pty_manager = pty_manager

    async def execute(
        self,
        input: PTYInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行交互式命令"""
        session = await self.pty_manager.create_session(
            context.session_id,
            input.command
        )

        output_parts = []
        async for chunk in session.read_output():
            output_parts.append(chunk)
            # 可以通过事件总线实时发送

        await self.pty_manager.close_session(context.session_id)

        return ToolOutput(
            success=True,
            data="".join(output_parts)
        )
```

## 会话高级功能

### 会话压缩

```python
class SessionCompactor:
    """会话压缩器"""

    def __init__(self, llm_provider: LLMProvider):
        self.llm_provider = llm_provider

    async def compact(
        self,
        session: Session,
        keep_recent: int = 50
    ) -> Session:
        """压缩会话历史

        Args:
            session: 会话对象
            keep_recent: 保留最近的消息数

        Returns:
            压缩后的会话
        """
        if len(session.messages) <= keep_recent:
            return session

        # 分割消息
        old_messages = session.messages[:-keep_recent]
        recent_messages = session.messages[-keep_recent:]

        # 生成摘要
        summary = await self._generate_summary(old_messages)

        # 创建摘要消息
        summary_message = Message(
            role="system",
            content=f"[会话摘要] {summary}"
        )

        # 构建新消息列表
        session.messages = [summary_message] + recent_messages

        return session

    async def _generate_summary(
        self,
        messages: List[Message]
    ) -> str:
        """生成消息摘要"""
        summary_prompt = Message(
            role="user",
            content=f"请总结以下对话的关键内容和决策：\n{messages}"
        )

        chunks = []
        async for chunk in self.llm_provider.generate(
            [summary_prompt],
            []
        ):
            chunks.append(chunk.content)

        return "".join(chunks)
```

### 会话回滚

```python
class SessionManager:
    """增强的会话管理器"""

    async def revert(
        self,
        session_id: str,
        message_id: str,
        part_id: Optional[str] = None
    ) -> Session:
        """回滚会话到指定状态

        Args:
            session_id: 会话 ID
            message_id: 消息 ID
            part_id: 部分ID（可选，用于部分回滚）

        Returns:
            回滚后的会话
        """
        session = await self.get_session(session_id)

        # 找到目标消息位置
        message_index = None
        for i, msg in enumerate(session.messages):
            if msg.id == message_id:
                message_index = i
                break

        if message_index is None:
            raise ValueError(f"Message not found: {message_id}")

        # 如果有 part_id，进行部分回滚
        if part_id:
            message = session.messages[message_index]
            part_index = None
            for i, part in enumerate(message.parts):
                if part.id == part_id:
                    part_index = i
                    break

            if part_index is not None:
                # 只保留到指定部分
                message.parts = message.parts[:part_index + 1]

        # 删除目标之后的所有消息
        session.messages = session.messages[:message_index + 1]

        await self.save_session(session)
        return session
```

### 会话分叉

```python
async def fork(
    self,
    session_id: str
) -> Session:
    """分叉会话

    Args:
        session_id: 父会话 ID

    Returns:
        新的子会话
    """
    parent = await self.get_session(session_id)

    # 创建新会话
    child = Session(
        id=str(uuid.uuid4()),
        project_path=parent.project_path,
        agent_name=parent.agent_name,
        messages=parent.messages.copy(),  # 复制消息
        created_at=datetime.now(),
        updated_at=datetime.now(),
        parent_id=parent.id
    )

    await self.save_session(child)
    return child
```

### 会话分享

```python
class SessionShare(BaseModel):
    """会话分享"""
    url: str
    created_at: datetime
    expires_at: Optional[datetime]
    access_count: int
    max_access: Optional[int]

class SessionShareManager:
    """会话分享管理器"""

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> SessionShare:
        """创建分享链接

        Args:
            session_id: 会话 ID
            expires_hours: 过期时间（小时）
            max_access: 最大访问次数

        Returns:
            分享信息
        """
        share_id = str(uuid.uuid4())

        expires_at = None
        if expires_hours:
            expires_at = datetime.now() + timedelta(hours=expires_hours)

        share = SessionShare(
            url=f"{SERVER_URL}/share/{share_id}",
            created_at=datetime.now(),
            expires_at=expires_at,
            access_count=0,
            max_access=max_access
        )

        # 存储分享映射
        await self.storage.save_share(share_id, session_id)

        return share

    async def get_shared_session(self, share_id: str) -> Optional[Session]:
        """通过分享 ID 获取会话"""
        session_id = await self.storage.get_session_id_by_share(share_id)
        if session_id:
            return await self.session_manager.get_session(session_id)
        return None
```

## 命令系统

### 命令注册表

```python
class Command(BaseModel):
    """命令定义"""
    name: str
    description: str
    template: str
    agent: str
    subtask: bool = False

class CommandRegistry:
    """命令注册表"""

    def __init__(self):
        self.commands: Dict[str, Command] = {}

    def load_from_config(self, config: dict) -> None:
        """从配置加载命令"""
        for name, cmd_config in config.get("commands", {}).items():
            self.commands[name] = Command(
                name=name,
                **cmd_config
            )

    def get_command(self, name: str) -> Optional[Command]:
        """获取命令"""
        return self.commands.get(name)

    def list_commands(self) -> List[Command]:
        """列出所有命令"""
        return list(self.commands.values())

class CommandExecutor:
    """命令执行器"""

    def __init__(
        self,
        registry: CommandRegistry,
        session_manager: SessionManager
    ):
        self.registry = registry
        self.session_manager = session_manager

    async def execute(
        self,
        command_name: str,
        arguments: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> str:
        """执行命令

        Args:
            command_name: 命令名称
            arguments: 命令参数
            session_id: 会话 ID（可选）

        Returns:
            执行结果
        """
        command = self.registry.get_command(command_name)
        if not command:
            raise ValueError(f"Command not found: {command_name}")

        # 替换模板变量
        prompt = self._render_template(
            command.template,
            arguments=arguments or ""
        )

        # 创建或使用现有会话
        if not session_id:
            session = await self.session_manager.create_session(
                project_path=os.getcwd(),
                agent_name=command.agent
            )
        else:
            session = await self.session_manager.get_session(session_id)

        # 发送消息
        # ... 实现消息发送逻辑

        return f"Executing command: {command_name}"

    def _render_template(
        self,
        template: str,
        **variables
    ) -> str:
        """渲染命令模板"""
        return template.replace("$ARGUMENTS", variables.get("arguments", ""))
```

### 命令配置

```yaml
# genecode.yaml
commands:
  test:
    description: "运行测试套件"
    template: "运行测试：$ARGUMENTS"
    agent: "build"
    subtask: true

  review:
    description: "审查代码更改"
    template: "审查当前的代码更改"
    agent: "build"
    subtask: false

  deploy:
    description: "部署到生产环境"
    template: |
      部署步骤：
      1. 运行测试
      2. 构建镜像
      3. 部署到 $ARGUMENTS
    agent: "ops"
    subtask: false
```

## 实施步骤

### Sprint 1: LSP 集成
- [ ] LSP 客户端实现
- [ ] LSP 管理器
- [ ] LSP 工具集成

### Sprint 2: MCP 集成
- [ ] MCP 服务器实现
- [ ] MCP 管理器
- [ ] MCP 工具注册

### Sprint 3: PTY 支持
- [ ] PTY 管理器
- [ ] PTY 会话管理
- [ ] PTY 工具实现

### Sprint 4: 会话高级功能
- [ ] 会话压缩
- [ ] 会话回滚
- [ ] 会话分叉
- [ ] 会话分享

### Sprint 5: 命令系统
- [ ] 命令注册表
- [ ] 命令执行器
- [ ] 模板渲染

### Sprint 6: 集成测试
- [ ] 端到端测试
- [ ] 性能测试
- [ ] 文档完善

## 验收标准

- [ ] LSP 功能正常工作（诊断、符号、补全）
- [ ] MCP 工具可以调用
- [ ] PTY 支持交互式命令
- [ ] 会话可以压缩/回滚/分叉/分享
- [ ] 命令系统正常工作
- [ ] 所有功能集成测试通过

## 依赖

- Phase 2 服务器与多代理
- Phase 5 插件系统
- ptyprocess
- LSP 服务器（可选安装）

## 后续工作

完成后系统功能完整，可以考虑：
- Web UI 开发
- TUI 界面
- 企业级功能（认证、审计）
- 性能优化
- 部署方案
