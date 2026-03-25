# 09. 高级功能集成

`01 > 02 > 03 > 04 > 05 > 06 > 07 > 08 > [ 09 ]`

> *"协议标准化是集成的基石"* —— LSP/MCP/PTY 让 Agent 能力无限扩展

---

## 为什么需要高级扩展？

**问题**：基础 Agent 能力有限，无法满足复杂开发场景：

```
┌─────────────────────────────────────────────────────────────────┐
│                   基础 Agent 的局限                              │
├─────────────────────────────────────────────────────────────────┤
│  ❌ 无代码智能：不知道函数定义、类型错误                          │
│  ❌ 无外部工具：无法调用专业工具（如文件系统 MCP）                 │
│  ❌ 无交互式命令：vim、git rebase -i 等无法执行                   │
│  ❌ 会话无限增长：Token 消耗越来越大                              │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：通过协议标准化（LSP/MCP）和系统级集成（PTY），让 Agent 获得专业能力。

---

## 学习目标

通过本章学习，你将掌握：

1. **LSP (Language Server Protocol)** - 代码智能协议集成
2. **MCP (Model Context Protocol)** - AI 工具调用协议
3. **PTY (Pseudo-Terminal)** - 交互式命令执行
4. **会话压缩** - LLM 摘要生成与 Token 优化
5. **设计模式实践** - 策略、工厂、单例、适配器等模式

---

## 1. LSP 集成 (Language Server Protocol)

### 1.1 LSP 协议概述

LSP 是一种标准化的协议，用于开发工具（如编辑器）和语言服务器之间的通信。

**LSP 协议特点:**
- 基于 JSON-RPC 2.0
- 支持代码诊断、符号查找、自动补全等功能
- 语言无关，工具可复用

### 1.2 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    LSP 集成架构                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   GeneCode Agent                                               │
│      │                                                         │
│      ▼                                                         │
│   ┌─────────────────┐                                         │
│   │  LSPManager     │  (单例模式)                              │
│   │  (管理器)        │                                          │
│   └────────┬────────┘                                          │
│            │                                                   │
│      ┌─────┴─────┐                                             │
│      ▼           ▼                                             │
│   ┌─────────┐ ┌─────────┐   (工厂模式)                         │
│   │Python   │ │  ...    │                                      │
│   │LSPClient│ │LSPClient│                                      │
│   └────┬────┘ └─────────┘                                      │
│        │                                                       │
│        ▼                                                       │
│   ┌─────────────────┐                                         │
│   │  pylsp 进程     │  (子进程通信)                            │
│   └─────────────────┘                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 核心组件

#### LSPManager (单例模式)

```python
class LSPManager:
    """LSP 管理器

    【设计模式】单例模式 - 全局唯一的 LSP 管理器
        确保整个应用中只有一个 LSP 管理器实例

    【功能】
        - 管理多个 LSP 客户端
        - 按文件类型创建客户端
        - 维护客户端对象池
    """

    _instance: Optional["LSPManager"] = None

    def __new__(cls) -> "LSPManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
```

#### LSPClient (模板方法模式)

```python
class LSPClient:
    """LSP 客户端基类

    【设计模式】模板方法模式 - 定义通信流程骨架
        子类只需实现特定语言的处理逻辑

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 启动 LSP 服务器进程                                ║
        ║   → self.process = await asyncio.create_subprocess_exec() ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 发送 initialize 请求                               ║
        ║   → await self._initialize()                              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 读写消息循环                                       ║
        ║   → asyncio.create_task(self._read_loop())                ║
        ║   → asyncio.create_task(self._write_loop())               ║
        ╚════════════════════════════════════════════════════════════╝

    【技术点】进程通信
        - stdin/stdout 管道通信
        - Content-Length 头部分隔消息
        - 异步读写避免阻塞
    """

    async def _initialize(self) -> None:
        """初始化 LSP 连接

        【协议细节】initialize 请求
            必须在发送其他请求前调用
            返回服务器能力 (capabilities)
        """
        init_request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "initialize",
            "params": {
                "processId": os.getpid(),
                "rootUri": f"file://{self.project_path}",
                "capabilities": {
                    "textDocument": {
                        "hover": {"contentFormat": ["markdown", "plaintext"]},
                        "completion": {},
                        "definition": {},
                        "diagnostic": {}
                    }
                }
            }
        }

        response = await self._send_request(init_request)
        self._capabilities = response.get("result", {}).get("capabilities", {})
```

#### PythonLSPClient (工厂模式)

```python
class PythonLSPClient(LSPClient):
    """Python LSP 客户端

    【设计模式】工厂模式 - LSPManager 根据文件类型创建客户端
    """

    def __init__(self, project_path: str):
        super().__init__(project_path)
        self.command = ["pylsp"]

    # 自动注册到 LSPManager
LSPManager.register_client(".py", PythonLSPClient)
```

### 1.4 使用示例

```python
from genecode.extensions.lsp import get_lsp_manager

# 获取 LSP 管理器 (单例)
manager = get_lsp_manager()

# 获取 Python LSP 客户端
client = await manager.get_client("/path/to/file.py")

# 获取代码诊断
diagnostics = await client.get_diagnostics("/path/to/file.py")

# 获取符号定义
definition = await client.get_definition("/path/to/file.py", line=10, col=5)

# 获取自动补全
completions = await client.get_completion("/path/to/file.py", line=10, col=5)
```

---

## 2. MCP 集成 (Model Context Protocol)

### 2.1 MCP 协议概述

MCP 是 AI 工具调用的标准化协议，支持：
- 客户端模式：调用外部 MCP 服务器的工具
- 服务器模式：对外暴露自己的工具

### 2.2 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    MCP 双向支持架构                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   客户端模式                      服务器模式                      │
│                                                                 │
│   GeneCode                        外部 AI 工具                   │
│      │                               ▲                         │
│      ▼                               │                         │
│   ┌─────────┐                    ┌─────────┐                    │
│   │MCPClient│                    │MCPServer│                    │
│   └────┬────┘                    └────┬────┘                    │
│        │                              │                         │
│        ▼                              │                         │
│   ┌─────────┐      JSON-RPC 2.0      │                         │
│   │External │  ◄──────────────────────┘                         │
│   │MCP Server│    (stdio/SSE)                                  │
│   └─────────┘                                                   │
│                                                                 │
│   传输层策略:                                                    │
│   - StdioTransport: 子进程 stdin/stdout                          │
│   - SSETransport: HTTP Server-Sent Events                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 核心组件

#### MCPTransport (策略模式)

```python
class MCPTransport(ABC):
    """MCP 传输层抽象

    【设计模式】策略模式 - 不同传输策略可互换
        - StdioTransport: 子进程通信
        - SSETransport: HTTP 流式传输
    """

    @abstractmethod
    async def start(self) -> None:
        """启动传输连接"""
        pass

    @abstractmethod
    async def send(self, message: Dict[str, Any]) -> None:
        """发送消息"""
        pass

    @abstractmethod
    async def receive(self) -> AsyncIterator[Dict[str, Any]]:
        """接收消息流"""
        pass
```

#### MCPClient

```python
class MCPClient:
    """MCP 客户端

    【功能】调用外部 MCP 工具

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: initialize                                         ║
        ║   → 发送协议版本和客户端信息                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: tools/list                                         ║
        ║   → 获取服务器提供的所有工具                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: tools/call                                        ║
        ║   → 调用指定工具并获取结果                                 ║
        ╚════════════════════════════════════════════════════════════╝
    """

    async def list_tools(self) -> List[Tool]:
        """列出可用工具"""
        response = await self._send_request({
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/list",
            "params": {}
        })
        return [Tool(**t) for t in response["result"]["tools"]]

    async def call_tool(self, name: str, arguments: Dict) -> ToolResult:
        """调用工具"""
        response = await self._send_request({
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            }
        })
        return ToolResult(**response["result"])
```

#### MCPServer

```python
class MCPServer:
    """MCP 服务器

    【功能】对外暴露 GeneCode 工具

    【处理流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 接收请求                                                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ initialize → 返回服务器能力                                  ║
        ║ tools/list → 返回 GeneCode 工具列表                         ║
        ║ tools/call → 执行工具并返回结果                              ║
        ╚════════════════════════════════════════════════════════════╝
    """

    async def handle_request(self, request: Dict) -> Dict:
        """处理请求"""
        method = request.get("method")

        if method == "initialize":
            return self._handle_initialize(request)
        elif method == "tools/list":
            return self._handle_tools_list(request)
        elif method == "tools/call":
            return await self._handle_tools_call(request)
        else:
            return {"error": {"code": -32601, "message": "Method not found"}}
```

### 2.4 使用示例

```python
from genecode.extensions.mcp import get_mcp_manager

# 客户端模式：调用外部 MCP 服务器
manager = get_mcp_manager()
client = await manager.create_client({
    "command": "npx",
    "args": ["@modelcontextprotocol/server-filesystem", "/path/to/allowed"]
})

tools = await client.list_tools()
result = await client.call_tool("read_file", {"path": "file.txt"})

# 服务器模式：启动 MCP 服务器
server = await manager.start_server(port=3000)
# 外部工具现在可以调用 GeneCode 的工具
```

---

## 3. PTY 支持 (Pseudo-Terminal)

### 3.1 PTY 概述

PTY (伪终端) 允许程序与交互式命令（如 vim、git rebase -i）通信，就像真实终端一样。

### 3.2 架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    PTY 会话管理                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   GeneCode Agent                                               │
│      │                                                         │
│      ▼                                                         │
│   ┌─────────────────┐                                         │
│   │  PTYManager     │  (对象池模式)                             │
│   │  (管理器)        │                                          │
│   └────────┬────────┘                                          │
│            │                                                   │
│      ┌─────┴─────┐                                             │
│      ▼           ▼                                             │
│   ┌─────────┐ ┌─────────┐                                      │
│   │PTYSession│ │PTYSession│   (外观模式)                        │
│   │session-1│ │session-2│                                       │
│   └────┬────┘ └─────────┘                                      │
│        │                                                       │
│        ▼                                                       │
│   ┌─────────────────┐                                         │
│   │  ptyprocess     │  (第三方库封装)                           │
│   │  进程           │                                          │
│   └─────────────────┘                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 核心组件

#### PTYSession (外观模式)

```python
class PTYSession:
    """PTY 会话

    【设计模式】外观模式 - 简化 ptyprocess 的使用
        隐藏复杂的 pty 操作细节

    【技术点】非阻塞 I/O
        - 异步读取输出流
        - 避免进程阻塞

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 启动进程                                          ║
        ║   → process = ptyprocess.PtyProcess.spawn(command)       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 读取输出                                          ║
        ║   → async for chunk in read_output():                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 写入输入                                          ║
        ║   → process.write(input)                                 ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 关闭会话                                          ║
        ║   → process.close()                                      ║
        ╚════════════════════════════════════════════════════════════╝
    """

    async def read_output(
        self,
        timeout: float = 0.1
    ) -> AsyncIterator[str]:
        """读取输出流

        【技术点】异步迭代器
            - 使用 asyncio.to_thread 包装阻塞调用
            - 每次 yield 返回的输出块
        """
        while self.process.isalive():
            try:
                chunk = await asyncio.to_thread(
                    self.process.read_nonblocking,
                    4096,
                    timeout
                )
                if chunk:
                    yield chunk.decode("utf-8", errors="ignore")
            except EOFError:
                break

    async def write(self, input: str) -> None:
        """写入输入"""
        self.process.write(input)

    async def close(self) -> None:
        """关闭会话"""
        if self.process.isalive():
            self.process.terminate()
            await asyncio.sleep(0.1)
            if self.process.isalive():
                self.process.kill()
```

#### PTYManager (对象池模式)

```python
class PTYManager:
    """PTY 管理器

    【设计模式】对象池模式 - 复用 PTY 会话
        避免频繁创建销毁进程
    """

    def __init__(self):
        self._sessions: Dict[str, PTYSession] = {}

    async def create_session(
        self,
        session_id: str,
        command: List[str],
        cwd: Optional[str] = None
    ) -> PTYSession:
        """创建新会话"""
        session = PTYSession(command, cwd)
        await session.start()
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[PTYSession]:
        """获取已有会话"""
        return self._sessions.get(session_id)

    async def close_session(self, session_id: str) -> None:
        """关闭会话"""
        session = self._sessions.pop(session_id, None)
        if session:
            await session.close()
```

### 3.4 使用示例

```python
from genecode.extensions.pty import get_pty_manager

# 获取 PTY 管理器
manager = get_pty_manager()

# 创建交互式 vim 会话
session = await manager.create_session(
    session_id="vim-session",
    command=["vim", "file.txt"],
    cwd="/path/to/project"
)

# 读取输出
async for output in session.read_output():
    print(output, end="")

# 发送输入 (如 vim 命令)
await session.write(":q\n")

# 关闭会话
await manager.close_session("vim-session")
```

---

## 4. 会话高级功能

### 4.1 会话压缩 (Session Compactor)

#### 滑动窗口压缩算法

```
┌─────────────────────────────────────────────────────────────────┐
│                   会话压缩算法                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   输入: session.messages (100 条, 约 15000 tokens)              │
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │  消息 1-50 (旧)    │    消息 51-100 (最近)              │   │
│   │  约 7500 tokens    │    约 7500 tokens                  │   │
│   └─────────────────────────────────────────────────────────┘   │
│            │                                  │                 │
│            ▼                                  │                 │
│   ┌─────────────────┐                       │                 │
│   │ LLM 生成摘要     │                       │                 │
│   │ "用户要求X..."   │                       │                 │
│   └─────────────────┘                       │                 │
│            │                                  │                 │
│            └──────────────┬───────────────────┘                 │
│                           ▼                                     │
│                  ┌─────────────────┐                            │
│                  │ [系统消息: 摘要] │                            │
│                  │ + 消息 51-100    │                            │
│                  └─────────────────┘                            │
│                           │                                     │
│                           ▼                                     │
│                  输出: 约 8000 tokens (压缩 47%)                  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### SessionCompactor 实现

```python
class SessionCompactor:
    """会话压缩器

    【设计模式】策略模式 - 不同压缩策略
        - message_count: 按消息数量压缩
        - token_count: 按 Token 数量压缩 (预留)

    【技术点】LLM 摘要生成
        使用 LLM 对历史消息进行智能摘要
    """

    async def compact(
        self,
        session: "Session",
        keep_recent: int = 50
    ) -> "Session":
        """压缩会话历史

        【执行流程】
            ╔════════════════════════════════════════════════════════════╗
            ║ Step 1: 检查是否需要压缩                                 ║
            ║   → if len(messages) <= keep_recent: return             ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 2: 分割消息                                         ║
            ║   → old = messages[:-keep_recent]                       ║
            ║   → recent = messages[-keep_recent:]                     ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 3: 生成摘要                                         ║
            ║   → summary = await self._generate_summary(old)         ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 4: 重建历史                                         ║
            ║   → summary_msg = Message(role="system", content=summary)║
            ║   → session.messages = [summary_msg] + recent           ║
            ╚════════════════════════════════════════════════════════════╝
        """
        messages = session.messages

        if len(messages) <= keep_recent:
            return session

        # 分割消息
        old_messages = messages[:-keep_recent]
        recent_messages = messages[-keep_recent:]

        # 生成摘要
        summary = await self._generate_summary(old_messages)

        # 重建历史
        summary_message = Message(
            role="system",
            content=f"[会话摘要] {summary}"
        )
        session.messages = [summary_message] + recent_messages

        return session
```

### 4.2 会话回滚与分叉

#### SessionAdvanced (原型模式)

```python
class SessionAdvanced:
    """会话高级功能

    【设计模式】原型模式 - 通过复制创建新会话
        用于会话分叉功能
    """

    async def revert(
        self,
        session: Session,
        message_id: str
    ) -> Session:
        """回滚会话到指定消息

        【执行流程】
            ╔════════════════════════════════════════════════════════════╗
            ║ Step 1: 找到目标消息位置                                  ║
            ║   → message_index = find_index(message_id)                ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 2: 删除目标之后的所有消息                            ║
            ║   → session.messages = messages[:message_index + 1]       ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 3: 更新时间戳                                       ║
            ║   → session.updated_at = Session._now()                  ║
            ╚════════════════════════════════════════════════════════════╝
        """
        message_index = None
        for i, msg in enumerate(session.messages):
            if msg.id == message_id:
                message_index = i
                break

        if message_index is None:
            raise ValueError(f"消息不存在: {message_id}")

        # 删除目标之后的所有消息
        session.messages = session.messages[:message_index + 1]
        session.updated_at = Session._now()

        return session

    async def fork(self, session: Session) -> Session:
        """分叉会话

        【设计模式】原型模式 - 复制现有会话创建副本

        【执行流程】
            ╔════════════════════════════════════════════════════════════╗
            ║ Step 1: 复制消息                                           ║
            ║   → new_messages = session.messages.copy()                ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 2: 创建新会话                                         ║
            ║   → child = Session(id=uuid(), parent_id=session.id, ...)  ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 3: 返回新会话                                         ║
            ║   → return child                                          ║
            ╚════════════════════════════════════════════════════════════╝
        """
        child = Session(
            id=str(uuid_module.uuid4()),
            project_path=session.project_path,
            agent_name=session.agent_name,
            messages=session.messages.copy(),
            parent_id=session.id
        )
        return child
```

### 4.3 会话分享 (SQLite 持久化)

#### ShareDatabase

```python
class ShareDatabase:
    """分享数据库

    【设计模式】单例模式 - 全局唯一的数据库实例

    【技术点】aiosqlite 异步数据库
        - 使用 aiosqlite 进行异步数据库操作
        - 避免阻塞主线程
    """

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> str:
        """创建分享记录

        【执行流程】
            ╔════════════════════════════════════════════════════════════╗
            ║ Step 1: 生成分享 ID                                       ║
            ║   → share_id = str(uuid.uuid4())                          ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 2: 计算过期时间                                       ║
            ║   → expires_at = now() + timedelta(hours=expires_hours)   ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 3: 插入数据库                                         ║
            ║   → INSERT INTO shares VALUES (...)                       ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 4: 返回分享 ID                                       ║
            ║   → return share_id                                       ║
            ╚════════════════════════════════════════════════════════════╝
        """
        share_id = str(uuid_module.uuid4())

        expires_at = None
        if expires_hours:
            expires_at = (datetime.now() + timedelta(hours=expires_hours)).isoformat()

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO shares (share_id, session_id, expires_at, max_access) VALUES (?, ?, ?, ?)",
                (share_id, session_id, expires_at, max_access)
            )
            await db.commit()

        return share_id
```

---

## 5. 设计模式总结

Phase 6 中使用的设计模式：

| 模式 | 应用场景 | 文件 |
|------|---------|------|
| **单例模式** | LSPManager, MCPManager, PTYManager | `extensions/*/manager.py` |
| **工厂模式** | LSP 客户端创建 | `extensions/lsp/manager.py` |
| **策略模式** | MCP 传输层 | `extensions/mcp/transport.py` |
| **模板方法** | LSP 客户端通信流程 | `extensions/lsp/client.py` |
| **外观模式** | PTYSession | `extensions/pty/session.py` |
| **对象池模式** | PTY 会话复用 | `extensions/pty/manager.py` |
| **原型模式** | 会话分叉 | `session/advanced.py` |
| **适配器模式** | ACP 工具格式转换 | `acp/adapter.py` |

---

## 6. 技术点总结

Phase 6 涉及的关键技术：

| 技术点 | 描述 | 应用场景 |
|--------|------|---------|
| **JSON-RPC 2.0** | 远程过程调用协议 | LSP, MCP 通信 |
| **进程通信** | stdin/stdout 管道 | LSP, MCP stdio |
| **非阻塞 I/O** | 异步读写避免阻塞 | PTY 输出读取 |
| **LLM 摘要** | 智能压缩上下文 | 会话压缩 |
| **SQLite** | 轻量级持久化 | 会话分享 |
| **树结构遍历** | 语法树操作 | Bash 解析 |

---

## 7. 练习

1. **扩展 LSP 支持**：为 TypeScript 添加 LSP 客户端
2. **实现 SSE 传输**：为 MCP 添加 SSETransport
3. **优化压缩算法**：实现 token_count 压缩策略
4. **添加会话导入/导出**：支持会话的 JSON 格式导入导出

---

## 试一试

### 运行命令
```sh
cd genecode

# 运行扩展测试
pytest tests/extensions/ -v

# 测试 LSP 集成
python -c "
import asyncio
from genecode.extensions.lsp import get_lsp_manager

async def test():
    manager = get_lsp_manager()
    # 获取 Python LSP 客户端
    client = await manager.get_client('/tmp/test.py')
    print('LSP 客户端:', type(client).__name__)

asyncio.run(test())
"

# 测试会话压缩
python -c "
from genecode.session import Session, Message
from genecode.session.compactor import SessionCompactor

# 创建有大量消息的会话
session = Session(project_path='/tmp')
for i in range(60):
    session.add_message(Message(role='user', content=f'消息 {i}'))

print(f'压缩前消息数: {len(session.messages)}')
# 压缩后会变成 1 条摘要 + 50 条最近消息
"
```

### 示例 Prompt
1. `让 AI 使用 LSP 检查代码中的类型错误`
2. `创建一个长对话（50+ 轮），观察会话压缩是否生效`
3. `测试 PTY 模式运行 vim 或 htop`

### 预期输出
```
LSP 客户端: PythonLSPClient
压缩前消息数: 60
压缩后消息数: 51  # 1 条摘要 + 50 条最近
```

### 验证方法
- [ ] LSP 客户端能正确创建
- [ ] 代码诊断功能正常
- [ ] 会话压缩算法正确工作
- [ ] PTY 会话能运行交互式命令

---

**下一步**: 阅读 [Phase 7 设计文档](../plans/phase-07-*.md) 了解后续规划。
