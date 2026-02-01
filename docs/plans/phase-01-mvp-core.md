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
genecode run

# 发送单条消息
genecode run "帮我创建一个 Python 函数"

# 使用特定代理
genecode run -a plan "分析项目架构"

# 列出会话
genecode session -l

# 恢复会话
genecode run -s <session-id>

# 查看配置
genecode config -s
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

### Sprint 5: CLI 客户端 ✅
- [x] CLI 框架搭建 (Typer + Rich)
- [x] 交互式会话 (REPL)
- [x] 流式输出 (async for)
- [x] 会话管理命令 (session -l/-d)
- [x] 配置查看命令 (config -s)
- [x] 教培标准标注完整

## 验收标准

- [x] 可以通过 CLI 发送消息并获得响应
- [x] 可以执行 read/write/bash 操作
- [x] 权限检查正常工作
- [x] 支持 Claude 模型
- [x] 会话状态正确维护
- [x] CLI 命令完整 (run/session/config)
- [x] 流式输出正常显示
- [x] 教培标准标注完整

## 依赖

- Python 3.11+
- LangChain
- LangGraph
- Anthropic SDK
- Typer (CLI)
- Pydantic

## 后续阶段入口

完成后进入 **Phase 2: 服务器与多代理**

---

## 完成状态

### CLI 客户端实现 ✅ (2025-02-01 完成)

**实现内容：**
- ✅ 完整的 Typer 命令框架
- ✅ Rich 终端美化输出
- ✅ 交互式 REPL 会话
- ✅ 单条消息模式
- ✅ 会话管理 (list/delete)
- ✅ 配置查看
- ✅ 流式输出处理

**教培标准：**
- ✅ 模块头部架构图
- ✅ 设计模式标注（命令/外观/单例/工厂/策略）
- ✅ 技术点说明（异步/流式/惰性求值等）
- ✅ 执行流程图
- ✅ 完整文档字符串
- ✅ 相关文件引用

**测试覆盖：**
- ✅ tests/unit/test_cli.py (输出函数、命令解析、错误处理)

**文档：**
- ✅ README.md - 使用说明和命令参考
- ✅ CLAUDE.md - 架构说明
- ✅ docs/langchain-langgraph-guide/08-cli-client.md - 完整教程
- ✅ docs/langchain-langgraph-guide/06-design-patterns.md - 新增命令/外观模式

### 总体进度

| Sprint | 状态 | 说明 |
|--------|------|------|
| Sprint 1: 基础框架 | ✅ | 项目结构、配置、LLM 抽象 |
| Sprint 2: 工具系统 | ✅ | Read/Write/Glob 工具 |
| Sprint 3: Bash 工具 | ✅ | Bash 工具、权限集成 |
| Sprint 4: 会话与工作流 | ✅ | 会话管理、代理系统 |
| Sprint 5: CLI 客户端 | ✅ | 完整 CLI 实现 |

**Phase 1 MVP 状态：95% 完成** 🎉
