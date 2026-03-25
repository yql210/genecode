# s10: ACP 协议 (Agent Client Protocol)

`s01 > s02 > s03 > s04 > s05 > s06 > s07 > s08 > s09 > [ s10 ] s11 > s12`

> *"标准化通信让集成更简单"* -- 用 REST API + 事件，客户端-服务端通信更规范。

## 问题

客户端和服务端通信没有标准：有的用 WebSocket，有的用 HTTP，消息格式各异。每个客户端都要重新适配，集成成本高。

关键洞察: **标准化协议**。定义清晰的 API 规范，让任何客户端都能轻松集成。

## 解决方案

```
+----------------+     +----------------+
| Client         |     | ACP Server     |
| (CLI/IDE/Web)  |     |                |
+----------------+     +----------------+
        |                      |
        |  REST API            |
        |  /acp/initialize     |
        |  /acp/sessions       |
        |  /acp/prompt         |
        |                      |
        |  WebSocket Events    |
        |  <-----------------  |
        |                      |
        v                      v
+-----------------------------------+
|            GeneCode Core          |
+-----------------------------------+
```

ACP 协议：REST API + 事件流。

## 工作原理

### 1. REST API 端点

```python
# genecode/server/routes/acp.py

# POST /acp/initialize
# 初始化连接，返回能力信息
@router.post("/initialize")
async def initialize(request: InitializeRequest):
    return InitializeResponse(
        protocolVersion="1.0",
        capabilities={"streaming": True, "tools": True},
    )

# POST /acp/sessions
# 创建新会话
@router.post("/sessions")
async def create_session(request: NewSessionRequest):
    session = await acp_session_manager.create_session(
        project_path=request.cwd,
        agent_name=request.agent or "build"
    )
    return NewSessionResponse(sessionId=session.id)

# GET /acp/sessions/{session_id}
# 加载已有会话
@router.get("/sessions/{session_id}")
async def load_session(session_id: str):
    session = await acp_session_manager.get_session(session_id)
    return LoadSessionResponse(session=session)

# PUT /acp/sessions/{session_id}/model
# 设置模型
@router.put("/sessions/{session_id}/model")
async def set_model(session_id: str, request: SetSessionModelRequest):
    await acp_session_manager.set_model(session_id, request.model)
    return {"status": "ok"}

# POST /acp/sessions/{session_id}/prompt
# 发送消息（流式响应）
@router.post("/sessions/{session_id}/prompt")
async def prompt(session_id: str, request: PromptRequest):
    async def generate():
        async for chunk in acp_agent.prompt(session_id, request.prompt):
            yield f"data: {chunk.json()}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")

# GET /acp/tools
# 获取可用工具
@router.get("/tools")
async def list_tools():
    return {"tools": get_acp_tools()}
```

### 2. ACP 类型定义

```python
# genecode/acp/types.py

class InitializeRequest(BaseModel):
    """初始化请求"""
    protocolVersion: str = "1.0"

class InitializeResponse(BaseModel):
    """初始化响应"""
    protocolVersion: str
    capabilities: Dict[str, bool]

class NewSessionRequest(BaseModel):
    """创建会话请求"""
    cwd: str                    # 工作目录
    agent: Optional[str] = None # 代理类型
    model: Optional[str] = None # 模型名称

class PromptRequest(BaseModel):
    """发送消息请求"""
    prompt: str                 # 用户消息
    mode: Optional[str] = None  # 执行模式

class PromptResponse(BaseModel):
    """消息响应（流式）"""
    type: str                   # text/tool_use/tool_result
    content: str = ""
    tool_name: Optional[str] = None
    tool_args: Optional[Dict] = None
```

### 3. ACP Agent 实现

```python
# genecode/acp/agent.py

class GeneCodeACPAgent:
    """GeneCode ACP Agent 实现"""

    async def prompt(self, session_id: str, message: str) -> AsyncIterator[Chunk]:
        """处理用户消息，流式返回响应"""
        # 获取 ACP 会话
        acp_session = await acp_session_manager.get_session(session_id)

        # 获取内部会话
        session = get_session_manager().get_session(acp_session.internal_session_id)

        # 创建代理并运行
        agent = AgentFactory.create(acp_session.agent_name)

        async for chunk in agent.run(session.id, message):
            # 转换为 ACP 格式
            yield self._convert_chunk(chunk)

    def _convert_chunk(self, chunk: Chunk) -> PromptResponse:
        """转换内部 Chunk 为 ACP 格式"""
        if chunk.type == "text":
            return PromptResponse(type="text", content=chunk.content)
        elif chunk.type == "tool_call":
            return PromptResponse(
                type="tool_use",
                tool_name=chunk.tool_name,
                tool_args=chunk.tool_args
            )
```

### 4. 事件发布

```python
# genecode/acp/events.py

class ACPEventPublisher:
    """ACP 事件发布器"""

    def __init__(self):
        self.websocket_manager = WebSocketManager()

    async def publish(self, event_type: ACPEventType, data: Dict):
        """发布事件到 WebSocket"""
        event = {
            "type": event_type.value,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        await self.websocket_manager.broadcast(event)

# 事件类型
class ACPEventType(Enum):
    SESSION_CREATED = "session.created"
    MESSAGE_RECEIVED = "message.received"
    TOOL_EXECUTED = "tool.executed"
    ERROR = "error"
```

### 5. 客户端调用示例

```python
# 客户端代码
import httpx

# 初始化
async with httpx.AsyncClient() as client:
    # 初始化
    resp = await client.post("http://localhost:8000/acp/initialize", json={})
    print(resp.json())

    # 创建会话
    resp = await client.post("http://localhost:8000/acp/sessions", json={
        "cwd": "/path/to/project",
        "agent": "build"
    })
    session_id = resp.json()["sessionId"]

    # 发送消息（流式）
    async with client.stream("POST", f"http://localhost:8000/acp/sessions/{session_id}/prompt",
                             json={"prompt": "你好"}) as resp:
        async for line in resp.aiter_lines():
            if line.startswith("data: "):
                print(line[6:])
```

## 相对 s09 的变更

| 组件 | 之前 (s09) | 之后 (s10) |
|------|------------|------------|
| 通信协议 | 无标准 | ACP REST API |
| 会话管理 | 仅内部 | ACP 会话封装 |
| 响应格式 | 内部格式 | ACP 标准格式 |
| 事件推送 | 无 | WebSocket |

## 试一试

```bash
cd genecode

# 启动服务器
genecode server

# 另一个终端测试 API
curl -X POST http://localhost:8000/acp/initialize -H "Content-Type: application/json" -d '{}'

# 创建会话
curl -X POST http://localhost:8000/acp/sessions -H "Content-Type: application/json" -d '{"cwd": "/tmp"}'

# 发送消息
curl -X POST http://localhost:8000/acp/sessions/{session_id}/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "你好"}'
```

## 常见陷阱

### 陷阱 1: 忘记处理流式响应

```python
# 错误示例
resp = await client.post(url, json=data)
# 流式 API 需要特殊处理

# 正确示例
async with client.stream("POST", url, json=data) as resp:
    async for line in resp.aiter_lines():
        process(line)
```

**问题**: 流式响应需要用 stream 方法
**解决**: 使用 `client.stream()` 而不是 `client.post()`

### 陷阱 2: Session ID 丢失

```python
# 错误示例
resp = await client.post("/acp/sessions", ...)
# 没有保存 session_id

# 正确示例
resp = await client.post("/acp/sessions", ...)
session_id = resp.json()["sessionId"]
# 保存 session_id 以便后续使用
```

**问题**: 会话 ID 是后续操作的关键
**解决**: 创建会话后立即保存 session_id

### 陷阱 3: 未处理错误事件

```python
# 错误示例
async for event in events:
    # 假设所有事件都是正常的
    process(event)

# 正确示例
async for event in events:
    if event["type"] == "error":
        handle_error(event["data"])
    else:
        process(event)
```

**问题**: 错误事件也是正常事件流的一部分
**解决**: 检查事件类型，处理错误
