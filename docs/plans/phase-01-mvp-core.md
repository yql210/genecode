# Phase 1: MVP 核心设计

**目标**: 构建最小可行产品，提供基本的 AI 编程代理功能

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 核心要求：
> - ✅ **中文注释**：所有注释使用中文
> - ✅ **设计模式标注**：标注使用的设计模式
> - ✅ **技术点说明**：用【技术点】标注解释实现原理
> - ✅ **源码引用指引**：标注相关文件位置
> - ✅ **完整文档字符串**：函数/类必须包含完整文档
>
> 代码示例请参考指南中的模板部分。

## 范围

### 包含
- 基础会话管理（内存存储）
- 核心工具（read, write, bash, glob, grep）
- LLM 集成（单一提供商）
- 基础权限系统
- CLI 客户端
- 单一代理

### 不包含
- Web 服务器
- 子代理系统
- 会话持久化
- 插件系统
- ACP 协议

## 架构

```
genecode/
├── genecode/
│   ├── core/
│   │   ├── agent/          # 代理核心
│   │   ├── llm/            # LLM 抽象
│   │   ├── tool/           # 工具系统
│   │   └── graph/          # LangGraph 工作流
│   ├── session/            # 会话管理（内存）
│   ├── permission/         # 权限引擎
│   └── config/             # 配置加载
├── client/
│   └── cli/                # CLI 客户端
└── tests/
```

## 核心 API

### 会话管理

```python
class Session(BaseModel):
    id: str
    project_path: str
    agent_name: str
    messages: List[Message]
    created_at: datetime
    updated_at: datetime

class Message(BaseModel):
    id: str
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: datetime

class SessionManager:
    async def create_session(
        self,
        project_path: str,
        agent_name: str = "default"
    ) -> Session:
        """创建新会话"""

    async def get_session(self, session_id: str) -> Session:
        """获取会话"""

    async def add_message(
        self,
        session_id: str,
        message: Message
    ) -> None:
        """添加消息"""

    async def list_sessions(self) -> List[Session]:
        """列出所有会话"""
```

### 工具接口

```python
class Tool(ABC, Generic[T]):
    name: str
    description: str
    input_schema: type[T]
    permission_required: bool = True

    @abstractmethod
    async def execute(
        self,
        input: T,
        context: ToolContext
    ) -> Any:
        pass

class ToolContext(BaseModel):
    cwd: str
    session_id: str
```

### 核心工具

| 工具 | 功能 | 接口 |
|------|------|------|
| `read` | 读取文件 | `file_path: str` |
| `write` | 写入文件 | `file_path: str, content: str` |
| `bash` | 执行命令 | `command: str, timeout: int = 120` |
| `glob` | 文件匹配 | `pattern: str` |
| `grep` | 内容搜索 | `pattern: str, path: str` |

### LLM 抽象

```python
class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        tools: List[Tool],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        pass

class Chunk(BaseModel):
    type: Literal["text", "tool_call"]
    content: str
    tool_name: str | None = None
    tool_args: dict | None = None
```

### 权限系统

```python
class PermissionAction(Enum):
    ALLOW = "allow"
    DENY = "deny"
    ASK = "ask"

class PermissionEngine:
    async def check(
        self,
        tool: str,
        args: dict,
        patterns: Dict[str, PermissionAction]
    ) -> PermissionAction:
        """检查权限"""
```

## 配置

```yaml
# ~/.config/genecode/config.yaml
model: "anthropic/claude-sonnet-4"

provider:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"

permission:
  bash: "ask"
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
```

## CLI 接口

```bash
# 启动交互式会话
genecode

# 发送单条消息
genecode prompt "帮我创建一个 Python 函数"

# 列出会话
genecode session list

# 恢复会话
genecode session resume <session-id>
```

## LangGraph 工作流

```python
class AgentState(TypedDict):
    messages: Annotated[List[Message], add_messages]
    current_task: str | None
    tools: List[dict]
    next_action: Literal["continue", "finish"] | None

workflow = StateGraph(AgentState)
workflow.add_node("llm", llm_node)
workflow.add_node("tool", tool_node)
workflow.add_edge("llm", "tool")
workflow.add_edge("tool", "llm")
workflow.set_entry_point("llm")
```

## 实施步骤

### Sprint 1: 基础框架
- [ ] 项目结构搭建
- [ ] 配置加载系统
- [ ] LLM 抽象层（Anthropic）
- [ ] 基础消息模型

### Sprint 2: 工具系统
- [ ] 工具接口定义
- [ ] Read 工具实现
- [ ] Write 工具实现
- [ ] Glob 工具实现

### Sprint 3: Bash 工具
- [ ] Bash 工具实现
- [ ] 权限检查集成
- [ ] 超时处理

### Sprint 4: 会话与工作流
- [ ] 会话管理器
- [ ] LangGraph 工作流
- [ ] 代理编排

### Sprint 5: CLI 客户端
- [ ] CLI 框架搭建
- [ ] 交互式会话
- [ ] 流式输出

## 验收标准

- [ ] 可以通过 CLI 发送消息并获得响应
- [ ] 可以执行 read/write/bash 操作
- [ ] 权限检查正常工作
- [ ] 支持 Claude 模型
- [ ] 会话状态正确维护

## 依赖

- Python 3.11+
- LangChain
- LangGraph
- Anthropic SDK
- Typer (CLI)
- Pydantic

## 后续阶段入口

完成后进入 **Phase 2: 服务器与多代理**
